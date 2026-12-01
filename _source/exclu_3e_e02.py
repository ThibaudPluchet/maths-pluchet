"""Empreintes des questions des sujets de l'évaluation commune 3e E02 (N12 tableau, N13 graphique, N14 calcul d'antécédents, 40 min).

Usage : python3 _source/exclu_3e_e02.py <PDF de tous les sujets : A, B et PAP de chaque classe, corrigés (PROF)>...
Affiche le tableau JSON d'empreintes FNV-1a à coller dans la constante EXCLU de exos/3e-e02-eval.html.
Clés (nombres entiers, ou avec une virgule décimale) :
  tab:<v1>;<v2>;…;<v8>           ligne f(x) d'un tableau de valeurs (exercice 2)
  crb:<x0>|<x1>|<f(0)>            courbe de l'exercice 3 : intervalle de définition et ordonnée à l'origine lue
  lin:<m>|<p>|<b>                 antécédent de b par x ↦ mx + p (exercice 4 a et b, avec m négatif pour p − mx)
  pb:<a>|<c>|<d>                  problème : formule A à a € l'unité, formule B : c n + d
  eq:<A>|<B>                      équation du bonus ramenée à A x = B (A > 0, fraction simplifiée)
"""
import json, re, subprocess, sys
from fractions import Fraction as F
from math import gcd

def fnv(s):
    h = 0x811c9dc5
    for ch in s.encode("utf-8"):
        h ^= ch; h = (h * 0x01000193) & 0xffffffff
    return "%08x" % h

def n(x):
    v = F(str(x).replace(" ", "").replace(",", ".").replace("−", "-"))
    return str(v.numerator) if v.denominator == 1 else ("%g" % float(v)).replace(".", ",")

def lin(s):
    """Expression affine en x écrite comme dans les sujets : 3x-4, 5-3x, 2(x+3)-x, 7-(2x+1)."""
    s = s.replace(" ", "").replace("−", "-")
    s = re.sub(r"(\d)\(", r"\1*(", s).replace("x", "*X").replace("(*X", "(X").replace("-*X", "-X").replace("+*X", "+X")
    if s.startswith("*X"): s = s[1:]
    class L:
        def __init__(s_, a, b): s_.a, s_.b = F(a), F(b)
        def __add__(s_, o): o = o if isinstance(o, L) else L(0, o); return L(s_.a + o.a, s_.b + o.b)
        __radd__ = __add__
        def __sub__(s_, o): o = o if isinstance(o, L) else L(0, o); return L(s_.a - o.a, s_.b - o.b)
        def __rsub__(s_, o): return L(-s_.a, o - s_.b)
        def __mul__(s_, o): return L(s_.a * o, s_.b * o)
        __rmul__ = __mul__
        def __neg__(s_): return L(-s_.a, -s_.b)
    v = eval(s, {"X": L(1, 0)})
    return v if isinstance(v, L) else L(0, v)

def eqkey(e):
    g, d = e.split("=")
    l, r = lin(g), lin(d)
    A, B = l.a - r.a, r.b - l.b
    if A < 0: A, B = -A, -B
    q = B / A
    return "eq:%s|%s" % (q.denominator, q.numerator)

keys = set()
for path in sys.argv[1:]:
    t = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True).stdout.replace("−", "-").replace("−", "-")
    for line in t.splitlines():
        m = re.match(r"\s*f\s*\(x\)((?:\s+-?\d+){8})\s*$", line)
        if m: keys.add("tab:" + ";".join(m.group(1).split()))
    for x0, x1 in re.findall(r"compris entre (-?\d+) et (-?\d+)", t):
        m = re.search(r"f\s*\(0\)\s*=\s*(-?\d+(?:,\d+)?)", t[t.index("compris entre " + x0):])
        if m: keys.add("crb:%s|%s|%s" % (x0, x1, n(m.group(1))))
    for f, e, b in re.findall(r"([fg])\s*\(x\)\s*=\s*([-\dx +]+?)\.\s*Calcule l.antécédent de (-?\d+)", t):
        l = lin(e); keys.add("lin:%s|%s|%s" % (n(l.a), n(l.b), b))
    for mb in re.finditer(r"B\(n\)\s*=\s*(\d+)n\s*\+\s*(\d+)", t):
        ma = list(re.finditer(r"A\(n\)\s+(\d+)", t[:mb.start()]))
        if ma: keys.add("pb:%s|%s|%s" % (ma[-1].group(1), mb.group(1), mb.group(2)))
    i = t.find("Bonus")
    m = re.search(r"\n\s*([-\dx +()]+=[-\dx +()]+), donc", t[i:]) if i > -1 else None
    if m: keys.add(eqkey(m.group(1).strip()))
print(len(keys), "clés :", ", ".join("%s %d" % (k, sum(x.startswith(k) for x in keys)) for k in ("tab", "crb", "lin", "pb", "eq")), file=sys.stderr)
print(json.dumps(sorted(fnv(k) for k in keys)))
