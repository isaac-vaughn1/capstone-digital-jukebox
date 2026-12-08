from capstone_digital_jukebox.auth import make_token
from capstone_digital_jukebox.queries import accounts


def login_as(db, role):
    user_id = accounts.create_user(db, role, f"{role}@test.com", "x", role=role)
    return {"Authorization": f"Bearer {make_token(user_id)}"}


def test_admin_approves_venue(client, db):
    _, pending_id = accounts.create_owner_with_venue(db, "new", "new@test.com", "x", "New Bar")
    headers = login_as(db, "admin")

    pending = client.get("/admin/venues/pending", headers=headers).json()
    assert [v["venue_id"] for v in pending] == [pending_id]
    assert pending[0]["owner_username"] == "new"

    response = client.post(f"/admin/venues/{pending_id}/approve", headers=headers)
    assert response.status_code == 200
    assert response.json()["status"] == "idle"
    assert client.get("/admin/venues/pending", headers=headers).json() == []

def test_admin_rejects_venue(client, db):
    _, pending_id = accounts.create_owner_with_venue(db, "new", "new@test.com", "x", "New Bar")
    response = client.post(f"/admin/venues/{pending_id}/reject", headers=login_as(db, "admin"))
    assert response.json()["status"] == "rejected"

def test_approve_twice_conflict(client, db):
    _, pending_id = accounts.create_owner_with_venue(db, "new", "new@test.com", "x", "New Bar")
    headers = login_as(db, "admin")
    client.post(f"/admin/venues/{pending_id}/approve", headers=headers)
    assert client.post(f"/admin/venues/{pending_id}/approve", headers=headers).status_code == 409

def test_approve_missing_venue(client, db):
    assert client.post("/admin/venues/9999/approve", headers=login_as(db, "admin")).status_code == 404

def test_admin_routes_need_login(client):
    assert client.get("/admin/venues/pending").status_code == 401

def test_patron_cannot_use_admin_routes(client, db):
    assert client.get("/admin/venues/pending", headers=login_as(db, "patron")).status_code == 403

def test_owner_cannot_use_admin_routes(client, db):
    assert client.get("/admin/venues/pending", headers=login_as(db, "owner")).status_code == 403
