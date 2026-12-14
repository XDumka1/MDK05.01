from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

import db
from auth import role_required

bp = Blueprint("menu", __name__, url_prefix="/menu")


def _fetch_menu(conn):
    categories = conn.execute(
        "SELECT c.*, "
        "       (SELECT COUNT(*) FROM products p WHERE p.category_id = c.id) AS products_count "
        "FROM categories c ORDER BY c.sort_order, c.id"
    ).fetchall()
    products = conn.execute(
        "SELECT p.*, c.name AS category_name "
        "FROM products p JOIN categories c ON c.id = p.category_id "
        "ORDER BY c.sort_order, c.id, p.id"
    ).fetchall()
    grouped = {c["id"]: [] for c in categories}
    for product in products:
        grouped[product["category_id"]].append(product)
    return categories, grouped


def _category_or_404(conn, category_id):
    category = conn.execute(
        "SELECT * FROM categories WHERE id = ?", (category_id,)
    ).fetchone()
    if category is None:
        abort(404)
    return category


def _product_or_404(conn, product_id):
    product = conn.execute(
        "SELECT * FROM products WHERE id = ?", (product_id,)
    ).fetchone()
    if product is None:
        abort(404)
    return product


def _read_product_form():
    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()
    size_label = request.form.get("size_label", "").strip()
    price_raw = request.form.get("price", "").strip()
    category_id = request.form.get("category_id", "").strip()

    errors = []
    if not name:
        errors.append("Укажите название позиции.")
    if not category_id.isdigit():
        errors.append("Выберите категорию.")
    try:
        price = int(price_raw)
        if price < 0:
            errors.append("Цена не может быть отрицательной.")
    except ValueError:
        price = 0
        errors.append("Цена должна быть целым числом.")

    return {
        "name": name,
        "description": description,
        "size_label": size_label,
        "price": price,
        "category_id": int(category_id) if category_id.isdigit() else None,
    }, errors


@bp.route("/")
@role_required("manager")
def index():
    conn = db.get_db()
    categories, grouped = _fetch_menu(conn)
    return render_template("menu.html", categories=categories, grouped=grouped)


@bp.post("/categories/add")
@role_required("manager")
def category_add():
    name = request.form.get("name", "").strip()
    sort_raw = request.form.get("sort_order", "0").strip()
    if not name:
        flash("Укажите название категории.", "danger")
        return redirect(url_for("menu.index"))

    sort_order = int(sort_raw) if sort_raw.lstrip("-").isdigit() else 0
    conn = db.get_db()
    conn.execute(
        "INSERT INTO categories (name, sort_order) VALUES (?, ?)", (name, sort_order)
    )
    conn.commit()
    flash(f"Категория «{name}» добавлена.", "success")
    return redirect(url_for("menu.index"))


@bp.post("/categories/<int:category_id>/edit")
@role_required("manager")
def category_edit(category_id):
    conn = db.get_db()
    _category_or_404(conn, category_id)
    name = request.form.get("name", "").strip()
    if not name:
        flash("Название категории не может быть пустым.", "danger")
        return redirect(url_for("menu.index"))

    conn.execute("UPDATE categories SET name = ? WHERE id = ?", (name, category_id))
    conn.commit()
    flash("Категория обновлена.", "success")
    return redirect(url_for("menu.index"))


@bp.post("/categories/<int:category_id>/toggle")
@role_required("manager")
def category_toggle(category_id):
    conn = db.get_db()
    category = _category_or_404(conn, category_id)
    conn.execute(
        "UPDATE categories SET is_active = ? WHERE id = ?",
        (0 if category["is_active"] else 1, category_id),
    )
    conn.commit()
    flash("Видимость категории изменена.", "success")
    return redirect(url_for("menu.index"))


@bp.post("/categories/<int:category_id>/delete")
@role_required("manager")
def category_delete(category_id):
    conn = db.get_db()
    category = _category_or_404(conn, category_id)
    count = conn.execute(
        "SELECT COUNT(*) AS n FROM products WHERE category_id = ?", (category_id,)
    ).fetchone()["n"]
    if count:
        flash(
            f"Нельзя удалить категорию «{category['name']}»: в ней {count} позиций. "
            "Сначала перенесите или удалите их.",
            "warning",
        )
    else:
        conn.execute("DELETE FROM categories WHERE id = ?", (category_id,))
        conn.commit()
        flash("Категория удалена.", "success")
    return redirect(url_for("menu.index"))


@bp.route("/products/new", methods=("GET", "POST"))
@role_required("manager")
def product_new():
    conn = db.get_db()
    categories = conn.execute(
        "SELECT * FROM categories ORDER BY sort_order, id"
    ).fetchall()
    if not categories:
        flash("Сначала создайте хотя бы одну категорию.", "warning")
        return redirect(url_for("menu.index"))

    form = {
        "name": "",
        "description": "",
        "size_label": "",
        "price": "",
        "category_id": request.args.get("category", categories[0]["id"]),
    }

    if request.method == "POST":
        form, errors = _read_product_form()
        if errors:
            for error in errors:
                flash(error, "danger")
        else:
            conn.execute(
                "INSERT INTO products (category_id, name, description, size_label, price) "
                "VALUES (?, ?, ?, ?, ?)",
                (form["category_id"], form["name"], form["description"],
                 form["size_label"], form["price"]),
            )
            conn.commit()
            flash(f"Позиция «{form['name']}» добавлена в меню.", "success")
            return redirect(url_for("menu.index"))

    return render_template(
        "product_form.html", form=form, categories=categories, product=None
    )


@bp.route("/products/<int:product_id>/edit", methods=("GET", "POST"))
@role_required("manager")
def product_edit(product_id):
    conn = db.get_db()
    product = _product_or_404(conn, product_id)
    categories = conn.execute(
        "SELECT * FROM categories ORDER BY sort_order, id"
    ).fetchall()

    form = dict(product)
    if request.method == "POST":
        form, errors = _read_product_form()
        if errors:
            for error in errors:
                flash(error, "danger")
        else:
            conn.execute(
                "UPDATE products SET category_id = ?, name = ?, description = ?, "
                "size_label = ?, price = ? WHERE id = ?",
                (form["category_id"], form["name"], form["description"],
                 form["size_label"], form["price"], product_id),
            )
            conn.commit()
            flash("Позиция меню обновлена.", "success")
            return redirect(url_for("menu.index"))

    return render_template(
        "product_form.html", form=form, categories=categories, product=product
    )


@bp.post("/products/<int:product_id>/toggle")
@role_required("manager")
def product_toggle(product_id):
    conn = db.get_db()
    product = _product_or_404(conn, product_id)
    conn.execute(
        "UPDATE products SET is_available = ? WHERE id = ?",
        (0 if product["is_available"] else 1, product_id),
    )
    conn.commit()
    flash(
        f"«{product['name']}» {'снята с продажи' if product['is_available'] else 'снова в продаже'}.",
        "success",
    )
    return redirect(url_for("menu.index"))


@bp.post("/products/<int:product_id>/delete")
@role_required("manager")
def product_delete(product_id):
    conn = db.get_db()
    product = _product_or_404(conn, product_id)
    used = conn.execute(
        "SELECT COUNT(*) AS n FROM order_items WHERE product_id = ?", (product_id,)
    ).fetchone()["n"]
    if used:
        flash(
            f"«{product['name']}» уже есть в заказах ({used} раз), удалить нельзя. "
            "Снимите позицию с продажи.",
            "warning",
        )
    else:
        conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
        conn.commit()
        flash("Позиция удалена из меню.", "success")
    return redirect(url_for("menu.index"))
