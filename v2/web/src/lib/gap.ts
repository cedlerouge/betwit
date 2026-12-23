/** Géométrie de la ligne d'écart. Un écart positif donne l'avantage au domicile, à gauche. */

export const MAX_GAP = 30;
const CLOSE_GAP = 5;

/** Position en pourcentage, de 0 (bord domicile) à 100 (bord extérieur). */
export function position(gap: number): number {
	const clamped = Math.max(-MAX_GAP, Math.min(MAX_GAP, gap));
	return 50 - (clamped / MAX_GAP) * 50;
}

/**
 * Écarts qui rapportent le bonus de proximité pour un pari donné : à 5 points
 * près et avec la même issue. Même règle que scoring/match.py côté API.
 */
export function scoringZone(gap: number): { from: number; to: number } {
	if (gap === 0) return { from: 0, to: 0 };
	if (gap > 0) return { from: Math.max(1, gap - CLOSE_GAP), to: gap + CLOSE_GAP };
	return { from: gap - CLOSE_GAP, to: Math.min(-1, gap + CLOSE_GAP) };
}

export function describe(gap: number, home: string, away: string): string {
	if (gap === 0) return 'match nul';
	return `${gap > 0 ? home : away} de ${Math.abs(gap)}`;
}
