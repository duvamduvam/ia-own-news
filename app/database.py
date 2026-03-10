import aiosqlite
import json
from pathlib import Path

DB_PATH = Path("/app/data/news.db")


async def get_db():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        yield db


async def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript("""
            CREATE TABLE IF NOT EXISTS articles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                theme TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                citations TEXT DEFAULT '[]',
                sub_themes TEXT DEFAULT '[]',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS reads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                article_id INTEGER NOT NULL,
                duration_seconds INTEGER DEFAULT 0,
                rating INTEGER DEFAULT 0,
                read_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (article_id) REFERENCES articles(id)
            );

            CREATE TABLE IF NOT EXISTS profile (
                theme TEXT PRIMARY KEY,
                weight REAL DEFAULT 0.5,
                sub_weights TEXT DEFAULT '{}',
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
        """)
        await db.commit()

        # Migration : ajout de la colonne cover_image si absente
        try:
            await db.execute("ALTER TABLE articles ADD COLUMN cover_image TEXT DEFAULT NULL")
            await db.commit()
        except Exception:
            pass  # Colonne déjà présente

        # Initialiser les poids du profil si vides
        from app.config import THEMES
        for theme_key in THEMES:
            await db.execute(
                "INSERT OR IGNORE INTO profile (theme, weight) VALUES (?, 0.5)",
                (theme_key,)
            )
        await db.commit()
