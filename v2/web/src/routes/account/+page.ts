import { requireMe } from '#lib/nav.ts';

export async function load({ parent, url }) {
	return { me: requireMe((await parent()).me, url) };
}
