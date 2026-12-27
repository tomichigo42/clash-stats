# clash-stats

Historique permanent des combats Clash Royale. L'API officielle ne donne que les derniers combats : ce repo les enregistre toutes les 30 minutes environ.

## Fonctionnement

- `players.json` : les joueurs suivis. Ajouter un ami = ajouter une ligne (avec son accord, le repo est public).
- `collect.py` : récupère les combats, ignore ceux déjà connus, signale les trous dans `data/gaps.jsonl`.
- `data/` : combats bruts, un fichier par joueur et par mois. C'est la source de vérité.
- `build_db.py` : reconstruit `clash.db` (SQLite), avec les vues `deck_stats` et `opponent_card_stats`.

- `analysis.py` : type de deck, marge de victoire, sessions.
- `export_site.py` et `site/` : les écrans Profil et Classement, publiés sur GitHub Pages après chaque collecte.

- `worker/` : serveur Cloudflare (Worker et base D1) qui garde les défis et lance la collecte toutes les 30 minutes. Son adresse va dans `site/api.json`; sans ce fichier, l'onglet Défi reste caché.

## Installation

1. Créer une clé sur https://developer.clashroyale.com en autorisant l'IP du proxy RoyaleAPI (https://docs.royaleapi.com/proxy.html).
2. L'ajouter au repo : Settings > Secrets and variables > Actions > `CR_API_TOKEN`.
3. Settings > Pages > Source : GitHub Actions.
4. Onglet Actions > Collecte des combats > Run workflow.

## En local

```
python -m unittest
CR_API_TOKEN=... python collect.py
python export_site.py
python -m http.server -d site
```

Projet non affilié à Supercell.

Barème du classement (+12 / -8) et date de lancement : constantes `WIN`, `LOSS` et `LAUNCH` dans `site/index.html`.
