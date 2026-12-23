<script lang="ts">
	import '../app.css';
	import { page } from '$app/state';
	import { api } from '#lib/api.ts';
	import { Form } from '#lib/form.svelte.ts';
	import type { LayoutProps } from './$types';

	let { data, children }: LayoutProps = $props();

	const tabs = [
		{ href: '/', label: 'Matchs', icon: 'M7 3v18M17 3v18M7 12h10' },
		{ href: '/ranking', label: 'Tournoi', icon: 'M4 6h16M4 12h11M4 18h6' },
		{ href: '/leaderboard', label: 'Joueurs', icon: 'M5 20v-7M12 20V5M19 20v-10' },
		{
			href: '/circles',
			label: 'Équipes',
			icon: 'M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7M2 20c0-4 3-6 7-6s7 2 7 6M16 4.500a3.500 3.500 0 0 1 0 6.500M18 14.500c2.500.800 4 2.700 4 5.500'
		}
	];
	const current = (href: string) => {
		const path = page.url.pathname;
		return href === '/' ? path === '/' || path.startsWith('/matches') : path.startsWith(href);
	};

	let theme = $state(document.documentElement.dataset.theme);
	function toggleTheme() {
		theme = theme === 'dark' ? 'light' : 'dark';
		document.documentElement.dataset.theme = theme;
		document
			.querySelector('meta[name="theme-color"]')
			?.setAttribute('content', theme === 'dark' ? '#0f2126' : '#eef2f1');
		try {
			localStorage.setItem('theme', theme);
		} catch {
			// Stockage bloqué : le choix vaut pour cette visite seulement.
		}
	}

	const resend = new Form();
	let resent = $state(false);
	async function resendEmail() {
		resent = await resend.run(() => api('POST', 'auth/resend-verification/'));
	}
</script>

<a class="skip" href="#content">Aller au contenu</a>

<header>
	<a class="brand" href="/">Betwit</a>
	<div class="row">
		<button type="button" class="theme" onclick={toggleTheme}>
			<svg viewBox="0 0 24 24" aria-hidden="true">
				<circle cx="12" cy="12" r="8" />
				<path d="M12 4a8 8 0 0 1 0 16z" class="half" />
			</svg>
			<span class="visually-hidden">
				{theme === 'dark' ? 'Passer au thème clair' : 'Passer au thème sombre'}
			</span>
		</button>
		{#if data.me}
			<a href="/account">{data.me.username}</a>
		{:else}
			<a href="/login">Se connecter</a>
		{/if}
	</div>
</header>

<nav aria-label="Principale">
	{#each tabs as tab (tab.href)}
		<a href={tab.href} aria-current={current(tab.href) ? 'page' : undefined}>
			<svg viewBox="0 0 24 24" aria-hidden="true"><path d={tab.icon} /></svg>
			{tab.label}
		</a>
	{/each}
</nav>

{#if data.me && !data.me.email_verified}
	<div class="notice" role="status">
		{#if resent}
			<p>E-mail envoyé à {data.me.email}. Pensez à regarder dans les indésirables.</p>
		{:else}
			<p>Confirmez votre adresse {data.me.email} pour pouvoir parier.</p>
			<button type="button" class="button quiet" onclick={resendEmail} disabled={resend.busy}>
				Renvoyer l'e-mail
			</button>
			{#if resend.error}<p class="error">{resend.error}</p>{/if}
		{/if}
	</div>
{/if}

<main id="content" tabindex="-1">
	{@render children()}
</main>

<footer>
	<a href="/legal">Mentions légales</a>
	<a href="/privacy">Confidentialité</a>
</footer>

<style>
	header,
	main,
	footer,
	.notice {
		width: 100%;
		max-width: var(--column);
		margin-inline: auto;
		padding-inline: 1rem;
	}
	header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		min-height: 3.5rem;
	}
	.brand {
		color: var(--ink);
		font-size: 1.25rem;
		font-weight: 800;
		font-stretch: 112%;
		text-decoration: none;
	}
	.theme {
		display: grid;
		place-items: center;
		width: 2.75rem;
		height: 2.75rem;
		background: none;
		border: 0;
		cursor: pointer;
	}
	svg {
		width: 1.5rem;
		height: 1.5rem;
		fill: none;
		stroke: currentColor;
		stroke-width: 2;
		stroke-linecap: round;
		stroke-linejoin: round;
	}
	.half {
		fill: currentColor;
	}
	main {
		padding-block: 1rem 3rem;
		outline: none;
	}
	footer {
		display: flex;
		flex-wrap: wrap;
		gap: 0 1.5rem;
		/* Laisse la place à la barre d'onglets fixe. */
		padding-bottom: 6rem;
		font-size: 0.875rem;
	}
	footer a {
		padding-block: 0.75rem;
		color: var(--muted);
	}
	.notice {
		display: grid;
		gap: 0.75rem;
		justify-items: start;
		padding-block: 0.875rem;
		border-block: 1px solid var(--line);
	}
	nav {
		position: fixed;
		inset: auto 0 0;
		z-index: 1;
		display: flex;
		padding-bottom: env(safe-area-inset-bottom);
		background: var(--surface);
		border-top: 1px solid var(--line);
	}
	nav a {
		flex: 1;
		display: grid;
		justify-items: center;
		gap: 0.125rem;
		padding: 0.5rem 0.25rem;
		color: var(--muted);
		font-size: 0.8125rem;
		font-weight: 550;
		text-decoration: none;
	}
	nav a[aria-current] {
		color: var(--primary);
		box-shadow: inset 0 3px var(--primary);
	}
	.skip {
		position: absolute;
		left: 1rem;
		top: -4rem;
		z-index: 2;
		padding: 0.5rem 1rem;
		background: var(--surface);
	}
	.skip:focus {
		top: 0.5rem;
	}
	@media (min-width: 48rem) {
		nav {
			position: static;
			max-width: var(--column);
			margin-inline: auto;
			padding-inline: 1rem;
			background: none;
			border: 0;
			border-bottom: 1px solid var(--line);
		}
		nav a {
			flex: none;
			display: flex;
			align-items: center;
			gap: 0.5rem;
			padding: 0.75rem 1rem 0.75rem 0;
			margin-right: 1rem;
			font-size: 1rem;
		}
		nav a[aria-current] {
			box-shadow: inset 0 -3px var(--primary);
		}
		main {
			padding-block: 2rem 4rem;
		}
		footer {
			padding-bottom: 2rem;
		}
	}
</style>
