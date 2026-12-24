# Interface Betwit v2

SvelteKit, en application monopage installable (PWA). Node 24.

    nvm use
    npm ci
    npm run dev

L'interface s'ouvre sur http://localhost:5173 et relaie `/api` vers http://localhost:8000 (voir `../api/README.md`, à lancer à côté). `API_URL` change cette adresse.

## Contrôles

    npm run lint && npm run check && npm test
    npx playwright install chromium-headless-shell   # une fois
    npm run test:e2e

Les tests de bout en bout lancent l'API et l'interface sur une base jetable (`e2e/.tmp`), en format téléphone. Pour les lancer en deux moitiés simultanées après `npm run build` :

    npx playwright test journeys & E2E_SLOT=1 npx playwright test quality --output test-results/q

## Mise en ligne

`npm run build` produit des fichiers statiques dans `build/`. Le serveur web doit, sur un même domaine en HTTPS :

- relayer `/api/`, `/admin/` et `/static/` vers Django ;
- servir `build/200.html` pour toute autre adresse sans fichier.

Les conteneurs font tout cela : voir `../README.md`.

Toute nouvelle donnée enregistrée, cookie ou prestataire doit être ajouté à la page `/privacy`.

## Repères

- `src/lib/api.ts` : appels à l'API et erreurs.
- `src/lib/components/GapLine.svelte` : la ligne d'écart.
- `src/lib/nations.ts` : blasons des nations, par `flag_code`. `image` remplace le dessin par un fichier de `static/`, par exemple un écusson officiel utilisé avec l'accord de sa fédération.
- `src/lib/components/ProgressChart.svelte` : courbes d'évolution du groupe.
- `.band` (`src/app.css`) : bandeau de haut de page. Il redéfinit les couleurs pour tout ce qu'il contient.
- `src/app.css` : couleurs des deux thèmes. `--mine` (cuir) est réservée à ce qui appartient au joueur.
