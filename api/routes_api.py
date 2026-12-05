from flask import Blueprint, request, jsonify, session, current_app, g
from werkzeug.security import generate_password_hash

from domain.models import User
from api.security import login_required

api_bp = Blueprint("api", __name__, url_prefix="/api")


def _services():
    return current_app.extensions["services"]


def _repos():
    return current_app.extensions["repos"]


# --- AUTH ---
@api_bp.post("/auth/login")
def api_login():
    data = request.get_json(silent=True) or {}
    try:
        user = _services()["auth"].authenticate(data.get("email", ""), data.get("password", ""))
        session["user_id"] = user.id
        return jsonify({"message": "Giriş başarılı", "user": user.to_public_dict()})
    except PermissionError as exc:
        return jsonify({"error": str(exc)}), 401


@api_bp.post("/auth/logout")
def api_logout():
    session.clear()
    return jsonify({"message": "Çıkış yapıldı"})


@api_bp.get("/auth/me")
@login_required()
def api_me():
    return jsonify({"user": g.current_user.to_public_dict()})


# --- PRODUCTS ---
@api_bp.get("/products")
@login_required({"OWNER", "CASHIER", "SUPPLIER"})
def api_list_products():
    products = _repos()["products"].list_all()
    return jsonify({"products": [p.to_dict() for p in products]})


@api_bp.post("/products")
@login_required({"OWNER"})
def api_create_product():
    data = request.get_json(silent=True) or {}
    try:
        product = _services()["inventory"].create_product(data)
        return jsonify({"product": product.to_dict()}), 201
    except (ValueError, TypeError) as exc:
        return jsonify({"error": str(exc)}), 400


@api_bp.patch("/products/<int:product_id>")
@login_required({"OWNER"})
def api_update_product(product_id: int):
    data = request.get_json(silent=True) or {}
    try:
        product = _services()["inventory"].update_product(product_id, data)
        return jsonify({"product": product.to_dict()})
    except KeyError as exc:
        return jsonify({"error": str(exc)}), 404
    except (ValueError, TypeError) as exc:
        return jsonify({"error": str(exc)}), 400


# --- SALES ---
@api_bp.get("/sales")
@login_required({"OWNER", "CASHIER"})
def api_list_sales():
    sales = _repos()["sales"].list_all()
    return jsonify({"sales": [s.to_dict() for s in sales]})


@api_bp.post("/sales")
@login_required({"OWNER", "CASHIER"})
def api_create_sale():
    data = request.get_json(silent=True) or {}
    try:
        sale = _services()["inventory"].record_sale(g.current_user.id, data.get("items", []))
        return jsonify({"sale": sale.to_dict()}), 201
    except KeyError as exc:
        return jsonify({"error": str(exc)}), 404
    except (ValueError, TypeError) as exc:
        return jsonify({"error": str(exc)}), 400

# --- SUPPLIER MANAGEMENT ---

@api_bp.get("/suppliers")
@login_required({"OWNER"})
def api_list_suppliers():
    suppliers = _repos()["users"].list_by_role("SUPPLIER")
    suppliers = [s for s in suppliers if s.is_active]
    return jsonify({"suppliers": [s.to_public_dict() for s in suppliers]})


@api_bp.post("/suppliers")
@login_required({"OWNER"})
def api_create_supplier():
    data = request.get_json(silent=True) or {}
    try:
        supplier = _services()["auth"].register_user(
            data.get("full_name", ""),
            data.get("email", ""),
            data.get("password", ""),
            "SUPPLIER",
        )
        return jsonify({"supplier": supplier.to_public_dict()}), 201
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
@api_bp.patch("/suppliers/<int:supplier_id>")
@login_required({"OWNER"})
def api_update_supplier(supplier_id: int):
    data = request.get_json(silent=True) or {}
    try:
        supplier = _repos()["users"].get_by_id(supplier_id)

        if not supplier or supplier.role != "SUPPLIER" or not supplier.is_active:
            return jsonify({"error": "Tedarikçi bulunamadı"}), 404

        full_name = data.get("full_name", supplier.full_name).strip()
        email = data.get("email", supplier.email).strip().lower()

        if not full_name or not email:
            return jsonify({"error": "Ad soyad ve e-posta zorunludur."}), 400

        existing = _repos()["users"].get_by_email(email)
        if existing and existing.id != supplier_id:
            return jsonify({"error": "Bu e-posta adresi zaten kayıtlı."}), 400

        supplier.full_name = full_name
        supplier.email = email

        password = data.get("password")
        if password:
            if len(password) < 4:
                return jsonify({"error": "Şifre en az 4 karakter olmalıdır."}), 400
            supplier.password_hash = generate_password_hash(password)

        updated = _repos()["users"].update(supplier)
        return jsonify({"supplier": updated.to_public_dict()})

    except KeyError as exc:
        return jsonify({"error": str(exc)}), 404


@api_bp.delete("/suppliers/<int:supplier_id>")
@login_required({"OWNER"})
def api_delete_supplier(supplier_id: int):
    supplier = _repos()["users"].get_by_id(supplier_id)

    if not supplier or supplier.role != "SUPPLIER" or not supplier.is_active:
        return jsonify({"error": "Tedarikçi bulunamadı"}), 404

    try:
        _repos()["users"].deactivate(supplier_id)
        return jsonify({"message": "Tedarikçi pasif hale getirildi."})
    except KeyError as exc:
        return jsonify({"error": str(exc)}), 404
# --- LOW STOCK AND ALERTS ---

@api_bp.get("/inventory/low-stock")
@login_required({"OWNER", "CASHIER"})
def api_low_stock_products():
    products = _repos()["products"].list_all()
    low_stock_products = [p for p in products if p.is_low_stock]

    return jsonify({
        "low_stock_products": [p.to_dict() for p in low_stock_products]
    })


@api_bp.get("/alerts")
@login_required({"OWNER", "CASHIER"})
def api_list_alerts():
    alerts = _repos()["alerts"].list_open()

    return jsonify({
        "alerts": [a.to_dict() for a in alerts]
    })
# --- SUPPLIER ORDERS ---
@api_bp.get("/orders")
@login_required({"OWNER", "SUPPLIER"})
def api_list_orders():
    supplier_filter = g.current_user.id if g.current_user.role == "SUPPLIER" else None
    orders = _repos()["orders"].list_all(supplier_id=supplier_filter)
    return jsonify({"orders": [o.to_dict() for o in orders]})


@api_bp.post("/orders")
@login_required({"OWNER"})
def api_create_order():
    data = request.get_json(silent=True) or {}
    try:
        order = _services()["orders"].create_draft_order(
            created_by=g.current_user.id,
            supplier_id=int(data.get("supplier_id", 0)),
            raw_items=data.get("items", []),
            notes=data.get("notes", ""),
        )
        return jsonify({"order": order.to_dict()}), 201
    except KeyError as exc:
        return jsonify({"error": str(exc)}), 404
    except (ValueError, TypeError) as exc:
        return jsonify({"error": str(exc)}), 400


@api_bp.post("/orders/<int:order_id>/send")
@login_required({"OWNER"})
def api_send_order(order_id: int):
    try:
        order = _services()["orders"].send_order(order_id)
        return jsonify({"order": order.to_dict()})
    except KeyError as exc:
        return jsonify({"error": str(exc)}), 404
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


@api_bp.post("/orders/<int:order_id>/receive")
@login_required({"OWNER"})
def api_receive_order(order_id: int):
    data = request.get_json(silent=True) or {}
    try:
        order = _services()["orders"].receive_delivery(order_id, data.get("deliveries", []))
        return jsonify({"order": order.to_dict()})
    except KeyError as exc:
        return jsonify({"error": str(exc)}), 404
    except (ValueError, TypeError) as exc:
        return jsonify({"error": str(exc)}), 400


@api_bp.post("/orders/<int:order_id>/cancel")
@login_required({"OWNER", "SUPPLIER"})
def api_cancel_order(order_id: int):
    try:
        order = _services()["orders"].cancel_order(order_id, g.current_user.role, g.current_user.id)
        return jsonify({"order": order.to_dict()})
    except KeyError as exc:
        return jsonify({"error": str(exc)}), 404
    except PermissionError as exc:
        return jsonify({"error": str(exc)}), 403
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


# --- DASHBOARD & FORECAST ---
@api_bp.get("/dashboard")
@login_required({"OWNER", "CASHIER"})
def api_dashboard():
    summary = _services()["analytics"].get_dashboard_summary()
    return jsonify(summary)


@api_bp.get("/products/<int:product_id>/forecast")
@login_required({"OWNER"})
def api_product_forecast(product_id: int):
    try:
        return jsonify(_services()["analytics"].get_reorder_recommendation(product_id))
    except KeyError as exc:
        return jsonify({"error": str(exc)}), 404
