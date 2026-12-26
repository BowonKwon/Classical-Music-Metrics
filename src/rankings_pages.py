# -*- coding: utf-8 -*-
"""The page 'Who picked which composers': ranking lists side by side (tables from rankings.py).

The page never blends lists into one score and never fills a place that a list did not publish.
Rows are in alphabetical order (Korean: 가나다), not by any total.
"""
from __future__ import annotations

import html
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data/derived/rankings"
FILES = ["rankings_featured.csv", "rankings_first_places.csv", "rankings_overlap.csv", "rankings_kbs_composers.csv", "rankings_listeners.csv", "rankings_summary.json"]
SRC = {f: "rankings" for f in FILES}

IDS = ["C1", "C2", "E1", "E2", "E3", "R1", "P1", "P2", "P3"]
# kind of list: who made it. colour = kind, mark = how it was made (see legend)
KIND = {"C1": "comp", "C2": "comp", "E1": "editor", "E2": "editor", "E3": "editor", "R1": "stat", "P1": "perf", "P2": "perf", "P3": "perf"}
KCOL = {"comp": "var(--g1)", "editor": "var(--g3)", "stat": "var(--g5)", "perf": "var(--g4)"}
KNAME = {"comp": ("작곡가에게 물은 것", "Composers were asked"), "editor": ("한두 사람이 매긴 것", "One or two people ranked"),
         "stat": ("참고 자료로 계산한 것", "Computed from reference works"), "perf": ("공연 기록에서 센 것", "Counted from performance records")}
LANE = {"comp": -11, "editor": 0, "stat": 0, "perf": 11}
SHORT = {"C1": ("작곡가 174명 설문 2019", "174 composers, 2019"), "C2": ("같은 잡지 기사 2025", "Same magazine, 2025"),
         "E1": ("DigitalDreamDoor", "DigitalDreamDoor"), "E2": ("스미스 조정판", "Smith, adjusted"), "E3": ("토마시니 2011", "Tommasini, 2011"),
         "R1": ("스미스 통계판", "Smith, statistical"), "P1": ("뉴욕 필", "NY Phil"), "P2": ("카네기홀", "Carnegie Hall"), "P3": ("국내 네 악단", "Four Korean orchestras")}
REPRINT = ("https://www.flavorwire.com/145165/the-10-best-classical-composers-ever-according-to-the-new-york-times-that-is", "https://volokh.com/2011/01/22/the-top-ten/")
SMITH_METHOD = "https://people.wku.edu/charles.smith/music/stats1.htm"
KBS_BLOG = {"2015": "https://blog.naver.com/dmitrii00/221431977632", "2021": "https://blog.naver.com/competbank/223197078984"}   # personal blog posts that give the charts
URL = {"C1": "https://www.classical-music.com/news/js-bach-greatest-composer-all-time-say-today-s-leading-composers-bbc-music-magazine",
       "C2": "https://www.classical-music.com/features/composers/50-greatest-composers-all-time",
       "E1": "https://digitaldreamdoor.com/pages/best-classic-comp.html",
       "E2": "https://people.wku.edu/charles.smith/music/images/stats6.pdf",
       "R1": "https://people.wku.edu/charles.smith/music/images/stats6.pdf"}
KO_FIX = {"Monteverdi, Claudio": "몬테베르디", "Strauss, Richard": "리하르트 슈트라우스", "Reich, Steve": "라이시", "Palestrina, Giovanni Da": "팔레스트리나", "Puccini, Giacomo": "푸치니", "Wolf, Hugo": "볼프", "Vaughan Williams, Ralph": "본 윌리엄스"}
KO_SORT = {}   # where the row goes in 가나다 order

T = {"ko": {"title": "누가 어떤 작곡가를 골랐나", "nav": "순위 목록",
            "lead": "작곡가의 순위를 매긴 목록 아홉 개를 나란히 놓았다. 작곡가들이 뽑은 것, 한두 사람이 매긴 것, 참고 자료로 계산한 것, 공연 기록에서 센 것을 따로 표시하고, 하나의 순위로 합치지 않는다."},
     "en": {"title": "Who picked which composers", "nav": "Ranking lists",
            "lead": "Nine ranked lists of composers, side by side. Lists voted by composers, ranked by one or two people, computed from reference works and counted from performance records are marked apart and are not blended into one ranking."}}

# listener polls of works. Classic FM (UK): press releases of Global, the station's owner. first = the piece in first place.
CFM = [(2020, ("13만 표 넘게", "more than 130,000 votes"), ("본 윌리엄스 「종달새의 비상」", "Vaughan Williams, The Lark Ascending"), ("베토벤 · 모차르트 (각 17곡)", "Beethoven and Mozart (17 each)"), "https://global.com/classicfm-hof-2020/", "Vaughan Williams", ("Beethoven", "Mozart")),
       (2024, ("10만 표 넘게", "more than 100,000 votes"), ("라흐마니노프 피아노 협주곡 2번", "Rachmaninoff, Piano Concerto No. 2"), ("모차르트 (13곡)", "Mozart (13)"), "https://global.com/the-classic-fm-hall-of-fame-2024-results-revealed/", "Rachmaninoff", ("Mozart",)),
       (2025, ("9만 표 가까이", "almost 90,000 votes"), ("라흐마니노프 피아노 협주곡 2번", "Rachmaninoff, Piano Concerto No. 2"), ("모차르트 (13곡)", "Mozart (13)"), "https://global.com/the-classic-fm-hall-of-fame-2025/", "Rachmaninoff", ("Mozart",)),
       (2026, ("9만 표 가까이", "almost 90,000 votes"), ("칼 젠킨스 「무장한 사람: 평화를 위한 미사」", "Karl Jenkins, The Armed Man: A Mass for Peace"), ("모차르트 (12곡)", "Mozart (12)"), "https://global.com/the-classic-fm-hall-of-fame-2026-the-results/", "Jenkins", ("Mozart",))]
KBS21_URL = "http://www.dailypennews.co.kr/news/articleView.html?idxno=12769"   # press report with the number of voters
KBS22_URL = "https://mylovekbs.kbs.co.kr/index.html?source=mylovekbs&sname=mylovekbs&stype=magazine&contents_id=70000000399343"
KBS_FIRST_BY = {"2015": "라흐마니노프", "2021": "베토벤"}
KBS_URL = "http://vertical.kbs.co.kr/index.html?sname=story&source=radio&stype=card&contents_id=70000000266113"
ARTE_URL = "https://www.hankyung.com/article/2026010897141"
KBS_EN = {"베토벤": "Beethoven", "모차르트": "Mozart", "쇼팽": "Chopin", "바흐": "Bach", "슈베르트": "Schubert", "브람스": "Brahms", "라흐마니노프": "Rachmaninoff",
          "차이콥스키": "Tchaikovsky", "슈만": "Schumann", "드보르자크": "Dvořák", "말러": "Mahler", "리스트": "Liszt",
          "시벨리우스": "Sibelius", "비발디": "Vivaldi", "생상스": "Saint-Saëns", "하이든": "Haydn", "베르디": "Verdi", "파가니니": "Paganini"}
KBS_NAME = {"2015": ("「우리가 사랑하는 클래식」", "KBS Classic FM (Korea)"), "2021": ("「우리가 사랑한 클래식」", "KBS Classic FM (Korea)")}   # the name of each year's poll
KBS_FIRST = {"2015": ("라흐마니노프 피아노 협주곡 2번", "Rachmaninoff, Piano Concerto No. 2"), "2021": ("베토벤 피아노 협주곡 5번 「황제」", "Beethoven, Piano Concerto No. 5 (Emperor)")}
KBS_VOTERS = {"2015": ("1,458명", "1,458 people"), "2021": ("2,002명", "2,002 people")}

PLEN = {"P1": ("%s명", "%s composers"), "P2": ("기록 %s건", "%s records"), "P3": ("%s명", "%s composers")}   # length of the lists counted here
W = 900
TTL = 'style="font-weight:600;font-size:12.5px;fill:var(--fg)"'
RCSS = """
.rk td.na,.rk span.na{color:var(--fg3);font-size:.84rem;white-space:nowrap}
.rk th.grp{text-align:center;border-bottom:2px solid var(--line);font-size:.8rem}
.rk thead th{cursor:default;white-space:normal;vertical-align:bottom;min-width:4.2rem}
.rk td.num,.rk th.num{text-align:right}
.rk tbody th{font-weight:500;text-align:left;white-space:nowrap}
.rkl table{min-width:720px;table-layout:fixed;width:100%}.rkl td,.rkl th{white-space:normal;overflow-wrap:anywhere;vertical-align:top}.rkl th:nth-child(1){width:27%}.rkl th:nth-child(2){width:19%}.rkl th:nth-child(3){width:32%}.rkl th:nth-child(4){width:10%}.rkl th:nth-child(5){width:12%}
.rkq table{min-width:760px}.rkq td,.rkq th{vertical-align:top}
.figscroll{overflow-x:auto}.figscroll svg{min-width:820px}
.mk{display:inline-block;vertical-align:-2px;margin-right:.3rem}
.lg{display:flex;flex-wrap:wrap;gap:.3rem 1.2rem;font-size:.88rem;color:var(--fg2);margin:.5rem 0}
.rksort[hidden]{display:none}
.rksort{display:flex;flex-wrap:wrap;gap:.35rem .6rem;align-items:center;font-size:.9rem;color:var(--fg2);margin:.7rem 0 .15rem}
.rksort label{font-weight:600;color:var(--fg)}
.rksort select{font:inherit;color:var(--fg);background:var(--card);border:1px solid var(--line);border-radius:8px;padding:.3rem .5rem;max-width:100%}
.rknote{margin:.1rem 0 .5rem;font-size:.86rem;color:var(--fg2)}
#rk-fig g.rw{transition:transform .3s}#rk-fig g.m{transition:opacity .2s}
@media(prefers-reduced-motion:reduce){#rk-fig g.rw,#rk-fig g.m{transition:none}}
""" + "".join('#rk-tab table[data-s="%s"] tbody tr>:nth-child(%d),#rk-tab table[data-s="%s"] thead tr:last-child>:nth-child(%d){background:var(--bg2)}#rk-tab table[data-s="%s"] thead tr:last-child>:nth-child(%d){box-shadow:inset 0 -2px 0 var(--accent2)}' % (i, j + 2, i, j + 2, i, j + 2)
              for j, i in enumerate(IDS)) + "\n"


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def load() -> dict:
    d = {"F": pd.read_csv(D / "rankings_featured.csv", keep_default_na=False), "P": pd.read_csv(D / "rankings_first_places.csv", keep_default_na=False),
         "O": pd.read_csv(D / "rankings_overlap.csv", keep_default_na=False), "K": pd.read_csv(D / "rankings_kbs_composers.csv", keep_default_na=False),
         "S": json.loads((D / "rankings_summary.json").read_text(encoding="utf-8")),
         "L": pd.read_csv(D / "rankings_listeners.csv", keep_default_na=False)}
    return d


EN_SHORT = {"Strauss, Richard": "Richard Strauss", "Strauss, Johann, II": "Johann Strauss II", "Dvorak, Antonín": "Dvořák"}


def short(c: str, lang: str, name) -> str:
    """Name for running text and for the rows of the chart: the Korean name, or the surname in English."""
    if lang == "ko":
        return cname(c, lang, name)
    if c in EN_SHORT:
        return EN_SHORT[c]
    import re
    return re.sub(r"^.*\[(.+)\]$", r"\1", c.split(",")[0].strip())


EN_FULL = {"Palestrina, Giovanni Da": "Giovanni Pierluigi da Palestrina"}   # the NY Phil spelling drops part of the name


def cname(c: str, lang: str, name) -> str:
    if lang == "ko" and c in KO_FIX:
        return KO_FIX[c]
    if lang == "en" and c in EN_FULL:
        return EN_FULL[c]
    return name(c, lang)


def ordinal(v) -> str:
    s = '%g' % float(v)
    if '.' in s:
        return 'place ' + s
    n = int(s)
    return s + ('th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th'))


def listing(items, k: bool) -> str:
    items = [str(x) for x in items]
    if k:
        return " · ".join(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def glance(k: bool, what: str, seen: str, caution: str) -> str:
    h = ("한눈에 보기", "무엇을 보는 면인가", "무엇이 보이는가", "조심할 것") if k else ("At a glance", "What this page looks at", "What shows", "Watch for")
    return f"<aside class='glance'><p class='glance-h'>{h[0]}</p><dl><dt>{h[1]}</dt><dd>{what}</dd><dt>{h[2]}</dt><dd>{seen}</dd><dt>{h[3]}</dt><dd>{caution}</dd></dl></aside>"


def table(head, rows, num_from=1, cls="") -> str:
    th = "".join(f"<th{' class=num' if i >= num_from else ''}>{h}</th>" for i, h in enumerate(head))
    tr = "".join("<tr>" + "".join(f"<td{' class=num' if i >= num_from else ''}>{c}</td>" for i, c in enumerate(r)) + "</tr>" for r in rows)
    return f"<div class='wrap {cls}'><table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>"


def folded(summary: str, inner: str) -> str:
    return f"<details><summary style='cursor:pointer;color:var(--fg2);font-size:.9rem;margin:.3rem 0'>{esc(summary)}</summary>{inner}</details>"


def mark(i: str, x: float, y: float, tip: str = "", r: float = 5.2) -> str:
    """One list's mark. Filled circle: many voters. Open circle: one or two people (dashed: method not stated).
    Open square: computed from reference works. Filled square: counted performances."""
    col = KCOL[KIND[i]]
    t = f"<title>{esc(tip)}</title>" if tip else ""
    if i == "C1":
        return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{col}" stroke="var(--card)" stroke-width="1">{t}</circle>'
    if i == "C2":
        return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r - .6}" fill="var(--card)" stroke="{col}" stroke-width="1.8" stroke-dasharray="2.4 1.6">{t}</circle>'
    if KIND[i] == "editor":
        return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r - .6}" fill="var(--card)" stroke="{col}" stroke-width="1.8">{t}</circle>'
    s = r * 1.7
    if KIND[i] == "stat":
        return f'<rect x="{x - s / 2:.1f}" y="{y - s / 2:.1f}" width="{s:.1f}" height="{s:.1f}" fill="var(--card)" stroke="{col}" stroke-width="1.8">{t}</rect>'
    return f'<rect x="{x - s / 2:.1f}" y="{y - s / 2:.1f}" width="{s:.1f}" height="{s:.1f}" fill="{col}" stroke="var(--card)" stroke-width="1">{t}</rect>'


def legend(k: bool) -> str:
    def sw(i):
        return f'<svg class="mk" width="14" height="14" viewBox="0 0 14 14">{mark(i, 7, 7)}</svg>'
    items = [(sw("C1"), "작곡가 174명의 투표" if k else "vote of 174 composers"),
             (sw("C2"), "같은 잡지의 2025년 기사(세는 법 미기재)" if k else "the same magazine's 2025 article (method not stated)"),
             (sw("E1"), "한두 사람이 매긴 목록 셋" if k else "three lists ranked by one or two people"),
             (sw("R1"), "참고 자료로 계산한 순위" if k else "a ranking computed from reference works"),
             (sw("P1"), "공연 기록에서 센 순위 셋(뉴욕 필 · 카네기홀 · 국내 네 악단)" if k else "three rankings counted from performance records (NY Phil, Carnegie Hall, four Korean orchestras)")]
    return "<div class='lg'>" + "".join(f"<span>{a}{esc(b)}</span>" for a, b in items) + "</div>"


def svg_dots(F: pd.DataFrame, order, names: dict, k: bool) -> str:
    """Rows: featured composers (alphabetical). x: the place in each list, 1 to 50, and one more column for places below 50.
    A composer who is not in a list has no mark for it."""
    left, px, rh, top = 132, 14.0, ROW_H, 70
    xb = left + 49 * px + 44                      # the 'below 50' column
    H = top + rh * len(order) + 34
    xr = lambda r: left + (r - 1) * px  # noqa: E731
    o = [f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc("작곡가별 목록 순위" if k else "Places of each composer in each list")}">']
    o.append(f'<text x="{left - 8}" y="18" {TTL}>{esc("작곡가마다, 아홉 목록에서의 자리" if k else "Each composer’s place in the nine lists")}</text>')
    o.append(f'<text x="{left - 8}" y="38" font-size="11.5">{esc("가로: 그 목록에서의 순위(왼쪽이 1위) · 세로: 작곡가 · 표시 하나: 목록 하나" if k else "Across: place in the list (first place at left) · Down: composer · One mark: one list")}</text>')
    for t in (1, 5, 10, 20, 30, 40, 50):
        o.append(f'<line class="grid" x1="{xr(t):.1f}" y1="{top - 6}" x2="{xr(t):.1f}" y2="{H - 30}"/>')
        for yy in (top - 10, H - 14):
            o.append(f'<text x="{xr(t):.1f}" y="{yy}" text-anchor="middle" font-size="11">{t}</text>')
    for yy in (top - 10, H - 14):
        o.append(f'<text x="{xb:.1f}" y="{yy}" text-anchor="middle" font-size="11">{esc("50위 밖" if k else "beyond 50")}</text>')
    o.append(f'<line class="ax" x1="{xb - 30:.1f}" y1="{top - 6}" x2="{xb - 30:.1f}" y2="{H - 30}" stroke-dasharray="3 3"/>')
    o.append(f'<text x="{xr(25):.1f}" y="{H - 1}" text-anchor="middle" font-size="11.5">{esc("목록 안에서의 순위" if k else "Place in the list")}</text>')
    G = {c: g for c, g in F.groupby("composer")}
    for n in range(0, len(order), 2):             # stripes stay where they are; the rows move over them
        o.append(f'<rect x="0" y="{top + rh * n:.1f}" width="{W}" height="{rh}" fill="var(--bg2)" opacity=".55"/>')
    y = top + rh / 2
    for n, c in enumerate(order):
        o.append(f'<g class="rw" data-n="{n}" style="transform:translateY({rh * n}px)">')
        o.append(f'<text x="{left - 14}" y="{y + 4:.1f}" text-anchor="end" font-size="12.5" style="fill:var(--fg)">{esc(names[c])}</text>')
        pts = {}
        for _, r in G[c].iterrows():
            if r["status"] != "ranked":
                continue
            rk = float(r["rank"])
            x = xr(rk) if rk <= 50 else xb
            lane = LANE[KIND[r["list_id"]]]
            pts.setdefault((round(x, 1), lane), []).append((r["list_id"], rk))
        for (x, lane), ms in sorted(pts.items()):
            for j, (i, rk) in enumerate(sorted(ms, key=lambda m: IDS.index(m[0]))):
                dx = (j - (len(ms) - 1) / 2) * 6.5
                tip = f"{names[c]} · {SHORT[i][0 if k else 1]} · {'%g' % rk}{'위' if k else ''}" if k else f"{names[c]} · {SHORT[i][1]} · place {'%g' % rk}"
                o.append(f'<g class="m" data-l="{i}">{mark(i, x + dx, y + lane, tip)}</g>')
        o.append("</g>")
    o.append("</svg>")
    return "<figure id='rk-fig'><div class='figscroll'>" + "".join(o) + "</div></figure>"


ROW_H = 40   # height of one row of the chart; the script that reorders the rows uses the same number


def sort_orders(F: pd.DataFrame, order) -> tuple:
    """Row order for each list: by place in that list. Equal places, and composers for whom the page has no place
    in the list, keep the alphabetical order; the latter go to the bottom. Returns ({list: [row numbers]}, {list: rows without a place},
    {list: the statuses of those rows}); the last says which of the table's two wordings for "no place" the list actually has."""
    G = {c: g.set_index("list_id") for c, g in F.groupby("composer")}
    out, none, kinds = {"": list(range(len(order)))}, {}, {}
    for i in IDS:
        def key(t):
            n, c = t
            r = G[c].loc[i]
            return (0, float(r["rank"]), n) if r["status"] == "ranked" else (1, 0.0, n)
        out[i] = [n for n, _ in sorted(enumerate(order), key=key)]
        st = [G[c].loc[i]["status"] for c in order]
        none[i] = sum(1 for x in st if x != "ranked")
        kinds[i] = {x for x in st if x != "ranked"}
    return out, none, kinds


def sort_notes(none: dict, kinds: dict, k: bool) -> dict:
    L = 0 if k else 1
    out = {"": "지금 줄 순서: 가나다순." if k else "Rows are now in alphabetical order by surname."}
    for i in IDS:
        n = none[i]
        # the words the table has in this list's column for a row without a place (cell() writes the same two)
        w = [x for st, x in (("not_in_list", "「없음」" if k else "“absent”"), ("below_published", "「10위 밖」" if k else "“not in the 10”")) if st in kinds[i]]
        assert len(w) == len(kinds[i]), kinds[i]
        w = (" 이나 " if k else " or ").join(w)
        if k:
            t = f"지금 줄 순서: 「{SHORT[i][L]}」에서의 순위(1위가 맨 위). 순위가 같으면 가나다순이다."
            if n:
                t += (f" 이 면이 이 목록에서 순위를 적지 못한 {n}명(표의 {w})은 맨 아래에 가나다순으로 두었다." if n > 1 else
                      f" 이 면이 이 목록에서 순위를 적지 못한 한 명(표의 {w})은 맨 아래에 두었다.")
            t += " 그림에서는 이 목록의 표시만 진하게 보인다."
        else:
            t = f"Rows are now in the order of “{SHORT[i][L]}” (first place at the top). Equal places stay in alphabetical order."
            if n:
                t += (f" The {n} composers for whom this page has no place in that list ({w} in the table) are at the bottom, in alphabetical order." if n > 1 else
                      f" The one composer for whom this page has no place in that list ({w} in the table) is at the bottom.")
            t += " In the chart only this list’s marks are drawn at full strength."
        out[i] = t
    return out


def sort_control(notes: dict, k: bool, n: int) -> str:
    """The menu that picks the row order. Hidden until the script is running, so that a page without scripts shows no dead control
    (.rksort[hidden] in the style sheet keeps it so; the sentence about the menu under the chart, span.rkjs, is hidden the same way)."""
    L = 0 if k else 1
    groups = [("comp", ("C1", "C2")), ("editor", ("E1", "E2", "E3")), ("stat", ("R1",)), ("perf", ("P1", "P2", "P3"))]
    opts = f"<option value=''>{'가나다순' if k else 'Alphabetical'}</option>" + "".join(
        f"<optgroup label='{esc(KNAME[g][L])}'>" + "".join(f"<option value='{i}'>{esc(SHORT[i][L])}</option>" for i in ids) + "</optgroup>" for g, ids in groups)
    return (f"<div class='rksort' hidden><label for='rksel{n}'>{'줄 순서' if k else 'Row order'}</label><select id='rksel{n}' class='rksel'>{opts}</select>"
            f"<span>{'목록 하나를 고르면 그 목록의 순위 순으로 줄을 다시 놓는다.' if k else 'Pick a list to put the rows in the order of that list.'}</span></div>"
            f"<p class='rknote' aria-live='polite'>{esc(notes[''])}</p>")


SORT_JS = """(function(){var e=document.getElementById('rk-sort-data');if(!e)return;var D=JSON.parse(e.textContent),
svg=document.querySelector('#rk-fig svg'),tab=document.querySelector('#rk-tab table');if(!svg||!tab)return;var tb=tab.tBodies[0],rows={},trs={},
sels=document.querySelectorAll('select.rksel');
svg.querySelectorAll('g.rw').forEach(function(g){rows[g.getAttribute('data-n')]=g});
Array.prototype.forEach.call(tb.rows,function(r){trs[r.getAttribute('data-n')]=r});
function ap(k){var o=D.order[k]||D.order[''];
o.forEach(function(n,p){rows[n].style.transform='translateY('+(p*D.rh)+'px)';tb.appendChild(trs[n])});
svg.querySelectorAll('g.m').forEach(function(m){m.style.opacity=(!k||m.getAttribute('data-l')===k)?'':'.26'});
if(k)tab.setAttribute('data-s',k);else tab.removeAttribute('data-s');
document.querySelectorAll('.rknote').forEach(function(x){x.textContent=D.note[k]});
sels.forEach(function(s){s.value=k})}
sels.forEach(function(s){s.addEventListener('change',function(){ap(s.value)})});
document.querySelectorAll('.rksort,.rkjs').forEach(function(x){x.hidden=false})})();"""


def cell(r, k: bool) -> str:
    if r["status"] == "ranked":
        return "%g" % float(r["rank"])
    if r["status"] == "below_published":
        return f"<span class='na'>{'10위 밖' if k else 'not in the 10'}</span>"
    return f"<span class='na'>{'없음' if k else 'absent'}</span>"


def big_table(F: pd.DataFrame, order, names: dict, S: dict, k: bool) -> str:
    L = 0 if k else 1
    groups = [("comp", 2), ("editor", 3), ("stat", 1), ("perf", 3)]
    h1 = "<th></th>" + "".join(f"<th class='grp' colspan='{n}' style='color:{KCOL[g]}'>{esc(KNAME[g][L])}</th>" for g, n in groups)
    h2 = f"<th>{'작곡가' if k else 'Composer'}</th>" + "".join(
        f"<th class='num'>{esc(SHORT[i][L])}<br><small style='font-weight:400;color:var(--fg3)'>{('%s위까지' % S['list_len'][i]) if k else ('to place %s' % S['list_len'][i])}</small></th>"
        if KIND[i] != "perf" else f"<th class='num'>{esc(SHORT[i][L])}<br><small style='font-weight:400;color:var(--fg3)'>{esc(PLEN[i][L] % format(S['list_len'][i], ','))}</small></th>" for i in IDS)
    G = {c: g.set_index("list_id") for c, g in F.groupby("composer")}
    body = "".join(f"<tr data-n='{n}'><th>" + esc(names[c]) + "</th>" + "".join(f"<td class='num'>{cell(G[c].loc[i], k)}</td>" for i in IDS) + "</tr>" for n, c in enumerate(order))
    return f"<div class='wrap rk' id='rk-tab'><table><thead><tr>{h1}</tr><tr>{h2}</tr></thead><tbody>{body}</tbody></table></div>"


def render(lang: str, name) -> str:
    k = lang == "ko"
    L = 0 if k else 1
    d = load()
    F, P, O, K, S = d["F"], d["P"], d["O"], d["K"], d["S"]
    nm = lambda c: cname(c, lang, name)  # noqa: E731
    featured = sorted(F.composer.unique(), key=lambda c: KO_SORT.get(c, cname(c, lang, name)) if k else c)
    names = {c: nm(c) for c in set(F.composer) | set(P.composer)}
    rank = {(r.composer, r.list_id): (float(r["rank"]) if r["status"] == "ranked" else None) for _, r in F.iterrows()}
    rk = lambda c, i: "%g" % rank[(c, i)]  # noqa: E731
    ro = lambda c, i: ordinal(rank[(c, i)])  # noqa: E731
    ov = lambda a, b, kk=10: O[(O.list_a == a) & (O.list_b == b) & (O.k == kk)].iloc[0]  # noqa: E731
    sn = lambda c: short(c, lang, name)  # noqa: E731
    nl = lambda cs: listing([sn(c) for c in cs], k)  # noqa: E731
    snames = {c: sn(c) for c in set(F.composer)}
    BACH, LIG, HAN, CHO, MON = "Bach, Johann Sebastian", "Ligeti, György [Gyorgy]", "Handel, George Frideric", "Chopin, Frédéric", "Monteverdi, Claudio"
    for c in (BACH, LIG, HAN, CHO, MON):
        assert c in featured, c
    every, c1p1 = S["in_every_top10"], S["c1_in_p1_top10_names"]
    cc = ov("C1", "C2")
    b = []
    b.append(f"<div class='hero'><h1>{esc(T[lang]['title'])}</h1><p class='lead'>{esc(T[lang]['lead'])}</p></div>")
    if k:
        b.append(glance(True, "작곡가에 순위를 매긴 목록 아홉 개를, 누가 어떻게 만들었는지와 함께 나란히 놓은 면이다. 합쳐서 새 순위를 만들지 않는다.",
                        f"아홉 목록 모두에서 10위 안에 든 사람은 {nl(every)} {len(every)}명이다. 작곡가 174명이 뽑은 열 명 가운데 뉴욕 필하모닉이 가장 많이 연주한 열 명에도 드는 사람은 {len(c1p1)}명이고, 그 설문 6위인 리게티는 뉴욕 필 연주 횟수로 {rk(LIG, 'P1')}위다.",
                        "순위는 그 목록 안에서의 자리일 뿐이다. 목록마다 묻는 것과 세는 것이 달라서 같은 3위라도 뜻이 같지 않다. 이 사이트가 센 세 목록도 공연 기록에서 얻은 수치를 견준 것이고 작곡가에 대한 평가가 아니다."))
    else:
        b.append(glance(False, "Nine lists that rank composers, set side by side with who made each and how. No new ranking is made out of them.",
                        f"{nl(every)} are the {len(every)} composers in the first ten of all nine lists. Of the ten chosen by 174 composers, {len(c1p1)} are also among the ten the New York Philharmonic has played most, and Ligeti, sixth in that poll, is {ro(LIG, 'P1')} by New York Philharmonic performances.",
                        "A place is a place within one list. The lists ask and count different things, so third place does not mean the same thing in each. The three rankings counted on this site compare figures taken from performance records and are not judgments of composers."))

    # ── 1. the lists
    b.append(f"<h2 id='rk-lists'>{'1. 목록 아홉 개: 누가, 어떻게' if k else '1. The nine lists: who made them, and how'}</h2>")
    b.append("<p>" + ("목록은 만든 방식에 따라 네 가지로 나뉜다. 여러 작곡가의 표를 센 것, 한두 사람이 판단해 매긴 것, 사전 항목의 길이나 도서관 소장 수 같은 참고 자료의 수치로 계산한 것, 공연 기록에서 센 것이다. 앞의 세 가지에 드는 여섯 목록은 남이 만든 것이고, 마지막 세 목록은 이 사이트가 공개 공연 기록에서 직접 센 것이다(뉴욕 필과 카네기홀은 연주 횟수, 국내 네 악단은 작품 비중)." if k else
                      "The lists fall into four kinds by how they were made: a count of votes by many composers, a ranking by one or two people, a figure computed from numbers in reference sources, such as the length of dictionary entries and library holdings, and a count from performance records. The six lists of the first three kinds are other people’s; the last three were counted on this site from public performance records (performances at the New York Philharmonic and Carnegie Hall, share of works at the four Korean orchestras).") + "</p>")
    a = lambda i, t: f"<a href='{URL[i]}'>{esc(t)}</a>"  # noqa: E731
    if k:
        rows = [
            (a("C1", "BBC Music Magazine 설문"), "당시 살아 있던 작곡가 174명", "독창성 · 영향 · 솜씨 · 듣는 즐거움 네 기준으로 한 사람이 다섯 명씩 적었고 잡지가 표를 세었다", "2019", "인쇄본 50위, 누리집 10위. 여기에는 10위까지"),
            (a("C2", "같은 잡지의 누리집 기사"), "「오늘의 작곡가들에게 물었다」고만 적혀 있다", "인원 · 조사 시기 · 세는 법이 면에 없다. 2019년 설문과 같은 조사인지 확인하지 못했다", "2025 (게시)", "31위"),
            (a("E1", "DigitalDreamDoor 「100 Greatest Classical Composers」"), "사이트 편집자 두 사람", "편집자의 판단. 기준으로 혁신 · 영향 · 미적 중요성 · 역사적 의의를 들었다", "2017 (마지막 갱신)", "100위"),
            (a("E2", "Charles H. Smith, Classical Music Navigator — 조정한 순위 (아래에서 「스미스 조정판」)"), "한 사람(찰스 H. 스미스)", "아래 통계 순위를 본인 판단으로 다시 배열", "판 2", "222위"),
            ("앤서니 토마시니가 뉴욕 타임스 연재 끝에 고른 열 명", "평론가 한 사람", f"2주 연재 뒤 본인이 열 명을 정했다. 원 기사를 열지 못해, 이 목록을 옮긴 글 두 편(<a href='{REPRINT[0]}'>Flavorwire</a>, <a href='{REPRINT[1]}'>The Volokh Conspiracy</a>)이 일치하는 것으로 확인했다", "2011", "10위"),
            (a("R1", "Charles H. Smith — 통계 순위 (아래에서 「스미스 통계판」)") + f" · <a href='{SMITH_METHOD}'>방법 설명</a>", "같은 사람이 짠 계산", "음반 목록과 음악 사전의 항목 길이, 도서관 소장 수, 녹음 수 등 변수 11개를 각각 순위로 바꿔 기하평균(값을 모두 곱한 뒤 그 개수만큼 거듭제곱근을 구한 평균)을 내고, 튀는 값과 나라별 치우침을 조금 보정했다. 500명 가운데 열 명은 계산 결과 대신 이전 판에 있던 이름을 남긴 것이다", "판 2", "500위"),
            ("<a href='orchestras.html'>뉴욕 필하모닉</a>", "이 사이트가 셈", "한 프로그램 안에서 아카이브가 같은 작품 번호로 적은 항목은 한 번으로 치고 그 프로그램의 연주회 수만큼 센 횟수", "1842–43~2026–27 시즌", f"{S['list_len']['P1']:,}명"),
            ("<a href='carnegie.html'>카네기홀</a>", "이 사이트가 셈", "공연 기록에 오른 작품 연주 수(관현악 · 독주회 · 실내악 등 모두)", "1891~2026", f"작곡가 기록 {S['list_len']['P2']:,}건"),
            ("<a href='orchestras.html'>국내 네 악단</a>", "이 사이트가 셈", "서울 · 수원 · 부천 · 부산 시향 정기 연주회에 오른 작품 가운데 그 작곡가의 작품이 차지한 비중을 악단마다 내어 평균한 값(횟수가 아니라 비중의 순서)", "2009~2021", f"{S['list_len']['P3']}명"),
        ]
        b.append(table(("목록", "누가 만들었나", "어떻게", "때", "길이"), rows, num_from=9, cls="rkl"))
        b.append("<p class='src'>남이 만든 목록의 순위는 각 발행처의 것이다. 이 면은 누가 언제 뽑았는지를 밝혀 옮기며, 목록마다 옮긴 범위가 다르다(8절). 더 긴 목록은 위 링크의 원문에 있다. 다만 작곡가 설문은 잡지 2019년 12월호에 50명이 실렸고 링크한 누리집 기사에는 10위까지만 있다. 스미스의 두 순위는 같은 PDF에 있다(통계 순위 1~10쪽, 조정한 순위 10~14쪽). 한 사람의 같은 작업에서 나왔으므로 서로 독립된 목록 둘로 세지 않는다. 스미스는 자신의 목록이 미국에서 음악을 듣는 사람의 관점에서 나온 것이라고 적었다. 카네기홀 기록은 작곡가마다 기록 번호가 있고, 번호가 다르면 이름이 같아도 따로 세었다.</p>")
    else:
        rows = [
            (a("C1", "BBC Music Magazine poll"), "174 living composers", "Each named five composers by four criteria (originality, impact, craftsmanship, enjoyability); the magazine counted the votes", "2019", "50 places in print, 10 on the website; 10 here"),
            (a("C2", "An article on the same magazine’s website"), "Says only that “today’s composers” were asked", "The page gives no number of voters, poll date or method. Whether it is the 2019 poll again could not be confirmed", "2025 (posted)", "31"),
            (a("E1", "DigitalDreamDoor, “100 Greatest Classical Composers”"), "Two site editors", "The editors’ judgment; the stated criteria are innovation, influence, aesthetic importance and historical significance", "2017 (last update)", "100"),
            (a("E2", "Charles H. Smith, Classical Music Navigator: adjusted ranking (“Smith, adjusted” below)"), "One person", "The statistical ranking below, rearranged by his own judgment", "2nd edition", "222"),
            ("The ten chosen by Anthony Tommasini at the end of a New York Times series", "One critic", f"He chose ten after a two-week series. The article itself could not be opened; the places are taken from two articles that quote the list and agree (<a href='{REPRINT[0]}'>Flavorwire</a>, <a href='{REPRINT[1]}'>The Volokh Conspiracy</a>)", "2011", "10"),
            (a("R1", "Charles H. Smith: statistical ranking (“Smith, statistical” below)") + f" · <a href='{SMITH_METHOD}'>method</a>", "The same person’s computation", "Eleven variables, such as entry length in record catalogs and music dictionaries, library holdings and numbers of recordings, each turned into ranks; the geometric mean of the ranks (the n-th root of their product), with small adjustments for outliers and national leanings. Ten of the 500 are names kept from the earlier edition in place of the computed ones", "2nd edition", "500"),
            ("<a href='orchestras.html'>New York Philharmonic</a>", "Counted on this site", "Items the archive lists under one work ID counted once per program, times the number of concerts of that program", "seasons 1842–43 to 2026–27", f"{S['list_len']['P1']:,} composers"),
            ("<a href='carnegie.html'>Carnegie Hall</a>", "Counted on this site", "Work performances in the hall’s records (orchestral, recital, chamber and others together)", "1891–2026", f"{S['list_len']['P2']:,} composer records"),
            ("<a href='orchestras.html'>Four Korean orchestras</a>", "Counted on this site", "Each composer’s share of the works played in the subscription concerts of the Seoul, Suwon, Bucheon and Busan orchestras, averaged over the four (an order of shares, not of counts)", "2009–2021", f"{S['list_len']['P3']} composers"),
        ]
        b.append(table(("List", "Who made it", "How", "When", "Length"), rows, num_from=9, cls="rkl"))
        b.append("<p class='src'>The places in other people’s lists belong to their publishers. This page copies them saying who chose and when. Section 8 shows up to 30 places from each list, or fewer where the list at the link is shorter. The longer lists are at the links above, except that the composers’ poll was printed with 50 names in the magazine’s December 2019 issue and the linked web article gives ten. Smith’s two rankings are in one PDF (statistical ranking on pages 1–10, adjusted ranking on pages 10–14); they come from one person’s single project and are not counted as two independent lists. Smith writes that his lists reflect an American listening perspective. Carnegie Hall’s records give each composer a record number, and records with different numbers were counted apart even when the names are the same.</p>")

    # ── 2. side by side
    b.append(f"<h2 id='rk-side'>{'2. 나란히 놓으면' if k else '2. Side by side'}</h2>")
    b.append("<p>" + (f"아홉 목록 가운데 어느 하나에서라도 10위 안에 든 작곡가는 {len(featured)}명이다. 이 {len(featured)}명이 목록마다 몇 위인지를 한 줄에 놓았다." if k else
                      f"{len(featured)} composers are in the first ten of at least one of the nine lists. Each row shows where one of them stands in every list.") + "</p>")
    orders, none, kinds = sort_orders(F, featured)
    notes = sort_notes(none, kinds, k)
    b.append(sort_control(notes, k, 1))
    b.append(legend(k))
    b.append(svg_dots(F, featured, snames, k))
    if k:
        b.append(f"<p><b>보이는 것.</b> 표시가 왼쪽에 모여 있는 줄은 그 작곡가가 표시된 목록마다 앞자리라는 뜻이다(아홉 목록 모두에서 10위 안인 사람은 {nl(every)}다). 표시가 좌우로 흩어진 줄은 목록에 따라 자리가 크게 달라지는 작곡가다. "
                 f"바흐는 작곡가 설문과 한두 사람이 매긴 목록에서 1~3위인데 공연 기록으로는 뉴욕 필 {rk(BACH, 'P1')}위, 카네기홀 {rk(BACH, 'P2')}위, 국내 네 악단 {rk(BACH, 'P3')}위다. "
                 f"쇼팽은 카네기홀에서 {rk(CHO, 'P2')}위이고 뉴욕 필에서는 {rk(CHO, 'P1')}위다. 카네기홀 기록에는 독주회가 들어 있고 뉴욕 필은 관현악단이다. "
                 f"리게티는 작곡가 설문에서 6위이고 뉴욕 필 연주 횟수로는 {rk(LIG, 'P1')}위다.</p>")
        b.append(f"<p><b>읽는 법.</b> 가로는 그 목록 안에서의 순위이고 왼쪽 끝이 1위다. 표시 하나가 목록 하나이며, 색은 목록의 종류를 나타낸다. 동그라미는 사람이 고른 목록이고 네모는 수를 세거나 계산한 목록이며, 속을 채웠는지와 점선인지는 그림 위 범례대로다. 예를 들어 헨델 줄에서 붉은 빈 동그라미 둘은 {rk(HAN, 'E1')}위와 {rk(HAN, 'E2')}위에 있고(한두 사람이 매긴 목록 셋 가운데 둘이고, 토마시니의 열 명에는 헨델이 없어 표시가 없다), 초록 네모 하나는 「50위 밖」 칸에 있다(국내 네 악단 {rk(HAN, 'P3')}위). 51위부터는 몇 위든 모두 오른쪽 끝 칸에 모아 그렸다. 같은 자리에 표시가 겹치면 좌우로 조금 벌려 그렸으므로 정확한 순위는 아래 표에서 본다.</p>")
        b.append("<p><b>조심할 것.</b> 줄의 순서는 여러 목록을 합친 순서가 아니다. 처음에는 가나다순이다.<span class='rkjs' hidden> 그림과 표 위의 「줄 순서」에서 목록 하나를 고르면 그 목록 하나의 순위 순으로 바뀐다.</span> 목록에 이름이 없거나(표의 「없음」) 공개된 10위 안에 없는(「10위 밖」) 경우에는 표시를 그리지 않았다. 그래서 표시가 적은 줄은 「낮다」가 아니라 「그 목록에서 순위를 적지 못했다」일 수 있다. 어느 쪽인지는 아래 표에 적었다.</p>")
    else:
        b.append(f"<p><b>What shows.</b> A row with its marks gathered at the left is a composer near the top of every list that has a mark there ({nl(every)} are in the first ten of all nine). A row with marks spread wide is a composer whose place changes a great deal from list to list. "
                 f"Bach is first to third in the composers’ poll and in the lists ranked by one or two people, but in the performance records he is {ro(BACH, 'P1')} at the New York Philharmonic, {ro(BACH, 'P2')} at Carnegie Hall and {ro(BACH, 'P3')} at the four Korean orchestras. "
                 f"Chopin is {ro(CHO, 'P2')} at Carnegie Hall and {ro(CHO, 'P1')} at the New York Philharmonic: the hall’s records include recitals, and the Philharmonic is an orchestra. "
                 f"Ligeti is sixth in the composers’ poll and {ro(LIG, 'P1')} by New York Philharmonic performances.</p>")
        b.append(f"<p><b>How to read it.</b> Across is the place within a list, with first place at the left. One mark is one list; the color is the kind of list. A circle is a list chosen by people and a square is a count or a computation; whether a mark is filled or dotted follows the legend above the chart. In Handel’s row, for example, two open red circles stand at {rk(HAN, 'E1')} and {rk(HAN, 'E2')} (two of the three lists ranked by one or two people; Tommasini’s ten do not include Handel, so there is no third mark) and one green square is in the “beyond 50” column (place {rk(HAN, 'P3')} at the four Korean orchestras). Every place from 51 on, whatever it is, is drawn in that last column. Marks that fall on the same spot are drawn slightly apart, so the exact places are in the table below.</p>")
        b.append("<p><b>Watch for.</b> The order of the rows is never a total across lists. Rows start in alphabetical order.<span class='rkjs' hidden> Picking a list under “Row order” above the chart or the table puts them in the order of that one list.</span> Where a composer is not in a list (“absent” in the table) or not in its published ten (“not in the 10”), no mark is drawn. A row with few marks may therefore mean “no place given for that list” and not “low.” The table below says which.</p>")
    b.append(sort_control(notes, k, 2))
    b.append(big_table(F, featured, names, S, k))
    b.append("<script type='application/json' id='rk-sort-data'>" + json.dumps({"order": orders, "note": notes, "rh": ROW_H}, ensure_ascii=False).replace("</", "<\\/") + "</script>")
    b.append(f"<script>{SORT_JS}</script>")
    b.append("<p class='src'>" + ("「없음」은 그 목록의 끝(머리글에 적은 길이)까지 이름이 없다는 뜻이다. 「10위 밖」은 누리집에 공개된 10위 안에 없다는 뜻이고, 인쇄본의 11~50위에 있는지는 확인하지 못했다. 소수점이 붙은 순위는 카네기홀과 국내 네 악단에서 값이 같은 작곡가가 둘 이상일 때 그 자리들의 평균을 준 것이다. 뉴욕 필 순위는 값이 같으면 모두 그 가운데 가장 앞 자리로 적는다(연주 횟수가 같은 두 사람이 함께 94위인 식이다)." if k else
                                  "“Absent” means the name is not in the list down to its last place (the length under each heading). “Not in the 10” means the name is not among the ten places published on the website; whether it is among places 11 to 50 in print could not be checked. A place with a decimal is a tie at Carnegie Hall or the four Korean orchestras, given the mean of the tied places. At the New York Philharmonic tied composers all get the first of the tied places (two composers with the same count are both 94th).") + "</p>")

    # ── 3. within one kind
    b.append(f"<h2 id='rk-within'>{'3. 같은 종류끼리는 얼마나 겹치나' if k else '3. How far do lists of one kind overlap?'}</h2>")
    b.append("<p>" + ("같은 종류의 목록 둘을 골라 각각의 상위 열 명을 견주었다. 「둘 다에 있는 사람」은 이름이 겹치는 정도를, 「앞뒤가 뒤집힌 쌍」은 겹친 사람들끼리의 순서가 얼마나 다른지를 보여 준다. 겹친 사람이 7명이면 둘씩 짝지을 수 있는 쌍은 21개이고, 그 가운데 두 목록에서 앞뒤가 반대인 쌍을 센다." if k else
                      "Two lists of the same kind are compared by their first ten names. “In both” shows how far the names overlap; “pairs in opposite order” shows how far the order differs among the shared names. Seven shared names make 21 pairs, and the count is of pairs that stand one way in one list and the other way in the other.") + "</p>")
    rows = []
    for x, y in (("C1", "C2"), ("E1", "E2"), ("E1", "E3"), ("E2", "E3"), ("P1", "P2"), ("P1", "P3"), ("P2", "P3")):
        o = ov(x, y)
        rows.append((f"<span style='color:{KCOL[KIND[x]]}'>●</span> {esc(SHORT[x][L])} / {esc(SHORT[y][L])}", int(o.both), (f"{int(o.only_a)}명씩" if k else f"{int(o.only_a)} each") if int(o.only_a) == int(o.only_b) else f"{int(o.only_a)} / {int(o.only_b)}",
                     f"{int(o.inverted)} / {int(o.pairs)}"))
    b.append(table(("두 목록", "둘 다에 있는 사람 (열 명 가운데)", "한쪽에만 있는 사람", "앞뒤가 뒤집힌 쌍 / 견줄 수 있는 쌍") if k else
                   ("Two lists", "In both (of ten)", "In one only", "Pairs in opposite order / comparable pairs"), rows))
    inv = [tuple(p.split(" ~ ")) for p in cc.inverted_names.split(" | ") if p]
    p23 = ov("P2", "P3")
    PERF_PAIRS = (("P1", "P2"), ("P1", "P3"), ("P2", "P3"))
    pb = [int(ov(x, y).both) for x, y in PERF_PAIRS]
    ob = [int(ov(x, y).both) for x, y in (("C1", "C2"), ("E1", "E2"), ("E1", "E3"), ("E2", "E3"))]
    assert min(pb) == int(p23.both) and min(pb) < min(ob) and max(pb) <= max(ob), "section 3: the sentence on how far the performance lists overlap needs rewriting"
    assert rank[(LIG, "P1")] == 94, "the tie example under the big table (two composers both 94th) needs rewriting"
    rng = lambda v: str(min(v)) if min(v) == max(v) else f"{min(v)}~{max(v)}" if k else f"{min(v)} to {max(v)}"  # noqa: E731
    if k:
        b.append(f"<p><b>보이는 것.</b> 작곡가 설문과 같은 잡지의 2025년 기사는 열 명 가운데 {int(cc.both)}명이 같고, 순서가 뒤집힌 쌍은 {int(cc.pairs)}쌍 가운데 {int(cc.inverted)}쌍이다({listing([sn(x) + '–' + sn(y) for x, y in inv], True)}). "
                 f"2019년 설문의 열 명에만 있는 세 사람은 {nl(cc.only_a_names.split(' | '))}, 2025년 기사의 열 명에만 있는 세 사람은 {nl(cc.only_b_names.split(' | '))}다. "
                 f"공연 기록 목록끼리는 열 명 가운데 {rng(pb)}명이 같고, 앞의 네 비교에서는 {rng(ob)}명이 같다. 가장 적게 겹치는 것은 카네기홀과 국내 네 악단으로 {int(p23.both)}명이다. 세 공연 기록 목록 모두에서 10위 안인 사람은 {nl(S['perf_top10_all_three'])}다.</p>")
        b.append("<p><b>조심할 것.</b> 같은 종류의 목록이 둘이나 셋뿐이고 참고 자료로 계산한 것은 하나여서, 평균이나 「합의된 순위」를 내지 않았다. 목록 하나가 결과를 크게 좌우할 수 있는 크기다. 작곡가 설문과 같은 잡지의 2025년 기사는 서로 다른 두 조사가 아닐 수 있다. 공연 기록 셋은 세는 대상이 다르다(뉴욕 필 아카이브, 독주회까지 여는 공연장 하나, 국내 악단 넷). 스미스의 조정판과 통계판은 한 사람의 같은 작업이라 서로 견주지 않았다.</p>")
    else:
        b.append(f"<p><b>What shows.</b> The composers’ poll and the same magazine’s 2025 article share {int(cc.both)} of ten names, and {int(cc.inverted)} of {int(cc.pairs)} pairs stand in opposite order ({listing([sn(x) + '–' + sn(y) for x, y in inv], False)}). "
                 f"The three names only in the ten of the 2019 poll are {nl(cc.only_a_names.split(' | '))}; the three only in the ten of the 2025 article are {nl(cc.only_b_names.split(' | '))}. "
                 f"The rankings from performance records share {rng(pb)} of ten names with each other, against {rng(ob)} in the four comparisons above; Carnegie Hall and the four Korean orchestras share the fewest, {int(p23.both)}. {nl(S['perf_top10_all_three'])} are in the first ten of all three rankings from performance records.</p>")
        b.append("<p><b>Watch for.</b> With only two or three lists of a kind, and one computed from reference works, no average or “agreed ranking” is given: a single list could weigh heavily on the result. The composers’ poll and the same magazine’s 2025 article may not be two separate surveys. The three rankings from performance records count different things (the New York Philharmonic’s archive, one hall that also holds recitals, four Korean orchestras). Smith’s adjusted and statistical rankings come from one person’s single project and are not compared with each other.</p>")

    # ── 4. listener polls of works
    b.append(f"<h2 id='rk-works'>{'4. 청중은 작품에 투표했다: 가장 높은 곡과 가장 많이 오른 작곡가' if k else '4. Listeners voted for works: the top piece and the composer with most entries'}</h2>")
    b.append("<p>" + ("방송사의 청취자 투표 가운데에는 작곡가가 아니라 좋아하는 곡을 묻는 것이 있다. 그 결과에서 작곡가를 읽는 방법은 적어도 둘이다. 1위 곡을 쓴 사람을 볼 수도 있고, 순위표에 가장 많이 오른 사람을 볼 수도 있다." if k else
                      "Some broadcasters’ listener polls ask for favorite pieces, not composers. There are at least two ways to read composers out of such a chart: who wrote the piece in first place, and who has the most entries in the chart.") + "</p>")
    rows = []
    differ = []
    for y, votes, first, most, url, by, tops in CFM:
        differ.append(by not in tops)
        rows.append((f"<a href='{url}'>{'영국 Classic FM Hall of Fame' if k else 'Classic FM Hall of Fame (UK)'}</a>", y, votes[L], first[L], most[L], "방송사 발표" if k else "the broadcaster"))
    for y in ("2015", "2021"):
        g = K[K.year.astype(str) == y].copy()
        g["works_listed"] = g.works_listed.astype(int)
        g = g.sort_values(["works_listed"], ascending=False)
        t = g.iloc[0]
        cn = t.composer if k else KBS_EN.get(t.composer, t.composer)
        tops = set(g[g.works_listed == t.works_listed].composer)
        differ.append(KBS_FIRST_BY[y] not in tops)
        src = f"<a href='{KBS_URL if y == '2015' else KBS21_URL}'>{('KBS 클래식 FM ' + KBS_NAME[y][0]) if k else KBS_NAME[y][1]}</a>"
        rows.append((src, y, KBS_VOTERS[y][L], KBS_FIRST[y][L], f"{cn} ({int(t.works_listed)}{'줄' if k else ' lines'})", "이 사이트가 순위표에서 셈" if k else "counted here from the chart"))
    b.append(table(("조사", "해", "참여(발표된 단위)", "1위 곡", "가장 많이 오른 작곡가", "작곡가별 수를 낸 곳") if k else ("Poll", "Year", "Votes or voters, as published", "Piece in first place", "Composer with most entries", "Who counted entries"), rows, num_from=9))
    k15 = K[K.year.astype(str) == "2015"].copy()
    k15["works_listed"] = k15.works_listed.astype(int)
    k15 = k15.sort_values("works_listed", ascending=False)
    rach = k15[k15.composer == "라흐마니노프"].iloc[0]
    top5 = [(r.composer if k else KBS_EN.get(r.composer, r.composer), int(r.works_listed)) for _, r in k15.head(5).iterrows()]
    kb = S["kbs"]["2015"]
    assert all(differ), "a poll where the composer of the top piece also has most entries: rewrite the first sentence of 'What shows'"
    nd = len(differ)
    k21 = S["kbs"]["2021"]
    blog = lambda y, t: f"<a href='{KBS_BLOG[y]}'>{t}</a>"  # noqa: E731
    if k:
        b.append(f"<p><b>보이는 것.</b> 표의 {nd}개 회차 모두에서 1위 곡의 작곡가와 순위표에 가장 많이 오른 작곡가가 다르다. 2015년 KBS 조사에서 1위 곡은 라흐마니노프의 피아노 협주곡 2번이었는데, 순위표 {kb['lines']}줄 가운데 라흐마니노프의 곡은 {int(rach.works_listed)}줄이고 "
                 f"{listing([f'{c} {n}줄' for c, n in top5], True)} 순으로 많았다. 같은 곡이 2024년과 2025년 영국 Classic FM 투표에서도 1위였고, 그 두 해에도 곡이 가장 많이 오른 작곡가는 모차르트였다.</p>")
        b.append(f"<p><b>조심할 것.</b> 오른 수는 순위표를 몇 위까지 싣느냐에 따라 달라지고, 곡이 많은 작곡가는 오를 기회도 많을 수 있다. Classic FM은 표 수를, KBS는 참여한 사람 수를 발표해서 두 방송사의 참여 규모를 그대로 견줄 수 없다. KBS 조사의 작곡가별 수는 방송사가 낸 것이 아니라 이 사이트가 순위표에서 이름을 센 줄 수다. 같은 곡이 순위표에 두 번 오른 경우도 두 줄로 세어서 곡 수와 다를 수 있다. "
                 f"순위표는 KBS의 조사 결과라고 밝힌 개인 블로그 글 두 편에서 읽었다({blog('2015', '2015년 표')}는 {kb['last_rank']}위까지 {kb['lines']}줄, {blog('2021', '2021년 표')}는 {k21['last_rank']}위까지 {k21['lines']}줄). 방송사 글과 대조할 수 있었던 것은 2015년의 앞 20줄뿐이다. 그 20줄은 작곡가와 순위가 같고, 12위 차이콥스키 피아노 협주곡만 방송사 글에는 2번, 블로그 글에는 1번으로 적혀 있다. 블로그 글에는 공동 20위가 한 줄(브람스 교향곡 4번) 더 있어 20위 안이 21줄이며, 이 면의 수는 블로그 글의 표로 세었다.</p>")
    else:
        b.append(f"<p><b>What shows.</b> In all {nd} polls in the table the composer of the top piece and the composer with most entries differ. In the 2015 KBS poll the top piece was Rachmaninoff’s Piano Concerto No. 2, yet Rachmaninoff has {int(rach.works_listed)} of the chart’s {kb['lines']} lines, "
                 f"against {listing([f'{n} for {c}' for c, n in top5], False)}. The same concerto was first in the British Classic FM vote in 2024 and 2025, and in both years Mozart had the most entries there.</p>")
        b.append(f"<p><b>Watch for.</b> The number of entries depends on how many places a chart prints, and a composer with many pieces may have more chances to appear. Classic FM publishes a number of votes and KBS a number of voters, so the size of the two polls cannot be compared as given. The KBS figures per composer are not the broadcaster’s: they are lines counted here from the names in the chart. A piece that appears in the chart twice was counted as two lines, so lines are not the same as pieces. "
                 f"The charts were read from two personal blog posts that present them as the results of the KBS polls ({blog('2015', 'the 2015 chart')}: {kb['lines']} lines down to place {kb['last_rank']}; {blog('2021', 'the 2021 chart')}: {k21['lines']} lines down to place {k21['last_rank']}). Only the first 20 lines of 2015 could be checked against a text by the broadcaster. Composers and places agree in those 20 lines; the Tchaikovsky piano concerto in 12th place is No. 2 in the broadcaster’s text and No. 1 in the blog post. The blog post has one more line tied for 20th (Brahms, Symphony No. 4), which makes 21 lines in the first 20 places, and the figures on this page follow the blog post.</p>")
    for y in ("2015", "2021"):
        g = K[K.year.astype(str) == y].copy()
        for col in ("works_listed", "works_top20", "best_rank"):
            g[col] = g[col].astype(int)
        g = g.sort_values(["works_listed", "best_rank"], ascending=[False, True])
        floor = int(g.works_listed.iloc[11])      # the twelfth composer's lines; everyone with as many is shown
        g = g[g.works_listed >= floor]
        assert all(c in KBS_EN for c in g.composer), [c for c in g.composer if c not in KBS_EN]
        rows = [((r.composer if k else KBS_EN[r.composer]), r.works_listed, r.works_top20, r.best_rank) for _, r in g.iterrows()]
        b.append(folded((f"KBS 클래식 FM {y}년 조사: {floor}줄 이상 오른 작곡가 {len(g)}명" if k else f"KBS Classic FM {y}: the {len(g)} composers with {floor} lines or more"),
                        table(("작곡가", "순위표에 오른 줄 수", "그 가운데 20위 안", "가장 높은 곡의 순위") if k else ("Composer", "Lines in the chart", "of which in the first 20", "Place of the highest piece"), rows)))

    # ── 5. listeners and concert-goers asked for composers (kept apart from the nine lists)
    b.append(f"<h2 id='rk-listeners'>{'5. 청취자와 관객에게 작곡가를 물으면' if k else '5. When listeners and concert-goers are asked for composers'}</h2>")
    LS, SL = d["L"], S["listeners"]
    WY = "https://americanorchestras.org/wp-content/uploads/2020/12/Audience_Growth.pdf"
    LMETA = {"L1": (("WRTI 2018", "WRTI, 2018"), ("청취자 투표, 인원 미기재", "listeners’ vote, number not given"), "https://www.wrti.org/wrti-spotlight/2018-01-28/wrti-90-1s-2018-essential-classical-composers-and-jazz-artists-countdown"),
             "L2": (("WRTI 2023", "WRTI, 2023"), ("청취자 투표, 인원 미기재", "listeners’ vote, number not given"), "https://www.wrti.org/wrti-spotlight/2023-02-07/wrtis-listener-choice-countdown-your-top-10-classical-composers-and-jazz-artists"),
             "L3": (("MPR 투표", "MPR poll"), ("연도 미기재, 표 수 공개", "year not given, votes published"), "https://minnesota.publicradio.org/radio/services/cms/features/ongoing/composers/"),
             "L4": (("관객 조사 2009: 핵심 관객", "Audience survey 2009: core audience"), ("1,202명(가중 전 표본), 셋 안에 든 비율", "1,202 respondents (unweighted), share naming in their three"), WY),
             "L5": (("같은 조사: 다시 오지 않은 관객", "Same survey: did not come back"), ("1,908명(가중 전 표본), 셋 안에 든 비율", "1,908 respondents (unweighted), share naming in their three"), WY)}
    assert list(SL["lists"]) == list(LMETA), "listener lists changed: rewrite section 5"
    assert rank[(HAN, "E3")] is None, "Handel is now in E3: rewrite the reading example of section 2"

    def lcell(r) -> str:
        v = (f"{int(r.votes):,}" + ("표" if k else " votes")) if r.votes else (f"{r.percent}%" if r.percent else "")
        return esc(sn(r.composer)) + (f" <span style='color:var(--fg2)'>{v}</span>" if v else "")

    cols = {i: [lcell(r) for r in LS[LS.list_id == i].itertuples()] for i in LMETA}
    nrow = max(len(v) for v in cols.values())
    lrows = [tuple([str(n + 1)] + [(cols[i][n] if n < len(cols[i]) else "") for i in LMETA]) for n in range(nrow)]
    lhead = tuple([("줄" if k else "Line")] + [f"<a href='{LMETA[i][2]}'>{esc(LMETA[i][0][L])}</a><br><span style='font-weight:400;color:var(--fg2)'>{esc(LMETA[i][1][L])}</span>" for i in LMETA])
    common = SL["in_every_top10"]
    outside = [c for c in common if not SL["nine_lists"][c]["in_a_top10"]]
    assert len(outside) == 1, "section 5: the sentence on the composer outside every first ten of the nine lists needs rewriting"
    oc = outside[0]
    orank = SL["nine_lists"][oc]["ranks"]
    assert SL["nine_lists"][oc]["best_list"] == "P3", "section 5: the best place is no longer at the four Korean orchestras"
    assert "C1" not in orank and "E3" not in orank and len(orank) == 7, "section 5: the places of the composer outside every first ten changed"
    oseq = sorted(orank, key=lambda i: orank[i])          # every place the composer has in the nine lists, best first
    assert oseq[0] == "P3"
    oname = {"C2": ("작곡가 설문을 낸 잡지의 2025년 기사", "the 2025 article of the magazine that ran the composers’ poll"), "E1": ("DigitalDreamDoor", "DigitalDreamDoor"), "E2": ("스미스 조정판", "Smith’s adjusted ranking"),
             "R1": ("스미스 통계판", "Smith’s statistical ranking"), "P1": ("뉴욕 필", "the New York Philharmonic"), "P2": ("카네기홀", "Carnegie Hall")}
    orest = [(f"{oname[i][0]} {'%g' % orank[i]}위" if k else f"{ordinal(orank[i])} {'at' if i in ('P1', 'P2') else 'in'} {oname[i][1]}") for i in oseq[1:]]
    mah = {r.list_id: r for r in LS[LS.composer == "Mahler, Gustav"].itertuples()}
    mrk = lambda i: "%g" % float(mah[i].rank)  # noqa: E731
    # lines of the audience survey that share one figure (a tie): said under the table, since the first column is a line number
    ties = {}
    for i in ("L4", "L5"):
        g = LS[LS.list_id == i].reset_index(drop=True)
        for v, idx in g.groupby("percent").groups.items():
            if len(idx) > 1:
                ties.setdefault(i, []).append((str(v), [int(x) + 1 for x in idx]))
    assert list(ties) == ["L5"] and len(ties["L5"]) == 2, "section 5: the note on tied lines needs rewriting"
    tl = sorted(ties["L5"], key=lambda t: t[1])
    KORD = {1: "첫째", 2: "둘째", 3: "셋째", 4: "넷째", 5: "다섯째", 6: "여섯째", 7: "일곱째", 8: "여덟째", 9: "아홉째", 10: "열째", 11: "열한째"}
    assert tl[1][1] == [10, 11], "section 5: the last column no longer ends on a tie for tenth place"
    if k:
        b.append("<p>작곡가를 직접 고르게 한 조사도 있다. 아래 표는 그런 조사 넷에서 나온 다섯 칸의 앞 열 자리를 원문에서 읽어 나란히 놓은 것이다. 고전 음악과 재즈를 트는 미국의 라디오 방송국 WRTI가 2018년과 2023년에 청취자 투표로 발표한 열 명, 미네소타 공영 라디오(MPR)의 「가장 인기 있는 작곡가」 투표의 열 명, 그리고 경영 컨설팅 회사 Oliver Wyman이 미국 오케스트라 아홉 곳의 관객을 조사한 2009년 자료의 두 집단이다. 관객 조사의 값은 좋아하는 작곡가 셋 안에 그 이름을 든 응답자의 비율이다. 이 조사는 거의 모두 정기 회원이고 여러 해 동안 해마다 여러 번 오는 「핵심 관객」과, 처음 한 번 오고 다시 오지 않은 관객을 따로 냈다. "
                 f"맨 왼쪽 숫자는 줄 번호다. 마지막 칸에서는 {KORD[tl[0][1][0]]}와 {KORD[tl[0][1][1]]} 줄({tl[0][0]}%), {KORD[tl[1][1][0]]}와 {KORD[tl[1][1][1]]} 줄({tl[1][0]}%)이 각각 같은 자리이고, 열째 자리가 둘이어서 열한 줄이다.</p>")
    else:
        b.append("<p>Some surveys asked people to name composers directly. The table below sets side by side the first ten places of five columns from four of them, read at the source: the ten that WRTI, a U.S. radio station playing classical music and jazz, announced from listeners’ votes in 2018 and in 2023; the ten of the “most popular composer” poll of Minnesota Public Radio (MPR); and two groups from a survey, reported in 2009, of the audiences of nine U.S. orchestras by the management consultancy Oliver Wyman. The figures of the audience survey are the share of respondents who named a composer among their three favorites. It reports separately the “core audience”, almost all of them subscribers who come to many concerts every year for many years, and first-timers who came once and did not come back. "
                 f"The first column is a line number. In the last column lines {tl[0][1][0]} and {tl[0][1][1]} ({tl[0][0]}%) and lines {tl[1][1][0]} and {tl[1][1][1]} ({tl[1][0]}%) are ties, and it has eleven lines because two names share tenth place.</p>")
    b.append(table(lhead, lrows, num_from=9, cls="rkq"))
    if k:
        b.append(f"<p><b>보이는 것.</b> 위 표의 다섯 칸 모두에 있는 이름은 {nl(common)} {len(common)}명이다. 이 가운데 {sn(oc)}는 앞의 아홉 목록 어느 것에서도 10위 안이 아니다. 가장 높은 자리가 국내 네 악단의 작품 비중으로 {'%g' % orank['P3']}위이고, 이어서 {listing(orest, True)}다. 작곡가 설문에서는 누리집에 나온 열 명에 없고, 토마시니의 열 명에도 없다. "
                 f"MPR 투표의 1위는 말러({int(mah['L3'].votes):,}표)였다. 관객 조사에서 말러는 핵심 관객의 {mah['L4'].percent}%가 꼽아 {mrk('L4')}위, 다시 오지 않은 관객의 {mah['L5'].percent}%가 꼽아 {mrk('L5')}위다.</p>")
        b.append("<p><b>조심할 것.</b> 방송국 투표 셋은 미국의 방송국 두 곳(WRTI, MPR)이 발표했고, 관객 조사는 미국 오케스트라 아홉 곳의 관객을 대상으로 했다. WRTI는 참여 인원을, MPR은 조사 연도를 밝히지 않았다. 방송국 투표에는 듣는 사람 가운데 투표하고 싶은 사람만 답하므로 청취자 전체의 뜻과 같다고 볼 수 없다. 관객 조사의 두 칸은 한 조사의 두 집단이어서 서로 따로 한 조사가 아니다. 칸 머리의 인원은 가중하기 전의 표본 수이고, 비율은 매표 자료로 가중한 값이 그래프 막대 옆에 정수로 적힌 것이다. 그래서 같은 값은 같은 자리로 보았고, 비율에 인원을 곱해 사람 수를 낼 수는 없다. 그 문서는 작곡가를 성으로만 적었다. 이런 까닭으로 이 다섯 칸은 2절 그림의 아홉 목록에 넣지 않고 따로 두었다.</p>")
    else:
        b.append(f"<p><b>What shows.</b> {len(common)} names are in all five columns of the table: {nl(common)}. Of these, {sn(oc)} is in the first ten of none of the nine lists above: his best place there is {ordinal(orank['P3'])} by share of works at the four Korean orchestras, followed by {listing(orest, False)}. He is not among the ten of the composers’ poll given on the website, nor among Tommasini’s ten. "
                 f"Mahler came first in the MPR poll ({int(mah['L3'].votes):,} votes). In the audience survey {mah['L4'].percent}% of the core audience named him (place {mrk('L4')}) and {mah['L5'].percent}% of those who did not come back (place {mrk('L5')}).</p>")
        b.append("<p><b>Watch for.</b> The three station polls were reported by two U.S. stations (WRTI and MPR), and the audience survey covered the audiences of nine U.S. orchestras. WRTI does not give the number of voters and MPR does not give the year. Only listeners who wanted to vote answered a station’s poll, so it cannot be taken as the view of all its listeners. The two columns of the audience survey are two groups of one survey, not two separate surveys. The numbers of people under their headings are sample sizes before weighting, and the shares are figures weighted with box-office data, printed as whole numbers beside the bars of a chart. Equal figures are therefore treated as a tie, and a share cannot be multiplied by the sample size to get a number of people. That document gives surnames only. For these reasons the five columns are kept apart from the nine lists of the chart in section 2.</p>")

    # ── 6. Korea
    b.append(f"<h2 id='rk-korea'>{'6. 한국에서는' if k else '6. In Korea'}</h2>")
    p3 = P[(P.list_id == "P3") & (P["rank"].astype(float) <= 10)].sort_values("rank", key=lambda s: s.astype(float))
    p3n = [sn(c) for c in p3.composer]
    if k:
        b.append(f"<p>작곡가를 직접 물은 조사로는 한국경제 「아르떼」의 설문이 있다. <a href='{ARTE_URL}'>2026년 1월 8일 자 기사</a>에 따르면 366명이 참여한 「제일 좋아하는 작곡가」 투표에서 베토벤이 65명(17.8%), 라흐마니노프가 63명(17.2%)으로 두 표 차이였다. 기사에는 1위와 2위만 실려 있어 위 표에는 넣지 않았다.</p>")
        b.append(f"<p>KBS 클래식 FM은 <a href='{KBS22_URL}'>2022년 보도자료</a>에서 1982년부터 주기적으로 선호도 조사를 해 왔다고 밝혔다(작품 조사는 4절). 무대 쪽을 보면, 국내 네 악단의 정기 연주회에 오른 작품 가운데 차지하는 비중(네 악단의 평균)이 큰 열 명은 {listing(p3n, True)} 순이다. 이 열 명 가운데 작곡가 174명의 설문 열 명에도 드는 사람은 {listing([n for c, n in zip(p3.composer, p3n) if rank.get((c, 'C1'))], True)}다.</p>")
    else:
        b.append(f"<p>One survey asked about composers directly: the Korea Economic Daily’s arts platform Arte. According to <a href='{ARTE_URL}'>its article of January 8, 2026</a>, 366 people voted for a favorite composer; Beethoven had 65 votes (17.8%) and Rachmaninoff 63 (17.2%), two votes apart. The article gives only the first two places, so the survey is not in the table above.</p>")
        b.append(f"<p>KBS Classic FM says in <a href='{KBS22_URL}'>a 2022 press release</a> that it has run preference polls at intervals since 1982 (for the polls of works, see section 4). On stage, the ten composers with the largest share of the works played in the four Korean orchestras’ subscription concerts (the mean of the four orchestras) are, in order, {listing(p3n, False)}. Of these ten, {listing([n for c, n in zip(p3.composer, p3n) if rank.get((c, 'C1'))], False)} are also among the ten of the 174 composers’ poll.</p>")

    # ── 6. others who blended
    b.append(f"<h2 id='rk-blend'>{'7. 합쳐서 한 줄로 세운 곳들, 그리고 이 면이 합치지 않는 까닭' if k else '7. Sites that blend lists into one, and why this page does not'}</h2>")
    if k:
        b.append("<p>여러 목록을 모아 하나의 순위를 낸 곳은 이미 있다. <a href='https://www.listobsession.com/best-composers/methodology/'>List Obsession</a>은 순위 목록 22개에서 작곡가마다 평균 순위를 내고 그것을 이름이 오른 목록 수로 나누어 400명을 줄 세웠다. "
                 "<a href='https://davesmusicdatabase.blogspot.com/2012/07/the-top-50-classical-composers.html'>Dave’s Music Database</a>는 그 면의 갱신 메모에 따르면 목록 23개를 모아 8개 이상에 오른 사람과 2~7개에 오른 사람을 나눈 뒤 그 사이트가 따로 매겨 둔 순서로 배열했다. List Obsession의 입력에는 이용자 투표 사이트의 목록과, 다른 목록들을 이미 합친 Dave’s Music Database의 목록(입력 목록에 2022년 1월 26일 자로 적혀 있다)이 함께 들어 있다. Dave’s Music Database의 입력에는 순위가 없는 목록과 이용자 투표 목록도 있다.</p>")
        b.append("<p>이 면은 세 가지 이유로 합치지 않는다. 첫째, 목록마다 묻는 것이 다르다. 작곡가들의 평가와 뉴욕 필의 연주 횟수를 반반 섞으면 그 비율은 섞는 사람이 정한 것이 된다. 둘째, 남이 만든 여섯 목록은 길이가 열 명에서 500명까지 다르고, 작곡가 설문은 누리집에 10위까지만 나와 있다. 이름이 없는 자리에 11위나 꼴찌를 채워 넣으면 「뽑지 않았다」나 「알 수 없다」를 낮은 평가로 바꾸게 된다. 셋째, 서로 독립이 아닌 목록이 있다. 한 목록이 다른 목록을 보고 만들어졌거나 같은 사람의 같은 작업에서 나왔으면, 목록 수가 늘어도 따로 물어본 횟수는 그만큼 늘지 않는다.</p>")
    else:
        b.append("<p>Blending several lists into one ranking has been done. <a href='https://www.listobsession.com/best-composers/methodology/'>List Obsession</a> took 22 ranked lists, averaged each composer’s places and divided the average by the number of lists the composer is on, to order 400 names. "
                 "<a href='https://davesmusicdatabase.blogspot.com/2012/07/the-top-50-classical-composers.html'>Dave’s Music Database</a>, according to the update note on its page, gathered 23 lists, split composers into those on eight or more lists and those on two to seven, and ordered each group by its own database. List Obsession’s inputs include lists from user-voting sites and the list of Dave’s Music Database (dated 26 January 2022 in the list of inputs), itself a blend of other lists. The inputs of Dave’s Music Database include unranked lists and a user-voted list.</p>")
        b.append("<p>This page does not blend, for three reasons. First, the lists ask different things: mixing composers’ judgments and the New York Philharmonic’s performance counts half and half makes the ratio the mixer’s own choice. Second, the six lists made by other people run from ten names to 500, and the composers’ poll is on the website only to tenth place: writing in 11th place or last place where a name is missing turns “not chosen” or “unknown” into “rated low.” Third, some of the lists are not independent of each other: when one list was made with another in view, or two come from one person’s single project, more lists do not mean more separate judgments.</p>")

    # ── 7. first places of each list
    b.append(f"<h2 id='rk-first'>{'8. 목록별 앞자리' if k else '8. The first places of each list'}</h2>")
    b.append("<p>" + ("아래 접힌 표에는 남이 만든 목록을 30위까지만(공개된 길이가 그보다 짧으면 거기까지) 옮겼다. 2절의 25명은 30위 밖이어도 그 순위를 적었다. 더 긴 목록이 어디에 있는지는 1절 표 아래에 적었다." if k else
                      "In the folded tables below, other people’s lists are copied only to place 30 (or to their published length, if shorter). For the 25 composers of section 2 the place is given even beyond 30. Where the longer lists can be found is said under the table in section 1.") + "</p>")
    for i in IDS:
        g = P[P.list_id == i].copy()
        g["r"] = g["rank"].astype(float)
        g = g.sort_values(["r", "composer"])
        rows = [("%g" % r.r, esc(nm(r.composer) if (r.composer in names or True) else r.composer)) for _, r in g.iterrows()]
        b.append(folded(f"{SHORT[i][L]}: {'%d위까지' % S['shown'][i] if k else 'to place %d' % S['shown'][i]}", table(("순위", "작곡가") if k else ("Place", "Composer"), rows, num_from=9)))

    # ── 8. method
    b.append(f"<h2 id='rk-method'>{'9. 방법과 출처' if k else '9. Method and sources'}</h2>")
    if k:
        b.append("<ul><li><b>넣은 기준.</b> 남이 만든 여섯 목록은 다음 기준으로 골랐다. 누가 뽑았는지 밝혀져 있고, 작곡가를 차례로 세웠으며, 대상 작곡가를 특정 시대나 나라로 한정하지 않았고, 10위 이상이 공개된 목록. 원문을 직접 열어 순위를 읽은 것만 넣었다(토마시니 목록만 원문을 열 수 없어 그 기사를 옮긴 다른 글 두 편이 일치하는 것으로 확인했다). 이 사이트가 센 세 목록과 4 · 5절의 조사는 이 기준으로 고른 것이 아니다.</li>"
                 "<li><b>이름 맞추기.</b> 목록마다 다른 표기를 될 수 있는 대로 뉴욕 필 기록의 표기에 맞췄고, 뉴욕 필 기록에 없는 이름은 따로 정한 표기에 맞췄다. 대조표에 실은 이름은 손으로 맞춘 것과 규칙으로 맞춘 것을 구분해 적었다. 카네기홀 기록에는 기록마다 적어 둔 대응과 철자 비교도 썼다. 면에 나오지 않는 뒷자리 이름 가운데 맞추지 않은 것은 원래 표기대로 두었다. 아홉 목록에서는 성만 같다는 이유로 이름을 맞추지 않았고, 카네기홀 기록은 기록 번호가 다르면 합치지 않았다.</li>"
                 "<li><b>공연 기록에서 센 것.</b> 뉴욕 필은 한 프로그램 안에서 아카이브가 같은 작품 번호로 적은 항목은 한 번으로 치고 그 프로그램의 연주회 수만큼 센 횟수, 카네기홀은 기록에 오른 작품 연주 수, 국내 네 악단은 악단마다 낸 작품 비중을 같은 무게로 평균한 값이다. 값이 같을 때 뉴욕 필은 모두 가장 앞 자리로, 카네기홀과 국내 네 악단은 그 자리들의 평균으로 적었다. 세는 법은 <a href='orchestras.html'>「악단 비교」</a>와 <a href='carnegie.html'>「카네기홀」</a> 면에 있다.</li>"
                 "<li><b>계산하지 않은 것.</b> 목록을 합친 점수, 여러 목록에 걸친 평균 순위, 목록에 없는 이름에 준 가상의 순위.</li>"
                 "<li><b>넣지 못한 것.</b> 호주 ABC Classic의 2019년 작곡가 투표는 결과가 실린 면을 이 사이트가 직접 확인하지 못해 이번 판에 넣지 않았다. 5절의 다섯 칸은 거기 적은 까닭으로 그림의 아홉 목록에 넣지 않았다.</li></ul>")
        b.append("<p class='src'>남이 만든 목록에서 옮긴 순위는 각 발행처에 권리가 있을 수 있으며, 이 사이트의 자료 이용 조건은 이 사이트가 센 표와 이 면의 글에만 해당한다.</p>")
    else:
        b.append("<ul><li><b>What was included.</b> The six lists made by other people were chosen as lists that say who chose, put composers in order, do not limit the composers to one period or country, and publish ten places or more. Only places read from the source itself were used (Tommasini’s list is the exception: the article could not be opened, and its places are taken from two other articles that quote it and agree). The three rankings counted on this site and the surveys of sections 4 and 5 were not chosen by these criteria.</li>"
                 "<li><b>Matching names.</b> The spellings of each list were matched to the spelling of the New York Philharmonic records where there is one, and to one chosen spelling where there is not. In the name table, names matched by hand and by rule are marked apart. For Carnegie Hall, pairings noted with single records and a comparison of spellings were used as well. Names far down the lists that do not appear on this page were left as written where they were not matched. In the nine lists no name was matched on a surname alone, and Carnegie Hall records with different record numbers were not merged.</li>"
                 "<li><b>Counts from performance records.</b> New York Philharmonic: items the archive lists under one work ID counted once per program, times the number of concerts of that program. Carnegie Hall: work performances in the records. Four Korean orchestras: each orchestra’s shares of works, averaged with equal weight. Ties get the first of the tied places at the New York Philharmonic and the mean of the tied places at Carnegie Hall and the four Korean orchestras. The <a href='orchestras.html'>Orchestras</a> and <a href='carnegie.html'>Carnegie Hall</a> pages say how these were counted.</li>"
                 "<li><b>Not computed.</b> A blended score, a mean place across lists, or an imagined place for a name that a list does not have.</li>"
                 "<li><b>Left out.</b> ABC Classic’s 2019 vote for composers in Australia is not in this edition because the page with its results could not be checked directly for this site. The five columns of section 5 are not among the nine lists of the chart, for the reasons given there.</li></ul>")
        b.append("<p class='src'>Places copied from other people’s lists may be subject to their publishers’ rights; this site’s terms of use cover only the tables counted here and the text of this page.</p>")
    return "".join(b)


def build(lang: str, path: Path, page_fn) -> None:
    import orchestra_pages
    from history_pages import GCSS
    body = f"<style>{GCSS}{RCSS}</style>" + render(lang, orchestra_pages.name)
    path.write_text(page_fn(lang, T[lang]["title"], body, desc=T[lang]["lead"], active="rankings"), encoding="utf-8")
