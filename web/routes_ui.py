from flask import Blueprint, render_template, redirect, url_for, session, current_app
from api.security import get_current_user

ui_bp = Blueprint("ui", __name__)


@ui_bp.get("/")
def index():
    user = get_current_user()
    if not user:
        return redirect(url_for("ui.login_page"))
    if user.role == "SUPPLIER":
        return redirect(url_for("ui.orders_page"))
    return redirect(url_for("ui.dashboard_page"))


@ui_bp.get("/login")
def login_page():
    return render_template("login.html")


@ui_bp.get("/logout")
def logout_page():
    session.clear()
    return redirect(url_for("ui.login_page"))


@ui_bp.get("/dashboard")
def dashboard_page():
    user = get_current_user()
    if not user:
        return redirect(url_for("ui.login_page"))
    if user.role == "SUPPLIER":
        return redirect(url_for("ui.orders_page"))
    summary = current_app.extensions["services"]["analytics"].get_dashboard_summary()
    return render_template("dashboard.html", user=user, summary=summary)


@ui_bp.get("/products")
def products_page():
    user = get_current_user()
    if not user:
        return redirect(url_for("ui.login_page"))
    if user.role not in {"OWNER", "CASHIER"}:
        return redirect(url_for("ui.orders_page"))
    products = current_app.extensions["repos"]["products"].list_all()
    suppliers = current_app.extensions["repos"]["users"].list_by_role("SUPPLIER")
    return render_template("products.html", user=user, products=products, suppliers=suppliers)


@ui_bp.get("/sales")
def sales_page():
    user = get_current_user()
    if not user:
        return redirect(url_for("ui.login_page"))
    if user.role not in {"OWNER", "CASHIER"}:
        return redirect(url_for("ui.orders_page"))
    products = current_app.extensions["repos"]["products"].list_all()
    sales = current_app.extensions["repos"]["sales"].list_all()
    return render_template("sales.html", user=user, products=products, sales=sales)


@ui_bp.get("/orders")
def orders_page():
    user = get_current_user()
    if not user:
        return redirect(url_for("ui.login_page"))
    if user.role not in {"OWNER", "SUPPLIER"}:
        return redirect(url_for("ui.dashboard_page"))
    supplier_filter = user.id if user.role == "SUPPLIER" else None
    orders = current_app.extensions["repos"]["orders"].list_all(supplier_id=supplier_filter)
    products = current_app.extensions["repos"]["products"].list_all()
    suppliers = current_app.extensions["repos"]["users"].list_by_role("SUPPLIER")
    return render_template("orders.html", user=user, orders=orders, products=products, suppliers=suppliers)
@ui_bp.get("/suppliers")
def suppliers_page():
    user = get_current_user()

    if not user:
        return redirect(url_for("ui.login_page"))

    if user.role != "OWNER":
        return redirect(url_for("ui.index"))

    suppliers = current_app.extensions["repos"]["users"].list_by_role("SUPPLIER")

    active_suppliers = [
        supplier for supplier in suppliers
        if supplier.is_active
    ]

    return render_template(
        "suppliers.html",
        user=user,
        suppliers=active_suppliers
    )
