from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse

from app.database import init_db
from app.auth import AuthMiddleware
from app.routers import articles, profile, pages


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title="IA News",
    description="Agrégateur de news personnalisé avec apprentissage transparent",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(AuthMiddleware)
app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(pages.router)
app.include_router(articles.router)
app.include_router(profile.router)


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.exception_handler(401)
async def unauthorized_handler(request, exc):
    if request.url.path.startswith("/api/"):
        return JSONResponse(status_code=401, content={"detail": "Non authentifié"})
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="/login", status_code=302)
