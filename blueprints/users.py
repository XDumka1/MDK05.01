from flask import (Blueprint, abort, flash, redirect, render_template, request,
                   session, url_for)
from werkzeug.security import generate_password_hash

import db
from auth import role_required

bp = Blueprint("users", __name__, url_prefix="/users")


def _user_or_404(conn, user_id):
    user = conn.execute(
        "SELECT u.*, r.name AS role_name FROM users u "
        "JOIN roles r ON r.id = u.role_id WHERE u.id = ?",
        (user_id,),
    ).fetchone()
    if user is None:
        abort(404)
    return user


def _roles(conn):
    return conn.execute("SELECT * FROM roles ORDER BY id").fetchall()


def _read_form(conn, user_id=None):
    full_name = request.form.get("full_name", "").strip()
    login = request.form.get("login", "").strip()
    role_id = request.form.get("role_id", "").strip()
    password = request.form.get("password", "")
    is_active = 1 if request.form.get("is_active") else 0

    errors = []
    if not full_name:
        errors.append("Укажите ФИО сотрудника.")
    if not login:
        errors.append("Укажите логин.")
    if not role_id.isdigit():
        errors.append("Выберите роль.")

    if login:
        existing = conn.execute(
            "SELECT id FROM users WHERE login = ?", (login,)
        ).fetchone()
        if existing and existing["id"] != user_id:
            errors.append(f"Логин «{login}» уже занят.")

    if user_id is None and len(password) < 6:
        errors.append("Пароль должен быть не короче 6 символов.")
    if password and len(password) < 6:
        errors.append("Новый пароль должен быть не короче 6 символов.")
    if user_id == session.get("user_id") and not is_active:
        errors.append("Нельзя отключить собственную учётную запись.")

    return {
        "full_name": full_name,
        "login": login,
        "role_id": int(role_id) if role_id.isdigit() else None,
        "password": password,
        "is_active": is_active,
    }, errors


@bp.route("/")
@role_required("manager")
def index():
    conn = db.get_db()
    users = conn.execute(
        "SELECT u.*, r.name AS role_name, r.code AS role_code FROM users u "
        "JOIN roles r ON r.id = u.role_id ORDER BY u.id"
    ).fetchall()
    return render_template("users.html", users=users)


@bp.route("/new", methods=("GET", "POST"))
@role_required("manager")
def new():
    conn = db.get_db()
    form = {"full_name": "", "login": "", "role_id": "", "is_active": 1}

    if request.method == "POST":
        form, errors = _read_form(conn)
        if errors:
            for error in errors:
                flash(error, "danger")
        else:
            conn.execute(
                "INSERT INTO users (full_name, login, password_hash, role_id, is_active) "
                "VALUES (?, ?, ?, ?, ?)",
                (form["full_name"], form["login"],
                 generate_password_hash(form["password"]),
                 form["role_id"], form["is_active"]),
            )
            conn.commit()
            flash(f"Сотрудник «{form['full_name']}» добавлен.", "success")
            return redirect(url_for("users.index"))

    return render_template("user_form.html", form=form, roles=_roles(conn), user=None)


@bp.route("/<int:user_id>/edit", methods=("GET", "POST"))
@role_required("manager")
def edit(user_id):
    conn = db.get_db()
    user = _user_or_404(conn, user_id)
    form = dict(user)

    if request.method == "POST":
        form, errors = _read_form(conn, user_id=user_id)
        if errors:
            for error in errors:
                flash(error, "danger")
        else:
            conn.execute(
                "UPDATE users SET full_name = ?, login = ?, role_id = ?, is_active = ? "
                "WHERE id = ?",
                (form["full_name"], form["login"], form["role_id"],
                 form["is_active"], user_id),
            )
            if form["password"]:
                conn.execute(
                    "UPDATE users SET password_hash = ? WHERE id = ?",
                    (generate_password_hash(form["password"]), user_id),
                )
                flash("Пароль обновлён.", "success")
            conn.commit()
            flash("Данные сотрудника обновлены.", "success")
            return redirect(url_for("users.index"))

    return render_template("user_form.html", form=form, roles=_roles(conn), user=user)


@bp.post("/<int:user_id>/toggle")
@role_required("manager")
def toggle(user_id):
    conn = db.get_db()
    user = _user_or_404(conn, user_id)
    if user_id == session.get("user_id"):
        flash("Нельзя отключить собственную учётную запись.", "warning")
        return redirect(url_for("users.index"))

    conn.execute(
        "UPDATE users SET is_active = ? WHERE id = ?",
        (0 if user["is_active"] else 1, user_id),
    )
    conn.commit()
    flash(
        f"Учётная запись «{user['full_name']}» "
        f"{'отключена' if user['is_active'] else 'включена'}.",
        "success",
    )
    return redirect(url_for("users.index"))
