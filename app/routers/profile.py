from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.auth import get_current_token
from app.database import get_db
from app.services.learning import update_theme_weight_manual, get_full_profile
from app.config import settings

router = APIRouter(prefix="/api")


class WeightUpdate(BaseModel):
    weight: float


class DiversityUpdate(BaseModel):
    ratio: float


@router.get("/profile")
async def api_get_profile(
    _token=Depends(get_current_token),
    db=Depends(get_db),
):
    profile = await get_full_profile(db)
    return {"profile": profile, "diversity_ratio": settings.diversity_ratio}


@router.patch("/profile/{theme_key}/weight")
async def api_update_weight(
    theme_key: str,
    body: WeightUpdate,
    _token=Depends(get_current_token),
    db=Depends(get_db),
):
    """Correction manuelle du poids d'un thème."""
    if not 0.0 <= body.weight <= 1.0:
        raise HTTPException(status_code=400, detail="weight doit être entre 0 et 1")
    await update_theme_weight_manual(db, theme_key, body.weight)
    return {"ok": True, "theme": theme_key, "weight": body.weight}
