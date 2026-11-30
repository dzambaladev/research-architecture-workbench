"""SQLite persistence with transactional relation integrity."""
from __future__ import annotations
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from raw.models import MODEL_BY_KIND, BaseEntity

class SQLiteStore:
    def __init__(self, database: str | Path = ":memory:") -> None:
        self.database = str(database)
        self._connection = sqlite3.connect(self.database)
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._create_schema()

    def _create_schema(self) -> None:
        self._connection.executescript("""
            CREATE TABLE IF NOT EXISTS objects (
                id TEXT PRIMARY KEY,
                kind TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                version INTEGER NOT NULL CHECK(version >= 1),
                status TEXT NOT NULL,
                provenance_json TEXT NOT NULL,
                payload_json TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_objects_kind ON objects(kind);
            CREATE TABLE IF NOT EXISTS relations (
                owner_id TEXT NOT NULL REFERENCES objects(id) ON DELETE CASCADE,
                ordinal INTEGER NOT NULL CHECK(ordinal >= 0),
                target_id TEXT NOT NULL REFERENCES objects(id) ON DELETE RESTRICT,
                relation_type TEXT NOT NULL,
                PRIMARY KEY(owner_id, ordinal),
                CHECK(owner_id <> target_id)
            );
        """)

    @staticmethod
    def _json(value: object) -> str:
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)

    def save(self, entity: BaseEntity) -> BaseEntity:
        kind = entity.KIND
        if kind not in MODEL_BY_KIND or not isinstance(entity, MODEL_BY_KIND[kind]):
            raise TypeError(f"unsupported entity type: {type(entity).__name__}")
        now = datetime.now(timezone.utc)
        with self._connection:
            existing = self._connection.execute(
                "SELECT created_at, version FROM objects WHERE id = ?", (entity.id,)
            ).fetchone()
            created_at = existing["created_at"] if existing else entity.created_at.isoformat()
            version = int(existing["version"]) + 1 if existing else 1

            for ref in entity.relations:
                if ref.target_id == entity.id:
                    raise ValueError("self-relations are not allowed")
                if self._connection.execute(
                    "SELECT 1 FROM objects WHERE id = ?", (ref.target_id,)
                ).fetchone() is None:
                    raise ValueError(f"relation target does not exist: {ref.target_id}")

            saved = entity.model_copy(update={
                "created_at": datetime.fromisoformat(created_at),
                "updated_at": now,
                "version": version,
            })
            data = saved.model_dump(mode="json")
            relations = data.pop("relations")
            common = {key: data.pop(key) for key in (
                "id", "created_at", "updated_at", "version", "status", "provenance"
            )}
            self._connection.execute("""
                INSERT INTO objects
                (id, kind, created_at, updated_at, version, status, provenance_json, payload_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    kind=excluded.kind, updated_at=excluded.updated_at,
                    version=excluded.version, status=excluded.status,
                    provenance_json=excluded.provenance_json,
                    payload_json=excluded.payload_json
            """, (
                common["id"], kind, common["created_at"], common["updated_at"],
                common["version"], common["status"], self._json(common["provenance"]),
                self._json(data),
            ))
            self._connection.execute("DELETE FROM relations WHERE owner_id = ?", (entity.id,))
            self._connection.executemany("""
                INSERT INTO relations(owner_id, ordinal, target_id, relation_type)
                VALUES (?, ?, ?, ?)
            """, [
                (entity.id, index, ref["target_id"], ref["type"])
                for index, ref in enumerate(relations)
            ])
        return saved

    def get(self, object_id: str) -> BaseEntity:
        row = self._connection.execute(
            "SELECT * FROM objects WHERE id = ?", (object_id,)
        ).fetchone()
        if row is None:
            raise KeyError(object_id)
        model = MODEL_BY_KIND.get(row["kind"])
        if model is None:
            raise ValueError(f"unknown stored entity kind: {row['kind']}")
        payload = json.loads(row["payload_json"])
        relation_rows = self._connection.execute("""
            SELECT target_id, relation_type FROM relations
            WHERE owner_id = ? ORDER BY ordinal
        """, (object_id,)).fetchall()
        values = {
            **payload,
            "id": row["id"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "version": row["version"],
            "status": row["status"],
            "provenance": json.loads(row["provenance_json"]),
            "relations": [
                {"target_id": item["target_id"], "type": item["relation_type"]}
                for item in relation_rows
            ],
        }
        return model.model_validate(values)

    def list_by_kind(self, kind: str) -> list[BaseEntity]:
        if kind not in MODEL_BY_KIND:
            raise ValueError(f"unknown entity kind: {kind}")
        rows = self._connection.execute(
            "SELECT id FROM objects WHERE kind = ? ORDER BY id", (kind,)
        ).fetchall()
        return [self.get(row["id"]) for row in rows]

    def delete(self, object_id: str) -> None:
        with self._connection:
            cursor = self._connection.execute("DELETE FROM objects WHERE id = ?", (object_id,))
            if cursor.rowcount == 0:
                raise KeyError(object_id)

    def close(self) -> None:
        self._connection.close()

    def __enter__(self) -> "SQLiteStore":
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self.close()
