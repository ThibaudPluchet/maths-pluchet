"""Empreintes (FNV-1a) des données des vrais sujets de l'évaluation bilan 4e E05, pour exos/4e-e05-eval.html.
Usage : python3 exclu_4e_e05.py <dossier des PDF découpés (sujets A, B et PAP de toutes les classes)>
Seules les empreintes sont collées dans la page (constante EXCLU) : aucun nombre des sujets n'y est lisible."""
import sys, os, re, subprocess, json

def fnv(s):
    h = 0x811c9dc5
    for b in s.encode('utf-8'):
        h ^= b; h = (h * 0x01000193) & 0xffffffff
    return '%08x' % h

keys = set(); d = sys.argv[1]
def f(x): return x.replace(',', '.')
def one(rx, t, k):
    m = re.search(rx, t); assert m, rx
    keys.add(k(*m.groups()))
for n in sorted(os.listdir(d)):
    if not (n.endswith('.pdf') and 'ELEVE' in n): continue
    t = subprocess.run(['pdftotext', '-layout', os.path.join(d, n), '-'], capture_output=True, text=True).stdout
    t = re.sub(r'\s+', ' ', re.sub(r'[\u202f\u2009\u00a0]', '', t).replace('−', '-')); pap = 'PAP' in n
    R = r'\(?(-?\d+(?:,\d+)?)\)?'
    q = re.findall(r'Calcule : ' + R + r' ?: ?' + R, t); assert len(q) == (1 if pap else 2), (n, q)
    for a, b in q: keys.add('q:%s|%s' % (f(a), f(b)))
    one(r'une aire de (\d+) ?cm', t, lambda a: 'sq:' + a)
    r = re.search(r'Encadre (.*?)entre deux', t)[1] + t.split('entre deux')[0][-60:]
    x = [int(z) for z in re.findall(r'\d{2}', r) if int(z) not in (49, 81)]; assert x, r; keys.update('en:%d' % z for z in x)
    one(r'pyramide à base (\w+)', t, lambda a: 'ar:' + a)
    one(r'Calcule : (\d+) ?- ?\((-\d+)\) ?- ?(\d+)', t, lambda a, b, c: 's:%s|%s|%s' % (a, b, c))
    one(r'Calcule : ' + R + ' ?× ?' + R + ' ?× ?' + R, t, lambda *a: 'p:' + '|'.join('%g' % z for z in sorted(float(f(z)) for z in a)))
    one(r'Développe : (-\d+)\((\d+)x ?- ?(\d+)\)', t, lambda a, b, c: 'd:%s|%s|-%s' % (a, b, c))
    for z in re.search(r'est premier\. Lequel ?\? ?(\d+) ?; ?(\d+) ?; ?(\d+)', t).groups(): keys.add('pm:' + z)
    raw = re.sub(r'\s+', ' ', subprocess.run(['pdftotext', os.path.join(d, n), '-'], capture_output=True, text=True).stdout.replace('−', '-'))
    a = re.search(r'Soustraire (\d+)', t)[1]; k = re.search(r'Multiplier le résultat par (-\d+)', t)[1]; u = re.search(r'Ajouter (\d+) fois', t)[1]
    m = re.search(r'Le multiplier par (\d+)', t)[1]; aj = re.search(r'Ajouter (\d+)\.', t)[1]; k2 = re.search(r'Multiplier le résultat par (\d+)', t)[1]
    keys.add('p1:%s|%s|%s' % (a, k, u)); keys.add('p2:%s|%s|%s' % (m, aj, k2))
    from math import gcd
    z = re.search(r'Factorise l.*? (\d+)x ?- ?(\d+)', t); g = gcd(int(z[1]), int(z[2])); keys.add('fa:%d|%d|%d' % (g, int(z[1]) // g, int(z[2]) // g))
    if not pap: one(r'b\) x2? ?2? ?\+ ?(\d+)x', t, lambda a: 'fb:' + a)
    g = t.split('Exercice 3')[1].split('Exercice 4')[0]; h = int(re.search(r'mesure (\d+) ?m', g)[1])
    L = sorted(set(map(int, re.findall(r'(?<![\d,])(\d+) ?m(?!\w)', g.split('Montre')[0])))); assert len(L) == 3, (n, L)
    for i in L[:2]:
        if i * i + h * h == L[2] ** 2: keys.add('tr:%d|%d' % (i, h))
        else: keys.add('co:%d|%d' % (h, i))
    m = re.search(r'sa longueur ?: (\d+) ?m de câble coûtent (\d+(?:,\d+)?)', g); keys.add('px:%s|%s' % (m[1], re.sub('0$', '', m[2])))
    one(r'Décompose (\d+) en', t, lambda a: 'dec:' + a)
    if not pap:
        m = re.search(r'divisible à la fois par ([^?]*)\?', t)[1]; keys.add('ba:' + '|'.join(re.findall(r'\d+', m)))
        a, b = map(int, re.search(r'compris entre (\d+) et (\d+) a exactement', t).groups())
        keys.update('td:%d' % z for z in range(a, b + 1) if sum(z % i == 0 for i in range(1, z + 1)) == 3)
print(len(keys), 'clés', file=sys.stderr)
print(' '.join(sorted(keys)), file=sys.stderr)
print(json.dumps(sorted(fnv(k) for k in keys)))
