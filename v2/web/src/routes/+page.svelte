<script lang="ts">
	import MatchRow from '#lib/components/MatchRow.svelte';
	import { groupBy } from '#lib/format.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	const days = $derived(groupBy(data.matches, (match) => match.stage));
	const missing = $derived(data.matches.filter((match) => match.is_open && !match.my_bet).length);
</script>

<svelte:head><title>Matchs, Betwit</title></svelte:head>

{#if data.competition && data.matches.length}
	<div class="sections">
		<div class="stack">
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
			{/if}
		</div>
		{#each days as [stage, matches] (stage)}
			<section>
				<h2>{stage}</h2>
				<ul>
					{#each matches as match (match.id)}
						<MatchRow {match} timeZone={data.timeZone} />
					{/each}
				</ul>
			</section>
		{/each}
	</div>
{:else}
	<div class="stack">
		<h1>Aucun match pour l'instant</h1>
		<p>Le calendrier apparaîtra ici dès qu'une compétition sera ouverte.</p>
	</div>
{/if}
