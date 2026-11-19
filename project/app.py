"""
Entry Point Aplikasi
======================
Jalankan dengan:  python app.py
Atau (mode dev):  flask --app app run --debug
"""

import os
from dotenv import load_dotenv

load_dotenv()  # muat variabel dari file .env SEBELUM config.py dibaca

from app import create_app  # noqa: E402  (import setelah load_dotenv() disengaja)

app = create_app(os.environ.get("FLASK_ENV", "development"))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=app.config.get("DEBUG", True))
