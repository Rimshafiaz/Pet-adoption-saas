from typing import Any

import cloudinary.uploader
import pytest
from cloudinary.exceptions import Error as CloudinaryError
from cloudinary.utils import generate_transformation_string
from pydantic import SecretStr

from app.api import dependencies
from app.application.exceptions import (
    PhotoStorageError,
    PhotoStorageNotConfiguredError,
)
from app.application.ports import StoredPhoto
from app.infrastructure.config import Settings
from app.infrastructure.photo_storage import (
    INCOMING_TRANSFORMATION,
    CloudinaryPhotoStorage,
    UnconfiguredPhotoStorage,
    photo_folder,
    photo_storage_from_settings,
)

SECRET = "test-secret-value"
FOLDER = "pet-adoption/test"
KEY = "pets/abc/123"
PUBLIC_ID = f"{FOLDER}/{KEY}"
URL = f"https://res.cloudinary.com/demo/image/upload/v1/{PUBLIC_ID}.jpg"


class FakeApi:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any], dict[str, Any]]] = []
        self.results: dict[str, Any] = {}
        self.errors: dict[str, Exception] = {}

    def __call__(
        self,
        action: str,
        params: dict[str, Any],
        http_headers: Any = None,
        return_error: bool = False,
        unsigned: bool = False,
        file: Any = None,
        timeout: Any = None,
        **options: Any,
    ) -> Any:
        self.calls.append((action, params, {"timeout": timeout, **options}))
        if action in self.errors:
            raise self.errors[action]
        return self.results.get(action, {})

    def actions(self) -> list[str]:
        return [action for action, _, _ in self.calls]


@pytest.fixture
def api(monkeypatch: pytest.MonkeyPatch) -> FakeApi:
    fake = FakeApi()
    fake.results["upload"] = {"public_id": PUBLIC_ID, "secure_url": URL}
    fake.results["destroy"] = {"result": "ok"}
    monkeypatch.setattr(cloudinary.uploader, "call_api", fake)
    return fake


@pytest.fixture
def storage() -> CloudinaryPhotoStorage:
    return CloudinaryPhotoStorage("demo", "key", SecretStr(SECRET), FOLDER)


def settings(**overrides: Any) -> Settings:
    values: dict[str, Any] = {
        "database_url": "postgresql://user@localhost/db",
        "supabase_url": "https://example.supabase.co",
        "env": "development",
        "cloudinary_cloud_name": "demo",
        "cloudinary_api_key": "key",
        "cloudinary_api_secret": SECRET,
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


def test_installed_sdk_serialises_the_incoming_transformation():
    assert generate_transformation_string(**INCOMING_TRANSFORMATION)[0] == (
        "a_exif,fl_force_strip"
    )


def test_upload_sends_the_required_options(api, storage):
    stored = storage.upload(b"image-bytes", KEY)

    assert stored == StoredPhoto(url=URL, public_id=PUBLIC_ID)
    ((action, params, options),) = api.calls
    assert action == "upload"
    assert params["public_id"] == PUBLIC_ID
    assert params["transformation"] == "a_exif,fl_force_strip"
    assert params["overwrite"] is False
    assert params["allowed_formats"] == "jpg,png,webp"
    assert options["resource_type"] == "image"
    assert options["timeout"] == 30
    assert options["cloud_name"] == "demo"
    assert options["api_key"] == "key"
    assert options["api_secret"] == SECRET


def test_upload_translates_sdk_errors(api, storage):
    api.errors["upload"] = CloudinaryError("Socket error: details")

    with pytest.raises(PhotoStorageError) as raised:
        storage.upload(b"image-bytes", KEY)

    assert raised.value.message == "Photo storage failed"
    assert isinstance(raised.value.__cause__, CloudinaryError)


def test_upload_refuses_an_existing_asset_without_deleting_it(api, storage):
    api.results["upload"] = {
        "public_id": PUBLIC_ID,
        "secure_url": URL,
        "existing": True,
    }

    with pytest.raises(PhotoStorageError):
        storage.upload(b"image-bytes", KEY)

    assert api.actions() == ["upload"]


def test_unexpected_public_id_is_discarded(api, storage):
    other = f"{FOLDER}/pets/other/999"
    api.results["upload"] = {"public_id": other, "secure_url": URL}

    with pytest.raises(PhotoStorageError):
        storage.upload(b"image-bytes", KEY)

    assert api.actions() == ["upload", "destroy"]
    assert api.calls[1][1]["public_id"] == other


def test_missing_url_discards_the_upload(api, storage):
    api.results["upload"] = {"public_id": PUBLIC_ID}

    with pytest.raises(PhotoStorageError):
        storage.upload(b"image-bytes", KEY)

    assert api.actions() == ["upload", "destroy"]


def test_failed_discard_is_logged_and_still_raises(api, storage, caplog):
    api.results["upload"] = {"public_id": PUBLIC_ID}
    api.errors["destroy"] = CloudinaryError("down")

    with pytest.raises(PhotoStorageError):
        storage.upload(b"image-bytes", KEY)

    assert PUBLIC_ID in caplog.text
    assert SECRET not in caplog.text


@pytest.mark.parametrize("result", ["ok", "not found"])
def test_delete_invalidates_cached_copies(api, storage, result):
    api.results["destroy"] = {"result": result}

    storage.delete(PUBLIC_ID)

    ((action, params, options),) = api.calls
    assert action == "destroy"
    assert params["public_id"] == PUBLIC_ID
    assert params["invalidate"] is True
    assert options["resource_type"] == "image"


def test_delete_reports_an_unexpected_result(api, storage):
    api.results["destroy"] = {"result": "error"}

    with pytest.raises(PhotoStorageError):
        storage.delete(PUBLIC_ID)


def test_delete_translates_sdk_errors(api, storage):
    api.errors["destroy"] = CloudinaryError("down")

    with pytest.raises(PhotoStorageError):
        storage.delete(PUBLIC_ID)


@pytest.mark.parametrize(
    "public_id", ["pet-adoption/production/pets/a/b", "other/pets/a/b", FOLDER]
)
def test_delete_never_touches_assets_outside_its_folder(api, storage, public_id):
    with pytest.raises(PhotoStorageError):
        storage.delete(public_id)

    assert api.calls == []


def test_unconfigured_storage_raises_only_when_used():
    storage = UnconfiguredPhotoStorage()

    with pytest.raises(PhotoStorageNotConfiguredError):
        storage.upload(b"image-bytes", KEY)
    with pytest.raises(PhotoStorageNotConfiguredError):
        storage.delete(PUBLIC_ID)


def test_complete_settings_build_cloudinary_storage():
    storage = photo_storage_from_settings(settings())

    assert isinstance(storage, CloudinaryPhotoStorage)
    assert storage.folder == "pet-adoption/development"


@pytest.mark.parametrize(
    "overrides",
    [
        {"cloudinary_cloud_name": None},
        {"cloudinary_cloud_name": " "},
        {"cloudinary_api_key": None},
        {"cloudinary_api_key": ""},
        {"cloudinary_api_secret": None},
        {"cloudinary_api_secret": " "},
        {"env": ""},
        {"env": "Production"},
        {"env": "dev/prod"},
        {"env": "a" * 21},
    ],
)
def test_incomplete_settings_build_unconfigured_storage(overrides):
    storage = photo_storage_from_settings(settings(**overrides))

    assert isinstance(storage, UnconfiguredPhotoStorage)


def test_longest_valid_folder_is_bounded():
    assert len(photo_folder("a" * 20)) == 33


def test_secret_is_hidden_from_representations():
    config = settings()

    assert SECRET not in repr(config)
    assert SECRET not in str(config.model_dump())


def test_provider_never_raises_without_credentials(monkeypatch):
    monkeypatch.setattr(
        dependencies, "get_settings", lambda: settings(cloudinary_api_secret=None)
    )

    assert isinstance(dependencies.get_photo_storage(), UnconfiguredPhotoStorage)


class FakeAdminApi:
    def __init__(self, pages: list[dict[str, Any]]) -> None:
        self.pages = pages
        self.calls: list[tuple[str, list[str], dict[str, Any], dict[str, Any]]] = []

    def __call__(
        self, method: str, uri: list[str], params: dict[str, Any], **options: Any
    ) -> Any:
        self.calls.append((method, uri, params, options))
        return self.pages[len(self.calls) - 1]


def listing(monkeypatch: pytest.MonkeyPatch, pages: list[dict[str, Any]]) -> Any:
    import cloudinary.api

    fake = FakeAdminApi(pages)
    monkeypatch.setattr(cloudinary.api, "call_json_api", fake)
    return fake


def test_listing_follows_every_cursor(monkeypatch, storage):
    fake = listing(
        monkeypatch,
        [
            {
                "resources": [{"public_id": f"{FOLDER}/a", "created_at": "t1"}],
                "next_cursor": "c1",
            },
            {"resources": [{"public_id": f"{FOLDER}/b"}], "next_cursor": "c2"},
            {"resources": [{"public_id": f"{FOLDER}/c", "created_at": 5}]},
        ],
    )

    images, pages = storage.list_images()

    assert [(i.public_id, i.created_at) for i in images] == [
        (f"{FOLDER}/a", "t1"),
        (f"{FOLDER}/b", None),
        (f"{FOLDER}/c", None),
    ]
    assert pages == 3
    assert [params.get("next_cursor") for _, _, params, _ in fake.calls] == [
        None,
        "c1",
        "c2",
    ]
    for method, uri, params, options in fake.calls:
        assert (method, uri) == ("get", ["resources", "image", "upload"])
        assert params["prefix"] == f"{FOLDER}/"
        assert params["max_results"] == 500
        assert options["api_secret"] == SECRET
        assert options["cloud_name"] == "demo"
        assert options["timeout"] == 30


@pytest.mark.parametrize(
    "pages",
    [
        [
            {"resources": [], "next_cursor": "c1"},
            {"resources": [], "next_cursor": "c1"},
        ],
        [{"resources": [], "next_cursor": ""}],
        [{"resources": [], "next_cursor": 7}],
        [{"next_cursor": "c1"}],
        [{"resources": [{"created_at": "t"}]}],
        [{"resources": ["pet-adoption/test/a"]}],
    ],
    ids=["repeated", "empty", "non-string", "no-resources", "no-id", "not-a-dict"],
)
def test_malformed_listing_pages_fail(monkeypatch, storage, pages):
    listing(monkeypatch, pages)

    with pytest.raises(PhotoStorageError):
        storage.list_images()


def test_listing_translates_sdk_errors(monkeypatch, storage):
    import cloudinary.api

    def fail(*args: Any, **kwargs: Any) -> Any:
        raise CloudinaryError("rate limited")

    monkeypatch.setattr(cloudinary.api, "call_json_api", fail)

    with pytest.raises(PhotoStorageError):
        storage.list_images()
