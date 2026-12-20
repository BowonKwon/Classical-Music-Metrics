"""Carnegie Hall chapter, step 2: counts and the five measures (event kinds, concentration, living composers,
age of the works, comparison with the New York Philharmonic).

Reads the folded tables made by carnegie_venue_fold.py (events, work performances, composer classes) and the
New York Philharmonic performance history, and writes aggregate tables only. Inputs are read, never changed.
Every CSV written here carries values before rounding; rounding is for display.

Tables that are not published (the full name crosswalk and tables waiting for further data) go to the second
output folder.

New York Philharmonic events in the hall's records are found by three routes: the event title, the presenter
record, and the orchestra role (orchestra record names/24999, "New York Philharmonic"; looked up on 2026-12-19
and applied only to events in the November 19 list). The two-route variant of version 1.23 is kept as a reference.

Rooms: the location of each event is put in one of three groups (main hall, recital hall, Zankel Hall) or "other",
by record number (carnegie_venue_rules.HALLS); three of the measures are repeated by room.

Run: python -I -B carnegie_venue.py {folded tables} {repository root} {output folder} {folder for unpublished tables} [{raw archives}]
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from carnegie_venue_rules import HALLS, NYPHIL_ORCH, ORDER as KIND_ORDER, STUDENT  # noqa: E402
from name_match import crosswalk, invert  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
D, W, O, PV = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
O.mkdir(parents=True, exist_ok=True)
PV.mkdir(parents=True, exist_ok=True)
RAW = Path(sys.argv[5]) if len(sys.argv) > 5 else W / "data/raw"   # the raw archives, when kept elsewhere
UNPUBLISHED = {"kind_shares_without_none.csv", "kind_overall.csv", "name_crosswalk.csv"}
log = []


def pr(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    log.append(s)


def save(df, name):
    df.to_csv((PV if name in UNPUBLISHED else O) / name, index=False, encoding="utf-8", lineterminator="\n")


# ---------------------------------------------------------------- inputs
ev = pd.read_csv(D / "events.csv", dtype=str, keep_default_na=False)
for c in ["event_id", "year", "decade", "season_start"]:
    ev[c] = ev[c].astype(int)
ev["sdec"] = ev.season_start // 10 * 10
wp = pd.read_csv(D / "work_performances.csv", dtype=str, keep_default_na=False)
wp["year"] = wp.year.astype(int)
wp = wp.merge(pd.read_csv(D / "wp_composer_class.csv", dtype=str), on="wp")
for c in ["birth_y", "death_y", "created_y"]:      # first run of four digits in the field (made by s1_build)
    wp[c] = pd.to_numeric(wp[c], errors="coerce")
wp["decade"] = wp.year // 10 * 10

# ---------------------------------------------------------------- base counts
r2e = ev.groupby("decade").agg(
    events=("event", "size"), description=("descriptions", lambda s: (s != "").mean()),
    organizer=("organizers", lambda s: (s != "").mean()), genre=("genres", lambda s: (s != "").mean())).reset_index()


def wfill(g):
    c = g[g.creator != ""]
    return pd.Series({"wp": len(g), "creator": (g.creator != "").mean(),
                      "birth_among_creator": (c.birth != "").mean(), "work_year": g.created_y.notna().mean()})


r2w = wp.groupby("decade").apply(wfill, include_groups=False).reset_index()
save(r2e, "fill_events.csv")
save(r2w, "fill_works.csv")
r3 = pd.crosstab(wp.decade, wp.ccls).reset_index()
save(r3, "composer_classes.csv")

# ---------------------------------------------------------------- event classes (ten) and scope
ORDER = [(k_, set(v_)) for k_, v_ in KIND_ORDER]
ALLV = set().union(*[s for _, s in ORDER])
unmapped = set()


def klass(d):
    vals = set(v for v in d.split("|") if v)
    if not vals:
        return "NONE"
    unmapped.update(vals - ALLV)
    for k, s in ORDER:
        if vals & s:
            return k
    return "UNMAPPED"


ev["cls"] = ev.descriptions.map(klass)
assert not unmapped, unmapped
ev["f_genre"] = ev.genres.map(lambda g: bool(g) and set(g.split("|")) != {"genres/33"})
ev["f_student"] = ev.descriptions.map(lambda d: bool(set(STUDENT) & set(d.split("|"))))
SC = ["ORCH", "CHORORCH", "CHORAL", "CHAMBER", "RECITAL"]
ev["scope"] = ev.cls.isin(SC) & ~ev.f_genre
CLS = ["ORCH", "CHORORCH", "BAND", "CHORAL", "CHAMBER", "RECITAL", "EDU", "MIXED", "NONMUSIC", "NONE"]

# rooms: every location number must have a name in the lookup
vn = pd.read_csv(D / "venues.csv", dtype=str, keep_default_na=False)
VLAB = dict(zip(vn.id, vn.label))
assert set(ev.location) <= set(VLAB), set(ev.location) - set(VLAB)
H2G = {v: g for g, vs in HALLS.items() for v in vs}
assert set(H2G) <= set(VLAB)
ev["hall"] = ev.location.map(lambda v: H2G.get(v, "OTHER"))
HG = list(HALLS)

# genre names: which genre values took events of the five kinds out of the classical scope
gn = pd.read_csv(D / "genres.csv", dtype=str, keep_default_na=False)
GLAB = dict(zip(gn.id, gn.label))
assert GLAB.get("genres/33") == "opera", "the classical-scope rule keeps genre 33 as opera"
five = ev[ev.cls.isin(SC)]
gx = five.assign(g=five.genres.str.split("|")).explode("g")
gx = gx[gx.g != ""]
assert set(gx.g) <= set(GLAB), set(gx.g) - set(GLAB)
gt = gx.groupby("g").agg(events=("event", "nunique"), removed=("f_genre", "sum")).reset_index()
gt["label"] = gt.g.map(GLAB)
gt["kept"] = gt.events - gt.removed
save(gt.sort_values(["events", "g"], ascending=[False, True])[["g", "label", "events", "removed", "kept"]].rename(columns={"g": "genre"}),
     "genres_in_five_kinds.csv")

# ---------------------------------------------------------------- late-registered events
recent = ev[ev.day >= "2019-08-01"]
T = int(recent.event_id.quantile(0.01))
ev["late"] = (ev.day < "2019-08-01") & (ev.event_id >= T)
old = ev[ev.day < "2019-08-01"]
r4 = old.groupby("decade").agg(events=("event", "size"), late=("late", "sum")).reset_index()
r4["late_share"] = r4.late / r4.events
save(r4, "late_registered.csv")
g1 = ev.groupby("decade").agg(events=("event", "size"), late=("late", "sum")).reset_index()
save(g1, "events_by_decade.csv")

# ---------------------------------------------------------------- kinds of event


def i1(e):
    t = pd.crosstab(e.decade, e.cls).reindex(columns=CLS, fill_value=0)
    return t, 100 * t.div(t.sum(axis=1), axis=0)


t, s = i1(ev)
_, s2 = i1(ev[~ev.late])
s2 = s2.reindex(s.index)
diff = (s - s2).abs()
mx = diff.max(axis=1)
ties = diff.eq(mx, axis=0).sum(axis=1)
i1o = s.add_prefix("pct_")
i1o.insert(0, "events", t.sum(axis=1))
i1o["late_share_pct"] = ev.groupby("decade").late.mean().mul(100)
i1o["maxdiff_pp"] = mx
i1o["maxdiff_class"] = diff.idxmax(axis=1).where(ties == 1, "none")     # a tie has no single class
i1o["flag_backfill"] = mx >= 5.0
save(i1o.reset_index(), "kind_shares.csv")
save(t.add_prefix("n_").reset_index(), "kind_counts.csv")
save(s2.add_prefix("pct_").reset_index(), "kind_shares_without_late.csv")
nn = t.drop(columns="NONE")
save((100 * nn.div(nn.sum(axis=1), axis=0)).add_prefix("pct_").reset_index(), "kind_shares_without_none.csv")
overall = (100 * ev.cls.value_counts(normalize=True)).reindex(CLS)
save(overall.rename("pct").rename_axis("class").reset_index(), "kind_overall.csv")

# ---------------------------------------------------------------- rooms: the list, events, kinds of event
hl = ev.groupby("location").agg(events=("event", "size"), first_day=("day", "min"), last_day=("day", "max")).reset_index()
hl["label"] = hl.location.map(VLAB)
hl["group"] = hl.location.map(lambda v: H2G.get(v, "OTHER"))
save(hl.sort_values(["events", "location"], ascending=[False, True])[["location", "label", "group", "events", "first_day", "last_day"]], "halls.csv")
eh = ev.groupby(["decade", "hall"]).agg(events=("event", "size"), late=("late", "sum")).reset_index()
eh["late_share_pct"] = 100 * eh.late / eh.events
save(eh.rename(columns={"hall": "group"}), "events_by_hall.csv")
MIN_EV = 500     # a room-decade cell with fewer events gives no shares
kh = []
for g_ in HG:
    eg = ev[ev.hall == g_]
    t_, s_ = i1(eg)
    _, s2_ = i1(eg[~eg.late])
    s2_ = s2_.reindex(s_.index)
    df_ = (s_ - s2_).abs()
    mx_ = df_.max(axis=1)
    o_ = s_.add_prefix("pct_")
    o_.insert(0, "events", t_.sum(axis=1))
    o_.insert(0, "group", g_)
    o_["late_share_pct"] = eg.groupby("decade").late.mean().mul(100)
    o_["maxdiff_pp"] = mx_
    o_["maxdiff_class"] = df_.idxmax(axis=1).where(df_.eq(mx_, axis=0).sum(axis=1) == 1, "none")
    o_["flag_backfill"] = (mx_ >= 5.0).astype(object)
    small = o_.events < MIN_EV
    o_.loc[small, [c for c in o_.columns if c.startswith("pct_")] + ["maxdiff_pp", "maxdiff_class", "flag_backfill"]] = np.nan
    kh.append(o_.reset_index())
save(pd.concat(kh, ignore_index=True), "kind_shares_by_hall.csv")

# ---------------------------------------------------------------- unit U = (event, work)
w = wp.merge(ev[["event", "decade", "season_start", "sdec", "cls", "scope", "late", "f_student", "organizers", "label", "hall"]],
             on="event", suffixes=("", "_e"))
w["decade"] = w["decade_e"]
w["ukey"] = np.where(w.work != "", w.event + "#" + w.work, w.wp)
u = w.drop_duplicates("ukey").copy()

# ---------------------------------------------------------------- New York Philharmonic: concerts at the hall, U1
prog = json.load(open(RAW / "PerformanceHistory/Programs/json/complete.json", encoding="utf-8"))["programs"]
rows = []
for p in prog:
    for k in p.get("concerts", []):
        if k.get("Venue") == "Carnegie Hall":
            rows.append({"programID": p.get("programID"), "orchestra": p.get("orchestra") or "", "day": k.get("Date", "")[:10]})
ny = pd.DataFrame(rows)
lab = ev.label.str.contains(r"^(?:New York Philharmonic|New York Philarmonic|Philharmonic Society of New York|Philharmonic[- ]Symphony)",
                            case=False, regex=True)
org2 = ev.organizers.str.split("|").map(lambda L: bool(set(L) & {"names/191", "names/50"}))
ro = pd.read_csv(D / "orchestra_roles.csv", dtype=str, keep_default_na=False)
ro_in = ro[ro.event.isin(ev.event)]           # roles looked up a month later: events not in the November list are left out
role = set(ro_in[ro_in.orch == NYPHIL_ORCH].event)
r3 = ev.event.isin(role)
ev["nyp12"] = lab | org2                      # routes 1 and 2 (event title, presenter record): version 1.23, kept as a reference
ev["nyp"] = ev.nyp12 | r3                     # plus route 3 (orchestra role names/24999)
nyN = ny[ny.orchestra == "New York Philharmonic"]


def overlap_stats(mask):
    cD, nD = set(ev[mask].day), set(nyN.day)
    cc, nc = ev[mask].groupby("day").size(), nyN.groupby("day").size()
    jj = pd.concat([cc.rename("c"), nc.rename("n")], axis=1).fillna(0)
    jb = jj[(jj.c > 0) & (jj.n > 0)]
    eq = jb[jb.c == jb.n]
    return {"carnegie_events": int(mask.sum()), "carnegie_dates": len(cD), "nyphil_concerts": len(nyN), "nyphil_dates": len(nD),
            "both_dates": len(cD & nD), "share_of_nyphil_dates": len(cD & nD) / len(nD),
            "share_of_carnegie_dates": len(cD & nD) / len(cD),
            "dates_equal_counts": len(eq), "dates_1to1": int(((jb.c == 1) & (jb.n == 1)).sum()),
            "pairable_strict": int(eq.c.sum()),                       # only dates where both sources list the same number
            "pairable_loose": int(np.minimum(jb.c, jb.n).sum())}      # the smaller count on every shared date


r8 = []
for nm_, col_ in [("1+2+3", "nyp"), ("1+2", "nyp12")]:
    rr_ = {"routes": nm_, "route1_label": int(lab.sum()), "route2_organizer": int(org2.sum()), "route3_role": int(r3.sum()),
           "route3_only": int((r3 & ~ev.nyp12).sum())}
    rr_.update(overlap_stats(ev[col_]))
    r8.append(rr_)
save(pd.DataFrame(r8), "nyphil_overlap.csv")
ev["nysym"] = ev.label.str.contains(r"^New York Symphony", case=False) | ev.organizers.str.contains(r"(?:^|\|)names/260(?:$|\|)")

al = pd.read_csv(W / "data/aliases/nyphil_composers.csv", dtype=str)
canon_map, flag_map = dict(zip(al.raw_name, al.canonical)), dict(zip(al.raw_name, al.flag))
er = []
for p in prog:
    nconc = max(len(p.get("concerts", [])), 1)
    season = p.get("season", "")
    for wk in p.get("works", []):
        cn = re.sub(r"\s+", " ", wk.get("composerName", "") or "").strip()
        if not cn or wk.get("interval"):
            continue
        er.append((p.get("programID"), int(season[:4]) if season[:4].isdigit() else None, nconc, canon_map.get(cn, cn),
                   flag_map.get(cn, "person"), str(wk.get("ID", "")).split("*")[0], wk.get("workTitle", ""), p.get("orchestra") or ""))
ne = pd.DataFrame(er, columns=["program_id", "season_start", "n_concerts", "composer", "flag", "work_id", "work_title", "orchestra"])
noid = ne.work_id.fillna("").astype(str).eq("")
ne.loc[noid, "work_id"] = "noid:" + ne.loc[noid, "composer"] + "|" + ne.loc[noid, "work_title"].astype(str)
pairs = ne.groupby(["program_id", "work_id"], sort=False).agg(
    season_start=("season_start", "first"), n_concerts=("n_concerts", "first"),
    composer=("composer", "first"), flag=("flag", "first"), orchestra=("orchestra", "first")).reset_index()
pairs = pairs[pairs.flag == "person"].copy()
pairs["dec"] = pairs.season_start // 10 * 10
# whose programs the Philharmonic's archive holds, by season decade (weights as used in the comparison)
pairs["arch"] = np.where(pairs.orchestra == "New York Philharmonic", "nyphil", np.where(pairs.orchestra == "New York Symphony", "nysymphony", "other"))
ao = pairs.groupby(["dec", "arch"]).n_concerts.sum().unstack(fill_value=0).reindex(columns=["nyphil", "nysymphony", "other"], fill_value=0)
ao = ao[ao.index >= 1890]
ao.insert(0, "weight", ao.sum(axis=1))
ao["share_nysymphony_pct"] = 100 * ao.nysymphony / ao.weight
save(ao.rename(columns={"nyphil": "weight_nyphil", "nysymphony": "weight_nysymphony", "other": "weight_other"}).rename_axis("season_decade").reset_index(),
     "nyphil_archive_orchestras.csv")

# ---------------------------------------------------------------- composer names -> NY Phil canonical names
# order: chapter table, shared manual table, exact, surname + compatible given names, birth-year check
canon = pd.Series(sorted(set(pairs.composer)))
man = pd.read_csv(W / "data/aliases/orch_composer_manual.csv", dtype=str)
manual = dict(zip(man.composer_raw, man.composer))
chap = pd.read_csv(W / "data/aliases/carnegie_venue_manual.csv", dtype=str, keep_default_na=False)
chap_none = set(chap[chap.action == "none"].creator)
chap_match = dict(zip(chap[chap.action == "match"].creator, chap[chap.action == "match"].canonical))
comp = pd.read_csv(D / "composers.csv", dtype=str, keep_default_na=False)
comp["raw_inv"] = comp.name.map(invert)
xw = crosswalk(comp.raw_inv, canon, manual)
comp = comp.merge(xw, left_on="raw_inv", right_on="composer_raw", how="left")
wd = pd.read_csv(W / "data/aliases/composer_wikidata.csv").dropna(subset=["birth_year"]).drop_duplicates("composer").set_index("composer")
comp["cb"] = pd.to_numeric(comp.birth_y, errors="coerce")
comp["cd"] = pd.to_numeric(comp.death_y, errors="coerce")
comp["wb"] = comp.composer.map(wd.birth_year)
bad_birth = comp.method.isin(["exact", "surname+given"]) & comp.cb.notna() & comp.wb.notna() & ((comp.cb - comp.wb).abs() > 2)
comp.loc[bad_birth, "method"] = "birth_reject"
comp.loc[comp.creator.isin(chap_none), "method"] = "chapter_none"
canon_set = set(canon)
for cr, cn in chap_match.items():
    row = comp.creator == cr
    assert row.sum() == 1 and cn in canon_set, (cr, cn)
    assert float(comp.loc[row, "cd"].iloc[0]) == float(wd.death_year[cn]), ("death years differ", cr, cn)
    comp.loc[row, "composer"] = cn
    comp.loc[row, "method"] = "chapter_match"
OK = ["exact", "surname+given", "manual", "chapter_match"]
comp["matched"] = comp.method.isin(OK)
comp["key"] = np.where(comp.matched, comp.composer, "CH:" + comp.creator)
comp["canon"] = comp.composer.where(comp.matched)
comp["wd_has"] = comp.canon.isin(wd.index)
comp["wd_death"] = comp.canon.map(wd.death_year)
save(comp[["creator", "name", "raw_inv", "composer", "method", "matched"]], "name_crosswalk.csv")
real_w = w[w.ccls == "real"].merge(comp[["creator", "matched", "method"]], on="creator", how="left")
sym = set(ev[ev.descriptions.str.contains("symphony orchestra performance")].event)
nypE = set(ev[ev.nyp].event)
r9 = [("all", len(real_w), real_w.matched.mean())]
for nm, ss in [("symphony", sym), ("symphony_nyp", sym & nypE), ("symphony_non_nyp", sym - nypE),
               ("solo_recital", set(ev[ev.descriptions.str.contains("solo recital")].event))]:
    g = real_w[real_w.event.isin(ss)]
    r9.append((nm, len(g), g.matched.mean()))
r9 += [(f"decade_{d}", len(g), g.matched.mean()) for d, g in real_w.groupby("decade")]
save(pd.DataFrame(r9, columns=["subset", "real_wp", "matched_share"]), "name_match_rates.csv")
save(real_w.method.value_counts().rename_axis("method").reset_index(name="real_wp"), "name_match_methods.csv")

u = u.merge(comp[["creator", "matched", "key", "wd_has", "wd_death"]], on="creator", how="left")
u = u.merge(ev[["event", "nyp", "nyp12", "nysym"]], on="event")
us = u[u.scope]
a = pd.concat([us.assign(grp="SCOPE"), us.assign(grp=us.cls)])

# ---------------------------------------------------------------- concentration
REPS, N = 200, 1000


def conc(units):
    v = units.groupby("creator").size().sort_values(ascending=False).values / len(units)
    return float((v ** 2).sum()), float(v[:10].sum())


def rare(units):
    cr = units.creator.values
    h, t10 = [], []
    for sd in range(REPS):
        smp = np.random.default_rng(sd).choice(cr, N, replace=False)
        _, c = np.unique(smp, return_counts=True)
        p = np.sort(c)[::-1] / N
        h.append(int((c.astype(np.int64) ** 2).sum()) / N ** 2)     # squares summed as integers, so equal values compare equal
        t10.append(p[:10].sum())
    q = lambda x: np.percentile(x, [50, 2.5, 97.5])  # noqa: E731
    return q(np.array(h)), q(np.array(t10))


def i2(df, tag):
    out = []
    for (d, k), g in df.groupby(["decade", "grp"]):
        wc = g[g.ccls != "missing"]
        rp = g[g.ccls.isin(["real", "partial"])]
        # U_named: works with a named composer (a person's name or a surname only); named_pct: their share of works with any composer record
        base = dict(set=tag, decade=d, group=k, U=len(g), U_named=len(rp), named_pct=100 * len(rp) / max(len(wc), 1))
        base["flag_low_named"] = bool(base["named_pct"] < 80)
        if len(rp) >= 500:
            H, t10 = conc(rp)
            base.update(HHI_raw=H, eff_raw=1 / H, top10_raw=100 * t10)
            if len(rp) >= N:
                (hm, hl, hh), (tm, tl, th) = rare(rp)
                base.update(top10_med=100 * tm, top10_lo=100 * tl, top10_hi=100 * th, HHI_med=hm, HHI_lo=hl, HHI_hi=hh, eff_med=1 / hm)
        out.append(base)
    return pd.DataFrame(out)


r = i2(a, "all")
save(r, "top10_share.csv")
rl = i2(a[~a.late], "excl_late")
save(rl, "top10_share_without_late.csv")
save(i2(us[~us.f_student].assign(grp="SCOPE"), "no_student"), "top10_share_without_student.csv")
x = us[us.year >= 1961].copy()
x["grp"] = np.where(x.organizers.str.contains(r"(?:^|\|)names/271(?:$|\|)", regex=True), "ORG271", "OTHER")
save(i2(x, "org_1961"), "top10_share_by_organizer.csv")

# rooms: the top-ten share at all classical events, with the check without late-registered events
hb = i2(us.assign(grp=us.hall)[us.hall.isin(HG)], "all")
ul = us[~us.late]
hbl = i2(ul.assign(grp=ul.hall)[ul.hall.isin(HG)], "excl_late")
hb = hb.merge(hbl[["decade", "group", "U_named", "top10_med", "top10_lo", "top10_hi"]].rename(
    columns={"U_named": "U_named_x", "top10_med": "top10_med_x", "top10_lo": "top10_lo_x", "top10_hi": "top10_hi_x"}), on=["decade", "group"], how="left")
both_ = hb.top10_med.notna() & hb.top10_med_x.notna()
hb["late_overlap"] = pd.Series(~((hb.top10_lo > hb.top10_hi_x) | (hb.top10_lo_x > hb.top10_hi)), dtype=object).where(both_, np.nan)
save(hb.drop(columns="set"), "top10_share_by_hall.csv")

# ---------------------------------------------------------------- composers per cell (real and partly identified)
rp_all = a[a.ccls.isin(["real", "partial"])].copy()
rp_all["cid"] = rp_all.creator.str.extract(r"(\d+)$")[0].astype(int)
cc = rp_all.groupby(["decade", "grp", "creator", "cid", "creatorName"]).size().reset_index(name="U")
cc["cell_U"] = cc.groupby(["decade", "grp"]).U.transform("sum")
cc = cc.sort_values(["decade", "grp", "U", "cid"], ascending=[True, True, False, True])
cc["rank"] = cc.groupby(["decade", "grp"]).cumcount() + 1
cc["share_pct"] = 100 * cc.U / cc.cell_U
save(cc[cc.grp != "SCOPE"][["decade", "grp", "creator", "creatorName", "U"]].rename(columns={"grp": "class", "creatorName": "name"}),
     "composer_counts.csv")
save(cc[(cc["rank"] <= 10) & (cc.cell_U >= 500)][["decade", "grp", "rank", "creator", "creatorName", "U", "cell_U", "share_pct"]]
     .rename(columns={"grp": "group", "creatorName": "name"}).merge(comp[["creator", "canon"]].rename(columns={"canon": "nyphil_name"}), on="creator", how="left"),
     "top10_composers.csv")

# ---------------------------------------------------------------- living composers


def i3(df):
    out = []
    for (d, k), g in df.groupby(["decade", "grp"]):
        rr = g[g.ccls == "real"]
        b, dy, yr = rr.birth_y, rr.death_y, rr.year
        ok = b.notna() & (b <= yr)
        n = int(ok.sum())
        base = dict(decade=d, group=k, U_real=len(rr), U_with_birth=n, birth_cov_pct=100 * n / max(len(rr), 1))
        if n >= 500:
            age = yr - b
            known_alive = ok & dy.notna() & (dy >= yr)
            unk = ok & dy.isna()
            est, up = unk & (age <= 90), unk & (age <= 100)
            chk = est & rr.wd_has.fillna(False).astype(bool)
            mis = chk & rr.wd_death.notna() & (rr.wd_death < yr)
            base.update(alive_point=100 * (known_alive.sum() + est.sum()) / n, alive_upper=100 * (known_alive.sum() + up.sum()) / n,
                        est_alive_share=100 * est.sum() / n, v01_lower=100 * known_alive.sum() / n,
                        est_U=int(est.sum()), check_U=int(chk.sum()), check_death_U=int((chk & rr.wd_death.notna()).sum()), misclass_U=int(mis.sum()),
                        check_share_of_est=100 * chk.sum() / est.sum() if est.sum() else np.nan,
                        misclass_share_of_check=100 * mis.sum() / chk.sum() if chk.sum() else np.nan,
                        misclass_share_of_denom=100 * mis.sum() / n)
            base["width"] = base["alive_upper"] - base["alive_point"]
            base["flag_narrow_check"] = bool(base["check_share_of_est"] < 20) if est.sum() else np.nan
        out.append(base)
    return pd.DataFrame(out)


save(i3(a), "living_share.csv")

# ---------------------------------------------------------------- age of the works


def i4(df):
    out = []
    for (d, k), g in df.groupby(["decade", "grp"]):
        cy, yr = g.created_y, g.year
        err = cy.notna() & (cy > yr + 1)
        ok = cy.notna() & (cy <= yr + 1)
        n = int(ok.sum())
        rb = g[(g.ccls == "real") & g.birth_y.notna() & (g.birth_y <= g.year)]
        base = dict(decade=d, group=k, U=len(g), U_dated=n, year_errors=int(err.sum()), coverage_pct=100 * n / len(g),
                    U_birth=len(rb), med_since_birth=float(np.median(rb.year - rb.birth_y)) if len(rb) >= 500 else np.nan)
        if n >= 500:
            q1, md, q3 = np.percentile((yr - cy)[ok].values, [25, 50, 75])
            base.update(age_q1=q1, age_median=md, age_q3=q3)
        out.append(base)
    return pd.DataFrame(out)


save(i4(a), "work_age.csv")
save(i4(us.assign(grp=us.hall)[us.hall.isin(HG)]), "work_age_by_hall.csv")

# ---------------------------------------------------------------- comparison with the NY Phil
rr5 = u[(u.ccls == "real") & u.scope]


def cosvec(a_, b_):
    v = pd.concat([a_ / a_.sum(), b_ / b_.sum()], axis=1).fillna(0)
    return float(v.iloc[:, 0] @ v.iloc[:, 1] / np.sqrt((v.iloc[:, 0] ** 2).sum() * (v.iloc[:, 1] ** 2).sum()))


def baseline(hp, n):
    comps = hp.composer.to_numpy()
    wts = hp.n_concerts.astype(int).to_numpy()
    names, inv = np.unique(comps, return_inverse=True)
    pool = np.repeat(inv, wts)
    full = np.bincount(pool, minlength=len(names)).astype(float)
    if n <= 0 or n > len(pool):
        return np.nan, np.nan, np.nan
    cs = []
    for sd in range(REPS):
        smp = np.random.default_rng(sd).choice(pool, n, replace=False)
        c = np.bincount(smp, minlength=len(names)).astype(float)
        cs.append(float(c @ full / np.sqrt((c @ c) * (full @ full))))
    return tuple(np.percentile(cs, [2.5, 50, 97.5]))


def i5(classes, tag, nyp_col="nyp", fixed_ref=None):
    """fixed_ref: classes for a second reference kept on those kinds while the other sets follow `classes`."""
    out = []
    for d in sorted(rr5.sdec.unique()):
        hp = pairs[pairs.dec == d]
        if hp.empty:
            continue
        hv = hp.groupby("composer").n_concerts.sum()
        allo = rr5[(rr5.sdec == d) & rr5.cls.isin(classes)]
        oth = allo[~allo[nyp_col]]
        evd = ev[(ev.sdec == d) & ev.scope & ev.cls.isin(classes)]
        row = dict(set=tag, season_decade=int(d), nyphil_U1_weight=int(hp.n_concerts.sum()),
                   other_events=oth.event.nunique(), other_events_all=int((~evd[nyp_col]).sum()), other_U=len(oth),
                   other_match=100 * oth.matched.mean() if len(oth) else np.nan,
                   all_events=allo.event.nunique(), all_events_all=len(evd), all_U=len(allo),
                   all_match=100 * allo.matched.mean() if len(allo) else np.nan,
                   nysym_share_of_other=100 * oth.nysym.mean() if len(oth) and d <= 1920 else np.nan)
        row["eligible"] = bool(len(oth) >= 500 and row["other_match"] >= 85)    # thresholds on the other-orchestras set
        for nm, g in [("other", oth), ("all", allo)]:
            if len(g) == 0:
                continue
            c = cosvec(g.groupby("key").size().astype(float), hv)
            lo, md, hi = baseline(hp, len(g))
            row.update({f"{nm}_cos": c, f"{nm}_base_lo": lo, f"{nm}_base_med": md, f"{nm}_base_hi": hi})
            row[f"{nm}_vs_noise_band"] = ("not judged" if not row["eligible"] else "no baseline (n > pool)" if np.isnan(lo)
                                        else "differs" if c < lo else "within noise" if c <= hi else "closer than noise")
        nyo = allo[allo[nyp_col]]           # the NY Phil's own concerts at the hall: the same orchestra, another sample
        row["ref_U"] = len(nyo)
        row["ref_cos"] = cosvec(nyo.groupby("key").size().astype(float), hv) if len(nyo) >= 500 else np.nan
        row["other_below_ref"] = (row["other_cos"] < row["ref_cos"]) if not np.isnan(row["ref_cos"]) and "other_cos" in row else np.nan
        if fixed_ref:
            fx = rr5[(rr5.sdec == d) & rr5.cls.isin(fixed_ref) & rr5[nyp_col]]
            row["ref_fixed_U"] = len(fx)
            row["ref_fixed_cos"] = cosvec(fx.groupby("key").size().astype(float), hv) if len(fx) >= 500 else np.nan
            row["other_below_ref_fixed"] = (row["other_cos"] < row["ref_fixed_cos"]) if not np.isnan(row["ref_fixed_cos"]) and "other_cos" in row else np.nan
        out.append(row)
    return pd.DataFrame(out)


save(i5(["ORCH"], "ORCH"), "nyphil_comparison.csv")
save(i5(["ORCH"], "ORCH_routes12", "nyp12"), "nyphil_comparison_routes12.csv")      # version 1.23: routes 1 and 2 only
# sensitivity: choral-orchestral events added. ref_*: the reference widened too; ref_fixed_*: the reference kept on orchestral events
save(i5(["ORCH", "CHORORCH"], "ORCH+CHORORCH", fixed_ref=["ORCH"]), "nyphil_comparison_with_choral.csv")

# ---------------------------------------------------------------- totals
cls_counts = wp.ccls.value_counts().to_dict()
tot = {"events": len(ev), "work_performances": len(wp), "U": len(u), "first_day": ev.day.min(), "last_day": ev.day.max(),
       "composers": int(comp.shape[0]), "composer_class_wp": {k: int(v) for k, v in cls_counts.items()},
       "T_late": T, "late_events": int(ev.late.sum()), "pre_2019_08_events": len(old),
       "scope_events": int(ev.scope.sum()), "five_class_removed_by_genre": int((ev.cls.isin(SC) & ev.f_genre).sum()),
       "scope_U": len(us), "scope_U_real": int((us.ccls == "real").sum()),
       "scope_U_by_class": {k: int(v) for k, v in us.ccls.value_counts().items()},
       "scope_U_dated_by_class": {k: int(v) for k, v in us[us.created_y.notna() & (us.created_y <= us.year + 1)].ccls.value_counts().items()},
       "nyphil_person_pairs": len(pairs), "nyphil_weight": int(pairs.n_concerts.sum()),
       "multi_description_events": int(ev.descriptions.str.contains(r"\|").sum()),
       "location_records": len({v for s_ in ev.location for v in s_.split("|") if v}),
       "events_no_description": int((ev.descriptions == "").sum()),
       "real_wp": len(real_w), "real_wp_matched_share": float(real_w.matched.mean()),
       "genre_names": len(GLAB),
       "crh_after_weill": int(((ev.location == "venues/94042") & (ev.day >= ev[ev.location == "venues/1"].day.min())).sum()), "orchestra_roles": len(ro), "orchestra_roles_events_not_in_list": int((~ro.event.isin(ev.event)).sum()),
       "route3_events": int(r3.sum()), "route3_only_events": int((r3 & ~ev.nyp12).sum()),
       "events_in_hall_groups": {g_: int((ev.hall == g_).sum()) for g_ in HG + ["OTHER"]},
       "organizer_271_first_day": ev[ev.organizers.str.contains(r"(?:^|\|)names/271(?:$|\|)", regex=True)].day.min(),
       "scope_events_1961_on": int((ev.scope & (ev.year >= 1961)).sum()),
       "scope_events_1961_on_org258": int((ev.scope & (ev.year >= 1961) & ev.organizers.str.contains(r"(?:^|\|)names/258(?:$|\|)")).sum()),
       "scope_events_1961_on_org7": int((ev.scope & (ev.year >= 1961) & ev.organizers.str.contains(r"(?:^|\|)names/7(?:$|\|)")).sum()),
       "scope_events_1961_on_org271_shared": int((ev.scope & (ev.year >= 1961) & ev.organizers.str.contains(r"(?:^|\|)names/271(?:$|\|)") & ev.organizers.str.contains(r"\|", regex=True)).sum()),
       "chamber_music_hall_after_crh": int(((ev.location == "venues/2") & (ev.day >= ev[ev.location == "venues/94042"].day.min())).sum()),
       "scope_events_1961_on_no_organizer": int((ev.scope & (ev.year >= 1961) & (ev.organizers == "")).sum()),
       "scope_events_1961_on_org271": int((ev.scope & (ev.year >= 1961) & ev.organizers.str.contains(r"(?:^|\|)names/271(?:$|\|)", regex=True)).sum())}
flat = []
for k_, v_ in tot.items():
    flat += [(f"{k_}.{k2}", v2) for k2, v2 in v_.items()] if isinstance(v_, dict) else [(k_, v_)]
save(pd.DataFrame(flat, columns=["key", "value"]), "totals.csv")
pr(json.dumps(tot, ensure_ascii=False))
pr("overlap", json.dumps(r8))
pr("methods (real wp):", real_w.method.value_counts().to_dict())
(PV / "run_log.txt").write_text("\n".join(log), encoding="utf-8")
