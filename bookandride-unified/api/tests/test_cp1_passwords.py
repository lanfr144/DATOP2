"""Checkpoint 1 - password hashing.   pytest -q tests/test_cp1_passwords.py"""
from bookandride_api.security import hash_password, verify_password


def test_hash_is_not_the_password():
    h = hash_password("Correct-Horse-42")
    assert "Correct-Horse-42" not in h
    assert h.startswith("$argon2id$")


def test_same_password_two_different_hashes():
    assert hash_password("Correct-Horse-42") != hash_password("Correct-Horse-42")   # salt


def test_verify():
    h = hash_password("Correct-Horse-42")
    assert verify_password("Correct-Horse-42", h)
    assert not verify_password("correct-horse-42", h)
