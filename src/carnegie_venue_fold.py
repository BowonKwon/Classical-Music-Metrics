"""Carnegie Hall chapter, step 1: fold the query results into three tables.

Input: the CSV files saved from the Carnegie Hall Data Lab SPARQL endpoint (CC0), one set for events
(q1-events-*.csv: one row per event and per value of a multi-valued field) and one for work performances
(q2c-works-*.csv: one row per work performance), and the later lookups (q3-*.csv: the names of the rooms, genres
and presenters, and the orchestra role of each event). The raw files are not republished; their names and SHA-256
hashes are written to raw_files.csv so that a later download can be compared.

Output: events.csv (one row per event; multi-valued fields joined with '|'), work_performances.csv,
composers.csv, wp_composer_class.csv, raw_files.csv, and from the lookups venues.csv, genres.csv, organizers.csv
(number and name only; the event counts of the lookups are not used) and orchestra_roles.csv (event, orchestra).

Run: python -I carnegie_venue_fold.py {folder with the query results} {output folder}
"""
import glob
import hashlib
import re
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
R, O = Path(sys.argv[1]), Path(sys.argv[2])
O.mkdir(parents=True, exist_ok=True)
U = "http://data.carnegiehall.org/"
# six name records that stand for no particular person
VIRTUAL = {"names/1008058": "Anonymous", "names/1001360": "Unknown author of spoken text",
           "names/1002893": "Unknown composer of folk songs", "names/1010036": "Unknown composer of spirituals",
           "names/1008080": "Various Composers", "names/1009806": "Dance"}


def tail(s):
    return s.str.replace(U, "", regex=False)


def rd(pat):
    fs = sorted(glob.glob(str(R / pat)))
    return fs, pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False) for f in fs], ignore_index=True)


def lst(s):
    return "|".join(sorted({v for v in s if v}))


def y4(s):
    """The first run of four digits in a date field."""
    m = re.search(r"(\d{4})", s or "")
    return int(m.group(1)) if m else None


f1, q1 = rd("q1-events-*.csv")
f2, q2 = rd("q2c-works-*.csv")
f3 = sorted(glob.glob(str(R / "q3-*.csv")))
raw = pd.DataFrame([{"file": Path(f).name, "bytes": Path(f).stat().st_size, "sha256": hashlib.sha256(Path(f).read_bytes()).hexdigest()} for f in f1 + f2 + f3])

# events: one row each
q1["event"] = tail(q1.event)
for c in ["location", "organizer", "genre"]:
    q1[c] = tail(q1[c])
g = q1.groupby("event", sort=False)
assert (g.date.nunique() == 1).all(), "event with several dates"
ev = pd.DataFrame({"date": g.date.first(), "label": g.label.agg(lst), "descriptions": g.description.agg(lst), "location": g.location.agg(lst),
                   "organizers": g.organizer.agg(lst), "genres": g.genre.agg(lst), "raw_rows": g.size()}).reset_index()
ev["event_id"] = ev.event.str.split("/").str[1].astype(int)
ev["day"] = ev.date.str[:10]
ev["time"] = ev.date.str[11:16]
ev["year"] = ev.day.str[:4].astype(int)
ev["month"] = ev.day.str[5:7].astype(int)
ev["season_start"] = ev.year.where(ev.month >= 8, ev.year - 1)   # a season starts in August, as elsewhere on the site
ev["decade"] = ev.year // 10 * 10

# work performances
for c in ["event", "wp", "work", "creator"]:
    q2[c] = tail(q2[c])
assert q2.wp.is_unique
q2["wp_no"] = q2.wp.str.extract(r"work_(\d+)$")[0]
q2["day"] = q2.date.str[:10]
q2["year"] = q2.day.str[:4].astype(int)
q2["birth_y"], q2["death_y"], q2["created_y"] = q2.birth.map(y4), q2.death.map(y4), q2.dateCreated.map(y4)
wp = q2[["event", "wp", "wp_no", "day", "year", "wpLabel", "work", "creator", "creatorName", "birth", "death", "dateCreated", "birth_y", "death_y", "created_y"]].copy()
cnt = wp.groupby("event").agg(n_wp=("wp", "size"), n_wp_creator=("creator", lambda s: (s != "").sum()))
ev = ev.merge(cnt, left_on="event", right_index=True, how="left").fillna({"n_wp": 0, "n_wp_creator": 0})
assert (wp.merge(ev[["event", "day"]], on="event", suffixes=("", "_e")).eval("day == day_e")).all()

# composer class of every work performance: a named person, a partly identified name, a stand-in record, or none
wp["ccls"] = "real"
wp.loc[wp.creator == "", "ccls"] = "missing"
wp.loc[wp.creator.isin(VIRTUAL), "ccls"] = "virtual"
wp.loc[wp.creatorName.str.startswith("[first name unknown]"), "ccls"] = "partial"

# composers
c = wp[wp.creator != ""]
comp = c.groupby("creator").agg(name=("creatorName", "first"), n_names=("creatorName", "nunique"), birth=("birth", "first"), death=("death", "first"),
                                birth_y=("birth_y", "first"), death_y=("death_y", "first"), n_wp=("wp", "size"), n_events=("event", "nunique"),
                                first_year=("year", "min"), last_year=("year", "max")).reset_index()
assert (comp.n_names == 1).all()
comp = comp.drop(columns="n_names").sort_values("n_wp", ascending=False)

cols = ["event_id", "event", "day", "time", "year", "season_start", "decade", "label", "descriptions", "location", "organizers", "genres", "n_wp", "n_wp_creator", "raw_rows"]
kw = dict(index=False, encoding="utf-8", lineterminator="\n")
ev.sort_values("event_id")[cols].to_csv(O / "events.csv", **kw)
wp.drop(columns="ccls").to_csv(O / "work_performances.csv", **kw)
wp[["wp", "ccls"]].to_csv(O / "wp_composer_class.csv", **kw)
comp.to_csv(O / "composers.csv", **kw)
raw.to_csv(O / "raw_files.csv", **kw)

# lookups received later (2026-12-19): names only, and the orchestra role of each event
for stem, key, out in [("q3-venues.csv", "v", "venues.csv"), ("q3-genres.csv", "g", "genres.csv"), ("q3-organizers.csv", "o", "organizers.csv")]:
    t = pd.read_csv(R / stem, dtype=str, keep_default_na=False)
    t = pd.DataFrame({"id": tail(t[key]), "label": t.label})
    assert t.id.is_unique, stem
    t.to_csv(O / out, **kw)
_, ro = rd("q3-orchestras-*.csv")
ro = pd.DataFrame({"event": tail(ro.event), "orch": tail(ro.orch), "orch_label": ro.orchLabel}).drop_duplicates()
ro.to_csv(O / "orchestra_roles.csv", **kw)
print(len(ev), "events,", len(wp), "work performances,", len(comp), "composers,", len(raw), "raw files")
