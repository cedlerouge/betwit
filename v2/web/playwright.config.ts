import { defineConfig, devices } from '@playwright/test';
import { api, API_URL, apiPort, djangoEnv, python, WEB_URL, webPort } from './e2e/env.ts';

export default defineConfig({
	testDir: 'e2e',
	// Les tests partagent une même base.
	workers: 1,
	forbidOnly: !!process.env.CI,
	reporter: process.env.CI ? [['list'], ['html', { open: 'never' }]] : 'list',
	timeout: 20_000,
	expect: { timeout: 5_000 },
	use: {
		...devices['Pixel 7'],
		baseURL: WEB_URL,
		locale: 'fr-FR',
		timezoneId: 'Europe/Paris',
		trace: 'retain-on-failure'
	},
	webServer: [
		{
			command: `sh ${import.meta.dirname}/e2e/start-api.sh`,
			cwd: api,
			env: { ...djangoEnv, PYTHON: python, PORT: String(apiPort) },
			url: `${API_URL}/api/competitions/`
		},
		{
			command: `npx vite preview --port ${webPort} --strictPort --bypass-lock`,
			env: { API_URL },
			url: WEB_URL
		}
	]
});
