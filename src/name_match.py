"""Composer-name matching: the functions of orch_compare.py (norm, split_name, compatible, invert, crosswalk) with a
manual table passed in and one change: when a surname has two or more compatible candidates the method is
'ambiguous' (orch_compare folds it into 'unmatched'). Both count as unmatched."""
import re
import unicodedata

import pandas as pd

PARTICLES = {"von", "van", "de", "di", "da", "y", "le", "la", "du", "der"}
SUFFIXES = {"jr", "jr.", "sr", "sr.", "ii", "iii"}


def norm(s):
    s = re.sub(r"\[[^\]]*\]", "", (s or "").replace("ß", "ss").replace("ẞ", "ss"))
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-z0-9,() -]", "", s.lower())
    return re.sub(r"\s+", " ", s).strip()


def split_name(name):
    n = norm(name)
    if "," not in n or "(" in n:
        return "", []
    sur, given = n.split(",", 1)
    return sur.strip(), [w for w in re.split(r"[ -]", given) if w and w not in PARTICLES]


def compatible(g1, g2):
    full1, full2 = {w for w in g1 if len(w) >= 3}, {w for w in g2 if len(w) >= 3}
    if full1 and full2 and (full1 <= full2 or full2 <= full1):
        return True
    return bool(g1 and g2 and len(g1[0]) >= 3 and len(g2[0]) >= 3 and g1[0][:3] == g2[0][:3])


def invert(label):
    """'First Last' -> 'Last, First' (suffixes Jr/Sr/II/III stay with the given names)."""
    if not isinstance(label, str) or "," in label:
        return label
    t = label.split()
    suf = []
    while t and t[-1].lower() in SUFFIXES:
        suf.insert(0, t.pop())
    if len(t) < 2:
        return label
    return f"{t[-1]}, {' '.join(t[:-1] + suf)}"


def crosswalk(names, canon, manual):
    """names: strings to match; canon: NY Phil canonical names; manual: {name: canonical or '-'}.
    Returns composer_raw, composer, method (manual / manual_none / exact / surname+given / ambiguous / unmatched)."""
    canon = pd.Series(pd.unique(canon))
    exact = {norm(c): c for c in canon}
    by_sur = {}
    for c in canon:
        s, g = split_name(c)
        if s:
            by_sur.setdefault(s, []).append((c, g))
    rows = []
    for n in pd.Series(pd.unique(names)):
        if n in manual:
            rows.append((n, manual[n] if manual[n] != "-" else n, "manual" if manual[n] != "-" else "manual_none"))
            continue
        if norm(n) in exact:
            rows.append((n, exact[norm(n)], "exact"))
            continue
        s, g = split_name(n)
        cands = [c for c, cg in by_sur.get(s, []) if compatible(g, cg)]
        rows.append((n, cands[0], "surname+given") if len(cands) == 1 else (n, n, "unmatched" if not cands else "ambiguous"))
    return pd.DataFrame(rows, columns=["composer_raw", "composer", "method"])
