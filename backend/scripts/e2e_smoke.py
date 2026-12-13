import argparse
import os
import struct
import sys
import uuid
import zlib
from collections.abc import Callable
from pathlib import Path
from typing import Any

from sqlalchemy import Connection, create_engine, func, select, text
from sqlalchemy.engine import URL, make_url

from tests.db_guard import (
    UnapprovedTestDatabaseError,
    check_server,
    is_disposable_database,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
TEST_DB_ENV = REPO_ROOT / ".env.test-db"
TEST_DB_HOST = "127.0.0.1"
TEST_DB_PORT = 54329
TABLES = (
    "auth.users",
    "users",
    "shelters",
    "pets",
    "pet_photos",
    "vaccinations",
    "health_checkups",
    "favourites",
    "adoption_applications",
)


class SmokeFailure(Exception):
    pass


def compose_database_url() -> URL:
    values: dict[str, str] = {}
    for line in TEST_DB_ENV.read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip().strip("'\"")
    return URL.create(
        "postgresql+psycopg",
        username=values["POSTGRES_USER"],
        password=values["POSTGRES_PASSWORD"],
        host=TEST_DB_HOST,
        port=TEST_DB_PORT,
        database=values["POSTGRES_DB"],
    )


def refuse_unless_disposable(url: URL) -> None:
    if url.host != TEST_DB_HOST or url.port != TEST_DB_PORT:
        raise UnapprovedTestDatabaseError("Only the local Compose test database")
    if "supabase" in str(url.host):
        raise UnapprovedTestDatabaseError("Supabase hosts are never used")
    engine = create_engine(url)
    try:
        with engine.connect() as connection:
            database, user = connection.execute(
                text("SELECT current_database(), current_user")
            ).one()
            check_server(url.render_as_string(hide_password=False), database, user)
            if not is_disposable_database(connection):
                raise UnapprovedTestDatabaseError("Disposable-database marker missing")
    finally:
        engine.dispose()


def png(size: int = 16) -> bytes:
    def chunk(kind: bytes, data: bytes) -> bytes:
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    rows = b"".join(b"\x00" + bytes([200, 120, 40]) * size for _ in range(size))
    header = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(rows))
        + chunk(b"IEND", b"")
    )


def counts(connection: Connection, ids: dict[str, list[uuid.UUID]]) -> dict[str, int]:
    pets, accounts = ids["pets"], ids["accounts"]
    queries = {
        "auth.users": "SELECT count(*) FROM auth.users WHERE id = ANY(:accounts)",
        "users": "SELECT count(*) FROM users WHERE id = ANY(:accounts)",
        "shelters": "SELECT count(*) FROM shelters WHERE user_id = ANY(:accounts)",
        "pets": "SELECT count(*) FROM pets WHERE id = ANY(:pets) "
        "OR shelter_id = ANY(:accounts)",
        "pet_photos": "SELECT count(*) FROM pet_photos WHERE pet_id = ANY(:pets)",
        "vaccinations": "SELECT count(*) FROM vaccinations WHERE pet_id = ANY(:pets)",
        "health_checkups": "SELECT count(*) FROM health_checkups "
        "WHERE pet_id = ANY(:pets)",
        "favourites": "SELECT count(*) FROM favourites "
        "WHERE pet_id = ANY(:pets) OR user_id = ANY(:accounts)",
        "adoption_applications": "SELECT count(*) FROM adoption_applications "
        "WHERE pet_id = ANY(:pets) OR applicant_id = ANY(:accounts)",
    }
    return {
        table: connection.scalar(text(sql), {"pets": pets, "accounts": accounts}) or 0
        for table, sql in queries.items()
    }


def totals(connection: Connection) -> dict[str, int]:
    return {
        table: connection.scalar(select(func.count()).select_from(text(table))) or 0
        for table in TABLES
    }


def cleanup(url: URL, ids: dict[str, list[uuid.UUID]]) -> list[str]:
    engine = create_engine(url)
    try:
        with engine.begin() as connection:
            public_ids = list(
                connection.scalars(
                    text(
                        "SELECT cloudinary_public_id FROM pet_photos "
                        "WHERE pet_id = ANY(:pets)"
                    ),
                    {"pets": ids["pets"]},
                )
            )
            parameters = {"pets": ids["pets"], "accounts": ids["accounts"]}
            for statement in (
                (
                    "DELETE FROM favourites WHERE pet_id = ANY(:pets) "
                    "OR user_id = ANY(:accounts)"
                ),
                (
                    "DELETE FROM adoption_applications WHERE pet_id = ANY(:pets) "
                    "OR applicant_id = ANY(:accounts)"
                ),
                "DELETE FROM pets WHERE id = ANY(:pets) OR shelter_id = ANY(:accounts)",
                "DELETE FROM shelters WHERE user_id = ANY(:accounts)",
                "DELETE FROM users WHERE id = ANY(:accounts)",
                "DELETE FROM auth.users WHERE id = ANY(:accounts)",
            ):
                connection.execute(text(statement), parameters)
        return public_ids
    finally:
        engine.dispose()


def run(expected_cloud: str) -> int:
    from app.infrastructure.config import get_settings

    configured_env = get_settings().env
    get_settings.cache_clear()
    if configured_env == "production":
        print("REFUSED: ENV is production")
        return 2
    url = compose_database_url()
    os.environ["ENV"] = "test"
    try:
        refuse_unless_disposable(url)
    except UnapprovedTestDatabaseError as exc:
        print(f"REFUSED: {exc}")
        return 2
    os.environ["DATABASE_URL"] = url.render_as_string(hide_password=False)

    import cloudinary.api  # type: ignore[import-untyped]
    from cloudinary.exceptions import NotFound  # type: ignore[import-untyped]
    from fastapi.testclient import TestClient

    from app.api.auth import get_token_claims
    from app.infrastructure.photo_storage import (
        CloudinaryPhotoStorage,
        photo_storage_from_settings,
    )
    from app.infrastructure.security import TokenClaims
    from app.main import app

    settings = get_settings()
    storage = photo_storage_from_settings(settings)
    if settings.env != "test" or make_url(settings.database_url) != url:
        print("REFUSED: the app is not configured for the Compose test database")
        return 2
    if not isinstance(storage, CloudinaryPhotoStorage):
        print("REFUSED: Cloudinary is not configured")
        return 2
    if settings.cloudinary_cloud_name != expected_cloud:
        print("REFUSED: the configured Cloudinary cloud is not the expected one")
        return 2
    print(f"target: {url.host}:{url.port}/{url.database} (disposable marker found)")
    print(f"photos: cloud {expected_cloud}, folder {storage.folder}/")

    shelter_id, adopter_id = uuid.uuid4(), uuid.uuid4()
    ids: dict[str, list[uuid.UUID]] = {"pets": [], "accounts": [shelter_id, adopter_id]}
    current: dict[str, TokenClaims] = {}
    app.dependency_overrides[get_token_claims] = lambda: current["claims"]
    client = TestClient(app)

    def act(account: uuid.UUID) -> None:
        current["claims"] = TokenClaims(
            user_id=account, email=f"e2e-{account}@example.test"
        )

    def call(
        method: str, path: str, expected: int, **kwargs: Any
    ) -> dict[str, Any] | list[Any]:
        response = client.request(method, path, **kwargs)
        if response.status_code != expected:
            raise SmokeFailure(
                f"{method} {path} returned {response.status_code}: {response.text}"
            )
        return response.json() if response.content else {}

    def check(label: str, condition: Callable[[], bool]) -> None:
        if not condition():
            raise SmokeFailure(label)
        print(f"  ok  {label}")

    probe = create_engine(url)
    with probe.connect() as connection:
        baseline = totals(connection)
    failure: str | None = None
    uploaded: list[str] = []
    try:
        with probe.begin() as connection:
            connection.execute(
                text("INSERT INTO auth.users (id) VALUES (:shelter), (:adopter)"),
                {"shelter": shelter_id, "adopter": adopter_id},
            )

        print("1. shelter onboards and creates a pet")
        act(shelter_id)
        call(
            "POST",
            "/onboarding",
            201,
            json={
                "display_name": "E2E Shelter",
                "role": "shelter",
                "shelter": {"city": "Lahore"},
            },
        )
        pet: Any = call(
            "POST",
            "/pets",
            201,
            json={
                "name": "E2E Bella",
                "species": "dog",
                "sex": "female",
                "size": "small",
            },
        )
        pet_id = pet["id"]
        ids["pets"].append(uuid.UUID(pet_id))
        check("pet is available", lambda: pet["status"] == "available")

        print("2. shelter adds health records and uploads a photo")
        call(
            "POST",
            f"/pets/{pet_id}/vaccinations",
            201,
            json={
                "vaccine_name": "Rabies",
                "administered_on": "2026-11-01",
                "next_due_on": "2027-11-01",
            },
        )
        call(
            "POST",
            f"/pets/{pet_id}/checkups",
            201,
            json={"checkup_date": "2026-11-15", "next_checkup_date": "2026-12-20"},
        )
        photo: Any = call(
            "POST",
            f"/pets/{pet_id}/photos",
            201,
            files={"file": ("pet.png", png(), "image/png")},
        )
        with probe.connect() as connection:
            uploaded.extend(
                connection.scalars(
                    text(
                        "SELECT cloudinary_public_id FROM pet_photos WHERE pet_id = :p"
                    ),
                    {"p": pet_id},
                )
            )
        check("photo is primary", lambda: photo["is_primary"] is True)
        check(
            "photo stored under the test folder",
            lambda: all(
                p.startswith(f"{storage.folder}/pets/{pet_id}/") for p in uploaded
            ),
        )

        print("3. adopter onboards, views, favourites and applies")
        act(adopter_id)
        call(
            "POST",
            "/onboarding",
            201,
            json={"display_name": "E2E Adopter", "role": "adopter"},
        )
        detail: Any = call("GET", f"/pets/{pet_id}", 200)
        check(
            "public detail shows health records and the photo",
            lambda: (
                len(detail["vaccinations"]) == 1
                and len(detail["health_checkups"]) == 1
                and detail["primary_photo_url"] == photo["url"]
            ),
        )
        call("PUT", f"/pets/{pet_id}/favourite", 204)
        application: Any = call(
            "POST",
            f"/pets/{pet_id}/applications",
            201,
            json={"housing_type": "house", "has_garden": True, "message": "E2E"},
        )
        check("application is pending", lambda: application["status"] == "pending")

        print("4. shelter reviews and approves")
        act(shelter_id)
        queue: Any = call("GET", "/shelter/applications", 200)
        check(
            "application is in the shelter's queue with applicant details",
            lambda: (
                [a["id"] for a in queue["items"]] == [application["id"]]
                and queue["items"][0]["applicant"]["id"] == str(adopter_id)
            ),
        )
        approved: Any = call(
            "POST",
            f"/applications/{application['id']}/approve",
            200,
            json={"shelter_notes": "E2E approval"},
        )
        check("application is approved", lambda: approved["status"] == "approved")
        own: Any = call("GET", f"/shelter/pets/{pet_id}", 200)
        check("pet is reserved", lambda: own["status"] == "reserved")

        print("5. shelter marks the pet adopted")
        adopted: Any = call("POST", f"/pets/{pet_id}/mark-adopted", 200)
        check("pet is adopted", lambda: adopted["status"] == "adopted")

        print("6. final state")
        dashboard: Any = call("GET", "/shelter/dashboard", 200)
        check(
            "dashboard counts the adoption",
            lambda: (
                dashboard["pets"]["adopted"] == 1
                and dashboard["applications"]["adopted"] == 1
                and [a["id"] for a in dashboard["recent_applications"]]
                == [application["id"]]
            ),
        )
        act(adopter_id)
        mine: Any = call("GET", "/me/applications", 200)
        check(
            "adopter sees the approved application without shelter notes",
            lambda: (
                [(a["id"], a["status"]) for a in mine]
                == [(application["id"], "approved")]
                and "shelter_notes" not in mine[0]
            ),
        )
        adopted_pets: Any = call("GET", "/me/adopted-pets", 200)
        check(
            "adopter's adopted pets include the pet with its photo",
            lambda: (
                [(p["id"], p["primary_photo_url"]) for p in adopted_pets]
                == [(pet_id, photo["url"])]
            ),
        )
        favourites: Any = call("GET", "/me/favourites", 200)
        check(
            "adopted pet stays in favourites",
            lambda: [p["id"] for p in favourites] == [pet_id],
        )
    except SmokeFailure as exc:
        failure = str(exc)
    finally:
        app.dependency_overrides.clear()
        client.close()
        print("cleanup")
        try:
            public_ids = set(uploaded) | set(cleanup(url, ids))
        except Exception as exc:  # noqa: BLE001
            print(f"  FAILED database cleanup: {type(exc).__name__}; ids {ids}")
            public_ids = set(uploaded)
            failure = failure or "database cleanup failed"
        for public_id in sorted(public_ids):
            try:
                storage.delete(public_id)
                cloudinary.api.resource(
                    public_id,
                    cloud_name=settings.cloudinary_cloud_name,
                    api_key=settings.cloudinary_api_key,
                    api_secret=settings.cloudinary_api_secret.get_secret_value()
                    if settings.cloudinary_api_secret
                    else None,
                )
                print(f"  FAILED Cloudinary asset still exists: {public_id}")
                failure = failure or "Cloudinary cleanup failed"
            except NotFound:
                print(f"  ok  Cloudinary asset deleted: {public_id}")
            except Exception as exc:  # noqa: BLE001
                print(
                    f"  FAILED Cloudinary cleanup of {public_id}: {type(exc).__name__}"
                )
                failure = failure or "Cloudinary cleanup failed"
        with probe.connect() as connection:
            left = {t: n for t, n in counts(connection, ids).items() if n}
            after = totals(connection)
        probe.dispose()
        if left or after != baseline:
            print(f"  FAILED rows left behind: {left}; totals {baseline} -> {after}")
            failure = failure or "rows left behind"
        else:
            print(f"  ok  no rows left in {len(TABLES)} tables; totals unchanged")

    if failure:
        print(f"FAILED: {failure}")
        return 1
    print("PASSED")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Shelter-to-adoption smoke test against the disposable "
        "Compose test database only."
    )
    parser.add_argument(
        "--expected-cloud",
        required=True,
        help="Cloudinary cloud name the photo upload must use (dev account only)",
    )
    return run(parser.parse_args().expected_cloud)


if __name__ == "__main__":
    sys.exit(main())
