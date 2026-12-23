<script lang="ts">
	import { onMount } from 'svelte';
	import { refreshAll } from '$app/navigation';
	import { page } from '$app/state';
	import { api } from '#lib/api.ts';
	import { Form } from '#lib/form.svelte.ts';
	import { safeNext } from '#lib/nav.ts';

	const form = new Form();
	let done = $state(false);
	let next = $state('/');

	onMount(async () => {
		try {
			next = safeNext(localStorage.getItem('after-verification'));
			localStorage.removeItem('after-verification');
		} catch {
			// Stockage bloqué : retour à l'accueil.
		}
		done = await form.run(async () => {
			await api('POST', 'auth/verify-email/', { token: page.url.searchParams.get('token') });
			await refreshAll();
		});
	});
</script>

<svelte:head><title>Confirmation de l'e-mail, Betwit</title></svelte:head>

<div class="stack" aria-live="polite">
	{#if done}
		<h1>Adresse confirmée</h1>
		<p>Vous pouvez maintenant parier et rejoindre des équipes.</p>
		<div><a class="button" href={next}>Continuer</a></div>
	{:else if form.busy}
		<h1>Confirmation en cours</h1>
	{:else}
		<h1>Adresse non confirmée</h1>
		<p class="error">{form.error || 'Ce lien est incomplet.'}</p>
		<p>Connectez-vous pour recevoir un nouveau lien. <a href="/login">Se connecter</a></p>
	{/if}
</div>
