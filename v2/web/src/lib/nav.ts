import { error, redirect } from '@sveltejs/kit';
import type { Me } from '#lib/types.ts';

/** N'accepte qu'un chemin interne, pour ne pas rediriger vers un autre site. */
export function safeNext(value: string | null): string {
	return value && /^\/(?![/\\])/.test(value) ? value : '/';
}

export function requireMe(me: Me | null, url: URL): Me {
	if (!me) redirect(307, `/login?next=${encodeURIComponent(url.pathname + url.search)}`);
	return me;
}

export function requireOrganiser(me: Me | null, url: URL): Me {
	if (!requireMe(me, url).can_enter_results)
		error(403, 'Cette page est réservée aux organisateurs.');
	return me!;
}
