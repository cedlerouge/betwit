<script lang="ts">
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { api } from '#lib/api.ts';
	import Field from '#lib/components/Field.svelte';
	import { Form } from '#lib/form.svelte.ts';
	import { safeNext } from '#lib/nav.ts';

	let identifier = $state('');
	let password = $state('');
	const form = new Form();
	const next = $derived(safeNext(page.url.searchParams.get('next')));

	async function submit(event: SubmitEvent) {
		event.preventDefault();
		await form.run(async () => {
			await api('POST', 'auth/login/', { identifier, password });
			await goto(next, { refreshAll: true, replace: true });
		});
	}
</script>

<svelte:head><title>Se connecter, Betwit</title></svelte:head>

<form class="stack" onsubmit={submit}>
	<h1>Se connecter</h1>
	<Field
		label="Pseudo ou e-mail"
		bind:value={identifier}
		autocomplete="username"
		autocapitalize="none"
		required
		errors={form.fields.identifier}
	/>
	<Field
		label="Mot de passe"
		type="password"
		bind:value={password}
		autocomplete="current-password"
		required
		errors={form.fields.password}
	/>
	{#if form.error}<p class="error" role="alert">{form.error}</p>{/if}
	<button class="button" disabled={form.busy}>Se connecter</button>
	<p><a href="/forgot-password">Mot de passe oublié</a></p>
	<p>Pas encore de compte ? <a href="/register?next={encodeURIComponent(next)}">En créer un</a></p>
</form>
