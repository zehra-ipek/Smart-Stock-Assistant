"""CSV export helpers for STOKITO desktop reports."""
import csv
from pathlib import Path


def export_inventory_csv(products, file_path):
    """Export current inventory records to a UTF-8-SIG CSV file."""
    path = Path(file_path)
    with path.open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f, delimiter=';')
        writer.writerow(['SKU', 'Product', 'Category', 'Stock', 'Low Stock Limit',
                         'Target Stock', 'Selling Price (TL)', 'Purchase Price (TL)',
                         'Stock Status', 'Inventory Cost (TL)'])
        for p in products:
            writer.writerow([p.sku, p.name, p.category, p.stock, p.low_stock_limit,
                             p.target_stock, f'{p.selling_price:.2f}',
                             f'{p.purchase_price:.2f}',
                             'LOW STOCK' if p.is_low_stock else 'NORMAL',
                             f'{p.stock * p.purchase_price:.2f}'])
    return path


def export_sales_csv(sales, file_path):
    """Export sale line items (one row per sold product) to CSV."""
    path = Path(file_path)
    with path.open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f, delimiter=';')
        writer.writerow(['Receipt ID', 'Date', 'Cashier ID', 'Product', 'Quantity',
                         'Unit Price (TL)', 'Line Total (TL)', 'Sale Total (TL)'])
        for sale in sales:
            for item in sale.items:
                writer.writerow([sale.id, sale.created_at, sale.cashier_id,
                                 item.product_name, item.quantity,
                                 f'{item.unit_price:.2f}', f'{item.line_total:.2f}',
                                 f'{sale.total_amount:.2f}'])
    return path
