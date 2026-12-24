import type { Score } from '#lib/types.ts';

/** Un champ vidé vaut null ou undefined. */
export type ScoreDraft = {
	[Key in keyof Score]: Key extends `${string}_score` ? number | null | undefined : number;
};

export const draft = (from: { [Key in keyof Score]: number | null } | null): ScoreDraft => ({
	home_score: from?.home_score,
	away_score: from?.away_score,
	home_tries: from?.home_tries ?? 0,
	away_tries: from?.away_tries ?? 0
});

/** Écart de points, ou null tant qu'un score manque. */
export const gapOf = (values: ScoreDraft) =>
	values.home_score == null || values.away_score == null
		? null
		: values.home_score - values.away_score;

/** Explique un score trop bas pour le nombre d'essais, ou renvoie ''. */
export const impossible = (values: ScoreDraft, home: string, away: string) =>
	[
		{ name: home, score: values.home_score, tries: values.home_tries },
		{ name: away, score: values.away_score, tries: values.away_tries }
	]
		.filter(({ score, tries }) => score != null && tries * 5 > score)
		.map(({ name, tries }) => `${name} : ${tries} essais font au moins ${tries * 5} points.`)
		.join(' ');
