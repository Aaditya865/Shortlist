"""Test web routes with a temporary database and the Flask test client."""
import csv
import io

import pytest

import db


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATABASE", tmp_path / "web.db")
    from app import app
    db.init_db()
    db.add_application({"company": "Acme", "role": "RF Intern", "notes": "=1+1"})
    db.add_application({"company": "Lab B", "status": "OA"})
    with app.test_client() as browser:
        browser.get("/")
        with browser.session_transaction() as session:
            token = session["csrf_token"]
        yield browser, token


def test_rest_status(client):
    browser, token = client
    headers = {"X-CSRF-Token": token}
    result = browser.patch("/api/applications/1", json={"status": "Offer"}, headers=headers)
    assert result.json == {"id": 1, "status": "Offer"}
    assert db.get_stats()["summary"]["offers"] == 1
    assert browser.patch("/api/applications/99", json={"status": "OA"}, headers=headers).status_code == 404


def test_reject_invalid_updates(client):
    browser, token = client
    url = "/api/applications/1"
    assert browser.patch(url, json={"status": "Offer"}).status_code == 400
    for payload in [None, {}, {"status": "Unknown"}, {"status": "OA", "id": 2}]:
        response = browser.patch(url, json=payload, headers={"X-CSRF-Token": token})
        assert response.status_code == 400
    assert db.get_application(1)["status"] == "Applied"


def test_non_javascript_form(client):
    browser, token = client
    result = browser.post("/status/1", data={"csrf_token": token, "status": "Interview"})
    assert result.status_code == 302
    assert db.get_application(1)["status"] == "Interview"


def test_filtered_csv(client):
    browser, _ = client
    response = browser.get("/export.csv?q=rf&status=Applied")
    assert response.mimetype == "text/csv"
    rows = list(csv.DictReader(io.StringIO(response.data.decode("utf-8-sig"))))
    assert len(rows) == 1
    assert rows[0]["company"] == "Acme"
    assert rows[0]["notes"] == "'=1+1"


def test_demo_isolated_from_other_visitors_and_local_db(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATABASE", tmp_path / "personal.db")
    db.init_db()
    db.add_application({"company": "Acme"})
    from app import app
    monkeypatch.setitem(app.config, "PUBLIC_DEMO", True)
    first, second = app.test_client(), app.test_client()
    assert first.get("/health").json["demo"]
    assert b"Acme" not in first.get("/").data
    with first.session_transaction() as session:
        token = session["csrf_token"]
    first.post("/add", data={"csrf_token": token, "company": "Example Visitor"})
    assert b"Example Visitor" in first.get("/export.csv").data
    assert b"Example Visitor" not in second.get("/export.csv").data
    assert db.get_stats()["summary"]["total"] == 1
