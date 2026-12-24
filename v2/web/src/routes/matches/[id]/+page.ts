import { get, load as fetchApi } from '#lib/api.ts';
import type { Circle, Match, MatchStats, Page, PlayerBet } from '#lib/types.ts';

export async function load({ params, parent, url }) {
	const [match, { me }] = await Promise.all([fetchApi<Match>(`matches/${params.id}/`), parent()]);
	const started = Date.now() >= Date.parse(match.kickoff);
	const circle = url.searchParams.get('circle') ?? '';
	const query = circle ? `?circle=${encodeURIComponent(circle)}` : '';
	const [stats, bets, circles] = await Promise.all([
		// Une aide facultative : son échec ne doit pas empêcher de parier.
		match.is_open ? get<MatchStats>(`matches/${params.id}/stats/`).catch(() => null) : null,
		me && started ? fetchApi<Page<PlayerBet>>(`matches/${params.id}/bets/${query}`) : null,
		me?.email_verified && started ? fetchApi<Circle[]>('circles/') : []
	]);
	return { match, stats, bets, circles, circle };
}
