<script lang="ts">
	import Badge from '#lib/components/Badge.svelte';
	import { number } from '#lib/format.ts';
	import type { Progress, ProgressPlayer } from '#lib/types.ts';

	let {
		progress,
		player,
		rival
	}: { progress: Progress; player: ProgressPlayer; rival?: ProgressPlayer } = $props();

	const rows = $derived(
		progress.matches
			.map((match, index) => ({
				...match,
				mine: player.points[index],
				theirs: rival?.points[index] ?? null
			}))
			.toReversed()
	);
	const best = $derived(
		Math.max(1, ...rows.flatMap((row) => [row.mine ?? 0, row.theirs ?? 0, row.average ?? 0]))
	);
	const share = $derived((value: number) => `${(Math.max(0, value) / best) * 100}%`);
</script>

{#snippet cell(value: number | null)}
	{#if value === null}
		<span aria-hidden="true">–</span><span class="visually-hidden">Pas de pari</span>
	{:else}{number(value)}{/if}
{/snippet}

<table>
	<caption class="visually-hidden">Mes points, match par match</caption>
	<thead>
		<tr>
			<th class="text" scope="col">Match</th>
			<th scope="col">Moi</th>
			{#if rival}<th class="rival" scope="col">{rival.username}</th>{/if}
			<th scope="col">Moyenne</th>
		</tr>
	</thead>
	<tbody>
		{#if player.ranking !== null}
			<tr>
				<th class="text" scope="row"><a href="/ranking">Classement final</a></th>
				<td class="mine">{number(player.ranking)}</td>
				{#if rival}<td>{@render cell(rival.ranking)}</td>{/if}
				<td></td>
			</tr>
		{/if}
		{#each rows as row (row.id)}
			<tr>
				<th class="text" scope="row">
					<a href="/matches/{row.id}">
						<Badge nation={row.home} size="1.125rem" />
						<span>
							{row.home.name} <span class="score-line">{row.home_score}–{row.away_score}</span>
							{row.away.name}
						</span>
						<Badge nation={row.away} size="1.125rem" />
					</a>
					<span class="bars" aria-hidden="true">
						<i style:width={share(row.mine ?? 0)}></i>
						{#if rival}<i class="theirs" style:width={share(row.theirs ?? 0)}></i>{/if}
						<i class="average" style:width={share(row.average ?? 0)}></i>
					</span>
				</th>
				<td class="mine">{@render cell(row.mine)}</td>
				{#if rival}<td>{@render cell(row.theirs)}</td>{/if}
				<td class="muted">{@render cell(row.average)}</td>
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
	.score-line {
		white-space: nowrap;
	}
	i.theirs {
		height: 0.25rem;
		background: var(--rival);
	}
	.rival {
		max-width: 5.5rem;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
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
</style>
