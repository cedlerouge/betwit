<script lang="ts">
	import { refreshAll } from '$app/navigation';
	import { api } from '#lib/api.ts';
	import { Form } from '#lib/form.svelte.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	const form = new Form();

	const ask = () =>
		form.run(async () => {
			await api('POST', `invitations/${data.code}/`);
			await refreshAll();
		});
</script>

<svelte:head><title>Invitation, Betwit</title></svelte:head>

<div class="stack">
	{#if !data.invitation}
		<h1>Encore une étape</h1>
		<p>Confirmez votre adresse e-mail, puis rouvrez ce lien d'invitation.</p>
	{:else}
		<h1>Rejoindre {data.invitation.name}</h1>
		{#if data.invitation.state === 'member'}
			<p>Vous faites déjà partie de cette équipe.</p>
			<div><a class="button" href="/circles">Voir mes équipes</a></div>
		{:else if data.invitation.state === 'pending'}
			<p role="status">
				Demande envoyée. {data.invitation.owner} doit l'accepter pour que vous entriez dans l'équipe.
			</p>
			<a href="/">Voir les matchs</a>
		{:else}
			<p>{data.invitation.owner} vous invite à comparer vos pronostics.</p>
			{#if form.error}<p class="error" role="alert">{form.error}</p>{/if}
			<div>
				<button type="button" class="button" onclick={ask} disabled={form.busy}>
					Demander à rejoindre
				</button>
			</div>
		{/if}
	{/if}
</div>
