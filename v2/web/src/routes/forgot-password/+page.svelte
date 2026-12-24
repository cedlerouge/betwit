<script lang="ts">
	import { api } from '#lib/api.ts';
	import Field from '#lib/components/Field.svelte';
	import { Form } from '#lib/form.svelte.ts';

	let email = $state('');
	let sent = $state(false);
	const form = new Form();

	async function submit(event: SubmitEvent) {
		event.preventDefault();
		sent = await form.run(() => api('POST', 'auth/password-reset/', { email }));
	}
</script>

<svelte:head><title>Mot de passe oublié, Betwit</title></svelte:head>

{#if sent}
	<div class="stack" role="status">
		<h1>Regardez vos e-mails</h1>
		<p>
			Si un compte existe pour {email}, un lien pour changer de mot de passe vient d'être envoyé.
		</p>
	</div>
{:else}
	<form class="stack" onsubmit={submit}>
		<h1>Mot de passe oublié</h1>
		<Field
			label="E-mail"
			type="email"
			bind:value={email}
			autocomplete="email"
			required
			errors={form.fields.email}
		/>
		{#if form.error}<p class="error" role="alert">{form.error}</p>{/if}
		<button class="button" disabled={form.busy}>Recevoir un lien</button>
	</form>
{/if}
