<script lang="ts">
	import { describeBonuses } from '#lib/bonus.ts';
	import BetForm from '#lib/components/BetForm.svelte';
	import CircleFilter from '#lib/components/CircleFilter.svelte';
	import GapLine from '#lib/components/GapLine.svelte';
	import MatchStats from '#lib/components/MatchStats.svelte';
	import { dayAndTime, number, points } from '#lib/format.ts';
	import type { MatchBet } from '#lib/types.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	const match = $derived(data.match);
	const bet = $derived(match.my_bet);
	const finished = $derived(match.status === 'finished');
	const bonuses = (from: MatchBet) => describeBonuses(from, match.home.name, match.away.name);
</script>

<svelte:head><title>{match.home.name} – {match.away.name}, Betwit</title></svelte:head>

<div class="sections">
	<div class="stack">
		<h1>{match.home.name} – {match.away.name}</h1>
		<p class="muted">{match.stage}, {dayAndTime(match.kickoff, data.timeZone)}</p>
	</div>

	{#if match.is_open}
		{#if !data.me}
			<div class="stack">
				<p>Connectez-vous pour parier sur ce match.</p>
				<div class="row">
					<a class="button" href="/login?next=/matches/{match.id}">Se connecter</a>
					<a href="/register?next=/matches/{match.id}">Créer un compte</a>
				</div>
			</div>
		{:else if data.me.email_verified}
			{#key match.id}<BetForm {match} />{/key}
		{/if}
		{#if data.stats}
			<MatchStats
				stats={data.stats}
				home={match.home.name}
				away={match.away.name}
				timeZone={data.timeZone}
			/>
		{/if}
	{:else if match.status === 'cancelled'}
		<p>Ce match est annulé. Les paris ne rapportent aucun point.</p>
	{:else}
		<section class="stack">
			{#if finished}
				<dl class="result">
					<dt class="visually-hidden">Score</dt>
					<dd class="score">{match.home_score} – {match.away_score}</dd>
					<dt class="visually-hidden">Essais</dt>
					<dd class="muted">{match.home_tries} – {match.away_tries} aux essais</dd>
				</dl>
			{:else}
				<p>
					{Date.parse(match.kickoff) > Date.now()
						? 'Ce match a été reporté après la fermeture des paris. Ils restent fermés.'
						: 'Le match a commencé, les paris sont fermés.'}
				</p>
			{/if}
			{#if finished || bet}
				<GapLine
					home={match.home.name}
					away={match.away.name}
					mine={bet && bet.home_score - bet.away_score}
					result={finished ? match.home_score! - match.away_score! : null}
				/>
			{/if}
			{#if bet}
				<p class="mine">
					Votre pari : {bet.home_score}–{bet.away_score}, essais {bet.home_tries}–{bet.away_tries}{#if bet.points !== null},
						{points(bet.points)}{/if}
				</p>
				{#if bonuses(bet)}<p class="mine">Vos bonus : {bonuses(bet)}</p>{/if}
			{:else if data.me}
				<p class="muted">Vous n'avez pas parié sur ce match.</p>
			{/if}
			{#if data.me?.can_enter_results}
				<a href="/results/{match.id}">
					{finished ? 'Corriger le résultat' : 'Saisir le résultat'}
				</a>
			{/if}
		</section>

		{#if match.surprise}
			<section class="stack">
				<h2>Pari surprise</h2>
				<p>
					{match.surprise.text}
					{#if match.surprise.happened !== null}
						<strong>{match.surprise.happened ? 'Réalisé.' : 'Non réalisé.'}</strong>
					{/if}
				</p>
				{#if bet}
					<p class="mine">{bet.surprise_accepted ? 'Vous avez parié.' : 'Vous avez passé.'}</p>
				{/if}
			</section>
		{/if}

		{#if match.odds}
			<section class="stack">
				<h2>Cotes</h2>
				<dl class="odds">
					<div>
						<dt>{match.home.name}</dt>
						<dd class="score">{number(match.odds.home)}</dd>
					</div>
					<div>
						<dt>Nul</dt>
						<dd class="score">{number(match.odds.draw)}</dd>
					</div>
					<div>
						<dt>{match.away.name}</dt>
						<dd class="score">{number(match.odds.away)}</dd>
					</div>
				</dl>
				<p class="muted">La bonne issue rapporte deux fois sa cote.</p>
			</section>
		{/if}

		{#if data.bets}
			<section class="stack">
				<h2>Paris des joueurs</h2>
				<CircleFilter circles={data.circles} selected={data.circle} />
				{#if data.bets.results.length}
					<div class="table-wrap">
						<table>
							<thead>
								<tr>
									<th class="text" scope="col">Joueur</th>
									<th scope="col">Score</th>
									<th scope="col">Essais</th>
									<th scope="col">Points</th>
								</tr>
							</thead>
							<tbody>
								{#each data.bets.results as row (row.username)}
									<tr class={{ me: row.username === data.me?.username }}>
										<th class="text" scope="row">
											{row.username}
											{#if bonuses(row)}<small class="bonuses">{bonuses(row)}</small>{/if}
										</th>
										<td>{row.home_score}–{row.away_score}</td>
										<td>{row.home_tries}–{row.away_tries}</td>
										<td>{row.points === null ? '' : number(row.points)}</td>
									</tr>
								{/each}
							</tbody>
						</table>
					</div>
					{#if data.bets.next}
						<p class="muted">
							{data.bets.results.length} paris affichés sur {data.bets.count}. Choisissez une équipe
							pour retrouver vos amis.
						</p>
					{/if}
				{:else}
					<p>Personne n'a parié sur ce match.</p>
				{/if}
			</section>
		{/if}
	{/if}
</div>

<style>
	.result {
		text-align: center;
	}
	.result .score {
		font-size: 4rem;
	}
	.bonuses {
		display: block;
		font-weight: 400;
	}
	.odds {
		display: grid;
		grid-template-columns: repeat(3, 1fr);
		gap: 1rem;
		text-align: center;
	}
	.odds .score {
		margin-top: 0.375rem;
		font-size: 1.75rem;
	}
</style>
