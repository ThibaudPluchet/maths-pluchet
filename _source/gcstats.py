#!/usr/bin/env python3
"""Copie chiffrée des statistiques GoatCounter, lue par outils/stats.html.

Certains navigateurs (bloqueur uBlock imposé sur les PC du collège) refusent les appels à goatcounter.com
faits depuis une page : la page des statistiques lit donc cette copie, rangée sur le site lui-même.

Lancé par .github/workflows/stats.yml (toutes les 3 heures en journée). La clé d'API GoatCounter
(secret GitHub GC_TOKEN, droit « Read statistics ») sert aussi à chiffrer le fichier : seule la page
où cette même clé a été collée peut le lire.

Usage : GC_TOKEN=… python3 _source/gcstats.py outils/tableau.bin
"""
import base64, datetime as dt, gzip, hashlib, json, os, sys, time, urllib.parse, urllib.request
from zoneinfo import ZoneInfo
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

SITE = 'https://thibaudpluchet.goatcounter.com'
TZ = ZoneInfo('Europe/Paris')
TOKEN = os.environ['GC_TOKEN'].strip()
OUT = sys.argv[1]

last = [0.0]
def api(path, params):
    for tries in range(6):
        wait = last[0] + 1.2 - time.time()
        if wait > 0: time.sleep(wait)
        last[0] = time.time()
        req = urllib.request.Request(SITE + '/api/v0' + path + '?' + urllib.parse.urlencode(params),
                                     headers={'Authorization': 'Bearer ' + TOKEN, 'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=60) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (401, 403): sys.exit('Clé GoatCounter refusée (GC_TOKEN) : ' + str(e.code))
            # GoatCounter répond parfois 404 « not found » par erreur : on réessaie avant d'abandonner
            if e.code not in (404, 429) and e.code < 500 or (e.code == 404 and tries == 5):
                body = e.read().decode('utf-8', 'replace')[:300]
                sys.exit(f'GoatCounter {path} : erreur {e.code} {body} (paramètres {params})')
        except urllib.error.URLError: pass
        time.sleep(3 * (tries + 1))
    sys.exit('GoatCounter ne répond pas')

def hour_iso(d):  # début d'heure, en UTC, comme la page
    return d.astimezone(dt.timezone.utc).replace(minute=0, second=0, microsecond=0).strftime('%Y-%m-%dT%H:%M:%SZ')

def span(a, b):  # a, b : dates (jours locaux), b inclus
    start = dt.datetime.combine(a, dt.time(), TZ)
    end = min(dt.datetime.combine(b + dt.timedelta(days=1), dt.time(), TZ), dt.datetime.now(TZ) + dt.timedelta(hours=1))
    return {'start': hour_iso(start), 'end': hour_iso(end)}

today = dt.datetime.now(TZ).date()
rentree = dt.date(today.year if today.month >= 9 else today.year - 1, 9, 1)
first = rentree - dt.timedelta(days=60)   # marge pour comparer avec la période précédente

# toutes les pages et tous les documents, jour par jour (avec le détail heure par heure)
hits, ids = [], []
for _ in range(30):
    p = dict(span(first, today), limit=100)
    if ids: p['exclude_paths'] = ','.join(map(str, ids))
    j = api('/stats/hits', p)
    hits += j.get('hits') or []; ids += [h['path_id'] for h in j.get('hits') or []]
    if not j.get('more'): break
paths = []
for h in hits:
    days = {}
    for s in h.get('stats') or []:
        if not s.get('daily'): continue
        hr = {str(i): v for i, v in enumerate(s.get('hourly') or []) if v}
        days[s['day']] = [s['daily'], hr]
    if days:
        paths.append({'id': h.get('path_id'), 'p': h.get('path'), 't': h.get('title') or '', 'e': bool(h.get('event')), 'd': days})

# appareils, systèmes, navigateurs : pour chaque période proposée par la page
periods = {'today': (today, today), 'yesterday': (today - dt.timedelta(days=1),) * 2,
           '7': (today - dt.timedelta(days=6), today), '30': (today - dt.timedelta(days=29), today), 'rentree': (rentree, today)}
dev = {}
for k, (a, b) in periods.items():
    sp = span(a, b)
    dev[k] = {n: (api('/stats/' + n, sp).get('stats') or []) for n in ('sizes', 'systems', 'browsers')}

data = {'at': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'rentree': rentree.isoformat(), 'paths': paths, 'dev': dev}
raw = gzip.compress(json.dumps(data, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode(), mtime=0)
# ne rien réécrire si les chiffres n'ont pas changé (évite un commit inutile)
digest = hashlib.sha256(json.dumps({k: v for k, v in data.items() if k != 'at'}, sort_keys=True).encode()).hexdigest()
try:
    if open(OUT + '.sha', encoding='ascii').read().strip() == digest:
        print('Statistiques inchangées'); sys.exit(0)
except FileNotFoundError: pass
key = hashlib.sha256(('maths-pluchet-stats|' + TOKEN).encode()).digest()
iv = os.urandom(12)
open(OUT, 'wb').write(iv + AESGCM(key).encrypt(iv, raw, None))
open(OUT + '.sha', 'w', encoding='ascii').write(digest + '\n')
print(f'{len(paths)} chemins, {sum(len(p["d"]) for p in paths)} jours-chemins, {os.path.getsize(OUT)} octets')
