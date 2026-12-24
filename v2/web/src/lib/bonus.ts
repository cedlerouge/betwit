import type { Bonus, MatchBet } from '#lib/types.ts';

export const BONUSES: { value: Bonus; label: string }[] = [
	{ value: '', label: 'Aucun' },
	{ value: 'offensive', label: 'Offensif' },
	{ value: 'defensive', label: 'Défensif' }
];

/** « Irlande offensif, Angleterre défensif », ou '' sans pari de bonus. */
export const describeBonuses = (
	bet: Pick<MatchBet, 'home_bonus' | 'away_bonus'>,
	home: string,
	away: string
) =>
	[
		{ name: home, bonus: bet.home_bonus },
		{ name: away, bonus: bet.away_bonus }
	]
		.filter(({ bonus }) => bonus)
		.map(({ name, bonus }) => `${name} ${bonus === 'offensive' ? 'offensif' : 'défensif'}`)
		.join(', ');
