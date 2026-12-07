"""Empreintes (FNV-1a) des données des vrais sujets de l'évaluation 4e E03 (N13-N14), pour exos/4e-e03-eval.html.
Usage : python3 exclu_4e_e03.py <dossier des PDF découpés (sujets A, B et PAP de toutes les classes)>
Seules les empreintes sont collées dans la page (constante EXCLU) : aucun nombre des sujets n'y est lisible."""
import sys, os, re, subprocess, json, math

def fnv(s):
    h = 0x811c9dc5
    for b in s.encode('utf-8'):
        h ^= b; h = (h * 0x01000193) & 0xffffffff
    return '%08x' % h

def txt(f):
    t = subprocess.run(['pdftotext', f, '-'], capture_output=True, text=True).stdout
    return re.sub(r'[   ]', '', t).replace('−', '-')

def n(s): return int(re.sub(r'\s', '', s))
NB = r'(\d[\d ]*\d|\d)'
keys = set()
d = sys.argv[1]
for f in sorted(os.listdir(d)):
    if not (f.endswith('.pdf') and 'ELEVE' in f): continue
    t = txt(os.path.join(d, f)); t1 = re.sub(r'\s+', ' ', t)
    for m in re.finditer(NB + r' est divisible par 4', t1): keys.add('d4:%d' % n(m.group(1)))
    for m in re.finditer(r'\(-(\d+)\) × \(-(\d+)\) est divisible par 9', t1): keys.add('p9:' + '|'.join(sorted([m.group(1), m.group(2)])))
    for m in re.finditer(NB + r' est divisible par 3\.', t1): keys.add('d3:%d' % n(m.group(1)))
    for m in re.finditer(r'(\d+) [^.\d]*? en rangées', t1): keys.add('div:%d' % n(m.group(1)))
    for m in re.finditer(r'On pose A = (-?\d+) - \(-(\d+)\) et B = -(\d+) \+ (\d+)', t1):
        a1, b1, c1, d1 = map(int, m.groups()); keys.add('pr:%d-%d' % (a1 + b1, d1 - c1))
    for m in re.finditer(r'Le nombre (\d+) est-il un nombre premier', t1): keys.add('pq:' + m.group(1))
    for m in re.finditer(r'Décompose ' + NB + ' en produit', t1): keys.add('dec:%d' % n(m.group(1)))
    for m in re.finditer(r'N = ((?:\d+ × )+\d+)', t1): keys.add('facN:' + 'x'.join(m.group(1).split(' × ')))
    for m in re.finditer(r'compris entre (\d+) et (\d+)\. Indice 2\. Il est divisible par (\d+) et par (\d+)', t1):
        keys.add('code:%s-%s:%s-%s' % m.groups())
print(len(keys), 'clés', file=sys.stderr)
for k in sorted(keys): print(k, file=sys.stderr)
print(json.dumps(sorted(fnv(k) for k in keys)))
