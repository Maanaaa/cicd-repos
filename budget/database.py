"""Stockage SQLite des transactions et des budgets."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path

from budget.models import Budget, Category, Transaction

DEFAULT_DB_PATH = Path("data/budgetly.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    label TEXT NOT NULL,
    amount REAL NOT NULL,
    category TEXT NOT NULL,
    tags TEXT DEFAULT '',
    UNIQUE(date, label, amount)
);
CREATE TABLE IF NOT EXISTS budgets (
    category TEXT PRIMARY KEY,
    monthly_limit REAL NOT NULL
);
"""

SORTABLE_COLUMNS = {"date", "label", "amount", "category"}


class Database:
    def __init__(self, path: Path | str = DEFAULT_DB_PATH):
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(SCHEMA)

    @contextmanager
    def _tx(self):
        try:
            yield self._conn
            self._conn.commit()
        except Exception:
            self._conn.rollback()
            raise

    def close(self) -> None:
        self._conn.close()

    # --- transactions -------------------------------------------------

    def add_transactions(self, transactions: list[Transaction]) -> int:
        """Ajoute les transactions, ignore les doublons. Renvoie le nombre ajouté."""
        added = 0
        with self._tx() as conn:
            for t in transactions:
                cur = conn.execute(
                    "INSERT OR IGNORE INTO transactions (date, label, amount, category, tags) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (t.date.isoformat(), t.label, t.amount, t.category.value, ",".join(t.tags)),
                )
                added += cur.rowcount
        return added

    def list_transactions(
        self,
        month: str | None = None,
        category: Category | None = None,
        search: str | None = None,
        order_by: str = "date",
        descending: bool = True,
    ) -> list[Transaction]:
        if order_by not in SORTABLE_COLUMNS:
            order_by = "date"
        query = "SELECT * FROM transactions WHERE 1=1"
        params: list = []
        if month:
            query += " AND substr(date, 1, 7) = ?"
            params.append(month)
        if category:
            query += " AND category = ?"
            params.append(category.value)
        if search:
            query += " AND label LIKE ?"
            params.append(f"%{search}%")
        query += f" ORDER BY {order_by} {'DESC' if descending else 'ASC'}"
        rows = self._conn.execute(query, params).fetchall()
        return [_row_to_transaction(r) for r in rows]

    def update_category(self, transaction_id: int, category: Category) -> None:
        with self._tx() as conn:
            conn.execute(
                "UPDATE transactions SET category = ? WHERE id = ?",
                (category.value, transaction_id),
            )

    def delete_transaction(self, transaction_id: int) -> None:
        with self._tx() as conn:
            conn.execute("DELETE FROM transactions WHERE id = ?", (transaction_id,))

    def delete_all(self) -> None:
        with self._tx() as conn:
            conn.execute("DELETE FROM transactions")

    def months(self) -> list[str]:
        rows = self._conn.execute(
            "SELECT DISTINCT substr(date, 1, 7) AS m FROM transactions ORDER BY m DESC"
        ).fetchall()
        return [r["m"] for r in rows]

    # --- budgets ------------------------------------------------------

    def set_budget(self, budget: Budget) -> None:
        with self._tx() as conn:
            conn.execute(
                "INSERT INTO budgets (category, monthly_limit) VALUES (?, ?) "
                "ON CONFLICT(category) DO UPDATE SET monthly_limit = excluded.monthly_limit",
                (budget.category.value, budget.monthly_limit),
            )

    def remove_budget(self, category: Category) -> None:
        with self._tx() as conn:
            conn.execute("DELETE FROM budgets WHERE category = ?", (category.value,))

    def list_budgets(self) -> list[Budget]:
        rows = self._conn.execute("SELECT * FROM budgets ORDER BY category").fetchall()
        return [Budget(Category(r["category"]), r["monthly_limit"]) for r in rows]


def _row_to_transaction(row: sqlite3.Row) -> Transaction:
    return Transaction(
        id=row["id"],
        date=date.fromisoformat(row["date"]),
        label=row["label"],
        amount=row["amount"],
        category=Category(row["category"]),
        tags=[t for t in (row["tags"] or "").split(",") if t],
    )
