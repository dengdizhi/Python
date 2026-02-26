from __future__ import annotations

import argparse
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from typing import Iterable, Optional


@dataclass
class InventoryRecord:
    id: int
    timestamp: str
    item_name: str
    quantity: int
    unit_price: float
    movement_type: str
    partner_type: str
    partner_name: str
    note: str


class InventoryDB:
    def __init__(self, db_path: str = "inventory.db") -> None:
        self.db_path = db_path
        self._ensure_tables()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _ensure_tables(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS stock (
                    item_name TEXT PRIMARY KEY,
                    quantity INTEGER NOT NULL DEFAULT 0
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS movements (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    item_name TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    unit_price REAL NOT NULL DEFAULT 0,
                    movement_type TEXT NOT NULL CHECK(movement_type IN ('IN', 'OUT')),
                    partner_type TEXT NOT NULL CHECK(partner_type IN ('SUPPLIER', 'CUSTOMER')),
                    partner_name TEXT NOT NULL,
                    note TEXT NOT NULL DEFAULT ''
                )
                """
            )

    def add_movement(
        self,
        item_name: str,
        quantity: int,
        unit_price: float,
        movement_type: str,
        partner_type: str,
        partner_name: str,
        note: str = "",
    ) -> None:
        if quantity <= 0:
            raise ValueError("数量必须大于 0")
        if movement_type not in {"IN", "OUT"}:
            raise ValueError("movement_type 必须是 IN 或 OUT")
        if partner_type not in {"SUPPLIER", "CUSTOMER"}:
            raise ValueError("partner_type 必须是 SUPPLIER 或 CUSTOMER")

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        with self._connect() as conn:
            cursor = conn.execute(
                "SELECT quantity FROM stock WHERE item_name = ?", (item_name,)
            )
            row = cursor.fetchone()
            current_qty = int(row["quantity"]) if row else 0

            if movement_type == "OUT" and current_qty < quantity:
                raise ValueError(
                    f"库存不足：商品 {item_name} 当前库存 {current_qty}，无法出库 {quantity}"
                )

            new_qty = current_qty + quantity if movement_type == "IN" else current_qty - quantity

            conn.execute(
                """
                INSERT INTO stock(item_name, quantity)
                VALUES(?, ?)
                ON CONFLICT(item_name) DO UPDATE SET quantity = excluded.quantity
                """,
                (item_name, new_qty),
            )

            conn.execute(
                """
                INSERT INTO movements(
                    timestamp, item_name, quantity, unit_price,
                    movement_type, partner_type, partner_name, note
                ) VALUES(?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    now,
                    item_name,
                    quantity,
                    unit_price,
                    movement_type,
                    partner_type,
                    partner_name,
                    note,
                ),
            )

    def get_stock(self) -> list[tuple[str, int]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT item_name, quantity FROM stock ORDER BY item_name"
            ).fetchall()
            return [(row["item_name"], int(row["quantity"])) for row in rows]

    def get_movements(
        self,
        item_name: Optional[str] = None,
        partner_name: Optional[str] = None,
        limit: int = 50,
    ) -> list[InventoryRecord]:
        query = "SELECT * FROM movements WHERE 1=1"
        params: list[object] = []
        if item_name:
            query += " AND item_name = ?"
            params.append(item_name)
        if partner_name:
            query += " AND partner_name = ?"
            params.append(partner_name)
        query += " ORDER BY id DESC LIMIT ?"
        params.append(limit)

        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
            return [
                InventoryRecord(
                    id=row["id"],
                    timestamp=row["timestamp"],
                    item_name=row["item_name"],
                    quantity=row["quantity"],
                    unit_price=row["unit_price"],
                    movement_type=row["movement_type"],
                    partner_type=row["partner_type"],
                    partner_name=row["partner_name"],
                    note=row["note"],
                )
                for row in rows
            ]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="供应商/客户出入库管理系统")
    parser.add_argument("--db", default="inventory.db", help="SQLite 数据库路径")

    subparsers = parser.add_subparsers(dest="command", required=True)

    move = subparsers.add_parser("move", help="新增一条出入库记录")
    move.add_argument("--item", required=True, help="商品名称")
    move.add_argument("--qty", type=int, required=True, help="数量")
    move.add_argument("--price", type=float, default=0.0, help="单价")
    move.add_argument("--type", choices=["IN", "OUT"], required=True, help="IN 入库 / OUT 出库")
    move.add_argument(
        "--partner-type",
        choices=["SUPPLIER", "CUSTOMER"],
        required=True,
        help="伙伴类型：SUPPLIER 供应商 / CUSTOMER 客户",
    )
    move.add_argument("--partner", required=True, help="伙伴名称")
    move.add_argument("--note", default="", help="备注")

    subparsers.add_parser("stock", help="查看库存")

    history = subparsers.add_parser("history", help="查看出入库历史")
    history.add_argument("--item", help="按商品名称筛选")
    history.add_argument("--partner", help="按伙伴名称筛选")
    history.add_argument("--limit", type=int, default=50, help="返回条数")

    return parser


def print_stock(rows: Iterable[tuple[str, int]]) -> None:
    print("商品\t库存")
    print("-" * 24)
    for item, qty in rows:
        print(f"{item}\t{qty}")


def print_history(records: Iterable[InventoryRecord]) -> None:
    print("ID\t时间\t\t\t商品\t类型\t数量\t伙伴类型\t伙伴\t单价\t备注")
    print("-" * 100)
    for r in records:
        print(
            f"{r.id}\t{r.timestamp}\t{r.item_name}\t{r.movement_type}\t{r.quantity}\t"
            f"{r.partner_type}\t{r.partner_name}\t{r.unit_price:.2f}\t{r.note}"
        )


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    db = InventoryDB(args.db)

    if args.command == "move":
        db.add_movement(
            item_name=args.item,
            quantity=args.qty,
            unit_price=args.price,
            movement_type=args.type,
            partner_type=args.partner_type,
            partner_name=args.partner,
            note=args.note,
        )
        print("记录已保存。")
    elif args.command == "stock":
        print_stock(db.get_stock())
    elif args.command == "history":
        print_history(
            db.get_movements(
                item_name=args.item,
                partner_name=args.partner,
                limit=args.limit,
            )
        )


if __name__ == "__main__":
    main()
