import { expect, test } from '@playwright/test';
import {
	createPlayer,
	django,
	lastLink,
	login,
	matchLink,
	PASSWORD,
	resetCalendar
} from './helpers.ts';

test.beforeAll(resetCalendar);

test('s’inscrire, confirmer son e-mail, parier puis modifier son pari', async ({ page }) => {
	await page.goto('/');
	await page.getByRole('link', { name: 'Créer un compte' }).click();
	await page.getByLabel('Pseudo').fill('lea');
	await page.getByLabel('E-mail').fill('lea@example.com');
	await page.getByLabel('Mot de passe').fill('12345678');
	await page.getByRole('button', { name: 'Créer mon compte' }).click();
	await expect(page.getByText(/trop courant/)).toBeVisible();
	await page.getByLabel('Mot de passe').fill(PASSWORD);
	await page.getByRole('button', { name: 'Créer mon compte' }).click();
	await expect(page.getByText('Confirmez votre adresse lea@example.com')).toBeVisible();

	await matchLink(page, 'Irlande', 'Angleterre').click();
	await expect(page.getByRole('heading', { level: 1 })).toHaveText('Irlande – Angleterre');
	await expect(page.getByRole('button', { name: 'Enregistrer mon pari' })).toBeHidden();

	await page.goto(lastLink('lea@example.com'));
	await expect(page.getByRole('heading', { name: 'Adresse confirmée' })).toBeVisible();
	await page.getByRole('link', { name: 'Continuer' }).click();
	await expect(page.getByText('Il vous reste 15 matchs à pronostiquer.')).toBeVisible();

	await matchLink(page, 'Irlande', 'Angleterre').click();
	const ireland = page.getByRole('group', { name: 'Irlande', exact: true });
	await ireland.getByLabel('Score').fill('9');
	await page.getByRole('group', { name: 'Angleterre', exact: true }).getByLabel('Score').fill('17');
	await expect(page.getByText('Votre pari : Angleterre de 8')).toBeVisible();
	for (let i = 0; i < 2; i++) await page.getByLabel('Ajouter un essai, Irlande').click();
	await expect(page.getByText('2 essais font au moins 10 points')).toBeVisible();
	await expect(page.getByRole('button', { name: 'Enregistrer mon pari' })).toBeDisabled();
	await ireland.getByLabel('Score').fill('24');
	await page.getByRole('combobox', { name: 'Angleterre' }).selectOption('Défensif');
	await page.getByRole('button', { name: 'Enregistrer mon pari' }).click();
	await expect(page.getByText('Pari enregistré')).toBeVisible();

	await page.getByLabel('Ajouter un essai, Irlande').click();
	await expect(page.getByText('Pari enregistré')).toBeHidden();

	await page.reload();
	await expect(ireland.getByLabel('Score')).toHaveValue('24');
	await expect(page.getByRole('combobox', { name: 'Angleterre' })).toHaveValue('defensive');
	await expect(page.getByRole('combobox', { name: 'Irlande' })).toHaveValue('');
	await ireland.getByLabel('Score').fill('27');
	await page.getByRole('button', { name: 'Enregistrer mon pari' }).click();
	await expect(page.getByText('Pari enregistré')).toBeVisible();
	await page.getByRole('link', { name: 'Matchs', exact: true }).click();
	await expect(matchLink(page, 'Irlande', 'Angleterre')).toContainText('27–17');
	await expect(page.getByText('Il vous reste 14 matchs à pronostiquer.')).toBeVisible();
});

test('un pari envoyé après le coup d’envoi est refusé', async ({ page }) => {
	createPlayer('tardif');
	await page.goto('/login');
	await login(page, 'tardif');
	await matchLink(page, 'France', 'Galles').click();
	await page.getByRole('group', { name: 'France', exact: true }).getByLabel('Score').fill('20');
	await page.getByRole('group', { name: 'Galles', exact: true }).getByLabel('Score').fill('10');

	// Le formulaire est resté ouvert pendant que le match commençait.
	django(`
m = match("France", "Galles")
m.kickoff = timezone.now()
m.save()
`);
	await page.getByRole('button', { name: 'Enregistrer mon pari' }).click();
	await expect(page.getByText('Les paris sont fermés pour ce match.')).toBeVisible();
	await page.reload();
	await expect(page.getByText('Le match a commencé, les paris sont fermés.')).toBeVisible();
	await expect(page.getByRole('button', { name: 'Enregistrer mon pari' })).toBeHidden();
});

test('inviter un ami, qui entre après validation du propriétaire', async ({ page, browser }) => {
	createPlayer('capitaine');
	createPlayer('ami');
	await page.goto('/circles');
	await login(page, 'capitaine');
	await page.getByLabel("Nom de l'équipe").fill('Troisième mi-temps');
	await page.getByRole('button', { name: "Créer l'équipe" }).click();
	const link = (await page.getByText(/\/invitations\//).textContent())!.trim();

	const friend = await (await browser.newContext()).newPage();
	await friend.goto(link);
	await login(friend, 'ami');
	await expect(friend.getByRole('heading', { name: 'Rejoindre Troisième mi-temps' })).toBeVisible();
	await friend.getByRole('button', { name: 'Demander à rejoindre' }).click();
	await expect(friend.getByText("capitaine doit l'accepter")).toBeVisible();

	await page.goto(lastLink('capitaine@example.com'));
	await page.getByRole('button', { name: 'Accepter ami' }).click();
	await expect(page.getByRole('button', { name: 'Retirer ami' })).toBeVisible();

	await friend.getByRole('link', { name: 'Équipes' }).click();
	await friend.getByRole('link', { name: 'Troisième mi-temps' }).click();
	await expect(friend.getByRole('heading', { name: 'Membres' })).toBeVisible();
	await expect(friend.getByRole('heading', { name: 'Inviter des amis' })).toBeHidden();
	await friend.context().close();
});

test('un résultat donne des points et remplit le classement', async ({ page }) => {
	createPlayer('expert');
	createPlayer('novice');
	django(`
m = match("Écosse", "Italie")
save_match_bet(User.objects.get(username="expert"), m, MatchScore(24, 17, 3, 2))
save_match_bet(User.objects.get(username="novice"), m, MatchScore(10, 20, 1, 2), away_bonus="defensive")
m.kickoff = timezone.now()
m.status, m.home_score, m.away_score, m.home_tries, m.away_tries = "finished", 24, 17, 3, 2
m.save()
settle_match(m)
`);
	await page.goto('/leaderboard');
	await login(page, 'novice');
	const rows = page.getByRole('row');
	await expect(rows.nth(1)).toContainText('expert');
	// Cote (2 + 1 - 1) / 2 × 7 = 7 : 14 + 4 + 4 + 2
	await expect(rows.nth(1)).toContainText('24');
	// Mauvais vainqueur : 1 point d'essais, et 4 pour le bonus défensif de l'Italie
	await expect(page.getByText('Vous êtes 2e sur 2, avec 5 points.')).toBeVisible();
	await expect(page.getByText('19 points de retard sur expert.')).toBeVisible();
	const mine = page.getByRole('table', { name: 'Mes points, match par match' });
	// 5 points pour novice, (24 + 5) / 2 en moyenne
	const row = mine.getByRole('row', { name: /Écosse 24–17 Italie/ });
	await expect(row.getByRole('cell')).toHaveText(['5', '24', '14,5']);
	await expect(mine.getByRole('columnheader')).toHaveText(['Match', 'Moi', 'expert', 'Moyenne']);

	await page.getByRole('link', { name: 'Matchs', exact: true }).click();
	await matchLink(page, 'Écosse', 'Italie').click();
	await expect(page.getByRole('img')).toHaveAttribute(
		'aria-label',
		'Votre pari : Italie de 10. Résultat : Écosse de 7'
	);
	await expect(page.getByRole('row', { name: /expert/ })).toContainText('24–17');
	const details = page.getByRole('table', { name: 'Détail de mes points' });
	await expect(details.getByRole('row')).toHaveText([
		/Essais exacts, Italie\s*\+1/,
		/Bonus défensif, Italie\s*\+4/
	]);
	await expect(page.getByRole('row', { name: /novice/ })).toContainText('Italie défensif');

	// Au match suivant, novice trouve le score exact et passe devant.
	django(`
m = match("Galles", "Irlande")
save_match_bet(User.objects.get(username="novice"), m, MatchScore(12, 30, 1, 4))
m.kickoff = timezone.now()
m.status, m.home_score, m.away_score, m.home_tries, m.away_tries = "finished", 12, 30, 1, 4
m.save()
settle_match(m)
`);
	await page.goto('/leaderboard');
	await expect(page.getByText('Vous êtes 1er sur 2, avec 29 points.')).toBeVisible();
	await expect(page.getByText('1 place gagnée au dernier match.')).toBeVisible();
	await expect(page.getByRole('row', { name: /2.*1 place perdue.*expert/ })).toBeVisible();
});

test('pronostiquer le classement final', async ({ page }) => {
	resetCalendar();
	createPlayer('devin');
	await page.goto('/ranking');
	await page.getByRole('link', { name: 'Se connecter pour parier' }).click();
	await login(page, 'devin');
	const nations = page.getByRole('main').getByRole('listitem');
	await expect(nations).toHaveCount(6);
	while (!(await nations.first().textContent())?.includes('France')) {
		await page.getByRole('button', { name: 'Monter France' }).click();
	}
	await page.getByRole('checkbox', { name: /France gagne tous ses matchs/ }).check();
	await page.getByRole('button', { name: 'Enregistrer mon classement' }).click();
	await expect(page.getByText('Classement enregistré.')).toBeVisible();
	await page.reload();
	await expect(nations.first()).toContainText('France');
	await expect(page.getByRole('checkbox', { name: /France gagne/ })).toBeChecked();
});

test('consulter les statistiques sans compte', async ({ page }) => {
	resetCalendar();
	await page.goto('/');
	await matchLink(page, 'Irlande', 'Angleterre').click();
	const table = page.getByRole('table', { name: 'Dernières confrontations' });
	await expect(table).toBeHidden();
	await page.getByText('Statistiques pour vous aider').click();
	await expect(table.getByRole('row').nth(1)).toContainText('Angleterre 21–42 Irlande');
	await expect(page.getByRole('row', { name: /Points marqués/ })).toBeVisible();
});

test('l’organisateur saisit un résultat depuis son téléphone', async ({ page }) => {
	resetCalendar();
	createPlayer('orga');
	createPlayer('curieux');
	django(`
User.objects.filter(username="orga").update(is_staff=True, is_superuser=True)
m = match("Italie", "France")
m.surprise_text, m.surprise_gain, m.surprise_loss = "Au moins un drop", 3, 2
m.save()
save_match_bet(User.objects.get(username="curieux"), m, MatchScore(10, 30, 1, 4), surprise_accepted=True)
m.kickoff = timezone.now()
m.save()
`);
	await page.goto('/results');
	await login(page, 'orga');
	await page.getByRole('link', { name: /Italie – France/ }).click();
	await page.getByRole('group', { name: 'Italie', exact: true }).getByLabel('Score').fill('10');
	await page.getByRole('group', { name: 'France', exact: true }).getByLabel('Score').fill('30');
	await page.getByLabel('Ajouter un essai, Italie').click();
	for (let i = 0; i < 4; i++) await page.getByLabel('Ajouter un essai, France').click();
	await page.getByLabel('Réalisé', { exact: true }).check();
	await page.getByRole('button', { name: 'Enregistrer le résultat' }).click();
	// Cote 7 : 14 + 4 + 4 + 2, et 3 pour le pari surprise
	await expect(page.getByRole('row', { name: /curieux/ })).toContainText('27');
	await page.getByRole('link', { name: 'Corriger le résultat' }).click();
	await expect(
		page.getByRole('group', { name: 'France', exact: true }).getByLabel('Score')
	).toHaveValue('30');
});

test('un joueur ne peut pas ouvrir la saisie des résultats', async ({ page }) => {
	createPlayer('intrus');
	await page.goto('/results');
	await login(page, 'intrus');
	await expect(page.getByText('Cette page est réservée aux organisateurs.')).toBeVisible();
});
