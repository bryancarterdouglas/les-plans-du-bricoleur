/* Gueule de Loup : mise en cache pour l'utilisation hors ligne.
   Changer VERSION à chaque mise à jour du site pour forcer le rafraîchissement. */
const VERSION = 'lpb-v122';
const DWG = 'lpb-dwg-1';   // lecteur DWG (8 Mo), gardé après le premier DWG même quand l'appli change. Changer ce nom si le dossier dwg/ change.
const SHELL = ['./', 'index.html', 'manifest.webmanifest', 'icon-192.png', 'icon-512.png', 'hero-icon.webp', 'confidentialite.html', 'licence.html', 'historique.html', 'fond-ecran.html', 'fonds/fond-anime-loup.webp', 'plans/caisse-modulable-ouverte.webp', 'plans/caisse-modulable-fermee.webp',
  'titres/meuble.webp', 'titres/meuble-panne.webp', 'titres/meuble-off.webp', 'titres/garde.webp', 'titres/garde-panne.webp', 'titres/garde-off.webp', 'titres/outils.webp', 'titres/outils-panne.webp', 'titres/outils-off.webp', 'titres/soudure.webp', 'titres/soudure-panne.webp', 'titres/soudure-off.webp', 'titres/dessin.webp', 'titres/dessin-panne.webp', 'titres/dessin-off.webp', 'titres/marque.webp', 'titres/marque-panne.webp', 'titres/marque-off.webp', 'titres/marque-yeux.webp', 'titres/neige1.webp', 'titres/neige2.webp', 'titres/neige3.webp'];

self.addEventListener('install', function (e) {
  e.waitUntil(caches.open(VERSION).then(function (c) { return c.addAll(SHELL); }).then(function () { return self.skipWaiting(); }));
});
self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (ks) {
    return Promise.all(ks.filter(function (k) { return k !== VERSION && k !== DWG; }).map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});
self.addEventListener('fetch', function (e) {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.pathname.indexOf('/api/') >= 0) return; // envoi des plans : jamais en cache (ni ici ni sur le Pi)
  if (url.pathname.endsWith('.mp4')) return; // vidéos : lues directement sur le réseau, pas gardées en mémoire
  // Lecteur DWG : la copie gardée d'abord (gros fichiers), sinon le réseau
  if (url.origin === self.location.origin && url.pathname.indexOf('/dwg/') >= 0) {
    e.respondWith(caches.open(DWG).then(function (c) {
      return c.match(req).then(function (hit) {
        return hit || fetch(req).then(function (r) { if (r.ok) c.put(req, r.clone()); return r; });
      });
    }));
    return;
  }
  // Page : réseau d'abord (pour recevoir les mises à jour), sinon la copie gardée
  if (req.mode === 'navigate') {
    e.respondWith(fetch(req).then(function (r) {
      /* seule la page de l'appli est gardée (pas /admin, ni une page d'erreur) */
      if (r.ok && /\/(index\.html)?$/.test(url.pathname)) { const copy = r.clone(); caches.open(VERSION).then(function (c) { c.put('index.html', copy); }); }
      return r;
    }).catch(function () { return caches.match('index.html'); }));
    return;
  }
  // Reste (icônes, polices) : la copie gardée tout de suite, rafraîchie en arrière-plan
  e.respondWith(caches.match(req).then(function (hit) {
    const net = fetch(req).then(function (r) {
      if (r && (r.ok || r.type === 'opaque')) { const copy = r.clone(); caches.open(VERSION).then(function (c) { c.put(req, copy); }); }
      return r;
    }).catch(function () { return hit; });
    return hit || net;
  }));
});
