"""The I/O layer: bytes <-> Python dict, for every supported media type.

Only this file knows about JSON, XML and YAML. The rest of the app works with dicts and
Pydantic models (Unit 03 idea: keep one concern in one module).
"""
import json

import xmltodict
import yaml
from defusedxml import ElementTree as SafeET
from defusedxml.common import DefusedXmlException
from fastapi import HTTPException
from fastapi.responses import Response

JSON, XML, YAML = "application/json", "application/xml", "application/yaml"
ALIASES = {"text/xml": XML, "application/x-yaml": YAML, "text/yaml": YAML}
SUPPORTED = (JSON, XML, YAML)


def media_type(header: str | None) -> str:
    """'application/json; charset=utf-8' -> 'application/json'"""
    mt = (header or "").split(";")[0].strip().lower()
    return ALIASES.get(mt, mt)


# ---------------------------------------------------------------- deserialize
def parse_body(raw: bytes, content_type: str | None, root: str = "book"):
    """Request body (bytes) -> Python object. 415 = unknown format, 400 = broken body."""
    ct = media_type(content_type)
    if ct not in SUPPORTED:
        raise HTTPException(415, detail=f"Unsupported Content-Type '{ct or 'missing'}'. "
                                        f"Use one of: {', '.join(SUPPORTED)}")
    try:
        if ct == JSON:
            return json.loads(raw)
        if ct == YAML:
            # never yaml.load(): it can build any Python object
            return yaml.safe_load(raw)
        # security guard: no DTD, no entities (billion laughs, XXE)
        SafeET.fromstring(raw, forbid_dtd=True)
        doc = xmltodict.parse(raw)
        if isinstance(doc, dict) and len(doc) == 1:
            return doc.get(root, doc)          # <book>...</book> -> {...}
        return doc
    except DefusedXmlException:
        raise HTTPException(400, detail="XML with DTD or entities is not allowed")
    except Exception as e:                     # broken JSON, XML or YAML
        raise HTTPException(400, detail=f"Body is not valid {ct}: {e}")


# ---------------------------------------------------------------- serialize
def negotiate(accept: str | None) -> str:
    """Choose the response format from the Accept header. 406 if nothing fits."""
    if not accept:
        return JSON
    choices = []
    for k, part in enumerate(accept.split(",")):
        mt, *params = [x.strip() for x in part.split(";")]
        q = 1.0
        for prm in params:
            if prm.startswith("q="):
                q = float(prm[2:] or 0)
        choices.append((-q, k, ALIASES.get(mt.lower(), mt.lower())))
    for _, _, mt in sorted(choices):           # highest q first, then header order
        if mt in SUPPORTED:
            return mt
        if mt in ("*/*", "application/*"):
            return JSON                        # curl and browsers send */*
    raise HTTPException(406, detail=f"Not Acceptable. This API produces: "
                                    f"{', '.join(SUPPORTED)}")


def render(data, accept: str, root: str = "book", status_code: int = 200) -> Response:
    """Python object -> HTTP response in the negotiated format."""
    if accept == XML:
        if isinstance(data, list):             # list -> <books><book/>...</books>
            body = xmltodict.unparse({root + "s": {root: data}}, pretty=True)
        else:
            body = xmltodict.unparse({root: data}, pretty=True)
    elif accept == YAML:
        body = yaml.safe_dump(data, sort_keys=False, allow_unicode=True)
    else:
        body = json.dumps(data, ensure_ascii=False)
    return Response(content=body, media_type=accept, status_code=status_code)
