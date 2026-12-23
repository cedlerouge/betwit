<script lang="ts">
	import { legal } from '#lib/legal.ts';
</script>

<svelte:head><title>Mentions légales, Betwit</title></svelte:head>

{#snippet missing()}<strong class="error">À compléter avant la mise en ligne.</strong>{/snippet}

<div class="sections">
	<h1>Mentions légales</h1>
	<section class="stack">
		<h2>Éditeur</h2>
		{#if legal.publisher}
			<p>{legal.publisher}</p>
		{:else}
			<p>
				Betwit est édité par un particulier, à titre non professionnel. Son identité a été
				communiquée à l'hébergeur.
			</p>
		{/if}
		<p>
			Contact :
			{#if legal.contact}<a href="mailto:{legal.contact}">{legal.contact}</a>
			{:else}{@render missing()}{/if}
		</p>
	</section>
	<section class="stack">
		<h2>Hébergeur</h2>
		<p>
			{#if legal.host}{legal.host}{:else}{@render missing()}{/if}
		</p>
	</section>
	<section class="stack">
		<h2>Un jeu sans argent</h2>
		<p>
			Betwit est un jeu de pronostics gratuit. On n'y mise pas d'argent et on n'y gagne que des
			points, sans valeur. Le site n'est lié à aucune fédération ni à aucun organisateur de
			compétition.
		</p>
	</section>
	<section class="stack">
		<h2>Signaler un contenu</h2>
		<p>
			Un pseudo ou un nom d'équipe vous paraît insultant ou illégal ? Écrivez à l'adresse de contact
			en le citant.
		</p>
	</section>
	<p><a href="/privacy">Confidentialité et données personnelles</a></p>
</div>
