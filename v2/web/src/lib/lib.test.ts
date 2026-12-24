import { describe as suite, expect, test } from 'vitest';
import { parseError } from './api.ts';
import { describeBonuses } from './bonus.ts';
import { dayAndTime, groupBy, points, time } from './format.ts';
import { describe, position, scoringZone } from './gap.ts';
import { safeNext } from './nav.ts';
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
