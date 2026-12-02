import json
import sqlite3
from pathlib import Path
from typing import Any


class OrderStore:
    def __init__(self, db_path: str):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS orders (
                    id TEXT PRIMARY KEY,
                    charge_id TEXT,
                    status TEXT NOT NULL,
                    paid INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    data_json TEXT NOT NULL
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_orders_charge_id ON orders(charge_id)")

    def save(self, order: dict[str, Any]) -> dict[str, Any]:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO orders (id, charge_id, status, paid, created_at, data_json)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    charge_id = excluded.charge_id,
                    status = excluded.status,
                    paid = excluded.paid,
                    data_json = excluded.data_json
                """,
                (
                    order["id"],
                    order.get("charge_id"),
                    order["status"],
                    1 if order.get("paid") else 0,
                    order["created_at"],
                    json.dumps(order),
                ),
            )
        return order

    def get(self, order_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT data_json FROM orders WHERE id = ?", (order_id,)).fetchone()
            return json.loads(row["data_json"]) if row else None

    def get_by_charge_id(self, charge_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT data_json FROM orders WHERE charge_id = ? ORDER BY created_at DESC LIMIT 1",
                (charge_id,),
            ).fetchone()
            return json.loads(row["data_json"]) if row else None

    def list_recent(self, limit: int = 25) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT data_json FROM orders ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [json.loads(r["data_json"]) for r in rows]
