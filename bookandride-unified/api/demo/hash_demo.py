"""Checkpoint 1 - why a password hash must be SLOW and SALTED.

Run:  python demo/hash_demo.py
"""
import hashlib
import time

from pwdlib import PasswordHash

password = "Correct-Horse-42"

# 1. a fast hash (WRONG for passwords)
t = time.perf_counter()
for _ in range(100_000):
    hashlib.sha256(password.encode()).hexdigest()
fast = (time.perf_counter() - t) / 100_000
print("sha256      :", hashlib.sha256(password.encode()).hexdigest()[:40], "...")
print(f"              {1 / fast:,.0f} guesses per second on this laptop")
print("              same password -> always the same hash (rainbow tables!)")

# 2. Argon2id (RIGHT): slow on purpose, random salt inside
argon = PasswordHash.recommended()
t = time.perf_counter()
h1 = argon.hash(password)
slow = time.perf_counter() - t
h2 = argon.hash(password)
print("\nargon2id #1 :", h1)
print("argon2id #2 :", h2)
print(f"              {1 / slow:,.0f} guesses per second, and a different hash each time")
print("verify      :", argon.verify(password, h1), "/ wrong password:", argon.verify("correct-horse-42", h1))
