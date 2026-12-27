"""SQLite repository for a small persistent inventory application."""
import sqlite3
from pathlib import Path

DEFAULT_DB = Path(__file__).with_name("inventory.db")


class InsufficientStockError(Exception):
    pass


class InactiveProductError(Exception):
    pass


class InventoryRepository:
    def __init__(self, db_path=DEFAULT_DB):
        self.db_path = str(db_path)
        self.initialize()

    def connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def initialize(self):
        schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
        with self.connect() as conn:
            conn.executescript(schema)

    def seed(self):
        """Insert five fictional products only when the inventory is empty."""
        rows = [
            ("P101", "Notebook", 45.00, 40),
            ("P102", "Ball Pen", 10.00, 100),
            ("P103", "USB Drive 32GB", 399.00, 15),
            ("P104", "Scientific Calculator", 650.00, 8),
            ("P105", "A4 Paper Pack", 220.00, 25),
        ]
        with self.connect() as conn:
            count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
            if count == 0:
                conn.executemany(
                    "INSERT INTO products (product_id, name, price, quantity) VALUES (?, ?, ?, ?)",
                    rows,
                )

    def create_product(self, product_id, name, price, quantity):
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO products (product_id, name, price, quantity) VALUES (?, ?, ?, ?)",
                (product_id, name, price, quantity),
            )

    def list_products(self, include_inactive=False):
        sql = "SELECT product_id, name, price, quantity, active FROM products"
        if not include_inactive:
            sql += " WHERE active = ?"
            params = (1,)
        else:
            params = ()
        sql += " ORDER BY product_id"
        with self.connect() as conn:
            return [dict(row) for row in conn.execute(sql, params).fetchall()]

    def update_product(self, product_id, name, price):
        with self.connect() as conn:
            cur = conn.execute(
                "UPDATE products SET name = ?, price = ? WHERE product_id = ? AND active = 1",
                (name, price, product_id),
            )
            if cur.rowcount == 0:
                raise KeyError(f"Active product not found: {product_id}")

    def delete_product(self, product_id):
        """Soft delete preserves stock-movement history and foreign-key integrity."""
        with self.connect() as conn:
            cur = conn.execute(
                "UPDATE products SET active = 0 WHERE product_id = ? AND active = 1",
                (product_id,),
            )
            if cur.rowcount == 0:
                raise KeyError(f"Active product not found: {product_id}")

    def sell(self, product_id, quantity, note=""):
        if quantity <= 0:
            raise ValueError("Sale quantity must be greater than zero")
        conn = self.connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            cur = conn.execute(
                """UPDATE products
                   SET quantity = quantity - ?
                   WHERE product_id = ? AND active = 1 AND quantity >= ?""",
                (quantity, product_id, quantity),
            )
            if cur.rowcount == 0:
                product = conn.execute(
                    "SELECT quantity, active FROM products WHERE product_id = ?",
                    (product_id,),
                ).fetchone()
                if product is None:
                    raise KeyError(f"Product not found: {product_id}")
                if not product["active"]:
                    raise InactiveProductError(product_id)
                raise InsufficientStockError(
                    f"Requested {quantity}; available {product['quantity']}"
                )
            conn.execute(
                """INSERT INTO stock_movements
                   (product_id, movement_type, quantity, note)
                   VALUES (?, 'SALE', ?, ?)""",
                (product_id, quantity, note),
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def restock(self, product_id, quantity, note=""):
        if quantity <= 0:
            raise ValueError("Restock quantity must be greater than zero")
        with self.connect() as conn:
            cur = conn.execute(
                "UPDATE products SET quantity = quantity + ? WHERE product_id = ? AND active = 1",
                (quantity, product_id),
            )
            if cur.rowcount == 0:
                raise KeyError(f"Active product not found: {product_id}")
            conn.execute(
                """INSERT INTO stock_movements
                   (product_id, movement_type, quantity, note)
                   VALUES (?, 'RESTOCK', ?, ?)""",
                (product_id, quantity, note),
            )

    def sales_totals(self):
        """Return every product, including products that have never been sold."""
        sql = """
            SELECT p.product_id, p.name,
                   COALESCE(SUM(CASE WHEN m.movement_type = 'SALE'
                                     THEN m.quantity ELSE 0 END), 0) AS total_sold
            FROM products AS p
            LEFT JOIN stock_movements AS m ON m.product_id = p.product_id
            GROUP BY p.product_id, p.name
            ORDER BY p.product_id
        """
        with self.connect() as conn:
            return [dict(row) for row in conn.execute(sql).fetchall()]

    def get_product(self, product_id):
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM products WHERE product_id = ?", (product_id,)
            ).fetchone()
            return dict(row) if row else None

    def get_movements(self):
        with self.connect() as conn:
            return [dict(row) for row in conn.execute(
                "SELECT * FROM stock_movements ORDER BY movement_id"
            ).fetchall()]
