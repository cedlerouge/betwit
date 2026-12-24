const formatters = new Map<string, Intl.DateTimeFormat>();

function formatter(timeZone: string, options: Intl.DateTimeFormatOptions) {
	const key = timeZone + JSON.stringify(options);
	let found = formatters.get(key);
	if (!found) {
		found = new Intl.DateTimeFormat('fr-FR', { timeZone, ...options });
		formatters.set(key, found);
	}
	return found;
}

export const day = (iso: string, timeZone: string) =>
	formatter(timeZone, { weekday: 'long', day: 'numeric', month: 'long' }).format(new Date(iso));

/** « mars 2026 », abrégé si le mois est long. */
export const monthAndYear = (iso: string, timeZone: string) =>
	formatter(timeZone, { month: 'short', year: 'numeric' }).format(new Date(iso));

export const time = (iso: string, timeZone: string) =>
	formatter(timeZone, { hour: '2-digit', minute: '2-digit' })
		.format(new Date(iso))
		.replace(':', 'h');

export const dayAndTime = (iso: string, timeZone: string) =>
	`${day(iso, timeZone)} à ${time(iso, timeZone)}`;

/** Temps restant avant une date : « dans 3 jours », « dans 2 h 05 », « dans 12 min ». */
export function countdown(iso: string, now = Date.now()): string {
	const minutes = Math.max(0, Math.round((Date.parse(iso) - now) / 60_000));
	if (minutes >= 48 * 60) return `dans ${Math.floor(minutes / 1440)} jours`;
	if (minutes < 60) return `dans ${minutes} min`;
	return `dans ${Math.floor(minutes / 60)} h ${String(minutes % 60).padStart(2, '0')}`;
}

export const browserTimeZone = () => Intl.DateTimeFormat().resolvedOptions().timeZone;

const decimal = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 2 });
export const number = (value: number) => decimal.format(value);

/** « 1 point », « 13,34 points ». En français, le pluriel commence à 2. */
export const points = (value: number) =>
	`${number(value)} ${Math.abs(value) < 2 ? 'point' : 'points'}`;

const withSign = new Intl.NumberFormat('fr-FR', {
	maximumFractionDigits: 2,
	signDisplay: 'exceptZero'
});
/** « +4 », « −1 ». */
export const signed = (value: number) => withSign.format(value).replace('-', '−');

/** Regroupe en gardant l'ordre d'apparition. */
export function groupBy<T>(items: T[], key: (item: T) => string): [string, T[]][] {
	const groups = new Map<string, T[]>();
	for (const item of items) {
		const name = key(item);
		groups.set(name, [...(groups.get(name) ?? []), item]);
	}
	return [...groups];
}
