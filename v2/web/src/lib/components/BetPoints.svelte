<script lang="ts">
	import Badge from '#lib/components/Badge.svelte';
	import { number } from '#lib/format.ts';
	import type { Progress, ProgressPlayer } from '#lib/types.ts';

	let { progress, player }: { progress: Progress; player: ProgressPlayer } = $props();

	const rows = $derived(
		progress.matches.map((match, index) => ({ ...match, mine: player.points[index] })).toReversed()
	);
	const best = $derived(Math.max(1, ...rows.flatMap((row) => [row.mine ?? 0, row.average ?? 0])));
	const share = $derived((value: number) => `${(Math.max(0, value) / best) * 100}%`);
</script>

<table>
	<caption class="visually-hidden">Mes points, match par match</caption>
	<thead>
		<tr>
			<th class="text" scope="col">Match</th>
			<th scope="col">Moi</th>
			<th scope="col">Moyenne</th>
		</tr>
	</thead>
	<tbody>
		{#if player.ranking !== null}
			<tr>
				<th class="text" scope="row"><a href="/ranking">Classement final</a></th>
				<td class="mine">{number(player.ranking)}</td>
				<td></td>
			</tr>
		{/if}
		{#each rows as row (row.id)}
			<tr>
				<th class="text" scope="row">
					<a href="/matches/{row.id}">
						<Badge nation={row.home} size="1.125rem" />
						<span>{row.home.name} {row.home_score}–{row.away_score} {row.away.name}</span>
						<Badge nation={row.away} size="1.125rem" />
					</a>
					<span class="bars" aria-hidden="true">
						<i style:width={share(row.mine ?? 0)}></i>
						<i class="average" style:width={share(row.average ?? 0)}></i>
					</span>
				</th>
				<td class="mine">{row.mine === null ? 'Pas de pari' : number(row.mine)}</td>
				<td class="muted">{row.average === null ? '–' : number(row.average)}</td>
			</tr>
		{/each}
	</tbody>
</table>

<style>
	a {
		display: flex;
		align-items: center;
		gap: 0.375rem;
		padding-block: 0.25rem;
		color: inherit;
		font-weight: 600;
		line-height: 1.25;
		text-decoration: none;
	}
	a:hover {
		text-decoration: underline;
	}
	.bars {
		display: grid;
		gap: 2px;
		margin-top: 0.25rem;
	}
	i {
		height: 0.5rem;
		background: var(--mine);
		border-radius: 0 4px 4px 0;
	}
	i.average {
		height: 0.25rem;
		background: var(--muted);
		opacity: 0.55;
	}
	td {
		width: 1%;
		vertical-align: top;
		padding-top: 0.8rem;
	}
	@media (max-width: 40rem) {
		a > :global(svg) {
			display: none;
		}
	}
	td.mine {
		min-width: 4rem;
	}
</style>
