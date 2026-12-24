# Betwit v2

Refonte de Betwit : pronostics rugby à points, en PWA.

- Spécification : [`../docs/cahier-des-charges.md`](../docs/cahier-des-charges.md)
- Étude de l'ancienne application : [`../docs/etude-projet.md`](../docs/etude-projet.md)
- Règles de calcul : [`../.claude/skills/regles-de-calcul/SKILL.md`](../.claude/skills/regles-de-calcul/SKILL.md)

## Organisation

- `api/` : Django REST et PostgreSQL.
- `web/` : SvelteKit en PWA.
- `compose.yaml` : mise en ligne avec Docker Compose.

L'ancienne application, à la racine du dépôt, reste inchangée.

## Essai local, sans HTTPS

    docker compose --env-file local.env up -d --build --wait api web tasks mail
    docker compose --env-file local.env exec api python manage.py create_six_nations_2027
    docker compose --env-file local.env exec api python manage.py import_six_nations_history
    docker compose --env-file local.env exec api python manage.py createsuperuser

- Le site : http://localhost:8080
- Les e-mails envoyés, avec leurs liens : http://localhost:8025
- Tout arrêter et effacer : `docker compose --env-file local.env down -v`

Cette base est séparée de celle de production. Pour essayer depuis un téléphone du même réseau, placer l'adresse de l'ordinateur devant la première commande, puis n'utiliser que cette adresse :

    FRONTEND_URL=http://192.168.1.10:8080 docker compose --env-file local.env up ...

Sans HTTPS, le téléphone ne propose ni l'installation complète, ni le mode hors ligne, ni la copie automatique du lien d'invitation.

## Mise en ligne

Il faut un serveur avec Docker Compose, les ports 80 et 443 ouverts, et un nom de domaine qui pointe vers lui.

    cp .env.example .env      # puis remplir
    docker compose up -d --build --wait api web tasks
    docker compose exec api python manage.py create_six_nations_2027
    docker compose exec api python manage.py import_six_nations_history
    docker compose exec api python manage.py createsuperuser

Caddy obtient et renouvelle seul le certificat HTTPS. Les résultats se saisissent dans `/admin/`.

**Derrière un autre proxy**, utiliser les réglages en fin de `.env.example`. `NUM_PROXIES` compte tous les proxys, Caddy compris : mal réglé, tous les joueurs partagent la même limite de tentatives.

**Mettre à jour :** `git pull`, puis la même commande `docker compose up`. Les migrations s'appliquent toutes seules.

**Sauvegarder**, chaque jour et hors du serveur :

    docker compose exec -T db pg_dump -U betwit -Fc betwit > betwit.dump

**Restaurer** (remplace les données actuelles) :

    docker compose stop api tasks
    docker compose exec -T db pg_restore -U betwit -d betwit --clean --if-exists < betwit.dump
    docker compose start api tasks

`docker compose down -v` efface la base : ne jamais l'utiliser en production.

`./smoke.sh` construit et contrôle l'ensemble sur une base jetable.
