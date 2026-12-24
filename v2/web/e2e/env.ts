import path from 'node:path';

const web = path.resolve(import.meta.dirname, '..');
export const api = path.join(web, '../api');
// Deux lancements simultanés utilisent des ports et une base distincts.
const slot = Number(process.env.E2E_SLOT ?? 0);
export const apiPort = 8001 + slot;
export const webPort = 4173 + slot;
const tmp = path.join(web, `e2e/.tmp/${slot}`);
export const python = process.env.PYTHON ?? path.join(api, '.venv/bin/python');
export const WEB_URL = `http://localhost:${webPort}`;
export const API_URL = `http://localhost:${apiPort}`;

/** Base et e-mails jetables, sans toucher à la base de développement. */
export const djangoEnv = {
	DJANGO_DEBUG: '1',
	POSTGRES_DB: '',
	SQLITE_PATH: path.join(tmp, 'db.sqlite3'),
	EMAIL_DIR: path.join(tmp, 'emails'),
	FRONTEND_URL: WEB_URL
};
