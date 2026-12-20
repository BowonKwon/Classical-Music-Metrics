"""Carnegie Hall page (carnegie.html in each language): what one hall's stage held, decade by decade.

Reads only the committed tables under data/derived/carnegie/ (written by carnegie_venue.py and
carnegie_venue_judge.py from the hall's public performance records). Every number in the text is computed
here from those tables. No ranking and no verdict words: counts, shares and intervals side by side.
"""
from __future__ import annotations

import html
import math
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import fig_notes  # noqa: E402
from carnegie_venue_rules import ORDER as KIND_ORDER, OUTSIDE_BUILDING  # noqa: E402
from history_pages import GCSS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data/derived/carnegie"
# published tables (copied to site/data/carnegie/ and listed on the data page)
FILES = ["events_by_decade.csv", "late_registered.csv", "fill_events.csv", "fill_works.csv", "composer_classes.csv",
         "kind_shares.csv", "kind_counts.csv", "kind_shares_without_late.csv",
         "top10_share.csv", "top10_share_without_late.csv", "top10_share_without_student.csv", "top10_composers.csv", "composer_counts.csv",
         "living_share.csv", "work_age.csv", "trends.csv", "trend_triples.csv", "within_decade.csv",
         "nyphil_comparison.csv", "nyphil_comparison_with_choral.csv", "nyphil_overlap.csv", "nyphil_archive_orchestras.csv",
         "name_match_rates.csv", "name_match_methods.csv", "totals.csv", "raw_files.csv",
         # 1.24: rooms, presenters, genre names, and the two-route reference of 1.23
         "halls.csv", "events_by_hall.csv", "kind_shares_by_hall.csv", "top10_share_by_hall.csv", "work_age_by_hall.csv",
         "top10_share_by_organizer.csv", "within_decade_by_organizer.csv", "genres_in_five_kinds.csv", "nyphil_comparison_routes12.csv"]
ALIAS_FILES = ["carnegie_venue_manual.csv"]
SRC = {f: "carnegie" for f in FILES + ALIAS_FILES}
SRC.update({f: "carnegie+nyphil" for f in ["nyphil_comparison.csv", "nyphil_comparison_with_choral.csv", "nyphil_overlap.csv", "nyphil_comparison_routes12.csv",
                                           "name_match_rates.csv", "name_match_methods.csv", "top10_composers.csv", "carnegie_venue_manual.csv"]})
SRC["living_share.csv"] = "carnegie+nyphil+wikidata"
SRC["nyphil_archive_orchestras.csv"] = "nyphil"

KINDS = ["ORCH", "CHORORCH", "BAND", "CHORAL", "CHAMBER", "RECITAL", "EDU", "MIXED", "NONMUSIC", "NONE"]
KIND = {"ORCH": ("관현악", "orchestral"), "CHORORCH": ("합창·관현악", "choral-orchestral"), "BAND": ("관악 합주", "concert band"),
        "CHORAL": ("합창", "choral"), "CHAMBER": ("실내악", "chamber music"), "RECITAL": ("리사이틀·성악", "recitals"),
        "EDU": ("교육·학생 공연", "education and student events"), "MIXED": ("여러 갈래가 섞인 공연", "mixed programs"),
        "NONMUSIC": ("음악 공연이 아닌 행사", "non-musical events"), "NONE": ("종류 표시 없음", "no kind recorded"),
        "SCOPE": ("고전음악 공연 전체", "all classical events")}
# the stacked chart draws eight bands; the table below it keeps all ten kinds
BANDS = [("ORCH", ["ORCH"], "var(--g1)", 1), ("CHOR", ["CHORORCH", "CHORAL"], "var(--g4)", 1), ("CHAMBER", ["CHAMBER"], "var(--g5)", 1),
         ("RECITAL", ["RECITAL"], "var(--g3)", 1), ("EDU", ["EDU"], "var(--gst)", 1), ("OTHER", ["BAND", "MIXED"], "var(--g2)", 1),
         ("NONMUSIC", ["NONMUSIC"], "var(--g6)", 1), ("NONE", ["NONE"], "var(--g6)", .35)]
BAND = {"CHOR": ("합창(관현악과 함께한 것 포함)", "choral (with or without orchestra)"), "OTHER": ("그 밖의 음악 공연", "other musical events")}
COL = {"SCOPE": "var(--g1)", "ORCH": "var(--g5)", "RECITAL": "var(--g3)"}
HG = ["MAIN", "RECITAL_HALL", "ZANKEL"]
HALL = {"MAIN": ("본홀", "main hall"), "RECITAL_HALL": ("리사이틀홀", "recital hall"), "ZANKEL": ("잰클홀", "Zankel Hall"),
        "OTHER": ("그 밖의 공간", "other rooms")}
HCOL = {"MAIN": "var(--g1)", "RECITAL_HALL": "var(--g3)", "ZANKEL": "var(--g5)"}
T = {"ko": {"title": "공연장: 카네기홀", "nav": "카네기홀",
            "lead": "1891년에 문을 연 뉴욕 카네기홀의 공개 공연 기록으로, 한 공연장에서 무엇이 공연되었는지를 10년 단위로 센다. 악단 하나의 선택이 아니라 그 공연장의 기록에 오른 공연을 모두 본다."},
     "en": {"title": "A concert hall: Carnegie Hall", "nav": "Carnegie Hall",
            "lead": "What was put on at one concert hall, counted by decade from the public performance records of Carnegie Hall in New York, which opened in 1891. Not one orchestra's choices, but every event in the hall's records."}}
W = 900
TTL = 'style="font-weight:600;font-size:12px;fill:var(--fg)"'
FG = 'style="fill:var(--fg)"'


def esc(s):
    return html.escape("" if s is None else str(s))


def h1(v, d: int = 1) -> str:
    """Round half up for display, after clearing floating-point noise at the sixth decimal."""
    q = 10 ** d
    return f"{math.floor(round(float(v), 6) * q + 0.5) / q:.{d}f}"


def n0(v) -> str:
    return f"{int(round(float(v))):,}"


def load() -> dict:
    g = lambda f: pd.read_csv(D / f)  # noqa: E731
    d = {f.removesuffix(".csv"): g(f) for f in FILES}
    d["tot"] = dict(zip(d["totals"].key, d["totals"].value))
    d["manual"] = pd.read_csv(ROOT / "data/aliases/carnegie_venue_manual.csv", dtype=str, keep_default_na=False)
    return d


# ───────────── charts ─────────────
def xs(decs, left, pw):
    step = pw / len(decs)
    return {d: left + step * (i + .5) for i, d in enumerate(decs)}, step


def svg_events(ev: pd.DataFrame, k: bool) -> str:
    left, right, top, ph = 62, 16, 56, 230
    H = top + ph + 62
    decs = [int(x) for x in ev.decade]
    X, step = xs(decs, left, W - left - right)
    ymax = math.ceil(ev.events.max() / 2000) * 2000
    Y = lambda v: top + ph - v / ymax * ph  # noqa: E731
    bw = step * .62
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{"10년 단위 공연 수" if k else "Events per decade"}">',
         f'<text x="{left}" y="14" {TTL}>{"카네기홀 기록에 오른 공연 수 — 10년 단위" if k else "Events in the Carnegie Hall records, by decade"}</text>',
         f'<rect x="{left}" y="26" width="11" height="11" rx="2" fill="var(--g1)"/><text x="{left + 16}" y="36">{"그 밖의 공연" if k else "Other events"}</text>',
         f'<rect x="{left + 150}" y="26" width="11" height="11" rx="2" fill="var(--g5)"/><text x="{left + 166}" y="36">{"뒤늦게 등록된 공연 (공연 날짜는 2019년 8월 1일 전, 기록 번호는 그 뒤의 범위)" if k else "Registered late (dated before August 1, 2019, record number in the later range)"}</text>']
    for v in range(0, ymax + 1, 2000):
        o.append(f'<line class="grid" x1="{left}" x2="{W - right}" y1="{Y(v):.1f}" y2="{Y(v):.1f}"/><text x="{left - 6}" y="{Y(v) + 4:.1f}" text-anchor="end">{v:,}</text>')
    for r in ev.itertuples():
        x, base = X[int(r.decade)] - bw / 2, r.events - r.late
        tip = (f"{int(r.decade)}년대: 공연 {int(r.events):,}건, 그 가운데 뒤늦게 등록된 공연 {int(r.late):,}건" if k
               else f"{int(r.decade)}s: {int(r.events):,} events, {int(r.late):,} of them registered late")
        o.append(f'<rect x="{x:.1f}" y="{Y(base):.1f}" width="{bw:.1f}" height="{Y(0) - Y(base):.1f}" fill="var(--g1)"><title>{tip}</title></rect>')
        if r.late > 0:
            o.append(f'<rect x="{x:.1f}" y="{Y(r.events):.1f}" width="{bw:.1f}" height="{Y(base) - Y(r.events):.2f}" fill="var(--g5)"><title>{tip}</title></rect>')
        o.append(f'<text x="{X[int(r.decade)]:.1f}" y="{Y(r.events) - 5:.1f}" text-anchor="middle" {FG}>{int(r.events):,}</text>')
        o.append(f'<text x="{X[int(r.decade)]:.1f}" y="{top + ph + 15}" text-anchor="middle">{int(r.decade)}{"" if k else "s"}</text>')
    o.append(f'<text x="{left + (W - left - right) / 2:.1f}" y="{H - 24}" text-anchor="middle">{"공연한 연대 (가로) · 그 연대의 공연 수 (세로)" if k else "Decade of the event (horizontal) · events in that decade (vertical)"}</text>')
    o.append(f'<text x="{left + (W - left - right) / 2:.1f}" y="{H - 8}" text-anchor="middle">{"1890년대는 1891년 3월부터, 2020년대는 2026년 11월까지" if k else "The 1890s start in March 1891; the 2020s run to November 2026"}</text>')
    o.append("</svg>")
    return "".join(o)


def band_shares(ks: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({key: ks[[f"pct_{c}" for c in cols]].sum(axis=1) for key, cols, _, _ in BANDS}).set_index(ks.decade.astype(int))


def band_name(key: str, k: bool) -> str:
    return (BAND.get(key) or KIND[key])[0 if k else 1]


def svg_kinds(ks: pd.DataFrame, k: bool) -> str:
    left, right, top, ph = 52, 16, 62, 260
    H = top + ph + 44
    bs = band_shares(ks)
    decs = list(bs.index)
    X, step = xs(decs, left, W - left - right)
    bw = step * .7
    Y = lambda v: top + ph - v / 100 * ph  # noqa: E731
    flag = dict(zip(ks.decade.astype(int), ks.flag_backfill))
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{"연대별 공연 종류 구성비" if k else "Kinds of event by decade, as shares"}">',
         f'<text x="{left}" y="14" {TTL}>{"연대마다 공연 종류가 차지하는 몫 — 막대 하나가 그 연대의 공연 전체(100%)" if k else "Share of each kind of event by decade — one bar is all the events of that decade (100%)"}</text>',
         f'<text x="{left}" y="32" {FG}>{"* 뒤늦은 등록에 따라 값이 크게 달라지는 연대 — 뒤늦게 등록된 공연을 빼면 어느 한 종류의 몫이 5%p 이상 달라진다" if k else "* Decade sensitive to late registration — without the events registered late, the share of at least one kind moves by 5 points or more"}</text>']
    for v in range(0, 101, 20):
        o.append(f'<line class="grid" x1="{left}" x2="{W - right}" y1="{Y(v):.1f}" y2="{Y(v):.1f}"/><text x="{left - 6}" y="{Y(v) + 4:.1f}" text-anchor="end">{v}%</text>')
    for d_ in decs:
        acc = 0.0
        for key, _, color, op in BANDS:
            v = float(bs.at[d_, key])
            tip = f"{d_}{'년대' if k else 's'} — {band_name(key, k)} {h1(v)}%"
            o.append(f'<rect x="{X[d_] - bw / 2:.1f}" y="{Y(acc + v):.1f}" width="{bw:.1f}" height="{max(Y(acc) - Y(acc + v), 0):.2f}" fill="{color}" fill-opacity="{op}"><title>{tip}</title></rect>')
            acc += v
        o.append(f'<text x="{X[d_]:.1f}" y="{top + ph + 15}" text-anchor="middle">{d_}{"" if k else "s"}</text>')
        if flag[d_]:
            o.append(f'<text x="{X[d_]:.1f}" y="{top - 3}" text-anchor="middle" style="font-weight:600;font-size:15px;fill:var(--fg)">*</text>')
    o.append(f'<text x="{left + (W - left - right) / 2:.1f}" y="{H - 8}" text-anchor="middle">{"공연한 연대 (가로) · 그 연대 공연 가운데 각 종류의 몫 (세로)" if k else "Decade of the event (horizontal) · share of that decade’s events (vertical)"}</text>')
    o.append("</svg>")
    leg = '<div class="legend">' + "".join(f'<span style="--c:{c if op == 1 else f"color-mix(in srgb, {c} {round(op * 100)}%, transparent)"}">{esc(band_name(key, k))}</span>' for key, _, c, op in BANDS) + "</div>"
    return leg + "".join(o)


def svg_series(series, k: bool, title: str, xlabel: str, ymax: float, ystep: float, unit: str, lines: bool, band=None, tipf=None) -> str:
    """series: [(key, label, color, [(decade, value, lo, hi)])]. lines=False: dots with an interval bar, set side by side.
    lines=True: dots joined by a line (never across a missing decade). band: (color, [(decade, lo, hi)]) drawn as an area."""
    left, right, top, ph = 56, 16, 34, 250
    H = top + ph + 44
    decs = sorted({r[0] for s in series for r in s[3]})
    X, step = xs(decs, left, W - left - right)
    Y = lambda v: top + ph - v / ymax * ph  # noqa: E731
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{esc(title)}">', f'<text x="{left}" y="14" {TTL}>{esc(title)}</text>']
    v = 0.0
    while v <= ymax + 1e-9:
        o.append(f'<line class="grid" x1="{left}" x2="{W - right}" y1="{Y(v):.1f}" y2="{Y(v):.1f}"/><text x="{left - 6}" y="{Y(v) + 4:.1f}" text-anchor="end">{v:.0f}{unit}</text>')
        v += ystep
    for d_ in decs:
        o.append(f'<text x="{X[d_]:.1f}" y="{top + ph + 15}" text-anchor="middle">{d_}{"" if k else "s"}</text>')
    if band:
        color, rows, band_label = band
        pts = [f"{X[d_]:.1f},{Y(hi):.1f}" for d_, lo, hi in rows] + [f"{X[d_]:.1f},{Y(lo):.1f}" for d_, lo, hi in reversed(rows)]
        o.append(f'<polygon points="{" ".join(pts)}" fill="{color}" fill-opacity=".16"/>')
    for i, (key, label, color, rows) in enumerate(series):
        off = 0 if lines else (i - (len(series) - 1) / 2) * 14
        if lines:
            seg = []
            for j, r in enumerate(rows):
                if j and r[0] - rows[j - 1][0] != 10 and seg:
                    o.append(f'<polyline points="{" ".join(seg)}" fill="none" stroke="{color}" stroke-width="{2.4 if i == 0 else 1.4}"/>')
                    seg = []
                seg.append(f"{X[r[0]]:.1f},{Y(r[1]):.1f}")
            if len(seg) > 1:
                o.append(f'<polyline points="{" ".join(seg)}" fill="none" stroke="{color}" stroke-width="{2.4 if i == 0 else 1.4}"/>')
        for d_, val, lo, hi in rows:
            x = X[d_] + off
            tip = esc(tipf(key, label, d_, val, lo, hi)) if tipf else ""
            if hi - lo > 1e-9:
                o.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{Y(lo):.1f}" y2="{Y(hi):.1f}" stroke="{color}" stroke-width="{3 if lines else 5}" stroke-opacity="{1 if lines else .35}" stroke-linecap="round"><title>{tip}</title></line>')
            o.append(f'<circle cx="{x:.1f}" cy="{Y(val):.1f}" r="{3.2 if lines else 4.2}" fill="{color}"><title>{tip}</title></circle>')
    o.append(f'<text x="{left + (W - left - right) / 2:.1f}" y="{H - 8}" text-anchor="middle">{esc(xlabel)}</text>')
    o.append("</svg>")
    leg = '<div class="legend">' + "".join(f'<span style="--c:{c}">{esc(lab)}</span>' for _, lab, c, _ in series) + (f'<span style="--c:color-mix(in srgb, {band[0]} 16%, transparent)">{esc(band[2])}</span>' if band else "") + "</div>"
    return leg + "".join(o)


def glance(k: bool, what: str, seen: str, caution: str) -> str:
    h = ("한눈에 보기", "무엇을 보는 면인가", "무엇이 보이는가", "조심할 것") if k else ("At a glance", "What this page looks at", "What shows", "Watch for")
    return f"<aside class='glance'><p class='glance-h'>{h[0]}</p><dl><dt>{h[1]}</dt><dd>{what}</dd><dt>{h[2]}</dt><dd>{seen}</dd><dt>{h[3]}</dt><dd>{caution}</dd></dl></aside>"


def simple_table(head, rows, num_from=1) -> str:
    th = "".join(f"<th{' class=num' if i >= num_from else ''}>{esc(h)}</th>" for i, h in enumerate(head))
    tr = "".join("<tr>" + "".join(f"<td{' class=num' if i >= num_from else ''}>{c}</td>" for i, c in enumerate(r)) + "</tr>" for r in rows)
    return f"<div class='wrap'><table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>"


def folded(summary: str, inner: str) -> str:
    return f"<details><summary style='cursor:pointer;color:var(--fg2);font-size:.9rem;margin:.3rem 0'>{esc(summary)}</summary>{inner}</details>"


def listing(items, k: bool) -> str:
    items = [str(x) for x in items]
    if k:
        return " · ".join(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


# ───────────── page ─────────────
def render(lang: str, name) -> str:
    """Page body. name(nyphil canonical name, lang) comes from orchestra_pages."""
    k = lang == "ko"
    d = load()
    tot = d["tot"]
    Tn = lambda key: int(float(tot[key]))  # noqa: E731
    dl = lambda y: f"{int(y)}{'년대' if k else 's'}"  # noqa: E731
    kn = lambda c: KIND[c][0 if k else 1]  # noqa: E731
    tr_ = d["trends"]

    def trend(ind, grp, direction):
        r = tr_[(tr_.indicator == ind) & (tr_.group == grp) & (tr_.direction == direction)]
        return None if r.empty else r.iloc[0]

    def ex(r):
        ds = [int(v) for v in (r.ex1, r.ex2, r.ex3)]
        return (" · ".join(str(v) for v in ds) + "년대") if k else listing([f"{v}s" for v in ds], False)

    ev = d["events_by_decade"]
    ks = d["kind_shares"].copy()
    ks["decade"] = ks.decade.astype(int)
    K = ks.set_index("decade")
    t10 = d["top10_share"]
    liv, age = d["living_share"], d["work_age"]
    cell = lambda df, grp: df[df.group == grp].set_index("decade")  # noqa: E731
    tS, tO = cell(t10, "SCOPE"), cell(t10, "ORCH")
    lS, lO, lR = cell(liv, "SCOPE"), cell(liv, "ORCH"), cell(liv, "RECITAL")
    aS, aO, aR = cell(age, "SCOPE"), cell(age, "ORCH"), cell(age, "RECITAL")
    first, last = int(ev.decade.min()), int(ev.decade.max())
    cls_wp = {c: Tn(f"composer_class_wp.{c}") for c in ("real", "virtual", "missing", "partial")}
    wp_all = Tn("work_performances")
    share = lambda c: h1(100 * cls_wp[c] / wp_all)  # noqa: E731
    flagged = [int(x) for x in ks[ks.flag_backfill].decade]
    assert flagged, "no decade is flagged as being filled in: rewrite the notes of section 2"
    low_liv = int(lS.alive_point.idxmin())
    old_age = int(aS.age_median.idxmax())
    td, lv_d, ag_u = trend("top10_share", "SCOPE", "down"), trend("living_share", "SCOPE", "down"), trend("work_age", "SCOPE", "up")
    tdo = trend("top10_share", "ORCH", "down")
    assert td is not None and tdo is not None and lv_d is not None and ag_u is not None, "a trend the text relies on is gone"
    assert trend("top10_share", "SCOPE", "up") is None and trend("living_share", "SCOPE", "up") is None and trend("work_age", "SCOPE", "down") is None

    b = [f"<style>{GCSS}</style><div class='hero'><h1>{T[lang]['title']}</h1><p class='lead'>{T[lang]['lead']}</p></div>"]
    if k:
        b.append(glance(True,
                        f"카네기홀이 공개한 공연 기록에서 {tot['first_day'][:4]}년부터 {tot['last_day'][:4]}년까지의 공연 {Tn('events'):,}건과 그 프로그램에 실린 곡을 세어, 공연의 종류, 작곡가 쏠림, 살아 있는 작곡가의 몫, 곡의 나이를 10년 단위로 본다. 6절에서는 그 가운데 몇 값을 세 홀과 주최로 나누어 본다.",
                        f"고전음악 공연에서 가장 많이 연주된 작곡가 열 명의 몫은 {dl(first)} {h1(tS.at[first, 'top10_med'])}%에서 {dl(last)} {h1(tS.at[last, 'top10_med'])}%로 낮아졌다(곡 수를 같게 맞춘 값). "
                        f"공연 당시 살아 있던 작곡가의 곡은 {dl(first)} {h1(lS.at[first, 'alive_point'])}%에서 {dl(low_liv)} {h1(lS.at[low_liv, 'alive_point'])}%까지 줄었고 {dl(last)}에는 {h1(lS.at[last, 'alive_point'])}%다. "
                        f"연주된 곡의 나이는 가운데 값이 {dl(first)} {h1(aS.at[first, 'age_median'], 0)}년에서 {dl(old_age)} {h1(aS.at[old_age, 'age_median'], 0)}년까지 늘었고 {dl(last)}에는 {h1(aS.at[last, 'age_median'], 0)}년이다.",
                        f"기록 번호로 미루어 보면 이 목록에는 옛 공연이 나중에 보태졌다({listing([str(x) for x in flagged], True)}년대가 특히 그렇다). 그래서 연대별 공연 수가 늘고 준 것을 무대의 변화로 읽지 않는다. 나중에 보태진 몫이 홀마다 크게 달라, 홀 사이의 차이도 레퍼토리의 차이로 읽지 않는다(6절). 이 공연장의 기록일 뿐이고, 순위나 평가가 아니다."))
    else:
        b.append(glance(False,
                        f"From Carnegie Hall's public performance records: {Tn('events'):,} events from {tot['first_day'][:4]} to {tot['last_day'][:4]} and the works on their programs, counted by decade — the kinds of event, how concentrated the composers are, the share of living composers and the age of the works. Section 6 splits some of them by the three rooms and by presenter.",
                        f"At classical events the ten most performed composers took {h1(tS.at[first, 'top10_med'])}% in the {dl(first)} and {h1(tS.at[last, 'top10_med'])}% in the {dl(last)}, a fall (at equal numbers of works). "
                        f"Works by composers alive at the time fell from {h1(lS.at[first, 'alive_point'])}% in the {dl(first)} to {h1(lS.at[low_liv, 'alive_point'])}% in the {dl(low_liv)} and stand at {h1(lS.at[last, 'alive_point'])}% in the {dl(last)}. "
                        f"The median age of the works performed rose from {h1(aS.at[first, 'age_median'], 0)} years in the {dl(first)} to {h1(aS.at[old_age, 'age_median'], 0)} in the {dl(old_age)} and is {h1(aS.at[last, 'age_median'], 0)} in the {dl(last)}.",
                        f"Judging by record numbers, old events were added to this record later (most of all in the {listing([f'{x}s' for x in flagged], False)}), so a rise or fall in the number of events per decade is not read as a change on the stage. How much was added later differs widely between rooms, so differences between rooms are not read as differences in repertoire either (section 6). The record covers this hall only; it is not a ranking or an assessment."))

    # ── 1 the record
    E = ev.set_index("decade")
    big = int(E.late.idxmax())
    late_n, pre_n = Tn("late_events"), Tn("pre_2019_08_events")
    fe, fw = d["fill_events"].set_index("decade"), d["fill_works"].set_index("decade")
    b.append(f"<h2 id='record'>1. {'이 기록은 무엇인가' if k else 'What the record is'}</h2>")
    if k:
        b.append(f"<p>카네기홀은 1891년부터의 공연 기록 데이터를 CC0(권리를 내려놓고 누구나 쓸 수 있게 공개한다는 표시)로 공개해 두었다. 이 면은 그 기록을 2026년 11월 19일에 받은 판으로 센다. 공연은 {Tn('events'):,}건이고 날짜는 {tot['first_day']}부터 {tot['last_day']}까지다. "
                 f"공연마다 프로그램에 실린 곡이 따로 적혀 있어 「곡 공연」이 {wp_all:,}줄이다. 이 면에서 세는 단위는 「한 공연의 프로그램에 실린 한 작품 = 1」이고, 한 공연에 같은 작품이 두 번 적힌 것을 하나로 치면 {Tn('U'):,}건이다. 기록의 장소 칸에는 번호가 {Tn('location_records')}가지 있고, 번호마다의 홀 이름은 2026년 12월 19일에 따로 받아 확인했다. 2~5절은 장소를 가르지 않고 모두 세고, 6절에서 세 홀로 나누어 본다.</p>")
        b.append(f"<p>곡 공연 줄의 작곡가 칸은 네 가지다. 실제 사람 이름이 적힌 줄이 {cls_wp['real']:,}줄({share('real')}%)이다(기록이 사람으로 분류한 이름이라, Terem Quartet 같은 연주 단체 이름이 섞인 예도 있다). 「Anonymous」(이름 모름) 「Various Composers」(여러 작곡가)처럼 특정한 사람을 가리키지 않는 가상 기록 여섯 개 가운데 하나가 적힌 줄이 {cls_wp['virtual']:,}줄({share('virtual')}%), "
                 f"작곡가 칸이 빈 줄이 {cls_wp['missing']:,}줄({share('missing')}%), 성만 적힌 줄이 {cls_wp['partial']:,}줄({share('partial')}%)이다. 3절의 작곡가 쏠림, 4절의 살아 있는 작곡가, 5절의 비교는 실제 사람 이름이 적힌 곡만으로 센다(3절은 성만 적힌 곡도 넣는다). 4절의 곡의 나이만은 작곡가 칸이 무엇이든 작곡 연도가 적힌 곡을 센다(연도 오류로 본 곡은 뺀다, 4절).</p>")
    else:
        b.append(f"<p>Carnegie Hall publishes the data of its performance records from 1891 on under CC0 (a public-domain dedication: anyone may use the data). This page counts the records as downloaded on November 19, 2026: {Tn('events'):,} events dated from {tot['first_day']} to {tot['last_day']}. "
                 f"Each event lists the works on its program, {wp_all:,} work-performance rows in all. The unit on this page is one work on one event's program; counting a work listed twice in one event once gives {Tn('U'):,}. The location field of the records holds {Tn('location_records')} different numbers; the name of the room behind each number was looked up separately on December 19, 2026. Sections 2 to 5 count all rooms together; section 6 looks at three of them apart.</p>")
        b.append(f"<p>The composer field of a work-performance row is one of four things: the name of an actual person ({cls_wp['real']:,} rows, {share('real')}%; these are the names the records class as persons, and a few are ensembles such as the Terem Quartet); one of six stand-in records that name no particular person, such as \"Anonymous\" or \"Various Composers\" ({cls_wp['virtual']:,} rows, {share('virtual')}%); "
                 f"empty ({cls_wp['missing']:,} rows, {share('missing')}%); or a surname only ({cls_wp['partial']:,} rows, {share('partial')}%). Concentration (section 3), living composers (section 4) and the comparison in section 5 count only works with an actual person's name (section 3 also keeps the surname-only rows). The age of the works in section 4 alone counts the works with a year of composition, whatever the composer field holds (less those treated as year errors; see section 4).</p>")
    b.append(fig_notes.fx(svg_events(ev, k), ("카네기홀 공연 기록에 오른 공연 수를 10년 단위로 그린 그림이다." if k else "The number of events in the Carnegie Hall records, decade by decade."), dict(
        how=(f"막대 하나가 한 연대이고 높이가 그 연대의 공연 수다. 막대 위쪽의 색이 다른 부분이 「뒤늦게 등록된 공연」이다. 기록 번호가 등록 순서를 따른다고 보고, 2019년 8월 1일부터 열린 공연들의 번호 가운데 아래에서 1% 자리(소수점 아래를 버려 {Tn('T_late'):,})를 기준으로 삼았다. 공연 날짜는 2019년 8월 1일 전인데 번호가 그 기준 이상인 공연이 뒤늦게 등록된 공연이다. 2019년 8월 1일 전 공연 {pre_n:,}건 가운데 {late_n:,}건이다." if k else
             f"Each bar is a decade and its height is the number of events. The differently colored top of a bar is the events registered late. Taking record numbers to follow the order of registration, the cut-off is the first percentile ({Tn('T_late'):,}, rounded down) of the numbers of events held on or after August 1, 2019; an event dated before that day whose number is at or above the cut-off counts as registered late. That is {late_n:,} of the {pre_n:,} events before August 1, 2019."),
        one=(f"{dl(big)} 막대는 {int(E.at[big, 'events']):,}건이고, 그 가운데 {int(E.at[big, 'late']):,}건({h1(100 * E.at[big, 'late'] / E.at[big, 'events'])}%)이 뒤늦게 등록된 공연이다." if k else
             f"The bar for the {dl(big)} stands at {int(E.at[big, 'events']):,} events, {int(E.at[big, 'late']):,} of them ({h1(100 * E.at[big, 'late'] / E.at[big, 'events'])}%) registered late."),
        mis=("막대가 높다고 그 연대에 공연이 더 많이 열렸다고 읽지 않는다. 기록 번호로 보면 옛 공연이 나중에 목록에 보태졌으므로, 높이에는 「공연이 얼마나 열렸나」와 「기록이 얼마나 채워졌나」가 함께 들어 있다. 2019년 8월 1일부터 열린 공연은 이 기준으로는 뒤늦게 등록된 공연이 될 수 없다." if k else
             "A taller bar does not mean that more events took place in that decade. Judging by record numbers, old events were added to the record later, so the height mixes how many events took place with how far the record has been filled in. By this rule an event held on or after August 1, 2019 cannot count as registered late.")), lang))
    ft = pd.DataFrame({"dec": [dl(x) for x in ev.decade], "events": ev.events.values, "late": ev.late.values, "late_share": (ev.late / ev.events).values,
                       "desc": fe.loc[ev.decade, "description"].values, "wp": fw.loc[ev.decade, "wp"].values, "creator": fw.loc[ev.decade, "creator"].values,
                       "work_year": fw.loc[ev.decade, "work_year"].values})
    return_table = lambda df, cols, tid: _table(df, cols, tid, lang)  # noqa: E731
    b.append(return_table(ft, [("dec", "연대" if k else "decade", None), ("events", "공연" if k else "events", ",.0f"), ("late", "뒤늦게 등록" if k else "registered late", ",.0f"),
                               ("late_share", "공연 가운데 그 몫" if k else "share of the events", ".1%"), ("desc", "공연 종류가 적힌 공연" if k else "events with a kind", ".1%"), ("wp", "곡 공연 줄" if k else "work-performance rows", ",.0f"),
                               ("creator", "작곡가 칸이 찬 줄" if k else "rows with a composer", ".1%"), ("work_year", "작곡 연도가 적힌 줄" if k else "rows with a year of composition", ".1%")], "chrec"))

    # ── 2 kinds of event
    bs = band_shares(ks)
    orch_peak = int(K.pct_ORCH.idxmax())
    nm_since = int(K.index[K.index >= 1980].min())
    nm_max = K.loc[K.index >= nm_since, "pct_NONMUSIC"].max()
    multi = Tn("multi_description_events")
    fl_big = int(K.loc[flagged, "maxdiff_pp"].idxmax())
    none_lo, none_hi = K.pct_NONE.min(), K.pct_NONE.max()
    b.append(f"<h2 id='kinds'>2. {'무대의 쓰임 — 공연의 종류' if k else 'What the stage was used for: kinds of event'}</h2>")
    b.append(fig_notes.fx(svg_kinds(ks, k), ("카네기홀에서 열린 공연을 종류로 나누고, 연대마다 각 종류가 차지하는 몫을 쌓아 그린 그림이다." if k else "Events at Carnegie Hall divided by kind, with each kind's share stacked for every decade."), dict(
        how=(f"막대 하나가 한 연대의 공연 전체(100%)이고, 색깔 칸의 높이가 그 종류의 몫이다. 종류는 카네기홀 기록의 공연 설명 칸을 따랐다. 설명이 여럿 붙은 공연({multi:,}건)은 8절에 적은 순서에서 먼저 맞는 종류 하나에 넣었다. 그림은 열 종류를 여덟 칸으로 묶어 그렸다. 「{band_name('CHOR', True)}」은 표의 {kn('CHORORCH')}과 {kn('CHORAL')}을 더한 칸이고, 「{band_name('OTHER', True)}」은 {kn('BAND')}와 {kn('MIXED')}(자선 공연 · 헌정 공연 · 방송 등)을 더한 칸이다. 열 종류를 다 나눈 값은 아래 표에 있다." if k else
             f"Each bar is all the events of one decade (100%), and the height of a colored band is that kind's share. Kinds follow the description field of the hall's records. An event with several descriptions ({multi:,} events) goes to the first kind that fits, in the order given in section 8. The chart draws the ten kinds as eight bands: \"{band_name('CHOR', False)}\" adds the table's {kn('CHORORCH')} and {kn('CHORAL')} columns, and \"{band_name('OTHER', False)}\" adds {kn('BAND')} and {kn('MIXED')} (benefits, tributes, broadcasts and the like). The table below keeps all ten kinds apart."),
        one=(f"{dl(orch_peak)} 막대에서 {kn('ORCH')} 칸은 {h1(K.at[orch_peak, 'pct_ORCH'])}%다. 그 연대의 공연 {int(K.at[orch_peak, 'events']):,}건 가운데 그만큼이 관현악 공연으로 적혀 있다는 뜻이다. {dl(last)}에는 {h1(K.at[last, 'pct_ORCH'])}%다." if k else
             f"In the bar for the {dl(orch_peak)} the {kn('ORCH')} band is {h1(K.at[orch_peak, 'pct_ORCH'])}%: that share of the decade's {int(K.at[orch_peak, 'events']):,} events is recorded as orchestral. In the {dl(last)} it is {h1(K.at[last, 'pct_ORCH'])}%."),
        nums=(f"{kn('ORCH')} 공연의 몫이 가장 큰 연대는 {dl(orch_peak)}({h1(K.at[orch_peak, 'pct_ORCH'])}%)다. {kn('NONMUSIC')}(모임 · 강연 · 종교 행사 등)는 {dl(first)}에 {h1(K.at[first, 'pct_NONMUSIC'])}%였고, {dl(nm_since)}부터는 어느 연대에서도 {h1(nm_max)}%를 넘지 않는다. {kn('EDU')}은 {dl(last - 10)} {h1(K.at[last - 10, 'pct_EDU'])}%, {dl(last)} {h1(K.at[last, 'pct_EDU'])}%다." if k else
              f"The {kn('ORCH')} share is largest in the {dl(orch_peak)} ({h1(K.at[orch_peak, 'pct_ORCH'])}%). {kn('NONMUSIC').capitalize()} (meetings, lectures, religious events and the like) were {h1(K.at[first, 'pct_NONMUSIC'])}% in the {dl(first)}; from the {dl(nm_since)} on they stay at or below {h1(nm_max)}% in every decade. {kn('EDU').capitalize()} take {h1(K.at[last - 10, 'pct_EDU'])}% in the {dl(last - 10)} and {h1(K.at[last, 'pct_EDU'])}% in the {dl(last)}."),
        mis=(f"구성비는 그 시기에 열린 공연뿐 아니라 목록이 얼마나 채워졌는지도 담는다. 별표(*)를 붙인 {listing([str(x) for x in flagged], True)}년대는, 뒤늦게 등록된 공연을 빼고 다시 계산하면 어느 한 종류의 몫이 5%p(백분율 값의 차이) 이상 달라지는 연대다. "
             f"예를 들어 {dl(fl_big)}는 공연의 {h1(K.at[fl_big, 'late_share_pct'])}%가 뒤늦게 등록된 것이고, 그것을 빼면 「{kn(K.at[fl_big, 'maxdiff_class'])}」의 몫이 {h1(K.at[fl_big, 'maxdiff_pp'])}%p 달라진다. 이 연대들의 구성비는 기록이 더 보태지면 바뀔 수 있다. 공연 종류가 적혀 있지 않은 공연도 연대마다 {h1(none_lo)}~{h1(none_hi)}% 있다." if k else
             f"The shares reflect how far the record has been filled in as well as what took place. The decades marked with an asterisk ({listing([f'{x}s' for x in flagged], False)}) are those where at least one kind's share moves by 5 percentage points or more when the events registered late are left out. "
             f"In the {dl(fl_big)}, for example, {h1(K.at[fl_big, 'late_share_pct'])}% of the events were registered late, and without them the share of {kn(K.at[fl_big, 'maxdiff_class'])} moves by {h1(K.at[fl_big, 'maxdiff_pp'])} points. The shares of these decades may change if more records are added. Events with no kind recorded make up {h1(none_lo)}% to {h1(none_hi)}% of a decade.")), lang))
    kt = pd.DataFrame({"dec": [dl(x) for x in K.index], "events": K.events.values, **{c: K[f"pct_{c}"].values / 100 for c in KINDS},
                       "late": K.late_share_pct.values / 100, "flag": [("뒤늦은 등록에 민감" if k else "sensitive to late registration") if f else "" for f in K.flag_backfill]})
    b.append(return_table(kt, [("dec", "연대" if k else "decade", None), ("events", "공연" if k else "events", ",.0f")] + [(c, kn(c), ".1%") for c in KINDS]
                          + [("late", "뒤늦게 등록된 공연" if k else "registered late", ".1%"), ("flag", "표시" if k else "mark", None)], "chkind"))

    # ── 3 whose music
    N_DRAW, REPS = 1000, 200
    scope_ev, removed = Tn("scope_events"), Tn("five_class_removed_by_genre")
    sU, sReal = Tn("scope_U"), Tn("scope_U_by_class.real")
    top = d["top10_composers"]

    def cname(ny_name, label):
        return name(ny_name, lang) if isinstance(ny_name, str) and ny_name else label

    lead = {int(x): top[(top.group == "SCOPE") & (top.decade == x) & (top["rank"] == 1)].iloc[0] for x in (first, last)}
    tl, ts = cell(d["top10_share_without_late"], "SCOPE"), cell(d["top10_share_without_student"], "SCOPE")
    mm = t10.dropna(subset=["top10_med"]).merge(d["top10_share_without_late"].dropna(subset=["top10_med"]), on=["decade", "group"], suffixes=("", "_x"))
    apart = int(((mm.top10_lo > mm.top10_hi_x) | (mm.top10_lo_x > mm.top10_hi)).sum())
    shown_cells = int(mm.group.isin(["SCOPE", "ORCH"]).sum())   # the cells drawn in the chart
    stud_gap = (ts.top10_med - tS.top10_med).abs().max()
    b.append(f"<h2 id='composers'>3. {'누구의 음악인가 — 작곡가 쏠림' if k else 'Whose music? Concentration on a few composers'}</h2>")
    if k:
        b.append(f"<p>3절부터 작곡가를 세는 값은 「고전음악 공연」만으로 낸다(5절의 날짜 대조와 6절의 홀별 공연 수 · 종류 몫은 2절처럼 고전음악 공연으로 거르지 않는다). 「고전음악 공연」은 {listing([kn(c) for c in ('ORCH', 'CHORORCH', 'CHORAL', 'CHAMBER', 'RECITAL')], True)} 다섯 종류의 공연에서(「{kn('RECITAL')}」은 독주회 · 이중주회 · 합동 리사이틀 · 성악 공연으로 적힌 공연이다), 장르 칸에 opera 밖의 장르(dance · pop music · jazz 등)가 적힌 공연 {removed:,}건을 뺀 {scope_ev:,}건이다(규칙은 8절). "
                 f"그 프로그램에 실린 곡은 {sU:,}건이고(1절에서 정한 단위로 센 수다. 줄 수가 아니다), 실제 사람 이름이 적힌 곡이 {sReal:,}건({h1(100 * sReal / sU)}%)이다. 누가 연 공연인지(주최 칸에 카네기홀이 적혔는지, 다른 주최가 적혔는지)는 가르지 않고 함께 센다(나누어 본 값은 6절).</p>")
    else:
        b.append(f"<p>From section 3 on, the values that count composers use classical events only (the date check in section 5 and the room counts and kind shares in section 6 are not limited to classical events, as in section 2). Classical events are the events of five kinds ({listing([kn(c) for c in ('ORCH', 'CHORORCH', 'CHORAL', 'CHAMBER', 'RECITAL')], False)}; recitals here are solo, duo and joint recitals and vocal performances), less {removed:,} whose genre field holds a genre other than opera (dance, pop music, jazz and others) — {scope_ev:,} events (the rule is in section 8). "
                 f"Their programs carry {sU:,} works (in the unit of section 1, not rows), {sReal:,} of them ({h1(100 * sReal / sU)}%) with an actual person's name. Events are counted together whoever presented them (the hall itself or another presenter); section 6 looks at them apart.</p>")
    ser = [(g_, kn(g_), COL[g_], [(int(r.Index), r.top10_med, r.top10_lo, r.top10_hi) for r in df.dropna(subset=["top10_med"]).itertuples()]) for g_, df in (("SCOPE", tS), ("ORCH", tO))]
    tip3 = lambda key, lab, d_, v, lo, hi: (f"{d_}년대 {lab}: 가운데 값 {h1(v)}%, 200번 가운데 약 95%가 {h1(lo)}~{h1(hi)}%" if k else f"{d_}s, {lab}: median {h1(v)}%, about 95% of 200 draws between {h1(lo)}% and {h1(hi)}%")  # noqa: E731
    b.append(fig_notes.fx(
        svg_series(ser, k, f"가장 많이 연주된 작곡가 열 명의 몫 — 연대마다 곡 {N_DRAW:,}건으로 맞춘 값" if k else f"Share of the ten most performed composers — every decade cut to {N_DRAW:,} works",
                   "공연한 연대 (가로) · 상위 열 명의 곡이 차지하는 몫 (세로) — 위쪽일수록 적은 수의 작곡가에게 몰려 있다" if k else "Decade of the event (horizontal) · share of works by the top ten (vertical) — higher means more concentrated on a few composers",
                   60, 10, "%", False, tipf=tip3),
        ("고전음악 공연 전체와 그 가운데 관현악 공연에서, 가장 많이 연주된 작곡가 열 명의 곡이 차지하는 몫을 연대마다 점으로 그린 그림이다." if k else "The share of works by the ten most performed composers, one dot per decade, for all classical events and for the orchestral events among them."), dict(
            how=(f"연대마다 곡 수가 다르고, 곡이 적으면 상위 열 명의 몫이 커지기 쉽다. 그래서 연대마다 곡 {N_DRAW:,}건을 무작위로 {REPS}번 뽑아 그때마다 상위 열 명의 몫을 냈다. 점은 {REPS}번의 가운데 값(중앙값)이고, 옅은 세로 막대는 {REPS}번의 값에서 아래 2.5%와 위 2.5%를 뺀 범위다(약 95%). 「상위 열 명」은 연대마다, 뽑을 때마다 다시 정한다." if k else
                 f"Decades differ in size, and the top-ten share tends to be higher when there are fewer works. So for each decade {N_DRAW:,} works were drawn at random {REPS} times and the top-ten share was taken each time. The dot is the median of the {REPS} draws and the light vertical bar runs from the 2.5th to the 97.5th percentile of the draws (about 95% of them). The top ten are found anew for every decade and every draw."),
            one=(f"{kn('ORCH')} 공연의 {dl(first)} 점은 {h1(tO.at[first, 'top10_med'])}%다. 그 연대 관현악 공연의 곡(작곡가 이름이 적힌 곡)에서 {N_DRAW:,}건을 뽑으면 그 안에서 가장 많이 나온 작곡가 열 명의 곡이 {h1(tO.at[first, 'top10_med'] * N_DRAW / 100, 0)}건쯤이라는 뜻이다(뽑을 때마다 열 명을 새로 센다). {dl(last)}의 점은 {h1(tO.at[last, 'top10_med'])}%다." if k else
                 f"The {dl(first)} dot for {kn('ORCH')} events is at {h1(tO.at[first, 'top10_med'])}%: of {N_DRAW:,} works with a named composer drawn from that decade's orchestral programs, about {h1(tO.at[first, 'top10_med'] * N_DRAW / 100, 0)} are by the ten composers most frequent in that draw (the ten are counted afresh in each draw). The {dl(last)} dot is at {h1(tO.at[last, 'top10_med'])}%."),
            nums=(f"{kn('SCOPE')}의 몫은 {dl(first)} {h1(tS.at[first, 'top10_med'])}%에서 {dl(last)} {h1(tS.at[last, 'top10_med'])}%로, {kn('ORCH')} 공연은 {h1(tO.at[first, 'top10_med'])}%에서 {h1(tO.at[last, 'top10_med'])}%로 낮아졌다. 서로 20년 이상 떨어진 세 연대의 막대가 겹치지 않으면서 차례로 내려가는 조합이 전체에서 {int(td.triples)}개(예: {ex(td)}), 관현악에서 {int(tdo.triples)}개(예: {ex(tdo)})다. "
                  f"{kn('SCOPE')}에서 연대마다 가장 많이 연주된 작곡가 한 사람과 그 몫(곡 수를 맞추지 않은 그대로의 값, 아래 표): {dl(first)} {esc(cname(lead[first].nyphil_name, lead[first]['name']))} {h1(lead[first].share_pct)}%, {dl(last)} {esc(cname(lead[last].nyphil_name, lead[last]['name']))} {h1(lead[last].share_pct)}%." if k else
                  f"The share fell from {h1(tS.at[first, 'top10_med'])}% in the {dl(first)} to {h1(tS.at[last, 'top10_med'])}% in the {dl(last)} for {kn('SCOPE')}, and from {h1(tO.at[first, 'top10_med'])}% to {h1(tO.at[last, 'top10_med'])}% for {kn('ORCH')} events. Sets of three decades, each at least 20 years from the next, whose bars step down without overlapping number {int(td.triples)} for all classical events (for example the {ex(td)}) and {int(tdo.triples)} for orchestral events (for example the {ex(tdo)}). "
                  f"The single most performed composer at {kn('SCOPE')} (shares as they are, not cut to equal size; see the table below) is {esc(cname(lead[first].nyphil_name, lead[first]['name']))} in the {dl(first)} ({h1(lead[first].share_pct)}%) and {esc(cname(lead[last].nyphil_name, lead[last]['name']))} in the {dl(last)} ({h1(lead[last].share_pct)}%)."),
            mis=(f"막대는 지금 가진 목록에서 곡을 다시 뽑았을 때 값이 흔들리는 범위다. 목록에서 빠진 공연 때문에 생길 차이는 담지 않는다. 작곡가 칸이 가상 기록이거나 빈 곡은 셈에서 뺐다. "
                 f"뒤늦게 등록된 공연을 빼고 같은 계산을 하면, 견줄 수 있는 {len(mm)}칸(연대마다 고전음악 공연 전체와 공연 종류별 칸, 그림에 있는 것은 그 가운데 {shown_cells}칸) 가운데 막대가 원래 계산의 막대와 겹치지 않는 칸은 {f'{apart}칸이다' if apart else '없다'}. 공연 설명에 학생 공연이나 어린이 음악회가 적힌 공연을 뺀 계산은 {kn('SCOPE')}의 가운데 값을 많아야 {h1(stud_gap)}%p 움직인다." if k else
                 f"The bars show how much the value moves when works are redrawn from the list we have; they say nothing about differences caused by events missing from the list. Works whose composer field is a stand-in record or empty are left out. "
                 f"Repeating the calculation without the events registered late, {apart if apart else 'none'} of the {len(mm)} comparable cells (per decade, all classical events and each kind of event; {shown_cells} of them are in the chart) {'has a bar' if apart == 1 else 'have bars'} that do not overlap those of the main calculation. Leaving out events described as student performances or children's concerts moves the median for {kn('SCOPE')} by at most {h1(stud_gap)} points.")), lang))
    t5 = top[(top.group == "SCOPE") & (top["rank"] <= 5)]
    rows5 = [[dl(x)] + [f"{esc(cname(r.nyphil_name, r.name))} {h1(r.share_pct)}%" for r in t5[t5.decade == x].sort_values("rank").itertuples()] for x in sorted(t5.decade.unique())]
    b.append(f"<h3>{'연대별로 가장 많이 연주된 작곡가 다섯 명' if k else 'The five most performed composers of each decade'}</h3>")
    b.append(simple_table([("연대" if k else "Decade")] + [(f"{i}위" if k else f"No. {i}") for i in range(1, 6)], rows5, num_from=9))
    b.append("<p class='src'>" + (f"{kn('SCOPE')}에서 작곡가 이름이 적힌 곡(성만 적힌 곡 포함) 가운데 그 작곡가의 곡이 차지하는 몫이다(곡 수를 맞추지 않은 그대로의 값). 종류별 상위 열 명(이름이 적힌 곡이 500건 이상인 칸)과 모든 작곡가의 횟수는 데이터 면의 표에 있다." if k else
                                  f"Shares of the works with a named composer at {kn('SCOPE')} (surname-only rows included; as they are, not cut to equal size). The top ten of each kind (cells with at least 500 works with a named composer) and the counts for every composer are in the tables on the data page.") + "</p>")

    # ── 4 how recent
    assert liv.width.max() <= 10, "rewrite the sentence on wide cells in the method section"
    wmax = liv[liv.group.isin(["SCOPE", "ORCH", "RECITAL"])].dropna(subset=["width"]).width.max()   # over the three lines drawn
    lr = trend("living_share", "RECITAL", "down")
    lo_d, lo_u = trend("living_share", "ORCH", "down"), trend("living_share", "ORCH", "up")
    est_last, chk_last, mis_last = lS.at[last, "est_alive_share"], lS.at[last, "check_share_of_est"], int(lS.at[last, "misclass_U"])
    est_n, chk_n, chkd_n = int(lS.at[last, "est_U"]), int(lS.at[last, "check_U"]), int(lS.at[last, "check_death_U"])
    cells = liv.dropna(subset=["alive_point"])
    est_cells = cells[cells.est_U > 0]      # a cell with no work resting on the age estimate has nothing to compare
    narrow = int((est_cells.check_share_of_est < 20).sum())
    assert (chkd_n == mis_last and 0 < mis_last < chk_n and float(lS.est_alive_share.iloc[-3:].min()) > float(lS.est_alive_share.iloc[:-3].max())
            and lr is not None and lo_d is not None and lo_u is not None and trend("work_age", "SCOPE", "down") is None), "rewrite the notes of section 4"
    b.append(f"<h2 id='age'>4. {'얼마나 요즘 음악인가 — 살아 있는 작곡가와 곡의 나이' if k else 'How recent is the music? Living composers and the age of the works'}</h2>")
    ser4 = [(g_, kn(g_), COL[g_], [(int(r.Index), r.alive_point, r.alive_point, r.alive_upper) for r in df.dropna(subset=["alive_point"]).itertuples()]) for g_, df in (("SCOPE", lS), ("ORCH", lO), ("RECITAL", lR))]
    tip4 = lambda key, lab, d_, v, lo, hi: (f"{d_}년대 {lab}: {h1(v)}% (위쪽 끝 {h1(hi)}%)" if k else f"{d_}s, {lab}: {h1(v)}% (upper end {h1(hi)}%)")  # noqa: E731
    b.append(fig_notes.fx(
        svg_series(ser4, k, "공연 당시 살아 있던 작곡가의 곡이 차지하는 몫" if k else "Share of works whose composer was alive at the time of the event",
                   "공연한 연대 (가로) · 살아 있던 작곡가의 곡의 몫 (세로) — 위쪽일수록 살아 있던 작곡가의 곡의 몫이 크다" if k else "Decade of the event (horizontal) · share of works by living composers (vertical) — higher means a larger share of works by living composers",
                   50, 10, "%", True, tipf=tip4),
        ("공연한 해에 살아 있던 작곡가의 곡이 차지하는 몫을 연대마다 그린 그림이다. 고전음악 공연 전체, 관현악, 리사이틀·성악 세 줄이다." if k else "The share of works whose composer was alive in the year of the event, by decade: all classical events, orchestral events and recitals."), dict(
            how=(f"점 하나가 한 연대의 값이고, 같은 범위의 점을 선으로 이었다. 몫의 기준(분모)은 작곡가의 출생 연도를 아는 곡이다(조건은 8절). 사망 연도가 적혀 있으면 그 해의 공연까지를 살아 있던 때로 셌다. 사망 연도가 적혀 있지 않은 작곡가는 공연한 해에 90세 이하이면 살아 있는 것으로 어림했고(점), 100세 이하까지 넓힌 값을 위쪽 끝으로 삼았다(점 위의 짧은 세로선). 이 세로선은 표본의 흔들림이 아니라 가정을 바꾼 값이다. 그림의 세 줄에서 두 값의 차이는 가장 큰 칸에서도 {h1(wmax)}%p라, 세로선은 거의 점에 가려 있다." if k else
                 f"Each dot is one decade, and the dots of one group are joined by a line. The denominator is the works whose composer's year of birth is known (conditions in section 8). Where a year of death is given, events through that year count as within the composer's lifetime. A composer with no year of death is taken to be alive if aged 90 or less in the year of the event (the dot); widening this to 100 gives the upper end (the short vertical line above the dot). The line shows a change of assumption, not sampling noise. On the three lines of the chart the two differ by {h1(wmax)} points in the largest cell, so the line is mostly hidden by the dot."),
            one=(f"{kn('SCOPE')}의 {dl(first)} 점은 {h1(lS.at[first, 'alive_point'])}%다. 몫의 기준이 되는 곡 {int(lS.at[first, 'U_with_birth']):,}건 가운데 그만큼이 그때 살아 있던(사망 연도가 없는 작곡가는 나이로 어림했다) 작곡가의 곡이다." if k else
                 f"The {dl(first)} dot for {kn('SCOPE')} is at {h1(lS.at[first, 'alive_point'])}%: that share of the {int(lS.at[first, 'U_with_birth']):,} works in the denominator was by composers then alive (placed by age where no year of death is given)."),
            nums=(f"{kn('SCOPE')}의 몫은 {dl(first)} {h1(lS.at[first, 'alive_point'])}%에서 {dl(low_liv)} {h1(lS.at[low_liv, 'alive_point'])}%까지 내려갔다. 전체 기간에서 서로 20년 이상 떨어진 세 연대가 차례로 내려가는 조합이 {int(lv_d.triples)}개이고(예: {ex(lv_d)}) 차례로 올라가는 조합은 없다. {dl(last)}에는 {h1(lS.at[last, 'alive_point'])}%인데, 이 오름에는 그런 조합이 아직 없어 추세로 세지 않았다. "
                  f"{kn('RECITAL')}은 {dl(first)} {h1(lR.at[first, 'alive_point'])}%에서 {dl(last)} {h1(lR.at[last, 'alive_point'])}%로 내려갔다(조합 {int(lr.triples)}개, 예: {ex(lr)}). {kn('ORCH')}은 내려가는 조합 {int(lo_d.triples)}개(예: {ex(lo_d)})와 올라가는 조합 {int(lo_u.triples)}개(예: {ex(lo_u)})가 함께 있어 한 방향으로 말하지 않는다." if k else
                  f"For {kn('SCOPE')} the share went down from {h1(lS.at[first, 'alive_point'])}% in the {dl(first)} to {h1(lS.at[low_liv, 'alive_point'])}% in the {dl(low_liv)}. Over the whole period {int(lv_d.triples)} sets of three decades, each at least 20 years from the next, step down (for example the {ex(lv_d)}) and none step up. It is {h1(lS.at[last, 'alive_point'])}% in the {dl(last)}; no such set steps up yet, so that rise is not counted as a trend. "
                  f"For {kn('RECITAL')} it went from {h1(lR.at[first, 'alive_point'])}% in the {dl(first)} to {h1(lR.at[last, 'alive_point'])}% in the {dl(last)} ({int(lr.triples)} sets, for example the {ex(lr)}). For {kn('ORCH')} events {int(lo_d.triples)} sets step down (for example the {ex(lo_d)}) and {int(lo_u.triples)} step up (for example the {ex(lo_u)}), so no single direction is stated."),
            mis=(f"사망 연도가 빈 작곡가를 나이로 어림했으므로, 이미 세상을 떠난 작곡가가 「살아 있음」에 섞여 있을 수 있다. 이 어림에 기대는 몫은 최근 연대에서 크다({dl(last)} {kn('SCOPE')} 분모의 {h1(est_last)}%, {est_n:,}건). 그 가운데 작곡가가 뉴욕 필 쪽 이름과 맞고 다른 자료(위키데이터: 누구나 고칠 수 있는 공개 지식 자료)에 출생 연도가 있는 기록이 있어 견주어 볼 수 있었던 곡은 {h1(chk_last)}%({chk_n:,}건)다. "
                 f"그 {chk_n:,}건 가운데 위키데이터에 사망 연도가 적혀 있는 곡은 {chkd_n}건이고, 모두 공연한 해가 그 사망 연도보다 뒤다. 나머지 {chk_n - chkd_n:,}건은 위키데이터에도 사망 연도가 없는 곡이어서, 살아 있었다는 확인은 아니다. "
                 f"값을 낸 칸 가운데 어림에 기댄 곡이 있는 것이 {len(est_cells)}칸이고, 그 가운데 {narrow}칸에서 견주어 볼 수 있는 몫이 20%에 못 미친다. 견준 범위가 좁고 뉴욕 필 기록에도 나오는 작곡가로 한정되어 있어, 어림이 맞다는 근거로는 약하다." if k else
                 f"Composers with no year of death are placed by age, so some who had died may be counted as alive. The share resting on this estimate is large in recent decades ({h1(est_last)}% of the denominator for {kn('SCOPE')} in the {dl(last)}, {est_n:,} works). For {h1(chk_last)}% of those ({chk_n:,} works) the composer matched a name on the Philharmonic's list and has a record with a year of birth in another source (Wikidata, an openly editable knowledge base), so the two could be set side by side. "
                 f"Wikidata gives a year of death for {chkd_n} of those {chk_n:,} works, and in all of them the event came after it. For the other {chk_n - chkd_n:,} Wikidata has no year of death either, which does not confirm that the composer was alive. "
                 f"In {narrow} of the {len(est_cells)} cells that have a value and any work resting on the estimate, less than 20% could be compared. The comparison covers a small part, limited to composers who also appear in the Philharmonic's records, so it is weak support for the estimate.")), lang))
    cov_lo, cov_hi = aS.coverage_pct.min(), aS.coverage_pct.max()
    rec_hi = d["within_decade"]
    rec_hi = rec_hi[(rec_hi.indicator == "work_age") & (rec_hi.a == "RECITAL") & (rec_hi.b == "ORCH")]
    n_hi, n_all = int((rec_hi.verdict == "higher").sum()), len(rec_hi)
    chor = age[(age.group == "CHORAL") & age.age_median.notna()]
    chor_low = int((chor.coverage_pct < 60).sum())
    serA = [(g_, kn(g_) + (" — 가운데 값" if k else " — median"), COL[g_], [(int(r.Index), r.age_median, r.age_median, r.age_median) for r in df.dropna(subset=["age_median"]).itertuples()]) for g_, df in (("SCOPE", aS), ("ORCH", aO), ("RECITAL", aR))]
    tipA = lambda key, lab, d_, v, lo, hi: (f"{d_}년대 {lab} {h1(v, 0)}년" if k else f"{d_}s, {lab} {h1(v, 0)} years")  # noqa: E731
    bandA = (COL["SCOPE"], [(int(r.Index), r.age_q1, r.age_q3) for r in aS.dropna(subset=["age_median"]).itertuples()],
             "옅은 띠 — 고전음악 공연 전체에서 가운데 절반의 곡" if k else "light band — the middle half of the works, all classical events")
    b.append(fig_notes.fx(
        svg_series(serA, k, "연주된 곡의 나이 — 공연한 해에서 작곡 연도를 뺀 햇수" if k else "Age of the works performed — year of the event minus year of composition",
                   "공연한 연대 (가로) · 곡의 나이, 년 (세로) — 위쪽일수록 오래된 곡을 연주했다" if k else "Decade of the event (horizontal) · age of the works in years (vertical) — higher means older music",
                   180, 20, "", True, band=bandA, tipf=tipA),
        ("무대에 오른 곡이 지어진 지 몇 년 된 곡이었는지를 연대마다 그린 그림이다." if k else "How many years old the works on stage were, by decade."), dict(
            how=("곡마다 공연한 해에서 작곡 연도(기록의 작품 연도 칸)를 뺀 값이 그 곡의 나이다. 굵은 선은 고전음악 공연 전체에서 그 나이의 가운데 값(중앙값: 곡을 나이순으로 세웠을 때 한가운데 곡의 나이. 곡 수가 짝수면 가운데 두 곡의 평균)이고, 옅은 띠는 가운데 절반의 곡이 들어 있는 범위다(아래 끝은 나이순으로 4분의 1 자리, 위 끝은 4분의 3 자리에 있는 곡의 나이). 가는 두 선은 관현악과 리사이틀·성악의 가운데 값이다." if k else
                 "The age of a work is the year of the event minus its year of composition (the work's date field in the records). The heavy line is the median age for all classical events (the age of the middle work when the works are lined up by age, or the mean of the middle two when their number is even) and the light band holds the middle half of the works (its edges are the ages a quarter and three quarters of the way along that line). The two thin lines are the medians for orchestral events and for recitals."),
            one=(f"{dl(first)}의 가운데 값은 {h1(aS.at[first, 'age_median'], 0)}년이다. 작곡 연도가 적힌 그 연대의 곡 가운데 절반가량이 지어진 지 {h1(aS.at[first, 'age_median'], 0)}년 이하인 곡이었다. {dl(old_age)}에는 {h1(aS.at[old_age, 'age_median'], 0)}년, {dl(last)}에는 {h1(aS.at[last, 'age_median'], 0)}년이다." if k else
                 f"The median for the {dl(first)} is {h1(aS.at[first, 'age_median'], 0)} years: about half of that decade's works with a year of composition had been written {h1(aS.at[first, 'age_median'], 0)} years earlier or less. It is {h1(aS.at[old_age, 'age_median'], 0)} years in the {dl(old_age)} and {h1(aS.at[last, 'age_median'], 0)} in the {dl(last)}."),
            nums=(f"가운데 값은 {dl(first)} {h1(aS.at[first, 'age_median'], 0)}년에서 {dl(old_age)} {h1(aS.at[old_age, 'age_median'], 0)}년까지 늘었다. 두 연대의 가운데 값이 10년 이상 벌어질 때만 다르다고 보았고(나머지 조건은 8절), 전체 기간에서 서로 20년 이상 떨어진 세 연대가 차례로 늘어나는 조합이 {int(ag_u.triples)}개이고(예: {ex(ag_u)}) 차례로 줄어드는 조합은 없다. "
                  f"{dl(last)}에는 띠의 아래 끝이 {h1(aS.at[last, 'age_q1'], 0)}년으로 {dl(last - 10)}의 {h1(aS.at[last - 10, 'age_q1'], 0)}년보다 낮다(두 연대의 값을 나란히 적은 것이고 추세 판정은 아니다). {kn('RECITAL')}의 가운데 값은 {n_all}개 연대 가운데 {n_hi}개에서 {kn('ORCH')}보다 10년 이상 높다." if k else
                  f"The median rose from {h1(aS.at[first, 'age_median'], 0)} years in the {dl(first)} to {h1(aS.at[old_age, 'age_median'], 0)} in the {dl(old_age)}. Two decades count as different only when their medians are at least 10 years apart (the other condition is in section 8); over the whole period {int(ag_u.triples)} sets of three decades, each at least 20 years from the next, step up in turn (for example the {ex(ag_u)}) and none step down. "
                  f"In the {dl(last)} the lower edge of the band is at {h1(aS.at[last, 'age_q1'], 0)} years, against {h1(aS.at[last - 10, 'age_q1'], 0)} in the {dl(last - 10)} (two values side by side, not a trend judgment). The median for {kn('RECITAL')} is at least 10 years above that for {kn('ORCH')} events in {n_hi} of {n_all} decades."),
            mis=(f"작곡 연도가 적힌 곡만 센다(작곡가 칸이 가상 기록인 곡도 작곡 연도가 있으면 들어간다). {kn('SCOPE')}에서 연대마다 곡의 {h1(cov_lo)}~{h1(cov_hi)}%다. 연도가 빠진 곡이 젊은 곡 쪽인지 오래된 곡 쪽인지는 알 수 없다. 합창 공연은 값이 있는 {len(chor)}개 연대 가운데 {chor_low}개에서 이 비율이 60%에 못 미쳐 견주지 않았다. 작곡 연도가 공연한 해보다 한 해 넘게 늦게 적힌 곡({kn('SCOPE')} {int(aS.year_errors.sum())}건)은 오류로 보고 뺐다." if k else
                 f"Only works with a year of composition are counted (including those whose composer field is a stand-in record): {h1(cov_lo)}% to {h1(cov_hi)}% of the works of a decade for {kn('SCOPE')}. Whether the works without a year lean young or old is not known. Choral events fall below 60% in {chor_low} of their {len(chor)} decades with a value and are not compared. Works whose year of composition is more than one year after the event ({int(aS.year_errors.sum())} for {kn('SCOPE')}) are treated as errors and left out.")), lang))
    at = pd.DataFrame({"dec": [dl(x) for x in aS.index], "alive": lS.alive_point.values / 100, "alive_up": lS.alive_upper.values / 100, "birth_n": lS.U_with_birth.values,
                       "q1": aS.age_q1.values, "med": aS.age_median.values, "q3": aS.age_q3.values, "cov": aS.coverage_pct.values / 100,
                       "o_alive": lO.alive_point.values / 100, "o_med": aO.age_median.values, "r_alive": lR.alive_point.values / 100, "r_med": aR.age_median.values})
    b.append(return_table(at, [("dec", "연대" if k else "decade", None), ("alive", "살아 있던 작곡가의 몫" if k else "living share", ".1%"), ("alive_up", "위쪽 끝" if k else "upper end", ".1%"),
                               ("birth_n", "출생 연도를 아는 곡" if k else "works with a year of birth", ",.0f"), ("q1", "나이 아래 4분의 1 자리" if k else "age, lower quarter", ".0f"), ("med", "나이 가운데 값" if k else "age, median", ".0f"),
                               ("q3", "나이 위 4분의 1 자리" if k else "age, upper quarter", ".0f"), ("cov", "작곡 연도가 적힌 곡" if k else "works with a year of composition", ".1%"),
                               ("o_alive", f"{kn('ORCH')} — 살아 있던 몫" if k else "orchestral: living share", ".1%"), ("o_med", f"{kn('ORCH')} — 나이 가운데 값" if k else "orchestral: median age", ".0f"),
                               ("r_alive", f"{kn('RECITAL')} — 살아 있던 몫" if k else "recitals: living share", ".1%"), ("r_med", f"{kn('RECITAL')} — 나이 가운데 값" if k else "recitals: median age", ".0f")], "chage"))

    # ── 5 against the New York Philharmonic
    ny, nyc = d["nyphil_comparison"], d["nyphil_comparison_with_choral"]
    ovs = d["nyphil_overlap"].set_index("routes")
    ov, ov12 = ovs.loc["1+2+3"], ovs.loc["1+2"]
    r12 = d["nyphil_comparison_routes12"]
    m12 = ny.merge(r12, on="season_decade", suffixes=("", "_12"))
    m12 = m12[m12.eligible & m12.eligible_12]
    same12 = bool((m12.other_below_ref.map(str) == m12.other_below_ref_12.map(str)).all() and (ny.eligible == r12.eligible).all())
    d12 = float(pd.concat([(m12.other_cos - m12.other_cos_12).abs(), (m12.ref_cos - m12.ref_cos_12).abs()]).max())
    assert same12 and d12 < 0.005, "rewrite the sentence on the two-route reference in section 5"
    n_out = Tn("orchestra_roles_events_not_in_list")
    arch = d["nyphil_archive_orchestras"].set_index("season_decade")
    tf = lambda v: str(v)  # noqa: E731
    shown = ny[ny.eligible]
    hidden = ny[~ny.eligible]
    ref = shown[shown.ref_cos.notna()]
    below = ref[ref.other_below_ref.map(tf) == "True"]
    notbelow = ref[ref.other_below_ref.map(tf) != "True"]
    noref = shown[shown.ref_cos.isna()]
    both = ny.merge(nyc, on="season_decade", suffixes=("", "_c"))
    both = both[both.eligible & both.eligible_c & both.ref_cos.notna() & both.ref_cos_c.notna()]
    flip = both[both.other_below_ref.map(tf) != both.other_below_ref_c.map(tf)]               # reference widened as well
    sym_last = int(ny[ny.nysym_share_of_other.notna()].season_decade.max())
    sym_arch = arch[arch.share_nysymphony_pct > 0]
    assert int(sym_arch.index.max()) == sym_last and len(below) and len(notbelow) and len(noref) and len(hidden), "section 5 text no longer fits the table"
    flip_fx = both[both.other_below_ref.map(tf) != both.other_below_ref_fixed.map(tf)]        # reference kept on orchestral events
    assert [int(x) for x in flip.season_decade] == [1960] and flip_fx.empty, "rewrite the sentence on the choral-orchestral check in section 5"
    c60 = nyc.set_index("season_decade").loc[1960]
    oth_lab = (100 * arch.weight_other / arch.weight)[arch.index > sym_last]                 # other orchestra labels in the archive, later decades
    mr = d["name_match_rates"].set_index("subset").matched_share
    b.append(f"<h2 id='nyphil'>5. {'뉴욕 필과 견주면' if k else 'Set against the New York Philharmonic'}</h2>")
    if k:
        b.append("<p>카네기홀 무대에 선 악단들의 작곡가 구성은 한 악단의 구성과 얼마나 닮았을까. 「악단 비교」 면에서 쓴 뉴욕 필하모닉 공연 기록(CC0)을 기준으로 놓고, 카네기홀의 관현악 공연 가운데 뉴욕 필 공연으로 가려내지 않은 공연(아래의 「다른 악단」)을 시즌 10년 단위로 묶어 견준다. 시즌은 카네기홀 쪽에서는 8월에 시작해 이듬해 여름까지를 한 해로 치고, 뉴욕 필 쪽에서는 그 기록의 시즌 칸을 따른다. 그림 없이 표로만 둔다.</p>")
        b.append("<p><b>코사인 유사도</b>는 두 쪽의 작곡가별 몫이 얼마나 닮았는지를 0에서 1 사이로 잰 값이다. 같은 작곡가를 같은 비율로 연주하면 1, 겹치는 작곡가가 하나도 없으면 0이다. "
                 "<b>같은 악단 참고값</b>은 카네기홀 기록에서 뉴욕 필 공연으로 가려낸 공연만으로 같은 계산을 한 값이다. 뉴욕 필이 카네기홀에서 한 공연과 뉴욕 필 기록의 시즌 전체는 한 악단을 두 자료로 본 것에 가까우므로, 이 값을 「같은 악단이라도 이만큼은 달라 보인다」는 눈금으로 삼았다. 이 차이에는 두 자료의 차이만이 아니라 카네기홀 공연만 본 것과 시즌 전체를 본 것의 차이, 이름을 맞추지 못한 곡의 몫도 들어 있다(1920년대까지는 사정이 또 다르다 — 표 아래). 그렇게 가려낸 공연의 곡(실제 사람 이름이 적힌 곡)이 500건이 안 되는 연대에는 참고값을 내지 않았다.</p>")
    else:
        b.append("<p>How close is the mix of composers played by the orchestras on the Carnegie Hall stage to that of a single orchestra? With the New York Philharmonic performance history (CC0) used on the Orchestras page as the yardstick, the hall's orchestral events not picked out as the Philharmonic's (the \"other orchestras\" below) are grouped by season decade and compared. On the hall's side a season starts in August; on the Philharmonic's side it is the season field of its archive. A table only, no chart.</p>")
        b.append("<p><b>Cosine similarity</b> measures, between 0 and 1, how alike two sets of composer shares are: 1 if the same composers are played in the same proportions, 0 if no composer is shared. "
                 "The <b>same-orchestra reference</b> is the same calculation on the events that the hall's records show to be the Philharmonic's own. The Philharmonic's concerts at Carnegie Hall and the whole seasons in the Philharmonic's archive come close to one orchestra seen through two sources, so this value is used as a mark of how different even the same orchestra looks. The gap holds more than a difference between sources: concerts at one hall against whole seasons, and works whose composer could not be matched (through the 1920s the case differs again; see below the table). No reference is given for a decade in which those events carry fewer than 500 works with an actual person's name.</p>")
    yn = lambda v: (("낮다" if k else "lower") if tf(v) == "True" else ("낮지 않다" if k else "not lower")) if tf(v) in ("True", "False") else "—"  # noqa: E731
    rows = []
    for r in ny.itertuples():
        refc = f"{h1(r.ref_cos, 3)} ({int(r.ref_U):,})" if pd.notna(r.ref_cos) else f"— ({int(r.ref_U):,})"
        cos = f"{h1(r.other_cos, 3)}" if r.eligible else ("싣지 않음" if k else "not shown")
        a_sh = float(arch.at[r.season_decade, "share_nysymphony_pct"])
        rows.append([dl(r.season_decade), f"{int(r.other_events):,}", f"{int(r.other_U):,}", f"{h1(r.other_match)}%", cos, refc if r.eligible else "—", yn(r.other_below_ref) if r.eligible else "—",
                     f"{h1(r.nysym_share_of_other)}%" if pd.notna(r.nysym_share_of_other) else "", f"{h1(a_sh)}%" if a_sh > 0 else ""])
    b.append(simple_table(("시즌 연대", "다른 악단 공연", "다른 악단의 곡", "이름이 맞은 곡의 몫", "코사인", "같은 악단 참고값 (곡 수)", "코사인이 참고값보다", "뉴욕 심포니의 몫: 다른 악단", "뉴욕 심포니의 몫: 뉴욕 필 기록") if k else
                          ("Season decade", "Other orchestras' events", "Other orchestras' works", "Works with a matched name", "Cosine", "Same-orchestra reference (works)", "Cosine against the reference", "NY Symphony's share: other orchestras", "NY Symphony's share: the archive"), rows))
    b.append("<p class='src'>" + (f"코사인은 카네기홀의 다른 악단 공연과 뉴욕 필 기록의 시즌 전체를 견준 값이다. 「다른 악단 공연」은 실제 사람 이름이 적힌 곡이 하나라도 있는 공연의 수다. 「코사인이 참고값보다」는 그 코사인이 같은 악단 참고값보다 낮은지를 적은 칸이다. 뉴욕 심포니는 1928년에 뉴욕 필과 합친 악단이라 두 쪽에 다 들어 있다(표 아래 글). 그 몫은 카네기홀 쪽에서는 공연 이름이 New York Symphony 로 시작하거나 주최 기록이 names/260 인 공연의 곡이, 뉴욕 필 기록 쪽에서는 악단 칸이 New York Symphony 인 프로그램의 곡이(연주회 수로 무게를 준 값) 차지하는 몫이다. 이 두 칸은 합병 전에 걸친 {sym_last}년대까지만 값을 내고, 그 뒤는 비워 두었다(뉴욕 필 기록 쪽은 그 뒤 0이다)." if k else
                                  f"The cosine compares the other orchestras' events at Carnegie Hall with the whole seasons in the Philharmonic's archive. \"Other orchestras' events\" counts the events with at least one work that has an actual person's name. \"Cosine against the reference\" says whether that cosine is below the same-orchestra reference. The New York Symphony merged with the Philharmonic in 1928 and appears on both sides (see the text below the table). Its share is, on the hall's side, that of the works at events whose title begins with New York Symphony or whose presenter record is names/260; on the archive's side, that of the works on programs whose orchestra field is New York Symphony (weighted by number of concerts). These two columns are filled only through the {sym_last}s, the decade of the merger, and left blank afterwards (on the archive's side the share is zero from then on).") + "</p>")
    kd = lambda s_: listing([str(int(x)) for x in s_], True) + "년대"  # noqa: E731
    ed = lambda s_: "the " + listing([f"{int(x)}s" for x in s_], False)  # noqa: E731
    if k:
        b.append(f"<p>참고값이 있는 {len(ref)}개 시즌 연대 가운데 {len(below)}개({kd(below.season_decade)})에서 다른 악단의 값이 참고값보다 낮고, {len(notbelow)}개({kd(notbelow.season_decade)})에서는 낮지 않다. "
                 + f"합창·관현악 공연까지 넣어 다시 계산하면, 참고값 쪽에도 그 공연을 넣을 때 {kd(flip.season_decade)}의 답이 바뀐다(다른 악단 {h1(c60.other_cos, 3)}, 참고값 {h1(c60.ref_cos, 3)}). 다른 악단 쪽만 넓히고 참고값은 관현악 공연만으로 둘 때({h1(c60.ref_fixed_cos, 3)})는 어느 연대의 답도 바뀌지 않는다. "
                 + f"{kd(noref.season_decade)}는 카네기홀 기록에서 가려낸 뉴욕 필 공연의 곡이 연대마다 {int(noref.ref_U.min())}~{int(noref.ref_U.max())}건뿐이라 참고값이 없다(뉴욕 필은 1962년에 링컨 센터의 새 홀로 옮겼다). "
                 f"{kd(hidden.season_decade)}는 작곡가 이름이 뉴욕 필 쪽 이름 표와 맞은 몫이 85%에 못 미쳐 값을 싣지 않았다({h1(hidden.other_match.min())}~{h1(hidden.other_match.max())}%). 이름이 맞지 않은 작곡가는 「서로 다른 작곡가」로 세어지므로, 그 몫이 크면 코사인이 실제보다 낮게 나올 수 있다.</p>")
        b.append(f"<p>표의 값은 「닮았다」거나 「다르다」는 판정이 아니다. 같은 악단 참고값도 표본 하나에서 나온 값이라 그 자체가 흔들린다. 그리고 {int(ny.season_decade.min())}~{sym_last}년대의 값은 조심해서 읽어야 한다. 뉴욕 필 기록에는 1928년에 뉴욕 필과 합친 뉴욕 심포니의 프로그램도 들어 있어, 기준 쪽에서 뉴욕 심포니가 차지하는 몫이 연대에 따라 {h1(sym_arch.share_nysymphony_pct.min())}~{h1(sym_arch.share_nysymphony_pct.max())}%다(연주회 수로 무게를 준 값). "
                 f"카네기홀 쪽 「다른 악단」의 곡에서도 뉴욕 심포니가 {h1(ny.nysym_share_of_other.min())}~{h1(ny.nysym_share_of_other.max())}%다. 그래서 그 연대에는 코사인에 같은 악단(뉴욕 심포니)을 양쪽에서 센 몫이 섞여 있고, 「같은 악단 참고값」도 한 악단끼리 견준 값이 아니다. 그 뒤의 연대에도 뉴욕 필 기록에는 악단 칸이 New York Philharmonic 이 아닌 프로그램이 들어 있다(「Stadium-NY Philharmonic」 「Musicians from the New York Philharmonic」 같은 값). 그 몫은 {sym_last + 10}년대부터 연대에 따라 {h1(oth_lab.min())}~{h1(oth_lab.max())}%다(연주회 수로 무게를 준 값).</p>")
        b.append(f"<p><b>두 자료가 같은 공연을 가리키는가.</b> 카네기홀 기록에서 뉴욕 필 공연은 세 가지 단서로 가려냈다: 공연 이름이 뉴욕 필의 이름으로 시작하는 것({int(ov.route1_label):,}건), 주최 기록이 뉴욕 필인 것({int(ov.route2_organizer):,}건), 출연 악단 기록이 뉴욕 필인 것({int(ov.route3_role):,}건). 셋 가운데 하나라도 맞는 공연이 {int(ov.carnegie_events):,}건이고, 그 가운데 {int(ov.route3_only)}건은 셋째 단서로만 잡혔다. "
                 f"뉴욕 필 기록에서 장소가 Carnegie Hall 이고 악단 칸이 New York Philharmonic 인 연주회의 날짜는 {int(ov.nyphil_dates):,}일이고, 그 가운데 {int(ov.both_dates):,}일({h1(100 * ov.share_of_nyphil_dates)}%)에 카네기홀 기록에도 뉴욕 필 공연이 있다. 날짜가 같다는 것이 같은 공연이라는 증명은 아니다. "
                 f"출연 악단 기록은 공연 목록보다 한 달 뒤(2026년 12월 19일)에 따로 받았고, 악단 기록 names/24999(New York Philharmonic) 하나만 뉴욕 필로 보았다. 「New York Philharmonic: Members」 같은 단원 앙상블의 악단 기록은 쓰지 않았다(악단 자체의 공연을 가려내려는 것이다). 기준 쪽인 뉴욕 필 기록에는 단원 앙상블 같은 연주회도 들어 있다(앞 문단). 출연 악단 기록에서 11월 19일 목록에 없는 공연 {n_out}건은 뺐다. "
                 f"1.23 판처럼 앞의 두 단서만 쓰면 뉴욕 필 공연은 {int(ov12.carnegie_events):,}건, 날짜가 겹치는 몫은 {h1(100 * ov12.share_of_nyphil_dates)}%다. 이때도 위 표의 「코사인이 참고값보다」 칸과 값을 싣는 연대는 모든 연대에서 같고, 다른 악단의 코사인과 참고값은 많아야 {h1(math.ceil(d12 * 1e4) / 1e4, 4)} 움직인다(데이터 면의 carnegie/nyphil_comparison_routes12.csv). 세 단서 어디에도 걸리지 않은 뉴욕 필 공연이 「다른 악단」 쪽에 남아 있을 수 있고, 거꾸로 뉴욕 필 공연이 아닌 것이 뉴욕 필 쪽에 들어갔을 수도 있다.</p>")
    else:
        b.append(f"<p>Of the {len(ref)} season decades with a reference, the other orchestras' value is below it in {len(below)} ({ed(below.season_decade)}) and not below it in {len(notbelow)} ({ed(notbelow.season_decade)}). "
                 + f"Recomputing with choral-orchestral events included: when they are added on the reference side too, the answer for {ed(flip.season_decade)} changes (other orchestras {h1(c60.other_cos, 3)}, reference {h1(c60.ref_cos, 3)}); when only the other orchestras' side is widened and the reference stays on orchestral events alone ({h1(c60.ref_fixed_cos, 3)}), no decade's answer changes. "
                 + f"For {ed(noref.season_decade)} there is no reference: the Philharmonic events found in the hall's records carry only {int(noref.ref_U.min())} to {int(noref.ref_U.max())} works per decade (the orchestra moved to its new hall at Lincoln Center in 1962). "
                 f"For {ed(hidden.season_decade)} the value is not shown, because fewer than 85% of the works have a composer name that matched the Philharmonic's list ({h1(hidden.other_match.min())}% to {h1(hidden.other_match.max())}%). An unmatched name counts as a different composer, so a large unmatched share can pull the cosine below what it should be.</p>")
        b.append(f"<p>The values in the table are not a finding of \"alike\" or \"different\". The same-orchestra reference comes from a single sample and moves too. The values from the {int(ny.season_decade.min())}s to the {sym_last}s need particular care. The Philharmonic's archive also holds the programs of the New York Symphony, which merged with the Philharmonic in 1928; on the yardstick side the New York Symphony accounts for {h1(sym_arch.share_nysymphony_pct.min())}% to {h1(sym_arch.share_nysymphony_pct.max())}% depending on the decade (weighted by number of concerts). "
                 f"Among the works of the other orchestras at Carnegie Hall, the New York Symphony accounts for {h1(ny.nysym_share_of_other.min())}% to {h1(ny.nysym_share_of_other.max())}%. In those decades the cosine therefore includes one orchestra (the New York Symphony) counted on both sides, and the same-orchestra reference is not a comparison of one orchestra with itself either. In later decades too the archive holds programs whose orchestra field is not \"New York Philharmonic\" (values such as \"Stadium-NY Philharmonic\" and \"Musicians from the New York Philharmonic\"): {h1(oth_lab.min())}% to {h1(oth_lab.max())}% of the weight per decade from the {sym_last + 10}s on.</p>")
        b.append(f"<p><b>Do the two sources point at the same concerts?</b> Philharmonic events in the hall's records were picked out by three clues: an event title that begins with one of the Philharmonic's names ({int(ov.route1_label):,} events), a presenter record that is the Philharmonic ({int(ov.route2_organizer):,} events) and a performer record for the orchestra that is the Philharmonic ({int(ov.route3_role):,} events); {int(ov.carnegie_events):,} events meet at least one, {int(ov.route3_only)} of them through the third clue alone. "
                 f"The Philharmonic's archive lists concerts with the venue \"Carnegie Hall\" and the orchestra \"New York Philharmonic\" on {int(ov.nyphil_dates):,} dates; on {int(ov.both_dates):,} of them ({h1(100 * ov.share_of_nyphil_dates)}%) the hall's records also hold a Philharmonic event. A shared date does not prove the same concert. "
                 f"The orchestra records were looked up a month after the list of events (on December 19, 2026), and only the orchestra record names/24999 (New York Philharmonic) counts as the Philharmonic. The orchestra records of ensembles of its members, such as \"New York Philharmonic: Members\", are not used (the aim is the orchestra's own events). The yardstick side, the Philharmonic's archive, does include such concerts (previous paragraph). {n_out} events in that lookup that are not in the November 19 list are left out. "
                 f"With only the first two clues, as in version 1.23, there are {int(ov12.carnegie_events):,} Philharmonic events and the shared dates come to {h1(100 * ov12.share_of_nyphil_dates)}%. The column \"Cosine against the reference\" and the decades shown are then the same in every decade, and neither the other orchestras' cosine nor the reference moves by more than {h1(math.ceil(d12 * 1e4) / 1e4, 4)} (carnegie/nyphil_comparison_routes12.csv on the data page). Some Philharmonic events caught by none of the three clues may sit among the other orchestras, and some events caught may not be the Philharmonic's.</p>")

    # ── 6 rooms and presenters
    b.append(halls_section(d, lang, k, dl, kn, Tn))

    # ── 7 limits
    gg = d["genres_in_five_kinds"]
    n_genre = Tn("genre_names")
    gtop = gg[gg.removed > 0].sort_values("removed", ascending=False, kind="mergesort").head(3)
    g_top = " · ".join(f"{esc(r.label)}({int(r.removed):,}건)" for r in gtop.itertuples())
    g_top_en = listing([f"{esc(r.label)} ({int(r.removed):,})" for r in gtop.itertuples()], False)
    hl_ = d["halls"].set_index("location")
    assert set(OUTSIDE_BUILDING) <= set(hl_.index)
    n_out_pl, n_out_ev, n_y = len(OUTSIDE_BUILDING), int(hl_.loc[OUTSIDE_BUILDING, "events"].sum()), int(hl_.at["venues/8", "events"])
    assert hl_.at["venues/8", "label"] == "92nd Street Y" and hl_.at["venues/2", "label"] == "Chamber Music Hall"
    n_cmh, cmh_f, cmh_l = int(hl_.at["venues/2", "events"]), hl_.at["venues/2", "first_day"][:4], hl_.at["venues/2", "last_day"][:4]
    n_cmh_after = Tn("chamber_music_hall_after_crh")
    b.append(f"<h2 id='limits'>7. {'자료와 한계' if k else 'The data and their limits'}</h2>")
    if k:
        b.append("<ul>"
                 f"<li><b>목록이 나중에 채워졌고, 더 채워질 수 있다.</b> 기록 번호로 미루어 보면 2019년 8월 1일 전 공연 {pre_n:,}건 가운데 {late_n:,}건이 뒤늦게 등록되었고, {listing([str(x) for x in flagged], True)}년대에 몰려 있다(등록한 날짜 자체는 자료에 없다). 연대별 공연 수와 공연 종류의 구성비는 무대의 변화와 기록 작업의 진척을 함께 담는다. 이 면의 수치는 2026년 11월 19일 판의 값이고(홀 · 장르 · 주최의 이름과 출연 악단 기록만 12월 19일에 받았다), 기록이 보태지면 달라진다.</li>"
                 f"<li><b>이 공연장의 기록일 뿐이다.</b> 초청 악단은 카네기홀 기록에 오른 공연만 들어 있고 본거지의 시즌은 없다. 카네기홀이 주최로 적힌 공연과 다른 주최의 공연을 가른 값은 6절의 표 하나뿐이다. 뉴욕 전체의 음악 생활을 대표하지도 않는다. 기록에는 카네기홀 건물 밖 장소 {n_out_pl}곳의 공연 {n_out_ev}건(92nd Street Y {n_y}건 등)도 있고, 따로 빼지 않았다.</li>"
                 f"<li><b>작곡가를 알 수 없는 곡.</b> 곡 공연 줄의 {share('virtual')}%는 작곡가 칸이 「Anonymous」 같은 가상 기록이고 {share('missing')}%는 비어 있다. 3절의 쏠림, 4절의 살아 있는 작곡가, 5절의 비교는 이 곡들을 빼고 센다. 4절의 곡의 나이에는 가상 기록이 적힌 곡 가운데 작곡 연도가 있는 것이 들어간다({kn('SCOPE')}에서 {Tn('scope_U_dated_by_class.virtual'):,}건). 그 곡들이 어떤 음악 쪽에 몰려 있는지는 확인하지 못했다.</li>"
                 f"<li><b>「고전음악 공연」의 경계.</b> 공연 설명 칸과 장르 칸으로 정했다(8절). 장르 칸의 이름 {n_genre}가지를 2026년 12월 19일에 받아 보니, 1.23 판에서 남긴 33번은 opera 였다. 규칙은 그대로이고(장르 칸이 비었거나 opera 하나뿐인 공연만 남긴다), 다섯 종류의 공연 가운데 장르 칸에 그 밖의 값이 있는 {removed:,}건이 빠졌다. 가장 많이 빠진 것은 {g_top}이다(데이터 면의 carnegie/genres_in_five_kinds.csv). dance · theatre 처럼 발레나 무대 작품을 고전음악으로 연주한 공연이 섞일 수 있는 값도 함께 빠졌고, 장르 칸이 빈 재즈 · 대중음악 공연은 남아 있을 수 있다.</li>"
                 "<li><b>살아 있는 작곡가의 몫</b>은 사망 연도가 빈 작곡가를 나이로 어림한 값이고, <b>곡의 나이</b>는 작곡 연도가 적힌 곡만의 값이다(4절).</li>"
                 f"<li><b>뉴욕 필과의 비교</b>는 작곡가 이름의 표기를 맞춰 붙이고, 출생 연도와 손으로 정한 표로 걸렀다(8절). 실제 사람 이름이 적힌 곡 공연 줄 전체에서 뉴욕 필 쪽 이름 표와 맞은 것은 {h1(100 * mr['all'])}%다. 카네기홀 기록에서 뉴욕 필 공연을 가려낸 세 단서 가운데 주최 기록의 번호 names/191 · names/50 은 12월 19일에 받은 주최 이름표에서 각각 Philharmonic Society of New York · New York Philharmonic-Symphony Society 다.</li>"
                 f"<li><b>홀별 값</b>은 기록의 장소 번호와 그 이름을 따른 것이다. 기록의 이름과 날짜로 보아 같은 무대가 이름을 바꾼 것으로 보이는 두 번호를 묶은 곳이 둘이고(6절), 그 밖의 옛 공간(Chamber Music Hall, Carnegie Lyceum 등)은 다른 홀과 묶지 않고 「그 밖의 공간」에 두었다. 그 가운데 Chamber Music Hall(공연 {n_cmh:,}건, {cmh_f}~{cmh_l})은 카네기홀이 펴낸 역사 자료에 지금 Weill Recital Hall 이 있는 자리의 홀로 적혀 있고, 기록에서도 Carnegie Recital Hall 이 처음 나온 뒤에는 {n_cmh_after}건만 남아 있어 한 무대가 이름을 바꾼 것으로 볼 만하다. 홀 묶음은 값을 내기 전에 정했으므로 이 판에서는 묶지 않았다. 묶으면 리사이틀홀의 {cmh_l[:3]}0년대까지의 칸이 달라진다.</li>"
                 "<li>이 면의 값은 무엇이 얼마나 자주 무대에 올랐는지만 잰다. 연주의 질이나 공연의 중요도는 재지 않는다.</li></ul>")
    else:
        b.append("<ul>"
                 f"<li><b>The record was filled in later and may be filled in further.</b> Judging by record numbers, {late_n:,} of the {pre_n:,} events before August 1, 2019 were registered late, most of them in the {listing([f'{x}s' for x in flagged], False)} (the data carry no date of registration). Events per decade and the shares of the kinds of event mix what happened on the stage with the progress of the cataloguing. The figures here are those of the November 19, 2026 download (only the names of rooms, genres and presenters and the orchestra records were looked up on December 19) and will change if records are added.</li>"
                 f"<li><b>It is this hall's record only.</b> Visiting orchestras appear through the events in the hall's records, not their home seasons. The hall's own presentations are set apart from other presenters' events in one table of section 6 only. Nor does the record stand for musical life in New York as a whole. The records also hold {n_out_ev} events at {n_out_pl} places outside the building ({n_y} at the 92nd Street Y and others); they are not removed.</li>"
                 f"<li><b>Works with no known composer.</b> In {share('virtual')}% of the work-performance rows the composer field is a stand-in record such as \"Anonymous\", and in {share('missing')}% it is empty. Concentration (section 3), living composers (section 4) and the comparison in section 5 leave these works out. The age of the works in section 4 includes those with a stand-in record that have a year of composition ({Tn('scope_U_dated_by_class.virtual'):,} at {kn('SCOPE')}). What kinds of music they lean toward has not been checked.</li>"
                 f"<li><b>The edge of \"classical events\".</b> It is drawn from the description and genre fields (section 8). The {n_genre} names of the genre field, looked up on December 19, 2026, show that number 33, kept in version 1.23, is opera. The rule is unchanged (only events whose genre field is empty or holds opera alone are kept), and the {removed:,} events of the five kinds with any other genre value are out; the most frequent are {g_top_en} (carnegie/genres_in_five_kinds.csv on the data page). Values such as dance or theatre, which may cover ballet or stage works played as classical music, went out with them, and jazz or popular events with an empty genre field may remain.</li>"
                 "<li><b>The share of living composers</b> estimates by age where no year of death is given, and <b>the age of the works</b> covers only works with a year of composition (section 4).</li>"
                 f"<li><b>The comparison with the Philharmonic</b> matches composers by the spelling of their names, screened by year of birth and by hand-made tables (section 8). Of all work-performance rows with an actual person's name, {h1(100 * mr['all'])}% matched the Philharmonic's list. Of the three clues used to pick out Philharmonic events in the hall's records, the presenter record numbers names/191 and names/50 are, in the presenter names looked up on December 19, Philharmonic Society of New York and New York Philharmonic-Symphony Society.</li>"
                 f"<li><b>Values by room</b> follow the location numbers of the records and their names. In two places, two numbers whose recorded names and dates suggest one stage that changed its name are joined (section 6); other earlier rooms (Chamber Music Hall, Carnegie Lyceum and others) are not joined to any hall and stay among the other rooms. Of these, Chamber Music Hall ({n_cmh:,} events, {cmh_f} to {cmh_l}) is described in Carnegie Hall's own history as the room on the site of today's Weill Recital Hall, and in the records only {n_cmh_after} events carry its name after Carnegie Recital Hall first appears, so it may well be one stage under an earlier name. The room groups were set before any value was computed, so it is not joined in this version; joining it would change the recital hall's cells up to the {cmh_l[:3]}0s.</li>"
                 "<li>The values measure only what was put on the stage and how often, not the quality of a performance or the importance of an event.</li></ul>")

    # ── 7 method
    man = d["manual"]
    HALLS_SHOWN = [str(x) for x in d["halls"][d["halls"].group != "OTHER"].location]
    n_none, n_match = int((man.action == "none").sum()), int((man.action == "match").sum())
    raw = d["raw_files"]
    hS, hO = trend("hhi", "SCOPE", "down"), trend("hhi", "ORCH", "down")
    assert hS is not None and hO is not None and trend("hhi", "SCOPE", "up") is None and trend("hhi", "ORCH", "up") is None, "rewrite the HHI sentence of the method section"
    order = listing([kn(c) for c in KINDS[:-1]], k)
    b.append(f"<h2 id='method'>8. {'방법' if k else 'Method'}</h2>")
    if k:
        b.append("<ul>"
                 "<li><b>세는 단위.</b> 한 공연의 프로그램에 실린 한 작품 = 1. 한 공연에 같은 작품(같은 작품 번호)이 두 번 적혀 있으면 한 번으로 세고, 작품 번호가 없는 줄은 줄마다 하나로 센다. 2절은 곡이 아니라 공연을 센다. 연대는 공연 날짜의 해로, 5절만 시즌으로 나눈다(카네기홀 쪽은 8월에 시작하는 시즌, 뉴욕 필 쪽은 그 기록의 시즌 칸).</li>"
                 f"<li><b>공연의 종류.</b> 공연 설명 칸의 값을 열 종류로 묶었다. 설명이 여럿이면 다음 순서에서 먼저 맞는 종류에 넣는다: {order}. 설명이 없으면 「{kn('NONE')}」이다. 설명 칸의 값과 종류의 대응은 이 목록 아래 표에 있다.</li>"
                 f"<li><b>고전음악 공연.</b> {listing([kn(c) for c in ('ORCH', 'CHORORCH', 'CHORAL', 'CHAMBER', 'RECITAL')], True)} 다섯 종류 가운데, 장르 칸이 비어 있거나 장르 칸의 값이 opera(genres/33) 하나뿐인 공연.</li>"
                 f"<li><b>작곡가 쏠림(3절).</b> 작곡가 이름(성만 적힌 것 포함)이 있는 곡으로 세고, 같은 사람은 카네기홀 기록의 작곡가 번호로 묶는다. 그런 곡이 500건 미만인 칸은 값을 내지 않고, 500~{N_DRAW - 1}건인 칸은 뽑지 않은 그대로의 값만 표에 둔다. {N_DRAW:,}건 이상인 칸에서 {N_DRAW:,}건을 겹치지 않게 뽑기를 {REPS}번 되풀이해 상위 열 명의 몫의 가운데 값(중앙값)과 2.5~97.5 백분위 범위를 냈다. 다시 계산해도 같은 값이 나오도록 무작위 뽑기의 출발값(난수 시드)을 0~{REPS - 1}로 정해 두었고, 곡은 원자료의 줄 순서로 놓고 뽑는다. "
                 f"쏠림을 재는 다른 값인 허핀달 지수(HHI: 작곡가마다 몫을 제곱해 더한 값)로도 같은 판정을 했다. 서로 20년 이상 떨어진 세 연대가 차례로 내려가는 조합이 {kn('SCOPE')}에서 {int(hS.triples)}개(예: {ex(hS)}), {kn('ORCH')}에서 {int(hO.triples)}개(예: {ex(hO)})이고, 이 두 범위에서 올라가는 조합은 없다(데이터 면의 carnegie/trends.csv).</li>"
                 "<li><b>살아 있는 작곡가(4절).</b> 실제 사람 이름이 있고 출생 연도가 공연한 해 이하인 곡이 분모다. 분모가 500건 미만인 칸은 값을 내지 않는다. 사망 연도가 공연한 해 이상이면 살아 있음. 사망 연도가 없으면 공연한 해의 나이(공연한 해 − 출생 연도)가 90 이하이면 살아 있음(점), 100 이하까지 넓힌 값이 위쪽 끝이다. 어림을 다른 자료와 견준 값(4절의 「잘못 읽기 쉬운 것」)은 이렇게 냈다: 나이로 어림한 곡(사망 연도가 없고 90세 이하라 살아 있다고 본 곡) 가운데 작곡가가 아래의 이름 맞추기로 뉴욕 필 쪽 이름에 붙었고 위키데이터에 그 이름의 출생 연도가 있는 것이 견줄 수 있는 곡이고, 그 가운데 위키데이터의 사망 연도가 공연한 해보다 앞선 것을 센다. 판정에는 쓰지 않는다. 점과 위쪽 끝이 10%p 넘게 벌어진 칸은 추세 판정에서 빼기로 했는데, 그런 칸은 없다.</li>"
                 "<li><b>곡의 나이(4절).</b> 공연한 해 − 작곡 연도. 작곡가 칸이 무엇이든 그 칸의 곡을 모두 놓고, 작품 연도 칸에서 처음 나오는 네 자리 수를 작곡 연도로 읽는다(출생 · 사망 연도도 같은 방법으로 읽는다). 작곡 연도가 공연한 해 + 1 보다 큰 곡은 뺀다(한 해 늦은 것까지는 받으므로 나이가 −1 인 곡이 있다). 나이를 아는 곡이 500건 미만인 칸은 값을 내지 않는다. 두 칸을 견줄 때는 둘 다 나이를 아는 곡이 60% 이상이고 가운데 값(중앙값)이 10년 이상 벌어져야 다르다고 본다.</li>"
                 "<li><b>추세.</b> 서로 20년 이상 떨어진 세 연대가 같은 방향으로 차례로 갈릴 때만 「낮아졌다」 「늘었다」고 쓴다. 「갈린다」는 것은 3절에서는 95% 범위가 겹치지 않는 것, 4절의 살아 있는 작곡가에서는 [점, 위쪽 끝] 구간이 겹치지 않는 것, 곡의 나이에서는 위의 10년 규칙이다. 구간의 끝이 맞닿으면 겹친 것으로 본다. 성립하는 세 연대 조합의 수와 예 하나를 함께 적었다. 조합은 서로 겹치는 것도 따로 센 수이고, 조합이 있다고 해서 그 사이에 오르내림이 없었다는 뜻은 아니다. 판정은 반올림하기 전 값으로 한다.</li>"
                 f"<li><b>뉴욕 필과의 비교(5절).</b> 카네기홀 기록에서 뉴욕 필 공연은, 공연 이름이 New York Philharmonic · New York Philarmonic(기록에 있는 표기) · Philharmonic Society of New York · Philharmonic-Symphony · Philharmonic Symphony 가운데 하나로 시작하거나(대소문자를 가리지 않는다) 주최 기록이 names/191 또는 names/50 이거나, 출연 악단 기록이 names/24999 인 공연이다(출연 악단 기록은 11월 19일 목록에 있는 공연에만 붙였다). 뉴욕 필 쪽은 그 공연 기록의 모든 프로그램에서, 프로그램에 실린 작품마다 그 프로그램의 연주회 수를 무게로 주고, 작곡가가 사람인 작품만 센다. 카네기홀 쪽은 고전음악 공연 가운데 관현악 공연의, 실제 사람 이름이 있는 곡이다. "
                 f"작곡가 이름은 다음 순서로 뉴욕 필의 이름 표에 맞췄다. 먼저 손으로 정한 표(이 면을 위해 정한 {len(man)}건 — 붙이지 않음 {n_none}, 붙임 {n_match} — 과 「악단 비교」 면의 수동 대조표). 다음에 대소문자 · 악센트 · 구두점을 고르게 한 표기가 같은 이름. 그다음에 성이 같고 이름이 서로 어긋나지 않는(세 글자 이상인 이름 낱말이 한쪽에 다 들어 있거나, 첫 이름의 앞 세 글자가 같은) 후보가 하나뿐인 이름. 뒤의 두 단계로 붙은 이름 가운데 카네기홀 기록의 출생 연도와 위키데이터의 출생 연도가 둘 다 있고 2년 넘게 다른 것은 붙이지 않았다. 맞지 않은 이름은 카네기홀의 작곡가 번호대로 따로 센다. 다른 악단의 곡이 500건 이상이고 이름이 맞은 곡의 몫이 85% 이상인 시즌 연대만 코사인과 참고값을 싣는다(곡 수와 이름이 맞은 곡의 몫은 모든 연대에 싣는다).</li>"
                 f"<li><b>홀과 주최(6절).</b> 장소 번호 다섯({' · '.join(HALLS_SHOWN)})을 세 묶음으로 나누고(데이터 면의 carnegie/halls.csv), 나머지 번호는 「그 밖의 공간」이다. 세 지표의 계산과 문턱은 2~4절과 같고 칸만 「연대 × 홀」이다. 공연 종류의 몫은 공연이 500건 미만인 칸에서 내지 않는다. 주최는 1961년 이후 고전음악 공연에서, 주최 칸에 names/271(The Carnegie Hall Corporation)이 있는 공연과 없는 공연(주최 칸이 비었거나 Unknown presenter · Other Presenter 로 적힌 공연 포함)으로 나눈다. 1961년은 names/271 이 기록에 처음 나오는 해다({tot['organizer_271_first_day']}). 홀 사이의 차이, 한 홀 안의 연대 사이 차이와 추세는 판정하지 않는다. 주최는 같은 연대 안에서만 견준다.</li></ul>")
        b.append(folded(f"공연 설명 칸의 값과 종류 ({len(KIND_ORDER)}행)", simple_table(("종류", "공연 설명 칸의 값"), [[esc(kn(c_)), esc(", ".join(v_))] for c_, v_ in KIND_ORDER], num_from=9)))
        b.append("<p><b>값을 본 뒤에 정한 규칙.</b> 대부분의 규칙은 값을 계산하기 전에 적어 두었다. 다음은 시험 계산의 값을 본 뒤에 정했거나 고친 것이다. 그만큼 이 규칙들에는 결과를 보고 고른 선택이 들어 있을 수 있다.</p><ul>"
                 "<li>사망 연도가 없는 작곡가를 「90세 이하」이면 살아 있다고 어림한 것(살아 있는 작곡가의 점), 그리고 공연 종류 그림에서 별표를 붙이는 기준을 5%p로 둔 것.</li>"
                 "<li>합창·관현악 공연을 관현악과 따로 한 종류로 둔 것.</li>"
                 "<li>5절에서 무작위로 뽑은 표본과 견주던 판정을 면에서 접고 「같은 악단 참고값」을 나란히 두기로 한 것, 그리고 판정하는 말을 쓰지 않기로 한 것(그 견줌의 값은 데이터 면의 표에 남아 있다).</li>"
                 "<li>이름 맞추기에서 출생 연도 2년 규칙에 걸린 두 작곡가(윌리엄 버드, 조반니 가브리엘리 — 카네기홀 기록과 위키데이터의 사망 연도가 같다)를 손으로 붙이고 한 사람을 뗀 것. 3절과 4절의 값은 이 손질로 달라지지 않는다.</li>"
                 "<li>추세와 기준값(5%p · 10년 · 500건 등)의 판정을 반올림하기 전 값으로 하기로 한 것.</li>"
                 "<li>6절에서 카네기홀 주최 공연과 그 밖 주최의 공연을 가른 표를 두기로 한 것. 시험 계산에서 1980년대부터 두 값이 갈리는 것을 본 뒤에 정했다(계산 규칙은 그 전에 정한 그대로다).</li></ul>")
        b.append(f"<p class='src'>자료: 카네기홀 공연 기록 — <a href='https://data.carnegiehall.org/'>data.carnegiehall.org</a> (CC0 1.0), 2026년 11월 19일에 받은 판(홀 · 장르 · 주최의 이름과 출연 악단 기록은 12월 19일에 받았다). 이 자료를 만드는 카네기홀의 스크립트는 <a href='https://github.com/CarnegieHall/linked-data'>github.com/CarnegieHall/linked-data</a> 에 있다. 받은 파일 {len(raw)}개의 이름과 SHA-256 해시는 데이터 면의 carnegie/raw_files.csv 에 있다(원자료는 다시 싣지 않는다). "
                 "<a href='https://github.com/nyphilarchive/PerformanceHistory'>New York Philharmonic Performance History</a> (CC0); <a href='https://www.wikidata.org/'>Wikidata</a> (CC0).</p>")
    else:
        b.append("<ul>"
                 "<li><b>Unit.</b> One work on one event's program counts 1; a work (one work number) listed twice in one event counts once, and a row with no work number counts 1 by itself. Section 2 counts events, not works. Decades go by the year of the event; only section 5 uses seasons (on the hall's side a season starting in August, on the Philharmonic's side the season field of its archive).</li>"
                 f"<li><b>Kinds of event.</b> The values of the description field are grouped into ten kinds. With several descriptions, the event goes to the first kind that fits in this order: {order}. With none, it is \"{kn('NONE')}\". The table below this list gives the description values of each kind.</li>"
                 f"<li><b>Classical events.</b> Events of five kinds ({listing([kn(c) for c in ('ORCH', 'CHORORCH', 'CHORAL', 'CHAMBER', 'RECITAL')], False)}) whose genre field is empty or holds opera (genres/33) alone.</li>"
                 f"<li><b>Concentration (section 3).</b> Works with a composer name (surname-only rows included); one person is one composer number in the hall's records. A cell with fewer than 500 such works gives no value, and one with 500 to {N_DRAW - 1} gives only the value as it is, without draws. In a cell with at least {N_DRAW:,} works, {N_DRAW:,} are drawn without replacement {REPS} times; the median of the top-ten share and the range from the 2.5th to the 97.5th percentile of the draws are reported. The random draws start from fixed seeds (0 to {REPS - 1}) and take the works in the order of the rows of the raw files, so that a rerun gives the same values. "
                 f"The same judgment was made on another measure of concentration, the Herfindahl index (HHI: the sum of the squared shares of all composers): {int(hS.triples)} sets of three decades, each at least 20 years from the next, step down for {kn('SCOPE')} (for example the {ex(hS)}) and {int(hO.triples)} for {kn('ORCH')} events (for example the {ex(hO)}), and in these two groups none step up (carnegie/trends.csv on the data page).</li>"
                 "<li><b>Living composers (section 4).</b> The denominator is the works with an actual person's name and a year of birth no later than the year of the event; cells with fewer than 500 give no value. Alive if the year of death is the year of the event or later. With no year of death: alive if the age in the year of the event (year of the event minus year of birth) is 90 or less (the dot); widening to 100 gives the upper end. The comparison of the estimate with another source (\"Easy to misread\" in section 4): among the works placed by age (no year of death and aged 90 or less, so counted as alive), those whose composer was matched to a name on the Philharmonic's list (see below) with a Wikidata year of birth for that name can be compared, and among these the ones with a Wikidata year of death earlier than the year of the event are counted. It is not used in any judgment. A cell whose dot and upper end are more than 10 points apart was to be left out of the trend judgment; there is no such cell.</li>"
                 "<li><b>Age of the works (section 4).</b> Year of the event minus year of composition. All works of a cell are taken, whatever the composer field holds, and the year of composition is the first run of four digits in the work's date field (years of birth and death are read the same way). Works composed later than the year of the event plus one are dropped (one year later is accepted, so some works have an age of −1). Cells with fewer than 500 works of known age give no value. Two cells are told apart only if both have a known age for at least 60% of their works and their medians differ by 10 years or more.</li>"
                 "<li><b>Trends.</b> \"Fell\" or \"rose\" is written only when three decades, each at least 20 years from the next, separate one after another in the same direction. Separate means: in section 3, 95% ranges that do not overlap; for living composers, intervals from the dot to the upper end that do not overlap; for the age of the works, the 10-year rule above. Intervals that touch count as overlapping. The number of such sets of three is given with one example. Sets that share decades are counted separately, and the existence of a set does not mean that there was no rise and fall in between. Judgments use the values before rounding.</li>"
                 f"<li><b>Comparison with the Philharmonic (section 5).</b> In the hall's records a Philharmonic event is one whose title begins with New York Philharmonic, New York Philarmonic (a spelling in the records), Philharmonic Society of New York, Philharmonic-Symphony or Philharmonic Symphony (upper or lower case), or whose presenter record is names/191 or names/50, or whose orchestra record is names/24999 (orchestra records are applied only to events in the November 19 list). On the Philharmonic side, over every program in its archive, each work on a program is weighted by the number of concerts of that program, and only works whose composer is a person count. On the hall's side: works with an actual person's name at the orchestral events among the classical events. "
                 f"Composer names were matched to the Philharmonic's list in this order. First the hand-made tables ({len(man)} cases decided for this page, {n_none} kept apart and {n_match} matched, and the table of the Orchestras page). Then names identical once case, accents and punctuation are evened out. Then the same surname with a single candidate whose given names do not conflict (every given name of three letters or more of one is among those of the other, or the first given names share their first three letters). A name matched in the last two steps was dropped if the hall's records and Wikidata both give a year of birth and the two differ by more than two years. An unmatched name stays apart under its composer number in the hall's records. The cosine and the reference of a season decade are shown only with at least 500 works by other orchestras and at least 85% of them with a matched name (the counts and the matched share are shown for every decade).</li>"
                 f"<li><b>Rooms and presenters (section 6).</b> The location numbers {', '.join(HALLS_SHOWN)} are put in three groups (carnegie/halls.csv on the data page); every other number is \"other rooms\". The three measures are computed as in sections 2 to 4, with the same thresholds, in cells of decade by room. The shares of the kinds of event are not given for a cell with fewer than 500 events. Presenters: classical events from 1961 on, split by whether the presenter field holds names/271 (The Carnegie Hall Corporation) or not (events with an empty presenter field or with Unknown presenter or Other Presenter included). 1961 is the year names/271 first appears in the records ({tot['organizer_271_first_day']}). No judgment is made on differences between rooms, on differences between decades within a room or on trends; presenters are compared within a decade only.</li></ul>")
        b.append(folded(f"Description values and kinds ({len(KIND_ORDER)} rows)", simple_table(("Kind", "Values of the description field"), [[esc(kn(c_)), esc(", ".join(v_))] for c_, v_ in KIND_ORDER], num_from=9)))
        b.append("<p><b>Rules set after seeing values.</b> Most rules were written down before any value was computed. The following were set or changed after trial values had been seen, so they may carry choices made with the results in view.</p><ul>"
                 "<li>Counting a composer with no year of death as alive if \"aged 90 or less\" (the dot for living composers), and the 5-point threshold for the asterisk in the chart of kinds of event.</li>"
                 "<li>Keeping choral-orchestral events as a kind of their own, apart from orchestral events.</li>"
                 "<li>In section 5, dropping a verdict against randomly drawn samples on the page in favor of the same-orchestra reference set alongside, and using no verdict words (the values of that comparison remain in the tables on the data page).</li>"
                 "<li>In name matching, joining by hand two composers stopped by the two-year rule on years of birth (William Byrd and Giovanni Gabrieli; their years of death agree between the hall's records and Wikidata) and separating one. The values of sections 3 and 4 are not affected.</li>"
                 "<li>Judging trends and thresholds (5 points, 10 years, 500 works and the like) on values before rounding.</li>"
                 "<li>Setting the hall's own presentations against other presenters' events in a table of section 6. This was decided after trial values showed the two apart from the 1980s on (the rule of calculation is the one fixed before).</li></ul>")
        b.append(f"<p class='src'>Data: Carnegie Hall performance records, <a href='https://data.carnegiehall.org/'>data.carnegiehall.org</a> (CC0 1.0), as downloaded on November 19, 2026 (the names of rooms, genres and presenters and the orchestra records on December 19). The hall's scripts that produce the data are at <a href='https://github.com/CarnegieHall/linked-data'>github.com/CarnegieHall/linked-data</a>. The names and SHA-256 hashes of the {len(raw)} downloaded files are in carnegie/raw_files.csv on the data page (the raw records are not republished). "
                 "<a href='https://github.com/nyphilarchive/PerformanceHistory'>New York Philharmonic Performance History</a> (CC0); <a href='https://www.wikidata.org/'>Wikidata</a> (CC0).</p>")
    return "".join(b)


# ───────────── section 6: rooms and presenters (1.24) ─────────────
def halls_section(d: dict, lang: str, k: bool, dl, kn, Tn) -> str:
    """Section 6. Every number is read from the tables of 1.24 (halls, events_by_hall, kind_shares_by_hall,
    top10_share_by_hall, work_age_by_hall, top10_share_by_organizer, within_decade_by_organizer)."""
    hn = lambda g: HALL[g][0 if k else 1]  # noqa: E731
    hl, eh, ksh = d["halls"], d["events_by_hall"], d["kind_shares_by_hall"]
    th, ah = d["top10_share_by_hall"], d["work_age_by_hall"]
    org, wo = d["top10_share_by_organizer"], d["within_decade_by_organizer"]
    tot = d["tot"]
    b = []
    L = hl.set_index("location")
    lab = lambda v: esc(L.at[v, "label"])  # noqa: E731
    fd = lambda v: str(L.at[v, "first_day"])  # noqa: E731
    ld = lambda v: str(L.at[v, "last_day"])  # noqa: E731
    nev = {g: Tn(f"events_in_hall_groups.{g}") for g in HG + ["OTHER"]}
    n_other_loc = int((hl.group == "OTHER").sum())
    # the recital hall's older name after the newer one first appears
    crh_late = int(Tn("crh_after_weill"))
    E = eh.pivot(index="decade", columns="group", values="events")
    LS = eh.pivot(index="decade", columns="group", values="late_share_pct")
    last = int(E.index.max())
    rec_mid = [x for x in (1950, 1960, 1970) if x in LS.index]
    rlo, rhi = LS.loc[rec_mid, "RECITAL_HALL"].min(), LS.loc[rec_mid, "RECITAL_HALL"].max()
    mhi = LS.loc[rec_mid, "MAIN"].max()
    assert rhi > 50 and mhi < 20, "rewrite the sentence on late registration by room"

    # opening: what, what shows, what to watch
    T2 = th.set_index(["group", "decade"])
    tm, tr = T2.loc[("MAIN", last)], T2.loc[("RECITAL_HALL", last)]
    b.append(f"<h2 id='halls'>6. {'홀별로, 그리고 누가 연 공연인가' if k else 'By room, and by presenter'}</h2>")
    if k:
        b.append(f"<p>카네기홀 건물에는 공연장이 여럿 있다. 기록의 장소 번호 {Tn('location_records')}가지 가운데 다섯을 그 이름으로 보고 세 홀로 묶었다. 홀 이름은 기록에 적힌 영어 이름 그대로 적는다. "
                 f"<b>{hn('MAIN')}</b>(공연 {nev['MAIN']:,}건)은 두 번호다: {lab('venues/5')}({fd('venues/5')}~{ld('venues/5')}), {lab('venues/94684')}({fd('venues/94684')}~). "
                 f"<b>{hn('RECITAL_HALL')}</b>({nev['RECITAL_HALL']:,}건)도 두 번호다: {lab('venues/94042')}({fd('venues/94042')}~), {lab('venues/1')}({fd('venues/1')}~). 뒤 이름이 처음 나온 뒤에도 앞 이름으로 적힌 공연이 {crh_late}건 있다. "
                 f"<b>{hn('ZANKEL')}</b>({nev['ZANKEL']:,}건)은 {lab('venues/65521')}({fd('venues/65521')}~) 하나다. "
                 f"두 번호를 묶은 곳은 기록의 이름과 날짜로 보아 한 무대가 이름을 바꾼 것으로 보았다. 나머지 {n_other_loc}가지 번호(공연 {nev['OTHER']:,}건)는 「{hn('OTHER')}」이고, 이 면에는 공연 수만 싣는다.</p>")
        b.append(f"<p>홀을 나누면 뒤늦게 등록된 공연의 몫이 홀마다 크게 다르다. {hn('RECITAL_HALL')}은 1950~1970년대 공연의 {h1(rlo)}~{h1(rhi)}%가 뒤늦게 등록된 공연이고, {hn('MAIN')}은 같은 연대에 많아야 {h1(mhi)}%다. "
                 f"그래서 홀 사이의 차이나 한 홀 안의 연대별 차이를 레퍼토리의 변화로 읽지 않는다. 이 절에서는 추세 판정을 하지 않고 값을 나란히 둔다. 예를 들어 {dl(last)} 고전음악 공연에서 가장 많이 연주된 작곡가 열 명의 몫(3절과 같은 방법)은 {hn('MAIN')} {h1(tm.top10_med)}%, {hn('RECITAL_HALL')} {h1(tr.top10_med)}%다.</p>")
    else:
        b.append(f"<p>The Carnegie Hall building has several performance spaces. The {Tn('location_records')} location numbers of the records are read through their names, and five of them are put in three rooms; room names are given as the records spell them. "
                 f"<b>The {hn('MAIN')}</b> is {lab('venues/5')} ({fd('venues/5')} to {ld('venues/5')}) and {lab('venues/94684')} (from {fd('venues/94684')}), {nev['MAIN']:,} events. "
                 f"<b>The {hn('RECITAL_HALL')}</b> is {lab('venues/94042')} (from {fd('venues/94042')}) and {lab('venues/1')} (from {fd('venues/1')}), {nev['RECITAL_HALL']:,} events ({crh_late} events still carry the name {lab('venues/94042')} after {lab('venues/1')} first appears). "
                 f"<b>{hn('ZANKEL')}</b> is a single number, {lab('venues/65521')} (from {fd('venues/65521')}), {nev['ZANKEL']:,} events. "
                 f"Where two numbers are joined, the recorded names and dates suggest one stage that changed its name. The other {n_other_loc} numbers ({nev['OTHER']:,} events) are \"{hn('OTHER')}\", shown on this page by their number of events only.</p>")
        b.append(f"<p>Split by room, the share of events registered late differs widely. In the {hn('RECITAL_HALL')}, {h1(rlo)}% to {h1(rhi)}% of the events of the 1950s to the 1970s were registered late; in the {hn('MAIN')}, at most {h1(mhi)}% in the same decades. "
                 f"So differences between rooms, or between decades within a room, are not read as changes in the repertoire. No trend judgment is made in this section; the values are set side by side. For example, the share of the ten most performed composers at classical events in the {dl(last)} (the method of section 3) is {h1(tm.top10_med)}% in the {hn('MAIN')} and {h1(tr.top10_med)}% in the {hn('RECITAL_HALL')}.</p>")

    # events by room
    rows = []
    for x in E.index:
        r = [dl(x)]
        for g in HG:
            v = E.at[x, g] if g in E.columns else float("nan")
            r += ["" if pd.isna(v) else f"{int(v):,}", "" if pd.isna(v) else f"{h1(LS.at[x, g])}%"]
        v = E.at[x, "OTHER"] if "OTHER" in E.columns else float("nan")
        rows.append(r + ["" if pd.isna(v) else f"{int(v):,}"])
    head = (["연대"] + [h for g in HG for h in (f"{hn(g)} 공연", "뒤늦게 등록된 몫")] + [f"{hn('OTHER')} 공연"]) if k else \
           (["Decade"] + [h for g in HG for h in (f"{hn(g)}: events", "registered late")] + [f"{hn('OTHER')}: events"])
    b.append(f"<h3>{'홀별 공연 수' if k else 'Events by room'}</h3>")
    b.append(simple_table(head, rows))
    b.append("<p class='src'>" + ("빈칸은 그 연대에 그 홀로 적힌 공연이 없다는 뜻이다. 「뒤늦게 등록된 몫」은 그 홀 · 그 연대의 공연 가운데 1절의 기준으로 뒤늦게 등록된 공연의 몫이다. 2020년대는 2026년 11월까지다." if k else
                                  "A blank means no event of that decade is recorded in that room. \"Registered late\" is the share of that room's events of that decade registered late by the rule of section 1. The 2020s run to November 2026.") + "</p>")

    # kinds of event by room
    K = ksh.dropna(subset=["pct_ORCH"])
    flag = K[K.flag_backfill.map(str) == "True"]
    lastK = K[K.decade == last].set_index("group")

    def top2(g):
        r = lastK.loc[g]
        kk = sorted(KINDS, key=lambda c: -float(r[f"pct_{c}"]))[:2]
        return " · ".join(f"{kn(c)} {h1(r[f'pct_{c}'])}%" for c in kk) if k else listing([f"{kn(c)} {h1(r[f'pct_{c}'])}%" for c in kk], False)
    fl = listing([f"{hn(r.group)} {dl(r.decade)}" for r in flag.itertuples()], k)
    b.append(f"<h3>{'홀별 공연 종류' if k else 'Kinds of event by room'}</h3>")
    if k:
        b.append(f"<p>공연 종류의 몫(2절과 같은 열 종류)을 홀마다 연대별로 냈다. 공연이 500건 미만인 칸은 내지 않았다. {dl(last)}에 몫이 가장 큰 두 종류는 {hn('MAIN')} {top2('MAIN')}, {hn('RECITAL_HALL')} {top2('RECITAL_HALL')}, {hn('ZANKEL')} {top2('ZANKEL')}다. "
                 f"2절의 별표와 같은 기준(뒤늦게 등록된 공연을 빼면 어느 한 종류의 몫이 5%p 이상 달라진다)에 걸리는 칸은 {fl}이다.</p>")
    else:
        b.append(f"<p>The shares of the kinds of event (the ten kinds of section 2) are given for each room by decade, except in cells with fewer than 500 events. In the {dl(last)} the two largest kinds are {top2('MAIN')} in the {hn('MAIN')}, {top2('RECITAL_HALL')} in the {hn('RECITAL_HALL')} and {top2('ZANKEL')} in {hn('ZANKEL')}. "
                 f"The cells caught by the rule of the asterisk in section 2 (without the events registered late, the share of at least one kind moves by 5 points or more) are {fl}.</p>")
    kt = pd.DataFrame({"hall": [hn(g) for g in K.group], "dec": [dl(x) for x in K.decade], "events": K.events.values,
                       **{c: K[f"pct_{c}"].values / 100 for c in KINDS}, "late": K.late_share_pct.values / 100,
                       "flag": [("뒤늦은 등록에 민감" if k else "sensitive to late registration") if str(f) == "True" else "" for f in K.flag_backfill]})
    b.append(_table(kt, [("hall", "홀" if k else "room", None), ("dec", "연대" if k else "decade", None), ("events", "공연" if k else "events", ",.0f")]
                    + [(c, kn(c), ".1%") for c in KINDS] + [("late", "뒤늦게 등록된 공연" if k else "registered late", ".1%"), ("flag", "표시" if k else "mark", None)],
                    "chhallkind", lang))

    # top-ten share by room (chart) and age of the works by room (table)
    TH = th.dropna(subset=["top10_med"])
    ser = [(g, hn(g), HCOL[g], [(int(r.decade), r.top10_med, r.top10_lo, r.top10_hi) for r in TH[TH.group == g].itertuples()]) for g in HG]
    nolate = TH[TH.late_overlap.map(str) == "False"]
    small = th[th.top10_med.isna() & th.top10_raw.notna()]
    tipH = lambda key, lab_, d_, v, lo, hi: (f"{d_}년대 {lab_}: 가운데 값 {h1(v)}%, 200번 가운데 약 95%가 {h1(lo)}~{h1(hi)}%" if k else f"{d_}s, {lab_}: median {h1(v)}%, about 95% of 200 draws between {h1(lo)}% and {h1(hi)}%")  # noqa: E731
    z0 = int(TH[TH.group == "ZANKEL"].decade.min())
    zr = TH[(TH.group == "ZANKEL")].set_index("decade")
    mr_ = TH[TH.group == "MAIN"].set_index("decade")
    rr_ = TH[TH.group == "RECITAL_HALL"].set_index("decade")
    b.append(f"<h3>{'홀별 작곡가 쏠림과 곡의 나이' if k else 'Concentration and the age of the works by room'}</h3>")
    b.append(fig_notes.fx(
        svg_series(ser, k, "홀별로 본 가장 많이 연주된 작곡가 열 명의 몫 — 고전음악 공연, 곡 1,000건으로 맞춘 값" if k else "Share of the ten most performed composers by room — classical events, cut to 1,000 works",
                   "공연한 연대 (가로) · 상위 열 명의 곡이 차지하는 몫 (세로) — 위쪽일수록 적은 수의 작곡가에게 몰려 있다" if k else "Decade of the event (horizontal) · share of works by the top ten (vertical) — higher means more concentrated on a few composers",
                   60, 10, "%", False, tipf=tipH),
        ("고전음악 공연을 홀별로 나누어, 가장 많이 연주된 작곡가 열 명의 곡이 차지하는 몫을 연대마다 점으로 그린 그림이다." if k else "The share of works by the ten most performed composers at classical events, split by room, one dot per decade and room."), dict(
            how=("3절의 그림과 같은 방법이다. 홀 · 연대마다 작곡가 이름이 적힌 곡 1,000건을 무작위로 200번 뽑아 상위 열 명의 몫을 냈고, 점은 그 가운데 값, 옅은 세로 막대는 약 95%가 들어가는 범위다. 한 연대에 점이 셋까지 나란히 있고 색이 홀을 가른다. 이름이 적힌 곡이 1,000건이 안 되는 칸은 그리지 않았다." if k else
                 "The method is that of the chart in section 3: for each room and decade, 1,000 works with a named composer were drawn at random 200 times and the top-ten share taken each time; the dot is the median and the light vertical bar holds about 95% of the draws. Up to three dots stand side by side in a decade, the color telling the room. Cells with fewer than 1,000 works with a named composer are not drawn."),
            one=(f"{dl(last)}의 {hn('MAIN')} 점은 {h1(mr_.at[last, 'top10_med'])}%다. 그 연대 본홀 고전음악 공연의 곡에서 1,000건을 뽑으면 그 안에서 가장 많이 나온 작곡가 열 명의 곡이 {h1(mr_.at[last, 'top10_med'] * 10, 0)}건쯤이라는 뜻이다(3절과 같이 뽑을 때마다 열 명을 새로 센다)." if k else
                 f"The {hn('MAIN')} dot for the {dl(last)} is at {h1(mr_.at[last, 'top10_med'])}%: of 1,000 works drawn from that decade's classical events in the {hn('MAIN')}, about {h1(mr_.at[last, 'top10_med'] * 10, 0)} are by the ten composers most frequent in that draw (as in section 3, the ten are counted afresh in each draw)."),
            nums=(f"{hn('MAIN')}은 {dl(int(mr_.index.min()))} {h1(mr_.top10_med.iloc[0])}%, {dl(last)} {h1(mr_.at[last, 'top10_med'])}%이고, {hn('RECITAL_HALL')}은 {dl(int(rr_.index.min()))} {h1(rr_.top10_med.iloc[0])}%, {dl(last)} {h1(rr_.at[last, 'top10_med'])}%이다. {hn('ZANKEL')}은 {dl(z0)}부터 값이 있고 {dl(last)}에 {h1(zr.at[last, 'top10_med'])}%다." if k else
                  f"The {hn('MAIN')} is at {h1(mr_.top10_med.iloc[0])}% in the {dl(int(mr_.index.min()))} and {h1(mr_.at[last, 'top10_med'])}% in the {dl(last)}; the {hn('RECITAL_HALL')} at {h1(rr_.top10_med.iloc[0])}% in the {dl(int(rr_.index.min()))} and {h1(rr_.at[last, 'top10_med'])}% in the {dl(last)}. {hn('ZANKEL')} has values from the {dl(z0)} and stands at {h1(zr.at[last, 'top10_med'])}% in the {dl(last)}."),
            mis=(f"홀 사이의 거리를 「어느 홀의 레퍼토리가 더 좁다」는 판정으로 읽지 않는다. 홀마다 공연 종류의 구성이 다르고(위 표), 뒤늦게 등록된 공연의 몫도 다르다. 뒤늦게 등록된 공연을 빼고 같은 계산을 하면 {f'그린 {len(TH)}칸 가운데 {len(nolate)}칸에서 막대가 원래 막대와 겹치지 않는다' if len(nolate) else f'그린 {len(TH)}칸 모두 막대가 원래 막대와 겹친다'}. 이름이 적힌 곡이 500~999건이라 뽑지 않은 칸({listing([f'{hn(r.group)} {dl(r.decade)}' for r in small.itertuples()], True)})은 그리지 않고 데이터 면의 표에만 둔다." if k else
                 f"The distance between rooms is not read as one room's repertoire being narrower. The rooms hold different mixes of kinds of event (the table above) and different shares of events registered late. Repeating the calculation without the events registered late, {f'{len(nolate)} of the {len(TH)} cells drawn give a bar that does not overlap the main one' if len(nolate) else f'every one of the {len(TH)} cells drawn gives a bar that overlaps the main one'}. Cells with 500 to 999 works with a named composer, which are not drawn ({listing([f'{hn(r.group)}, {dl(r.decade)}' for r in small.itertuples()], False)}), are only in the table on the data page.")), lang))
    A = ah.dropna(subset=["age_median"]).set_index(["group", "decade"])
    rows = []
    for x in sorted(set(int(v) for v in th.decade)):
        r = [dl(x)]
        for g in HG:
            if (g, x) in T2.index and pd.notna(T2.at[(g, x), "top10_med"]):
                t_ = T2.loc[(g, x)]
                r.append(f"{h1(t_.top10_med)}% ({h1(t_.top10_lo)}~{h1(t_.top10_hi)})")
            else:
                r.append("")
            if (g, x) in A.index:
                a_ = A.loc[(g, x)]
                r.append(f"{h1(a_.age_median, 0)}{'년' if k else ''} ({h1(a_.coverage_pct)}%)")
            else:
                r.append("")
        rows.append(r)
    head = (["연대"] + [h for g in HG for h in (f"{hn(g)} 상위 열 명 (95% 범위)", f"{hn(g)} 곡 나이 가운데 값 (작곡 연도가 적힌 곡)")]) if k else \
           (["Decade"] + [h for g in HG for h in (f"{hn(g)}: top ten (95% range)", f"{hn(g)}: median age (works with a year)")])
    b.append(simple_table(head, rows))
    low60 = A[A.coverage_pct < 60]
    b.append("<p class='src'>" + (f"곡의 나이는 4절과 같은 방법이다(공연한 해 − 작곡 연도의 가운데 값, 나이를 아는 곡이 500건 미만이면 값 없음). 괄호 안은 그 칸의 곡 가운데 나이를 아는 곡의 몫이고, 60%에 못 미치는 칸은 {f'{len(low60)}칸이다' if len(low60) else '없다'}. 2020년대는 2026년 11월까지의 공연이다." if k else
                                  f"The age of the works is computed as in section 4 (median of the year of the event minus the year of composition; no value with fewer than 500 works of known age). In brackets, the share of the cell's works of known age; {len(low60) if len(low60) else 'no'} cell{'s' if len(low60) != 1 else ''} fall{'s' if len(low60) == 1 else ''} below 60%. The 2020s run to November 2026.") + "</p>")

    # presenters
    O = org.dropna(subset=["top10_med"]).set_index(["group", "decade"])
    W_ = wo.set_index("decade")
    hi_ = [int(x) for x in W_.index if W_.at[x, "verdict"] == "higher"]
    ov_ = [int(x) for x in W_.index if W_.at[x, "verdict"] == "not distinguished"]
    assert len(hi_) + len(ov_) == len(W_), "a decade where the hall's own events sit lower: rewrite the presenter paragraph"
    n_all, n271, n_noorg = Tn("scope_events_1961_on"), Tn("scope_events_1961_on_org271"), Tn("scope_events_1961_on_no_organizer")
    n258, n7, n_sh = Tn("scope_events_1961_on_org258"), Tn("scope_events_1961_on_org7"), Tn("scope_events_1961_on_org271_shared")
    ex_ = max(hi_)
    a_, o_ = O.loc[("ORG271", ex_)], O.loc[("OTHER", ex_)]
    yrs = lambda xs: listing([str(x) for x in xs], True) + "년대" if k else "the " + listing([f"{x}s" for x in xs], False)  # noqa: E731
    b.append(f"<h3>{'누가 연 공연인가 — 카네기홀 주최와 그 밖' if k else 'Who presented the event: the hall itself and others'}</h3>")
    if k:
        b.append(f"<p>공연 기록의 주최 칸에는 그 공연을 연 주최(단체나 사람)의 번호가 적혀 있다(names/271 같은 값이 카네기홀 기록 안의 번호다). names/271 은 The Carnegie Hall Corporation 이고(이 절에서는 「카네기홀 주최」라 부른다), 기록에는 {tot['organizer_271_first_day']}에 처음 나온다. 그래서 1961년 이후 고전음악 공연을 주최 칸에 names/271 이 있는 공연({n271:,}건, {h1(100 * n271 / n_all)}%. 주최 칸에 다른 주최가 함께 적힌 {n_sh:,}건 포함)과 나머지 공연(모두 {n_all - n271:,}건. 그 가운데 주최 칸에 Unknown presenter 가 있는 공연이 {n258:,}건, Other Presenter 가 있는 공연이 {n7:,}건이고 주최 칸이 빈 공연이 {n_noorg:,}건이다)으로 나누어, 3절과 같은 방법으로 상위 열 명의 몫을 냈다. 1960년대 칸은 1961~1969년이다.</p>")
        b.append(f"<p>카네기홀 주최 공연의 95% 범위가 나머지 공연의 범위보다 위에 있고 서로 겹치지 않는 연대가 {len(hi_)}개({yrs(hi_)})이고, {yrs(ov_)}에는 두 범위가 겹친다. 예를 들어 {dl(ex_)}에는 카네기홀 주최 {h1(a_.top10_med)}%({h1(a_.top10_lo)}~{h1(a_.top10_hi)}), 나머지 {h1(o_.top10_med)}%({h1(o_.top10_lo)}~{h1(o_.top10_hi)})다. "
                 "주최 칸은 누가 공연을 열었는지를 적은 것이지 누가 프로그램을 골랐는지를 적은 것이 아니다. 카네기홀 주최 공연에는 다른 악단의 공연도 들어 있고(공연 이름에 Vienna Philharmonic · Philadelphia Orchestra 같은 악단 이름이 있는 공연), 나머지 공연에는 주최를 알 수 없게 적힌 공연이 섞여 있다(위). 이 차이를 「카네기홀이 고른 레퍼토리가 더 좁다」는 판정으로 읽지 않는다.</p>")
    else:
        b.append(f"<p>The presenter field of a record holds the number of the presenter (a body or a person) that put on the event (a value such as names/271 is a number within the Carnegie Hall records). names/271 is The Carnegie Hall Corporation (called \"the hall's own\" here), first appearing in the records on {tot['organizer_271_first_day']}. So the classical events from 1961 on are split into those with names/271 in the presenter field ({n271:,}, {h1(100 * n271 / n_all)}%, including {n_sh:,} that list another presenter as well) and the rest ({n_all - n271:,} in all: events of other presenters, among them {n258:,} events whose presenter field includes Unknown presenter, {n7:,} that include Other Presenter and {n_noorg:,} with an empty presenter field), and the top-ten share is taken as in section 3. The 1960s cell covers 1961 to 1969.</p>")
        b.append(f"<p>The 95% range for the hall's own events sits above that of the other events without overlapping in {len(hi_)} decades ({yrs(hi_)}); in {yrs(ov_)} the two ranges overlap. In the {dl(ex_)}, for example, the hall's own events stand at {h1(a_.top10_med)}% ({h1(a_.top10_lo)} to {h1(a_.top10_hi)}) and the others at {h1(o_.top10_med)}% ({h1(o_.top10_lo)} to {h1(o_.top10_hi)}). "
                 "The presenter field says who put on an event, not who chose the program. The hall's own events include events by other orchestras (events whose titles name orchestras such as the Vienna Philharmonic or the Philadelphia Orchestra), and the others include events whose presenter is not identified (above). The gap is not read as the hall choosing a narrower repertoire.</p>")
    rows = []
    for x in sorted(W_.index):
        a2, o2 = O.loc[("ORG271", x)], O.loc[("OTHER", x)]
        rows.append([dl(x) if x != 1960 else ("1960년대 (1961~)" if k else "1960s (from 1961)"),
                     f"{int(a2.U_named):,}", f"{h1(a2.top10_med)}% ({h1(a2.top10_lo)}~{h1(a2.top10_hi)})",
                     f"{int(o2.U_named):,}", f"{h1(o2.top10_med)}% ({h1(o2.top10_lo)}~{h1(o2.top10_hi)})",
                     ("겹치지 않음" if k else "apart") if W_.at[x, "verdict"] == "higher" else ("겹침" if k else "overlap")])
    b.append(simple_table(("연대", "카네기홀 주최: 이름이 적힌 곡", "카네기홀 주최: 상위 열 명 (95% 범위)", "나머지: 이름이 적힌 곡", "나머지: 상위 열 명 (95% 범위)", "두 범위") if k else
                          ("Decade", "Hall's own: works with a named composer", "Hall's own: top ten (95% range)", "Others: works with a named composer", "Others: top ten (95% range)", "The two ranges"), rows))
    return "".join(b)


def _table(df: pd.DataFrame, cols, tid: str, lang: str) -> str:
    """A folded, sortable table (the same form as on the Orchestras page). Values are first rounded half up to the
    digit shown, as in the text and the charts (Python's own formatting rounds a half to the even digit)."""
    import orchestra_pages
    df = df.copy()
    for c, _, f in cols:
        if f == ".0f":
            df[c] = df[c].map(lambda v: v if pd.isna(v) else math.floor(round(float(v), 6) + 0.5)).astype(object)
        elif f == ".1%":
            df[c] = df[c].map(lambda v: v if pd.isna(v) else math.floor(round(float(v) * 100, 6) * 10 + 0.5) / 1000)
    return orchestra_pages.table(df, cols, tid, lang)


def build(lang: str, path: Path, page_fn) -> None:
    import orchestra_pages
    body = render(lang, orchestra_pages.name)
    path.write_text(page_fn(lang, T[lang]["title"], body, desc=T[lang]["lead"], active="carnegie"), encoding="utf-8")
