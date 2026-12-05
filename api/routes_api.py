from flask import Blueprint, request, jsonify, session, current_app, g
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
