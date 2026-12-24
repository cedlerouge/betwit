import { load as fetchApi } from '#lib/api.ts';

/** Réglages du serveur ; une valeur vide reste à compléter. */
export type Legal = { publisher: string; contact: string; host: string; email_provider: string };

export const loadLegal = async () => ({ legal: await fetchApi<Legal>('legal/') });
