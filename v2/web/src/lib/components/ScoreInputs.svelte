<script lang="ts">
	import type { ScoreDraft } from '#lib/score.ts';

	let {
		values = $bindable(),
		home,
		away,
		onchange
	}: { values: ScoreDraft; home: string; away: string; onchange?: () => void } = $props();

	const sides = $derived([
		{ side: 'home' as const, name: home },
		{ side: 'away' as const, name: away }
	]);

	function changeTries(side: 'home' | 'away', step: number) {
		values[`${side}_tries`] = Math.max(0, Math.min(40, values[`${side}_tries`] + step));
		onchange?.();
	}
</script>

<div class="sides">
	{#each sides as { side, name } (side)}
		<fieldset>
			<legend>{name}</legend>
			<label for="{side}-score">Score</label>
			<input
				id="{side}-score"
				class="score"
				type="number"
				inputmode="numeric"
				min="0"
				max="200"
				required
				bind:value={values[`${side}_score`]}
			/>
			<span id="{side}-tries">Essais</span>
			<div class="tries" role="group" aria-labelledby="{side}-tries">
				<button
					type="button"
					aria-label="Retirer un essai, {name}"
					disabled={values[`${side}_tries`] === 0}
					onclick={() => changeTries(side, -1)}
				>
					−
				</button>
				<output class="score">{values[`${side}_tries`]}</output>
				<button
					type="button"
					aria-label="Ajouter un essai, {name}"
					onclick={() => changeTries(side, 1)}
				>
					+
				</button>
			</div>
		</fieldset>
	{/each}
</div>

<style>
	.sides {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: 1.25rem;
	}
	fieldset {
		min-width: 0;
	}
	.sides fieldset {
		display: grid;
		gap: 0.375rem;
	}
	legend {
		margin-bottom: 0.5rem;
		padding: 0;
		font-size: 1.2rem;
		font-weight: 650;
	}
	input.score {
		width: 100%;
		height: 5rem;
		padding: 0;
		font-size: 3.25rem;
		text-align: center;
		appearance: textfield;
	}
	input.score::-webkit-inner-spin-button {
		appearance: none;
	}
	.tries {
		display: grid;
		grid-template-columns: 3rem 1fr 3rem;
		align-items: center;
		text-align: center;
	}
	.tries .score {
		font-size: 1.75rem;
	}
	.tries button {
		height: 3rem;
		background: none;
		border: 1px solid var(--muted);
		border-radius: 0.375rem;
		font-size: 1.375rem;
		cursor: pointer;
	}
	.tries button:disabled {
		opacity: 0.4;
		cursor: default;
	}
</style>
