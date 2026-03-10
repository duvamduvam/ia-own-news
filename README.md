# IA News

Agrégateur de news personnalisé généré par IA, avec apprentissage local transparent.

## Fonctionnalités

- **Génération à la demande** — articles de fond via un modèle LLM avec recherche web (citations incluses)
- **8 thèmes** — Géopolitique, Politique française, Cinéma, Art contemporain, IA, Architecture tech, Faits insolites, Actualité LLM
- **Suggestions** — panneau rétractable de 10 idées d'articles générées en un seul appel rapide, cumulables à l'infini
- **Apprentissage local** — le profil lecteur évolue selon les lectures (+2%), likes (+10%) et dislikes (-8%)
- **Anti-bulle** — 30% du contenu explore des angles inhabituels pour le lecteur
- **Rendu Markdown** — corps des articles formatés
- **Visuels thématiques** — gradients CSS par thème, sans dépendance externe
- **Auth simple** — un mot de passe unique, pas de comptes

## Stack

- [FastAPI](https://fastapi.tiangolo.com/) + Jinja2 + aiosqlite
- [HTMX](https://htmx.org/) pour les interactions dynamiques
- Tailwind CSS (CDN)
- [CometAPI](https://cometapi.com/) — agrégateur LLM (modèle `gpt-4o-mini-search-preview`)

## Lancement

### Prérequis

Créer un fichier `.env` à la racine :

```env
COMETAPI_KEY=votre_clé
APP_PASSWORD=votre_mot_de_passe
APP_PORT=8086
```

### Docker

```bash
docker compose up -d
```

L'application est accessible sur `http://localhost:8086`.

## Structure

```
app/
├── config.py          # Thèmes, gradients, settings
├── main.py            # FastAPI app
├── auth.py            # Middleware auth cookie
├── database.py        # SQLite init + migrations
├── templates_env.py   # Jinja2 partagé (filtres, globals)
├── routers/
│   ├── articles.py    # API génération, suggestions, rating
│   ├── pages.py       # Pages HTML (feed, article, profil)
│   └── profile.py     # API profil
├── services/
│   ├── generator.py   # Appels LLM (articles + suggestions)
│   └── learning.py    # Système d'apprentissage
└── templates/
    ├── base.html
    ├── feed.html
    ├── article.html
    └── partials/
```
