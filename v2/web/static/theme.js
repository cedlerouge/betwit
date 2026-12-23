// Chargé avant l'affichage pour éviter un flash du mauvais thème.
(function () {
	var stored = null;
	try {
		stored = localStorage.getItem('theme');
	} catch (e) {
		/* stockage bloqué : on suit le système */
	}
	var dark = stored ? stored === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
	document.documentElement.dataset.theme = dark ? 'dark' : 'light';
	document
		.querySelector('meta[name="theme-color"]')
		.setAttribute('content', dark ? '#0f2126' : '#eef2f1');
})();
