"""Instance Jinja2Templates partagée avec tous les filtres personnalisés."""
import markdown as md
from fastapi.templating import Jinja2Templates
from app.config import THEME_GRADIENTS

templates = Jinja2Templates(directory="app/templates")
templates.env.filters["markdown"] = lambda text: md.markdown(
    text or "", extensions=["extra", "nl2br"]
)
templates.env.globals["THEME_GRADIENTS"] = THEME_GRADIENTS
