import { self } from '$app/service-worker';
import { version } from '$app/env';
import { immutable, assets } from '$app/manifest';
import { resolve } from '$app/paths';

const CACHE = `betwit-${version}`;
// Toutes les pages partagent le même document HTML.
const SHELL = '/';
const FILES = [...immutable, ...assets]
	.map((file) => resolve(file.path))
	// Alphabets inutiles en français, chargés seulement si un pseudo en a besoin.
	.filter((path) => !/archivo-(vietnamese|latin-ext)/.test(path));

self.addEventListener('install', (event) => {
	event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll([...FILES, SHELL])));
});

self.addEventListener('activate', (event) => {
	event.waitUntil(
		caches
			.keys()
			.then((keys) =>
				Promise.all(keys.filter((key) => key !== CACHE).map((key) => caches.delete(key)))
			)
	);
});

// L'API n'est jamais mise en cache : un score ou une cote périmés induiraient en
// erreur, et les données d'un joueur ne doivent pas survivre à sa déconnexion.
self.addEventListener('fetch', (event) => {
	const { request } = event;
	const url = new URL(request.url);
	if (request.method !== 'GET' || url.origin !== self.location.origin) return;

	if (FILES.includes(url.pathname)) {
		event.respondWith(caches.match(url.pathname).then((hit) => hit ?? fetch(request)));
	} else if (request.mode === 'navigate' && !/^\/(api|admin)\//.test(url.pathname)) {
		event.respondWith(
			fetch(request).catch(async () => (await caches.match(SHELL)) ?? Response.error())
		);
	}
});
