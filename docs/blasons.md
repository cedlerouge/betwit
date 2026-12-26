# Blasons des équipes

Version du 24/12/2026. Comment ajouter ou remplacer le blason d'une nation.

Les blasons des 6 Nations sont des dessins originaux, pas les écussons des fédérations. Leurs images sont dans `v2/web/static/badges/`, en WebP de 240 × 276. Les blasons sont définis dans `v2/web/src/lib/nations.ts` et affichés par `v2/web/src/lib/components/Badge.svelte`.

La clé d'une nation est son `flag_code` dans la base Django (`fr`, `ie`, `gb-sct`...). Une nation absente de `nations.ts`, ou sans `flag_code`, reçoit un blason gris.

## 1. Avec une image

Le plus simple pour un dessin fait dans Figma, Inkscape ou Illustrator.

1. Exporter le blason en SVG, ou en WebP de 240 × 276 pour un dessin riche en détails.
2. Le placer dans `v2/web/static/badges/`.
3. Ajouter `image` à la nation, dans `BADGES` :

```ts
fr: {
	image: '/badges/fr.webp',
	layers: [
		/* inchangé */
	]
},
```

L'image remplace alors le blason dans toute l'application. `layers` reste obligatoire, même s'il n'est plus affiché. Pour une nouvelle nation, une liste vide suffit :

```ts
nz: { image: '/badges/nz.svg', layers: [] },
```

## 2. En code

`layers` est une liste de couleurs et de tracés SVG superposés, du fond vers le dessus, dans un cadre de 40 × 46. La découpe en écu, l'ombre et le contour sont ajoutés automatiquement. À réserver aux motifs simples : bandes, croix, chevrons.

```ts
fr: {
	layers: [
		['#ffffff', FULL], // FULL : tout le cadre
		['#2347a8', 'M0 0h13.300v46H0z'],
		['#d8232f', 'M26.700 0H40v46H26.700z']
	]
},
```

## 3. Conseils de dessin

| Point | Conseil |
|---|---|
| Format | Proportions 40 × 46, par exemple 400 × 460, fond transparent. Un autre format n'est pas déformé, mais paraît plus petit |
| Lisibilité | Formes simples : le blason descend à 18 pixels de large dans les tableaux |
| Contour | Prévoir un bord clair. Une image n'en reçoit pas, et un blason foncé se perd sur le bandeau et en thème sombre |
| Texte | Le convertir en tracés avant l'export, sinon la police peut changer |
| Poids | 20 Ko au plus par fichier : l'application installée télécharge toutes les images pour fonctionner hors ligne |

## 4. Droits

Les écussons officiels (coq, rose, chardon...) sont des marques des fédérations. Les redessiner soi-même ne suffit pas si le résultat leur ressemble. Deux possibilités :

- un dessin original, dont le style et la composition diffèrent de l'écusson officiel ;
- le fichier officiel, avec l'accord écrit de la fédération.

À faire vérifier par un juriste en cas de doute, avant l'ouverture au public.

## 5. Vérifier

Depuis `v2/web` :

    npm run lint && npm run check && npm test
    npm run dev

Regarder l'accueil, un match et la page Tournoi, en thème clair puis sombre.
