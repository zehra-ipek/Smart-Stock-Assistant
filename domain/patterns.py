from abc import ABC, abstractmethod
from domain.models import Product


# ==========================================
# 1. STRATEGY DESENİ (Yeniden Sipariş Politikaları)
# ==========================================
class ReorderStrategy(ABC):
    @abstractmethod
    def calculate_order_quantity(self, product: Product, avg_daily_demand: float = 0.0) -> int:
        pass


class TargetGapStrategy(ReorderStrategy):
    """Klasik hedef stok tamamlama politikası: max(0, target_stock - stock)."""

    def calculate_order_quantity(self, product: Product, avg_daily_demand: float = 0.0) -> int:
        return max(0, product.target_stock - product.stock)


class MovingAverageDemandStrategy(ReorderStrategy):
    """Hareketli ortalama günlük talebi (7 gün + %20 emniyet payı) baz alan dinamik politika."""

    def __init__(self, horizon_days: int = 7, safety_multiplier: float = 1.2):
        self.horizon_days = horizon_days
        self.safety_multiplier = safety_multiplier

    def calculate_order_quantity(self, product: Product, avg_daily_demand: float = 0.0) -> int:
        demand_target = int(round(avg_daily_demand * self.horizon_days * self.safety_multiplier))
        effective_target = max(product.target_stock, demand_target)
        return max(0, effective_target - product.stock)


STRATEGY_MAP: dict[str, ReorderStrategy] = {
    "TARGET_GAP": TargetGapStrategy(),
    "MOVING_AVG": MovingAverageDemandStrategy(),
}


def get_reorder_strategy(policy_code: str) -> ReorderStrategy:
    return STRATEGY_MAP.get(policy_code, TargetGapStrategy())


# ==========================================
# 2. OBSERVER DESENİ (Düşük Stok Uyarıları)
# ==========================================
class LowStockObserver(ABC):
    @abstractmethod
    def on_low_stock(self, product: Product, suggested_qty: int) -> None:
        pass


class RepositoryAlertObserver(LowStockObserver):
    def __init__(self, alert_repo):
        self.alert_repo = alert_repo

    def on_low_stock(self, product: Product, suggested_qty: int) -> None:
        if product.id is not None:
            self.alert_repo.upsert_open_alert(
                product_id=product.id,
                product_name=product.name,
                current_stock=product.stock,
                low_stock_limit=product.low_stock_limit,
                suggested_reorder_qty=suggested_qty,
            )


class EventLogObserver(LowStockObserver):
    def __init__(self):
        self.events: list[str] = []

    def on_low_stock(self, product: Product, suggested_qty: int) -> None:
        msg = (
            f"[LOW-STOCK] {product.sku} ({product.name}): "
            f"Stok={product.stock} <= Limit={product.low_stock_limit}, Öneri={suggested_qty}"
        )
        self.events.append(msg)
