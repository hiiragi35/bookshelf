from flask import Flask, render_template, request, redirect, url_for
import sqlite3

app = Flask(__name__)


@app.route("/")
def index():
    q = request.args.get("q", "").strip()
    status_filter = request.args.get("status", "")

    conn = sqlite3.connect("bookshelf.db")
    conn.row_factory = sqlite3.Row

    books = conn.execute(
        """
        SELECT * FROM books
        WHERE (title LIKE ? OR author LIKE ?)
        AND (? = '' OR status = ?)
        ORDER BY id DESC
        """,
        (f"%{q}%", f"%{q}%", status_filter, status_filter)
    ).fetchall()

    conn.close()

    return render_template(
        "index.html",
        books=books,
        q=q,
        status_filter=status_filter
    )



@app.route("/books", methods=["POST"])
def add_book():
    title = request.form.get("title", "").strip()
    author = request.form.get("author", "").strip()
    publisher = request.form.get("publisher", "").strip()
    confirm = request.form.get("confirm_duplicate")

    if not title or not author:
        return "書籍名と著者名は必須です", 400

    conn = sqlite3.connect("bookshelf.db")

    duplicate = conn.execute(
        """
        SELECT id FROM books
        WHERE title = ? AND author = ?
        """,
        (title, author)
    ).fetchone()

    if duplicate is not None and confirm != "yes":
        conn.close()

        return render_template(
            "duplicate.html",
            title=title,
            author=author,
            publisher=publisher
        )

    conn.execute(
        """
        INSERT INTO books (title, author, publisher)
        VALUES (?, ?, ?)
        """,
        (title, author, publisher)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("index"))

@app.route("/books/<int:book_id>/edit", methods=["GET", "POST"])
def edit_book(book_id):
    conn = sqlite3.connect("bookshelf.db")
    conn.row_factory = sqlite3.Row

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        author = request.form.get("author", "").strip()
        publisher = request.form.get("publisher", "").strip()
        status = request.form.get("status")
        finished_date = request.form.get("finished_date") or None
        review = request.form.get("review", "")
        summary = request.form.get("summary", "")

        if not title or not author or status not in (
            "unread", "reading", "finished"
        ):
            conn.close()
            return "入力内容が正しくありません", 400

        conn.execute(
            """
            UPDATE books
            SET title = ?, author = ?, publisher = ?,
                status = ?, finished_date = ?,
                review = ?, summary = ?
            WHERE id = ?
            """,
            (title, author, publisher, status,
             finished_date, review, summary, book_id)
        )

        conn.commit()
        conn.close()

        return redirect(url_for("index"))

    book = conn.execute(
        "SELECT * FROM books WHERE id = ?",
        (book_id,)
    ).fetchone()

    conn.close()

    if book is None:
        return "書籍が見つかりません", 404

    return render_template("edit.html", book=book)


@app.route("/books/<int:book_id>/delete", methods=["POST"])
def delete_book(book_id):
    conn = sqlite3.connect("bookshelf.db")

    conn.execute(
        "DELETE FROM books WHERE id = ?",
        (book_id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("index"))