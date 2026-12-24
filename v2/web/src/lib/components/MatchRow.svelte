<script lang="ts">
	import GapLine from '#lib/components/GapLine.svelte';
	import Badge from '#lib/components/Badge.svelte';
	import { countdown, day, points, time } from '#lib/format.ts';
	import type { Match } from '#lib/types.ts';

	interface Props {
		match: Match;
		timeZone: string;
		/** Grand format, dans le bandeau de l'accueil. */
		featured?: boolean;
	}
	let { match, timeZone, featured = false }: Props = $props();

	const bet = $derived(match.my_bet);
	const finished = $derived(match.status === 'finished');
	const live = $derived(
		match.status === 'scheduled' && !match.is_open && Date.parse(match.kickoff) <= Date.now()
	);
	const status = $derived.by(() => {
		if (match.status === 'cancelled') return 'Annulé';
		if (finished) return bet ? '' : 'Pas de pari';
		if (match.is_open) return bet ? 'Modifier mon pari' : 'Parier';
		return live ? 'En cours, paris fermés' : 'Reporté, paris fermés';
	});
</script>

<a href="/matches/{match.id}" class={{ featured, live, card: !featured }}>
	<span class="when muted">
		<span>{day(match.kickoff, timeZone)}, {time(match.kickoff, timeZone)}</span>
		{#if featured}<strong>{countdown(match.kickoff)}</strong>{/if}
	</span>
	<span class="teams">
		<span class="team">
			<Badge nation={match.home} size={featured ? '4.5rem' : '2.375rem'} />
			{match.home.name}
		</span>
		{#if finished}
			<span class="middle score">{match.home_score}<i>–</i>{match.away_score}</span>
		{:else if bet}
			<span class="middle">
				<span class="score mine">{bet.home_score}<i>–</i>{bet.away_score}</span>
				<span class="mine">Votre pari</span>
			</span>
		{:else}
			<span class="middle muted">contre</span>
		{/if}
		<span class="team">
			<Badge nation={match.away} size={featured ? '4.5rem' : '2.375rem'} />
			{match.away.name}
		</span>
	</span>
	{#if bet || finished}
		<GapLine
			home={match.home.name}
			away={match.away.name}
			mine={bet && bet.home_score - bet.away_score}
			result={finished ? match.home_score! - match.away_score! : null}
		/>
	{/if}
	<span class="foot">
		{#if finished && bet}
			<span class="muted">Votre pari : {bet.home_score}–{bet.away_score}</span>
			{#if bet.points !== null}<span class="points">{points(bet.points)}</span>{/if}
		{:else if match.is_open}
			<span class={['button', { quiet: !featured }]}>{status}</span>
		{:else}
			<span class={live ? 'now' : 'muted'}>{status}</span>
		{/if}
	</span>
</a>

<style>
	a {
		display: grid;
		align-content: start;
		gap: 0.625rem;
		height: 100%;
		color: inherit;
		text-decoration: none;
	}
	.card {
		padding: 0.875rem 1rem;
	}
	.card:hover {
		border-color: var(--primary);
	}
	.when {
		display: flex;
		flex-wrap: wrap;
		justify-content: space-between;
		gap: 0 1rem;
		font-size: 0.9375rem;
	}
	.when > span::first-letter {
		text-transform: uppercase;
	}
	.when > span {
		display: inline-block;
	}
	.when strong {
		color: var(--ink);
	}
	.teams {
		display: grid;
		grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr);
		align-items: center;
		gap: 0.5rem;
		text-align: center;
	}
	.team {
		display: grid;
		justify-items: center;
		gap: 0.25rem;
		font-size: 1.0625rem;
		font-weight: 680;
		line-height: 1.2;
	}
	span:not(.score) > .score,
	.middle > .mine {
		display: block;
	}
	.middle:not(.score) {
		font-size: 0.875rem;
	}
	.score {
		font-size: 2.75rem;
	}
	.score i {
		margin-inline: 0.12em;
		font-style: normal;
		font-weight: 400;
	}
	.foot {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 1rem;
		margin-top: auto;
		font-size: 0.9375rem;
	}
	.foot .button {
		width: 100%;
		min-height: 2.75rem;
		font-size: 1rem;
	}
	.points {
		padding: 0.125rem 0.625rem;
		background: var(--mine-soft);
		border-radius: 1rem;
		color: var(--mine);
		font-weight: 700;
	}
	.now {
		color: var(--danger);
		font-weight: 650;
	}
	.now::before {
		content: '';
		display: inline-block;
		width: 0.625rem;
		height: 0.625rem;
		margin-right: 0.5rem;
		background: currentColor;
		border-radius: 50%;
	}
	.featured {
		gap: 1.25rem;
	}
	/* Le terrain : touches, médiane, et lignes des 10 mètres en pointillé. */
	.featured .teams {
		padding: 1.5rem 0.25rem 1.25rem;
		border: 2px solid #ffffff52;
		background:
			linear-gradient(#ffffff52 0 0) center / 2px 100% no-repeat,
			repeating-linear-gradient(#ffffff3d 0 10px, transparent 0 22px) 36% 0 / 2px 100% no-repeat,
			repeating-linear-gradient(#ffffff3d 0 10px, transparent 0 22px) 64% 0 / 2px 100% no-repeat,
			#ffffff0f;
	}
	.featured .middle {
		padding: 0.25rem 0.5rem;
		background: var(--band);
		border-radius: 0.5rem;
	}
	.featured .team {
		gap: 0.5rem;
		font-size: clamp(1.25rem, 5.5vw, 1.625rem);
		font-weight: 760;
		font-stretch: 88%;
	}
	.featured .score {
		font-size: clamp(3rem, 14vw, 4.5rem);
	}
</style>
