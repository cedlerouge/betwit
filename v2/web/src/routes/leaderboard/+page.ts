import { load as fetchApi } from '#lib/api.ts';
import { requireMe } from '#lib/nav.ts';
import type { Circle, LeaderboardRow, Page } from '#lib/types.ts';

type Leaderboard = Page<LeaderboardRow> & { me: LeaderboardRow | null };

export async function load({ parent, url }) {
	const { me, competition } = await parent();
	const { email_verified } = requireMe(me, url);
	const circle = url.searchParams.get('circle') ?? '';
	const pageNumber = Math.max(1, Number(url.searchParams.get('page')) || 1);
	const query = new URLSearchParams({ page: String(pageNumber) });
	if (circle) query.set('circle', circle);

	const [board, circles] = await Promise.all([
		competition
			? fetchApi<Leaderboard>(`competitions/${competition.id}/leaderboard/?${query}`)
			: null,
		email_verified ? fetchApi<Circle[]>('circles/') : []
	]);
	return { board, circles, circle, pageNumber };
}
