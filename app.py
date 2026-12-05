from flask import Flask
from config import Config
from domain.patterns import RepositoryAlertObserver, EventLogObserver
from repositories.memory_repos import (
    InMemoryStorage,
    MemoryUserRepository,
    MemoryProductRepository,
    MemorySaleRepository,
    MemoryOrderRepository,
    MemoryAlertRepository,
)
from repositories.mysql_repos import (
    MySQLConnectionFactory,
    MySQLUserRepository,
    MySQLProductRepository,
    MySQLSaleRepository,
    MySQLOrderRepository,
    MySQLAlertRepository,
)
from services.auth_service import AuthService
from services.analytics_service import AnalyticsService
from services.inventory_service import InventoryService
from services.order_service import OrderService
from api.routes_api import api_bp
from web.routes_ui import ui_bp


def seed_initial_data(auth_svc: AuthService, inv_svc: InventoryService, user_repo, product_repo):
    if user_repo.get_by_email("owner@stokito.local"):
        return
    auth_svc.register_user("Dükkan Sahibi", "owner@stokito.local", "1234", "OWNER")
    auth_svc.register_user("Kasiyer Ayşe", "cashier@stokito.local", "1234", "CASHIER")
    supplier = auth_svc.register_user("Anadolu Tedarik A.Ş.", "supplier@stokito.local", "1234", "SUPPLIER")

    if not product_repo.list_all():
        inv_svc.create_product({
            "sku": "PRD-001",
            "name": "Filtre Kahve 250g",
            "category": "İçecek",
            "stock": 12,
            "selling_price": 180.0,
            "purchase_price": 110.0,
            "low_stock_limit": 5,
            "target_stock": 25,
            "reorder_policy": "TARGET_GAP",
            "default_supplier_id": supplier.id,
        })
        inv_svc.create_product({
            "sku": "PRD-002",
            "name": "Yulaf Sütü 1L",
            "category": "Süt Ürünleri",
            "stock": 4,
            "selling_price": 75.0,
            "purchase_price": 45.0,
            "low_stock_limit": 6,
            "target_stock": 30,
            "reorder_policy": "MOVING_AVG",
            "default_supplier_id": supplier.id,
        })


def create_app(config_cls=Config, use_memory: bool = False) -> Flask:
    app = Flask(__name__, template_folder="web/templates")
    app.config.from_object(config_cls)

    if use_memory or app.config.get("TESTING"):
        store = InMemoryStorage()
        repos = {
            "users": MemoryUserRepository(store),
            "products": MemoryProductRepository(store),
            "sales": MemorySaleRepository(store),
            "orders": MemoryOrderRepository(store),
            "alerts": MemoryAlertRepository(store),
        }
    else:
        db = MySQLConnectionFactory(
            host=app.config["DB_HOST"],
            port=app.config["DB_PORT"],
            user=app.config["DB_USER"],
            password=app.config["DB_PASSWORD"],
            database=app.config["DB_NAME"],
        )
        repos = {
            "users": MySQLUserRepository(db),
            "products": MySQLProductRepository(db),
            "sales": MySQLSaleRepository(db),
            "orders": MySQLOrderRepository(db),
            "alerts": MySQLAlertRepository(db),
        }

    auth_svc = AuthService(repos["users"])
    analytics_svc = AnalyticsService(repos["products"], repos["sales"], repos["alerts"], repos["orders"])
    event_observer = EventLogObserver()
    observers = [RepositoryAlertObserver(repos["alerts"]), event_observer]
    inventory_svc = InventoryService(
        repos["products"], repos["sales"], repos["alerts"], analytics_svc, observers=observers
    )
    order_svc = OrderService(repos["orders"], repos["products"], repos["users"], repos["alerts"])

    app.extensions["repos"] = repos
    app.extensions["services"] = {
        "auth": auth_svc,
        "analytics": analytics_svc,
        "inventory": inventory_svc,
        "orders": order_svc,
    }
    app.extensions["event_observer"] = event_observer

    app.register_blueprint(api_bp)
    app.register_blueprint(ui_bp)

    if use_memory or app.config.get("TESTING"):
        seed_initial_data(auth_svc, inventory_svc, repos["users"], repos["products"])

    return app


if __name__ == "__main__":
    # Yerel hızlı demo için use_memory=True; MySQL kuruluysa False yapın.
    application = create_app(use_memory=True)
    application.run(debug=True, port=5000)
