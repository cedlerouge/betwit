# API Betwit v2

    python3 -m venv .venv
    .venv/bin/pip install -r requirements.txt
    export DJANGO_DEBUG=1
    .venv/bin/python manage.py migrate
    .venv/bin/python manage.py createcachetable
    .venv/bin/python manage.py create_six_nations_2027
    .venv/bin/python manage.py import_six_nations_history
    .venv/bin/python manage.py createsuperuser
    .venv/bin/python manage.py runserver
    .venv/bin/python manage.py test

Avant de commiter, comme la CI (`.github/workflows/api.yml`) :

    .venv/bin/pip install -r requirements-dev.txt
    .venv/bin/ruff check . && .venv/bin/ruff format --check .
    .venv/bin/coverage run manage.py test && .venv/bin/coverage report

En développement, la base est SQLite. Définir `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST` et `POSTGRES_PORT` pour PostgreSQL. Hors développement, `POSTGRES_DB`, `DJANGO_SECRET_KEY` et `FRONTEND_URL` sont nécessaires.

Autres variables : `SQLITE_PATH` et `EMAIL_DIR` (développement et tests), `FRONTEND_URL` (adresse publique du site), `LEGAL_PUBLISHER`, `LEGAL_CONTACT`, `LEGAL_HOST`, `LEGAL_EMAIL_PROVIDER` (mentions légales), `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL`, et `NUM_PROXIES`. Derrière un proxy, mettre `NUM_PROXIES` à leur nombre : sinon tous les joueurs partagent la même limite de tentatives. En développement, les e-mails s'affichent dans la console.

- `scoring/` : règles de calcul, sans Django.
- `accounts/`, `competitions/`, `bets/`, `circles/` : comptes, matchs, paris, équipes d'amis.
- `bets/services.py` : enregistrement des paris, calcul des points, classements.

## Routes

| Route | Rôle |
|---|---|
| `GET /api/health/`, `GET /api/legal/` | Contrôle de santé, mentions légales |
| `GET /api/auth/csrf/` | Dépose le cookie CSRF, à renvoyer dans `X-CSRFToken` |
| `POST /api/auth/register/`, `login/`, `logout/` | Compte et session |
| `POST /api/auth/verify-email/`, `resend-verification/` | Vérification de l'e-mail |
| `POST /api/auth/password-reset/`, `password-reset/confirm/` | Mot de passe oublié |
| `GET, PATCH /api/me/`, `POST /api/me/delete/` | Profil, suppression du compte |
| `GET, POST /api/circles/`, `GET, PATCH /api/circles/{id}/` | Équipes d'amis |
| `POST /api/circles/{id}/invite-code/` | Changer le lien |
| `DELETE /api/circles/{id}/members/{user}/` | Quitter ou retirer |
| `GET /api/circles/{id}/requests/`, `POST, DELETE .../requests/{id}/` | Lister, accepter, refuser |
| `GET, POST /api/invitations/{code}/` | Voir l'invitation, demander à entrer |
| `GET /api/competitions/`, `GET /api/competitions/{id}/` | Compétitions, nations engagées (public) |
| `GET /api/competitions/{id}/matches/`, `GET /api/matches/{id}/` | Matchs avec mon pari, et la cote après le coup d'envoi (public) |
| `GET /api/competitions/{id}/standings/` | Classement des nations (public) |
| `GET /api/matches/{id}/stats/` | Forme, moyennes et face à face (public) |
| `PUT /api/matches/{id}/bet/` | Créer ou modifier mon pari |
| `PUT /api/matches/{id}/result/` | Saisir ou corriger un résultat (organisateurs) |
| `GET /api/matches/{id}/bets/` | Paris de tous, après le coup d'envoi |
| `GET, PUT /api/competitions/{id}/ranking-bet/` | Mon pari de classement |
| `GET /api/competitions/{id}/ranking-bets/` | Ceux de tous, après le premier coup d'envoi |
| `GET /api/competitions/{id}/leaderboard/` | Classement des joueurs, ma ligne dans `me`. `previous_rank` : rang avant le dernier match |
| `GET /api/competitions/{id}/progress/` | Points match par match des 10 premiers et les miens, moyenne du groupe. Accepte `?circle={id}` |

`bets/`, `ranking-bets/` et `leaderboard/` acceptent `?circle={id}` et `?page=`. Un pari envoyé trop tard reçoit une réponse 409.

Les résultats se saisissent dans l'application, page `/results`, ou dans `/admin/`. Il faut le statut équipe et le droit de modifier un match. Les paris y sont en lecture seule, et leur contenu masqué jusqu'au coup d'envoi. Dans l'admin, enregistrer un match recalcule les points. Les heures y sont celles de Paris, été comme hiver ; la base reste en UTC et l'interface convertit pour chaque joueur.

## Historique

`import_six_nations_history` charge les matchs de 2017 à 2026, base des statistiques. Source et contrôles : `competitions/data/README.md`. Les matchs terminés du jeu s'y ajoutent d'eux-mêmes.

## Démo

    python manage.py create_demo --player MonPseudo AutrePseudo

Crée « 6 nations démo 2026 », du 11 décembre 2026 au 26 décembre 2026 (le 27 à Nouméa), plus une finale inventée le 16 janvier 2027, ouverte aux paris : 37 joueurs fictifs, leurs paris et une équipe d'amis. Avec `--player`, des comptes existants y participent : leurs paris sont générés pour les matchs commencés, et ils parient eux-mêmes sur les suivants. Relancer la commande saisit les résultats des matchs joués depuis. `--delete` efface tout. Jamais en production : les joueurs fictifs y seraient publics.

Résultats et paris de classement sont ceux de 2020, sans nom de joueur (`competitions/data/demo_ranking_bets.csv`). Les paris de match sont générés.

## Tâche quotidienne

    python manage.py purge_expired

Efface les sessions et les adresses IP expirées, prévient les joueurs sans connexion depuis 2 ans et supprime leur compte 30 jours plus tard. Le service `tasks` de `compose.yaml` la lance chaque jour : la page de confidentialité annonce ces durées.
