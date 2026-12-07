from functools import wraps
from flask import session, jsonify, g, current_app


def get_current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    user = current_app.extensions["repos"]["users"].get_by_id(user_id)
    if user is None or not user.is_active:
        session.pop("user_id", None)
        return None
    return user


def login_required(roles: set[str] | None = None):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = get_current_user()
            if not user:
                return jsonify({"error": "Oturum açmanız gerekiyor."}), 401
            if roles and user.role not in roles:
                return jsonify({"error": "Bu işlem için yetkiniz bulunmuyor."}), 403
            g.current_user = user
            return fn(*args, **kwargs)

        return wrapper

    return decorator
