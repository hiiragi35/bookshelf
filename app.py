import os
from pathlib import Path
from uuid import uuid4
from PIL import Image, ImageOps
from flask import Flask, render_template, request, redirect, url_for
import sqlite3

app = Flask(__name__)

app.config["DATABASE"] = Path(
    os.environ.get(
        "BOOKSHELF_DB_PATH",
        str(Path(app.root_path) / "bookshelf.db")
    )
)


def get_db_connection():
    return sqlite3.connect(app.config["DATABASE"])

app.config["MAX_CONTENT_LENGTH"] = 6 * 1024 * 1024

COVER_DIR = Path(app.static_folder) / "covers"
COVER_DIR.mkdir(parents=True, exist_ok=True)

def remove_cover_file(cover_path):
    if not cover_path:
        return

    covers_dir = (Path(app.static_folder) / "covers").resolve()
    image_path = (Path(app.static_folder) / cover_path).resolve()

    if image_path.parent != covers_dir:
        return

    try:
        image_path.unlink(missing_ok=True)
    except OSError as e:
        app.logger.warning("Failed to delete cover: %s", e)

@app.route("/")
def index():
    q = request.args.get("q", "").strip()
    status_filter = request.args.get("status", "")

    conn = get_db_connection()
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

    conn = get_db_connection()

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
    conn = get_db_connection()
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
    conn = get_db_connection()

    book = conn.execute(
        "SELECT cover_path FROM books WHERE id = ?",
        (book_id,)
    ).fetchone()

    if book is None:
        conn.close()
        return "書籍が見つかりません", 404

    cover_path = book[0]

    conn.execute(
        "DELETE FROM books WHERE id = ?",
        (book_id,)
    )

    conn.commit()
    conn.close()

    remove_cover_file(cover_path)

    return redirect(url_for("index"))


@app.route("/books/<int:book_id>/cover", methods=["POST"])
def upload_cover(book_id):
    file = request.files.get("cover")

    if not file or not file.filename:
        return "画像を選択してください", 400

    conn = get_db_connection()

    book = conn.execute(
        "SELECT id FROM books WHERE id = ?",
        (book_id,)
    ).fetchone()

    conn.close()

    if book is None:
        return "書籍が見つかりません", 404

    filename = uuid4().hex + ".jpg"
    destination = COVER_DIR / filename

    try:
        with Image.open(
            file.stream,
            formats=["JPEG", "PNG", "WEBP"]
        ) as image:

            if image.width * image.height > 20000000:
                return "画像の解像度が大きすぎます", 400

            image = ImageOps.exif_transpose(image)
            image = image.convert("RGB")
            image.thumbnail((900, 1200))

            image.save(destination, "JPEG", quality=90)

    except (OSError, ValueError, Image.DecompressionBombError):
        return "有効な画像ファイルではありません", 400

    cover_path = "covers/" + filename

    conn = get_db_connection()

    old_book = conn.execute(
        "SELECT cover_path FROM books WHERE id = ?",
        (book_id,)
    ).fetchone()

    old_cover_path = old_book[0] if old_book else None

    conn.execute(
        "UPDATE books SET cover_path = ? WHERE id = ?",
        (cover_path, book_id)
    )

    conn.commit()
    conn.close()

    remove_cover_file(old_cover_path)

    return redirect(url_for("edit_book", book_id=book_id))


@app.route("/dashboard")
def dashboard():
    conn = get_db_connection()

    rows = conn.execute(
        """
        SELECT status, COUNT(*) AS count
        FROM books
        GROUP BY status
        """
    ).fetchall()

    conn.close()

    counts = {
        "unread": 0,
        "reading": 0,
        "finished": 0
    }

    for status, count in rows:
        counts[status] = count

    total = sum(counts.values())

    if total > 0:
        finished_rate = round(
            counts["finished"] / total * 100, 1
        )
    else:
        finished_rate = 0

    return render_template(
        "dashboard.html",
        counts=counts,
        total=total,
        finished_rate=finished_rate
    )


@app.route("/books/<int:book_id>/cover/delete", methods=["POST"])
def delete_cover(book_id):
    conn = get_db_connection()

    book = conn.execute(
        "SELECT cover_path FROM books WHERE id = ?",
        (book_id,)
    ).fetchone()

    if book is None:
        conn.close()
        return "書籍が見つかりません", 404

    cover_path = book[0]

    conn.execute(
        "UPDATE books SET cover_path = NULL WHERE id = ?",
        (book_id,)
    )

    conn.commit()
    conn.close()

    remove_cover_file(cover_path)

    return redirect(url_for("edit_book", book_id=book_id))