<script lang="ts">
	import type { HTMLInputAttributes } from 'svelte/elements';

	interface Props extends HTMLInputAttributes {
		label: string;
		hint?: string;
		errors?: string[];
	}
	let { label, hint, errors = [], value = $bindable(), ...rest }: Props = $props();
	const id = $props.id();
</script>

<div>
	<label for={id}>{label}</label>
	<input
		{id}
		bind:value
		aria-invalid={errors.length > 0}
		aria-describedby={hint || errors.length ? `${id}-help` : undefined}
		{...rest}
	/>
	{#if hint || errors.length}
		<p id="{id}-help" class={errors.length ? 'error' : 'muted'}>
			{errors.length ? errors.join(' ') : hint}
		</p>
	{/if}
</div>

<style>
	div {
		display: grid;
		gap: 0.25rem;
	}
	label {
		font-weight: 600;
	}
	p {
		font-size: 0.9375rem;
	}
</style>
