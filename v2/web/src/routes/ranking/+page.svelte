<script lang="ts">
	import Badge from '#lib/components/Badge.svelte';
	import RankingForm from '#lib/components/RankingForm.svelte';
	import { dayAndTime, points } from '#lib/format.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	const names = $derived(new Map(data.nations.map((nation) => [nation.id, nation.name])));
	const nation = (id: number) => data.nations.find((nation) => nation.id === id)!;
</script>

<svelte:head><title>Tournoi, Betwit</title></svelte:head>

{#snippet podium(ids: number[])}
	<ol class="podium">
		{#each ids as id, index (id)}
			<li>
				<span class="score">{index + 1}</span><Badge
					nation={nation(id)}
					size="1.25rem"
				/>{names.get(id)}
			</li>
		{/each}
	</ol>
{/snippet}

<div class="band">
	<div class="stack">
		<h1>Classement final</h1>
		{#if data.open && data.competition?.ranking_deadline}
			<p>
				Pronostiquez l'ordre d'arrivée avant le
				{dayAndTime(data.competition.ranking_deadline, data.timeZone)}.
			</p>
		{:else if data.bet}
			<p>Les paris sont fermés. Votre pronostic :</p>
			<div class="mine">{@render podium(data.bet.nations)}</div>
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
	</div>
</div>

<div class="sections">
	{#if data.open && data.competition}
		{#if !data.me}
			<div class="row">
				<a class="button" href="/login?next=/ranking">Se connecter pour parier</a>
			</div>
		{:else if data.me.email_verified}
			<RankingForm competition={data.competition.id} nations={data.nations} bet={data.bet} />
		{/if}
	{/if}

	{#if data.standings.length}
		<section class="stack">
			<h2>Classement des nations</h2>
			<div class="card table-wrap">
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
								<th class="text" scope="row">
									<span class="nation">
										<Badge nation={row.nation} size="1.375rem" />{row.nation.name}
									</span>
								</th>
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
			<dl class="bets">
				{#each data.bets.results as row (row.username)}
					<div class="card">
						<dt class={{ mine: row.username === data.me?.username }}>
							{row.username}
							{#if row.points !== null}<span>{points(row.points)}</span>{/if}
						</dt>
						<dd>{@render podium(row.nations)}</dd>
					</div>
				{/each}
			</dl>
		</section>
	{/if}
</div>

<style>
	.podium {
		display: grid;
		grid-template-columns: repeat(2, minmax(0, 1fr));
		grid-template-rows: repeat(3, auto);
		grid-auto-flow: column;
		gap: 0.375rem 1rem;
	}
	.podium li {
		display: flex;
		align-items: center;
		gap: 0.5rem;
	}
	.podium .score {
		width: 0.75rem;
		font-size: 1.125rem;
	}
	.band .podium {
		gap: 0.625rem 1rem;
		font-size: 1.125rem;
	}
	.nation {
		display: flex;
		align-items: center;
		gap: 0.625rem;
		font-weight: 600;
	}
	.table-wrap {
		padding: 0.5rem;
	}
	.bets {
		display: grid;
		gap: 0.75rem;
	}
	.bets .card {
		display: grid;
		gap: 0.625rem;
		padding: 0.875rem 1rem;
	}
	abbr {
		text-decoration: none;
	}
	dt {
		display: flex;
		justify-content: space-between;
		font-weight: 650;
	}
</style>
