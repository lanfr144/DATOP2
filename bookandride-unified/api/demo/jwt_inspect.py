"""Checkpoint 2 - a JWT is SIGNED, not ENCRYPTED: anybody can read it.

Run:  python demo/jwt_inspect.py <token>
"""
import base64
import json
import sys
from datetime import datetime, timezone

token = sys.argv[1] if len(sys.argv) > 1 else input("Paste a token: ").strip()
header, payload, signature = token.split(".")


def decode(part: str) -> dict:
    return json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))


print("HEADER   :", decode(header))
claims = decode(payload)
print("PAYLOAD  :", claims)
for k in ("iat", "exp"):
    if k in claims:
        print(f"  {k} = {datetime.fromtimestamp(claims[k], tz=timezone.utc).isoformat()}")
print("SIGNATURE:", signature[:20], "...  (only the server, with JWT_SECRET, can produce it)")
