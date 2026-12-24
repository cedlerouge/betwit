<script lang="ts">
	import { number } from '#lib/format.ts';
	import { scale, steps, totals } from '#lib/progress.ts';
	import type { Progress } from '#lib/types.ts';

	let { progress, me }: { progress: Progress; me: string } = $props();
	const id = $props.id();

	const HEIGHT = 260;
	const PAD = { top: 14, right: 52, bottom: 26, left: 34 };

	const labels = $derived(steps(progress));
	const lines = $derived(
		progress.players.map(({ username }, index) => ({
			username,
			values: totals(progress.players[index], labels.length)
		}))
	);
	const mine = $derived(lines.find((line) => line.username === me));
	const others = $derived(lines.filter((line) => line.username !== me));

	// Par défaut, le mieux classé des autres. Un choix absent du groupe affiché est ignoré.
	let chosen = $state('');
	const rival = $derived(others.find((line) => line.username === chosen) ?? others[0]);

	let width = $state(360);
	let hovered = $state<number | null>(null);
	const last = $derived(labels.length - 1);
	const at = $derived(Math.min(hovered ?? last, last));

	const all = $derived(lines.flatMap((line) => line.values));
	const ticks = $derived(scale(Math.min(0, ...all), Math.max(0, ...all)));
	const x = $derived((step: number) => PAD.left + (step / last) * (width - PAD.left - PAD.right));
	const y = $derived((value: number) => {
		const [low, high] = [ticks[0], ticks.at(-1)!];
		const share = (value - low) / Math.max(high - low, 1);
		return HEIGHT - PAD.bottom - share * (HEIGHT - PAD.top - PAD.bottom);
	});
	const path = $derived((values: number[]) =>
		values.map((value, step) => `${step ? 'L' : 'M'}${x(step)} ${y(value)}`).join('')
	);

	/** Totaux au bout des courbes, écartés s'ils se chevauchent. */
	const ends = $derived.by(() => {
		const marks = [mine, rival]
			.filter((line) => line !== undefined)
			.map((line) => ({ value: line.values[last], y: y(line.values[last]) }))
			.sort((a, b) => a.y - b.y);
		const missing = marks.length === 2 ? Math.max(0, 17 - (marks[1].y - marks[0].y)) / 2 : 0;
		return marks.map((mark, index) => ({ ...mark, y: mark.y + (index ? missing : -missing) }));
	});

	const gap = $derived.by(() => {
		if (!mine || !rival) return '';
		const difference = mine.values[last] - rival.values[last];
		if (Math.abs(difference) < 0.005) return `À égalité avec ${rival.username}.`;
		const size = number(Math.abs(difference));
		const unit = Math.abs(difference) < 2 ? 'point' : 'points';
		return `${size} ${unit} ${difference > 0 ? "d'avance sur" : 'de retard sur'} ${rival.username}.`;
	});

	function follow(event: PointerEvent) {
		const box = (event.currentTarget as Element).getBoundingClientRect();
		const share = (event.clientX - box.left - PAD.left) / (width - PAD.left - PAD.right);
		hovered = Math.max(0, Math.min(last, Math.round(share * last)));
	}
</script>

{#if others.length && mine}
	<div class="row">
		<label for={id}>Me comparer à</label>
		<select {id} value={rival.username} onchange={(event) => (chosen = event.currentTarget.value)}>
			{#each others as { username } (username)}<option>{username}</option>{/each}
		</select>
	</div>
	<p class="gap">{gap}</p>
{/if}

<div class="plot" bind:clientWidth={width}>
	<svg
		viewBox="0 0 {width} {HEIGHT}"
		height={HEIGHT}
		role="img"
		aria-label="Total de points après chaque match. {gap}"
		onpointermove={follow}
		onpointerdown={follow}
		onpointerleave={() => (hovered = null)}
	>
		{#each ticks as tick (tick)}
			<line class="grid" x1={PAD.left} x2={width - PAD.right} y1={y(tick)} y2={y(tick)} />
			<text x={PAD.left - 8} y={y(tick) + 4} text-anchor="end">{tick}</text>
		{/each}
		<text x={PAD.left} y={HEIGHT - 4}>Départ</text>
		<text x={width - PAD.right} y={HEIGHT - 4} text-anchor="end">Dernier match</text>
		<line class="cursor" x1={x(at)} x2={x(at)} y1={PAD.top} y2={HEIGHT - PAD.bottom} />
		{#each others as line (line.username)}
			{#if line !== rival}<path class="other" d={path(line.values)} />{/if}
		{/each}
		{#if rival}
			<path class="rival" d={path(rival.values)} />
			<circle class="rival" cx={x(at)} cy={y(rival.values[at])} r="5" />
		{/if}
		{#if mine}
			<path class="me" d={path(mine.values)} />
			<circle class="me" cx={x(at)} cy={y(mine.values[at])} r="6" />
		{/if}
		{#each ends as end, index (index)}
			<text class="end" x={x(last) + 10} y={end.y + 5}>{number(end.value)}</text>
		{/each}
	</svg>
</div>

<div class="reading">
	<p>{labels[at]}</p>
	<ul>
		{#if mine}<li><i class="me"></i>Vous <strong>{number(mine.values[at])}</strong></li>{/if}
		{#if rival}
			<li><i class="rival"></i>{rival.username} <strong>{number(rival.values[at])}</strong></li>
		{/if}
		{#if others.length > 1}<li class="muted"><i class="other"></i>Autres joueurs</li>{/if}
	</ul>
</div>

<style>
	select {
		flex: 1;
		min-width: 0;
		max-width: 16rem;
	}
	.gap {
		font-size: 1.25rem;
		font-weight: 700;
		overflow-wrap: anywhere;
	}
	.plot {
		min-width: 0;
		overflow: hidden;
	}
	svg {
		display: block;
		width: 100%;
		touch-action: pan-y;
	}
	text {
		fill: var(--muted);
		font-size: 13px;
		font-variant-numeric: tabular-nums;
	}
	.end {
		fill: var(--ink);
		font-weight: 700;
	}
	.grid {
		stroke: var(--line);
	}
	.cursor {
		stroke: var(--muted);
	}
	path {
		fill: none;
		stroke-width: 2;
		stroke-linejoin: round;
		stroke-linecap: round;
	}
	path.me {
		stroke: var(--mine);
		stroke-width: 3;
	}
	path.rival {
		stroke: var(--rival);
	}
	path.other {
		stroke: var(--muted);
		stroke-width: 1.5;
		opacity: 0.35;
	}
	circle {
		stroke: var(--surface);
		stroke-width: 2;
	}
	circle.me {
		fill: var(--mine);
	}
	circle.rival {
		fill: var(--rival);
	}
	.reading {
		display: grid;
		gap: 0.25rem;
	}
	.reading p {
		font-weight: 650;
	}
	ul {
		display: flex;
		flex-wrap: wrap;
		gap: 0.25rem 1.25rem;
		font-variant-numeric: tabular-nums;
	}
	li {
		display: flex;
		align-items: center;
		gap: 0.375rem;
		overflow-wrap: anywhere;
	}
	i {
		width: 1rem;
		height: 3px;
		flex: none;
		border-radius: 2px;
	}
	i.me {
		background: var(--mine);
	}
	i.rival {
		background: var(--rival);
	}
	i.other {
		background: var(--muted);
		opacity: 0.5;
	}
</style>
