<script lang="ts">
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { api } from '#lib/api.ts';
	import Field from '#lib/components/Field.svelte';
	import { Form } from '#lib/form.svelte.ts';
	import { browserTimeZone } from '#lib/format.ts';
	import { safeNext } from '#lib/nav.ts';

	let username = $state('');
	let email = $state('');
	let password = $state('');
	const form = new Form();
	const next = $derived(safeNext(page.url.searchParams.get('next')));

	async function submit(event: SubmitEvent) {
		event.preventDefault();
		await form.run(async () => {
			await api('POST', 'auth/register/', {
				username,
				email,
				password,
				timezone: browserTimeZone()
			});
			try {
				// Repris par la page de confirmation de l'e-mail.
				localStorage.setItem('after-verification', next);
			} catch {
				// Stockage bloqué : le joueur rouvrira son lien.
			}
			await goto(next, { refreshAll: true, replace: true });
		});
	}
</script>

<svelte:head><title>Créer un compte, Betwit</title></svelte:head>

<form class="stack" onsubmit={submit}>
	<h1>Créer un compte</h1>
	<Field
		label="Pseudo"
		hint="Visible par les autres joueurs. Lettres, chiffres, - et _."
		bind:value={username}
		autocomplete="username"
		autocapitalize="none"
		maxlength={30}
		required
		errors={form.fields.username}
	/>
	<Field
		label="E-mail"
		hint="Pour confirmer votre compte. Jamais affiché aux autres joueurs."
		type="email"
		bind:value={email}
		autocomplete="email"
		required
		errors={form.fields.email}
	/>
	<Field
		label="Mot de passe"
		hint="Au moins 8 caractères."
		type="password"
		bind:value={password}
		autocomplete="new-password"
		minlength={8}
		required
		errors={form.fields.password}
	/>
	{#if form.fields.timezone}<p class="error">{form.fields.timezone.join(' ')}</p>{/if}
	{#if form.error}<p class="error" role="alert">{form.error}</p>{/if}
	<button class="button" disabled={form.busy}>Créer mon compte</button>
	<p class="muted">
		Vos données servent uniquement au jeu : <a href="/privacy">Confidentialité</a>.
	</p>
	<p>Déjà inscrit ? <a href="/login?next={encodeURIComponent(next)}">Se connecter</a></p>
</form>
