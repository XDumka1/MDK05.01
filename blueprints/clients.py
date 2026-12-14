from flask import (Blueprint, abort, flash, redirect, render_template, request,
                   url_for)

import db
from auth import login_required, role_required

bp = Blueprint("clients", __name__, url_prefix="/clients")


def _client_or_404(conn, client_id):
    client = conn.execute(
        "SELECT * FROM clients WHERE id = ?", (client_id,)
    ).fetchone()
    if client is None:
        abort(404)
    return client


def _read_form():
    name = request.form.get("name", "").strip()
    phone = request.form.get("phone", "").strip()
    address = request.form.get("address", "").strip()
    note = request.form.get("note", "").strip()

    errors = []
    if not name:
        errors.append("Укажите имя клиента.")
    if not phone:
        errors.append("Укажите телефон клиента.")

    return {"name": name, "phone": phone, "address": address, "note": note}, errors


@bp.route("/")
@login_required
def index():
    conn = db.get_db()
    query = request.args.get("q", "").strip()
    sql = (
        "SELECT c.*, "
        "       (SELECT COUNT(*) FROM orders o WHERE o.client_id = c.id) AS orders_count, "
        "       (SELECT COALESCE(SUM(o.total), 0) FROM orders o "
        "         WHERE o.client_id = c.id AND o.status = 'completed') AS total_spent "
        "FROM clients c"
    )
    params = []
    if query:
        sql += " WHERE c.name LIKE ? OR c.phone LIKE ?"
        params = [f"%{query}%", f"%{query}%"]
    sql += " ORDER BY c.name"
    clients = conn.execute(sql, params).fetchall()
    return render_template("clients.html", clients=clients, query=query)


@bp.route("/new", methods=("GET", "POST"))
@role_required("manager", "cashier")
def new():
    form = {"name": "", "phone": "", "address": "", "note": ""}
    if request.method == "POST":
        form, errors = _read_form()
        if errors:
            for error in errors:
                flash(error, "danger")
        else:
            conn = db.get_db()
            cursor = conn.execute(
                "INSERT INTO clients (name, phone, address, note) VALUES (?, ?, ?, ?)",
                (form["name"], form["phone"], form["address"], form["note"]),
            )
            conn.commit()
            flash(f"Клиент «{form['name']}» добавлен.", "success")
            return redirect(url_for("clients.detail", client_id=cursor.lastrowid))
    return render_template("client_form.html", form=form, client=None)


@bp.route("/<int:client_id>")
@login_required
def detail(client_id):
    conn = db.get_db()
    client = _client_or_404(conn, client_id)
    orders = conn.execute(
        "SELECT * FROM orders WHERE client_id = ? ORDER BY created_at DESC",
        (client_id,),
    ).fetchall()
    stats = conn.execute(
        "SELECT COUNT(*) AS orders_count, "
        "       COALESCE(SUM(CASE WHEN status = 'completed' THEN total END), 0) AS total_spent "
        "FROM orders WHERE client_id = ?",
        (client_id,),
    ).fetchone()
    return render_template(
        "client_detail.html", client=client, orders=orders, stats=stats
    )


@bp.route("/<int:client_id>/edit", methods=("GET", "POST"))
@role_required("manager", "cashier")
def edit(client_id):
    conn = db.get_db()
    client = _client_or_404(conn, client_id)
    form = dict(client)

    if request.method == "POST":
        form, errors = _read_form()
        if errors:
            for error in errors:
                flash(error, "danger")
        else:
            conn.execute(
                "UPDATE clients SET name = ?, phone = ?, address = ?, note = ? "
                "WHERE id = ?",
                (form["name"], form["phone"], form["address"], form["note"], client_id),
            )
            conn.commit()
            flash("Данные клиента обновлены.", "success")
            return redirect(url_for("clients.detail", client_id=client_id))

    return render_template("client_form.html", form=form, client=client)


@bp.post("/<int:client_id>/delete")
@role_required("manager", "cashier")
def delete(client_id):
    conn = db.get_db()
    client = _client_or_404(conn, client_id)
    count = conn.execute(
        "SELECT COUNT(*) AS n FROM orders WHERE client_id = ?", (client_id,)
    ).fetchone()["n"]
    if count:
        flash(
            f"У клиента «{client['name']}» есть заказы ({count}). "
            "Удаление запрещено, чтобы не потерять историю.",
            "warning",
        )
    else:
        conn.execute("DELETE FROM clients WHERE id = ?", (client_id,))
        conn.commit()
        flash("Клиент удалён.", "success")
        return redirect(url_for("clients.index"))
    return redirect(url_for("clients.detail", client_id=client_id))
