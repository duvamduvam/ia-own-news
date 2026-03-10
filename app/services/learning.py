import json
import aiosqlite
from datetime import datetime


WEIGHT_READ = 0.02      # Lire un article
WEIGHT_LIKE = 0.10      # Pouce haut
WEIGHT_DISLIKE = -0.08  # Pouce bas
WEIGHT_MIN = 0.0
WEIGHT_MAX = 1.0


def _clamp(value: float) -> float:
    return max(WEIGHT_MIN, min(WEIGHT_MAX, value))


async def record_read(db: aiosqlite.Connection, article_id: int, duration_seconds: int):
    """Enregistre une lecture et met à jour le profil."""
    # Récupérer le thème et les sous-thèmes de l'article
    async with db.execute(
        "SELECT theme, sub_themes FROM articles WHERE id = ?", (article_id,)
    ) as cursor:
        row = await cursor.fetchone()

    if not row:
        return

    theme = row["theme"]
    sub_themes = json.loads(row["sub_themes"] or "[]")

    # Enregistrer la lecture
    await db.execute(
        "INSERT INTO reads (article_id, duration_seconds) VALUES (?, ?)",
        (article_id, duration_seconds),
    )

    # Mettre à jour le poids du thème (lecture = signal faible)
    await _update_weight(db, theme, WEIGHT_READ, sub_themes)
    await db.commit()


async def record_rating(db: aiosqlite.Connection, article_id: int, rating: int):
    """
    Enregistre une note explicite et met à jour le profil.
    rating: 1 (like) ou -1 (dislike)
    """
    async with db.execute(
        "SELECT theme, sub_themes FROM articles WHERE id = ?", (article_id,)
    ) as cursor:
        row = await cursor.fetchone()

    if not row:
        return

    theme = row["theme"]
    sub_themes = json.loads(row["sub_themes"] or "[]")

    delta = WEIGHT_LIKE if rating > 0 else WEIGHT_DISLIKE

    # Mettre à jour la dernière lecture avec la note
    await db.execute(
        """UPDATE reads SET rating = ?
           WHERE article_id = ? AND id = (
               SELECT id FROM reads WHERE article_id = ? ORDER BY read_at DESC LIMIT 1
           )""",
        (rating, article_id, article_id),
    )

    await _update_weight(db, theme, delta, sub_themes)
    await db.commit()


async def _update_weight(
    db: aiosqlite.Connection, theme: str, delta: float, sub_themes: list
):
    """Met à jour le poids d'un thème et de ses sous-thèmes."""
    # Récupérer le profil actuel
    async with db.execute(
        "SELECT weight, sub_weights FROM profile WHERE theme = ?", (theme,)
    ) as cursor:
        row = await cursor.fetchone()

    if not row:
        current_weight = 0.5
        sub_weights = {}
    else:
        current_weight = row["weight"]
        sub_weights = json.loads(row["sub_weights"] or "{}")

    # Mettre à jour le poids global
    new_weight = _clamp(current_weight + delta)

    # Mettre à jour les sous-thèmes
    for sub in sub_themes:
        current_sub = sub_weights.get(sub, 0.5)
        sub_weights[sub] = _clamp(current_sub + delta)

    await db.execute(
        """INSERT INTO profile (theme, weight, sub_weights, updated_at)
           VALUES (?, ?, ?, ?)
           ON CONFLICT(theme) DO UPDATE SET
               weight = excluded.weight,
               sub_weights = excluded.sub_weights,
               updated_at = excluded.updated_at""",
        (theme, new_weight, json.dumps(sub_weights), datetime.utcnow().isoformat()),
    )


async def get_full_profile(db: aiosqlite.Connection) -> dict:
    """Retourne le profil complet de l'utilisateur."""
    from app.config import THEMES

    profile = {}
    async with db.execute("SELECT * FROM profile") as cursor:
        rows = await cursor.fetchall()

    for row in rows:
        theme_key = row["theme"]
        profile[theme_key] = {
            "weight": row["weight"],
            "sub_weights": json.loads(row["sub_weights"] or "{}"),
            "label": THEMES.get(theme_key, {}).get("label", theme_key),
            "icon": THEMES.get(theme_key, {}).get("icon", ""),
            "updated_at": row["updated_at"],
        }

    return profile


async def get_theme_profile(db: aiosqlite.Connection, theme: str) -> dict:
    """Retourne le profil pour un thème spécifique."""
    async with db.execute(
        "SELECT weight, sub_weights FROM profile WHERE theme = ?", (theme,)
    ) as cursor:
        row = await cursor.fetchone()

    if not row:
        return {"weight": 0.5, "sub_weights": {}}

    return {
        "weight": row["weight"],
        "sub_weights": json.loads(row["sub_weights"] or "{}"),
    }


async def update_theme_weight_manual(
    db: aiosqlite.Connection, theme: str, weight: float
):
    """Correction manuelle du poids d'un thème par l'utilisateur."""
    weight = _clamp(weight)
    async with db.execute(
        "SELECT sub_weights FROM profile WHERE theme = ?", (theme,)
    ) as cursor:
        row = await cursor.fetchone()
    sub_weights = json.loads(row["sub_weights"] if row else "{}")

    await db.execute(
        """INSERT INTO profile (theme, weight, sub_weights, updated_at)
           VALUES (?, ?, ?, ?)
           ON CONFLICT(theme) DO UPDATE SET
               weight = excluded.weight,
               updated_at = excluded.updated_at""",
        (theme, weight, json.dumps(sub_weights), datetime.utcnow().isoformat()),
    )
    await db.commit()
