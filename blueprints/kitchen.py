from flask import Blueprint, render_template, session

import constants
import db
from auth import role_required

bp = Blueprint("kitchen", __name__, url_prefix="/kitchen")


@bp.route("/")
@role_required("manager", "cook")
def index():
    conn = db.get_db()
    orders = conn.execute(
        "SELECT o.*, c.name AS client_name, "
        "       (SELECT GROUP_CONCAT(p.name || ' ' || p.size_label || ' ×' || oi.qty, '; ') "
        "          FROM order_items oi JOIN products p ON p.id = oi.product_id "
        "         WHERE oi.order_id = o.id) AS items_text "
        "FROM orders o LEFT JOIN clients c ON c.id = o.client_id "
        "WHERE o.status IN ('accepted', 'preparing', 'ready') "
        "ORDER BY o.created_at"
    ).fetchall()

    columns = {
        constants.STATUS_ACCEPTED: [],
        constants.STATUS_PREPARING: [],
        constants.STATUS_READY: [],
    }
    for order in orders:
        columns[order["status"]].append(order)

    return render_template(
        "kitchen.html", columns=columns,
        role=session["role_code"],
    )
