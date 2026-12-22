import os
import secrets
from flask import Flask, jsonify, request
from app.db import get_connection, init_db


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    app.config["NOTES_DB_PATH"] = os.environ.get("NOTES_DB_PATH", "data/notes.db")
    app.config["DEBUG"] = False

    if test_config:
        app.config.update(test_config)

    init_db(app.config["NOTES_DB_PATH"])

    @app.after_request
    def add_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        return response

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"}), 200

    @app.get("/notes")
    def list_notes():
        query = request.args.get("q", "").strip()
        with get_connection(app.config["NOTES_DB_PATH"]) as conn:
            if query:
                rows = conn.execute(
                    "SELECT id, title, content FROM notes WHERE title LIKE ? ORDER BY id",
                    (f"%{query}%",),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT id, title, content FROM notes ORDER BY id"
                ).fetchall()
        return jsonify([dict(r) for r in rows]), 200

    @app.post("/notes")
    def create_note():
        data = request.get_json(silent=True) or {}
        title = str(data.get("title", "")).strip()
        content = str(data.get("content", "")).strip()

        if not title or not content or len(title) > 100 or len(content) > 1000:
            return jsonify({"error": "Valid title (1-100) and content (1-1000) required"}), 400

        with get_connection(app.config["NOTES_DB_PATH"]) as conn:
            cursor = conn.execute(
                "INSERT INTO notes (title, content) VALUES (?, ?)",
                (title, content),
            )
            conn.commit()
            note_id = cursor.lastrowid

        return jsonify({"id": note_id, "title": title, "content": content}), 201

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")), debug=False)
