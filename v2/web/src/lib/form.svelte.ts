import { ApiError } from '#lib/api.ts';

/** État d'un envoi : en cours, erreur générale, erreurs par champ. */
export class Form {
	busy = $state(false);
	error = $state('');
	fields = $state<Record<string, string[]>>({});

	/** Renvoie true si l'action a réussi. */
	async run(action: () => Promise<void>): Promise<boolean> {
		if (this.busy) return false;
		this.busy = true;
		this.error = '';
		this.fields = {};
		try {
			await action();
			return true;
		} catch (cause) {
			if (!(cause instanceof ApiError)) throw cause;
			this.error = cause.message;
			this.fields = cause.fields;
			return false;
		} finally {
			this.busy = false;
		}
	}
}
