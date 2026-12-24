<script lang="ts">
	import { goto, refreshAll } from '$app/navigation';
	import { api } from '#lib/api.ts';
	import { Form } from '#lib/form.svelte.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	const circle = $derived(data.circle);
	const base = $derived(`circles/${circle.id}/`);
	const link = $derived(`${location.origin}/invitations/${circle.invite_code}`);
	const form = new Form();
	let copied = $state(false);

	const act = (method: string, path: string) =>
		form.run(async () => {
			await api(method, base + path);
			await refreshAll();
		});

	async function share() {
		if (navigator.share) {
			// L'utilisateur peut fermer le menu de partage : ce n'est pas une erreur.
			await navigator.share({ title: circle.name, url: link }).catch(() => {});
			return;
		}
		try {
			await navigator.clipboard.writeText(link);
			copied = true;
		} catch {
			form.error = 'Copie impossible. Sélectionnez le lien pour le copier.';
		}
	}

	function renew() {
		copied = false;
		if (confirm("L'ancien lien ne fonctionnera plus. Changer le lien ?"))
			act('POST', 'invite-code/');
	}

	function remove(id: number, username: string) {
		if (confirm(`Retirer ${username} de l'équipe ?`)) act('DELETE', `members/${id}/`);
	}

	async function leave() {
		const alone = circle.members.length === 1;
		const warning = alone
			? "Vous êtes le dernier membre : l'équipe sera supprimée. Continuer ?"
			: circle.is_owner
				? "L'équipe sera confiée à son plus ancien membre. La quitter ?"
				: "Quitter l'équipe ?";
		if (!confirm(warning)) return;
		await form.run(async () => {
			await api('DELETE', `${base}members/${data.me!.id}/`);
			await goto('/circles', { replace: true });
		});
	}
</script>

<svelte:head><title>{circle.name}, Betwit</title></svelte:head>

<div class="band">
	<div class="stack">
		<h1>{circle.name}</h1>
		<div class="row">
			<a class="button" href="/leaderboard?circle={circle.id}">Classement de l'équipe</a>
		</div>
	</div>
</div>

<div class="sections">
	{#if form.error}<p class="error" role="alert">{form.error}</p>{/if}

	{#if circle.is_owner}
		{#if data.requests.length}
			<section class="card">
				<h2>Demandes en attente</h2>
				<ul>
					{#each data.requests as request (request.id)}
						<li>
							<span class="name">{request.username}</span>
							<button
								type="button"
								class="button"
								aria-label="Accepter {request.username}"
								disabled={form.busy}
								onclick={() => act('POST', `requests/${request.id}/`)}
							>
								Accepter
							</button>
							<button
								type="button"
								class="button quiet"
								aria-label="Refuser {request.username}"
								disabled={form.busy}
								onclick={() => act('DELETE', `requests/${request.id}/`)}
							>
								Refuser
							</button>
						</li>
					{/each}
				</ul>
			</section>
		{/if}

		<section class="card stack">
			<h2>Inviter des amis</h2>
			<p>Envoyez ce lien. Vous validerez ensuite chaque demande.</p>
			<p class="link">{link}</p>
			<div class="row">
				<button type="button" class="button" onclick={share}>
					{copied ? 'Lien copié' : 'Partager le lien'}
				</button>
				<button type="button" class="button quiet" onclick={renew} disabled={form.busy}>
					Changer le lien
				</button>
			</div>
		</section>
	{/if}

	<section class="card">
		<h2>Membres</h2>
		<ul>
			{#each circle.members as member (member.id)}
				<li>
					<span class={['name', { mine: member.id === data.me?.id }]}>{member.username}</span>
					{#if member.username === circle.owner}
						<span class="muted">propriétaire</span>
					{:else if circle.is_owner}
						<button
							type="button"
							class="button quiet"
							aria-label="Retirer {member.username}"
							disabled={form.busy}
							onclick={() => remove(member.id, member.username)}
						>
							Retirer
						</button>
					{/if}
				</li>
			{/each}
		</ul>
	</section>

	<div>
		<button type="button" class="button danger" onclick={leave} disabled={form.busy}>
			Quitter l'équipe
		</button>
	</div>
</div>

<style>
	h1,
	.name,
	.link {
		overflow-wrap: anywhere;
	}
	li {
		display: flex;
		align-items: center;
		gap: 0.75rem;
		min-height: 4rem;
		border-bottom: 1px solid var(--line);
	}
	li:last-child {
		border-bottom: 0;
	}
	.name {
		flex: 1;
		font-weight: 600;
	}
	.link {
		padding: 0.75rem;
		background: var(--bg);
		border: 1px solid var(--line);
		border-radius: 0.375rem;
		user-select: all;
	}
</style>
