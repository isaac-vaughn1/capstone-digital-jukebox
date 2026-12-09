import os
os.environ["MUSIC_PROVIDER"] = "fake"  # tests never call spotify, whatever .env says

import pytest
from fastapi.testclient import TestClient
from capstone_digital_jukebox.db import connect, create_tables, get_db
from capstone_digital_jukebox.main import app
from capstone_digital_jukebox.queries import accounts, venues
from capstone_digital_jukebox.auth import make_token


@pytest.fixture
def db(tmp_path):
    # A fresh db file for every test and it it will get deleted after
    db = connect(tmp_path / "test.db")
    create_tables(db)
    yield db
    db.close()


@pytest.fixture
def venue_id(db, client):
    # An owner with an approved venue ready to start a session, and the client is logged in as them
    owner_id, venue_id = accounts.create_owner_with_venue(db, "owner", "owner@test.com", "x", "Test Bar")
    venues.set_venue_status(db, venue_id, "idle")
    client.headers["Authorization"] = f"Bearer {make_token(owner_id)}"
    return venue_id


@pytest.fixture
def client(db):
    # Routes use the test db instead of jukebox.db
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()
