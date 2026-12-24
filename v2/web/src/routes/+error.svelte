<script lang="ts">
	import { refreshAll } from '$app/navigation';
	import { page } from '$app/state';

	const missing = $derived(page.status === 404);
</script>

<svelte:head><title>Page indisponible, Betwit</title></svelte:head>

<div class="stack">
	<h1>{missing ? 'Cette page n’existe pas' : 'Page indisponible'}</h1>
	<p>
		{missing
			? 'Le lien est peut-être incomplet, ou son contenu a été supprimé.'
			: page.error?.message}
	</p>
	<div class="row">
		{#if !missing}
			<button type="button" class="button" onclick={() => refreshAll()}>Réessayer</button>
		{/if}
		<a href="/">Voir les matchs</a>
	</div>
</div>
