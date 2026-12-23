<script lang="ts">
	import CircleFilter from '#lib/components/CircleFilter.svelte';
	import { number, points } from '#lib/format.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	const mine = $derived(data.board?.me);
	const link = (page: number) =>
		`?page=${page}${data.circle ? `&circle=${encodeURIComponent(data.circle)}` : ''}`;
</script>

<svelte:head><title>Joueurs, Betwit</title></svelte:head>

<div class="stack">
	<h1>Classement des joueurs</h1>
	<CircleFilter circles={data.circles} selected={data.circle} />
	{#if data.board?.results.length}
		{#if mine}
			<p class="mine">
				Vous êtes {mine.rank === 1 ? '1er' : `${mine.rank}e`} sur {data.board.count}, avec
				{points(mine.points)}.
			</p>
		{/if}
		<div class="table-wrap">
			<table>
				<thead>
					<tr>
						<th scope="col"><span class="visually-hidden">Rang</span></th>
						<th class="text" scope="col">Joueur</th>
						<th scope="col">Issues</th>
						<th scope="col">Écarts</th>
						<th scope="col">Points</th>
					</tr>
				</thead>
				<tbody>
					{#each data.board.results as row (row.username)}
						<tr class={{ me: row.username === data.me?.username }}>
							<td class="score">{row.rank}</td>
							<th class="text" scope="row">{row.username}</th>
							<td>{row.correct_outcomes}</td>
							<td>{row.exact_gaps}</td>
							<td><strong>{number(row.points)}</strong></td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
		<div class="row">
			{#if data.pageNumber > 1}<a href={link(data.pageNumber - 1)}>Joueurs précédents</a>{/if}
			{#if data.board.next}<a href={link(data.pageNumber + 1)}>Joueurs suivants</a>{/if}
		</div>
		<p class="muted">
			À égalité de points, le nombre de bonnes issues départage, puis celui d'écarts exacts.
			<a href="/rules">Toutes les règles</a>
		</p>
	{:else}
		<p>Le classement apparaîtra après le premier résultat. <a href="/">Pariez en attendant</a></p>
	{/if}
</div>

<style>
	td.score {
		width: 2.5rem;
		font-size: 1.25rem;
		text-align: left;
	}
</style>
