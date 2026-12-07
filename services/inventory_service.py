from copy import copy
from domain.models import Product, Sale, SaleItem
from domain.patterns import LowStockObserver, get_reorder_strategy
from repositories.interfaces import ProductRepository, SaleRepository, AlertRepository
from services.analytics_service import AnalyticsService


class InventoryService:
    def __init__(
        self,
        product_repo: ProductRepository,
        sale_repo: SaleRepository,
        alert_repo: AlertRepository,
        analytics_service: AnalyticsService,
        observers: list[LowStockObserver] | None = None,
    ):
        self.product_repo = product_repo
        self.sale_repo = sale_repo
        self.alert_repo = alert_repo
        self.analytics = analytics_service
        self.observers: list[LowStockObserver] = observers or []

    def attach_observer(self, observer: LowStockObserver) -> None:
        self.observers.append(observer)

    def _notify_observers(self, product: Product) -> None:
        avg_demand = self.analytics.moving_average_demand(product.id)
        strategy = get_reorder_strategy(product.reorder_policy)
        suggested_qty = strategy.calculate_order_quantity(product, avg_demand)
        for obs in self.observers:
            obs.on_low_stock(product, suggested_qty)

    def create_product(self, data: dict) -> Product:
        sku = str(data.get("sku", "")).strip().upper()
        name = str(data.get("name", "")).strip().title()
        category = str(data.get("category", "Genel")).strip() or "Genel"
        if not sku or not name:
            raise ValueError("SKU ve ürün adı zorunludur.")
        if self.product_repo.get_by_sku(sku):
            raise ValueError("Bu SKU kodu zaten mevcut.")

        stock = int(data.get("stock", 0))
        selling_price = float(data.get("selling_price", 0))
        purchase_price = float(data.get("purchase_price", 0))
        low_stock_limit = int(data.get("low_stock_limit", 5))
        target_stock = int(data.get("target_stock", 20))
        policy = str(data.get("reorder_policy", "TARGET_GAP")).upper()
        supplier_id = data.get("default_supplier_id")

        if stock < 0 or selling_price < 0 or purchase_price < 0 or low_stock_limit < 0:
            raise ValueError("Sayısal değerler negatif olamaz.")
        if target_stock < low_stock_limit:
            raise ValueError("Hedef stok düşük stok limitinden küçük olamaz.")
        if policy not in {"TARGET_GAP", "MOVING_AVG"}:
            raise ValueError("Geçersiz yeniden sipariş politikası.")

        product = Product(
            id=None,
            sku=sku,
            name=name,
            category=category,
            stock=stock,
            selling_price=selling_price,
            purchase_price=purchase_price,
            low_stock_limit=low_stock_limit,
            target_stock=target_stock,
            reorder_policy=policy,
            default_supplier_id=int(supplier_id) if supplier_id else None,
        )
        saved = self.product_repo.create(product)
        if saved.is_low_stock:
            self._notify_observers(saved)
        return saved

    def update_product(self, product_id: int, data: dict) -> Product:
        product = self.product_repo.get_by_id(product_id)
        if not product:
            raise KeyError("Ürün bulunamadı.")

        product = copy(product)

        if "name" in data:
            product.name = str(data["name"]).strip().title()
        if "category" in data:
            product.category = str(data["category"]).strip()
        if "selling_price" in data:
            val = float(data["selling_price"])
            if val < 0:
                raise ValueError("Satış fiyatı negatif olamaz.")
            product.selling_price = val
        if "purchase_price" in data:
            val = float(data["purchase_price"])
            if val < 0:
                raise ValueError("Alış fiyatı negatif olamaz.")
            product.purchase_price = val
        if "low_stock_limit" in data:
            product.low_stock_limit = int(data["low_stock_limit"])
        if "target_stock" in data:
            product.target_stock = int(data["target_stock"])
        if "reorder_policy" in data:
            policy = str(data["reorder_policy"]).upper()
            if policy not in {"TARGET_GAP", "MOVING_AVG"}:
                raise ValueError("Geçersiz politika.")
            product.reorder_policy = policy
        if "default_supplier_id" in data:
            product.default_supplier_id = int(data["default_supplier_id"]) if data["default_supplier_id"] else None

        if not product.name:
            raise ValueError("Ürün adı zorunludur.")
        if product.low_stock_limit < 0:
            raise ValueError("Düşük stok limiti negatif olamaz.")
        if product.target_stock < product.low_stock_limit:
            raise ValueError("Hedef stok düşük stok limitinden küçük olamaz.")

        updated = self.product_repo.update(product)
        if updated.is_low_stock:
            self._notify_observers(updated)
        else:
            self.alert_repo.resolve_for_product(updated.id)
        return updated

    def record_sale(self, cashier_id: int, raw_items: list[dict]) -> Sale:
        if not raw_items:
            raise ValueError("Satış sepeti boş olamaz.")

        quantities: dict[int, int] = {}
        for entry in raw_items:
            pid = int(entry.get("product_id", 0))
            qty = int(entry.get("quantity", 0))
            if qty <= 0:
                raise ValueError("Satış adedi en az 1 olmalıdır.")
            quantities[pid] = quantities.get(pid, 0) + qty

        atomic_create = getattr(self.sale_repo, "create_with_stock", None)
        if callable(atomic_create):
            saved_sale, updated_products = atomic_create(cashier_id, quantities)
            for prod in updated_products:
                if prod.is_low_stock:
                    self._notify_observers(prod)
            return saved_sale

        validated_products: list[tuple[Product, int]] = []
        for pid, qty in quantities.items():
            product = self.product_repo.get_by_id(pid)
            if not product:
                raise KeyError(f"Ürün bulunamadı (ID={pid}).")
            if qty > product.stock:
                raise ValueError(f"Yetersiz stok: {product.name} (Mevcut: {product.stock}).")
            validated_products.append((product, qty))

        sale_items: list[SaleItem] = []
        total_amount = 0.0
        updated_products: list[Product] = []

        for product, qty in validated_products:
            line_total = round(qty * product.selling_price, 2)
            total_amount += line_total
            product.stock -= qty
            saved_prod = self.product_repo.update(product)
            updated_products.append(saved_prod)
            sale_items.append(
                SaleItem(
                    product_id=product.id,
                    product_name=product.name,
                    quantity=qty,
                    unit_price=product.selling_price,
                    line_total=line_total,
                    unit_cost=product.purchase_price,
                )
            )

        sale = Sale(id=None, cashier_id=cashier_id, total_amount=round(total_amount, 2), items=sale_items)
        saved_sale = self.sale_repo.create(sale)

        for prod in updated_products:
            if prod.is_low_stock:
                self._notify_observers(prod)

        return saved_sale
