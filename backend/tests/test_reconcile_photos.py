import io
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import insert, text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import DBAPIError

from app.infrastructure.persistence.tables import pet_photos
from app.infrastructure.photo_storage import ListedImage
from scripts.reconcile_photos import (
    FAILED,
    OK,
    REFUSED,
    SqlPhotoReferences,
    database_target,
    find_orphans,
    main,
    reconcile,
)

NOW = datetime(2026, 12, 11, 12, 0, tzinfo=UTC)
PREFIX = "pet-adoption/test/"
DB_URL = "postgresql+psycopg://admin:db-password-123@DB.Example.com:6543/postgres"
TARGET = "test@db.example.com:6543/postgres"
SECRET = "cloudinary-secret-456"


def stamp(age: timedelta) -> str:
    return (NOW - age).isoformat().replace("+00:00", "Z")


OLD = stamp(timedelta(days=2))


class FakeStore:
    def __init__(self, images: list[ListedImage], pages: int = 1) -> None:
        self.folder = "pet-adoption/test"
        self.images = images
        self.pages = pages
        self.list_error: Exception | None = None
        self.delete_errors: dict[str, Exception] = {}
        self.listed = 0
        self.deleted: list[str] = []

    def list_images(self) -> tuple[list[ListedImage], int]:
        self.listed += 1
        if self.list_error is not None:
            raise self.list_error
        return self.images, self.pages

    def delete(self, public_id: str) -> None:
        if public_id in self.delete_errors:
            raise self.delete_errors[public_id]
        self.deleted.append(public_id)


class FakeReferences:
    def __init__(self, *reads: set[str], url: str = DB_URL) -> None:
        self.url: URL = make_url(url)
        self.database = "postgres"
        self.reads = list(reads)
        self.database_error: Exception | None = None
        self.read_errors: dict[int, Exception] = {}
        self.read_count = 0

    def server_database(self) -> str:
        if self.database_error is not None:
            raise self.database_error
        return self.database

    def referenced_ids(self) -> set[str]:
        self.read_count += 1
        if self.read_count in self.read_errors:
            raise self.read_errors[self.read_count]
        return self.reads[min(self.read_count, len(self.reads)) - 1]


def image(name: str, created_at: str | None = OLD, prefix: str = PREFIX) -> ListedImage:
    return ListedImage(public_id=f"{prefix}{name}", created_at=created_at)


def run(store, refs, *, delete: bool = False, expected: str | None = TARGET):
    out = io.StringIO()
    code = reconcile(
        env="test",
        storage=store,
        references=refs,
        delete=delete,
        expected_target=expected if delete else None,
        now=NOW,
        out=out,
    )
    return code, out.getvalue()


def mixed_store() -> FakeStore:
    return FakeStore(
        [
            image("kept"),
            image("orphan-old"),
            image("orphan-new", stamp(timedelta(minutes=5))),
            image("undated", None),
            image("future", stamp(-timedelta(hours=3))),
            image("garbled", "yesterday"),
        ]
    )


# Dry run and deletion


def test_dry_run_reports_orphans_and_deletes_nothing():
    store = mixed_store()

    code, output = run(store, FakeReferences({f"{PREFIX}kept"}))

    assert code == OK
    assert store.deleted == []
    assert f"Confirmation target: {TARGET}" in output
    assert "Database: host db.example.com, port 6543, name postgres" in output
    assert f"orphan {PREFIX}orphan-old" in output
    assert "Orphans: 1" in output
    assert "Dry run: nothing was deleted" in output


def test_delete_removes_only_old_unreferenced_assets():
    store = mixed_store()

    code, output = run(store, FakeReferences({f"{PREFIX}kept"}), delete=True)

    assert code == OK
    assert store.deleted == [f"{PREFIX}orphan-old"]
    assert "Deleted 1, failed 0" in output


@pytest.mark.parametrize(
    ("age", "deleted"),
    [
        (timedelta(hours=1), True),
        (timedelta(hours=1) - timedelta(seconds=1), False),
        (timedelta(0), False),
    ],
)
def test_one_hour_age_threshold(age, deleted):
    store = FakeStore([image("x", stamp(age))])

    run(store, FakeReferences({f"{PREFIX}kept"}), delete=True)

    assert store.deleted == ([f"{PREFIX}x"] if deleted else [])


def test_naive_timestamps_are_never_old_enough():
    comparison = find_orphans(
        [image("naive", "2020-01-01T00:00:00")], set(), PREFIX, NOW
    )

    assert comparison.orphans == []
    assert comparison.too_new == [f"{PREFIX}naive"]


@pytest.mark.parametrize(
    "created_at", [OLD, None, "not a date", stamp(-timedelta(days=1))]
)
def test_referenced_assets_are_never_deleted(created_at):
    store = FakeStore([image("ref", created_at), image("orphan")])

    run(store, FakeReferences({f"{PREFIX}ref"}), delete=True)

    assert store.deleted == [f"{PREFIX}orphan"]


def test_other_environments_are_never_touched():
    store = FakeStore(
        [
            image("mine"),
            image("a", prefix="pet-adoption/test-2/"),
            image("b", prefix="pet-adoption/production/"),
            image("c", prefix="pet-adoption/testing"),
            image("d", prefix="other/pet-adoption/test/"),
        ]
    )
    refs = FakeReferences({f"{PREFIX}kept-elsewhere"})

    code, output = run(store, refs, delete=True)

    assert code == OK
    assert store.deleted == [f"{PREFIX}mine"]
    assert "Outside the prefix (ignored): 4" in output


def test_newly_referenced_orphans_are_skipped_at_deletion():
    store = FakeStore([image("raced"), image("orphan")])
    refs = FakeReferences({f"{PREFIX}kept"}, {f"{PREFIX}kept", f"{PREFIX}raced"})

    code, output = run(store, refs, delete=True)

    assert code == OK
    assert store.deleted == [f"{PREFIX}orphan"]
    assert f"skipped {PREFIX}raced (now referenced)" in output
    assert refs.read_count == 2


def test_one_failed_deletion_does_not_stop_the_rest():
    store = FakeStore([image("a"), image("b"), image("c")])
    store.delete_errors[f"{PREFIX}b"] = RuntimeError(SECRET)

    code, output = run(store, FakeReferences({f"{PREFIX}kept"}), delete=True)

    assert code == FAILED
    assert store.deleted == [f"{PREFIX}a", f"{PREFIX}c"]
    assert f"failed {PREFIX}b: RuntimeError" in output
    assert "Deleted 2, failed 1" in output
    assert SECRET not in output


def test_pagination_count_is_reported():
    store = FakeStore([image("a")], pages=3)

    _, output = run(store, FakeReferences({f"{PREFIX}a"}))

    assert "Listed: 1 assets on 3 page(s)" in output


# Database target


def test_target_hides_credentials_and_uses_the_server_database_name():
    target = database_target("test", make_url(DB_URL), "actual_db")

    assert str(target) == "test@db.example.com:6543/actual_db"
    assert "admin" not in str(target) and "db-password" not in str(target)


@pytest.mark.parametrize(
    "url",
    [
        "postgresql+psycopg://u:p@db.example.com/postgres",
        "postgresql+psycopg://u:p@/postgres",
        "postgresql+psycopg://u:p@db.example.com:5432/postgres?host=other.example.com",
        "postgresql+psycopg://u:p@db.example.com:5432/postgres?port=5433",
        "postgresql+psycopg://u:p@db.example.com:5432/postgres?dbname=other",
        "postgresql+psycopg://u:p@db.example.com:5432/postgres?service=prod",
        "postgresql+psycopg://u:p@db.example.com:5432/postgres?hostaddr=10.0.0.1",
    ],
)
@pytest.mark.parametrize("expected", [TARGET, "None", ""])
def test_unverifiable_targets_refuse_deletion_before_listing(url, expected):
    store = FakeStore([image("orphan")])
    refs = FakeReferences({f"{PREFIX}k"}, url=url)

    code, output = run(store, refs, delete=True, expected=expected)

    assert code == REFUSED
    assert store.listed == 0 and store.deleted == []
    assert "Refusing to delete: the database identity cannot be verified" in output


def test_unverifiable_target_still_allows_a_dry_run():
    url = "postgresql+psycopg://u:p@db.example.com/postgres"

    code, output = run(FakeStore([image("orphan")]), FakeReferences({"x"}, url=url))

    assert code == OK
    assert "Confirmation target: unavailable" in output


def test_empty_server_database_name_is_unverifiable():
    assert database_target("test", make_url(DB_URL), "") is None


@pytest.mark.parametrize(
    "expected",
    [
        "production@db.example.com:6543/postgres",
        "test@db.example.com:5432/postgres",
        "test@db.example.com/postgres",
        "test@DB.Example.com:6543/postgres",
        "",
    ],
)
def test_mismatched_expected_target_refuses_before_listing(expected):
    store = FakeStore([image("orphan")])

    code, output = run(
        store, FakeReferences({f"{PREFIX}k"}), delete=True, expected=expected
    )

    assert code == REFUSED
    assert store.listed == 0 and store.deleted == []
    assert "does not match the connected database" in output


def test_zero_environment_references_refuse_deletion():
    store = FakeStore([image("a"), image("b")])
    refs = FakeReferences({"pet-adoption/production/pets/x/1"})

    code, output = run(store, refs, delete=True)

    assert code == REFUSED
    assert store.deleted == []
    assert "references no assets under this prefix" in output


def test_zero_environment_references_warn_in_a_dry_run():
    code, output = run(FakeStore([image("a")]), FakeReferences(set()))

    assert code == OK
    assert "--delete would refuse to run" in output


def test_empty_environment_is_not_flagged():
    code, output = run(FakeStore([]), FakeReferences(set()), delete=True)

    assert code == OK
    assert "Nothing to delete" in output


# Failures


@pytest.mark.parametrize("delete", [False, True])
def test_database_identity_failure_aborts_before_listing(delete):
    store = FakeStore([image("orphan")])
    refs = FakeReferences({f"{PREFIX}k"})
    refs.database_error = RuntimeError(f"password={SECRET}")

    code, output = run(store, refs, delete=delete)

    assert code == FAILED
    assert store.listed == 0 and store.deleted == []
    assert "Database identity check failed: RuntimeError" in output
    assert SECRET not in output


@pytest.mark.parametrize("delete", [False, True])
def test_listing_failure_aborts_without_deleting(delete):
    store = FakeStore([image("orphan")])
    store.list_error = RuntimeError(SECRET)
    refs = FakeReferences({f"{PREFIX}k"})

    code, output = run(store, refs, delete=delete)

    assert code == FAILED
    assert store.deleted == [] and refs.read_count == 0
    assert "Cloudinary listing failed: RuntimeError" in output
    assert SECRET not in output


@pytest.mark.parametrize("read", [1, 2])
def test_reference_read_failure_aborts_without_deleting(read):
    store = FakeStore([image("orphan")])
    refs = FakeReferences({f"{PREFIX}k"})
    refs.read_errors[read] = RuntimeError(SECRET)

    code, output = run(store, refs, delete=True)

    assert code == FAILED
    assert store.deleted == []
    assert SECRET not in output


# Command line


@pytest.mark.parametrize(
    "argv", [["--delete"], ["--expected-target", TARGET], ["--bogus"]]
)
def test_invalid_command_lines_exit_before_any_work(argv, monkeypatch):
    def forbidden():
        raise AssertionError("settings must not be loaded")

    monkeypatch.setattr("app.infrastructure.config.get_settings", forbidden)

    with pytest.raises(SystemExit) as exited:
        main(argv)

    assert exited.value.code == 2


def fake_settings(**overrides):
    from app.infrastructure.config import Settings

    values = {
        "database_url": DB_URL,
        "supabase_url": "https://example.supabase.co",
        "env": "test",
        "cloudinary_cloud_name": "demo",
        "cloudinary_api_key": "key-789",
        "cloudinary_api_secret": SECRET,
        **overrides,
    }
    return Settings(_env_file=None, **values)


def test_missing_cloudinary_configuration_refuses(monkeypatch):
    monkeypatch.setattr(
        "app.infrastructure.config.get_settings",
        lambda: fake_settings(cloudinary_api_secret=None),
    )
    out = io.StringIO()

    assert main([], out) == REFUSED
    assert "Cloudinary is not configured" in out.getvalue()


def test_invalid_settings_are_reported_without_values(monkeypatch):
    def broken():
        return fake_settings(database_url=None)

    monkeypatch.setattr("app.infrastructure.config.get_settings", broken)
    out = io.StringIO()

    assert main([], out) == REFUSED
    assert out.getvalue() == "Configuration failed: ValidationError\n"


class BrokenEngine:
    def connect(self):
        raise DBAPIError("connect", {}, Exception(f"connection to {DB_URL} failed"))


@pytest.mark.parametrize("argv", [[], ["--delete", "--expected-target", TARGET]])
def test_connection_failure_aborts_without_leaking_credentials(monkeypatch, argv):
    from app.infrastructure import photo_storage
    from app.infrastructure.persistence import database

    monkeypatch.setattr("app.infrastructure.config.get_settings", fake_settings)
    monkeypatch.setattr(database, "engine", BrokenEngine())
    listed = []
    monkeypatch.setattr(
        photo_storage.CloudinaryPhotoStorage,
        "list_images",
        lambda self: listed.append(1),
    )
    out = io.StringIO()

    assert main(argv, out) == FAILED
    assert out.getvalue() == "Aborted: DBAPIError\n"
    assert listed == []
    for secret in (SECRET, "key-789", "db-password-123", "admin"):
        assert secret not in out.getvalue()


def test_successful_output_never_contains_credentials():
    _, output = run(mixed_store(), FakeReferences({f"{PREFIX}kept"}), delete=True)

    for secret in (SECRET, "key-789", "db-password-123", "admin"):
        assert secret not in output


# Real database


def test_sql_references_read_identity_and_ids_from_the_server(db, make_shelter):
    from app.api.dependencies import get_pet_service
    from app.application.schemas.pet import PetCreate

    pet = get_pet_service(db).create(
        make_shelter(),
        PetCreate(name="Bella", species="dog", sex="female", size="medium"),
    )
    public_id = f"{PREFIX}pets/{pet.id}/reconcile"
    db.execute(
        insert(pet_photos).values(
            pet_id=pet.id,
            url="https://res.cloudinary.com/demo/image/upload/v1/x.jpg",
            cloudinary_public_id=public_id,
            is_primary=True,
        )
    )
    references = SqlPhotoReferences(db.connection())

    assert references.server_database() == db.scalar(text("SELECT current_database()"))
    assert public_id in references.referenced_ids()
    assert references.url == db.get_bind().engine.url


def test_read_only_connection_rejects_writes(test_engine):
    with test_engine.connect() as connection:
        readonly = connection.execution_options(postgresql_readonly=True)
        references = SqlPhotoReferences(readonly)
        assert references.server_database()
        with pytest.raises(DBAPIError, match="read-only transaction"):
            readonly.execute(text("UPDATE pets SET name = name WHERE false"))
        readonly.rollback()
