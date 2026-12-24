<script lang="ts">
	import { describe, MAX_GAP, position, scoringZone } from '#lib/gap.ts';

	interface Props {
		home: string;
		away: string;
		/** Écart pronostiqué, vu du domicile. */
		mine?: number | null;
		/** Écart réel. */
		result?: number | null;
	}
	let { home, away, mine = null, result = null }: Props = $props();

	const label = $derived(
		[
			mine !== null && `Votre pari : ${describe(mine, home, away)}`,
			result !== null && `Résultat : ${describe(result, home, away)}`
		]
			.filter(Boolean)
			.join('. ')
	);
	const zone = $derived(mine === null ? null : scoringZone(mine));
	const ticks = [-20, -10, 10, 20].filter((tick) => Math.abs(tick) < MAX_GAP);
</script>

<div
	class="field"
	role={label ? 'img' : undefined}
	aria-label={label || undefined}
	aria-hidden={!label}
>
	{#each ticks as tick (tick)}<i class="tick" style:left="{position(tick)}%"></i>{/each}
	<i class="halfway"></i>
	{#if zone}
		<i
			class="zone"
			style:left="{position(zone.to)}%"
			style:width="{position(zone.from) - position(zone.to)}%"
		></i>
	{/if}
	{#if result !== null}<i class="result" style:left="{position(result)}%"></i>{/if}
	{#if mine !== null}<i class="ball" style:left="{position(mine)}%"></i>{/if}
</div>

<style>
	.field {
		position: relative;
		height: 1.75rem;
		margin-inline: 0.7rem;
	}
	.field::before {
		content: '';
		position: absolute;
		inset: 50% -0.7rem auto;
		border-top: 2px solid var(--line);
	}
	i {
		position: absolute;
		top: 50%;
		translate: -50% -50%;
	}
	.tick {
		height: 0.5rem;
		border-left: 2px solid var(--line);
	}
	.halfway {
		left: 50%;
		height: 1.25rem;
		border-left: 2px solid var(--muted);
	}
	.zone {
		height: 0.625rem;
		min-width: 0.625rem;
		translate: 0 -50%;
		background: color-mix(in srgb, var(--mine) 38%, var(--bg));
	}
	.result {
		height: 1.75rem;
		border-left: 4px solid var(--ink);
	}
	.ball {
		width: 1.4rem;
		height: 0.9rem;
		background: var(--mine);
		border: 2px solid var(--bg);
		border-radius: 50%;
	}
	.ball,
	.zone {
		transition:
			left 180ms ease-out,
			width 180ms ease-out;
	}
	@media (prefers-reduced-motion: reduce) {
		.ball,
		.zone {
			transition: none;
		}
	}
</style>
