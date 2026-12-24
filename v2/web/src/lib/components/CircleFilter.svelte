<script lang="ts">
	import { goto } from '$app/navigation';
	import type { Circle } from '#lib/types.ts';

	let { circles, selected }: { circles: Circle[]; selected: string } = $props();
	const id = $props.id();

	function choose(event: Event) {
		const value = (event.currentTarget as HTMLSelectElement).value;
		goto(value ? `?circle=${value}` : '?', { replace: true, reset: false });
	}
</script>

{#if circles.length}
	<div class="row">
		<label for={id}>Afficher</label>
		<select {id} value={selected} onchange={choose}>
			<option value="">tous les joueurs</option>
			{#each circles as circle (circle.id)}
				<option value={String(circle.id)}>{circle.name}</option>
			{/each}
		</select>
	</div>
{/if}

<style>
	select {
		flex: 1;
		min-width: 0;
		max-width: 20rem;
	}
</style>
