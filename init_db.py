from pathlib import Path
from contextlib import closing

from app import app, get_db_connection


database = Path(app.config["DATABASE"])
database.parent.mkdir(parents=True, exist_ok=True)

schema_path = Path(app.root_path) / "schema.sql"

with closing(get_db_connection()) as conn:
    conn.executescript(
        schema_path.read_text(encoding="utf-8")
    )
    conn.commit()

print("Database initialized successfully!")