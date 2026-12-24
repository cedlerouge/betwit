import { ApiError, get, load as fetchApi } from '#lib/api.ts';
import type { Nation, Page, RankingBet, Standing } from '#lib/types.ts';

export async function load({ parent }) {
	const { competition, me } = await parent();
	if (!competition) return { nations: [], standings: [], bet: null, bets: null, open: false };

	const base = `competitions/${competition.id}/`;
	const deadline = competition.ranking_deadline;
	const open = deadline !== null && Date.now() < Date.parse(deadline);
	const [{ nations }, standings, bet, bets] = await Promise.all([
		fetchApi<{ nations: Nation[] }>(base),
		fetchApi<Standing[]>(`${base}standings/`),
		me?.email_verified
			? get<RankingBet>(`${base}ranking-bet/`).catch((cause) => {
					if (cause instanceof ApiError && cause.status === 404) return null;
					throw cause;
				})
			: null,
		me && deadline && !open ? fetchApi<Page<RankingBet>>(`${base}ranking-bets/`) : null
	]);
	return { nations, standings, bet, bets, open };
}
