"""
tests/test_project.py - Week 12: COVID-19 checks that need no internet and no API key.

Run them from the CST1510_CW2 folder:  python -m pytest
"""

from contextlib import closing
from unittest.mock import patch

import bcrypt
import pandas as pd
import pytest
import requests
from openai import OpenAIError

from app_model.ai import MODEL, ask_ai, build_data_summary
from app_model.analytics import CountryComparison, DashboardAnalytics
from app_model.db import connect_database
from app_model.records import (
    add_record, count_records, delete_record, get_all_records,
    initialise_records, search_records, update_record,
)
from app_model.schema import create_user_table
from app_model.users import get_user, login_user, register_user, setup_admin
from fetch_data import KEEP, get_data, tidy_data


def make_db(tmp_path):
    """A fresh, empty database in a temporary folder for each test."""
    conn = connect_database(tmp_path / "test.db")
    create_user_table(conn)
    return conn


def make_records(tmp_path):
    conn = make_db(tmp_path)
    pd.DataFrame({
        "country": ["A", "B"],
        "cases": [100, 300],
        "population": [1000, 2000],
    }).to_sql("records", conn, index=False)
    return conn


# ---- users ---------------------------------------------------------------------

def test_register_then_login(tmp_path):
    with closing(make_db(tmp_path)) as conn:
        assert register_user(conn, "anna", "longenough1")[0] is True
        assert login_user(conn, "anna", "longenough1")[0] is True


def test_wrong_password_is_refused(tmp_path):
    with closing(make_db(tmp_path)) as conn:
        register_user(conn, "anna", "longenough1")
        assert login_user(conn, "anna", "not-the-password")[0] is False


def test_duplicate_username_is_refused(tmp_path):
    with closing(make_db(tmp_path)) as conn:
        register_user(conn, "anna", "longenough1")
        assert register_user(conn, "ANNA", "longenough1")[0] is False


def test_password_is_not_stored_as_plain_text(tmp_path):
    with closing(make_db(tmp_path)) as conn:
        register_user(conn, "anna", "longenough1")
        hashed = get_user(conn, "anna")[2]
        assert "longenough1" not in hashed
        assert bcrypt.checkpw(b"longenough1", hashed.encode("utf-8"))


def test_password_length(tmp_path):
    with closing(make_db(tmp_path)) as conn:
        assert not register_user(conn, "anna", "short")[0]
        assert not register_user(conn, "anna", "é" * 37)[0]
        assert register_user(conn, "anna", "longenough1")[0]
        assert not login_user(conn, "anna", "x" * 73)[0]


# ---- data ----------------------------------------------------------------------

def test_add_update_delete(tmp_path):
    with closing(make_records(tmp_path)) as conn:
        add_record(conn, {"country": "C", "cases": 20, "population": 100})
        assert count_records(conn) == 3
        result = search_records(conn, "country", "C")
        assert result["country"].tolist() == ["C"]
        row_id = int(result.iloc[0]["row_id"])

        assert update_record(conn, row_id, "cases", 25) == 1
        assert search_records(conn, "country", "C").iloc[0]["cases"] == 25
        assert delete_record(conn, row_id) == 1
        assert count_records(conn) == 2
        assert search_records(conn, "country", "C").empty


def test_search_finds_a_known_row(tmp_path):
    with closing(make_records(tmp_path)) as conn:
        assert len(search_records(conn, "country", "A")) == 1
        assert search_records(conn, "country", "' OR 1=1 --").empty
        assert count_records(conn) == 2


def test_unknown_column_is_blocked(tmp_path):
    with closing(make_records(tmp_path)) as conn:
        with pytest.raises(ValueError):
            search_records(conn, "cases; DROP TABLE records", "x")
        assert count_records(conn) == 2


def test_invalid_records(tmp_path):
    with closing(make_records(tmp_path)) as conn:
        with pytest.raises(ValueError):
            add_record(conn, {"country": "  ", "cases": 20, "population": 100})
        for cases in [-1, 1.5]:
            with pytest.raises(ValueError):
                update_record(conn, 1, "cases", cases)
        assert get_all_records(conn).iloc[0]["cases"] == 100


def test_first_load_and_restart(tmp_path):
    with closing(make_db(tmp_path)) as conn:
        csv_path = tmp_path / "sample.csv"
        csv_path.write_text("country,cases,population\nA,100,1000\n", encoding="utf-8")
        initialise_records(conn, csv_path)
        assert count_records(conn) == 1

        update_record(conn, 1, "cases", 120)
        initialise_records(conn, csv_path)
        assert get_all_records(conn).iloc[0]["cases"] == 120


# ---- dashboard ----

def test_dashboard_summary(tmp_path):
    with closing(make_records(tmp_path)) as conn:
        summary = DashboardAnalytics(get_all_records(conn)).summary("cases")
        assert summary["average"] == 200
        assert summary["highest"] == 300
        assert summary["above_average"] == 1


def test_cases_per_100k(tmp_path):
    with closing(make_records(tmp_path)) as conn:
        rates = CountryComparison(get_all_records(conn)).compare()
        assert rates.iloc[0]["country"] == "B"
        assert rates.iloc[0]["cases_per_100k"] == 15000

        update_record(conn, 1, "population", 0)
        result = CountryComparison(get_all_records(conn)).compare()
        assert len(result) == 1
        assert result.iloc[0]["country"] == "B"


# ---- API ----

def test_invalid_api_data():
    with pytest.raises(ValueError, match="Missing columns"):
        tidy_data(pd.DataFrame({"country": ["A"]}))
    with pytest.raises(ValueError, match="No valid records"):
        tidy_data(pd.DataFrame(columns=KEEP))


def test_download_errors():
    with patch("fetch_data.requests.get", side_effect=requests.ConnectionError("offline")):
        assert get_data("https://example.com", {}) is None

    with patch("fetch_data.requests.get") as request:
        response = request.return_value
        response.json.side_effect = ValueError("Invalid JSON")
        assert get_data("https://example.com", {}) is None
        response.raise_for_status.assert_called_once()


# ---- AI (no network: a fake client stands in) -----------------------------------

class FakeClient:
    """Pretends to be the AI client and remembers what it was sent."""

    def __init__(self):
        self.sent = None
        self.model = None
        self.chat = self
        self.completions = self

    def create(self, **kwargs):
        self.sent = kwargs["messages"]
        self.model = kwargs["model"]
        message = type("Message", (), {"content": "fake answer"})()
        choice = type("Choice", (), {"message": message})()
        return type("Response", (), {"choices": [choice]})()


def test_summary_mentions_rows_and_columns(tmp_path):
    with closing(make_records(tmp_path)) as conn:
        text = build_data_summary(get_all_records(conn))
        assert "2 rows" in text and "cases" in text
        assert "row_id" not in text


def test_summary_counts_the_categories():
    text = build_data_summary(pd.DataFrame({"continent": ["Asia", "Asia", "Europe"]}))
    counts = " ".join(text.split())
    assert "Asia 2" in counts and "Europe 1" in counts


def test_ask_ai_sends_the_question_and_returns_the_answer():
    client = FakeClient()
    history = [{"role": "user", "content": "Show a summary."}]
    data = pd.DataFrame({"cases": [1, 2]})
    answer = ask_ai("How many rows?", data, history=history, client=client)
    assert answer == "fake answer"
    assert client.model == MODEL
    assert history[0] in client.sent
    assert client.sent[-1] == {"role": "user", "content": "How many rows?"}


def test_ask_ai_without_a_key_does_not_crash():
    data = pd.DataFrame({"cases": [1]})
    assert ask_ai("hi", data) == "No API key found."
    client = FakeClient()
    with patch.object(client, "create", side_effect=OpenAIError("offline")):
        assert "Could not reach" in ask_ai("hi", data, client=client)


# ---- admin ----

def test_admin_first_start(tmp_path, monkeypatch):
    with closing(make_db(tmp_path)) as conn:
        monkeypatch.delenv("CW2_ADMIN_USERNAME", raising=False)
        monkeypatch.delenv("CW2_ADMIN_PASSWORD", raising=False)
        setup_admin(conn)
        assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0

        monkeypatch.setenv("CW2_ADMIN_USERNAME", "Owner")
        monkeypatch.setenv("CW2_ADMIN_PASSWORD", "example-for-test")
        setup_admin(conn)
        owner = get_user(conn, "Owner")
        assert owner[3] == "admin"
        assert login_user(conn, "Owner", "example-for-test")[0]

        monkeypatch.setenv("CW2_ADMIN_PASSWORD", "different-test-value")
        setup_admin(conn)
        assert get_user(conn, "Owner") == owner


def test_admin_name_already_taken(tmp_path, monkeypatch):
    with closing(make_db(tmp_path)) as conn:
        assert register_user(conn, "Anna", "regular-test-user")[0]
        original = get_user(conn, "Anna")
        monkeypatch.setenv("CW2_ADMIN_USERNAME", "anna")
        monkeypatch.setenv("CW2_ADMIN_PASSWORD", "admin-test-value")
        setup_admin(conn)
        assert get_user(conn, "Anna") == original
        assert original[3] == "user"
