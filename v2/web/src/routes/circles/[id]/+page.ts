import { load as fetchApi } from '#lib/api.ts';
import { requireMe } from '#lib/nav.ts';
import type { Circle, JoinRequest } from '#lib/types.ts';

export async function load({ params, parent, url }) {
	requireMe((await parent()).me, url);
	const circle = await fetchApi<Circle>(`circles/${params.id}/`);
	return {
		circle,
		requests: circle.is_owner ? await fetchApi<JoinRequest[]>(`circles/${params.id}/requests/`) : []
	};
}
