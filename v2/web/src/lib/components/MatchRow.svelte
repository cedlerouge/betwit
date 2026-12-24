<script lang="ts">
	import GapLine from '#lib/components/GapLine.svelte';
	import { day, points, time } from '#lib/format.ts';
	import type { Match } from '#lib/types.ts';

	let { match, timeZone }: { match: Match; timeZone: string } = $props();

	const bet = $derived(match.my_bet);
	const finished = $derived(match.status === 'finished');
	const status = $derived.by(() => {
		if (match.status === 'cancelled') return 'Annulé';
		if (finished) return bet ? '' : 'Pas de pari';
		if (match.is_open) return bet ? 'Modifier mon pari' : 'Parier';
		return Date.parse(match.kickoff) > Date.now()
			? 'Reporté, paris fermés'
			: 'En cours, paris fermés';
	});
</script>

<li>
	<a href="/matches/{match.id}">
		<span class="when muted">{day(match.kickoff, timeZone)}, {time(match.kickoff, timeZone)}</span>
		<span class="teams">
			<span>{match.home.name}</span>
			{#if finished}
				<span class="score">{match.home_score}<i>–</i>{match.away_score}</span>
			{:else if bet}
				<span class="score mine">
					<span class="visually-hidden">Votre pari :</span>
					{bet.home_score}<i>–</i>{bet.away_score}
				</span>
			{:else}
				<span class="muted">contre</span>
			{/if}
			<span class="away">{match.away.name}</span>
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
				{#if bet.points !== null}<span class="mine">{points(bet.points)}</span>{/if}
			{:else}
				<span class={match.is_open ? 'action' : 'muted'}>{status}</span>
			{/if}
		</span>
	</a>
</li>

<style>
	li {
		border-bottom: 1px solid var(--line);
	}
	a {
		display: grid;
		gap: 0.375rem;
		padding-block: 1rem;
		color: inherit;
		text-decoration: none;
	}
	.when::first-letter {
		text-transform: uppercase;
	}
	.when,
	.foot {
		display: block;
		font-size: 0.9375rem;
	}
	.teams {
		display: grid;
		grid-template-columns: 1fr auto 1fr;
		align-items: center;
		gap: 0.75rem;
		font-size: 1.125rem;
		font-weight: 650;
	}
	.teams .muted {
		font-size: 0.9375rem;
		font-weight: 400;
	}
	.away {
		text-align: right;
	}
	.score {
		font-size: 2rem;
	}
	.score i {
		margin-inline: 0.15em;
		font-style: normal;
		font-weight: 400;
	}
	.foot {
		display: flex;
		justify-content: space-between;
		gap: 1rem;
	}
	.action {
		color: var(--primary);
		font-weight: 650;
		text-decoration: underline;
		text-underline-offset: 0.2em;
	}
</style>
