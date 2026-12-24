<script lang="ts">
	import BetPoints from '#lib/components/BetPoints.svelte';
	import CircleFilter from '#lib/components/CircleFilter.svelte';
	import ProgressChart from '#lib/components/ProgressChart.svelte';
	import { number, points } from '#lib/format.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	const mine = $derived(data.board?.me);
	const progress = $derived(data.progress?.matches.length ? data.progress : null);
	const player = $derived(progress?.players.find((p) => p.username === data.me?.username));
	const others = $derived(progress?.players.filter((p) => p !== player) ?? []);
	// Par défaut, le mieux classé des autres. Un choix absent du groupe affiché est ignoré.
	let chosen = $state('');
	const rival = $derived(others.find((p) => p.username === chosen) ?? others[0]);
	const link = (page: number) =>
		`?page=${page}${data.circle ? `&circle=${encodeURIComponent(data.circle)}` : ''}`;
</script>

<svelte:head><title>Joueurs, Betwit</title></svelte:head>

<div class="band">
	<div class="stack wide">
		<h1>Classement des joueurs</h1>
		{#if mine && data.board}
			<p class="mine rank">
				Vous êtes {mine.rank === 1 ? '1er' : `${mine.rank}e`} sur {data.board.count}, avec
				{points(mine.points)}.
			</p>
		{/if}
		<CircleFilter circles={data.circles} selected={data.circle} />
	</div>
</div>

{#if data.board?.results.length}
	<div class={['wide', 'board', { full: !progress }]}>
		{#if progress && data.me}
			<section class="card stack">
				<h2>Évolution des points</h2>
				{#key data.circle}
					<ProgressChart
						{progress}
						me={data.me.username}
						rival={rival?.username}
						onchoose={(username) => (chosen = username)}
					/>
				{/key}
				{#if data.board.count > progress.players.length}
					<p class="muted">Les premiers du classement et vous.</p>
				{/if}
			</section>
		{/if}
		<section class="card stack">
			<h2>Classement</h2>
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
		</section>
		{#if progress && player}
			<section class="card stack points">
				<h2>Mes points, pari par pari</h2>
				<BetPoints {progress} {player} {rival} />
				<p class="muted">Touchez un match pour voir le détail de vos points.</p>
			</section>
		{/if}
	</div>
{:else}
	<div class="stack">
		<p>
			Après le premier résultat, vous verrez ici le classement, la courbe de vos points, votre
			comparaison avec les autres joueurs et vos points pari par pari.
		</p>
		<p><a href="/">Pariez en attendant</a></p>
	</div>
{/if}

<style>
	.rank {
		font-size: 1.375rem;
	}
	.board {
		display: grid;
		grid-template-columns: minmax(0, 1fr);
		gap: 1.25rem;
	}
	.board > * {
		align-content: start;
	}
	td.score {
		width: 2.5rem;
		font-size: 1.25rem;
		text-align: left;
	}
	@media (min-width: 60rem) {
		.board:not(.full) {
			grid-template-columns: minmax(0, 6fr) minmax(0, 5fr);
		}
		.points {
			grid-column: 1 / -1;
		}
	}
</style>
