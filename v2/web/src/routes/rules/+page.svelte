<script lang="ts">
	const match = [
		['Bonne issue : victoire, nul ou défaite', '2 × la cote'],
		['Écart exact, avec la bonne issue', '+4'],
		['Écart à 5 points près, avec la bonne issue', '+2'],
		['Score exact d’une équipe', '+2 par équipe'],
		['Nombre d’essais exact d’une équipe', '+1 par équipe'],
		['Bonus offensif d’une équipe, si parié', '+2 ou −2'],
		['Bonus défensif d’une équipe, si parié', '+4 ou −1'],
		['Pari surprise accepté', 'gain ou perte annoncés']
	];
	const final = [
		['Nation à la bonne place', '+2 chacune'],
		['Bon vainqueur', '+2'],
		['Classement complet exact', '+15'],
		['Votre 1re gagne tous ses matchs, si coché', '+3 ou −3'],
		['Votre dernière perd tous ses matchs, si coché', '+3 ou −3']
	];
</script>

<svelte:head><title>Règles, Betwit</title></svelte:head>

{#snippet scale(rows: string[][])}
	<div class="card table">
		<table>
			<tbody>
				{#each rows as [label, value] (label)}
					<tr><th class="text" scope="row">{label}</th><td class="mine">{value}</td></tr>
				{/each}
			</tbody>
		</table>
	</div>
{/snippet}

<div class="band">
	<div class="stack">
		<h1>Règles du jeu</h1>
		<p>
			On joue pour des points, jamais pour de l'argent. Un seul pari par match, valable dans toutes
			vos équipes et modifiable jusqu'au coup d'envoi.
		</p>
	</div>
</div>

<div class="sections">
	<section class="stack">
		<h2>Paris sur un match</h2>
		{@render scale(match)}
		<p>L'écart exact et l'écart à 5 points près ne se cumulent pas.</p>
		<p>
			Les bonus se parient à part, un seul au plus par équipe, sans lien avec votre score : ils
			peuvent rattraper un mauvais pronostic. Offensif : l'équipe marque au moins 4 essais. Défensif
			: elle perd de 7 points ou moins.
		</p>
	</section>
	<section class="stack">
		<h2>La cote</h2>
		<p>
			Elle va de 1 à 7 environ. Moins il y a de joueurs sur une issue, plus elle rapporte. Elle
			dépend des paris de tous les joueurs et n'est visible qu'au coup d'envoi, comme les paris des
			autres.
		</p>
	</section>
	<section class="stack">
		<h2>Classement final</h2>
		<p>À pronostiquer avant le premier match du tournoi.</p>
		{@render scale(final)}
	</section>
	<section class="stack">
		<h2>À égalité</h2>
		<p>Le nombre de bonnes issues départage les joueurs, puis le nombre d'écarts exacts.</p>
	</section>
</div>

<style>
	.table {
		padding: 0.25rem 0.75rem;
	}
	td {
		white-space: nowrap;
	}
</style>
