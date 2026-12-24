<script lang="ts">
	import { goto } from '$app/navigation';
	import { api } from '#lib/api.ts';
	import ScoreInputs from '#lib/components/ScoreInputs.svelte';
	import { Form } from '#lib/form.svelte.ts';
	import { describe } from '#lib/gap.ts';
	import { dayAndTime } from '#lib/format.ts';
	import { draft, gapOf, impossible } from '#lib/score.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	const match = $derived(data.match);
	const correcting = $derived(match.status === 'finished');
	// Valeurs de départ seulement.
	// svelte-ignore state_referenced_locally
	let values = $state(draft(data.match));
	// svelte-ignore state_referenced_locally
	let happened = $state(data.match.surprise?.happened ?? null);
	const form = new Form();

	const gap = $derived(gapOf(values));
	const problem = $derived(impossible(values, match.home.name, match.away.name));

	async function submit(event: SubmitEvent) {
		event.preventDefault();
		if (problem) return;
		await form.run(async () => {
			await api('PUT', `matches/${match.id}/result/`, { ...values, surprise_happened: happened });
			// La page du match montre aussitôt le résultat et les points calculés.
			await goto(`/matches/${match.id}`, { refreshAll: true, replace: true });
		});
	}
</script>

<svelte:head><title>Résultat {match.home.name} – {match.away.name}, Betwit</title></svelte:head>

<form class="stack" onsubmit={submit}>
	<h1>{correcting ? 'Corriger le résultat' : 'Saisir le résultat'}</h1>
	<p class="muted">
		{match.home.name} – {match.away.name}, {dayAndTime(match.kickoff, data.timeZone)}
	</p>
	<ScoreInputs bind:values home={match.home.name} away={match.away.name} />
	<p class="muted">
		Résultat : {gap === null
			? 'saisissez les deux scores'
			: describe(gap, match.home.name, match.away.name)}.
	</p>

	{#if match.surprise}
		<fieldset class="stack">
			<legend>Pari surprise : {match.surprise.text}</legend>
			<label>
				<input type="radio" name="happened" value={true} bind:group={happened} required />
				Réalisé
			</label>
			<label>
				<input type="radio" name="happened" value={false} bind:group={happened} />
				Non réalisé
			</label>
		</fieldset>
	{/if}

	<p>À saisir une fois le match terminé : les points des joueurs sont calculés aussitôt.</p>
	<div aria-live="polite">
		{#if problem}<p class="error">{problem}</p>{/if}
		{#if form.error}<p class="error">{form.error}</p>{/if}
		{#each Object.values(form.fields).flat() as message (message)}
			<p class="error">{message}</p>
		{/each}
	</div>
	<button class="button" disabled={form.busy || !!problem}>Enregistrer le résultat</button>
	<a href="/results">Tous les résultats</a>
</form>

<style>
	label {
		display: flex;
		align-items: center;
		gap: 0.75rem;
		min-height: 2.75rem;
	}
	legend {
		margin-bottom: 0.5rem;
		padding: 0;
		font-weight: 650;
	}
</style>
