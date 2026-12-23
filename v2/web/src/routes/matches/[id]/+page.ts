import { load as fetchApi } from '#lib/api.ts';
import type { Circle, Match, Page, PlayerBet } from '#lib/types.ts';

export async function load({ params, parent, url }) {
	const [match, { me }] = await Promise.all([fetchApi<Match>(`matches/${params.id}/`), parent()]);
	const started = Date.now() >= Date.parse(match.kickoff);
	const circle = url.searchParams.get('circle') ?? '';
	const query = circle ? `?circle=${encodeURIComponent(circle)}` : '';
	const [bets, circles] =
		me && started
			? await Promise.all([
					fetchApi<Page<PlayerBet>>(`matches/${params.id}/bets/${query}`),
					me.email_verified ? fetchApi<Circle[]>('circles/') : []
				])
			: [null, []];
	return { match, bets, circles, circle };
}
