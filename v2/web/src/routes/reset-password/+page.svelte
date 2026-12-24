<script lang="ts">
	import { page } from '$app/state';
	import { api } from '#lib/api.ts';
	import Field from '#lib/components/Field.svelte';
	import { Form } from '#lib/form.svelte.ts';

	let password = $state('');
	let done = $state(false);
	const form = new Form();

	async function submit(event: SubmitEvent) {
		event.preventDefault();
		done = await form.run(() =>
			api('POST', 'auth/password-reset/confirm/', {
				uid: page.url.searchParams.get('uid') ?? '',
				token: page.url.searchParams.get('token') ?? '',
				password
			})
		);
	}
</script>

<svelte:head><title>Nouveau mot de passe, Betwit</title></svelte:head>

{#if done}
	<div class="stack" role="status">
		<h1>Mot de passe changé</h1>
		<div><a class="button" href="/login">Se connecter</a></div>
	</div>
{:else}
	<form class="stack" onsubmit={submit}>
		<h1>Nouveau mot de passe</h1>
		<Field
			label="Nouveau mot de passe"
			hint="Au moins 8 caractères."
			type="password"
			bind:value={password}
			autocomplete="new-password"
			minlength={8}
			required
			errors={form.fields.password}
		/>
		{#if form.error || form.fields.uid || form.fields.token}
			<p class="error" role="alert">
				{form.error || 'Ce lien est incomplet.'}
				<a href="/forgot-password">Demander un nouveau lien</a>
			</p>
		{/if}
		<button class="button" disabled={form.busy}>Changer mon mot de passe</button>
	</form>
{/if}
