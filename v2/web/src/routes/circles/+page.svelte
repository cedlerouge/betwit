<script lang="ts">
	import { goto } from '$app/navigation';
	import { api } from '#lib/api.ts';
	import Field from '#lib/components/Field.svelte';
	import { Form } from '#lib/form.svelte.ts';
	import type { Circle } from '#lib/types.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	let name = $state('');
	const form = new Form();

	async function create(event: SubmitEvent) {
		event.preventDefault();
		await form.run(async () => {
			const circle = await api<Circle>('POST', 'circles/', { name });
			await goto(`/circles/${circle.id}`);
		});
	}
</script>

<svelte:head><title>Équipes, Betwit</title></svelte:head>

<div class="band"><h1>Mes équipes</h1></div>

<div class="sections">
	<section class="stack">
		{#if data.circles.length}
			<ul>
				{#each data.circles as circle (circle.id)}
					<li class="card">
						<a href="/circles/{circle.id}">{circle.name}</a>
						<span class="muted">
							{circle.members.length}
							{circle.members.length > 1 ? 'membres' : 'membre'}
						</span>
					</li>
				{/each}
			</ul>
		{:else}
			<p>
				Créez une équipe et invitez vos amis pour vous comparer entre vous. Vos paris comptent
				automatiquement dans toutes vos équipes.
			</p>
		{/if}
	</section>

	{#if data.me?.email_verified}
		<form class="card stack" onsubmit={create}>
			<h2>Créer une équipe</h2>
			<Field
				label="Nom de l'équipe"
				bind:value={name}
				maxlength={50}
				required
				errors={form.fields.name}
			/>
			{#if form.error}<p class="error" role="alert">{form.error}</p>{/if}
			<button class="button" disabled={form.busy}>Créer l'équipe</button>
		</form>
	{/if}
</div>

<style>
	li {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 1rem;
	}
	ul {
		display: grid;
		gap: 0.75rem;
	}
	li a {
		font-size: 1.125rem;
		font-weight: 600;
		overflow-wrap: anywhere;
	}
	li span {
		white-space: nowrap;
	}
</style>
