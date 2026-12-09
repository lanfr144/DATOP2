"""Checkpoint 1 - the same Python object in 4 formats.

Run:  python demo/serialize_demo.py
"""
import json
import pickle
from datetime import datetime, timezone

import xmltodict
import yaml

book = {"id": 1, "title": "Dune", "author": "Frank Herbert", "price": 12.5,
        "stock": 3, "tags": ["sf", "classic"], "available": True}

# ---- serialize: Python dict -> text or bytes
as_json = json.dumps(book)                                   # str
as_pretty = json.dumps(book, indent=2)                       # str, human friendly
as_yaml = yaml.safe_dump(book, sort_keys=False)              # str
as_xml = xmltodict.unparse({"book": book})                   # str
as_pickle = pickle.dumps(book)                               # bytes (binary, Python only)

for name, data in [("JSON compact", as_json), ("JSON indent=2", as_pretty), ("YAML", as_yaml),
                   ("XML", as_xml), ("pickle", as_pickle)]:
    size = len(data.encode("utf-8")) if isinstance(data, str) else len(data)
    print(f"{name:14} {size:4} bytes  {type(data).__name__}")

# ---- deserialize: text or bytes -> Python dict
print("\nround trip JSON  :", json.loads(as_json) == book)
print("round trip YAML  :", yaml.safe_load(as_yaml) == book)
print("round trip pickle:", pickle.loads(as_pickle) == book)
back = xmltodict.parse(as_xml)["book"]
# XML only knows TEXT: the price comes back as a string
print("round trip XML   :", back == book, "->", back["price"], type(back["price"]).__name__)

# ---- a type JSON does not know
event = {"title": "Open day", "start": datetime(2026, 11, 18, 14, 0, tzinfo=timezone.utc)}
try:
    json.dumps(event)
except TypeError as e:
    print("\nTypeError:", e)
print("with default=str  :", json.dumps(event, default=str))
print("ISO 8601 (better) :", json.dumps({**event, "start": event["start"].isoformat()}))
