/** Renseigné à la construction (voir README) : le dépôt est public. */
const value = (text: string | undefined) => text?.trim() || undefined;

export const legal = {
	/** Facultatif : un particulier peut rester anonyme auprès du public. */
	publisher: value(import.meta.env.VITE_LEGAL_PUBLISHER),
	contact: value(import.meta.env.VITE_LEGAL_CONTACT),
	/** Nom, adresse et téléphone. */
	host: value(import.meta.env.VITE_LEGAL_HOST),
	emailProvider: value(import.meta.env.VITE_LEGAL_EMAIL_PROVIDER)
};
