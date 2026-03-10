from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_password: str = "changeme"
    app_secret_key: str = "change-me"
    app_port: int = 8086

    cometapi_key: str
    cometapi_base_url: str = "https://api.cometapi.com/v1"
    sonar_model: str = "gpt-4o-mini-search-preview"

    diversity_ratio: float = 0.3

    class Config:
        env_file = ".env"


settings = Settings()

# Gradients CSS par thème (from, to en hex) — cohérents et indépendants
THEME_GRADIENTS = {
    "geopolitique":    ("1e3a5f", "0f2744"),
    "politique_fr":    ("3d1a1a", "1a0a0a"),
    "cinema":          ("2d1b4e", "0f0a1e"),
    "art_contemporain":("4a1e0a", "1e0a00"),
    "ia":              ("0a1e3d", "0a2040"),
    "architecture_tech":("0a2a1a", "061510"),
    "insolites":       ("3d2a00", "1e1400"),
    "actualite_llm":   ("0a2e3d", "051520"),
}

# Thèmes fixes de l'application
THEMES = {
    "geopolitique": {
        "label": "Géopolitique",
        "icon": "🌍",
        "description": "Relations internationales, conflits, diplomatie, puissances mondiales",
    },
    "politique_fr": {
        "label": "Politique française",
        "icon": "🇫🇷",
        "description": "Actualité politique nationale, institutions, partis, élections",
    },
    "cinema": {
        "label": "Cinéma",
        "icon": "🎬",
        "description": "Films, réalisateurs, festivals, critique cinématographique",
    },
    "art_contemporain": {
        "label": "Art contemporain",
        "icon": "🎨",
        "description": "Expositions, artistes, galeries, tendances artistiques",
    },
    "ia": {
        "label": "Intelligence Artificielle",
        "icon": "🤖",
        "description": "Modèles, recherche, applications, enjeux éthiques de l'IA",
    },
    "architecture_tech": {
        "label": "Architecture tech",
        "icon": "⚙️",
        "description": "Architecture logicielle, hardware, systèmes distribués, cloud",
    },
    "insolites": {
        "label": "Faits insolites",
        "icon": "🤪",
        "description": "Découvertes inattendues, records absurdes, histoires vraies improbables, curiosités scientifiques et humaines",
    },
    "actualite_llm": {
        "label": "Actualité LLM",
        "icon": "🧠",
        "description": "Nouveaux modèles, benchmarks, releases open-source, papers, compétition entre labs IA",
    },
}
