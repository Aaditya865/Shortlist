import sqlite3

import pytest

import db
from seed import seed


@pytest.fixture(autouse=True)
def test_database(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATABASE", tmp_path / "test.db")
    db.init_db()


def test_add_update_delete():
    app_id = db.add_application({"company": "  Bosch  "})
    row = db.get_application(app_id)
    assert row["company"] == "Bosch"
    assert row["status"] == "Applied"
    assert row["created_at"] and row["deadline"] is None
    assert db.update_application(app_id, {"company": "Bosch", "role": "Firmware Intern"})
    assert db.get_application(app_id)["role"] == "Firmware Intern"
    assert db.update_status(app_id, "OA")
    assert db.get_application(app_id)["status"] == "OA"
    assert db.delete_application(app_id)
    assert db.get_application(app_id) is None
    assert not db.delete_application(app_id)


@pytest.mark.parametrize("bad", [
    {"company": "  "}, {"source": "Unknown"}, {"status": "Pending"},
    {"deadline": "2026-02-30"},
    {"applied_on": "2026-05-04", "deadline": "2026-05-03"},
])
def test_validation(bad):
    with pytest.raises(ValueError):
        db.add_application({"company": "A", **bad})
    assert db.list_applications() == []


def test_deadline_order_and_boundaries():
    for day in [None, "2026-04-01", "2026-04-06", "2026-04-02", "2026-04-05"]:
        db.add_application({"company": "A", "deadline": day})
    rows = db.list_applications(today="2026-04-02")
    assert [row["days_left"] for row in rows] == [0, 3, 4, -1, None]


def test_search_and_filter():
    db.add_application({"company": "Acme", "role": "FPGA Intern", "status": "Interview"})
    db.add_application({"company": "Acme", "role": "QA"})
    assert len(db.list_applications("ACME")) == 2
    assert len(db.list_applications("fpga", "Interview")) == 1
    assert not db.list_applications("FPGA", "Offer")
    assert not db.list_applications("' OR 1=1 --")


def test_stats_and_empty_database():
    assert db.get_stats()["summary"]["response_rate"] == 0
    for stage in db.STATUSES:
        db.add_application({"company": "Test", "status": stage, "source": "Campus"})
    stats = db.get_stats()
    assert dict(stats["summary"]) == {
        "total": 5, "responses": 4, "response_rate": 80.0, "interviews": 1, "offers": 1
    }
    assert stats["sources"][0]["source"] == "Campus"
    assert stats["sources"][0]["response_rate"] == 80
    assert [row["total"] for row in stats["stages"]] == [1, 1, 1, 1, 1]


def test_seed_is_safe_to_repeat():
    assert seed()
    assert not seed()
    assert db.get_stats()["summary"]["total"] == 15


def test_database_constraints_and_indexes():
    with db.connection() as conn:
        names = {row["name"] for row in conn.execute("PRAGMA index_list(applications)")}
        assert {"idx_applications_status", "idx_applications_deadline"} <= names
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO applications(company, status) VALUES ('X', 'Unknown')")
