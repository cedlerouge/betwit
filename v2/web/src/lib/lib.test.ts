import { describe as suite, expect, test } from 'vitest';
import { parseError } from './api.ts';
import { describeBonuses } from './bonus.ts';
import { explain } from './details.ts';
import { countdown, dayAndTime, groupBy, points, signed, time } from './format.ts';
import { describe, position, scoringZone } from './gap.ts';
import { safeNext } from './nav.ts';
import { rankChange, scale, steps, totals } from './progress.ts';
import type { Bonus } from './types.ts';

suite('ligne d’écart', () => {
	test('place le vainqueur de son côté', () => {
		expect(position(0)).toBe(50);
		expect(position(30)).toBe(0);
		expect(position(-15)).toBe(75);
		expect(position(80)).toBe(0);
	});

	test('la zone de points garde la même issue', () => {
		expect(scoringZone(12)).toEqual({ from: 7, to: 17 });
		expect(scoringZone(3)).toEqual({ from: 1, to: 8 });
		expect(scoringZone(-3)).toEqual({ from: -8, to: -1 });
		expect(scoringZone(0)).toEqual({ from: 0, to: 0 });
	});

	test('décrit l’écart', () => {
		expect(describe(7, 'France', 'Irlande')).toBe('France de 7');
		expect(describe(-3, 'France', 'Irlande')).toBe('Irlande de 3');
		expect(describe(0, 'France', 'Irlande')).toBe('match nul');
	});
});

suite('dates', () => {
	const kickoff = '2027-02-05T20:10:00Z';
	test('suivent le fuseau du joueur', () => {
		expect(time(kickoff, 'Europe/Paris')).toBe('21h10');
		expect(dayAndTime(kickoff, 'Pacific/Noumea')).toBe('samedi 6 février à 07h10');
	});
});

test('compte à rebours avant un match', () => {
	const now = Date.parse('2027-02-05T20:10:00Z');
	expect(countdown('2027-02-05T20:22:00Z', now)).toBe('dans 12 min');
	expect(countdown('2027-02-05T22:15:00Z', now)).toBe('dans 2 h 05');
	expect(countdown('2027-02-08T21:00:00Z', now)).toBe('dans 3 jours');
	expect(countdown('2027-02-05T20:00:00Z', now)).toBe('dans 0 min');
});

test('points au singulier et au pluriel', () => {
	expect(points(1)).toBe('1 point');
	expect(points(-1)).toBe('-1 point');
	expect(points(13.34)).toBe('13,34 points');
});

test('décrit les paris de bonus', () => {
	const text = (home_bonus: Bonus, away_bonus: Bonus) =>
		describeBonuses({ home_bonus, away_bonus }, 'Irlande', 'Angleterre');
	expect(text('', '')).toBe('');
	expect(text('offensive', 'defensive')).toBe('Irlande offensif, Angleterre défensif');
	expect(text('', 'offensive')).toBe('Angleterre offensif');
});

suite('évolution', () => {
	const nation = (name: string) => ({ id: 1, name, flag_code: '' });
	const match = { kickoff: '', home: nation('France'), away: nation('Italie'), average: 5 };
	const player = { username: 'lea', points: [9.26, null, -1], ranking: null };
	const matches = [1, 2, 3].map((id) => ({ ...match, id, home_score: 24, away_score: 17 }));

	test('cumule les points, sans pari le total ne bouge pas', () => {
		expect(totals(player, 4)).toEqual([0, 9.26, 9.26, 8.26]);
		expect(totals({ ...player, ranking: 12 }, 5).at(-1)).toBe(20.26);
	});

	test('ajoute le classement final une fois compté', () => {
		expect(steps({ matches, players: [player] })).toHaveLength(4);
		expect(steps({ matches, players: [player, { ...player, ranking: 0 }] }).at(-1)).toBe(
			'Classement final'
		);
	});

	test('graduations rondes', () => {
		expect(scale(0, 62)).toEqual([0, 20, 40, 60, 80]);
		expect(scale(-2, 7)).toEqual([-2, 0, 2, 4, 6, 8]);
		expect(scale(0, 0)).toEqual([0]);
	});
});

test('explique les points d’un pari', () => {
	const match = {
		home: { id: 1, name: 'Irlande', flag_code: 'ie' },
		away: { id: 2, name: 'Angleterre', flag_code: 'gb-eng' }
	};
	const bet = {
		home_score: 24,
		away_score: 17,
		home_tries: 3,
		away_tries: 2,
		home_bonus: 'offensive' as const,
		away_bonus: '' as const,
		surprise_accepted: false,
		points: 14
	};
	const details = { home_bonus: -2, outcome: 14, away_score: 2 };
	expect(explain({ ...match, my_bet: { ...bet, details } })).toEqual([
		{ label: 'Bonne issue', points: 14 },
		{ label: 'Score exact, Angleterre', points: 2 },
		{ label: 'Bonus offensif, Irlande', points: -2 }
	]);
	expect(explain({ ...match, my_bet: { ...bet, details: null } })).toBeNull();
	expect(explain({ ...match, my_bet: null })).toBeNull();
	expect([signed(9.34), signed(-1)]).toEqual(['+9,34', '−1']);
});

test('évolution du rang', () => {
	expect(rankChange({ rank: 1, previous_rank: null })).toBeNull();
	expect(rankChange({ rank: 1, previous_rank: 3 })).toEqual({
		mark: '▲ 2',
		label: '2 places gagnées'
	});
	expect(rankChange({ rank: 4, previous_rank: 3 })).toEqual({
		mark: '▼ 1',
		label: '1 place perdue'
	});
	expect(rankChange({ rank: 2, previous_rank: 2 })).toEqual({ mark: '=', label: 'rang inchangé' });
});

test('groupBy garde l’ordre', () => {
	expect(groupBy(['b1', 'a1', 'b2'], (value) => value[0])).toEqual([
		['b', ['b1', 'b2']],
		['a', ['a1']]
	]);
});

test('safeNext refuse les autres sites', () => {
	expect(safeNext('/circles/3?x=1')).toBe('/circles/3?x=1');
	for (const value of [null, '', 'https://example.com', '//example.com', '/\\example.com']) {
		expect(safeNext(value)).toBe('/');
	}
});

suite('erreurs de l’API', () => {
	test('message général', () => {
		expect(parseError(409, { detail: 'Fermé.' }).message).toBe('Fermé.');
		expect(parseError(400, ['Lien invalide.']).message).toBe('Lien invalide.');
		expect(parseError(400, { non_field_errors: ['Impossible.'] }).message).toBe('Impossible.');
	});
	test('erreurs par champ', () => {
		expect(parseError(400, { username: ['Déjà pris.'] }).fields).toEqual({
			username: ['Déjà pris.']
		});
	});
	test('panne sans détail technique', () => {
		expect(parseError(500, { detail: 'Traceback' }).message).not.toContain('Traceback');
		expect(parseError(404, undefined).message).toMatch(/Réessayez/);
	});
});
