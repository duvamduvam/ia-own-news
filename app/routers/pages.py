import json
from fastapi import APIRouter, Request, Form, Depends
from fastapi.responses import HTMLResponse, RedirectResponse

from app.auth import verify_password, create_token, get_current_token
from app.database import get_db
from app.config import THEMES
from app.templates_env import templates

router = APIRouter()


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request, next: str = "/"):
    return templates.TemplateResponse("login.html", {"request": request, "next": next})


@router.post("/login")
async def login(request: Request, password: str = Form(...), next: str = Form("/")):
    if not verify_password(password):
        return templates.TemplateResponse(
            "login.html",
            {"request": request, "next": next, "error": "Mot de passe incorrect"},
        )
    token = create_token()
    response = RedirectResponse(url=next, status_code=302)
    response.set_cookie("auth_token", token, httponly=True, max_age=60 * 60 * 24 * 7)
    return response


@router.get("/logout")
async def logout():
    response = RedirectResponse(url="/login", status_code=302)
    response.delete_cookie("auth_token")
    return response


@router.get("/", response_class=HTMLResponse)
async def feed(
    request: Request,
    theme: str = None,
    _token=Depends(get_current_token),
    db=Depends(get_db),
):
    # Articles récents (50 max)
    if theme and theme in THEMES:
        async with db.execute(
            "SELECT * FROM articles WHERE theme = ? ORDER BY created_at DESC LIMIT 50",
            (theme,),
        ) as cursor:
            articles = await cursor.fetchall()
    else:
        async with db.execute(
            "SELECT * FROM articles ORDER BY created_at DESC LIMIT 50"
        ) as cursor:
            articles = await cursor.fetchall()

    articles = [dict(a) for a in articles]
    for a in articles:
        a["citations"] = json.loads(a.get("citations") or "[]")
        a["sub_themes"] = json.loads(a.get("sub_themes") or "[]")

    # Profil pour la sidebar
    from app.services.learning import get_full_profile
    profile = await get_full_profile(db)

    return templates.TemplateResponse(
        "feed.html",
        {
            "request": request,
            "articles": articles,
            "themes": THEMES,
            "active_theme": theme,
            "profile": profile,
        },
    )


@router.get("/article/{article_id}", response_class=HTMLResponse)
async def article_detail(
    request: Request,
    article_id: int,
    _token=Depends(get_current_token),
    db=Depends(get_db),
):
    async with db.execute(
        "SELECT * FROM articles WHERE id = ?", (article_id,)
    ) as cursor:
        article = await cursor.fetchone()

    if not article:
        return RedirectResponse(url="/", status_code=302)

    article = dict(article)
    article["citations"] = json.loads(article.get("citations") or "[]")
    article["sub_themes"] = json.loads(article.get("sub_themes") or "[]")

    return templates.TemplateResponse(
        "article.html",
        {"request": request, "article": article, "themes": THEMES},
    )


@router.get("/profile", response_class=HTMLResponse)
async def profile_page(
    request: Request,
    _token=Depends(get_current_token),
    db=Depends(get_db),
):
    from app.services.learning import get_full_profile
    from app.config import settings

    profile = await get_full_profile(db)

    # Stats de lecture
    async with db.execute(
        "SELECT COUNT(*) as total, AVG(duration_seconds) as avg_duration FROM reads"
    ) as cursor:
        stats = dict(await cursor.fetchone())

    return templates.TemplateResponse(
        "profile.html",
        {
            "request": request,
            "profile": profile,
            "themes": THEMES,
            "stats": stats,
            "diversity_ratio": settings.diversity_ratio,
        },
    )
