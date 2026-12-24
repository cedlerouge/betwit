#!/bin/sh
# Lance les conteneurs sur une base jetable et vérifie le site, sans toucher à une installation existante.
set -eu
cd "$(dirname "$0")"
PORT=${SMOKE_PORT:-18080}
URL="http://localhost:$PORT"
export HTTP_PORT="$PORT" HTTPS_PORT="$((PORT + 1))" SITE_ADDRESS=:80 FRONTEND_URL="$URL"
export DJANGO_SECRET_KEY=smoke POSTGRES_PASSWORD=smoke LEGAL_CONTACT=contact@example.com
compose() { docker compose -p betwit-smoke --env-file /dev/null "$@"; }
out=$(mktemp)
finish() {
	status=$?
	[ $status = 0 ] || compose logs --tail 40
	compose down -v --timeout 2 >/dev/null 2>&1
	rm -f "$out"
	exit $status
}
trap finish EXIT

compose up -d --build --wait api web tasks

compose exec -T api python manage.py create_six_nations_2027
compose exec -T api python manage.py import_six_nations_history

# check <chemin> <code attendu> <texte attendu dans l'en-tête ou la page>
check() {
	code=$(curl -s -i -o "$out" -w '%{http_code}' "$URL$1")
	if [ "$code" != "$2" ] || ! grep -qi -- "$3" "$out"; then
		echo "ÉCHEC $1 : $code"
		cat "$out"
		exit 1
	fi
	echo "ok $1"
}
check / 200 'cache-control: no-cache'
check /matches/1 200 '<title>\|sveltekit'
check /service-worker.js 200 'javascript'
check /_app/absent.js 404 ''
check /api/health/ 200 'ok'
check /api/matches/1/stats/ 200 '"since":2017'
check /api/legal/ 200 'contact@example.com'
check /api/me/ 403 'json'
check /admin/login/ 200 'csrfmiddlewaretoken'
check /static/admin/css/base.css 200 'text/css'

# Une inscription traverse le CSRF, la base et l'envoi d'e-mail (absent ici, donc journalisé).
token=$(curl -s -i "$URL/api/auth/csrf/" | sed -n 's/.*csrftoken=\([^;]*\).*/\1/p')
code=$(curl -s -o "$out" -w '%{http_code}' "$URL/api/auth/register/" \
	-H "Cookie: csrftoken=$token" -H "X-CSRFToken: $token" -H "Origin: $URL" \
	-H 'Content-Type: application/json' -H 'X-Forwarded-For: 6.6.6.6' \
	-d '{"username":"smoke","email":"smoke@example.com","password":"essai-transforme-80"}')
[ "$code" = 201 ] || { echo "ÉCHEC inscription : $code"; cat "$out"; exit 1; }
echo "ok inscription"
if curl -s -i "$URL/api/auth/csrf/" | grep -qi '; *secure'; then
	echo "ÉCHEC : cookie réservé au HTTPS sur une adresse HTTP"
	exit 1
fi
echo "ok cookies sans HTTPS"
if compose exec -T db psql -U betwit -c 'select cache_key from django_cache' | grep -q 6.6.6.6; then
	echo "ÉCHEC : l'adresse IP peut être falsifiée"
	exit 1
fi
echo "ok adresse IP"
compose logs tasks | grep -q 'Comptes inactifs' || sleep 5
compose logs tasks | grep 'Comptes inactifs'
