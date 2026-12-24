<script lang="ts">
	import { badge } from '#lib/nations.ts';
	import type { Nation } from '#lib/types.ts';

	/** Décoratif : le nom de la nation est toujours écrit à côté. */
	let { nation, size = '2rem' }: { nation: Nation; size?: string } = $props();
	const id = $props.id();
	const { layers, image } = $derived(badge(nation.flag_code));
	const SHIELD = 'M2 3Q11 5 20 1.500 29 5 38 3V23C38 33 30 40.500 20 45 10 40.500 2 33 2 23Z';
</script>

{#if image}
	<img src={image} alt="" style:width={size} />
{:else}
	<svg viewBox="0 0 40 46" style:width={size} aria-hidden="true">
		<clipPath {id}><path d={SHIELD} /></clipPath>
		<g clip-path="url(#{id})">
			{#each layers as [fill, path] (path)}<path {fill} d={path} />{/each}
			<path fill="#000" opacity=".1" d="M20 0h20v46H20z" />
		</g>
		<path class="edge" d={SHIELD} />
	</svg>
{/if}

<style>
	svg,
	img {
		display: block;
		flex: none;
		aspect-ratio: 40 / 46;
		object-fit: contain;
	}
	.edge {
		fill: none;
		stroke: var(--badge-edge);
		stroke-width: 2;
		stroke-linejoin: round;
	}
</style>
