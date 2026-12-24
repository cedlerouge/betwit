import type { LeaderboardRow, Progress, ProgressPlayer } from '#lib/types.ts';

/** Étapes de la courbe : le départ, chaque match, puis le classement final s'il est compté. */
export function steps({ matches, players }: Progress): string[] {
	return [
		'Départ',
		...matches.map((m) => `${m.home.name} ${m.home_score}–${m.away_score} ${m.away.name}`),
		...(players.some((player) => player.ranking !== null) ? ['Classement final'] : [])
	];
}

/** Total après chaque étape. Un match sans pari laisse le total inchangé. */
export function totals(player: ProgressPlayer, count: number): number[] {
	const gains = [0, ...player.points, player.ranking].slice(0, count);
	let sum = 0;
	// Les points ont au plus 2 décimales : on efface les restes de calcul flottant.
	return gains.map((gain) => (sum = Math.round((sum + (gain ?? 0)) * 100) / 100));
}

/** Graduations rondes de part et d'autre de zéro. */
export function scale(low: number, high: number): number[] {
	const span = Math.max(high - low, 1);
	const step = [1, 2, 5, 10, 20, 50, 100, 200, 500].find((size) => span / size <= 5) ?? 1000;
	const first = Math.floor(low / step);
	return Array.from({ length: Math.ceil(high / step) - first + 1 }, (_, i) => (first + i) * step);
}

/** Évolution du rang depuis le dernier match, ou null s'il n'y a rien à comparer. */
export function rankChange({
	rank,
	previous_rank
}: Pick<LeaderboardRow, 'rank' | 'previous_rank'>) {
	if (previous_rank === null) return null;
	const gained = previous_rank - rank;
	if (!gained) return { mark: '=', label: 'rang inchangé' };
	const count = Math.abs(gained);
	const s = count === 1 ? '' : 's';
	return gained > 0
		? { mark: `▲ ${count}`, label: `${count} place${s} gagnée${s}` }
		: { mark: `▼ ${count}`, label: `${count} place${s} perdue${s}` };
}
