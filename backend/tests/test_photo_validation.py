import inspect

import pytest

from app.application.exceptions import PhotoTooLargeError, UnsupportedPhotoTypeError
from app.application.services.photos import (
    MAX_PHOTO_BYTES,
    PhotoService,
    detect_photo_type,
    validate_photo,
)

JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 16
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16
WEBP = b"RIFF\x24\x00\x00\x00WEBPVP8 " + b"\x00" * 8


@pytest.mark.parametrize(
    ("content", "kind"), [(JPEG, "jpeg"), (PNG, "png"), (WEBP, "webp")]
)
def test_real_signatures_are_detected(content, kind):
    assert detect_photo_type(content) == kind
    validate_photo(content)


@pytest.mark.parametrize(
    "content",
    [
        b"",
        b"\xff\xd8",
        b"\x89PNG\r\n",
        b"RIFF\x24\x00\x00\x00WEB",
        b"RIFF\x24\x00\x00\x00WAVEfmt ",
        b"GIF89a" + b"\x00" * 16,
        b"%PDF-1.7\n" + b"\x00" * 16,
        b"<svg xmlns='http://www.w3.org/2000/svg'></svg>",
        b"just text saved as holiday.jpg",
        b"Content-Type: image/jpeg\r\n\r\n" + JPEG,
    ],
)
def test_anything_without_a_real_signature_is_unsupported(content):
    assert detect_photo_type(content) is None
    with pytest.raises(UnsupportedPhotoTypeError):
        validate_photo(content)


def test_signature_decides_the_type_whatever_the_file_claims():
    assert detect_photo_type(PNG) == "png"
    assert detect_photo_type(JPEG) == "jpeg"


def test_service_never_receives_a_filename_or_content_type():
    parameters = inspect.signature(PhotoService.upload).parameters

    assert list(parameters) == ["self", "shelter_id", "pet_id", "content"]


def test_exactly_five_megabytes_is_accepted():
    content = JPEG + b"\x00" * (MAX_PHOTO_BYTES - len(JPEG))

    assert len(content) == MAX_PHOTO_BYTES == 5 * 1024 * 1024
    validate_photo(content)


def test_one_byte_over_five_megabytes_is_too_large():
    content = JPEG + b"\x00" * (MAX_PHOTO_BYTES + 1 - len(JPEG))

    with pytest.raises(PhotoTooLargeError):
        validate_photo(content)


def test_size_is_checked_before_the_signature():
    with pytest.raises(PhotoTooLargeError):
        validate_photo(b"x" * (MAX_PHOTO_BYTES + 1))
