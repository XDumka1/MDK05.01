from datetime import date, timedelta

from flask import Blueprint, render_template, request

import constants
import db
from auth import role_required

bp = Blueprint("reports", __name__, url_prefix="/reports")


def _parse_date(value, default):
    try:
        return date.fromisoformat(value).isoformat()
    except (TypeError, ValueError):
        return default.isoformat()


@bp.route("/")
@role_required("manager")
def index():
    conn = db.get_db()
    today = date.today()
    date_from = _parse_date(request.args.get("date_from"), today - timedelta(days=29))
    date_to = _parse_date(request.args.get("date_to"), today)

    params = (date_from, date_to)
    summary = conn.execute(
        """
        SELECT COUNT(*) AS completed_count,
               COALESCE(SUM(total), 0) AS revenue,
               COALESCE(AVG(total), 0) AS avg_check
        FROM orders
        WHERE status = 'completed' AND date(created_at) BETWEEN ? AND ?
        """,
        params,
    ).fetchone()

    cancelled = conn.execute(
        "SELECT COUNT(*) AS n FROM orders "
        "WHERE status = 'cancelled' AND date(created_at) BETWEEN ? AND ?",
        params,
    ).fetchone()["n"]

    by_day = conn.execute(
        """
        SELECT date(created_at) AS day, COUNT(*) AS orders_count,
               SUM(total) AS revenue
        FROM orders
        WHERE status = 'completed' AND date(created_at) BETWEEN ? AND ?
        GROUP BY date(created_at)
        ORDER BY day DESC
        """,
        params,
    ).fetchall()

    top_products = conn.execute(
        """
        SELECT p.name, p.size_label, c.name AS category_name,
               SUM(oi.qty) AS qty, SUM(oi.sum) AS revenue
        FROM order_items oi
        JOIN orders o ON o.id = oi.order_id
        JOIN products p ON p.id = oi.product_id
        JOIN categories c ON c.id = p.category_id
        WHERE o.status = 'completed' AND date(o.created_at) BETWEEN ? AND ?
        GROUP BY p.id
        ORDER BY qty DESC
        LIMIT 10
        """,
        params,
    ).fetchall()

    by_type = conn.execute(
        """
        SELECT order_type, COUNT(*) AS orders_count, SUM(total) AS revenue
        FROM orders
        WHERE status = 'completed' AND date(created_at) BETWEEN ? AND ?
        GROUP BY order_type
        """,
        params,
    ).fetchall()

    return render_template(
        "reports.html", date_from=date_from, date_to=date_to,
        summary=summary, cancelled=cancelled, by_day=by_day,
        top_products=top_products, by_type=by_type,
        order_type_labels=constants.ORDER_TYPE_LABELS,
    )
