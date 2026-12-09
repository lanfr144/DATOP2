"""Write the JSON Schema of BookIn to schemas/book.schema.json (the contract for partners).

Run:  python -m app.export_schema
"""
import json
from pathlib import Path

from .models import BookIn

schema = BookIn.model_json_schema()
schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
schema["$id"] = "https://bookandride.example/schemas/book.schema.json"
out = Path(__file__).resolve().parent.parent / "schemas" / "book.schema.json"
out.write_text(json.dumps(schema, indent=2) + "\n")
print(f"written: {out}")
