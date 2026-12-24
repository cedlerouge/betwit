<script lang="ts">
	import { goto, refreshAll } from '$app/navigation';
	import { api } from '#lib/api.ts';
	import Field from '#lib/components/Field.svelte';
	import { Form } from '#lib/form.svelte.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	// Valeur de départ seulement.
	// svelte-ignore state_referenced_locally
	let timezone = $state(data.me.timezone);
	let password = $state('');
	let saved = $state(false);
	const settings = new Form();
	const removal = new Form();
	const session = new Form();
	// svelte-ignore state_referenced_locally
	const zones = [...new Set([data.me.timezone, ...Intl.supportedValuesOf('timeZone')])].sort();

	async function saveZone() {
		saved = await settings.run(async () => {
			await api('PATCH', 'me/', { timezone });
			await refreshAll();
		});
	}

	const logout = () =>
		session.run(async () => {
			await api('POST', 'auth/logout/');
			await goto('/', { refreshAll: true });
		});

	async function remove(event: SubmitEvent) {
		event.preventDefault();
		await removal.run(async () => {
			await api('POST', 'me/delete/', { password });
			await goto('/', { refreshAll: true });
		});
	}
</script>

<svelte:head><title>Mon compte, Betwit</title></svelte:head>

<div class="sections">
	<section class="stack">
		<h1>{data.me.username}</h1>
		<p class="muted">{data.me.email}</p>
		<div class="row">
			<button type="button" class="button quiet" onclick={logout} disabled={session.busy}>
				Se déconnecter
			</button>
			<a href="/rules">Règles du jeu</a>
			{#if data.me.can_enter_results}<a href="/results">Saisir un résultat</a>{/if}
		</div>
		{#if session.error}<p class="error" role="alert">{session.error}</p>{/if}
	</section>

	<section class="stack">
		<h2><label for="timezone">Fuseau horaire</label></h2>
		<p>Les heures des matchs s'affichent dans ce fuseau.</p>
		<select id="timezone" bind:value={timezone} onchange={saveZone}>
			{#each zones as zone (zone)}<option value={zone}>{zone.replaceAll('_', ' ')}</option>{/each}
		</select>
		<div aria-live="polite">
			{#if saved}<p>Fuseau horaire enregistré.</p>{/if}
			{#if settings.error || settings.fields.timezone}
				<p class="error">{settings.error || settings.fields.timezone.join(' ')}</p>
			{/if}
		</div>
	</section>

	<details>
		<summary>Supprimer mon compte</summary>
		<form class="stack" onsubmit={remove}>
			<p>
				Votre compte et vos paris seront effacés définitivement. Vos équipes passeront à leur plus
				ancien membre.
			</p>
			<Field
				label="Mot de passe"
				type="password"
				bind:value={password}
				autocomplete="current-password"
				required
				errors={removal.fields.password}
			/>
			{#if removal.error}<p class="error" role="alert">{removal.error}</p>{/if}
			<button class="button danger" disabled={removal.busy}>Supprimer définitivement</button>
		</form>
	</details>
</div>

<style>
	summary {
		min-height: 2.75rem;
		color: var(--danger);
		cursor: pointer;
	}
	select {
		max-width: 100%;
	}
</style>
