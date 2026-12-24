import { execFileSync } from 'node:child_process';
import { readdirSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { expect, type Page } from '@playwright/test';
import { api, djangoEnv, python } from './env.ts';

export const PASSWORD = 'essai-transforme-80';

/** Agit directement en base : comptes prêts à l'emploi, horloge des matchs, résultats. */
export function django(code: string) {
	const prelude = `
from datetime import timedelta
from django.utils import timezone
from accounts.models import User
from bets.services import save_match_bet, settle_match
from competitions.models import Competition, Match
from scoring import MatchScore
def match(home, away):
    return Match.objects.get(competition__year=2027, home__name=home, away__name=away)
`;
	execFileSync(python, ['manage.py', 'shell', '-v0', '-c', prelude + code], {
		cwd: api,
		env: { ...process.env, ...djangoEnv }
	});
}

/** Place tous les matchs dans le futur, quelle que soit la date du jour. */
export function resetCalendar() {
	django(`
for index, m in enumerate(Match.objects.filter(competition__year=2027).order_by("pk")):
    Match.objects.filter(pk=m.pk).update(
        kickoff=timezone.now() + timedelta(days=index + 1), status="scheduled", bets_closed_at=None
    )
Competition.objects.update(ranking_closed_at=None)
`);
}

export function createPlayer(username: string) {
	django(`
User.objects.create_user("${username}", "${username}@example.com", "${PASSWORD}", email_verified=True)
`);
}

/** Dernier lien envoyé par e-mail à cette adresse. */
export function lastLink(email: string): string {
	const files = readdirSync(djangoEnv.EMAIL_DIR)
		.map((name) => readFileSync(path.join(djangoEnv.EMAIL_DIR, name), 'utf8'))
		.filter((content) => content.includes(`To: ${email}`));
	const dated = files.map((content) => ({
		date: Date.parse(content.match(/^Date: (.+)$/m)![1]),
		link: content.match(/http:\/\/\S+/)![0]
	}));
	return dated.sort((a, b) => b.date - a.date)[0].link;
}

export async function login(page: Page, username: string) {
	await page.getByLabel('Pseudo ou e-mail').fill(username);
	await page.getByLabel('Mot de passe').fill(PASSWORD);
	await page.getByRole('button', { name: 'Se connecter' }).click();
	await expect(page.getByRole('link', { name: username, exact: true })).toBeVisible();
}

export const matchLink = (page: Page, home: string, away: string) =>
	page.getByRole('link').filter({ hasText: home }).filter({ hasText: away });
