<script lang="ts">
	import { dayAndTime } from '#lib/format.ts';
	import type { Match } from '#lib/types.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
</script>

<svelte:head><title>Résultats, Betwit</title></svelte:head>

{#snippet list(matches: Match[])}
	<ul>
		{#each matches as match (match.id)}
			<li>
				<a href="/results/{match.id}">
					{match.home.name}
					{match.status === 'finished' ? `${match.home_score}–${match.away_score}` : '–'}
					{match.away.name}
				</a>
				<span class="muted">{dayAndTime(match.kickoff, data.timeZone)}</span>
			</li>
		{/each}
	</ul>
{/snippet}

<div class="sections">
	<h1>Résultats</h1>
	<section class="stack">
		<h2>À saisir</h2>
		{#if data.pending.length}
			{@render list(data.pending)}
		{:else}
			<p>Aucun résultat en attente.</p>
			{#if data.next}
				<p class="muted">
					Prochain match : {data.next.home.name} – {data.next.away.name},
					{dayAndTime(data.next.kickoff, data.timeZone)}.
				</p>
			{/if}
		{/if}
	</section>
	{#if data.entered.length}
		<section class="stack">
			<h2>Déjà saisis</h2>
			<p>Ouvrez un match pour corriger son résultat.</p>
			{@render list(data.entered)}
		</section>
	{/if}
</div>

<style>
	li {
		display: grid;
		padding-block: 0.5rem;
		border-bottom: 1px solid var(--line);
	}
	a {
		padding-block: 0.5rem;
		font-size: 1.125rem;
		font-weight: 650;
	}
</style>
