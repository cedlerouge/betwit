# API Betwit v2

    python3 -m venv .venv
    .venv/bin/pip install -r requirements.txt
    export DJANGO_DEBUG=1
    .venv/bin/python manage.py migrate
    .venv/bin/python manage.py createcachetable
    .venv/bin/python manage.py createsuperuser
    .venv/bin/python manage.py runserver
    .venv/bin/python manage.py test

En développement, la base est SQLite. Définir `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST` et `POSTGRES_PORT` pour PostgreSQL. Hors développement, `POSTGRES_DB`, `DJANGO_SECRET_KEY` et `DJANGO_ALLOWED_HOSTS` sont nécessaires.

Autres variables : `FRONTEND_URL` (liens des e-mails), `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL`, et `NUM_PROXIES`. Derrière un proxy, mettre `NUM_PROXIES` à leur nombre : sinon tous les joueurs partagent la même limite de tentatives. En développement, les e-mails s'affichent dans la console.

- `scoring/` : règles de calcul, sans Django.
- `accounts/`, `competitions/`, `bets/`, `circles/` : comptes, matchs, paris, équipes d'amis.
- `bets/services.py` : enregistrement des paris, calcul des points, classements.

## Routes

| Route | Rôle |
|---|---|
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

Les résultats se saisissent dans `/admin/` : enregistrer un match recalcule les points.
