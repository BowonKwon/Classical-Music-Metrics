"""Carnegie Hall chapter, step 3: apply the judgment rules to the tables of step 2.

A trend over decades holds only when three decades, each at least 20 years from the next, separate one after
another in the same direction. Every qualifying triple is listed, so a trend resting on one triple can be told
from one resting on many. All comparisons use the values before rounding. Intervals that touch overlap.

Run: python -I carnegie_venue_judge.py {folder with the tables of step 2} {folder for unpublished tables}
"""
import sys
from itertools import combinations
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
V, PV = Path(sys.argv[1]), Path(sys.argv[2])
log, triples, trends, within, within_aux = [], [], [], [], []


def pr(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    log.append(s)


def chains(rows, sep):
    """rows: (decade, record). sep(a, b) -> 'down' / 'up' / None for a earlier than b."""
    res = []
    for x, y, z in combinations(sorted(rows, key=lambda r: r[0]), 3):
        if y[0] - x[0] < 20 or z[0] - y[0] < 20:
            continue
        d1, d2 = sep(x[1], y[1]), sep(y[1], z[1])
        if d1 and d1 == d2:
            res.append((d1, x[0], y[0], z[0]))
    return res


def record(ind, group, res):
    for d, a, b, c in res:
        triples.append(dict(indicator=ind, group=group, direction=d, d1=a, d2=b, d3=c))
    if not res:
        trends.append(dict(indicator=ind, group=group, direction="", triples=0))
        pr(f"  {ind} {group}: no trend")
    for d in sorted({r[0] for r in res}):
        rs = [r for r in res if r[0] == d]
        ex = rs[0]
        trends.append(dict(indicator=ind, group=group, direction=d, triples=len(rs), first=min(r[1] for r in rs),
                           last=max(r[3] for r in rs), ex1=ex[1], ex2=ex[2], ex3=ex[3]))
        pr(f"  {ind} {group}: {d}, {len(rs)} triples, {min(r[1] for r in rs)}-{max(r[3] for r in rs)}, e.g. {ex[1:]}")


# top-10 share: share of the ten most performed composers, 95% resampling interval
i2 = pd.read_csv(V / "top10_share.csv").dropna(subset=["top10_med"])
iv = lambda a, b: "down" if b["top10_hi"] < a["top10_lo"] else "up" if b["top10_lo"] > a["top10_hi"] else None  # noqa: E731
pr("## top-10 share trends")
for g, d in i2.groupby("group"):
    record("top10_share", g, chains([(r.decade, r._asdict()) for r in d.itertuples()], iv))
for dec, d in i2.groupby("decade"):
    x = d.set_index("group")
    for a_, b_ in [("ORCH", "RECITAL"), ("ORCH", "CHORORCH"), ("RECITAL", "CHAMBER")]:
        if a_ in x.index and b_ in x.index:
            A, B = x.loc[a_], x.loc[b_]
            v = "higher" if A.top10_lo > B.top10_hi else "lower" if A.top10_hi < B.top10_lo else "not distinguished"
            within.append(dict(indicator="top10_share", decade=dec, a=a_, b=b_, a_med=A.top10_med, a_lo=A.top10_lo, a_hi=A.top10_hi,
                               b_med=B.top10_med, b_lo=B.top10_lo, b_hi=B.top10_hi, verdict=v))
# the same rule on the other measure of concentration (HHI, the sum of squared shares)
ivh = lambda a, b: "down" if b["HHI_hi"] < a["HHI_lo"] else "up" if b["HHI_lo"] > a["HHI_hi"] else None  # noqa: E731
pr("## HHI trends")
for g, d in i2.groupby("group"):
    record("hhi", g, chains([(r.decade, r._asdict()) for r in d.itertuples()], ivh))
org = pd.read_csv(PV / "top10_share_by_organizer.csv").dropna(subset=["top10_med"])
for dec, d in org.groupby("decade"):
    x = d.set_index("group")
    if {"ORG271", "OTHER"} <= set(x.index):
        A, B = x.loc["ORG271"], x.loc["OTHER"]
        v = "higher" if A.top10_lo > B.top10_hi else "lower" if A.top10_hi < B.top10_lo else "not distinguished"
        within_aux.append(dict(indicator="top10_share_by_organizer", decade=dec, a="ORG271", b="OTHER", a_med=A.top10_med, a_lo=A.top10_lo,
                           a_hi=A.top10_hi, b_med=B.top10_med, b_lo=B.top10_lo, b_hi=B.top10_hi, verdict=v))
# backfill check on top-10 share: cells whose interval without late-registered events does not overlap the main one
xl = pd.read_csv(V / "top10_share_without_late.csv").dropna(subset=["top10_med"])
m = i2.merge(xl, on=["decade", "group"], suffixes=("", "_x"))
m["overlap"] = ~((m.top10_lo > m.top10_hi_x) | (m.top10_lo_x > m.top10_hi))
pr("## top-10 share without late-registered events: comparable cells", len(m), "| not overlapping", int((~m.overlap).sum()))
pr("## HHI without late-registered events: not overlapping", int(((m.HHI_lo > m.HHI_hi_x) | (m.HHI_lo_x > m.HHI_hi)).sum()))

# living share: share by living composers, interval [point, upper]
i3 = pd.read_csv(V / "living_share.csv").dropna(subset=["alive_point"])
wide = i3[i3.width > 10]
pr("## living share cells wider than 10 points:", wide[["decade", "group", "width"]].to_dict("records"))
i3n = i3[i3.width <= 10]
sep3 = lambda a, b: "down" if b["alive_upper"] < a["alive_point"] else "up" if b["alive_point"] > a["alive_upper"] else None  # noqa: E731
pr("## living share trends")
for g, d in i3n.groupby("group"):
    record("living_share", g, chains([(r.decade, r._asdict()) for r in d.itertuples()], sep3))
for dec, d in i3n.groupby("decade"):
    x = d.set_index("group")
    for a_, b_ in [("ORCH", "RECITAL"), ("CHORORCH", "ORCH"), ("CHORAL", "ORCH")]:
        if a_ in x.index and b_ in x.index:
            A, B = x.loc[a_], x.loc[b_]
            v = "higher" if A.alive_point > B.alive_upper else "lower" if A.alive_upper < B.alive_point else "not distinguished"
            within.append(dict(indicator="living_share", decade=dec, a=a_, b=b_, a_med=A.alive_point, a_lo=A.alive_point, a_hi=A.alive_upper,
                               b_med=B.alive_point, b_lo=B.alive_point, b_hi=B.alive_upper, verdict=v))

# work age: median age of the works; both cells at least 60% dated and medians at least 10 years apart
i4 = pd.read_csv(V / "work_age.csv").dropna(subset=["age_median"])
sep4 = lambda a, b: (None if a["coverage_pct"] < 60 or b["coverage_pct"] < 60 else  # noqa: E731
                     "up" if b["age_median"] - a["age_median"] >= 10 else "down" if a["age_median"] - b["age_median"] >= 10 else None)
pr("## work age trends")
for g, d in i4.groupby("group"):
    record("work_age", g, chains([(r.decade, r._asdict()) for r in d.itertuples()], sep4))
for dec, d in i4.groupby("decade"):
    x = d.set_index("group")
    if "ORCH" in x.index and "RECITAL" in x.index:
        A, B = x.loc["RECITAL"], x.loc["ORCH"]
        s = sep4(B, A)
        within.append(dict(indicator="work_age", decade=dec, a="RECITAL", b="ORCH", a_med=A.age_median, a_lo=A.age_q1, a_hi=A.age_q3,
                           b_med=B.age_median, b_lo=B.age_q1, b_hi=B.age_q3,
                           verdict="higher" if s == "up" else "lower" if s == "down" else "not distinguished"))
low = i4[i4.coverage_pct < 60]
pr("## work age cells under 60% dated:", [(int(r.decade), r.group, round(r.coverage_pct, 1)) for r in low.itertuples()])

pd.DataFrame(trends).to_csv(V / "trends.csv", index=False, encoding="utf-8", lineterminator="\n")
pd.DataFrame(triples).to_csv(V / "trend_triples.csv", index=False, encoding="utf-8", lineterminator="\n")
pd.DataFrame(within).to_csv(V / "within_decade.csv", index=False, encoding="utf-8", lineterminator="\n")
pd.DataFrame(within_aux).to_csv(PV / "within_decade_by_organizer.csv", index=False, encoding="utf-8", lineterminator="\n")
(PV / "judgments.txt").write_text("\n".join(log), encoding="utf-8")
