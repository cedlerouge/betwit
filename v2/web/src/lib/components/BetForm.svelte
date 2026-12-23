<script lang="ts">
	import { refreshAll } from '$app/navigation';
	import { api } from '#lib/api.ts';
	import GapLine from '#lib/components/GapLine.svelte';
	import { Form } from '#lib/form.svelte.ts';
	import { describe } from '#lib/gap.ts';
	import type { Match } from '#lib/types.ts';

	let { match }: { match: Match } = $props();

	// Valeurs de départ seulement : une actualisation n'écrase pas la saisie.
	// svelte-ignore state_referenced_locally
	const saved = match.my_bet;
	const values = $state({
		home_score: saved?.home_score as number | null | undefined,
		away_score: saved?.away_score as number | null | undefined,
		home_tries: saved?.home_tries ?? 0,
		away_tries: saved?.away_tries ?? 0
	});
	let surprise = $state(saved?.surprise_accepted ?? false);
	let done = $state(false);
	const form = new Form();

	const gap = $derived(
		values.home_score == null || values.away_score == null
			? null
			: values.home_score - values.away_score
	);
	const sides = $derived([
		{ side: 'home' as const, name: match.home.name },
		{ side: 'away' as const, name: match.away.name }
	]);
	const problem = $derived(
		sides
			.map(({ side, name }) => {
				const score = values[`${side}_score`];
				const least = values[`${side}_tries`] * 5;
				return score != null && least > score
					? `${name} : ${values[`${side}_tries`]} essais font au moins ${least} points.`
					: '';
			})
			.filter(Boolean)
			.join(' ')
	);

	function changeTries(side: 'home' | 'away', step: number) {
		values[`${side}_tries`] = Math.max(0, Math.min(40, values[`${side}_tries`] + step));
		done = false;
	}

	async function submit(event: SubmitEvent) {
		event.preventDefault();
		if (problem) return;
		done = await form.run(async () => {
			await api('PUT', `matches/${match.id}/bet/`, { ...values, surprise_accepted: surprise });
			await refreshAll();
		});
	}
</script>

<form class="stack" onsubmit={submit} oninput={() => (done = false)}>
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

	<div class="gap">
		<GapLine home={match.home.name} away={match.away.name} mine={gap} />
		<p class={gap === null ? 'muted' : 'mine'}>
			{gap === null
				? 'Saisissez les deux scores.'
				: `Votre pari : ${describe(gap, match.home.name, match.away.name)}`}
		</p>
	</div>

	{#if match.surprise}
		<fieldset class="stack surprise">
			<legend>Pari surprise</legend>
			<p>{match.surprise.text}</p>
			<label>
				<input type="radio" name="surprise" value={true} bind:group={surprise} />
				Je parie : +{match.surprise.gain} si ça arrive, −{match.surprise.loss} sinon
			</label>
			<label>
				<input type="radio" name="surprise" value={false} bind:group={surprise} />
				Je passe
			</label>
		</fieldset>
	{/if}

	<div class="stack" aria-live="polite">
		{#if problem}<p class="error">{problem}</p>{/if}
		{#if form.error}<p class="error">{form.error}</p>{/if}
		{#each Object.values(form.fields).flat() as message (message)}<p class="error">
				{message}
			</p>{/each}
		{#if done}<p class="mine">Pari enregistré. Modifiable jusqu'au coup d'envoi.</p>{/if}
	</div>
	<button class="button" disabled={form.busy || !!problem}>Enregistrer mon pari</button>
</form>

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
	.gap {
		text-align: center;
	}
	.surprise {
		padding-block: 0.5rem;
	}
	.surprise label {
		display: flex;
		align-items: center;
		gap: 0.75rem;
		min-height: 2.75rem;
	}
</style>
