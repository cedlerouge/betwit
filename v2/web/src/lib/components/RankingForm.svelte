<script lang="ts">
	import { refreshAll } from '$app/navigation';
	import { api } from '#lib/api.ts';
	import Badge from '#lib/components/Badge.svelte';
	import { Form } from '#lib/form.svelte.ts';
	import type { Nation, RankingBet } from '#lib/types.ts';

	interface Props {
		competition: number;
		nations: Nation[];
		bet: RankingBet | null;
	}
	let { competition, nations, bet }: Props = $props();

	// Valeurs de départ seulement. Un pari dont les nations ont changé est ignoré.
	// svelte-ignore state_referenced_locally
	const known = bet?.nations.map((id) => nations.find((nation) => nation.id === id));
	// svelte-ignore state_referenced_locally
	let order = $state<Nation[]>(
		known?.length === nations.length && known.every((nation) => nation !== undefined)
			? known
			: [...nations]
	);
	// svelte-ignore state_referenced_locally
	let grandSlam = $state(bet?.grand_slam ?? false);
	// svelte-ignore state_referenced_locally
	let lostEveryMatch = $state(bet?.lost_every_match ?? false);
	let done = $state(false);
	let moved = $state('');
	const form = new Form();

	function move(index: number, step: number) {
		const target = index + step;
		[order[index], order[target]] = [order[target], order[index]];
		moved = `${order[target].name}, place ${target + 1}`;
		done = false;
	}

	async function submit(event: SubmitEvent) {
		event.preventDefault();
		done = await form.run(async () => {
			await api('PUT', `competitions/${competition}/ranking-bet/`, {
				nations: order.map((nation) => nation.id),
				grand_slam: grandSlam,
				lost_every_match: lostEveryMatch
			});
			await refreshAll();
		});
	}
</script>

<form class="card stack" onsubmit={submit} oninput={() => (done = false)}>
	<ol>
		{#each order as nation, index (nation.id)}
			<li>
				<span class="score">{index + 1}</span>
				<Badge {nation} />
				<span class="name">{nation.name}</span>
				<button
					type="button"
					aria-label="Monter {nation.name}"
					disabled={index === 0}
					onclick={() => move(index, -1)}
				>
					↑
				</button>
				<button
					type="button"
					aria-label="Descendre {nation.name}"
					disabled={index === order.length - 1}
					onclick={() => move(index, 1)}
				>
					↓
				</button>
			</li>
		{/each}
	</ol>
	<p class="visually-hidden" aria-live="polite">{moved}</p>

	<label>
		<input type="checkbox" bind:checked={grandSlam} />
		{order[0]?.name} gagne tous ses matchs : +3, ou −3 si c'est raté
	</label>
	<label>
		<input type="checkbox" bind:checked={lostEveryMatch} />
		{order.at(-1)?.name} perd tous ses matchs : +3, ou −3 si c'est raté
	</label>

	<div aria-live="polite">
		{#if form.error}<p class="error">{form.error}</p>{/if}
		{#each Object.values(form.fields).flat() as message (message)}<p class="error">
				{message}
			</p>{/each}
		{#if done}<p class="mine">Classement enregistré.</p>{/if}
	</div>
	<button class="button" disabled={form.busy}>
		{bet ? 'Modifier mon classement' : 'Enregistrer mon classement'}
	</button>
</form>

<style>
	li {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		padding-block: 0.375rem;
		border-bottom: 1px solid var(--line);
	}
	.score {
		width: 2rem;
		color: var(--mine);
		font-size: 1.75rem;
	}
	.name {
		flex: 1;
		font-size: 1.125rem;
		font-weight: 600;
	}
	li button {
		width: 3rem;
		height: 3rem;
		background: none;
		border: 1px solid var(--muted);
		border-radius: 0.5rem;
		cursor: pointer;
	}
	li button:disabled {
		opacity: 0.35;
		cursor: default;
	}
	label {
		display: flex;
		align-items: center;
		gap: 0.75rem;
		min-height: 2.75rem;
	}
</style>
