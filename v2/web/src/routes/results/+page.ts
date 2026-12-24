import { load as fetchApi } from '#lib/api.ts';
import { requireOrganiser } from '#lib/nav.ts';
import type { Match } from '#lib/types.ts';

export async function load({ parent, url }) {
	const { me, competition } = await parent();
	requireOrganiser(me, url);
	const matches = competition
		? await fetchApi<Match[]>(`competitions/${competition.id}/matches/`)
		: [];
	const started = matches.filter(
		(match) => match.status !== 'cancelled' && Date.parse(match.kickoff) <= Date.now()
	);
	return {
		pending: started.filter((match) => match.status === 'scheduled'),
		entered: started.filter((match) => match.status === 'finished').reverse(),
		next: matches.find((match) => match.is_open) ?? null
	};
}
