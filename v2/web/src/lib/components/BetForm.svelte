<script lang="ts">
	import { refreshAll } from '$app/navigation';
	import { api } from '#lib/api.ts';
	import { BONUSES } from '#lib/bonus.ts';
	import GapLine from '#lib/components/GapLine.svelte';
	import ScoreInputs from '#lib/components/ScoreInputs.svelte';
	import { Form } from '#lib/form.svelte.ts';
	import { describe } from '#lib/gap.ts';
	import { draft, gapOf, impossible } from '#lib/score.ts';
	import type { Match } from '#lib/types.ts';

	let { match }: { match: Match } = $props();

	// Valeurs de départ seulement : une actualisation n'écrase pas la saisie.
	// svelte-ignore state_referenced_locally
	const saved = match.my_bet;
	let values = $state(draft(saved));
	let surprise = $state(saved?.surprise_accepted ?? false);
	let bonuses = $state({ home: saved?.home_bonus ?? '', away: saved?.away_bonus ?? '' });
	let done = $state(false);
	const form = new Form();

	const gap = $derived(gapOf(values));
	const problem = $derived(impossible(values, match.home.name, match.away.name));

	async function submit(event: SubmitEvent) {
		event.preventDefault();
		if (problem) return;
		done = await form.run(async () => {
			await api('PUT', `matches/${match.id}/bet/`, {
				...values,
				home_bonus: bonuses.home,
				away_bonus: bonuses.away,
				surprise_accepted: surprise
			});
			await refreshAll();
		});
	}
</script>

<form class="stack" onsubmit={submit} oninput={() => (done = false)}>
	<div class="card stack">
		<ScoreInputs
			bind:values
			home={match.home.name}
			away={match.away.name}
			onchange={() => (done = false)}
		/>

		<div class="gap">
			<GapLine home={match.home.name} away={match.away.name} mine={gap} />
			<p class={gap === null ? 'muted' : 'mine'}>
				{gap === null
					? 'Saisissez les deux scores.'
					: `Votre pari : ${describe(gap, match.home.name, match.away.name)}`}
			</p>
		</div>
	</div>

	<fieldset class="card stack">
		<legend>Bonus</legend>
		<p class="muted">
			Facultatif, et sans lien avec votre score. Offensif, au moins 4 essais : +2 si ça arrive, −2
			sinon. Défensif, défaite de 7 points ou moins : +4 si ça arrive, −1 sinon.
		</p>
		<div class="bonuses">
			{#each ['home', 'away'] as const as side (side)}
				<label>
					{match[side].name}
					<select bind:value={bonuses[side]}>
						{#each BONUSES as { value, label } (value)}<option {value}>{label}</option>{/each}
					</select>
				</label>
			{/each}
		</div>
	</fieldset>

	{#if match.surprise}
		<fieldset class="card stack surprise">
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
	/* Dans la carte plutôt qu'à cheval sur sa bordure. */
	legend {
		float: left;
		width: 100%;
		padding: 0;
		font-size: 1.2rem;
		font-weight: 650;
	}
	.bonuses {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: 1.25rem;
	}
	.bonuses label {
		display: grid;
		gap: 0.375rem;
		min-width: 0;
	}
	.bonuses select {
		width: 100%;
	}
	.gap {
		text-align: center;
		font-size: 1.0625rem;
	}
	.surprise label {
		display: flex;
		align-items: center;
		gap: 0.75rem;
		min-height: 2.75rem;
	}
</style>
