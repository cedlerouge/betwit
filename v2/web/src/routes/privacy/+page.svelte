<script lang="ts">
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	const legal = $derived(data.legal);
</script>

<svelte:head><title>Confidentialité, Betwit</title></svelte:head>

{#snippet missing()}<strong class="error">À compléter avant la mise en ligne.</strong>{/snippet}

<div class="sections">
	<div class="stack">
		<h1>Confidentialité</h1>
		<p>
			Betwit, édité par {legal.publisher}, ne garde que ce qu'il faut pour jouer. Pas de publicité,
			pas de mesure d'audience, pas de revente de données.
		</p>
	</div>
	<section class="stack">
		<h2>Ce que nous enregistrons</h2>
		<ul>
			<li>
				<strong>Votre compte :</strong> pseudo, e-mail, mot de passe chiffré de façon irréversible, fuseau
				horaire, dates d'inscription et de dernière connexion. Sans pseudo, e-mail et mot de passe, nous
				ne pouvons pas créer de compte.
			</li>
			<li>
				<strong>Votre jeu :</strong> paris, points, équipes et demandes d'entrée.
			</li>
			<li>
				<strong>Votre adresse IP :</strong> pour bloquer les tentatives répétées de connexion ou d'inscription.
			</li>
		</ul>
	</section>
	<section class="stack">
		<h2>Pourquoi</h2>
		<p>
			Le compte et les paris servent à vous faire jouer, comme vous le demandez en vous inscrivant
			(exécution du contrat). L'adresse IP sert à protéger le site et les comptes (intérêt
			légitime).
		</p>
	</section>
	<section class="stack">
		<h2>Qui les voit</h2>
		<ul>
			<li>
				<strong>Les autres joueurs :</strong> votre pseudo, vos points et, après le coup d'envoi, vos
				paris. Jamais votre e-mail.
			</li>
			<li><strong>L'organisateur du site :</strong> les données du compte et du jeu.</li>
			<li>
				<strong>Nos prestataires :</strong> l'hébergeur,
				{#if legal.host}{legal.host}{:else}{@render missing()}{/if}, et le service d'envoi des
				e-mails,
				{#if legal.email_provider}{legal.email_provider}{:else}{@render missing()}{/if}.
			</li>
		</ul>
	</section>
	<section class="stack">
		<h2>Combien de temps</h2>
		<ul>
			<li>
				<strong>Compte et paris :</strong> jusqu'à ce que vous supprimiez votre compte. Après 2 ans sans
				connexion, nous vous prévenons par e-mail, puis nous le supprimons 30 jours plus tard.
			</li>
			<li><strong>Session de connexion :</strong> 14 jours.</li>
			<li><strong>Adresse IP des tentatives :</strong> effacée chaque jour.</li>
		</ul>
	</section>
	<section class="stack">
		<h2>Cookies</h2>
		<p>
			Deux cookies, tous deux nécessaires : <code>sessionid</code> vous garde connecté 14 jours,
			<code>csrftoken</code> protège les formulaires pendant un an. Votre navigateur retient aussi le
			thème choisi. Rien de cela ne sert à vous suivre, c'est pourquoi aucun accord ne vous est demandé.
		</p>
	</section>
	<section class="stack">
		<h2>Vos droits</h2>
		<p>
			Vous pouvez supprimer votre compte à tout moment depuis la page
			<a href="/account">Mon compte</a>. Pour consulter, corriger ou récupérer vos données, en
			limiter l'usage ou vous y opposer, écrivez à
			{#if legal.contact}<a href="mailto:{legal.contact}">
					{legal.contact}
				</a>{:else}{@render missing()}{/if}.
		</p>
		<p>
			Si la réponse ne vous convient pas, vous pouvez adresser une réclamation à la
			<a href="https://www.cnil.fr/fr/plaintes">CNIL</a>.
		</p>
	</section>
	<p><a href="/legal">Mentions légales</a></p>
</div>
