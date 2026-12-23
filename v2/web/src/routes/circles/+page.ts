import { load as fetchApi } from '#lib/api.ts';
import { requireMe } from '#lib/nav.ts';
import type { Circle } from '#lib/types.ts';

export async function load({ parent, url }) {
	const me = requireMe((await parent()).me, url);
	return { circles: me.email_verified ? await fetchApi<Circle[]>('circles/') : [] };
}
