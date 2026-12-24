<script lang="ts">
	import MatchRow from '#lib/components/MatchRow.svelte';
	import { groupBy } from '#lib/format.ts';
	import type { Match } from '#lib/types.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	const byKickoff = (a: Match, b: Match) => Date.parse(a.kickoff) - Date.parse(b.kickoff);
	const sorted = $derived([...data.matches].sort(byKickoff));
	const missing = $derived(sorted.filter((match) => match.is_open && !match.my_bet).length);
	// Le bandeau montre le prochain match à pronostiquer, sinon le prochain match tout court.
	const featured = $derived(
		sorted.find((match) => match.is_open && !match.my_bet) ?? sorted.find((match) => match.is_open)
	);
	const rest = $derived(sorted.filter((match) => match !== featured));
	const isOver = (match: Match) => match.status !== 'scheduled';
	const coming = $derived(
		groupBy(
			rest.filter((match) => !isOver(match)),
			(match) => match.stage
		)
	);
	// Les résultats les plus récents d'abord.
	const played = $derived(
		groupBy(rest.filter(isOver).toReversed(), (match) => match.stage).map(
			([stage, matches]) => [stage, matches.toReversed()] as const
		)
	);
</script>

<svelte:head><title>Matchs, Betwit</title></svelte:head>

{#snippet round(stage: string, matches: readonly Match[])}
	<section class="stack">
		<h3>{stage}</h3>
		<ul>
			{#each matches as match (match.id)}
				<li><MatchRow {match} timeZone={data.timeZone} /></li>
			{/each}
		</ul>
	</section>
{/snippet}

{#if data.competition && data.matches.length}
	<div class="band">
		<div class="hero wide">
			<div class="stack intro">
				<h1>{data.competition.name} {data.competition.year}</h1>
				{#if !data.me}
					<p>
						Pronostiquez les scores, comparez-vous à vos amis. À points, sans argent.
						<a href="/rules">Voir les règles</a>
					</p>
					<div class="row">
						<a class="button" href="/register">Créer un compte</a>
						<a href="/login">J'ai déjà un compte</a>
					</div>
				{:else if missing}
					<p>
						Il vous reste {missing}
						{missing > 1 ? 'matchs à pronostiquer' : 'match à pronostiquer'}.
					</p>
				{:else if featured}
					<p>Tous vos paris sont faits. Ils restent modifiables jusqu'au coup d'envoi.</p>
				{/if}
			</div>
			{#if featured}<MatchRow match={featured} timeZone={data.timeZone} featured />{/if}
		</div>
	</div>
	{#if coming.length}
		<div class="sections wide">
			<h2 class="visually-hidden">Matchs à venir</h2>
			{#each coming as [stage, matches] (stage)}{@render round(stage, matches)}{/each}
		</div>
	{/if}
	{#if played.length}
		<div class="sections wide">
			<h2>Matchs joués</h2>
			{#each played as [stage, matches] (stage)}{@render round(stage, matches)}{/each}
		</div>
	{/if}
{:else}
	<div class="stack">
		<h1>Aucun match pour l'instant</h1>
		<p>Le calendrier apparaîtra ici dès qu'une compétition sera ouverte.</p>
	</div>
{/if}

<style>
	.hero {
		display: grid;
		gap: 1.75rem;
	}
	.intro {
		align-content: center;
		gap: 0.75rem;
	}
	@media (min-width: 60rem) {
		.hero {
			grid-template-columns: 2fr 3fr;
			gap: 3rem;
		}
	}
	.sections {
		gap: 2rem;
	}
	.sections .stack {
		gap: 0.75rem;
	}
	h3 {
		font-size: 1.125rem;
		font-weight: 680;
	}
	ul {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(min(100%, 19rem), 1fr));
		gap: 0.75rem;
	}
</style>
