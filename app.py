import os
import sqlite3
import requests
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key")
app.config["UPLOAD_FOLDER"] = os.path.join("static", "uploads")
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
DB_NAME = "site.db"
ADMIN_LOGIN = os.environ.get("ADMIN_LOGIN", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")


def get_db():
    connection = sqlite3.connect(DB_NAME)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    db = get_db()
    db.execute("""CREATE TABLE IF NOT EXISTS gallery (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        image TEXT NOT NULL
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS news (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        text TEXT NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS feedback (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL,
        message TEXT NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )""")
    db.commit()

    # Добавляем демонстрационные записи только при первом запуске.
    if db.execute("SELECT COUNT(*) FROM gallery").fetchone()[0] == 0:
        db.execute("INSERT INTO gallery (title, image) VALUES (?, ?)",
                   ("Рабочее пространство", "/static/images/workspace.svg"))
        db.execute("INSERT INTO gallery (title, image) VALUES (?, ?)",
                   ("Командная работа", "/static/images/team.svg"))

    # Обновляем старые демонстрационные ссылки, если база уже была создана.
    db.execute("UPDATE gallery SET image = '/static/images/workspace.svg' "
               "WHERE image LIKE 'https://images.unsplash.com/photo-1497366754035%'")
    db.execute("UPDATE gallery SET image = '/static/images/team.svg' "
               "WHERE image LIKE 'https://images.unsplash.com/photo-1521737711867%'")
    if db.execute("SELECT COUNT(*) FROM news").fetchone()[0] == 0:
        db.execute("INSERT INTO news (title, text) VALUES (?, ?)",
                   ("Мы запустили новый сайт", "Теперь следить за новостями и проектами компании стало ещё удобнее."))
        db.execute("INSERT INTO news (title, text) VALUES (?, ?)",
                   ("Новые проекты", "Наша команда продолжает работать над интересными задачами."))
    db.commit()
    db.close()


def admin_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("admin_login"))
        return function(*args, **kwargs)
    return wrapper


@app.route("/")
def index():
    return render_template("index.html")


@app.get("/api/content")
def get_content():
    db = get_db()
    gallery = [dict(row) for row in db.execute("SELECT * FROM gallery ORDER BY id DESC")]
    news = [dict(row) for row in db.execute("SELECT * FROM news ORDER BY id DESC")]
    db.close()
    return jsonify({"gallery": gallery, "news": news})


@app.post("/api/feedback")
def send_feedback():
    data = request.get_json(silent=True) or {}
    name = data.get("name", "").strip()
    email = data.get("email", "").strip()
    message = data.get("message", "").strip()

    if not name or not email or not message:
        return jsonify({"error": "Заполните все поля"}), 400

    db = get_db()
    db.execute("INSERT INTO feedback (name, email, message) VALUES (?, ?, ?)",
               (name, email, message))
    db.commit()
    db.close()
    return jsonify({"message": "Сообщение отправлено!"})


@app.get("/api/weather")
def weather():
    # Интеграция со сторонним сервисом Open-Meteo.
    try:
        response = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={"latitude": 55.75, "longitude": 37.62,
                    "current": "temperature_2m"},
            timeout=5
        )
        response.raise_for_status()
        data = response.json()
        return jsonify({"temperature": data["current"]["temperature_2m"],
                        "city": "Москва"})
    except (requests.RequestException, KeyError):
        return jsonify({"error": "Погода сейчас недоступна"}), 503


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        login = request.form.get("login", "")
        password = request.form.get("password", "")
        # Пароль хранится в виде хеша, а не в открытом виде.
        saved_hash = generate_password_hash(ADMIN_PASSWORD)
        if login == ADMIN_LOGIN and check_password_hash(saved_hash, password):
            session["admin"] = True
            return redirect(url_for("admin_panel"))
        flash("Неверный логин или пароль")
    return render_template("login.html")


@app.get("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("admin_login"))


@app.route("/admin", methods=["GET", "POST"])
@admin_required
def admin_panel():
    db = get_db()

    if request.method == "POST":
        action = request.form.get("action")

        if action == "add_news":
            title = request.form.get("title", "").strip()
            text = request.form.get("text", "").strip()
            if title and text:
                db.execute("INSERT INTO news (title, text) VALUES (?, ?)", (title, text))
                db.commit()
                flash("Новость добавлена")

        elif action == "add_gallery":
            title = request.form.get("gallery_title", "").strip()
            image_url = request.form.get("image_url", "").strip()
            uploaded_file = request.files.get("image_file")
            image = image_url

            if uploaded_file and uploaded_file.filename:
                filename = secure_filename(uploaded_file.filename)
                extension = os.path.splitext(filename)[1].lower()
                if extension in [".jpg", ".jpeg", ".png", ".webp", ".gif"]:
                    uploaded_file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
                    image = url_for("static", filename="uploads/" + filename)

            if title and image:
                db.execute("INSERT INTO gallery (title, image) VALUES (?, ?)", (title, image))
                db.commit()
                flash("Изображение добавлено")

        elif action == "delete_news":
            db.execute("DELETE FROM news WHERE id = ?", (request.form.get("id"),))
            db.commit()
            flash("Новость удалена")

        elif action == "delete_gallery":
            db.execute("DELETE FROM gallery WHERE id = ?", (request.form.get("id"),))
            db.commit()
            flash("Изображение удалено")

        elif action == "delete_feedback":
            db.execute("DELETE FROM feedback WHERE id = ?", (request.form.get("id"),))
            db.commit()

        db.close()
        return redirect(url_for("admin_panel"))

    news = db.execute("SELECT * FROM news ORDER BY id DESC").fetchall()
    gallery = db.execute("SELECT * FROM gallery ORDER BY id DESC").fetchall()
    feedback = db.execute("SELECT * FROM feedback ORDER BY id DESC").fetchall()
    db.close()
    return render_template("admin.html", news=news, gallery=gallery, feedback=feedback)


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
