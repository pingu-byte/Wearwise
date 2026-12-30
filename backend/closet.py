# closet.py - the clothes you own, saved in a small database file
import sqlite3
from contextlib import closing
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "data" / "closet.db"


def connect():
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            store TEXT,
            price TEXT,
            image TEXT UNIQUE,
            link TEXT
        )
    """)
    return conn


def add_item(product):
    """product has name, store, price, image and link."""
    with closing(connect()) as conn, conn:
        conn.execute(
            "INSERT OR IGNORE INTO items (name, store, price, image, link) "
            "VALUES (:name, :store, :price, :image, :link)",
            product,
        )


def list_items():
    with closing(connect()) as conn:
        return [dict(row) for row in conn.execute("SELECT * FROM items ORDER BY id DESC")]


def remove_item(item_id):
    with closing(connect()) as conn, conn:
        conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
