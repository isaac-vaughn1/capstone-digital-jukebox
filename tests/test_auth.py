from capstone_digital_jukebox.auth import make_token, read_token


def signup(client, **changes):
    body = {"username": "fan1", "email": "fan1@test.com", "password": "secret123", "role": "patron"}
    body.update(changes)
    return client.post("/auth/signup", json=body)


# tokens
def test_token_round_trip():
    assert read_token(make_token(7)) == 7

def test_tampered_token_rejected():
    user_id, expires, sig = make_token(7).split(".")
    assert read_token(f"8.{expires}.{sig}") is None

def test_expired_token_rejected():
    assert read_token(make_token(7, now=0)) is None

def test_garbage_token_rejected():
    assert read_token("not-a-token") is None


# signup
def test_signup_patron(client):
    response = signup(client)
    assert response.status_code == 201
    data = response.json()
    assert data["user"]["role"] == "patron"
    assert data["venue"] is None
    assert data["token"]
    assert "password_hash" not in data["user"]

def test_signup_owner_makes_pending_venue(client):
    response = signup(client, username="boss", email="boss@test.com", role="owner", venue_name="New Bar")
    assert response.status_code == 201
    assert response.json()["venue"]["status"] == "pending_verification"

def test_signup_owner_needs_venue_name(client):
    assert signup(client, role="owner").status_code == 422

def test_signup_cannot_be_admin(client):
    assert signup(client, role="admin").status_code == 422

def test_signup_duplicate_username(client):
    signup(client)
    assert signup(client, email="other@test.com").status_code == 409

def test_signup_duplicate_email(client):
    signup(client)
    assert signup(client, username="someone_else").status_code == 409


# login / me
def test_login_success(client):
    signup(client)
    response = client.post("/auth/login", json={"username": "fan1", "password": "secret123"})
    assert response.status_code == 200
    assert response.json()["user"]["username"] == "fan1"

def test_login_wrong_password(client):
    signup(client)
    response = client.post("/auth/login", json={"username": "fan1", "password": "nope123"})
    assert response.status_code == 401

def test_login_unknown_user(client):
    response = client.post("/auth/login", json={"username": "ghost", "password": "secret123"})
    assert response.status_code == 401

def test_me_needs_token(client):
    assert client.get("/auth/me").status_code == 401

def test_me_with_token(client):
    token = signup(client).json()["token"]
    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["user"]["username"] == "fan1"
