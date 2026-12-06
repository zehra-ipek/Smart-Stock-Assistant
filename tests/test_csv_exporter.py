"""Focused unit tests for the two STOKITO CSV export functions.

Run with: python -m pytest -q tests/test_csv_exporter.py
"""
import csv
from pathlib import Path
from types import SimpleNamespace

from csv_exporter import export_inventory_csv, export_sales_csv


def _product(*, sku="PRD-001", name="Filtre Kahve 250G", stock=11,
             low_stock_limit=5, target_stock=25, selling_price=180.0,
             purchase_price=110.0, category="İçecek"):
    return SimpleNamespace(
        sku=sku,
        name=name,
        category=category,
        stock=stock,
        low_stock_limit=low_stock_limit,
        target_stock=target_stock,
        selling_price=selling_price,
        purchase_price=purchase_price,
        is_low_stock=stock <= low_stock_limit,
    )


def test_inventory_export_writes_headers_and_inventory_values(tmp_path):
    output = tmp_path / "inventory.csv"
    result = export_inventory_csv([_product()], output)

    assert result == output
    assert output.exists()
    raw = output.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf")  # UTF-8 BOM for spreadsheet compatibility

    with output.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.reader(stream, delimiter=";"))

    assert rows[0][0:4] == ["SKU", "Product", "Category", "Stock"]
    assert rows[1][0:4] == ["PRD-001", "Filtre Kahve 250G", "İçecek", "11"]
    assert rows[1][8] == "NORMAL"
    assert rows[1][9] == "1210.00"


def test_sales_export_writes_receipt_and_line_item_values(tmp_path):
    output = tmp_path / "sales.csv"
    item = SimpleNamespace(
        product_name="Filtre Kahve 250G",
        quantity=1,
        unit_price=180.0,
        line_total=180.0,
    )
    sale = SimpleNamespace(
        id=1,
        created_at="2026-12-06 12:23:59",
        cashier_id=1,
        total_amount=180.0,
        items=[item],
    )

    export_sales_csv([sale], output)
    with output.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.reader(stream, delimiter=";"))

    assert rows[0] == [
        "Receipt ID", "Date", "Cashier ID", "Product", "Quantity",
        "Unit Price (TL)", "Line Total (TL)", "Sale Total (TL)",
    ]
    assert rows[1] == [
        "1", "2026-12-06 12:23:59", "1", "Filtre Kahve 250G", "1",
        "180.00", "180.00", "180.00",
    ]


def test_empty_inventory_and_sales_exports_still_write_headers(tmp_path):
    inventory = tmp_path / "empty_inventory.csv"
    sales = tmp_path / "empty_sales.csv"

    export_inventory_csv([], inventory)
    export_sales_csv([], sales)

    for path in (inventory, sales):
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.reader(stream, delimiter=";"))
        assert len(rows) == 1
        assert len(rows[0]) > 1
