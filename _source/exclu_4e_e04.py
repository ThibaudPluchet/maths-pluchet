"""Empreintes (FNV-1a) des données des vrais sujets de l'évaluation bilan 4e E04, pour exos/4e-e04-eval.html.
Usage : python3 exclu_4e_e04.py <dossier des PDF découpés (sujets A, B et PAP de toutes les classes)>
Seules les empreintes sont collées dans la page (constante EXCLU) : aucun nombre des sujets n'y est lisible."""
import sys, os, re, subprocess, json

def fnv(s):
    h = 0x811c9dc5
    for b in s.encode('utf-8'):
        h ^= b; h = (h * 0x01000193) & 0xffffffff
    return '%08x' % h

keys = set(); d = sys.argv[1]
def f(x): return x.replace(',', '.').replace('(', '').replace(')', '')
def one(rx, t, k, need=True):
    m = re.search(rx, t)
    if m: keys.add(k(*m.groups()))
    else: assert not need, rx
for n in sorted(os.listdir(d)):
    if not (n.endswith('.pdf') and 'ELEVE' in n): continue
    t = subprocess.run(['pdftotext', '-layout', os.path.join(d, n), '-'], capture_output=True, text=True).stdout
    t = re.sub(r'\s+', ' ', re.sub(r'[\u202f\u2009\u00a0]', '', t).replace('−', '-')); pap = 'PAP' in n
    R = r'(\(?-?\d+(?:,\d+)?\)?)'
    q = re.findall(r'Calcule : ' + R + r' ?: ?' + R, t); assert len(q) == (1 if pap else 2), (n, q)
    for a, b in q: keys.add('q:%s|%s' % (f(a), f(b)))
    r = [int(x) for x in re.findall(r'(?<![\d,])(\d{2,3})(?![\d,])', t.split('Combien d')[0].split('justifier')[1])]
    keys.update('sq:%d' % x for x in r if x in (121, 144, 100, 81, 64, 49)); keys.update('en:%d' % x for x in r)
    one(r'pyramide à base (\w+)', t, lambda a: 'ar:' + a)
    one(r'Calcule : (-\d+) ?- ?\((-\d+)\) ?\+ ?(\d+)', t, lambda a, b, c: 's:%s|%s|%s' % (a, b, c))
    one(r'Calcule : \((-\d+)\) ?× ?\((-\d+)\) ?× ?\((-\d+)\)', t, lambda *a: 'p:' + '|'.join(map(str, sorted(map(int, a)))))
    one(r'Développe : (\d+)\((\d+)x ?- ?(\d+)\)', t, lambda a, b, c: 'd:%s|%s|-%s' % (a, b, c))
    one(r'premiers compris entre (\d+) et (\d+)', t, lambda a, b: 'pm:%s-%s' % (a, b))
    a = re.search(r'Soustraire (\d+)', t)[1]; k = re.search(r'Multiplier le résultat par (-\d+)', t)[1]; p = re.search(r'Le multiplier par (\d+)', t)[1]
    c = re.search(r'le programme 2 donne (\d+)x ?\+ ?(\d+)', t); assert c[1] == p
    aj = [x for x in re.findall(r'Ajouter (\d+)', t) if x != c[2]]; assert len(aj) == 1
    keys.add('p1:-%s|%s|%s' % (a, k, aj[0])); keys.add('p2:%s|%s' % c.groups())
    g = t.split('Exercice 3')[1].split('Exercice 4')[0]; L = list(map(int, re.findall(r'(?<![\d,])(\d+) ?m(?!\w)', g)))
    AC = int(re.search(r'mesure (\d+) ?m', g)[1]); m = re.search(r'longueur ?: (\d+) ?m .*?coûtent (\d+)', g); f3 = [x for x in L if x not in (AC, int(m[1]))]; f3 = sorted(set(f3)); assert len(f3) == 3, (n, L)
    for i in f3:
        for j in f3:
            if i != j and i * i + j * j == AC * AC: keys.add('tr:%d|%d' % (i, j))
        keys.add('co:%d|%d' % (AC, i))
    keys.add('px:%s|%s' % m.groups())
    raw = re.sub(r'\s+', ' ', subprocess.run(['pdftotext', os.path.join(d, n), '-'], capture_output=True, text=True).stdout)
    s, l = re.search(r'(\d+) ?[€C] par kilogramme, ?plus (\d+) ?[€C] de livraison', raw).groups()   # le signe € est extrait « C »
    for b in range(5, 20): keys.add('t:%d|%s|%s' % (b, s, l))
    one(r'Décompose (\d+) en', t, lambda a: 'dec:' + a)
    if not pap:
        for x in re.findall(r'(?:aire|périmètre) de (\d+)', t): keys.add('ca:%d' % (round(int(x) ** .5) if int(x) in (196, 225) else int(x) // 4))
        m = re.search(r'pour produit (-?\d+) et pour somme (-?\d+)', t); m2 = re.search(r'pour somme (-?\d+) et pour produit (-?\d+)', t)
        keys.add('sp:%s|%s' % (m.groups() if m else (m2[2], m2[1])))
print(len(keys), 'clés', file=sys.stderr)
for k in sorted(keys): print(k, file=sys.stderr, end='  ')
print(json.dumps(sorted(fnv(k) for k in keys)))
