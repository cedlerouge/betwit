/** Blasons originaux, dessinés pour Betwit : ce ne sont pas les écussons des fédérations. */
export interface Badge {
	/** Aplats superposés, dessinés dans un cadre de 40 × 46 puis découpés en écu. */
	layers: [fill: string, path: string][];
	/** Image fournie par vos soins dans `static/`, affichée à la place du blason. */
	image?: string;
}

const FULL = 'M0 0h40v46H0z';

const BADGES: Record<string, Badge> = {
	'gb-eng': {
		image: '/badges/gb-eng.webp',
		layers: [
			['#ffffff', FULL],
			['#c8102e', 'M16 0h8v46h-8zM0 14h40v8H0z']
		]
	},
	'gb-sct': {
		image: '/badges/gb-sct.webp',
		layers: [
			['#1b3a7a', FULL],
			['#ffffff', 'M-3 3 3-3 43 37l-6 6zM43 3 37-3-3 37l6 6z']
		]
	},
	'gb-wls': {
		image: '/badges/gb-wls.webp',
		layers: [
			['#c8102e', FULL],
			['#ffffff', 'M0 23 20 9l20 14v7L20 16 0 30z'],
			['#0b7d4b', 'M0 30 20 16l20 14v16H0z']
		]
	},
	fr: {
		image: '/badges/fr.webp',
		layers: [
			['#ffffff', FULL],
			['#2347a8', 'M0 0h13.300v46H0z'],
			['#d8232f', 'M26.700 0H40v46H26.700z']
		]
	},
	ie: {
		image: '/badges/ie.webp',
		layers: [
			['#ffffff', FULL],
			['#0b7d4b', 'M0 0h13.300v46H0z'],
			['#f08a24', 'M26.700 0H40v46H26.700z']
		]
	},
	it: {
		image: '/badges/it.webp',
		layers: [
			['#2f8fd8', FULL],
			['#0b8a48', 'M0 0h13.300v14H0z'],
			['#ffffff', 'M13.300 0h13.400v14H13.300z'],
			['#cf2b36', 'M26.700 0H40v14H26.700z']
		]
	}
};

/** Une nation absente de la liste reçoit un blason neutre. */
export const badge = (flagCode: string): Badge =>
	BADGES[flagCode] ?? { layers: [['#8a9a9d', FULL]] };
