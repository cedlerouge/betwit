import AxeBuilder from '@axe-core/playwright';
import { expect, test } from '@playwright/test';
import { createPlayer, django, login, resetCalendar } from './helpers.ts';

test('le thème suit le système, puis le choix du joueur', async ({ page }) => {
	const html = page.locator('html');
	await page.emulateMedia({ colorScheme: 'dark' });
	await page.goto('/');
	await expect(html).toHaveAttribute('data-theme', 'dark');
	await page.getByRole('button', { name: 'Passer au thème clair' }).click();
	await expect(html).toHaveAttribute('data-theme', 'light');
	await page.reload();
	await expect(html).toHaveAttribute('data-theme', 'light');
});

test('hors ligne, l’application s’ouvre et explique le problème', async ({ page, context }) => {
	await page.goto('/');
	await page.evaluate(() => navigator.serviceWorker.ready);
	await page.reload();
	await context.setOffline(true);
	await page.goto('/rules');
	await expect(page.getByRole('heading', { name: 'Règles du jeu' })).toBeVisible();
	await page.goto('/');
	await expect(page.getByRole('navigation')).toBeVisible();
	await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
});

for (const colorScheme of ['light', 'dark'] as const) {
	test(`accessibilité, thème ${colorScheme}`, async ({ page }) => {
		test.setTimeout(60_000);
		resetCalendar();
		const player = `axe-${colorScheme}`;
		createPlayer(player);
		django(`
m = match("Italie", "Irlande")
User.objects.filter(username="${player}").update(is_staff=True, is_superuser=True)
m.surprise_text, m.surprise_gain, m.surprise_loss = "Au moins un drop", 3, 2
m.save()
done = match("Écosse", "Italie")
save_match_bet(User.objects.get(username="${player}"), done, MatchScore(24, 17, 3, 2), home_bonus="offensive", away_bonus="defensive")
done.kickoff = timezone.now()
done.status, done.home_score, done.away_score, done.home_tries, done.away_tries = "finished", 27, 17, 3, 2
done.save()
settle_match(done)
`);
		await page.emulateMedia({ colorScheme });
		const violations: string[] = [];
		const audit = async (path: string) => {
			await page.goto(path);
			await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
			// Les statistiques sont repliées : on les ouvre pour les contrôler aussi.
			const stats = page.getByText('Statistiques pour vous aider');
			if (await stats.isVisible()) await stats.click();
			const result = await new AxeBuilder({ page }).analyze();
			for (const v of result.violations)
				violations.push(`${path} ${v.id}: ${v.nodes.map((n) => n.target).join(' | ')}`);
			const overflow = await page.evaluate(
				() => document.documentElement.scrollWidth > document.documentElement.clientWidth
			);
			if (overflow) violations.push(`${path} déborde en largeur`);
			if (process.env.SHOTS) {
				const name = path.replaceAll('/', '_');
				await page.screenshot({
					path: `${process.env.SHOTS}/${colorScheme}${name}.png`,
					fullPage: true
				});
			}
		};
		for (const path of ['/', '/register', '/rules', '/legal', '/privacy']) await audit(path);
		await page.goto('/login');
		await login(page, player);
		const link = (home: string, away: string) =>
			page
				.getByRole('link')
				.filter({ hasText: home })
				.filter({ hasText: away })
				.getAttribute('href');
		const open = (await link('Italie', 'Irlande'))!;
		const finished = (await link('Écosse', 'Italie'))!;
		for (const path of [
			'/',
			open,
			finished,
			'/ranking',
			'/leaderboard',
			'/circles',
			'/account',
			'/results',
			finished.replace('matches', 'results')
		])
			await audit(path);
		expect(violations).toEqual([]);
	});
}
