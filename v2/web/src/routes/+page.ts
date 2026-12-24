import { load as fetchApi } from '#lib/api.ts';
import type { Match } from '#lib/types.ts';

export async function load({ parent }) {
	const { competition } = await parent();
	return {
		matches: competition ? await fetchApi<Match[]>(`competitions/${competition.id}/matches/`) : []
	};
}
