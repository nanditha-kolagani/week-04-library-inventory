"""Command-line interface. Run `python main.py --help` for commands."""
import argparse
from repository import InventoryRepository


def main():
    parser = argparse.ArgumentParser(description="Local SQLite inventory manager")
    parser.add_argument("--db", default="inventory.db", help="SQLite database path")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="Create tables and seed five sample products")
    sub.add_parser("list", help="List active products")
    add = sub.add_parser("add", help="Create a product")
    add.add_argument("id"); add.add_argument("name"); add.add_argument("price", type=float)
    add.add_argument("quantity", type=int)

    upd = sub.add_parser("update", help="Update product name and price")
    upd.add_argument("id"); upd.add_argument("name"); upd.add_argument("price", type=float)

    delete = sub.add_parser("delete", help="Soft-delete a product")
    delete.add_argument("id")

    sale = sub.add_parser("sell", help="Sell stock and create an audit record")
    sale.add_argument("id"); sale.add_argument("quantity", type=int)
    sale.add_argument("--note", default="")

    restock = sub.add_parser("restock", help="Add stock and create an audit record")
    restock.add_argument("id"); restock.add_argument("quantity", type=int)
    restock.add_argument("--note", default="")

    sub.add_parser("report", help="Show total quantities sold per product")
    sub.add_parser("movements", help="Show stock movement audit records")

    args = parser.parse_args()
    repo = InventoryRepository(args.db)

    if args.command == "init":
        repo.seed()
        print(f"Initialized database: {args.db} (seed runs only on an empty inventory)")
    elif args.command == "list":
        for p in repo.list_products():
            print(f'{p["product_id"]}: {p["name"]} | price={p["price"]:.2f} | stock={p["quantity"]}')
    elif args.command == "add":
        repo.create_product(args.id, args.name, args.price, args.quantity)
        print("Product created.")
    elif args.command == "update":
        repo.update_product(args.id, args.name, args.price)
        print("Product updated.")
    elif args.command == "delete":
        repo.delete_product(args.id)
        print("Product soft-deleted; movement history retained.")
    elif args.command == "sell":
        repo.sell(args.id, args.quantity, args.note)
        print("Sale completed and audit record saved.")
    elif args.command == "restock":
        repo.restock(args.id, args.quantity, args.note)
        print("Restock completed and audit record saved.")
    elif args.command == "report":
        for row in repo.sales_totals():
            print(f'{row["product_id"]}: {row["name"]} | total sold={row["total_sold"]}')
    elif args.command == "movements":
        for row in repo.get_movements():
            print(row)


if __name__ == "__main__":
    main()
