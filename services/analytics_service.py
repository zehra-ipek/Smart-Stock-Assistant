from services.demand_forecasting import moving_average
from repositories.interfaces import ProductRepository, SaleRepository, AlertRepository, OrderRepository
from domain.patterns import get_reorder_strategy


class AnalyticsService:
    def __init__(
        self,
        product_repo: ProductRepository,
        sale_repo: SaleRepository,
        alert_repo: AlertRepository,
        order_repo: OrderRepository,
    ):
        self.product_repo = product_repo
        self.sale_repo = sale_repo
        self.alert_repo = alert_repo
        self.order_repo = order_repo

    def moving_average_demand(self, product_id: int, window: int = 7) -> float:
        if type(window) is not int or window <= 0:
            raise ValueError("Window must be a positive integer.")

        quantities = self.sale_repo.get_product_daily_quantities(
            product_id, days=window
        )

        forecast = moving_average(quantities, window)

        return forecast if forecast is not None else 0.0
    def get_reorder_recommendation(self, product_id: int) -> dict:
        product = self.product_repo.get_by_id(product_id)
        if not product:
            raise KeyError("Ürün bulunamadı.")
        avg_demand = self.moving_average_demand(product_id)
        strategy = get_reorder_strategy(product.reorder_policy)
        suggested_qty = strategy.calculate_order_quantity(product, avg_demand)
        return {
            "product_id": product.id,
            "sku": product.sku,
            "product_name": product.name,
            "current_stock": product.stock,
            "low_stock_limit": product.low_stock_limit,
            "target_stock": product.target_stock,
            "policy": product.reorder_policy,
            "moving_avg_demand": avg_demand,
            "suggested_qty": suggested_qty,
            "estimated_cost": round(suggested_qty * product.purchase_price, 2),
        }

    def get_dashboard_summary(self) -> dict:
        products = self.product_repo.list_all()
        sales = self.sale_repo.list_all()
        open_alerts = self.alert_repo.list_open()
        orders = self.order_repo.list_all()

        total_revenue = round(sum(s.total_amount for s in sales), 2)
        inventory_value = round(sum(p.stock * p.purchase_price for p in products), 2)
        low_stock_products = [p for p in products if p.is_low_stock]
        active_orders = [o for o in orders if o.status in {"DRAFT", "SENT", "PARTIAL"}]

        recommendations = []
        for p in products:
            rec = self.get_reorder_recommendation(p.id)
            if rec["suggested_qty"] > 0 or p.is_low_stock:
                recommendations.append(rec)

        return {
            "total_products": len(products),
            "low_stock_count": len(low_stock_products),
            "open_alerts_count": len(open_alerts),
            "active_orders_count": len(active_orders),
            "total_sales_count": len(sales),
            "total_revenue": total_revenue,
            "inventory_cost_value": inventory_value,
            "alerts": [a.to_dict() for a in open_alerts],
            "reorder_recommendations": recommendations,
        }
