"""Unit tests of the business rule. Run: docker compose exec events-api pytest -q tests/test_rules.py"""
from datetime import date, timedelta

from app.rules import registration_problem

TODAY = date(2026, 11, 4)
NEXT_WEEK = TODAY + timedelta(days=7)


# ---------- GIVEN ----------
def test_accepted():
    assert registration_problem(30, 10, False, NEXT_WEEK, TODAY) is None


def test_full():
    assert registration_problem(30, 30, False, NEXT_WEEK, TODAY) == "Event is full"


# ---------- CP3 DONE: the 3 tests (one assert each) ----------
def test_already_registered():
    assert registration_problem(30, 10, True, NEXT_WEEK, TODAY) == "Student already registered"


def test_event_over():
    assert registration_problem(30, 10, False, TODAY - timedelta(days=1), TODAY) == "Event is over"


def test_last_place_is_accepted():
    assert registration_problem(30, 29, False, NEXT_WEEK, TODAY) is None   # edge case: 29/30 -> one place left
