import pymysql
from pymysql.cursors import DictCursor
from domain.models import (
    User,
    Product,
    Sale,
    SaleItem,
    SupplierOrder,
    SupplierOrderItem,
    StockAlert,
)


class MySQLConnectionFactory:
    def __init__(self, host: str, port: int, user: str, password: str, database: str):
        self.params = {
            "host": host,
            "port": port,
            "user": user,
            "password": password,
            "database": database,
            "charset": "utf8mb4",
            "cursorclass": DictCursor,
            "autocommit": False,
        }

    def connect(self):
        return pymysql.connect(**self.params)


class MySQLUserRepository:
    def __init__(self, db: MySQLConnectionFactory):
        self.db = db

    def get_by_id(self, user_id: int) -> User | None:
        with self.db.connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE id = %s", (user_id,))
            row = cur.fetchone()
            return self._map(row) if row else None

    def get_by_email(self, email: str) -> User | None:
        with self.db.connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE email = %s", (email,))
            row = cur.fetchone()
            return self._map(row) if row else None

    def list_by_role(self, role: str) -> list[User]:
        with self.db.connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE role = %s ORDER BY id", (role,))
            return [self._map(r) for r in cur.fetchall()]

    def create(self, user: User) -> User:
        with self.db.connect() as conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO users (full_name, email, password_hash, role, is_active) VALUES (%s,%s,%s,%s,%s)",
                (user.full_name, user.email, user.password_hash, user.role, user.is_active),
            )
            user.id = cur.lastrowid
            conn.commit()
            return user
    def update(self, user: User) -> User:
        with self.db.connect() as conn, conn.cursor() as cur:
            cur.execute(
                """
                UPDATE users
                SET full_name = %s, email = %s, password_hash = %s,
                    is_active = %s
                WHERE id = %s AND role = 'SUPPLIER'
                """,
                (user.full_name, user.email, user.password_hash,
                 user.is_active, user.id),
            )
            if cur.rowcount == 0:
                raise KeyError("Tedarikçi bulunamadı")
            conn.commit()
            return self.get_by_id(user.id)

    def deactivate(self, user_id: int) -> None:
        with self.db.connect() as conn, conn.cursor() as cur:
            cur.execute(
                "UPDATE users SET is_active = FALSE WHERE id = %s AND role = 'SUPPLIER'",
                (user_id,),
            )
            if cur.rowcount == 0:
                raise KeyError("Tedarikçi bulunamadı")
            conn.commit()
    @staticmethod
    def _map(row: dict) -> User:
        return User(
            id=row["id"],
            full_name=row["full_name"],
            email=row["email"],
            password_hash=row["password_hash"],
            role=row["role"],
            is_active=bool(row["is_active"]),
        )


class MySQLProductRepository:
    def __init__(self, db: MySQLConnectionFactory):
        self.db = db

    def get_by_id(self, product_id: int) -> Product | None:
        with self.db.connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT * FROM products WHERE id = %s", (product_id,))
            row = cur.fetchone()
            return self._map(row) if row else None

    def get_by_sku(self, sku: str) -> Product | None:
        with self.db.connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT * FROM products WHERE sku = %s", (sku,))
            row = cur.fetchone()
            return self._map(row) if row else None

    def list_all(self) -> list[Product]:
        with self.db.connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT * FROM products ORDER BY id ASC")
            return [self._map(r) for r in cur.fetchall()]

    def create(self, p: Product) -> Product:
        with self.db.connect() as conn, conn.cursor() as cur:
            cur.execute(
                """INSERT INTO products
                (sku, name, category, stock, selling_price, purchase_price,
                 low_stock_limit, target_stock, reorder_policy, default_supplier_id)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (
                    p.sku, p.name, p.category, p.stock, p.selling_price, p.purchase_price,
                    p.low_stock_limit, p.target_stock, p.reorder_policy, p.default_supplier_id,
                ),
            )
            p.id = cur.lastrowid
            conn.commit()
            return p

    def update(self, p: Product) -> Product:
        with self.db.connect() as conn, conn.cursor() as cur:
            cur.execute(
                """UPDATE products SET
                name=%s, category=%s, stock=%s, selling_price=%s, purchase_price=%s,
                low_stock_limit=%s, target_stock=%s, reorder_policy=%s, default_supplier_id=%s
                WHERE id=%s""",
                (
                    p.name, p.category, p.stock, p.selling_price, p.purchase_price,
                    p.low_stock_limit, p.target_stock, p.reorder_policy, p.default_supplier_id, p.id,
                ),
            )
            conn.commit()
            return p

    @staticmethod
    def _map(row: dict) -> Product:
        return Product(
            id=row["id"],
            sku=row["sku"],
            name=row["name"],
            category=row["category"],
            stock=int(row["stock"]),
            selling_price=float(row["selling_price"]),
            purchase_price=float(row["purchase_price"]),
            low_stock_limit=int(row["low_stock_limit"]),
            target_stock=int(row["target_stock"]),
            reorder_policy=row["reorder_policy"],
            default_supplier_id=row["default_supplier_id"],
        )


class MySQLSaleRepository:
    def __init__(self, db: MySQLConnectionFactory):
        self.db = db

    def create(self, sale: Sale) -> Sale:
        with self.db.connect() as conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO sales (cashier_id, total_amount) VALUES (%s, %s)",
                (sale.cashier_id, sale.total_amount),
            )
            sale.id = cur.lastrowid

            for item in sale.items:
                cur.execute(
                    """INSERT INTO sale_items
                    (sale_id, product_id, quantity, unit_price, unit_cost, line_total)
                    VALUES (%s,%s,%s,%s,%s,%s)""",
                    (
                        sale.id,
                        item.product_id,
                        item.quantity,
                        item.unit_price,
                        item.unit_cost,
                        item.line_total,
                    ),
                )

            conn.commit()
            return sale    
            
    def create_with_stock(self, cashier_id: int, quantities: dict[int, int]) -> tuple[Sale, list[Product]]:
        """Lock products and persist stock and sale in one transaction."""
        with self.db.connect() as conn, conn.cursor() as cur:
            try:
                products = []
                items = []
                for pid, qty in sorted(quantities.items()):
                    if qty <= 0:
                        raise ValueError("Sale quantity must be positive.")
                    cur.execute("SELECT * FROM products WHERE id = %s FOR UPDATE", (pid,))
                    row = cur.fetchone()
                    if row is None:
                        raise KeyError(f"Product not found: {pid}")
                    product = MySQLProductRepository._map(row)
                    if qty > product.stock:
                        raise ValueError(f"Insufficient stock: {product.name}")
                    items.append(SaleItem(product_id=pid, product_name=product.name,
                        quantity=qty, unit_price=product.selling_price,
                        line_total=round(qty * product.selling_price, 2),
                        unit_cost=product.purchase_price))
                    product.stock -= qty
                    products.append(product)
                sale = Sale(id=None, cashier_id=cashier_id,
                    total_amount=round(sum(item.line_total for item in items), 2), items=items)
                cur.execute("INSERT INTO sales (cashier_id, total_amount) VALUES (%s, %s)",
                            (cashier_id, sale.total_amount))
                sale.id = cur.lastrowid
                for product, item in zip(products, items):
                    cur.execute("UPDATE products SET stock = %s WHERE id = %s", (product.stock, product.id))
                    cur.execute("INSERT INTO sale_items (sale_id, product_id, quantity, unit_price, unit_cost, line_total) VALUES (%s,%s,%s,%s,%s,%s)",
                                (sale.id, item.product_id, item.quantity, item.unit_price, item.unit_cost, item.line_total))
                conn.commit()
                return sale, products
            except Exception:
                conn.rollback()
                raise

    def list_all(self) -> list[Sale]:
        with self.db.connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT * FROM sales ORDER BY id DESC")
            sales_rows = cur.fetchall()
            result: list[Sale] = []
            for sr in sales_rows:
                cur.execute(
                    """SELECT si.*, p.name AS product_name
                    FROM sale_items si JOIN products p ON p.id = si.product_id
                    WHERE si.sale_id = %s""",
                    (sr["id"],),
                )
                items = [
                    SaleItem(
                        product_id=ir["product_id"],
                        product_name=ir["product_name"],
                        quantity=int(ir["quantity"]),
                        unit_price=float(ir["unit_price"]),
                        line_total=float(ir["line_total"]),
                        unit_cost=(
                            float(ir["unit_cost"])
                            if ir["unit_cost"] is not None
                            else None
                        ),
                    )
                    for ir in cur.fetchall()
                ]
                result.append(
                    Sale(
                        id=sr["id"],
                        cashier_id=sr["cashier_id"],
                        total_amount=float(sr["total_amount"]),
                        created_at=str(sr["created_at"]),
                        items=items,
                    )
                )
            return result


    def get_product_daily_quantities(self, product_id: int, days: int = 7) -> list[int]:
        from datetime import date, timedelta
    
        today = date.today()
        start_date = today - timedelta(days=days - 1)
    
        with self.db.connect() as conn, conn.cursor() as cur:
            cur.execute(
                """SELECT DATE(s.created_at) AS sale_date,
                          SUM(si.quantity) AS qty
                   FROM sales s
                   JOIN sale_items si ON si.sale_id = s.id
                   WHERE si.product_id = %s
                     AND DATE(s.created_at) BETWEEN %s AND %s
                   GROUP BY DATE(s.created_at)
                   ORDER BY sale_date ASC""",
                (product_id, start_date, today),
            )
    
            daily_sales = {
                row["sale_date"]: int(row["qty"])
                for row in cur.fetchall()
            }
    
            return [
                daily_sales.get(start_date + timedelta(days=i), 0)
                for i in range(days)
            ]
class MySQLOrderRepository:
    def __init__(self, db: MySQLConnectionFactory):
        self.db = db

    def get_by_id(self, order_id: int) -> SupplierOrder | None:
        with self.db.connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT * FROM supplier_orders WHERE id = %s", (order_id,))
            row = cur.fetchone()
            if not row:
                return None
            return self._load_with_items(cur, row)

    def list_all(self, supplier_id: int | None = None) -> list[SupplierOrder]:
        with self.db.connect() as conn, conn.cursor() as cur:
            if supplier_id is not None:
                cur.execute(
                    "SELECT * FROM supplier_orders WHERE supplier_id = %s ORDER BY id DESC",
                    (supplier_id,),
                )
            else:
                cur.execute("SELECT * FROM supplier_orders ORDER BY id DESC")
            return [self._load_with_items(cur, r) for r in cur.fetchall()]

    def create(self, order: SupplierOrder) -> SupplierOrder:
        with self.db.connect() as conn, conn.cursor() as cur:
            cur.execute(
                """INSERT INTO supplier_orders (supplier_id, created_by, status, notes, total_cost)
                VALUES (%s,%s,%s,%s,%s)""",
                (order.supplier_id, order.created_by, order.status, order.notes, order.total_cost),
            )
            order.id = cur.lastrowid
            for it in order.items:
                cur.execute(
                    """INSERT INTO supplier_order_items
                    (order_id, product_id, ordered_qty, received_qty, unit_cost)
                    VALUES (%s,%s,%s,%s,%s)""",
                    (order.id, it.product_id, it.ordered_qty, it.received_qty, it.unit_cost),
                )
                it.id = cur.lastrowid
            conn.commit()
            return order

    def update(self, order: SupplierOrder) -> SupplierOrder:
        with self.db.connect() as conn, conn.cursor() as cur:
            cur.execute(
                "UPDATE supplier_orders SET status=%s, notes=%s, total_cost=%s WHERE id=%s",
                (order.status, order.notes, order.total_cost, order.id),
            )
            for it in order.items:
                cur.execute(
                    "UPDATE supplier_order_items SET received_qty=%s WHERE id=%s",
                    (it.received_qty, it.id),
                )
            conn.commit()
            return order

    @staticmethod
    def _load_with_items(cur, row: dict) -> SupplierOrder:
        cur.execute(
            """SELECT oi.*, p.name AS product_name
            FROM supplier_order_items oi JOIN products p ON p.id = oi.product_id
            WHERE oi.order_id = %s""",
            (row["id"],),
        )
        items = [
            SupplierOrderItem(
                id=ir["id"],
                product_id=ir["product_id"],
                product_name=ir["product_name"],
                ordered_qty=int(ir["ordered_qty"]),
                received_qty=int(ir["received_qty"]),
                unit_cost=float(ir["unit_cost"]),
            )
            for ir in cur.fetchall()
        ]
        return SupplierOrder(
            id=row["id"],
            supplier_id=row["supplier_id"],
            created_by=row["created_by"],
            status=row["status"],
            notes=row["notes"] or "",
            total_cost=float(row["total_cost"]),
            created_at=str(row["created_at"]),
            items=items,
        )


class MySQLAlertRepository:
    def __init__(self, db: MySQLConnectionFactory):
        self.db = db

    def list_open(self) -> list[StockAlert]:
        with self.db.connect() as conn, conn.cursor() as cur:
            cur.execute(
                """SELECT a.*, p.name AS product_name
                FROM stock_alerts a JOIN products p ON p.id = a.product_id
                WHERE a.is_resolved = FALSE ORDER BY a.id DESC"""
            )
            return [
                StockAlert(
                    id=r["id"],
                    product_id=r["product_id"],
                    product_name=r["product_name"],
                    current_stock=int(r["current_stock"]),
                    low_stock_limit=int(r["low_stock_limit"]),
                    suggested_reorder_qty=int(r["suggested_reorder_qty"]),
                    is_resolved=bool(r["is_resolved"]),
                    created_at=str(r["created_at"]),
                )
                for r in cur.fetchall()
            ]

    def upsert_open_alert(
        self,
        product_id: int,
        product_name: str,
        current_stock: int,
        low_stock_limit: int,
        suggested_reorder_qty: int,
    ) -> StockAlert:
        with self.db.connect() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT id FROM stock_alerts WHERE product_id=%s AND is_resolved=FALSE LIMIT 1",
                (product_id,),
            )
            existing = cur.fetchone()
            if existing:
                cur.execute(
                    """UPDATE stock_alerts
                    SET current_stock=%s, low_stock_limit=%s, suggested_reorder_qty=%s, created_at=NOW()
                    WHERE id=%s""",
                    (current_stock, low_stock_limit, suggested_reorder_qty, existing["id"]),
                )
                alert_id = existing["id"]
            else:
                cur.execute(
                    """INSERT INTO stock_alerts
                    (product_id, current_stock, low_stock_limit, suggested_reorder_qty, is_resolved)
                    VALUES (%s,%s,%s,%s,FALSE)""",
                    (product_id, current_stock, low_stock_limit, suggested_reorder_qty),
                )
                alert_id = cur.lastrowid
            conn.commit()
            return StockAlert(
                id=alert_id,
                product_id=product_id,
                product_name=product_name,
                current_stock=current_stock,
                low_stock_limit=low_stock_limit,
                suggested_reorder_qty=suggested_reorder_qty,
            )

    def resolve_for_product(self, product_id: int) -> None:
        with self.db.connect() as conn, conn.cursor() as cur:
            cur.execute(
                "UPDATE stock_alerts SET is_resolved=TRUE WHERE product_id=%s AND is_resolved=FALSE",
                (product_id,),
            )
            conn.commit()
