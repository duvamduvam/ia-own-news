import json
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from app.auth import get_current_token
from app.database import get_db
from app.config import THEMES
from app.services.generator import generate_article, generate_suggestions, build_cover_image_url
from app.services.learning import record_read, record_rating, get_theme_profile
from app.templates_env import templates

router = APIRouter(prefix="/api")


class ReadEvent(BaseModel):
    duration_seconds: int


class RatingEvent(BaseModel):
    rating: int  # 1 ou -1


@router.post("/generate/{theme_key}", response_class=HTMLResponse)
async def api_generate(
    request: Request,
    theme_key: str,
    _token=Depends(get_current_token),
    db=Depends(get_db),
):
    if theme_key not in THEMES:
        raise HTTPException(status_code=400, detail="Thème inconnu")

    profile = await get_theme_profile(db, theme_key)

    topic = ""
    context = ""
    try:
        body = await request.json()
        topic = body.get("topic", "")
        context = body.get("context", "")
    except Exception:
        pass

    try:
        result = await generate_article(theme_key, profile, topic=topic, context=context)
    except Exception as e:
        return HTMLResponse(
            content=f'<div class="bg-red-900/20 border border-red-800/30 text-red-400 text-sm rounded-xl p-4">Erreur : {str(e)}</div>',
            status_code=500,
        )

    async with db.execute(
        """INSERT INTO articles (theme, title, content, citations, sub_themes)
           VALUES (?, ?, ?, ?, ?)""",
        (
            theme_key,
            result["title"],
            result["content"],
            json.dumps(result["citations"]),
            json.dumps(result["sub_themes"]),
        ),
    ) as cursor:
        article_id = cursor.lastrowid

    cover_image = build_cover_image_url(theme_key, article_id)
    await db.execute("UPDATE articles SET cover_image = ? WHERE id = ?", (cover_image, article_id))
    await db.commit()

    article = {
        "id": article_id,
        "theme": theme_key,
        "title": result["title"],
        "content": result["content"],
        "citations": result["citations"],
        "sub_themes": result["sub_themes"],
        "cover_image": cover_image,
        "created_at": "maintenant",
    }

    return templates.TemplateResponse(
        "partials/article_card.html",
        {"request": request, "article": article, "themes": THEMES},
    )


@router.post("/articles/{article_id}/read")
async def api_record_read(
    article_id: int,
    event: ReadEvent,
    _token=Depends(get_current_token),
    db=Depends(get_db),
):
    await record_read(db, article_id, event.duration_seconds)
    return {"ok": True}


@router.post("/articles/{article_id}/rate")
async def api_rate(
    article_id: int,
    event: RatingEvent,
    _token=Depends(get_current_token),
    db=Depends(get_db),
):
    if event.rating not in (1, -1):
        raise HTTPException(status_code=400, detail="rating doit être 1 ou -1")
    await record_rating(db, article_id, event.rating)
    return {"ok": True}


@router.get("/suggestions/{theme_key}", response_class=HTMLResponse)
async def api_suggestions(
    request: Request,
    theme_key: str,
    _token=Depends(get_current_token),
    db=Depends(get_db),
):
    """
    Génère 10 suggestions de sujets via Sonar (1 seul appel, output court).
    Retourne le panel HTML avec checkboxes pour sélectionner et lancer la génération.
    """
    if theme_key not in THEMES:
        raise HTTPException(status_code=400, detail="Thème inconnu")

    profile = await get_theme_profile(db, theme_key)

    try:
        suggestions = await generate_suggestions(theme_key, profile)
    except Exception as e:
        return HTMLResponse(
            content=f'<div class="bg-red-900/20 border border-red-800/30 text-red-400 text-sm rounded-xl p-4">Erreur : {str(e)}</div>',
            status_code=500,
        )

    return templates.TemplateResponse(
        "partials/suggestions_items.html",
        {"request": request, "suggestions": suggestions},
    )


@router.delete("/articles/{article_id}")
async def api_delete_article(
    article_id: int,
    _token=Depends(get_current_token),
    db=Depends(get_db),
):
    await db.execute("DELETE FROM articles WHERE id = ?", (article_id,))
    await db.commit()
    return {"ok": True}
