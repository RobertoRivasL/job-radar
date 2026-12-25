import hashlib
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DB_PATH = ROOT / "data" / "llm_cache.db"


def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS llm_cache (
            cache_key TEXT PRIMARY KEY,
            portal TEXT NOT NULL,
            id_externo TEXT NOT NULL,
            model TEXT NOT NULL,
            prompt_version TEXT NOT NULL,
            content_hash TEXT NOT NULL,
            response_json TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_llm_cache_offer
        ON llm_cache(portal, id_externo)
    """)
    conn.commit()
    return conn


def build_content_hash(offer: dict) -> str:
    payload = {
        "titulo": offer.get("titulo"),
        "descripcion": offer.get("descripcion"),
    }
    serialized = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def build_cache_key(offer: dict, model: str, prompt_version: str) -> str:
    payload = {
        "portal": offer.get("portal"),
        "id_externo": offer.get("id_externo"),
        "titulo": offer.get("titulo"),
        "descripcion": offer.get("descripcion"),
        "model": model,
        "prompt_version": prompt_version,
    }
    serialized = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def cache_get(cache_key: str):
    with connect() as conn:
        row = conn.execute(
            "SELECT response_json FROM llm_cache WHERE cache_key = ?",
            (cache_key,),
        ).fetchone()
    if row is None:
        return None
    return json.loads(row[0])


def cache_set(
    cache_key: str,
    offer: dict,
    model: str,
    prompt_version: str,
    content_hash: str,
    response: dict,
):
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO llm_cache (
                cache_key, portal, id_externo, model,
                prompt_version, content_hash, response_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(cache_key)
            DO UPDATE SET
                response_json = excluded.response_json,
                updated_at = CURRENT_TIMESTAMP
            """,
            (
                cache_key,
                str(offer.get("portal") or "desconocido"),
                str(offer.get("id_externo") or "desconocido"),
                model,
                prompt_version,
                content_hash,
                json.dumps(response, ensure_ascii=False),
            ),
        )
