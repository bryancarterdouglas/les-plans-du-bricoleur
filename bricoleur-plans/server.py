#!/usr/bin/env python3
# © 2026 Bryan-Carter Douglas. Licence GNU GPL version 3 (fichier LICENSE).
"""Serveur des Plans du bricoleur : sert le site (dossier www) et reçoit les plans envoyés.
Aucune dépendance : Python 3 seulement.
  Lancer :  python3 server.py   (le mot de passe est créé dans data/admin_token.txt ; ou ADMIN_TOKEN=... pour le choisir)
  Voir les plans reçus :  http://<adresse>/admin
  Statistiques :          http://<adresse>/api/stats?token=un-mot-de-passe-long
Les plans sont gardés dans data/plans.jsonl (une ligne par plan). Ni adresse IP ni nom n'est enregistré.
"""
import json, os, re, time, hmac, math, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from collections import defaultdict, deque

HERE = os.path.dirname(os.path.abspath(__file__))
WWW = os.path.join(HERE, 'www')
DATA = os.path.join(HERE, 'data')
FILE = os.path.join(DATA, 'plans.jsonl')
PORT = int(os.environ.get('PORT', '8088'))
TOKEN = os.environ.get('ADMIN_TOKEN', '')
TOKEN_FILE = os.path.join(DATA, 'admin_token.txt')
MAX_BODY = 8 * 1024
LIMIT, WINDOW = 40, 3600           # 40 plans par heure et par appareil réseau (compteur en mémoire seulement)
LIMIT_PROXY = 400                   # quand tout arrive par Tailscale Funnel sans adresse d'origine : compteur commun, plus large
LIMIT_ALL = 600                     # plafond pour tout le monde réuni, par heure (même si quelqu'un change d'adresse à chaque envoi)
MAX_FILE = 20 * 1024 * 1024         # plans.jsonl plafonné à 20 Mo : le disque du Pi ne peut pas être rempli
MAX_NUM = 1e6                       # plus grande valeur acceptée (mm, kg/m³, MPa…)
AUTH_FAILS, AUTH_WINDOW = 10, 600   # 10 mauvais mots de passe par 10 minutes, puis attente
PROXIES = ('127.', '::1', '::ffff:127.', '10.', '172.', '192.168.', '100.')   # Umbrel, Docker, Tailscale : seuls ces relais peuvent donner l'adresse d'origine
ORIGINS = {'https://bryancarterdouglas.github.io'}   # l'appli publiée sur GitHub a le droit d'envoyer ses plans ici
os.makedirs(DATA, exist_ok=True)
if not TOKEN:                                   # pas de mot de passe donné : on en crée un, gardé dans data/admin_token.txt
    if os.path.exists(TOKEN_FILE):
        TOKEN = open(TOKEN_FILE).read().strip()
    else:
        import secrets
        TOKEN = secrets.token_urlsafe(18)
        with open(TOKEN_FILE, 'w') as f: f.write(TOKEN + '\n')
        try: os.chmod(TOKEN_FILE, 0o600)
        except OSError: pass
hits = defaultdict(deque)
hits_all = deque()
fails = defaultdict(deque)
lock = threading.Lock()
ID_RE = re.compile(r'^[a-z0-9]{6,40}$')
SAFE_VAL = re.compile(r'^[0-9A-Za-z .:,_\-+/]{0,40}$')
SAFE_T = re.compile(r'[^0-9A-Za-z:.\-+TZ ]')
KEYS = {'L','W','H','e','d','sec','lgP','lgA','lgB','lgT','lgO','frP','frA','frB','frT','frO','bar','kerf','levels','shelves','shelfE','shelfPos','zb','mat','metal','mDens','mE','mRe','adj','topPlate','fill','fillN','closed','clad','cladMat','cladPos','plPos','upOn','Hu','Wu','levU','feet','asm','wheelH','cells','zlist','slope','H2','color','woodC','drStyle','drGuide','drFix','drRail','c1','c2','c3','c4','drH','drHList','doorPos','doorType','lock','adjN','wallOn','wallH','wallHoles','wallT','acPanel','acRoll','acVise','rim','handle','wheelType','teleR'}

def seen_ids():
    ids = set()
    if os.path.exists(FILE):
        with open(FILE, encoding='utf-8') as f:
            for ln in f:
                try: ids.add(json.loads(ln)['id'])
                except Exception: pass
    return ids

def no_nan(c): raise ValueError(c)

SEEN = seen_ids()

def clean(d):
    """Valide et nettoie un plan reçu ; renvoie None s'il est refusé."""
    if not isinstance(d, dict): return None
    pid, model, v = d.get('id'), d.get('model'), d.get('v')
    if not (isinstance(pid, str) and ID_RE.match(pid)): return None
    if not (isinstance(model, str) and re.match(r'^[a-z0-9\-]{1,40}$', model)): return None
    if not isinstance(v, dict): return None
    out = {}
    for k, val in v.items():
        if k not in KEYS: continue
        if k in ('zlist', 'drHList') and not (isinstance(val, str) and re.match(r'^[0-9 ]{0,40}$', val)): continue      # hauteurs seulement
        if isinstance(val, bool): out[k] = val
        elif isinstance(val, (int, float)):
            if not math.isfinite(val) or abs(val) > MAX_NUM: return None      # NaN, infini ou valeur absurde : plan refusé
            out[k] = val
        elif isinstance(val, str) and SAFE_VAL.match(val): out[k] = val
    if not out: return None
    return {'id': pid, 'model': model, 'v': out, 'client_t': SAFE_T.sub('', str(d.get('t', ''))[:30]), 'received': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}

ADMIN_HTML = """<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Plans reçus</title>
<style>body{font:15px system-ui,sans-serif;max-width:900px;margin:20px auto;padding:0 14px;background:#0f1115;color:#e8ecf2}input,button{font:inherit;padding:8px 10px;border-radius:8px;border:1px solid #3a4452;background:#161c24;color:inherit}button{background:#ff7a1a;color:#111;border-color:#ff7a1a;cursor:pointer}
table{border-collapse:collapse;width:100%;margin-top:14px}td,th{padding:6px 8px;border-bottom:1px solid #2a3340;text-align:left;font-size:14px}h1{font-size:22px}.m{opacity:.7}</style>
<h1>Plans reçus</h1><p><input id="t" type="password" placeholder="Mot de passe administrateur" size="28"> <button id="go">Afficher</button></p><div id="o"></div>
<script>
const $=id=>document.getElementById(id);
async function load(){
 const r=await fetch('/api/plans',{headers:{Authorization:'Bearer '+$('t').value}});if(!r.ok){$('o').textContent='Mot de passe refusé.';return}
 const rows=await r.json();sessionStorage.setItem('tk',$('t').value);
 const by={};rows.forEach(x=>by[x.model]=(by[x.model]||0)+1);
 const esc=s=>String(s).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
 $('o').innerHTML='<p><b>'+rows.length+'</b> plan(s) reçu(s). '+Object.entries(by).sort((a,b)=>b[1]-a[1]).map(e=>esc(e[0])+' : '+e[1]).join(' · ')+'</p>'+
 '<p><button id="dl">Télécharger tout (JSON)</button></p><table><tr><th>Date</th><th>Modèle</th><th>L×P×H (mm)</th><th>Tube</th></tr>'+
 rows.slice().reverse().map(x=>'<tr><td class="m">'+esc((x.received||'').slice(0,10))+'</td><td>'+esc(x.model)+'</td><td>'+esc(x.v.L)+' × '+esc(x.v.W)+' × '+esc(x.v.H)+'</td><td>'+esc(x.v.lgA?('pieds '+x.v.lgA+'×'+x.v.lgB+'×'+x.v.lgT+' / cadres '+x.v.frA+'×'+x.v.frB+'×'+x.v.frT):(x.v.sec||''))+'</td></tr>').join('')+'</table>';
 $('dl').onclick=()=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(rows,null,1)],{type:'application/json'}));a.download='plans-recus.json';a.click()};}
$('go').onclick=load;$('t').onkeydown=e=>{if(e.key==='Enter')load()};
const k=sessionStorage.getItem('tk');if(k){$('t').value=k;load()}
</script></html>"""

def client_key(h):
    """Adresse à compter : celle donnée par le dernier relais de confiance (Umbrel, Tailscale), jamais celle écrite par le visiteur."""
    ip = h.client_address[0]
    if ip.startswith(PROXIES):
        fwd = [x.strip() for x in (h.headers.get('X-Forwarded-For', '') or '').split(',') if x.strip()]
        if fwd: return fwd[-1], True         # la dernière adresse est ajoutée par le relais lui-même
        return ip, False
    return ip, True

def allow(store, key, limit, window, now):
    q = store[key]
    while q and now - q[0] > window: q.popleft()
    return len(q) < limit

class H(SimpleHTTPRequestHandler):
    timeout = 15                                          # une connexion muette est coupée après 15 s
    def __init__(self, *a, **k): super().__init__(*a, directory=WWW, **k)
    def list_directory(self, path):                       # pas de liste des fichiers d'un dossier
        self.send_error(404); return None
    def log_message(self, *a): pass                      # pas de journal des visiteurs
    def end_headers(self):
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        p0 = urlparse(getattr(self, 'path', '')).path   # requête illisible : pas encore d'adresse
        if p0 == '/admin' or p0.startswith('/api/'):
            self.send_header('X-Frame-Options', 'DENY')
            self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'")
        if getattr(self, 'path', '').split('?')[0] in ('/sw.js', '/index.html', '/'): self.send_header('Cache-Control', 'no-cache')
        o = (getattr(self, 'headers', None) or {}).get('Origin', '')
        if o in ORIGINS and p0 in ('/api/ping', '/api/plans'):
            self.send_header('Access-Control-Allow-Origin', o); self.send_header('Vary', 'Origin')
        if p0.startswith('/api/'): self.send_header('Cache-Control', 'no-store')
        super().end_headers()
    def do_OPTIONS(self):
        # autorisation demandée par le navigateur avant l'envoi d'un plan depuis l'appli sur GitHub
        if urlparse(self.path).path != '/api/plans' or self.headers.get('Origin', '') not in ORIGINS:
            self.send_response(403); self.send_header('Content-Length', '0'); self.end_headers(); return
        self.send_response(204)
        self.send_header('Access-Control-Allow-Methods', 'POST'); self.send_header('Access-Control-Allow-Headers', 'Content-Type'); self.send_header('Access-Control-Max-Age', '86400')
        self.send_header('Content-Length', '0'); self.end_headers()
    def js(self, code, obj):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code); self.send_header('Content-Type', 'application/json; charset=utf-8'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def admin(self):
        """Mot de passe : en-tête « Authorization: Bearer … » (page /admin) ou ?token=… (adresse de statistiques)."""
        a = self.headers.get('Authorization', '') or ''
        q = a[7:].strip() if a.startswith('Bearer ') else parse_qs(urlparse(self.path).query).get('token', [''])[0]
        return bool(TOKEN) and hmac.compare_digest(q.encode(), TOKEN.encode())
    def do_HEAD(self):
        if '%00' in self.path: return self.send_error(404)
        return super().do_HEAD()
    def do_GET(self):
        path = urlparse(self.path).path
        if path == '/api/ping': return self.js(200, {'ok': True})
        if path == '/admin':
            b = ADMIN_HTML.encode()
            self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b); return
        if path in ('/api/plans', '/api/stats'):
            key, _ = client_key(self); now = time.time()
            with lock:
                if not allow(fails, key, AUTH_FAILS, AUTH_WINDOW, now) or not allow(fails, '*', AUTH_FAILS * 5, AUTH_WINDOW, now):
                    return self.js(429, {'error': 'trop d\'essais, attends 10 minutes'})
                if not self.admin():
                    fails[key].append(now); fails['*'].append(now)
                    return self.js(403, {'error': 'refusé'})
            rows = []
            if os.path.exists(FILE):
                with open(FILE, encoding='utf-8') as f:
                    for ln in f:
                        try: rows.append(json.loads(ln, parse_constant=no_nan))   # ancienne ligne avec NaN : ignorée
                        except Exception: pass
            if path == '/api/plans': return self.js(200, rows)
            by = defaultdict(int)
            for r in rows: by[r['model']] += 1
            return self.js(200, {'total': len(rows), 'par_modele': dict(sorted(by.items(), key=lambda x: -x[1]))})
        if '%00' in path: return self.send_error(404)
        return super().do_GET()
    def do_POST(self):
        if urlparse(self.path).path != '/api/plans': return self.js(404, {'error': 'introuvable'})
        key, known = client_key(self); now = time.time()
        lim = LIMIT if known else LIMIT_PROXY
        with lock:
            while hits_all and now - hits_all[0] > WINDOW: hits_all.popleft()
            if not allow(hits, key, lim, WINDOW, now) or len(hits_all) >= LIMIT_ALL:
                return self.js(429, {'error': 'trop de plans, réessaie plus tard'})
        try: n = int(self.headers.get('Content-Length', '0'))
        except ValueError: n = 0
        if n <= 0 or n > MAX_BODY: return self.js(413, {'error': 'taille refusée'})
        try: plan = clean(json.loads(self.rfile.read(n)))
        except Exception: plan = None
        if not plan: return self.js(400, {'error': 'plan invalide'})
        with lock:
            hits[key].append(now); hits_all.append(now)
            if plan['id'] not in SEEN:
                if os.path.exists(FILE) and os.path.getsize(FILE) > MAX_FILE: return self.js(507, {'error': 'stockage plein'})
                with open(FILE, 'a', encoding='utf-8') as f: f.write(json.dumps(plan, ensure_ascii=False, allow_nan=False) + '\n')
                SEEN.add(plan['id'])
        return self.js(200, {'ok': True})

if __name__ == '__main__':
    print('Page des plans reçus : /admin  (mot de passe dans data/admin_token.txt si ADMIN_TOKEN n\'est pas défini)')
    print('Site sur http://0.0.0.0:%d' % PORT)
    class Srv(ThreadingHTTPServer):
        daemon_threads = True
        def handle_error(self, request, client_address):   # visiteur parti ou connexion coupée : rien à signaler
            import sys
            if isinstance(sys.exc_info()[1], (BrokenPipeError, ConnectionResetError, TimeoutError)): return
            super().handle_error(request, client_address)
    Srv(('0.0.0.0', PORT), H).serve_forever()
