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
