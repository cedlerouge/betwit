import adapter from '@sveltejs/adapter-static';
import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vitest/config';

// L'interface et l'API partagent la même adresse : cookies de session et CSRF
// fonctionnent sans CORS. En production, le serveur web fait ce relais.
const proxy = { '/api': process.env.API_URL ?? 'http://localhost:8000' };

export default defineConfig({
	plugins: [
		sveltekit({
			compilerOptions: { runes: true },
			adapter: adapter({ fallback: '200.html', precompress: true }),
			csp: {
				mode: 'hash',
				directives: {
					'default-src': ['self'],
					'style-src': ['self', 'unsafe-inline'],
					'img-src': ['self', 'data:'],
					'object-src': ['none'],
					'base-uri': ['self']
				}
			}
		})
	],
	server: { proxy },
	preview: { proxy },
	test: { include: ['src/**/*.test.ts'] }
});
