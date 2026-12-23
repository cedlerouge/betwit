import { error } from '@sveltejs/kit';

const OFFLINE = 'Connexion au serveur impossible. Vérifiez votre réseau, puis réessayez.';
const UNEXPECTED = 'Le serveur a rencontré un problème. Réessayez dans un instant.';

export class ApiError extends Error {
	constructor(
		/** 0 si le serveur n'a pas répondu. */
		readonly status: number,
		message: string,
		readonly fields: Record<string, string[]> = {}
	) {
		super(message);
	}
}

/** Traduit les différentes formes d'erreur de l'API en un message et des champs. */
export function parseError(status: number, body: unknown): ApiError {
	if (status >= 500) return new ApiError(status, UNEXPECTED);
	if (Array.isArray(body)) return new ApiError(status, body.join(' '));
	if (body && typeof body === 'object') {
		const { detail, non_field_errors, ...rest } = body as Record<string, unknown>;
		if (typeof detail === 'string') return new ApiError(status, detail);
		const fields: Record<string, string[]> = {};
		for (const [name, messages] of Object.entries(rest)) {
			fields[name] = Array.isArray(messages) ? messages.flat().map(String) : [String(messages)];
		}
		const general = Array.isArray(non_field_errors) ? non_field_errors.join(' ') : '';
		return new ApiError(status, general, fields);
	}
	return new ApiError(status, UNEXPECTED);
}

function csrfToken(): string | undefined {
	return document.cookie.match(/(?:^|; )csrftoken=([^;]+)/)?.[1];
}

async function send(path: string, init?: RequestInit): Promise<Response> {
	try {
		return await fetch(`/api/${path}`, init);
	} catch {
		throw new ApiError(0, OFFLINE);
	}
}

export async function api<T = void>(method: string, path: string, body?: unknown): Promise<T> {
	const headers: Record<string, string> = {};
	if (method !== 'GET') {
		if (!csrfToken()) await send('auth/csrf/');
		headers['X-CSRFToken'] = csrfToken() ?? '';
	}
	if (body !== undefined) headers['Content-Type'] = 'application/json';

	const response = await send(path, {
		method,
		headers,
		body: body === undefined ? undefined : JSON.stringify(body)
	});
	const isJson = response.headers.get('content-type')?.includes('json');
	const data = isJson ? await response.json() : undefined;
	if (!response.ok) throw parseError(response.status, data);
	return data as T;
}

export const get = <T>(path: string) => api<T>('GET', path);

/** Lecture depuis une fonction `load` : un échec affiche la page d'erreur. */
export async function load<T>(path: string): Promise<T> {
	try {
		return await get<T>(path);
	} catch (cause) {
		if (cause instanceof ApiError) error(cause.status || 503, cause.message);
		throw cause;
	}
}
