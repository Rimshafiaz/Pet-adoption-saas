import argparse
import sys
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Protocol, TextIO

from sqlalchemy import Connection, select, text
from sqlalchemy.engine import URL

from app.infrastructure.persistence.tables import pet_photos
from app.infrastructure.photo_storage import ListedImage

MIN_AGE = timedelta(hours=1)
CONNECTION_OVERRIDES = {"host", "hostaddr", "port", "dbname", "service"}

OK = 0
FAILED = 1
REFUSED = 2


class ImageStore(Protocol):
    folder: str

    def list_images(self) -> tuple[list[ListedImage], int]: ...

    def delete(self, public_id: str) -> None: ...


class PhotoReferences(Protocol):
    url: URL

    def server_database(self) -> str: ...

    def referenced_ids(self) -> set[str]: ...


class SqlPhotoReferences:
    def __init__(self, connection: Connection) -> None:
        self.connection = connection
        self.url = connection.engine.url

    def server_database(self) -> str:
        name = self.connection.scalar(text("SELECT current_database()"))
        if not isinstance(name, str) or not name:
            raise RuntimeError("database name unavailable")
        return name

    def referenced_ids(self) -> set[str]:
        return set(self.connection.scalars(select(pet_photos.c.cloudinary_public_id)))


@dataclass(frozen=True)
class DatabaseTarget:
    env: str
    host: str
    port: int
    database: str

    def __str__(self) -> str:
        return f"{self.env}@{self.host}:{self.port}/{self.database}"


def database_target(env: str, url: URL, server_database: str) -> DatabaseTarget | None:
    if (
        not url.host
        or url.port is None
        or CONNECTION_OVERRIDES & set(url.query)
        or not server_database
    ):
        return None
    return DatabaseTarget(env, url.host.lower(), url.port, server_database)


@dataclass(frozen=True)
class Orphan:
    public_id: str
    age: timedelta


@dataclass
class Comparison:
    listed: int = 0
    outside_prefix: int = 0
    referenced: int = 0
    too_new: list[str] = field(default_factory=list)
    orphans: list[Orphan] = field(default_factory=list)


def parse_created_at(value: str | None) -> datetime | None:
    if value is None:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


def find_orphans(
    images: Iterable[ListedImage], referenced: set[str], prefix: str, now: datetime
) -> Comparison:
    result = Comparison()
    for image in images:
        result.listed += 1
        if not image.public_id.startswith(prefix):
            result.outside_prefix += 1
        elif image.public_id in referenced:
            result.referenced += 1
        else:
            created_at = parse_created_at(image.created_at)
            if created_at is None or now - created_at < MIN_AGE:
                result.too_new.append(image.public_id)
            else:
                age = timedelta(seconds=int((now - created_at).total_seconds()))
                result.orphans.append(Orphan(image.public_id, age))
    return result


def reconcile(
    *,
    env: str,
    storage: ImageStore,
    references: PhotoReferences,
    delete: bool,
    expected_target: str | None,
    now: datetime,
    out: TextIO,
) -> int:
    def say(message: str) -> None:
        print(message, file=out)

    try:
        target = database_target(env, references.url, references.server_database())
    except Exception as exc:  # noqa: BLE001
        say(f"Database identity check failed: {type(exc).__name__}")
        return FAILED

    say(f"Environment: {env}")
    if target is None:
        say("Database: identity cannot be verified")
        say("Confirmation target: unavailable (deletion is impossible)")
    else:
        say(f"Database: host {target.host}, port {target.port}, name {target.database}")
        say(f"Confirmation target: {target}")

    if delete:
        if target is None:
            say("Refusing to delete: the database identity cannot be verified")
            return REFUSED
        if expected_target != str(target):
            say(f"Refusing to delete: expected target {expected_target!r}")
            say(f"does not match the connected database {str(target)!r}")
            return REFUSED

    prefix = f"{storage.folder}/"
    try:
        images, pages = storage.list_images()
    except Exception as exc:  # noqa: BLE001
        say(f"Cloudinary listing failed: {type(exc).__name__}")
        return FAILED
    try:
        referenced = references.referenced_ids()
    except Exception as exc:  # noqa: BLE001
        say(f"Reading photo references failed: {type(exc).__name__}")
        return FAILED

    comparison = find_orphans(images, referenced, prefix, now)
    say(f"Prefix: {prefix}")
    say(f"Listed: {comparison.listed} assets on {pages} page(s)")
    say(f"Referenced by the database: {comparison.referenced}")
    say(f"Outside the prefix (ignored): {comparison.outside_prefix}")
    say(f"Unreferenced but newer than {MIN_AGE} or undated: {len(comparison.too_new)}")
    for public_id in comparison.too_new:
        say(f"  kept {public_id}")
    say(f"Orphans: {len(comparison.orphans)}")
    for orphan in comparison.orphans:
        say(f"  orphan {orphan.public_id} (age {orphan.age})")

    in_prefix = comparison.listed - comparison.outside_prefix
    no_environment_references = in_prefix > 0 and not any(
        public_id.startswith(prefix) for public_id in referenced
    )

    if not delete:
        if no_environment_references:
            say(
                "Warning: the database references no assets under this prefix; "
                "--delete would refuse to run"
            )
        say("Dry run: nothing was deleted")
        return OK

    if no_environment_references:
        say(
            "Refusing to delete: the database references no assets under this "
            "prefix, which suggests the wrong database"
        )
        return REFUSED
    if not comparison.orphans:
        say("Nothing to delete")
        return OK

    try:
        referenced = references.referenced_ids()
    except Exception as exc:  # noqa: BLE001
        say(f"Re-reading photo references failed: {type(exc).__name__}")
        return FAILED

    failures = 0
    deleted = 0
    for orphan in comparison.orphans:
        if orphan.public_id in referenced:
            say(f"  skipped {orphan.public_id} (now referenced)")
            continue
        try:
            storage.delete(orphan.public_id)
        except Exception as exc:  # noqa: BLE001
            failures += 1
            say(f"  failed {orphan.public_id}: {type(exc).__name__}")
        else:
            deleted += 1
            say(f"  deleted {orphan.public_id}")
    say(f"Deleted {deleted}, failed {failures}")
    return FAILED if failures else OK


def main(argv: list[str] | None = None, out: TextIO = sys.stdout) -> int:
    parser = argparse.ArgumentParser(
        description="Report (and optionally delete) Cloudinary photos that no "
        "pet_photos row references."
    )
    parser.add_argument("--delete", action="store_true")
    parser.add_argument("--expected-target")
    args = parser.parse_args(argv)
    if args.expected_target is not None and not args.delete:
        parser.error("--expected-target is only used with --delete")
    if args.delete and args.expected_target is None:
        parser.error("--delete requires --expected-target (printed by a dry run)")

    from app.infrastructure.config import get_settings
    from app.infrastructure.photo_storage import (
        CloudinaryPhotoStorage,
        photo_storage_from_settings,
    )

    try:
        settings = get_settings()
    except Exception as exc:  # noqa: BLE001
        print(f"Configuration failed: {type(exc).__name__}", file=out)
        return REFUSED
    storage = photo_storage_from_settings(settings)
    if not isinstance(storage, CloudinaryPhotoStorage):
        print("Cloudinary is not configured for this environment", file=out)
        return REFUSED

    try:
        from app.infrastructure.persistence.database import engine

        with engine.connect() as connection:
            readonly = connection.execution_options(postgresql_readonly=True)
            return reconcile(
                env=settings.env,
                storage=storage,
                references=SqlPhotoReferences(readonly),
                delete=args.delete,
                expected_target=args.expected_target,
                now=datetime.now(UTC),
                out=out,
            )
    except Exception as exc:  # noqa: BLE001
        print(f"Aborted: {type(exc).__name__}", file=out)
        return FAILED


if __name__ == "__main__":
    sys.exit(main())
