# -*- coding: utf-8 -*-
"""Composer ranking lists side by side: tables for the page (rankings_pages.py).

  python src/rankings.py   ->  data/derived/rankings/*.csv, rankings_summary.json

Reads data/raw/rankings/ (not in the repository: other people's lists, copied by hand from the pages named in
rankings_pages.LISTS, and three lists counted from this site's own tables). Writes only what the page shows:
the rank of each featured composer in each list, the first 30 places of each list, how far lists of one kind
overlap, and the composer counts of two listener polls of works.

Nothing here blends lists into one score. A composer who is not in a list gets no rank for it; the reason is
written out (not in the list at all / below the part that was published).
"""
from __future__ import annotations

import csv
import io
import itertools
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/raw/rankings"
OUT = ROOT / "data/derived/rankings"

IDS = ["C1", "C2", "E1", "E2", "E3", "R1", "P1", "P2", "P3"]
# how many places of a list this site copies into its own table (other people's lists: 30 at most; own counts: 30 shown)
SHOWN = {"C1": 10, "C2": 30, "E1": 30, "E2": 30, "E3": 10, "R1": 30, "P1": 30, "P2": 30, "P3": 30}
# C1: the magazine printed 50 places, its website gives 10. Below 10 the rank is unknown, not absent.
PUBLISHED = {"C1": 10}
FEATURE_K = 10          # a composer is featured if any list has them in its first ten
PAIRS = [("C1", "C2"), ("E1", "E2"), ("E1", "E3"), ("E2", "E3"), ("P1", "P2"), ("P1", "P3"), ("P2", "P3")]


def rows(name: str):
    return list(csv.DictReader(io.open(RAW / name, encoding="utf-8")))


def toks(s: str) -> frozenset:
    import re
    import unicodedata
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = re.sub(r"\[.*?\]", " ", s)
    return frozenset(t for t in re.split(r"[^a-z]+", s) if len(t) > 1)


def load_lists() -> dict:
    xw = {r["raw_name"]: r["canonical"] for r in rows("name_xwalk.csv")}
    p1 = rows("P1.csv")
    ny = {}
    for r in p1:
        ny.setdefault(toks(r["raw_name"]), []).append(r["raw_name"])

    # Carnegie Hall records whose pairing with a NY Phil name could not be confirmed as the same person: left unpaired.
    # names/16112 is André J. Thomas, paired in the hall's table with "Thomas, Andrew"; names/48614 is Andrew Thomas,
    # whose name words equal that NY Phil name. Neither gets it: both keep a Carnegie Hall key of their own.
    UNSURE = {"names/16112", "names/48614"}

    def canon(i, r):
        """(key, how). how: 'own' the list's own spelling, 'given' a pairing recorded with the row or in the name table (by hand or by rule),
        'spelling' the same set of name words as one NY Phil name, 'none' no pairing."""
        raw = r["raw_name"]
        if i in ("P1", "P3"):          # already the NY Phil spelling
            return raw, "own"
        if i == "P2":
            if r["note"].split("|")[0] in UNSURE:   # before any pairing: recorded, name table or spelling
                return "P2:" + raw, "none"
            if "|" in r["note"]:
                return r["note"].split("|", 1)[1], "given"
            if raw in xw:
                return xw[raw], "given"
            t = toks(raw)
            c = ny.get(t, []) if len(t) >= 2 else []   # never pair on a surname alone
            return (c[0], "spelling") if len(c) == 1 else ("P2:" + raw, "none")
        return (xw[raw], "given") if raw in xw else (i + ":" + raw, "none")

    lists = {}
    for i in IDS:
        d = {}
        if i == "P2":
            # Carnegie Hall's records give each composer a record number, and two numbers can carry one name
            # (the two Alfonso Ferraboscos, the two Thomas Linleys). Records are never merged: when two records
            # arrive at one key, the key stays with the single record whose pairing was recorded (with the row or in the name table), if there
            # is one, and every other record keeps its own number.
            got = {}
            for r in rows("P2.csv"):
                c, how = canon(i, r)
                got.setdefault(c, []).append((r, how))
            for c, rs in got.items():
                keep = [x for x in rs if x[1] == "given"] if len(rs) > 1 else rs
                keep = keep if len(keep) == 1 else []
                for r, how in rs:
                    key = c if (r, how) in keep else f"P2:{r['raw_name']} [{r['note'].split('|')[0]}]"
                    assert key not in d, key
                    d[key] = float(r["rank"])
            lists[i] = d
            continue
        for r in rows(i + ".csv"):
            c, rk = canon(i, r)[0], float(r["rank"])
            if c in d:
                raise SystemExit(f"duplicate in {i}: {c}")
            d[c] = rk
        lists[i] = d
    return lists


def status(i: str, d: dict, c: str) -> tuple[str, str]:
    """(rank or '', status). status: ranked / below_published / not_in_list."""
    if c in d and d[c] <= PUBLISHED.get(i, 10 ** 9):
        return ("%g" % d[c], "ranked")
    if i in PUBLISHED:
        return ("", "below_published")
    return ("", "not_in_list")


def overlap(a: dict, b: dict, k: int) -> dict:
    A = {c: r for c, r in a.items() if r <= k}
    B = {c: r for c, r in b.items() if r <= k}
    both = sorted(set(A) & set(B))
    same = inv = tied = 0
    inv_names = []
    for x, y in itertools.combinations(both, 2):
        s = (A[x] - A[y]) * (B[x] - B[y])
        if s > 0:
            same += 1
        elif s < 0:
            inv += 1
            inv_names.append(f"{x} ~ {y}")
        else:
            tied += 1
    return {"k": k, "n_a": len(A), "n_b": len(B), "both": len(both), "only_a": len(A) - len(both), "only_b": len(B) - len(both),
            "pairs": same + inv, "pairs_tied": tied, "inverted": inv, "both_names": " | ".join(both),
            "only_a_names": " | ".join(sorted(set(A) - set(B))), "only_b_names": " | ".join(sorted(set(B) - set(A))),
            "inverted_names": " | ".join(inv_names)}


def write(name: str, head, data) -> None:
    with io.open(OUT / name, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(head)
        w.writerows(data)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    L = load_lists()
    assert len(L["P2"]) == len(rows("P2.csv")), "Carnegie Hall: a record was merged into another"
    featured = sorted({c for i in IDS for c, r in L[i].items() if r <= FEATURE_K})
    assert not [c for c in featured if ":" in c.split(",")[0]], "a featured composer has no common spelling"

    write("rankings_featured.csv", ["composer", "list_id", "rank", "status"],
          [[c, i, *status(i, L[i], c)] for c in featured for i in IDS])
    write("rankings_first_places.csv", ["list_id", "rank", "composer"],
          [[i, "%g" % r, c.split(":", 1)[1] if c[:3] in ("P2:", "R1:", "E2:") else c] for i in IDS
           for c, r in sorted(L[i].items(), key=lambda x: (x[1], x[0])) if r <= SHOWN[i]])
    ov = []
    for a, b in PAIRS:
        for k in (5, 10):
            o = overlap(L[a], L[b], k)
            ov.append([a, b] + [o[x] for x in ("k", "n_a", "n_b", "both", "only_a", "only_b", "pairs", "pairs_tied", "inverted",
                                               "both_names", "only_a_names", "only_b_names", "inverted_names")])
    write("rankings_overlap.csv", ["list_a", "list_b", "k", "n_a", "n_b", "both", "only_a", "only_b", "pairs", "pairs_tied", "inverted",
                                   "both_names", "only_a_names", "only_b_names", "inverted_names"], ov)

    # listener polls of works (KBS Classic FM, Korea): lines per composer, counted on this site from copies of the chart
    kbs = rows("kbs_composer_counts.csv")
    write("rankings_kbs_composers.csv", list(kbs[0].keys()), [list(r.values()) for r in kbs])
    k15, k21 = rows("kbs2015_works_raw.csv"), rows("kbs2021_works_raw.csv")

    # polls in which listeners or concert-goers named composers (1.25): the ten places each source publishes,
    # read from the pages named in rankings_pages.LISTENERS. Kept apart from the nine lists.
    lis = rows("listeners.csv")
    LIDS = sorted({r["list_id"] for r in lis})
    write("rankings_listeners.csv", list(lis[0].keys()), [list(r.values()) for r in lis])
    ltop = {i: {r["composer"] for r in lis if r["list_id"] == i and float(r["rank"]) <= 10.5} for i in LIDS}   # a tie across place ten counts
    lcommon = sorted(set.intersection(*ltop.values()))
    best = {}
    for c in lcommon:
        have = [(L[i][c], i) for i in IDS if c in L[i] and L[i][c] <= PUBLISHED.get(i, 10 ** 9)]
        best[c] = {"best_rank": min(have)[0], "best_list": min(have)[1], "ranks": {i: L[i][c] for i in IDS if c in L[i] and L[i][c] <= PUBLISHED.get(i, 10 ** 9)},
                   "in_a_top10": any(r <= 10 for r, _ in have)}

    top10 = lambda i: {c for c, r in L[i].items() if r <= 10}  # noqa: E731
    three = top10("P1") & top10("P2") & top10("P3")
    s = {
        "n_lists": len(IDS), "n_featured": len(featured), "feature_k": FEATURE_K,
        "list_len": {i: len(L[i]) for i in IDS}, "shown": SHOWN,
        "c1_in_p1_top10": len(top10("C1") & top10("P1")), "c1_in_p1_top10_names": sorted(top10("C1") & top10("P1")),
        "in_every_top10": sorted(set.intersection(*[top10(i) for i in IDS])),
        "in_every_top10_but_c": sorted(set.intersection(*[top10(i) for i in IDS if i not in ("C1",)])),
        "perf_top10_all_three": sorted(three),
        "listeners": {"lists": LIDS, "in_every_top10": lcommon, "nine_lists": best},
        "kbs": {"2015": {"lines": len(k15), "last_rank": int(k15[-1]["rank"]), "first": k15[0]["text"],
                         "composers": sum(r["year"] == "2015" for r in kbs)},
                "2021": {"lines": len(k21), "last_rank": int(k21[-1]["rank"]), "first": k21[0]["text"],
                         "composers": sum(r["year"] == "2021" for r in kbs)}},
    }
    (OUT / "rankings_summary.json").write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(s, ensure_ascii=False, indent=1))
    for r in ov:
        print(r[:11], "|", r[-1])


if __name__ == "__main__":
    main()
