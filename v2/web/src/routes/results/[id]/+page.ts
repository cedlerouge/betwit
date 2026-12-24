import { load as fetchApi } from '#lib/api.ts';
import { requireOrganiser } from '#lib/nav.ts';
import type { Match } from '#lib/types.ts';

export async function load({ params, parent, url }) {
	requireOrganiser((await parent()).me, url);
	return { match: await fetchApi<Match>(`matches/${params.id}/`) };
}
