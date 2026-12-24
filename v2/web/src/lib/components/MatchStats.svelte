<script lang="ts">
	import { monthAndYear, number } from '#lib/format.ts';
	import type { MatchStats, PastMatch } from '#lib/types.ts';

	let {
		stats,
		home,
		away,
		timeZone
	}: { stats: MatchStats; home: string; away: string; timeZone: string } = $props();

	const meetings = $derived(stats.meetings);
	const averages = $derived([
		['Points marqués', stats.home.scored, stats.away.scored],
		['Points encaissés', stats.home.conceded, stats.away.conceded],
		['Essais marqués', stats.home.tries, stats.away.tries]
	] as const);
	const teams = $derived([
		{ name: home, matches: stats.home.matches },
		{ name: away, matches: stats.away.matches }
	]);

	function outcome(match: PastMatch, team: string) {
		const gap = match.home_score - match.away_score;
		if (gap === 0) return 'Nul';
		return gap > 0 === (match.home === team) ? 'Victoire' : 'Défaite';
	}
	const wins = (count: number) => `${count} ${count < 2 ? 'victoire' : 'victoires'}`;
</script>

{#snippet results(matches: PastMatch[], caption: string, team?: string)}
	<table>
		<caption class="visually-hidden">{caption}</caption>
		<thead class="visually-hidden">
			<tr>
				<th scope="col">Date</th>
				<th scope="col">Match</th>
				{#if team}<th scope="col">Résultat</th>{/if}
			</tr>
		</thead>
		<tbody>
			{#each matches as match (match.id)}
				<tr>
					<td class="text muted date">{monthAndYear(match.kickoff, timeZone)}</td>
					<td class="text">
						{match.home}
						<strong>{match.home_score}–{match.away_score}</strong>
						{match.away}
					</td>
					{#if team}<td>{outcome(match, team)}</td>{/if}
				</tr>
			{/each}
		</tbody>
	</table>
{/snippet}

<details class="card">
	<summary>Statistiques pour vous aider</summary>
	<div class="sections">
		<section class="stack">
			<h2>Face à face</h2>
			{#if meetings.matches.length}
				<p>
					Depuis {meetings.since} : {home}, {wins(meetings.home_wins)} ; {away},
					{wins(meetings.away_wins)}{#if meetings.draws}
						; {meetings.draws} {meetings.draws < 2 ? 'nul' : 'nuls'}{/if}.
				</p>
				{@render results(meetings.matches, 'Dernières confrontations')}
			{:else}
				<p>Aucune rencontre enregistrée entre ces deux équipes.</p>
			{/if}
		</section>

		<section class="stack">
			<h2>Moyennes par match</h2>
			<p class="muted">Sur les 5 derniers matchs de chaque équipe, au plus.</p>
			<table>
				<thead>
					<tr>
						<td></td>
						<th scope="col">{home}</th>
						<th scope="col">{away}</th>
					</tr>
				</thead>
				<tbody>
					{#each averages as [label, first, second] (label)}
						<tr>
							<th class="text" scope="row">{label}</th>
							<td>{first === null ? '–' : number(first)}</td>
							<td>{second === null ? '–' : number(second)}</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</section>

		{#each teams as team (team.name)}
			{#if team.matches.length}
				<section class="stack">
					<h2>Derniers matchs, {team.name}</h2>
					{@render results(team.matches, `Derniers matchs, ${team.name}`, team.name)}
				</section>
			{/if}
		{/each}

		<p class="muted">
			Matchs du 6 nations seulement : tests d'automne et coupe du monde ne sont pas comptés.
			Résultats jusqu'en 2026 :
			<a href="https://en.wikipedia.org/wiki/Six_Nations_Championship">Wikipédia</a>,
			<a href="https://creativecommons.org/licenses/by-sa/4.0/deed.fr">CC BY-SA 4.0</a>.
		</p>
	</div>
</details>

<style>
	summary {
		padding-block: 0.25rem;
		color: var(--primary);
		font-weight: 600;
		cursor: pointer;
	}
	.sections {
		padding-top: 1rem;
	}
	.date {
		width: 6.5rem;
		white-space: nowrap;
	}
	strong {
		white-space: nowrap;
	}
</style>
