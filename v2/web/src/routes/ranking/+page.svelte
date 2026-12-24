<script lang="ts">
	import RankingForm from '#lib/components/RankingForm.svelte';
	import { dayAndTime, points } from '#lib/format.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	const names = $derived(new Map(data.nations.map((nation) => [nation.id, nation.name])));
	const list = (ids: number[]) => ids.map((id) => names.get(id)).join(', ');
</script>

<svelte:head><title>Tournoi, Betwit</title></svelte:head>

<div class="sections">
	<section class="stack">
		<h1>Classement final</h1>
		{#if data.open && data.competition?.ranking_deadline}
			<p>
				Pronostiquez l'ordre d'arrivée avant le
				{dayAndTime(data.competition.ranking_deadline, data.timeZone)}.
			</p>
			{#if !data.me}
				<div class="row">
					<a class="button" href="/login?next=/ranking">Se connecter pour parier</a>
				</div>
			{:else if data.me.email_verified}
				<RankingForm competition={data.competition.id} nations={data.nations} bet={data.bet} />
			{/if}
		{:else if data.bet}
			<p>Les paris sont fermés. Votre pronostic :</p>
			<ol class="mine">
				{#each data.bet.nations as id, index (id)}<li>{index + 1}. {names.get(id)}</li>{/each}
			</ol>
			{#if data.bet.grand_slam}
				<p>Avec un grand chelem pour {names.get(data.bet.nations[0])}.</p>
			{/if}
			{#if data.bet.lost_every_match}
				<p>Avec 5 défaites pour {names.get(data.bet.nations.at(-1)!)}.</p>
			{/if}
			<p class={data.bet.points === null ? 'muted' : 'mine'}>
				{data.bet.points === null
					? 'Les points seront comptés après le dernier match.'
					: points(data.bet.points)}
			</p>
		{:else}
			<p>Les paris sur le classement final sont fermés.</p>
		{/if}
	</section>

	{#if data.standings.length}
		<section class="stack">
			<h2>Classement des nations</h2>
			<div class="table-wrap">
				<table>
					<thead>
						<tr>
							<th class="text" scope="col">Nation</th>
							<th scope="col"><abbr title="Joués">J</abbr></th>
							<th scope="col"><abbr title="Gagnés">G</abbr></th>
							<th scope="col"><abbr title="Nuls">N</abbr></th>
							<th scope="col"><abbr title="Perdus">P</abbr></th>
							<th scope="col"><abbr title="Différence de points">Diff.</abbr></th>
							<th scope="col">Points</th>
						</tr>
					</thead>
					<tbody>
						{#each data.standings as row (row.nation.id)}
							<tr>
								<th class="text" scope="row">{row.nation.name}</th>
								<td>{row.played}</td>
								<td>{row.won}</td>
								<td>{row.drawn}</td>
								<td>{row.lost}</td>
								<td>{row.difference}</td>
								<td><strong>{row.points}</strong></td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
		</section>
	{/if}

	{#if data.bets?.results.length}
		<section class="stack">
			<h2>Pronostics des joueurs</h2>
			<dl class="stack">
				{#each data.bets.results as row (row.username)}
					<div>
						<dt class={{ mine: row.username === data.me?.username }}>{row.username}</dt>
						<dd class="muted">
							{list(row.nations)}{row.points === null ? '' : `. ${points(row.points)}`}
						</dd>
					</div>
				{/each}
			</dl>
		</section>
	{/if}
</div>

<style>
	ol {
		font-size: 1.125rem;
		line-height: 1.8;
	}
	abbr {
		text-decoration: none;
	}
	dt {
		font-weight: 650;
	}
</style>
