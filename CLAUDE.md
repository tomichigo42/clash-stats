# Reprise du projet

Application perso de Tom (pseudo Tomichigo) : stats Clash Royale permanentes, classement et défis entre amis. Tom écrit en français, on se tutoie. Le but : pousser la compétition au maximum.

## Où est quoi
- Site : https://tomichigo42.github.io/clash-stats/ (`site/index.html`, page unique sans framework ; `site/data.json` est produit par `export_site.py`, hors dépôt).
- Collecte : `collect.py` lit l'API officielle, `data/*.jsonl` est la source de vérité, `build_db.py` reconstruit la base, `analysis.py` calcule, `test_stats.py` vérifie.
- Automatisation : `.github/workflows/collect.yml`. L'horloge fiable est le Worker Cloudflare (`worker/`), à 7 et 37 de chaque heure. Celle de GitHub ne passe que toutes les quelques heures.
- Défis : même Worker, avec une base D1.
- Ajouter un ami : une ligne dans `players.json`, avec son accord (dépôt public), puis redéployer le Worker, qui embarque la liste.

## Règles
- Les clés sont dans les secrets GitHub (`CR_API_TOKEN`) et Cloudflare (`GH_TOKEN`). Ne jamais les écrire ici ni dans un chat. Au redéploiement du Worker, conserver ses secrets.
- Ne jamais prendre le code d'un vrai joueur pendant un test : sa place serait bloquée.
- Points : victoire classée +12, défaite -8, jamais sous 0 ; semaine du lundi 0 h, heure de Paris.
- Sous 20 combats, une statistique est présentée comme fragile.

## Interface
- Direction retenue : le style de Clash Royale tel qu'il est en décembre 2026. La piste médiévale est abandonnée.
- Design system « Arène » : https://claude.ai/artifact/Mv6cesxp2dEQcm2KeCS2t7 et dossier `design/`.
- Lire `design/README.md` avant de toucher à l'interface : ce qu'on ne reprend pas du jeu, et la mention obligatoire en bas de page.

## Prochaines étapes
1. Choisir la « touche à nous » avec Tom.
2. Appliquer Arène à `site/index.html`. Le site en ligne a encore l'ancien habillage noir et violet.
3. Réorganiser : accueil sur le duel, quatre onglets en bas, identité demandée une seule fois, filtres derrière un bouton.
