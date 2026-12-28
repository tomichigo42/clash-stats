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
- Direction retenue : reprendre le style de Clash Royale de décembre 2026, avec les visuels et la police du kit officiel de Supercell pour les fans (https://fankit.supercell.com/clashroyale). La piste médiévale est abandonnée.
- Prototype privé, quatre écrans, à lire en premier : https://claude.ai/artifact/RXDa1xbfu7ERvWeYbG5anH
- Design system « Arène », privé : https://claude.ai/artifact/Mv6cesxp2dEQcm2KeCS2t7
- Ce dépôt et le site sont publics : n'y mettre ni les visuels du kit ni le prototype tant que Tom n'a pas décidé d'une mise en ligne. Ne pas utiliser de fichiers extraits du jeu.
- Le site en ligne garde l'ancien habillage noir et violet.

## Prochaines étapes
1. Retours de Tom sur le prototype.
2. Choisir avec lui comment l'utiliser à plusieurs : privé, ou public après adaptation.
3. Brancher le prototype sur les vraies données et les défis.
