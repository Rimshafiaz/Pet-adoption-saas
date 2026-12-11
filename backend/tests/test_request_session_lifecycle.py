import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event, insert
from sqlalchemy.orm import Session, sessionmaker

from app.api.auth import get_token_claims
from app.infrastructure.persistence import database
from app.infrastructure.persistence.tables import pet_photos
from app.infrastructure.security import TokenClaims
from app.main import app

NEW_PET = {"name": "Bella", "species": "dog", "sex": "female", "size": "medium"}
URL = "https://res.cloudinary.com/demo/image/upload/v1/lifecycle.jpg"


@pytest.fixture
def lifecycle(db: Session, monkeypatch) -> Iterator[tuple[TestClient, list[str]]]:
    connection = db.connection()
    events: list[str] = []

    class RecordingSession(Session):
        def close(self) -> None:
            events.append("session closed")
            super().close()

    monkeypatch.setattr(
        database,
        "SessionLocal",
        sessionmaker(
            bind=connection,
            class_=RecordingSession,
            autoflush=False,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        ),
    )

    def record(conn, cursor, statement, *args) -> None:
        if "FROM pet_photos" in " ".join(statement.split()):
            events.append("photos loaded")

    claims: dict[str, TokenClaims] = {}
    app.dependency_overrides[get_token_claims] = lambda: claims["current"]
    event.listen(connection, "before_cursor_execute", record)
    client = TestClient(app)
    client.login = lambda user_id: claims.update(
        current=TokenClaims(user_id=user_id, email=None)
    )
    try:
        yield client, events
    finally:
        event.remove(connection, "before_cursor_execute", record)
        app.dependency_overrides.clear()


@pytest.fixture
def pet_with_photo(lifecycle, db: Session, make_shelter) -> tuple[uuid.UUID, str]:
    client, _ = lifecycle
    shelter = make_shelter("Lifecycle Shelter")
    client.login(shelter)
    response = client.post("/pets", json=NEW_PET)
    assert response.status_code == 201, response.text
    pet_id = response.json()["id"]
    db.execute(
        insert(pet_photos).values(
            pet_id=pet_id,
            url=URL,
            cloudinary_public_id=f"pet-adoption/test/pets/{pet_id}/lifecycle",
            is_primary=True,
        )
    )
    return shelter, pet_id


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("PATCH", "/pets/{id}", {"name": "Max"}),
        ("POST", "/pets/{id}/archive", None),
        ("GET", "/shelter/pets/{id}", None),
        ("GET", "/shelter/pets", None),
    ],
    ids=["patch-lazy", "archive-lazy", "detail-eager", "list-eager"],
)
def test_photos_load_before_the_request_session_closes(
    lifecycle, pet_with_photo, method, path, body
):
    client, events = lifecycle
    shelter, pet_id = pet_with_photo
    client.login(shelter)
    events.clear()

    response = client.request(method, path.format(id=pet_id), json=body)

    assert response.status_code == 200, response.text
    payload = response.json()
    pet = payload["items"][0] if "items" in payload else payload
    assert pet["primary_photo_url"] == URL
    assert events == ["photos loaded", "session closed"]
