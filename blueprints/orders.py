import json

from flask import (Blueprint, abort, flash, redirect, render_template, request,
                   session, url_for)

import constants
import db
from auth import login_required, role_required
from project_api import load_extra, price_usd

bp = Blueprint("orders", __name__, url_prefix="/orders")


def _order_or_404(conn, order_id):
    order = conn.execute(
        "SELECT o.*, c.name AS client_name, c.phone AS client_phone, "
        "       u.full_name AS cashier_name "
        "FROM orders o "
        "LEFT JOIN clients c ON c.id = o.client_id "
        "JOIN users u ON u.id = o.user_id "
        "WHERE o.id = ?",
        (order_id,),
    ).fetchone()
    if order is None:
        abort(404)
    return order


def _catalog(conn):
    categories = conn.execute(
        "SELECT * FROM categories WHERE is_active = 1 ORDER BY sort_order, id"
    ).fetchall()
    products = conn.execute(
        "SELECT p.*, c.name AS category_name "
        "FROM products p JOIN categories c ON c.id = p.category_id "
        "WHERE p.is_available = 1 AND c.is_active = 1 "
        "ORDER BY c.sort_order, c.id, p.id"
    ).fetchall()
    return categories, products


@bp.route("/")
@login_required
def index():
    conn = db.get_db()
    status = request.args.get("status", "").strip()
    query = request.args.get("q", "").strip()

    where, params = [], []
    if status in constants.STATUS_LABELS:
        where.append("o.status = ?")
        params.append(status)
    if query:
        where.append("(CAST(o.id AS TEXT) = ? OR c.phone LIKE ? OR c.name LIKE ?)")
        params.extend([query, f"%{query}%", f"%{query}%"])

    sql = (
        "SELECT o.*, c.name AS client_name, c.phone AS client_phone, "
        "       (SELECT COALESCE(SUM(oi.qty), 0) FROM order_items oi "
        "         WHERE oi.order_id = o.id) AS items_count "
        "FROM orders o LEFT JOIN clients c ON c.id = o.client_id"
    )
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY o.created_at DESC, o.id DESC LIMIT 200"

    orders = conn.execute(sql, params).fetchall()

    counts = {row["status"]: row["n"] for row in conn.execute(
        "SELECT status, COUNT(*) AS n FROM orders GROUP BY status"
    ).fetchall()}

    return render_template(
        "orders.html", orders=orders, counts=counts,
        status=status, query=query,
        total_count=sum(counts.values()),
    )


@bp.route("/new", methods=("GET", "POST"))
@role_required("manager", "cashier")
def new():
    conn = db.get_db()
    categories, products = _catalog(conn)
    clients = conn.execute("SELECT * FROM clients ORDER BY name").fetchall()

    if request.method == "POST":
        errors = []

        try:
            raw_items = json.loads(request.form.get("items", "[]"))
        except (TypeError, ValueError):
            raw_items = []
        if not isinstance(raw_items, list):
            raw_items = []

        # Схлопываем повторяющиеся позиции и проверяем количество.
        merged = {}
        for item in raw_items:
            if not isinstance(item, dict):
                continue
            try:
                product_id = int(item.get("id"))
                qty = int(item.get("qty"))
            except (TypeError, ValueError):
                continue
            if qty < 1 or qty > 99:
                continue
            merged[product_id] = min(99, merged.get(product_id, 0) + qty)

        order_type = request.form.get("order_type", constants.ORDER_TYPE_PICKUP)
        if order_type not in constants.ORDER_TYPE_LABELS:
            order_type = constants.ORDER_TYPE_PICKUP

        address = request.form.get("address", "").strip()
        comment = request.form.get("comment", "").strip()

        client_id = request.form.get("client_id", "").strip()
        if client_id:
            if not client_id.isdigit() or conn.execute(
                "SELECT 1 FROM clients WHERE id = ?", (int(client_id),)
            ).fetchone() is None:
                errors.append("Клиент не найден.")
                client_id = None
            else:
                client_id = int(client_id)
                client = conn.execute(
                    "SELECT * FROM clients WHERE id = ?", (client_id,)
                ).fetchone()
                if not address:
                    address = client["address"]
        else:
            client_id = None

        if not merged:
            errors.append("Корзина пуста — добавьте хотя бы одну позицию.")

        if order_type == constants.ORDER_TYPE_DELIVERY and not address:
            errors.append("Для доставки укажите адрес.")

        products_map = {}
        if merged:
            placeholders = ",".join("?" * len(merged))
            rows = conn.execute(
                "SELECT p.*, c.is_active AS category_active FROM products p "
                "JOIN categories c ON c.id = p.category_id "
                f"WHERE p.id IN ({placeholders})",
                tuple(merged),
            ).fetchall()
            products_map = {row["id"]: row for row in rows}

            for product_id in merged:
                product = products_map.get(product_id)
                if product is None:
                    errors.append("Одна из позиций не найдена в меню.")
                elif not product["is_available"] or not product["category_active"]:
                    errors.append(f"«{product['name']}» сейчас недоступна.")

        if errors:
            for error in errors:
                flash(error, "danger")
            return render_template(
                "order_form.html", categories=categories, products=products,
                clients=clients, form=request.form,
            )

        total = sum(
            products_map[pid]["price"] * qty for pid, qty in merged.items()
        )

        cursor = conn.execute(
            "INSERT INTO orders (user_id, client_id, order_type, status, address, "
            "comment, total) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (session["user_id"], client_id, order_type,
             constants.STATUS_ACCEPTED, address, comment, total),
        )
        order_id = cursor.lastrowid

        conn.executemany(
            "INSERT INTO order_items (order_id, product_id, qty, price, sum) "
            "VALUES (?, ?, ?, ?, ?)",
            [(order_id, pid, qty, products_map[pid]["price"],
              products_map[pid]["price"] * qty) for pid, qty in merged.items()],
        )
        conn.execute(
            "INSERT INTO order_status_history (order_id, status, changed_by) "
            "VALUES (?, ?, ?)",
            (order_id, constants.STATUS_ACCEPTED, session["user_id"]),
        )
        conn.commit()

        flash(f"Заказ №{order_id} оформлен на сумму {total} ₽.", "success")
        return redirect(url_for("orders.detail", order_id=order_id))

    form = {
        "client_id": request.args.get("client_id", ""),
        "order_type": constants.ORDER_TYPE_PICKUP,
        "address": "",
        "comment": "",
    }
    return render_template(
        "order_form.html", categories=categories, products=products,
        clients=clients, form=form,
    )


@bp.route("/<int:order_id>")
@login_required
def detail(order_id):
    conn = db.get_db()
    order = _order_or_404(conn, order_id)
    items = conn.execute(
        "SELECT oi.*, p.name, p.size_label FROM order_items oi "
        "JOIN products p ON p.id = oi.product_id WHERE oi.order_id = ?",
        (order_id,),
    ).fetchall()
    delivery = conn.execute(
        "SELECT * FROM deliveries WHERE order_id = ?", (order_id,)
    ).fetchone()
    history = conn.execute(
        "SELECT h.*, u.full_name AS author FROM order_status_history h "
        "LEFT JOIN users u ON u.id = h.changed_by "
        "WHERE h.order_id = ? ORDER BY h.changed_at, h.id",
        (order_id,),
    ).fetchall()

    role = session["role_code"]
    transitions = [
        status for status in constants.STATUS_TRANSITIONS.get(order["status"], ())
        if role != constants.ROLE_COOK or status in constants.COOK_ACTIONS
    ]

    extra = None
    if request.args.get("extra") == "1":
        extra = load_extra(price_usd, order["total"])

    return render_template(
        "order_detail.html", order=order, items=items, delivery=delivery,
        history=history, transitions=transitions,
        can_cancel=constants.STATUS_CANCELLED in transitions,
        extra=extra,
    )


@bp.post("/<int:order_id>/advance")
@login_required
def advance(order_id):
    conn = db.get_db()
    order = _order_or_404(conn, order_id)
    action = request.form.get("action", "").strip()
    role = session["role_code"]

    back = redirect(url_for("orders.detail", order_id=order_id))

    if role == constants.ROLE_COOK and action not in constants.COOK_ACTIONS:
        flash("Повар может только переводить заказ в «Готовится» и «Готов».", "warning")
        return back

    if action not in constants.STATUS_TRANSITIONS.get(order["status"], ()):
        flash("Этот переход для текущего статуса заказа недоступен.", "warning")
        return back

    if action == constants.STATUS_DELIVERING:
        courier = request.form.get("courier_name", "").strip()
        if order["order_type"] != constants.ORDER_TYPE_DELIVERY:
            flash("Отправить в доставку можно только заказ на доставку.", "warning")
            return back
        if not courier:
            flash("Укажите имя курьера.", "warning")
            return back
        conn.execute(
            "INSERT INTO deliveries (order_id, courier_name, address) "
            "VALUES (?, ?, ?)",
            (order_id, courier, order["address"]),
        )

    if action == constants.STATUS_COMPLETED and order["order_type"] == constants.ORDER_TYPE_DELIVERY:
        conn.execute(
            "UPDATE deliveries SET status = 'delivered', "
            "delivered_at = datetime('now', 'localtime') WHERE order_id = ?",
            (order_id,),
        )

    if action == constants.STATUS_CANCELLED and order["order_type"] == constants.ORDER_TYPE_DELIVERY:
        conn.execute("DELETE FROM deliveries WHERE order_id = ?", (order_id,))

    conn.execute(
        "UPDATE orders SET status = ?, updated_at = datetime('now', 'localtime') "
        "WHERE id = ?",
        (action, order_id),
    )
    conn.execute(
        "INSERT INTO order_status_history (order_id, status, changed_by) "
        "VALUES (?, ?, ?)",
        (order_id, action, session["user_id"]),
    )
    conn.commit()

    flash(
        f"Заказ №{order_id}: статус изменён на «{constants.STATUS_LABELS[action]}».",
        "success",
    )
    return back


@bp.route("/<int:order_id>/receipt")
@login_required
def receipt(order_id):
    conn = db.get_db()
    order = _order_or_404(conn, order_id)
    items = conn.execute(
        "SELECT oi.*, p.name, p.size_label FROM order_items oi "
        "JOIN products p ON p.id = oi.product_id WHERE oi.order_id = ?",
        (order_id,),
    ).fetchall()
    return render_template("receipt.html", order=order, items=items)
