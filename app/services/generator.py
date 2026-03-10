import httpx
import json
import re
from app.config import settings, THEMES


async def generate_article(theme_key: str, profile: dict, topic: str = "", context: str = "") -> dict:
    """
    Génère un article via OpenAI Search (CometAPI) avec recherche web et citations.
    Le profil utilisateur est injecté dans le prompt pour personnaliser.
    Si topic est fourni, l'article porte sur ce sujet précis.
    """
    theme = THEMES.get(theme_key)
    if not theme:
        raise ValueError(f"Thème inconnu: {theme_key}")

    theme_weight = profile.get("weight", 0.5)
    sub_weights = profile.get("sub_weights", {})
    diversity_ratio = settings.diversity_ratio

    profile_context = _build_profile_context(theme_key, theme_weight, sub_weights)
    diversity_instruction = _build_diversity_instruction(diversity_ratio)

    topic_instruction = ""
    if topic:
        topic_instruction = f"\nSujet à traiter : **{topic}**"
        if context:
            topic_instruction += f"\nContexte : {context}"
        topic_instruction += "\nCentre ton article sur ce sujet précis avec les informations les plus récentes disponibles.\n"

    prompt = f"""Tu es un journaliste expert en {theme['label']}.

Génère un article de fond approfondi sur un sujet d'actualité récent dans le domaine : {theme['description']}.{topic_instruction}
Contexte lecteur (personnalisation) :
{profile_context}

{diversity_instruction}

Contraintes :
- Article structuré avec un titre accrocheur
- Entre 600 et 900 mots
- Ton analytique et nuancé, pas sensationnaliste
- Basé sur des faits récents vérifiables (utilise tes capacités de recherche web)
- Identifie 3 à 5 sous-thèmes couverts (liste JSON en fin de réponse)

Format de réponse STRICT :
TITRE: [le titre]

[le corps de l'article]

SOUS_THEMES: ["sous-thème 1", "sous-thème 2", ...]"""

    async with httpx.AsyncClient(timeout=90.0) as client:
        response = await client.post(
            f"{settings.cometapi_base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.cometapi_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": settings.sonar_model,
                "messages": [{"role": "user", "content": prompt}],
            },
        )
        response.raise_for_status()
        data = response.json()

    message = data["choices"][0]["message"]
    raw_content = message["content"]

    # Citations depuis annotations (format OpenAI Search)
    citations = _extract_citations(message.get("annotations", []))
    # Fallback format Perplexity/Sonar
    if not citations:
        citations = data.get("citations", [])

    return _parse_response(raw_content, citations)


def _extract_citations(annotations: list) -> list:
    """Extrait les URLs depuis les annotations OpenAI Search."""
    seen = set()
    result = []
    for ann in annotations:
        if ann.get("type") == "url_citation":
            url = ann.get("url_citation", {}).get("url", "")
            if url and url not in seen:
                seen.add(url)
                result.append(url)
    return result


def _build_profile_context(theme_key: str, weight: float, sub_weights: dict) -> str:
    if not sub_weights:
        if weight > 0.7:
            return f"Lecteur très intéressé par {THEMES[theme_key]['label']}. Propose un angle approfondi."
        elif weight < 0.3:
            return f"Lecteur peu familier avec {THEMES[theme_key]['label']}. Préfère une approche pédagogique."
        else:
            return "Lecteur avec niveau d'intérêt modéré. Équilibre entre accessibilité et profondeur."

    lines = []
    high = [k for k, v in sub_weights.items() if v > 0.6]
    low = [k for k, v in sub_weights.items() if v < 0.3]

    if high:
        lines.append(f"Sujets qui l'intéressent particulièrement : {', '.join(high)}")
    if low:
        lines.append(f"Sujets moins suivis : {', '.join(low)}")

    return "\n".join(lines) if lines else "Profil neutre, pas de préférence marquée."


def _build_diversity_instruction(ratio: float) -> str:
    if ratio <= 0:
        return ""
    pct = int(ratio * 100)
    return (
        f"Anti-bulle ({pct}% de l'article) : intègre un angle ou une perspective "
        f"que ce lecteur n'explore pas habituellement, pour élargir sa vision sans le perdre."
    )


def _parse_response(raw: str, citations: list) -> dict:
    title = ""
    sub_themes = []
    body_lines = []

    # Nettoyer les liens inline du modèle search : ([source.com](url)) → rien
    clean_raw = re.sub(r'\s*\(\[([^\]]+)\]\([^)]+\)\)', '', raw)

    lines = clean_raw.strip().split("\n")
    in_body = False

    for line in lines:
        if line.startswith("TITRE:"):
            title = line.replace("TITRE:", "").strip()
            in_body = True
        elif line.startswith("SOUS_THEMES:"):
            try:
                json_part = line.replace("SOUS_THEMES:", "").strip()
                sub_themes = json.loads(json_part)
            except Exception:
                sub_themes = []
            in_body = False
        elif in_body:
            body_lines.append(line)

    content = "\n".join(body_lines).strip()

    if not title:
        title = "Article sans titre"
    if not content:
        content = clean_raw

    return {
        "title": title,
        "content": content,
        "citations": citations,
        "sub_themes": sub_themes,
    }


async def generate_suggestions(theme_key: str, profile: dict) -> list[dict]:
    """
    Génère 10 suggestions d'articles (titre + 2 lignes) via Sonar en un seul appel.
    Rapide car l'output est court. Ancré dans l'actualité réelle grâce à la recherche web.
    Retourne une liste de dicts : {title, summary, angle}
    """
    theme = THEMES.get(theme_key)
    if not theme:
        raise ValueError(f"Thème inconnu: {theme_key}")

    sub_weights = profile.get("sub_weights", {})
    high_interest = [k for k, v in sub_weights.items() if v > 0.6]

    profile_hint = ""
    if high_interest:
        profile_hint = f"\nPréférences du lecteur : {', '.join(high_interest[:3])}"

    prompt = f"""Identifie 10 sujets d'actualité récents et pertinents dans le domaine : {theme['label']} — {theme['description']}.{profile_hint}

Pour chaque sujet, donne :
- Un titre d'article accrocheur et précis
- Un résumé en 1-2 phrases (ce qui se passe, pourquoi c'est important)
- L'angle éditorial principal (ex: "analyse géopolitique", "enjeu éthique", "impact économique"...)

Réponds UNIQUEMENT en JSON valide, sans texte avant ni après :
[
  {{"title": "...", "summary": "...", "angle": "..."}},
  ...
]"""

    async with httpx.AsyncClient(timeout=45.0) as client:
        response = await client.post(
            f"{settings.cometapi_base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.cometapi_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": settings.sonar_model,
                "messages": [{"role": "user", "content": prompt}],
            },
        )
        response.raise_for_status()
        data = response.json()

    raw = data["choices"][0]["message"]["content"].strip()

    # Nettoyer les éventuels blocs ```json
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)
    # Nettoyer les liens inline du modèle search
    raw = re.sub(r'\s*\(\[([^\]]+)\]\([^)]+\)\)', '', raw)

    try:
        suggestions = json.loads(raw)
        return suggestions[:10]
    except json.JSONDecodeError:
        return []


def build_cover_image_url(theme_key: str, article_id: int = 0) -> str:
    """
    URL d'image de couverture unique par article via picsum.photos.
    Le seed basé sur article_id garantit une image différente et stable pour chaque article.
    """
    seed = f"{theme_key}-{article_id}"
    return f"https://picsum.photos/seed/{seed}/1200/500"
