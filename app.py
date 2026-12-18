from flask import Flask, render_template, request, redirect, url_for
import sqlite3

app = Flask(__name__)


@app.route("/")
def index():
    conn = sqlite3.connect("bookshelf.db")
    conn.row_factory = sqlite3.Row

    books = conn.execute(
        "SELECT * FROM books ORDER BY id DESC"
    ).fetchall()

    conn.close()

    return render_template("index.html", books=books)


@app.route("/books", methods=["POST"])
def add_book():
    title = request.form.get("title", "").strip()
    author = request.form.get("author", "").strip()
    publisher = request.form.get("publisher", "").strip()

    if not title or not author:
        return "書籍名と著者名は必須です", 400

    conn = sqlite3.connect("bookshelf.db")

    conn.execute(
        "INSERT INTO books (title, author, publisher) VALUES (?, ?, ?)",
        (title, author, publisher)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("index"))