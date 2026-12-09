"""
Read-only view of the service's OWN database (database per service): tables, columns, row count, rows.
Used by the "Base de données" menu of the web interface, through the gateway (API key required).
Table names come from the database itself (never from the client), so no SQL can be injected.
"""
from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder
from sqlalchemy import MetaData, Table, func, inspect, select, text


SECRET_COLUMNS = {"password_hash"}          # même un admin ne lit pas les hashes dans la vue de la base


def mask(row: dict) -> dict:
    return {k: ("[masked]" if k in SECRET_COLUMNS and v is not None else v) for k, v in row.items()}


def describe(engine, service: str, table: str | None, limit: int, offset: int) -> dict:
    insp = inspect(engine)
    names = insp.get_table_names()
    if table and table not in names:
        raise HTTPException(404, f"Table '{table}' not found in the {service} database")
    tables = []
    with engine.connect() as conn:
        for name in names:
            if table and name != table:
                continue
            t = Table(name, MetaData(), autoload_with=conn)
            primary = {c.name for c in t.primary_key.columns}
            count = conn.scalar(select(func.count()).select_from(t))
            rows = conn.execute(select(t).order_by(*t.primary_key.columns).limit(limit).offset(offset))
            tables.append({
                "name": name,
                "count": count,
                "columns": [{"name": c.name, "type": str(c.type), "nullable": bool(c.nullable),
                             "primary_key": c.name in primary} for c in t.columns],
                "rows": [mask(r) for r in jsonable_encoder([dict(r) for r in rows.mappings()])],
            })
        size = None
        if engine.dialect.name == "postgresql":
            size = conn.scalar(text("SELECT pg_size_pretty(pg_database_size(current_database()))"))
    return {"service": service, "dialect": engine.dialect.name, "database": engine.url.database,
            "host": engine.url.host, "size": size, "limit": limit, "offset": offset, "tables": tables}
