import sqlite3
from pathlib import Path
from contextlib import closing

import pytest

from app import app


PROJECT_DIR = Path(__file__).resolve().parents[1]


@pytest.fixture
def db_path(tmp_path):
    database = tmp_path / "test.db"

    with closing(sqlite3.connect(database)) as conn:
        schema = (PROJECT_DIR / "schema.sql").read_text(
            encoding="utf-8"
        )
        conn.executescript(schema)

    return database


@pytest.fixture
def client(db_path, monkeypatch):
    monkeypatch.setitem(
        app.config, "DATABASE", db_path
    )
    monkeypatch.setitem(
        app.config, "TESTING", True
    )

    with app.test_client() as client:
        yield client


def insert_book(db_path, title, author, status="unread"):
    with closing(sqlite3.connect(db_path)) as conn:
        cursor = conn.execute(
            """
            INSERT INTO books (title, author, status)
            VALUES (?, ?, ?)
            """,
            (title, author, status)
        )
        conn.commit()
        return cursor.lastrowid


def read_books(db_path):
    with closing(sqlite3.connect(db_path)) as conn:
        return conn.execute(
            "SELECT title, author, status FROM books ORDER BY id"
        ).fetchall()

def test_index(client):
    response = client.get("/")

    assert response.status_code == 200

def test_add_book(client, db_path):
    response = client.post("/books", data={
        "title": "能力構築競争",
        "author": "藤本隆宏",
        "publisher": "中央公論新社"
    })

    assert response.status_code == 302

    assert read_books(db_path) == [
        ("能力構築競争", "藤本隆宏", "unread")
    ]

def test_empty_title(client, db_path):
    response = client.post("/books", data={
        "title": "",
        "author": "藤本隆宏"
    })

    assert response.status_code == 400
    assert read_books(db_path) == []


def test_edit_book(client, db_path):
    book_id = insert_book(
        db_path, "能力構築競争", "藤本隆宏"
    )

    response = client.post(
        f"/books/{book_id}/edit",
        data={
            "title": "能力構築競争",
            "author": "藤本隆宏",
            "publisher": "中央公論新社",
            "status": "finished",
            "finished_date": "2026-12-19",
            "review": "面白かった",
            "summary": "組織能力について"
        }
    )

    assert response.status_code == 302

    assert read_books(db_path) == [
        ("能力構築競争", "藤本隆宏", "finished")
    ]


def test_delete_book(client, db_path):
    book_id = insert_book(
        db_path, "方法序説", "デカルト"
    )

    response = client.post(
        f"/books/{book_id}/delete"
    )

    assert response.status_code == 302
    assert read_books(db_path) == []


def test_duplicate_book(client, db_path):
    insert_book(db_path, "方法序説", "デカルト")

    response = client.post("/books", data={
        "title": "方法序説",
        "author": "デカルト"
    })

    assert response.status_code == 200
    assert "重複登録の確認" in response.get_data(as_text=True)
    assert len(read_books(db_path)) == 1


def test_search(client, db_path):
    insert_book(
        db_path, "経済学入門", "著者A"
    )
    insert_book(
        db_path, "経済学応用", "著者B", "finished"
    )
    insert_book(
        db_path, "方法序説", "デカルト"
    )

    response = client.get(
        "/", query_string={
            "q": "経済学",
            "status": "unread"
        }
    )

    html = response.get_data(as_text=True)


def test_dashboard(client, db_path):
    insert_book(db_path, "君主論", "マキャヴェリ")
    insert_book(
        db_path, "方法序説", "デカルト", "finished"
    )

    response = client.get("/dashboard")

    assert response.status_code == 200
    assert "50.0%" in response.get_data(as_text=True)