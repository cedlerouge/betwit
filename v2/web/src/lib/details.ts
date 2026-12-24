import type { Match } from '#lib/types.ts';

/** Ce que chaque élément du pari a rapporté ou coûté, dans l'ordre du barème. */
export function explain({ my_bet, home, away }: Pick<Match, 'my_bet' | 'home' | 'away'>) {
	const bonus = (kind: string) => (kind === 'offensive' ? 'Bonus offensif' : 'Bonus défensif');
	const details = my_bet?.details;
	if (!details) return null;
	const labels = {
		outcome: 'Bonne issue',
		gap_exact: 'Écart exact',
		gap_close: 'Écart à 5 points près',
		home_score: `Score exact, ${home.name}`,
		away_score: `Score exact, ${away.name}`,
		home_tries: `Essais exacts, ${home.name}`,
		away_tries: `Essais exacts, ${away.name}`,
		home_bonus: `${bonus(my_bet.home_bonus)}, ${home.name}`,
		away_bonus: `${bonus(my_bet.away_bonus)}, ${away.name}`,
		surprise: 'Pari surprise'
	};
	return (Object.keys(labels) as (keyof typeof labels)[]).flatMap((key) =>
		details[key] === undefined ? [] : [{ label: labels[key], points: details[key] }]
	);
}
