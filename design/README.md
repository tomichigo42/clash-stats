# Arène

Le design system de Clash stats, l'application de Tomichigo et de ses amis pour suivre leurs combats Clash Royale et se départager. Il part de l'interface du jeu telle qu'elle est en décembre 2026 (saison 90) : tickets perforés, bandeaux filetés d'or, grosse capsule de combat, popups bleus. Tout est redessiné pour ce projet.

## Principes

1. **Le duel d'abord.** Un écran s'ouvre sur un score ou un écart, jamais sur un filtre.
2. **Deux camps, deux couleurs.** `bleu`, c'est toi. `rouge`, c'est ton rival. Une victoire est bleue, une défaite est rouge. Cette règle vaut partout, y compris dans les graphiques.
3. **Tout ce qui se touche a du volume.** Contour `encre`, reflet en haut, tranche en bas, ombre dure. Ce qui ne se touche pas reste plat.
4. **Une seule action en or par écran.** Si deux boutons sont en or, l'un des deux est de trop.
5. **Un chiffre fragile se voit.** Sous 20 combats, la statistique est grise et dit combien de combats manquent.

## Textes

- Tutoiement, phrases courtes, présent. « Tu mènes de 60 points », « Encore 5 combats ».
- On chambre avec les chiffres, pas avec des adjectifs. Écrire « Nostra n'a pas joué cette semaine », pas « Nostra est à la traîne ».
- Majuscule au premier mot seulement. Pas de mots entiers en capitales, pas d'emoji.
- Un bouton commence par un verbe.

## Couleurs

- Le décor est en `nuit-500` à `nuit-900`, avec des losanges discrets.
- Les listes et popups sont en `clair`, texte `encre`. C'est là qu'on lit.
- `braise` est réservée aux bandeaux, `violet` au classé et à la saison, `vert` à accepter ou réussi.
- Chaque couleur vive va par trois : la face, son `-clair` en reflet, son `-fonce` en tranche. Les classes `t-or`, `t-bleu`… les posent ensemble.

## Typographie

- **Lilita One** pour les titres, boutons et chiffres. Blanche avec le contour `encre` (classe `cerne`), ou en encre pleine sur fond clair.
- **Rubik** pour tout ce qui se lit en phrases. Jamais cernée, jamais sous 13 px.
- La police officielle du jeu est propriétaire : elle n'est pas utilisée.

## Formes et mouvement

- Coins : `rayon-m` pour les boutons et lignes, `rayon-l` pour les popups, `rayon-rond` pour la capsule et les médaillons.
- Contour de 3 px partout. Ombres sans flou.
- Un bouton s'enfonce quand on appuie. Un score peut grimper une fois à l'arrivée. Rien ne bouge en boucle.

## Icônes

Le groupe Icônes contient onze dessins faits pour ce projet : contour épais, deux ou trois aplats, lisibles à 24 px. Un pictogramme accompagne toujours un mot, sauf dans un médaillon qui porte un `aria-label`.

## Ce qu'on ne reprend pas

Le règlement de Supercell pour les contenus de fans autorise un site gratuit, mais pas l'imitation de ses éléments ni la modification de ses images. La page est publique, donc :

- pas de logo, de personnage, de coffre ni d'emblème officiel, même redessinés ;
- les illustrations de cartes viennent de l'API et s'affichent telles quelles ;
- le site reste gratuit et sans publicité ;
- le bas de chaque page porte cette mention, lisible, avec un lien vers https://supercell.com/en/fan-content-policy/fr/ : « Ce contenu n'est pas officiel et n'a pas reçu le soutien de Supercell. »

## Encore ouvert

La touche propre au groupe n'est pas décidée. Elle a sa place dans trois endroits : le décor de fond, l'écusson de ligue et le ruban de victoire.

## Utilisation

Poser les valeurs de `tokens.json` en variables CSS (une valeur `or` devient `--or`), puis charger `components/bundle.css`. Dans le dépôt GitHub, le dossier `design/` contient les deux, prêts à servir. Il n'y a pas de script : chaque composant est du HTML avec des classes, à copier depuis son aperçu.
