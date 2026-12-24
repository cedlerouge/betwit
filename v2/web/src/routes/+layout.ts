import { get } from '#lib/api.ts';
import { browserTimeZone } from '#lib/format.ts';
import type { Competition, Me } from '#lib/types.ts';

export const ssr = false;

export async function load() {
	// Un échec ici ne bloque pas l'application : la page affichera sa propre erreur.
	const [me, competitions] = await Promise.all([
		get<Me>('me/').catch(() => null),
		get<Competition[]>('competitions/').catch(() => [])
	]);
	const competition =
		competitions.find((c) => c.state === 'active') ??
		competitions.find((c) => c.state === 'upcoming') ??
		competitions[0] ??
		null;
	return { me, competition, timeZone: me?.timezone ?? browserTimeZone() };
}
