# Persistent Library / Inventory CRUD Application

## Project title
**Local Inventory Management System using Python and SQLite**

## Overview
A command-line inventory application backed by a local `inventory.db` SQLite database. It supports product creation, listing, updating, soft deletion, sales, restocking, and an audit trail of stock movements.

## Requirements
- Python 3.9 or later
- No third-party packages (uses Python's built-in `sqlite3`, `argparse`, and `unittest`)

## Folder structure
```text
week-04-library-inventory/
├── schema.sql
├── repository.py
├── main.py
├── inventory.db             # created locally after initialization
├── tests/
│   └── test_repository.py
├── outputs/
│   └── test_output.txt
└── README.md
```

## Setup and execution
Open a terminal in this folder.

```bash
python main.py init
python main.py list
```

Examples:
```bash
python main.py add P106 "Desk Lamp" 499 10
python main.py update P106 "LED Desk Lamp" 549
python main.py sell P101 3 --note "Walk-in sale"
python main.py restock P101 5 --note "Supplier delivery"
python main.py report
python main.py movements
python main.py delete P106
```

Use `python main.py --help` to see all commands. The default database is `inventory.db` beside the program. To use another database, pass `--db path/to/file.db` before the command, for example:
```bash
python main.py --db inventory.db list
```

## Database design
- `products`: product ID (primary key), name, price, quantity, active flag, creation timestamp.
- `stock_movements`: movement ID (primary key), product ID (foreign key), movement type (`SALE` / `RESTOCK`), quantity, note, timestamp.
- Foreign-key enforcement is enabled on every SQLite connection.
- All runtime SQL values are passed through `?` placeholders. No user-supplied value is concatenated into SQL.
- Deletion is a documented **soft delete**: `active` becomes `0`; the product and its movement history remain stored. The normal list hides inactive products.

## Sales report
The report uses a `LEFT JOIN` from products to stock movements and `COALESCE` to return zero for products with no sales. Only `SALE` movements contribute to the total.

## Verification
Run:
```bash
python -m unittest discover -s tests -v
```
The tests verify CRUD and soft deletion, sale audit logging, insufficient-stock atomicity (neither table changes), duplicate primary-key rejection, inclusion of zero-sale products, and persistence after reopening the database.

## Sample data
`init` seeds five fictional products only if the products table is empty: notebook, ball pen, USB drive, scientific calculator, and A4 paper pack. No external dataset is used.

## Observations
1. A successful sale reduces product stock and inserts one `SALE` audit row in the same transaction.
2. An insufficient-stock sale raises an error and rolls back, leaving both products and stock movements unchanged.
3. The sales report includes products with zero sales because it uses a `LEFT JOIN`.

## Limitations
- This is a local, single-user CLI application; it has no web interface or authentication.
- Currency is stored as a floating-point number for this small exercise; production financial systems should use integer minor units (for example, paise).
- There is no supplier, customer, tax, or multi-warehouse module.
