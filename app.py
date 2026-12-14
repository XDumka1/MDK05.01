from flask import Flask, render_template, session

import auth
import constants
import db
from blueprints.clients import bp as clients_bp
from blueprints.kitchen import bp as kitchen_bp
from blueprints.menu import bp as menu_bp
from blueprints.orders import bp as orders_bp
from blueprints.reports import bp as reports_bp
from blueprints.users import bp as users_bp
from config import Config


def money(value):
    try:
        return f"{int(value):,}".replace(",", " ")
    except (TypeError, ValueError):
        return value


def dt(value):
    """'2026-12-14 18:30:00' -> '14.12.2026 18:30'."""
    if not value:
        return "—"
    value = str(value)
    try:
        date_part, time_part = value.split(" ")
        y, m, d = date_part.split("-")
        return f"{d}.{m}.{y} {time_part[:5]}"
    except ValueError:
        return value


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    auth.init_app(app)

    app.register_blueprint(menu_bp)
    app.register_blueprint(orders_bp)
    app.register_blueprint(kitchen_bp)
    app.register_blueprint(clients_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(reports_bp)

    app.jinja_env.filters["money"] = money
    app.jinja_env.filters["dt"] = dt

    @app.context_processor
    def inject_globals():
        user = None
        if session.get("user_id"):
            user = {
                "id": session["user_id"],
                "name": session["user_name"],
                "role_code": session["role_code"],
                "role_name": session["role_name"],
            }
        return {
            "current_user": user,
            "STATUS_LABELS": constants.STATUS_LABELS,
            "STATUS_BADGES": constants.STATUS_BADGES,
            "ORDER_TYPE_LABELS": constants.ORDER_TYPE_LABELS,
            "ROLE_LABELS": constants.ROLE_LABELS,
            "ACTIVE_STATUSES": constants.ACTIVE_STATUSES,
        }

    @app.route("/")
    @auth.login_required
    def dashboard():
        conn = db.get_db()
        stats = conn.execute(
            """
            SELECT
              (SELECT COUNT(*) FROM orders
                WHERE date(created_at) = date('now', 'localtime')) AS today_orders,
              (SELECT COALESCE(SUM(total), 0) FROM orders
                WHERE date(created_at) = date('now', 'localtime')
                  AND status = 'completed') AS today_revenue,
              (SELECT COUNT(*) FROM orders
                WHERE status IN ('accepted', 'preparing', 'ready', 'delivering')) AS active_orders,
              (SELECT COUNT(*) FROM clients) AS clients_count
            """
        ).fetchone()

        active = conn.execute(
            """
            SELECT o.*, c.name AS client_name,
                   (SELECT COALESCE(SUM(oi.qty), 0) FROM order_items oi
                     WHERE oi.order_id = o.id) AS items_count
            FROM orders o
            LEFT JOIN clients c ON c.id = o.client_id
            WHERE o.status IN ('accepted', 'preparing', 'ready', 'delivering')
            ORDER BY o.created_at DESC
            LIMIT 8
            """
        ).fetchall()

        return render_template(
            "dashboard.html", stats=stats, active=active,
            role=session["role_code"],
        )

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
