from copy import deepcopy
from math import isfinite
from domain.models import SupplierOrder, SupplierOrderItem
from domain.order_state import OrderStatus, validate_transition
from repositories.interfaces import OrderRepository, ProductRepository, UserRepository, AlertRepository


class OrderService:
    def __init__(
        self,
        order_repo: OrderRepository,
        product_repo: ProductRepository,
        user_repo: UserRepository,
        alert_repo: AlertRepository,
    ):
        self.order_repo = order_repo
        self.product_repo = product_repo
        self.user_repo = user_repo
        self.alert_repo = alert_repo

    def create_draft_order(self, created_by: int, supplier_id: int, raw_items: list[dict], notes: str = "") -> SupplierOrder:
        supplier = self.user_repo.get_by_id(supplier_id)
        if not supplier or supplier.role != "SUPPLIER" or not supplier.is_active:
            raise ValueError("Geçerli bir tedarikçi seçilmelidir.")
        if not raw_items:
            raise ValueError("Sipariş en az bir ürün içermelidir.")

        items: list[SupplierOrderItem] = []
        total_cost = 0.0
        seen = set()
        for entry in raw_items:
            pid = int(entry.get("product_id", 0))
            qty = int(entry.get("ordered_qty", 0))
            if pid in seen:
                raise ValueError("Aynı ürün siparişte birden fazla bulunamaz.")
            seen.add(pid)
            if qty <= 0:
                raise ValueError("Sipariş miktarı en az 1 olmalıdır.")
            product = self.product_repo.get_by_id(pid)
            if not product:
                raise KeyError(f"Ürün bulunamadı (ID={pid}).")
            unit_cost = float(entry.get("unit_cost", product.purchase_price))
            if not isfinite(unit_cost) or unit_cost < 0:
                raise ValueError("Birim maliyet sonlu ve negatif olmayan bir sayı olmalıdır.")
            total_cost += qty * unit_cost
            items.append(
                SupplierOrderItem(
                    id=None,
                    product_id=product.id,
                    product_name=product.name,
                    ordered_qty=qty,
                    received_qty=0,
                    unit_cost=unit_cost,
                )
            )

        order = SupplierOrder(
            id=None,
            supplier_id=supplier_id,
            created_by=created_by,
            status=OrderStatus.DRAFT.value,
            notes=notes.strip(),
            total_cost=round(total_cost, 2),
            items=items,
        )
        return self.order_repo.create(order)

    def send_order(self, order_id: int) -> SupplierOrder:
        order = self._get_or_raise(order_id)
        validate_transition(order.status, OrderStatus.SENT)
        order.status = OrderStatus.SENT.value
        return self.order_repo.update(order)

    def cancel_order(self, order_id: int, actor_role: str, actor_id: int) -> SupplierOrder:
        order = self._get_or_raise(order_id)
        if actor_role == "SUPPLIER" and order.supplier_id != actor_id:
            raise PermissionError("Bu siparişe erişim yetkiniz yok.")
        validate_transition(order.status, OrderStatus.CANCELLED)
        order.status = OrderStatus.CANCELLED.value
        return self.order_repo.update(order)

    def receive_delivery(self, order_id: int, deliveries: list[dict]) -> SupplierOrder:
        """
        Kısmi (PARTIAL) veya tam (RECEIVED) mal kabulü yapar ve ürün stoklarını günceller.
        deliveries: [{"product_id": 1, "received_now": 5}, ...]
        """
        order = self._get_or_raise(order_id)
        if OrderStatus(order.status) not in {OrderStatus.SENT, OrderStatus.PARTIAL}:
            raise ValueError("Sadece Gönderildi (SENT) veya Kısmen Geldi (PARTIAL) siparişler teslim alınabilir.")
        if not deliveries:
            raise ValueError("Teslim alınan miktar bilgisi girilmelidir.")

        order = deepcopy(order)
        delivery_map = {}
        for d in deliveries:
            pid = int(d["product_id"])
            qty = int(d["received_now"])
            if qty < 0:
                raise ValueError("Teslim alınan adet negatif olamaz.")
            delivery_map[pid] = delivery_map.get(pid, 0) + qty

        if not set(delivery_map).issubset({item.product_id for item in order.items}):
            raise ValueError("Teslimat siparişte bulunmayan ürün içeriyor.")
        if not any(delivery_map.values()):
            raise ValueError("En az bir pozitif teslimat miktarı girilmelidir.")

        products = {}
        remaining_deliveries = delivery_map.copy()
        for item in order.items:
            qty = min(remaining_deliveries.get(item.product_id, 0), item.ordered_qty - item.received_qty)
            if qty <= 0:
                continue
            if item.product_id not in products:
                product = self.product_repo.get_by_id(item.product_id)
                if product is None:
                    raise KeyError("Teslimat ürünü bulunamadı.")
                products[item.product_id] = deepcopy(product)
            products[item.product_id].stock += qty
            item.received_qty += qty
            remaining_deliveries[item.product_id] -= qty
        if any(remaining_deliveries.values()):
            raise ValueError("Teslimat miktarı kalan sipariş miktarını aşıyor.")

        all_completed = all(it.received_qty == it.ordered_qty for it in order.items)
        target_status = OrderStatus.RECEIVED if all_completed else OrderStatus.PARTIAL
        validate_transition(order.status, target_status)
        order.status = target_status.value
        for product in products.values():
            self.product_repo.update(product)
            if not product.is_low_stock:
                self.alert_repo.resolve_for_product(product.id)
        return self.order_repo.update(order)

    def _get_or_raise(self, order_id: int) -> SupplierOrder:
        order = self.order_repo.get_by_id(order_id)
        if not order:
            raise KeyError("Tedarikçi siparişi bulunamadı.")
        return order
