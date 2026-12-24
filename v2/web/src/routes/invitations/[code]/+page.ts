import { load as fetchApi } from '#lib/api.ts';
import { requireMe } from '#lib/nav.ts';
import type { Invitation } from '#lib/types.ts';

export async function load({ params, parent, url }) {
	const me = requireMe((await parent()).me, url);
	const code = encodeURIComponent(params.code);
	return {
		code,
		invitation: me.email_verified ? await fetchApi<Invitation>(`invitations/${code}/`) : null
	};
}
