import logging
import re
from dataclasses import dataclass
from typing import Any

import cloudinary.api  # type: ignore[import-untyped]
import cloudinary.uploader  # type: ignore[import-untyped]
from cloudinary.exceptions import Error as CloudinaryError  # type: ignore[import-untyped]
from pydantic import SecretStr

from app.application.exceptions import (
    PhotoStorageError,
    PhotoStorageNotConfiguredError,
)
from app.application.ports import PhotoStorage, StoredPhoto
from app.infrastructure.config import Settings

logger = logging.getLogger(__name__)

ENV_PATTERN = re.compile(r"[a-z0-9-]{1,20}")
ALLOWED_FORMATS = ["jpg", "png", "webp"]
INCOMING_TRANSFORMATION = {"angle": "exif", "flags": "force_strip"}
TIMEOUT_SECONDS = 30
DELETED_RESULTS = {"ok", "not found"}
LIST_PAGE_SIZE = 500


@dataclass(frozen=True)
class ListedImage:
    public_id: str
    created_at: str | None


def photo_folder(env: str) -> str:
    return f"pet-adoption/{env}"


class CloudinaryPhotoStorage:
    def __init__(
        self, cloud_name: str, api_key: str, api_secret: SecretStr, folder: str
    ) -> None:
        self.cloud_name = cloud_name
        self.api_key = api_key
        self.api_secret = api_secret
        self.folder = folder

    def upload(self, content: bytes, key: str) -> StoredPhoto:
        public_id = f"{self.folder}/{key}"
        result = self._call(
            cloudinary.uploader.upload,
            content,
            public_id=public_id,
            resource_type="image",
            overwrite=False,
            allowed_formats=ALLOWED_FORMATS,
            transformation=dict(INCOMING_TRANSFORMATION),
        )
        if result.get("existing"):
            raise PhotoStorageError
        url, returned_id = result.get("secure_url"), result.get("public_id")
        if returned_id != public_id:
            if isinstance(returned_id, str):
                self._discard_unexpected(returned_id)
            raise PhotoStorageError
        if not isinstance(url, str):
            self._discard_unexpected(public_id)
            raise PhotoStorageError
        return StoredPhoto(url=url, public_id=public_id)

    def delete(self, public_id: str) -> None:
        if not public_id.startswith(f"{self.folder}/"):
            raise PhotoStorageError
        result = self._call(
            cloudinary.uploader.destroy,
            public_id,
            resource_type="image",
            invalidate=True,
        )
        if result.get("result") not in DELETED_RESULTS:
            raise PhotoStorageError

    def list_images(self) -> tuple[list[ListedImage], int]:
        images: list[ListedImage] = []
        cursors: set[str] = set()
        cursor: str | None = None
        pages = 0
        while True:
            options: dict[str, Any] = {
                "resource_type": "image",
                "type": "upload",
                "prefix": f"{self.folder}/",
                "max_results": LIST_PAGE_SIZE,
            }
            if cursor is not None:
                options["next_cursor"] = cursor
            page = self._call(cloudinary.api.resources, **options)
            pages += 1
            resources = page.get("resources")
            if not isinstance(resources, list):
                raise PhotoStorageError
            for resource in resources:
                if not isinstance(resource, dict) or not isinstance(
                    resource.get("public_id"), str
                ):
                    raise PhotoStorageError
                created_at = resource.get("created_at")
                images.append(
                    ListedImage(
                        public_id=resource["public_id"],
                        created_at=created_at if isinstance(created_at, str) else None,
                    )
                )
            cursor = page.get("next_cursor")
            if cursor is None:
                return images, pages
            if not isinstance(cursor, str) or not cursor or cursor in cursors:
                raise PhotoStorageError
            cursors.add(cursor)

    def _discard_unexpected(self, public_id: str) -> None:
        try:
            self.delete(public_id)
        except PhotoStorageError:
            logger.warning("Orphaned photo left in storage: public_id=%s", public_id)

    def _call(self, operation: Any, *args: Any, **options: Any) -> dict[str, Any]:
        try:
            result = operation(
                *args,
                timeout=TIMEOUT_SECONDS,
                cloud_name=self.cloud_name,
                api_key=self.api_key,
                api_secret=self.api_secret.get_secret_value(),
                **options,
            )
        except CloudinaryError as exc:
            raise PhotoStorageError from exc
        if not isinstance(result, dict):
            raise PhotoStorageError
        return result


class UnconfiguredPhotoStorage:
    def upload(self, content: bytes, key: str) -> StoredPhoto:
        raise PhotoStorageNotConfiguredError

    def delete(self, public_id: str) -> None:
        raise PhotoStorageNotConfiguredError


def photo_storage_from_settings(settings: Settings) -> PhotoStorage:
    cloud_name = (settings.cloudinary_cloud_name or "").strip()
    api_key = (settings.cloudinary_api_key or "").strip()
    secret = settings.cloudinary_api_secret
    if (
        not cloud_name
        or not api_key
        or secret is None
        or not secret.get_secret_value().strip()
        or not ENV_PATTERN.fullmatch(settings.env)
    ):
        return UnconfiguredPhotoStorage()
    return CloudinaryPhotoStorage(
        cloud_name, api_key, secret, photo_folder(settings.env)
    )
