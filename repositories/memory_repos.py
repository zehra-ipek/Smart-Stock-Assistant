from copy import deepcopy
from datetime import datetime
from domain.models import User, Product, Sale, SupplierOrder, StockAlert


class InMemoryStorage:
    def __init__(self):
        self.users: dict[int, User] = {}
        self.products: dict[int, Product] = {}
        self.sales: dict[int, Sale] = {}
        self.orders: dict[int, SupplierOrder] = {}
        self.alerts: dict[int, StockAlert] = {}
        self._seq = {"users": 1, "products": 1, "sales": 1, "orders": 1, "alerts": 1, "order_items": 1}

    def next_id(self, key: str) -> int:
        val = self._seq[key]
        self._seq[key] += 1
        return val


class MemoryUserRepository:
    def __init__(self, store: InMemoryStorage):
        self.store = store

    def get_by_id(self, user_id: int) -> User | None:
        u = self.store.users.get(user_id)
        return deepcopy(u) if u else None

    def get_by_email(self, email: str) -> User | None:
        for u in self.store.users.values():
            if u.email.lower() == email.lower():
                return deepcopy(u)
        return None

    def list_by_role(self, role: str) -> list[User]:
        return [deepcopy(u) for u in self.store.users.values() if u.role == role]

    def create(self, user: User) -> User:
        user.id = self.store.next_id("users")
        self.store.users[user.id] = deepcopy(user)
        return deepcopy(user)
    def update(self, user: User) -> User:
        if user.id not in self.store.users:
            raise KeyError("Tedarikçi bulunamadı")
        self.store.users[user.id] = deepcopy(user)
        return deepcopy(user)

    def deactivate(self, user_id: int) -> None:
        user = self.store.users.get(user_id)
        if not user:
            raise KeyError("Tedarikçi bulunamadı")
        user.is_active = False


class MemoryProductRepository:
    def __init__(self, store: InMemoryStorage):
        self.store = store

    def get_by_id(self, product_id: int) -> Product | None:
        p = self.store.products.get(product_id)
        return deepcopy(p) if p else None

    def get_by_sku(self, sku: str) -> Product | None:
        for p in self.store.products.values():
            if p.sku.upper() == sku.upper():
                return deepcopy(p)
        return None

    def list_all(self) -> list[Product]:
        return [deepcopy(p) for p in self.store.products.values()]

    def create(self, product: Product) -> Product:
        product.id = self.store.next_id("products")
        self.store.products[product.id] = deepcopy(product)
        return deepcopy(product)

    def update(self, product: Product) -> Product:
        if product.id not in self.store.products:
            raise KeyError("Ürün bulunamadı")
        self.store.products[product.id] = deepcopy(product)
        return deepcopy(product)


class MemorySaleRepository:
    def __init__(self, store: InMemoryStorage):
        self.store = store

    def create(self, sale: Sale) -> Sale:
        sale.id = self.store.next_id("sales")
        self.store.sales[sale.id] = deepcopy(sale)
        return deepcopy(sale)

    def list_all(self) -> list[Sale]:
        return [deepcopy(s) for s in sorted(self.store.sales.values(), key=lambda x: x.id or 0, reverse=True)]

    def get_product_daily_quantities(self, product_id: int, days: int = 7) -> list[int]:
        from datetime import date, timedelta

        today = date.today()
        start_date = today - timedelta(days=days - 1)

        daily_sales = {}

        for sale in self.store.sales.values():
            sale_date = date.fromisoformat(str(sale.created_at)[:10])

            if start_date <= sale_date <= today:
                qty = sum(
                    item.quantity
                    for item in sale.items
                    if item.product_id == product_id
                )

                daily_sales[sale_date] = daily_sales.get(sale_date, 0) + qty

        return [
            daily_sales.get(start_date + timedelta(days=i), 0)
            for i in range(days)
        ]
class MemoryOrderRepository:
    def __init__(self, store: InMemoryStorage):
        self.store = store

    def get_by_id(self, order_id: int) -> SupplierOrder | None:
        o = self.store.orders.get(order_id)
        return deepcopy(o) if o else None

    def list_all(self, supplier_id: int | None = None) -> list[SupplierOrder]:
        orders = list(self.store.orders.values())
        if supplier_id is not None:
            orders = [o for o in orders if o.supplier_id == supplier_id]
        return [deepcopy(o) for o in sorted(orders, key=lambda x: x.id or 0, reverse=True)]

    def create(self, order: SupplierOrder) -> SupplierOrder:
        order.id = self.store.next_id("orders")
        for item in order.items:
            if item.id is None:
                item.id = self.store.next_id("order_items")
        self.store.orders[order.id] = deepcopy(order)
        return deepcopy(order)

    def update(self, order: SupplierOrder) -> SupplierOrder:
        if order.id not in self.store.orders:
            raise KeyError("Sipariş bulunamadı")
        self.store.orders[order.id] = deepcopy(order)
        return deepcopy(order)


class MemoryAlertRepository:
    def __init__(self, store: InMemoryStorage):
        self.store = store

    def list_open(self) -> list[StockAlert]:
        return [
            deepcopy(a)
            for a in sorted(self.store.alerts.values(), key=lambda x: x.id or 0, reverse=True)
            if not a.is_resolved
        ]

    def upsert_open_alert(
        self,
        product_id: int,
        product_name: str,
        current_stock: int,
        low_stock_limit: int,
        suggested_reorder_qty: int,
    ) -> StockAlert:
        for alert in self.store.alerts.values():
            if alert.product_id == product_id and not alert.is_resolved:
                alert.current_stock = current_stock
                alert.low_stock_limit = low_stock_limit
                alert.suggested_reorder_qty = suggested_reorder_qty
                alert.created_at = datetime.now().isoformat(timespec="seconds")
                return deepcopy(alert)

        new_alert = StockAlert(
            id=self.store.next_id("alerts"),
            product_id=product_id,
            product_name=product_name,
            current_stock=current_stock,
            low_stock_limit=low_stock_limit,
            suggested_reorder_qty=suggested_reorder_qty,
        )
        self.store.alerts[new_alert.id] = deepcopy(new_alert)
        return deepcopy(new_alert)

    def resolve_for_product(self, product_id: int) -> None:
        for alert in self.store.alerts.values():
            if alert.product_id == product_id and not alert.is_resolved:
                alert.is_resolved = True
