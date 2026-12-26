# -*- coding: utf-8 -*-
"""Static site builder: derived CSVs + registry -> site/ (ko + en).

No external dependencies beyond pandas. Charts are inline SVG written here.
Usage: python src/build_site.py --derived data/derived --out site
"""
from __future__ import annotations

import argparse
import html
import json
import math
import re
import shutil
from pathlib import Path

import pandas as pd

import axis
import fig_notes  # 1.22.3: chart notes
import registry
import section_ids  # 1.19: ids of the section headings
import site_nav     # 1.19: links on section headings, section lists, the header that stays on wide screens
import takeaways
from registry import LAYERS, METRICS, SOURCES

ROOT = Path(__file__).resolve().parent.parent  # repository root; default paths do not depend on the working directory

VERSION = "1.25.2"
BUILD_DATE = "2026-12-27"
REPO = "https://github.com/BowonKwon/Classical-Music-Metrics"
CHANGELOG = [
    ("1.0", "2026-10-31", "바흐·베토벤 악보 14지표, 연주 6지표, 뉴욕 필 레퍼토리 4지표.", "Bach and Beethoven: 14 score metrics, 6 performance metrics, 4 NY Phil repertoire metrics."),
    ("1.1", "2026-11-01", "모차르트 피아노 소나타 54악장(악보 14지표)과 ASAP 모차르트 연주 16개를 더했다. 뉴욕 필 레퍼토리를 전 작곡가로 넓히고 지표 5개(모차르트 점유율·발췌 비율·생존 작곡가 점유율·레퍼토리 나이·정전 회전율)와 작곡가 면을 신설했다. 레퍼토리의 세는 단위를 「프로그램의 작품 항목」에서 「프로그램의 작품」으로 바꾸어 1.0 의 레퍼토리 수치가 달라졌다(옛 값은 표의 1.0 단위 열).",
     "Added Mozart's piano sonatas (54 movements, all 14 score metrics) and 16 ASAP Mozart performances. Widened the NY Phil repertoire layer to every composer, with five new metrics (Mozart share, excerpt share, living-composer share, repertoire age, canon turnover) and composer pages. The repertoire counting unit changed from 'work entry on a program' to 'work on a program', so 1.0 repertoire values changed (old values kept in a '1.0 unit' column)."),
    ("1.2", "2026-11-01", "「작품·역사」 면을 신설했다 — IMSLP 작품면으로 본 작곡가 10명의 작품 활동(경력 띠·나이별 작품면·쓴 시기와 연주되는 시기), 교향곡 편성, 템포 지시어 구성, 악기 사용 변천, 그리고 Ellis 측정표로 본 A음 높이의 역사(1361~1885). IMSLP 에서 온 표는 CC BY-SA 4.0 이다(다른 표와 라이선스가 다르다). 각 파일의 라이선스·출처는 data/datapackage.json 에 있다.",
     "New 'Works & history' page: ten composers' work activity from IMSLP work pages (career ribbons, work pages by age, composed vs performed), symphony orchestration, tempo markings, instrument use, and the history of the pitch of a′ from Ellis's tables (1361–1885). Tables derived from IMSLP are CC BY-SA 4.0 (a different license from the other tables). Each file's license and sources are listed in data/datapackage.json."),
    ("1.2.1", "2026-11-02", "지표 면 29개와 「작품·역사」 면 7개 절의 맨 위에 「한눈에 보기」 상자를 더했다 — 그 면의 표에서 계산한 수치 요약과 가장 중요한 한계. 반음계 비율·레퍼토리 집중도(HHI)의 한계 설명을 더 정확하게 고쳤다.",
     "Added an 'At a glance' box at the top of the 29 metric pages and the seven sections of the Works & history page: a summary computed from the page's own tables and the most important limit. Made the caveats for the chromatic ratio and repertoire concentration (HHI) more precise."),
    ("1.3", "2026-11-02", "악보 지표를 14개에서 39개로 늘렸다. 이미 계산해 두었던 16개(최상성부 순차·반복 비율과 음역, 선율 윤곽 전환, 평균 음고·산포, 5도권 음이름 폭, 음가 종류·평균 음가, 평균 화음 길이, 반음계 화음, 전위 화음, 거치는 조의 수, 단조 구간 비율, 종지 밀도, 완전 정격 종지 비율)를 공개하고, 9개(리듬 대비 지수 nPVI, 도약 후 반진행, 박 넘김 당김음, 동기 반복률, 감7화음, 나폴리·증6화음, 페달 포인트, 악구 길이, 4·8마디 악구 비율)를 새로 계산했다. 종지를 주석하지 않은 작품(바흐 무반주 바이올린 작품·첼로 모음곡 1·2번)의 종지 밀도는 0 이 아니라 빈칸으로 고쳤다.",
     "Score metrics grew from 14 to 39. Sixteen that had already been computed were published (top-line step and repeat ratios and range, melodic direction changes, mean pitch and spread, pitch-name vocabulary, duration vocabulary and mean length, mean chord length, chromatic chords, inversions, keys visited, minor-key share, cadence density, PAC share), and nine were new (nPVI rhythmic contrast, post-leap reversal, beat-crossing syncopation, motif repetition, diminished sevenths, Neapolitan and augmented sixths, pedal points, phrase length, 4- and 8-bar phrase share). Cadence density for works without cadence annotation (Bach's solo violin works and Cello Suites 1–2) was changed from 0 to blank."),
    ("1.3.1", "2026-11-02", "지표 면 띠 그림의 중앙값 막대를 고쳤다 — 값이 짝수 개일 때 가운데 두 값의 평균이 아니라 위쪽 값을 그리고 있었다. 지표 38개 면의 띠 111줄에서 중앙값이 바뀌어 이제 같은 면 표의 중앙값과 맞는다(반올림 뒤 막대 위치나 툴팁 값이 달라진 것은 109줄. 예: 종지 밀도의 바흐 무반주 묶음 16.7 → 15.8). 표·요약 상자·CSV의 수치는 그대로다. 영어 면의 문장·용어·철자(미국식)·표 머리글 대소문자를 손보고, 원자료 커밋 기록(raw_manifest.json)에서 커밋이 없는 IMSLP 항목을 뺐다(작업 저장소의 커밋이 잘못 들어가 있었다).",
     "Fixed the median bar in the strip charts on metric pages: with an even number of values it showed the upper middle value instead of the mean of the two middle values. On 38 metric pages the median changes in 111 strip rows, which now match the median in the table on the same page (after rounding, the bar position or tooltip value differs in 109 of them; e.g. cadence density, Bach's solo works: 16.7 → 15.8). Numbers in tables, summary boxes and CSVs are unchanged. Revised wording, terms, spelling (now American) and table-header capitalization on the English pages, and removed the IMSLP entry from the record of input commits (raw_manifest.json): IMSLP has no commit, and the build repository's own commit had been recorded in its place."),
    ("1.4", "2026-11-04", "연주 지표 3개(녹음 연도별 템포 추이, 댐퍼 페달 사용 시간 비율, 소프트 페달 사용 연주 비율)와 레퍼토리 지표 3개(지휘자별 레퍼토리 구성, 신작 재연주율, 여성 작곡가 점유율 — Wikidata 성별 표 aliases/composer_gender.csv 로 하한·가운데 값·상한)를 더했다. 지휘자 이름 정규화표(aliases/nyphil_conductors.csv)와 작곡가 성별 표를 공개한다. 페달 지표는 한 녹음에서 잘린 여러 곡을 녹음 하나로 센다(ASAP 파일 456 → 녹음 359). 화면에 보이는 음수는 마이너스 기호(−)로, 생성 문장의 시즌 표기는 1842–43 처럼 줄표로 통일했다(표의 원자료 시즌 칸은 그대로). 정수 지표의 중앙값·사분위가 정수가 아니면 소수 첫째 자리까지 보인다(예: 음역, 바흐 무반주 30 → 29.5). 좁은 화면에서 표가 글자 단위로 꺾이지 않고 옆으로 넘기게, 차트 글자가 커지게 고쳤다. 지표·작곡가 면에 위치 표시줄, 같은 묶음의 다른 면 목록(넓은 화면은 왼쪽, 좁은 화면은 제목 위 접힘 상자), 이전·다음 링크(←·→ 키)를 넣었고, 언어 전환 링크가 같은 면으로 간다. 한국어 면의 연도 범위는 물결표(1842~2026; 시즌 이름 1842–43 은 그대로). 「열다섯 마디」를 「열네 마디」(100 ÷ 7)로 바로잡았다.",
     "Added three performance metrics (tempo trend by recording year, damper pedal time share, soft pedal use) and three repertoire metrics (repertoire by conductor, new-work re-performance, women composers' share — lower bound, middle value and upper bound from the Wikidata gender table aliases/composer_gender.csv). The conductor-name normalization table (aliases/nyphil_conductors.csv) and the composer gender table are published. The pedal metrics count a recording cut into several pieces once (456 ASAP files → 359 recordings). Displayed negatives now use the minus sign (−) and seasons in generated text use the en dash (1842–43); raw season cells in tables are unchanged. Medians and quartiles of integer metrics are shown with one decimal place when they are not whole numbers (e.g. pitch range, Bach's solo works: 30 → 29.5). On narrow screens tables no longer break inside words but scroll sideways, and chart labels are larger. Metric and composer pages have a breadcrumb, a list of the other pages in the same group (a sidebar on wide screens, a collapsed box above the title on narrow ones) and previous/next links (arrow keys); the language link opens the same page. 'Every fifteen bars' is corrected to every 14 bars (100 ÷ 7). US spelling and dates in a few places; HIP labels without nested parentheses."),
    ("1.5", "2026-11-07", "「악단 비교」 면을 신설했다. 뉴욕 필하모닉, 카네기홀에 온 초청 악단(빈 필·베를린 필·콘세르트헤바우 등), 라이프치히 게반트하우스(1781–1895), 서울시립교향악단 정기공연(2009–2025)의 작곡가 점유율을 같은 단위로 견준다. 순위나 합성 점수는 내지 않는다. 서울시향 공연 정보의 곡목에는 작곡가가 없어 곡명·작품번호·공연 페이지로 작곡가를 붙였고(정기공연 85.9%), 그 귀속과 면의 사실 서술은 블라인드 교차 검증을 세 번 거쳤다. 데이터 면에 orch/ 표 5개와 악단 대조표 3개를 더했다. 뉴욕 필 작곡가 분류표에서 무대 공연의 막 표시 「ACT,」를 작품 아님으로 옮겼다(공개 지표 값 변화 없음).",
     "New 'Orchestras' page: composer shares compared in one unit across the New York Philharmonic, visiting orchestras at Carnegie Hall (Vienna and Berlin Philharmonics, Concertgebouw and others), the Leipzig Gewandhaus (1781–1895) and the Seoul Philharmonic's subscription concerts (2009–2025). No ranking and no composite score. The Seoul data list titles without composers, so composers were attached from titles, opus numbers and concert pages (85.9% of subscription works); the attributions and the page's statements of fact went through three rounds of blind cross-checking. The data page adds five tables under orch/ and three orchestra matching tables. In the NY Phil composer table, the act marker 'ACT,' is now classed as not a work (no published metric value changes)."),
    ("1.6", "2026-11-08", "「화성의 역사」 면과 「음계와 조율」 면을 신설했다. 「화성의 역사」는 DCML Distant Listening Corpus의 곡집 40개(1,326곡, 그중 화성 주석 1,283곡)를 1590~1931년 작곡 연대순으로 놓고 7화음·반음계·부속화음·화음 어휘를 50년 구간으로 견준다(곡집마다 한 표, 건반만의 선 따로). 「음계와 조율」은 서양 조율사·삼분손익·실측 음계 23개를 센트 자 위에 그리고 브라우저 합성음으로 들려준다. 두 면의 수치와 사실 서술은 블라인드 교차 검증을 거쳤다.",
     "New 'History of harmony' and 'Scales and tuning' pages. The first sets the 40 collections of the DCML Distant Listening Corpus (1,326 pieces, 1,283 with harmony labels) in order of composition, 1590–1931, and compares seventh chords, chromaticism, applied chords and chord vocabulary by 50-year period (one vote per collection, with a separate keyboard-only line). The second draws 23 scales (Western tuning history, sanfen sunyi, measured scales) on a cent ruler and plays them with your browser's synthesizer. Both pages' numbers and statements of fact went through blind cross-checking."),
    ("1.7", "2026-11-08", "「음계와 조율」 면 2판. 음계를 23개에서 42개로 늘렸다 — 일본 음선·양선(우에하라 1895의 일현금 측정비, 올라갈 때와 내려갈 때 다른 음은 속이 빈 점), 고토 히라조시 조율(엘리스 1885의 이사와 보고와 두 연주자 실측), 아랍 라스트의 무샤카 24 4분음(스미스 영역 1847)과 1932 카이로 회의 녹음에서 다시 계산한 라스트·바야티(ORD-CC32), 인도 사드자 그라마의 22 슈루티(『나티야샤스트라』 28장)와 오늘날 노래의 실측 연구, 모잠비크 초피 팀빌라(트레이시 1948의 다섯 악단 평균과 1958의 한 대), 가야금 실측 8개(고유동 2021의 경기민요 고음반 4개, 양수연 2013의 산조 계면조 청과 꺾는 음 4개)와 임경미 2013의 유파·악조별 징–땅 음정 표. 새 값은 모두 1차 출처의 해당 쪽에서 읽었고, 원문을 열지 못한 자료(카이로 회의 기록집, 국악 관악기 실측 등)는 「아직 넣지 않은 것」에 이유와 함께 적었다. 카이로 회의 녹음에서 계산한 두 행과 scales_cairo1932.csv 는 원자료 조건을 따라 CC BY-NC 4.0 이다(scales.csv 의 license 열).",
     "Second edition of the 'Scales and tuning' page: 42 scales instead of 23. New: the Japanese in and yō scales (Uehara 1895, monochord ratios; notes used only when descending are hollow dots), the koto's hira-jōshi tuning (Ellis 1885: Isawa's report and two measured players), Arabic Rast in Mushāqa's 24 quarter tones (tr. Smith 1847) and Rast and Bayati recomputed from the 1932 Cairo Congress recordings (ORD-CC32), the Indian ṣaḍja-grāma on 22 śrutis (Nāṭyaśāstra 28) with a measurement study of present-day singing, the Chopi timbila of Mozambique (the mean of five orchestras from Tracey 1948 and one instrument from Tracey 1958), and eight measured gayageum scales (four Gyeonggi folk-song records from Ko 2021; cheong and the bent notes of sanjo gyemyeonjo for four players from Yang 2013), with a table of jing–ttang intervals by school and mode from Lim 2013. Every new value was read on the cited page of its primary source; sources that could not be opened (the Cairo Congress proceedings, measurements of Korean wind instruments and others) are listed under 'Not yet included' with the reason. The two rows computed from the Cairo recordings and scales_cairo1932.csv follow the source's terms, CC BY-NC 4.0 (see the license column of scales.csv)."),
    ("1.7.1", "2026-11-09", "「음계와 조율」 면 보충. 남운정(1998)이 정재국의 피리 독주 녹음 세 곡에서 잰 평균 음정을 3행으로 더해 45개가 되었다(인쇄된 다섯 음정의 합이 1200센트와 맞지 않아 옥타브는 그리지 않음). 인도 슈루티 문단에 라마나탄(1981)의 고대 문헌 해석을, 초피 문단에 『뉴 그로브』 2판(2001) 「모잠비크」 항목의 서술과 1948년 실측의 비교를 더했다.",
     "Supplement to the 'Scales and tuning' page: three rows of average intervals measured by Unjung Nam (1998) in three solo p'iri recordings by Chung Chaekook, 45 scales in all (the five printed intervals do not sum to 1,200 cents, so the octave is not drawn). Added Ramanathan's (1981) reading of the ancient texts to the śruti paragraph, and to the Chopi paragraph the New Grove (2001) 'Mozambique' article and how it compares with the 1948 measurements."),
    ("1.8", "2026-11-09", "「고전기 건반 소나타」 면을 신설했다. DCML이 같은 화성 주석 규칙으로 분석한 건반 소나타 곡집 일곱 개(D. 스카를라티·W. F. 바흐·C. P. E. 바흐·J. C. 바흐·코젤루흐에 모차르트·베토벤, 소나타 351악장)를 악보 지표 39개로 나란히 본다. C. P. E. 바흐 곡집의 판타지아·론도는 비교에서 빼고 따로 보이며, 원자료에 출판 연도만 있는 J. C. 바흐는 연도순 그림에서 빼고 표에만 둔다. 종지 표지가 없는 코젤루흐 곡집의 종지 지표는 빈칸이다. 악보 지표 면마다 같은 비교 절을 더했다. 모차르트·베토벤의 기존 수치는 바뀌지 않는다. 면의 수치와 사실 서술은 블라인드 교차 검증을 거쳤다(표본 5악장 20개 수치 재현).",
     "New 'Classical-era keyboard sonatas' page: seven keyboard-sonata collections analyzed by DCML under one harmony annotation standard (D. Scarlatti, W. F. Bach, C. P. E. Bach, J. C. Bach and Koželuh beside Mozart and Beethoven; 351 sonata movements), compared on the 39 score metrics. The fantasias and rondos in the C. P. E. Bach collection are shown separately, not in the comparison; J. C. Bach, whose source data give only publication years, is left out of the date-ordered charts and shown in the tables. The Koželuh collection has no cadence labels, so its cadence metrics are blank. Each score-metric page gets the same comparison section. Existing Mozart and Beethoven values are unchanged. The page's numbers and statements of fact went through blind cross-checking (20 values from five sample movements reproduced)."),
    ("1.8.1", "2026-11-09", "악보 지표 중 음표에서 세는 지표의 공식에 공통 처리 규칙(꾸밈음은 빼고, 붙임줄로 이어진 뒷음은 앞 음에 합쳐 한 음으로 세며, 앞 음을 찾지 못한 뒷음은 새 음으로 세지 않는다)을 적었다(이미 적혀 있던 리듬 엔트로피는 빼고 21개). 계산은 처음부터 그렇게 했으므로 수치는 바뀌지 않는다. 「고전기 건반 소나타」 면에서 스카를라티 소나타의 형식·악기 서술에 출처(미 의회도서관 NLS, Rodda 2020)를 달고, 근거를 확인하지 못한 「베토벤 후기 소나타는 6옥타브가 넘는 피아노를 위한 곡」을 「피아노를 위한 여러 악장짜리 곡」으로 줄였다. J. C. 바흐 곡집의 작곡 연도는 공개 자료로 확인되지 않아 지금처럼 연도순 그림에서 뺀다.",
     "The formulas of the score metrics counted from the notes now state the common rule (grace notes are left out; a tied continuation is merged into the note it continues, and one whose preceding note cannot be found is not counted as a new note); rhythm entropy already said so, which leaves 21. The computation always worked this way, so no values change. On the 'Classical-era keyboard sonatas' page the statement on the form and instrument of Scarlatti's sonatas now cites a source (Library of Congress NLS, Rodda 2020), and the unsupported 'Beethoven's late sonatas were written for pianos of more than six octaves' is reduced to 'multi-movement sonatas for the piano'. Composition years for the J. C. Bach collection could not be confirmed from open sources, so it stays out of the date-ordered charts."),
    ("1.9", "2026-11-10", "「낭만기 피아노 소품」 면을 신설했다. DCML이 주석한 낭만기 피아노 곡집 일곱(쇼팽 마주르카·슈만 어린이 정경·리스트 순례의 해·그리그 서정 소품·차이콥스키 사계·드보르자크 실루엣·메트너 옛 이야기, 197곡)을 1.8의 고전기 건반 소나타 뒤에 이어 「건반 음악 1740~1925」로 보고, 플레옐·베토벤·멘델스존의 현악 4중주를 나란히 본다. 악보 지표 4개를 새로 더했다(조성 명료도·5도 하행 근음 진행 비율·전조 거리·5옥타브 밖 음 비율). 이제 악보 지표는 43개다. 기존 곡집의 기존 수치는 바뀌지 않는다. 악장마다 국소 조를 조표 색으로 칠한 「조성 지도」(으뜸조 기준과 실제 조 기준을 단추로 전환)와 곡집×지표 열지도를 더했다. 지표 면마다 「건반 음악 1740~1925」와 「현악 4중주」 절을 더했다.",
     "New 'Romantic piano miniatures' page: seven DCML-annotated collections of Romantic piano music (Chopin's mazurkas, Schumann's Kinderszenen, Liszt's Années de pèlerinage, Grieg's Lyric Pieces, Tchaikovsky's The Seasons, Dvořák's Silhouettes, Medtner's Tales; 197 pieces) set after the Classical-era sonatas of 1.8 as 'Keyboard music, 1740–1925', and string quartets by Pleyel, Beethoven and Mendelssohn side by side. Four new score metrics (key clarity, falling-fifth root motion, key-change distance, notes outside five octaves) bring the score metrics to 43. Existing values for existing collections are unchanged. Key maps color each movement's local keys by key signature (toggle between distance from the home key and the actual key), and a heatmap compares the collections. Each metric page gets 'Keyboard music, 1740–1925' and 'String quartets' sections."),
    ("1.10", "2026-11-10", "「곡 지도」 면을 신설했다. 사이트의 악장마다 악보 지표 벡터를 표준화해 주성분 분석으로 평면에 놓은 지도 둘(화음 주석이 있는 793악장에 지표 34개, 음표 지표만으로 1,179악장에 13개)과, 점을 누르면 나오는 악장의 「지문」을 더했다. 점은 작곡 연도로 칠하고 곡집 강조 필터를 두었다. 축에는 이름을 붙이지 않고 적재값과 안정성(부트스트랩·곡집 빼기)을 적었다. 화음 지도의 1성분(반음계·음고류 엔트로피·7화음 등)은 작곡 연도와의 순위 상관이 0.63이다. 넣을 지표는 계산 전에 정한 규칙으로 골랐고, 첫 계산 뒤 더한 규칙 하나(정의상 일부 곡집에만 값이 있는 지표 제외)를 면에 밝혔다. 악보 지표 3개를 새로 더했다(으뜸조 이탈도·으뜸조 밖 시간 비율·최대 이탈; 이제 악보 지표 46개). 음표만으로 조를 추정한 대조판과의 순위 상관은 0.44다.",
     "New 'Piece map' page: each movement's vector of score metrics, standardized and laid out by principal component analysis, in two maps (793 movements with harmony labels on 34 metrics; 1,179 movements on 13 note metrics), with a fingerprint of any movement you click. Points are colored by composition year with a filter to highlight one collection. Axes are not named; loadings and stability (bootstrap and leave-one-collection-out) are given. Component 1 of the harmony map (chromaticism, pitch-class entropy, sevenths and others) has a rank correlation of 0.63 with composition year. Metrics were chosen by rules fixed before computing; one rule added after the first run (leave out metrics defined only for some collections) is stated on the page. Three new score metrics: departure from the home key, time away from the home key, furthest key (46 score metrics in all). Their rank correlation with a note-only version that finds keys without annotation is 0.44."),
    ("1.11", "2026-11-10", "「작곡가와 장르」 면을 신설했다. 작곡가를 10명에서 30명으로 늘리고(몬테베르디·퍼셀·비발디·헨델·텔레만·글루크·멘델스존·파니 헨젤·클라라 슈만·쇼팽·리스트·로베르트 슈만·베르디·바그너·브루크너·생상스·포레·림스키코르사코프·드뷔시·라벨), IMSLP 작품면 10,180개를 큰 갈래 여섯(관현악·세속 성악·실내악·건반·종교 성악·무대)과 세부 장르 21개로 나눴다. 작곡가마다 나이별 장르 흐름을 작은 그림으로 놓고, 범례에서 갈래를 누르면 그 갈래만 세부 장르로 펼쳐진다. 25년 구간별 세부 장르 비율은 작곡가 한 사람이 한 표다. 작곡 연도가 없는 작품은 생전 출판 연도로 두고 빗금으로 구별했다. 기존 10명의 분류와 「작품·역사」 면의 수치는 바뀌지 않는다.",
     "New 'Composers and genres' page: composers grow from 10 to 30 (Monteverdi, Purcell, Vivaldi, Handel, Telemann, Gluck, Mendelssohn, Fanny Hensel, Clara Schumann, Chopin, Liszt, Robert Schumann, Verdi, Wagner, Bruckner, Saint-Saëns, Fauré, Rimsky-Korsakov, Debussy, Ravel), and 10,180 IMSLP work pages are sorted into six big groups (orchestral, secular vocal, chamber, keyboard, sacred vocal, stage) and 21 sub-genres. Each composer gets a small chart of genres by age; clicking a group in the legend expands just that group into its sub-genres. Sub-genre shares by 25-year period give one vote per composer. Works without a composition year are placed at a first publication within the composer's life and hatched. The classification of the ten earlier composers and the numbers on the 'Works & history' page are unchanged."),
    ("1.12", "2026-11-10", "「음 분포와 화음 진행」 면을 신설했다. 악장마다 열두 음고류(옥타브를 무시한 음이름)의 분포와 그 이산 푸리에 변환 계수 여섯의 크기를 냈고, 화성 주석이 있는 19곡집에서 근음이 어디서 어디로 가는지를 장·단조별 12×12 전이 행렬로 세어 전이 엔트로피를 냈다(표본 크기를 400쌍으로 맞춘 값). 표본 57악장은 국소 조 띠, 마디끼리의 자기 유사 행렬, 4마디 창별 음표 밀도·반음계 비율을 한 화면에서 볼 수 있다. 악장 단위 수치 다섯을 지표 후보로 두고 계산 전에 정한 조건(악장 길이와의 상관, 기존 지표와의 겹침, 빈칸 비율)으로 가려, 근음 진행 다양도 하나를 지표로 냈다(악보 지표 47개, 전체 68개). 셋은 악장 길이와의 상관이 커서, 하나(반음 군집도)는 조건은 지났으나 읽는 법을 쓸 수 없어서 그 면과 CSV에만 실었다. 한국어판에서 pitch class의 번역어를 「음급」에서 국내 음악이론 문헌이 쓰는 「음고류」로 고쳤다(지표 이름은 「음고류 엔트로피」). 기존 지표의 수치는 바뀌지 않는다.",
     "New 'Pitch classes and chord progressions' page: for each movement, the distribution over the twelve pitch classes and the magnitudes of its six discrete Fourier coefficients; for the 19 collections with harmony labels, 12 × 12 root-transition matrices by major and minor local key with a transition entropy (at a common sample size of 400 transitions). For 57 sample movements one view shows the local-key strip, the self-similarity matrix of the measures, and note density and chromatic ratio by 4-bar window. Five movement-level numbers were candidates for metrics under conditions fixed before computing (correlation with movement length, overlap with existing metrics, share of blanks); one became a metric: root-motion variety (47 score metrics, 68 in all). Three correlate strongly with movement length, and one (semitone clustering) met the conditions but its values cannot be given a reading; these appear only on the page and in the CSV. The Korean edition now uses a different term for pitch class. Existing metric values are unchanged."),
    ("1.12.1", "2026-11-11", "「작곡가와 장르」 면의 분류 규칙을 고쳤다. 1.11의 검증에서 가장 약했던 세속 성악의 세부 장르를 다시 나눴다. 목소리가 하나인 곡은 반주에 따라 가곡이나 아리아로, 성부가 둘 이상이면 「합창·중창·마드리갈 등」(이름을 바꿨다)으로, 칸타타·세레나타·오드는 「아리아·세속 칸타타」로 간다. 종교 표지를 더했고, 악기를 가리키는 bass·tenor 표기를 목소리로 읽던 것, 태그가 operas가 아닌 무대 작품(lyric dramas, dramma giocoso 등)이 세속 성악에 있던 것, 편성이 건반뿐인 무언가·오르간 코랄이 성악에 있던 것을 바로잡았다. 작품면 10,180개 가운데 세부 장르가 바뀐 면은 469개, 큰 갈래가 바뀐 면은 221개다. 같은 분류기를 쓰는 「작품·역사」 면의 작품 활동 표도 4,589면 가운데 40면이 바뀌었다(성악에서 실내악 12, 관현악 9, 무대 7, 건반 6, 기타 5면, 실내악에서 무대 1면). 고친 규칙은 새 표본으로 두 번 더 블라인드 검증했다. 3차에서 「합창·중창·마드리갈 등」이 기준 85%에 못 미쳐(80.4%) 원인이 된 결함 둘을 더 고쳤고, 4차에서 큰 갈래 96.7%, 세부 장르 95.8%, 세속 세부 장르 셋은 87.5~92.2%로 기준을 넘었다. 네 차례의 검증표와 3차의 미달 값은 면과 CSV에 그대로 실었다. 악보·연주·레퍼토리 지표의 수치는 바뀌지 않는다.",
     "The classification rules of the 'Composers and genres' page were revised. The secular vocal sub-genres, the weakest in the 1.11 validation, are divided anew: a piece for one voice is a song or an aria depending on its accompaniment, two or more voice parts go to 'Choral pieces, vocal ensembles, madrigals etc.' (renamed), and cantatas, serenatas and odes go to 'Arias, secular cantatas'. Sacred markers were added, and three misreadings were corrected: 'bass' and 'tenor' naming instruments read as voices, stage works tagged other than 'operas' (lyric dramas, dramma giocoso and others) placed in secular vocal, and songs without words and organ chorales with keyboard-only scorings placed in vocal. Of 10,180 work pages, 469 change sub-genre and 221 change big group. The work-activity table of the 'Works & history' page, which shares the classifier, changes for 40 of its 4,589 pages (vocal to chamber 12, orchestral 9, stage 7, keyboard 6, other 5; chamber to stage 1). The revised rules went through two more blind rounds on fresh samples. In the third, 'Choral pieces, vocal ensembles, madrigals etc.' fell short of the 85% threshold (80.4%), and the two faults behind it were fixed; in the fourth, agreement was 96.7% for big groups, 95.8% for sub-genres and 87.5–92.2% for the three secular sub-genres, all above the thresholds. All four rounds, the third-round shortfall included, are on the page and in the CSV. Score, performance and repertoire metric values are unchanged."),
    ("1.12.2", "2026-11-11", "「작곡가와 장르」 면의 분류 규칙을 한 번 더 고쳤다. 1.12.1의 검증에서 어긋난 면을 따라가 찾은 결함들이고, 원칙은 태그의 편성 표기가 장르 이름보다 앞선다는 것이다. 편성이 건반뿐이면 장르 이름이 협주곡·서곡이어도 건반으로 보냈다(바흐의 건반 독주 협주곡, 텔레만의 건반 서곡 등 49면). 숫자가 붙은 편성 코드(2vn bc 등)를 읽지 못해 「기타」에 있던 트리오 소나타 등을 실내악으로 보냈다(「기타」 247면에서 81면으로). 현악 합주와 관악 합주는 관현악으로, 기계 악기(플루트 시계, 뮤직 박스)는 기타로, 목소리가 없는 무대 모음곡 5면은 관현악으로 보냈고, 태그가 없는 면은 제목의 Concerto와 Requiem을 읽는다. 작품면 10,180개 가운데 세부 장르가 바뀐 면은 378개, 큰 갈래가 바뀐 면은 349개다. 「작품·역사」 면의 작품 활동 표는 4,589면 가운데 113면이 바뀌었다(실내악에서 기타 32, 기타에서 실내악 24, 관현악에서 건반 16, 기타에서 관현악 13, 실내악에서 관현악 11, 그 밖 17면). 고친 규칙은 새 표본 360면으로 다섯 번째 블라인드 검증을 했고, 큰 갈래 96.7%, 세부 장르 94.2%, 세속 세부 장르 셋은 93.3~98.4%로 기준을 넘었다. 이번 검증에서 본 결함 둘(태그가 secular oratorios·secular hymns인 29면, 편성은 현악 4중주인데 이름이 4중주가 아닌 22면)은 고치지 않고 면에 적었다. 악보·연주·레퍼토리 지표의 수치는 바뀌지 않는다.",
     "The classification rules of the 'Composers and genres' page were revised once more, for faults found by following the disagreements of the 1.12.1 validation, on one principle: the scoring in the tags comes before the genre name. A keyboard-only scoring makes a keyboard work even when the name is concerto or overture (49 pages, among them Bach's concertos for solo keyboard and Telemann's keyboard overtures). Scoring codes with a number in front (such as 2vn bc) were not being read, which had left trio sonatas and the like in 'Other'; they are now chamber music ('Other' goes from 247 pages to 81). String orchestra and wind band go to orchestral, mechanical instruments (flute clocks, music boxes) to other, five suites without voices drawn from stage works to orchestral, and for pages without tags 'Concerto' and 'Requiem' are read from the title. Of 10,180 work pages, 378 change sub-genre and 349 change big group. The work-activity table of the 'Works & history' page changes for 113 of its 4,589 pages (chamber to other 32, other to chamber 24, orchestral to keyboard 16, other to orchestral 13, chamber to orchestral 11, others 17). The revised rules went through a fifth blind round on a fresh sample of 360 pages: 96.7% for big groups, 94.2% for sub-genres and 93.3–98.4% for the three secular sub-genres, all above the thresholds. Two faults seen in this round (29 pages tagged 'secular oratorios' or 'secular hymns', and 22 pages scored for string quartet but not named quartets) are left as they are and stated on the page. Score, performance and repertoire metric values are unchanged."),    ("1.12.3", "2026-11-11", "「작곡가와 장르」 면의 분류 규칙을 다시 고쳤다. 1.12.2의 검증에서 어긋난 면을 따라가 찾은 결함이다. 편성이 현악 4중주(바이올린 둘·비올라·첼로)이면 이름이 달라도 현악 4중주로 보냈다(22면). 이름은 협주곡인데 편성이 아홉 명 이하의 소편성이면 실내악으로 보냈다(텔레만의 4성부 협주곡, 비발디의 실내 협주곡 등 56면. 브란덴부르크 협주곡은 여섯 곡을 함께 두려고 협주곡에 남겼다). 텔레만의 TWV 1 번호 면은 태그와 관계없이 종교 칸타타로(18면), 통주저음·건반 반주의 독창 아리아는 가곡으로(9면), 태그가 secular oratorios·secular hymns인 29면은 종교 성악에서 세속 성악으로 보냈다. 만돌린·아르페지오네 등 읽지 못하던 악기 코드를 더했다. 작품면 10,180개 가운데 세부 장르가 바뀐 면은 159개, 큰 갈래가 바뀐 면은 105개다. 「작품·역사」 면의 작품 활동 표는 4,589면 가운데 10면이 바뀌었다(건반에서 실내악 5, 관현악에서 실내악 5면). 블라인드 검증을 두 번 더 했다. 6차에서 「아리아·세속 칸타타」가 기준 85%에 못 미쳤다(44면 중 84.1%). 이 세부 장르로 보낸 세속 오라토리오가 분류 체계에 자리가 없어 검토자의 답이 갈렸기 때문이다. 세부 장르의 뜻에 세속 오라토리오를 적어 넣고 작은 결함 14면을 고친 뒤 7차로 다시 재서, 큰 갈래 97.5%, 세부 장르 95.4%, 세속 세부 장르 셋은 88.9~96.8%로 기준을 넘었다. 다만 7차 표본에는 세속 오라토리오가 1면만 들어서 그 자리를 고친 효과는 거의 재지 못했다. 일곱 차례의 검증표와 6차의 미달 값은 면과 CSV에 그대로 실었다. 악보·연주·레퍼토리 지표의 수치는 바뀌지 않는다.",
     "The classification rules of the 'Composers and genres' page were revised again, for faults found by following the disagreements of the 1.12.2 validation. A work scored for string quartet (two violins, viola, cello) is a string quartet whatever its name (22 pages). A work named concerto but scored for nine players or fewer is chamber music (56 pages, among them Telemann's concertos in four parts and Vivaldi's chamber concertos; the Brandenburg Concertos were kept as concertos so that the six stay together). Pages with the Telemann catalog number TWV 1 are sacred cantatas whatever their tags (18 pages), arias for one voice with continuo or keyboard are songs (9 pages), and the 29 pages tagged 'secular oratorios' or 'secular hymns' moved from sacred to secular vocal. Instrument codes that were not being read (mandolin, arpeggione and others) were added. Of 10,180 work pages, 159 change sub-genre and 105 change big group. The work-activity table of the 'Works & history' page changes for 10 of its 4,589 pages (keyboard to chamber 5, orchestral to chamber 5). There were two more blind rounds. In the sixth, 'Arias, secular cantatas' fell short of the 85% threshold (84.1% of 44 pages): the secular oratorios sent to this sub-genre had no place in the scheme, and the reviewer's answers went different ways. Secular oratorios were written into the meaning of the sub-genre, 14 pages with small faults were fixed, and a seventh round gave 97.5% for big groups, 95.4% for sub-genres and 88.9–96.8% for the three secular sub-genres, all above the thresholds. Only one secular oratorio fell into the seventh sample, however, so that round says almost nothing about the effect of the change. All seven rounds, the sixth-round shortfall included, are on the page and in the CSV. Score, performance and repertoire metric values are unchanged."),
    ("1.12.4", "2026-11-11", "「작곡가와 장르」 면의 설명 두 곳을 바로잡았다. 분류와 수치는 바뀌지 않는다. 1.12.3에서 「편성이 아홉 명 이하」라고 적은 소편성 협주곡 규칙은 사람 수가 아니라 태그에 적힌 성부 수를 센다(통주저음은 실제로 여럿이 맡아도 한 성부로 센다). 1.12.3의 변경 이력은 그대로 두고 여기에 적는다. 브란덴부르크 협주곡 6번을 협주곡에 두는 이유를 「여섯 곡을 함께 두려고」에서 문헌 근거로 바꿨다. 새 바흐 전집은 여섯 곡을 모두 관현악 작품(제VII부 2권)에 넣고, 독일 국립도서관의 작품 전거도 이 곡을 협주곡·합주 협주곡으로 분류한다. 성부마다 한 사람이 연주하는 현악 실내악으로 보는 해설도 있어 함께 적었다. 문헌 조사는 별도 AI 모델이 했고, 인용은 원문으로 다시 확인했다.",
     "Two explanations on the 'Composers and genres' page were corrected; no classification or value changes. The rule for concertos for a few players, described in 1.12.3 as 'nine players or fewer', counts the parts given in the tags, not players (continuo counts as one part, however many play it). The 1.12.3 entry is left as it was and the correction is recorded here. The reason Brandenburg Concerto No. 6 stays a concerto is now the literature rather than 'so that the six stay together': the Neue Bach-Ausgabe puts all six among the orchestral works (Series VII, vol. 2), and the German National Library's work record classes this one as a concerto and a concerto grosso. Some writers describe it as string chamber music with one player to a part, and the page says so. The literature search was done by a separate AI model, and its citations were rechecked against the sources."),
    ("1.13", "2026-11-14", "「음계와 조율」 면에 4절 「선법」을 더했다. 흰 건반에서 시작음만 바꾼 일곱 선법을 건반 그림(온음·반음 표시)으로 보여 주고 12평균율·피타고라스 음률·4분의 1 쉼표 중전음률로 바꿔 들려준다. 같은 으뜸음 D 위에 일곱 선법을 5도 순서로 놓아 줄마다 반음 내려가는 음 하나를 표시하고, 위 줄과 이어 듣게 했다. 「이름의 역사」에서는 클레오니데스 『화성학 입문』(Strunk 영역)의 옥타브 종 이름과 글라레안 『도데카코르돈』(1547) 표제면의 선법 이름을 흰 건반 위에서 맞대어, 같은 이름이 다른 배열을 가리키게 된 것을 보여 준다. 실제 곡의 선법 사용은 DCML 조 표기가 장·단조뿐이라 세지 않았다(「아직 넣지 않은 것」). 수치·지표는 바뀌지 않는다.",
     "A fourth section, 'Modes', on the 'Scales and tuning' page. The seven modes made by changing only the starting white key are drawn on a keyboard with tones and semitones marked, and played in equal temperament, Pythagorean tuning or quarter-comma meantone. The seven modes on one final, D, in the order of fifths mark the one note each row lowers, with the row above playable before it. 'Where the names came from' sets the octave-species names of Cleonides' Harmonic Introduction (tr. Strunk) against the mode names on the title page of Glarean's Dodecachordon (1547) along the white keys, showing how the same names came to stand for different arrangements. How often modes were used in actual pieces is not counted, because the DCML key labels are only major or minor (see 'Not yet included'). No metric or value changes."),
    ("1.14", "2026-11-14", "「음계와 조율」 면에 인도 미분음 자료를 더해 음계가 47개가 되었다. 근대의 22 슈루티 비율을 데발(1910)이 가수의 노래를 재어 정하고 클레먼츠(1913)가 사 = 240 진동수로 실은 표에서 옮겨 그렸다(7의 비 포함). 라가 토디를 연주한 녹음 여섯 계열(가수 3, 루드라 비나 2, 셰나이 1)에서 벨(1988)이 잰 음 위치를 연주자별 표와 평균·표준편차 행으로 실었다(하모니움 조율 실험 2건은 표에만). 가마카의 정밀도는 카르나틱 가수 19명을 잰 비라라가반 외(2018)의 값(머무는 음 약 10센트, 꺾이는 점 표준편차 약 60센트)으로 설명했다. 「아직 넣지 않은 것」 ③을 고쳐 썼다.",
     "Indian microtonal material added to the 'Scales and tuning' page, 47 scales in all. The modern 22-śruti ratios are drawn from the table in which Clements (1913) printed, as vibration numbers with sa = 240, the values Deval (1910) fixed by measuring singers (septimal ratios included). Bel's (1988) measured note positions in six recorded performances of rāg Toḍī (three singers, two rudra vīṇā, one shahnāī) are given as a table by performer and as a row of means and standard deviations (two harmonium-tuning experiments in the table only). The precision of gamakas is described with the values Viraraghavan et al. (2018) measured for nineteen Carnatic singers (about 10 cents for held notes, a standard deviation of about 60 cents at turning points). Item 3 of 'Not yet included' rewritten."),
    ("1.15", "2026-11-14", "「음계와 조율」 인도 미분음 보충. 자이라즈보이·스톤(1963)이 라가 야만을 연주자 여섯의 녹음에서 잰 사–레·레–가·사–가 음정을 표와 점 그림으로 실었다 — 사–가 장3도가 375센트(움라오 칸)에서 439센트(판날랄 고시)까지 64센트 벌어졌고, 두 끝을 단추로 들어 볼 수 있다. 라가 토디의 미♭(가♭)에 대한 이론가들의 값(고스와미 1960의 315센트, 다니엘루 1954의 275센트 — 자이라즈보이 1971, 167쪽 주 2)을 벨(1988)이 잰 값(288~303센트)과 나란히 적었다. 같은 스바라가 라가마다 달리 불리는 예로 코두리 외(2014)의 바르남 28곡(라가 7개, 가수 5명) 분석에서 가(Ga)의 음높이 분포를 네 라가(베가다·모하남·아보기·슈리)로 설명했다. 음계 수와 기존 수치는 바뀌지 않는다.",
     "Supplement to the Indian material on the 'Scales and tuning' page. Jairazbhoy and Stone's (1963) measurements of sa–re, re–ga and sa–ga in rāg Yaman by six performers, as a table and a dot chart: the major third sa–ga spans 64 cents, from 375 (Umrao Khan) to 439 (Pannalal Ghosh), and the two extremes can be played. Theorists' values for the mi♭ (ga♭) of rāg Toḍī (315 cents in Goswami 1960, 275 cents in Daniélou 1954, as cited by Jairazbhoy 1971, p. 167, n. 2) set beside Bel's (1988) measurements (288–303 cents). As an example of one svara sung differently in different rāgas, the pitch distribution of ga in four rāgas (Bēgaḍa, Mōhanaṁ, Ābhōgi, Śrī) from Koduri et al.'s (2014) analysis of 28 varṇams (seven rāgas, five singers). No change in scales or existing values."),
    ("1.16", "2026-11-14", "「음계와 조율」 면 머리에 「지역으로 보기」를 더했다. 국경선 없는 세계 지도(Natural Earth 육지, 이퀄 어스 도법)에 자료가 도시나 장소를 밝힌 음계만 찍었고(카이로·다마스쿠스·족자카르타·수라카르타·자발라 지구, 그리고 고토를 잰 런던), 지역만 밝힌 줄과 장소 없는 이론은 지도 아래에 목록으로 모았다. 음계를 나라가 아니라 여섯 문화권으로 묶었다. 새 값으로 음계마다 평균율과의 거리(첫 음과 옥타브 사이 음들이 가장 가까운 12평균율 음에서 떨어진 센트의 평균, 무작위면 25)를 계산해 지도 색과 지역별 점 그림으로 보였다. 좌표는 위키데이터, 지역 구분은 엮은이. 새 데이터 scales_places.csv.",
     "A 'By region' overview at the head of the 'Scales and tuning' page. A world map without borders (Natural Earth land, Equal Earth projection) shows only the scales whose sources name a city or a site (Cairo, Damascus, Yogyakarta and Surakarta, the Zavala District, and London, where the koto was measured); rows that name only a region, and theory with no place, are listed below the map. Scales are grouped into six cultural regions rather than states. A new value, each scale's distance from equal temperament (the mean distance in cents of the notes between the first note and its octave from the nearest equal-tempered note; 25 for notes at random), colors the map and is plotted by region. Coordinates from Wikidata, regions assigned by the editor. New data file scales_places.csv."),
    ("1.17", "2026-11-15", "그래프 설명을 보강했다. 띠 · 선 그림의 축에 지표 이름과 단위, 값이 크면 무엇을 뜻하는지를 적었다(전에는 r · ratio 같은 기호뿐이었다). 음계 · 지도 · 낭만 · 소나타 · 장르 · 화성 면 머리에 「한눈에 보기」를 두고, 작곡가 면 머리에 그 작곡가의 값으로 채운 요약을 두었으며, 낭만·소나타 면의 띠 그림과 장르·화성·프로필 면의 그림에는 무엇이 보이는지를 자료에서 계산해 적었다. 한국어판 지표 면의 작곡가 이름을 한글로 적었다. 조성 지도의 행 이름을 원자료 파일 ID에서 작품 번호와 악장으로 바꾸고 로마 숫자 읽는 법을 적었다. 템포 여섯 단계에 들어가는 템포어, 통계 용어(z · 주성분 · 적재값 · 부트스트랩) 풀이, 지휘자 세 갈래의 출처, 정기공연이 10건 미만인 시즌에서 선이 튀는 까닭을 적었다. 그림을 고친 곳: 화성 면의 시대별 선이 곡집이 모자라 뺀 구간을 가로질러 이어지던 것을 끊었다. 잘리거나 겹치던 축 이름 · 눈금 · 범례 · 열 머리글을 고쳤다. 선 끝의 이름이 겹치면 순서를 지킨 채 띄웠다. 좁은 화면에서는 넓은 그림을 줄이지 않고 옆으로 넘겨 보게 했다(전에는 일부 그림만 640px로 그렸고 나머지는 글자가 4px로 줄었다). 영어판의 철자를 미국식으로 통일했다(인용한 서지와 옮겨 적은 자료 값은 원문 그대로). 지표 값과 자료 표는 바뀌지 않았다. 데이터 꾸러미 설명 파일(datapackage.json)에서는 판 번호와 날짜, 자료원 설명의 영어 철자가 달라졌다.",
     "Chart explanations filled in. The axes of strip and line charts now carry the metric's name, its unit and what a larger value means (they used to show only a symbol such as r or ratio). The Scales, Map, Romantic, Sonatas, Genres and Harmony pages open with an 'At a glance' box, each composer page opens with a summary filled with that composer's values, and the strip charts of the Romantic and Sonatas pages and the charts of the Genres, Harmony and Profiles pages say what they show, computed from the data. On the Korean metric pages composers' names are in Korean. Rows of the key maps are named by opus number and movement instead of the source file ID, with a note on reading the Roman numerals. The tempo words in the six tempo classes, plain-language notes on the statistical terms (z, principal component, loading, bootstrap), the source of the three groups of conductors, and the reason the line jumps in seasons with fewer than ten subscription performances are now stated. Charts corrected: on the Harmony page the line across periods ran over a period left out for having too few collections; it now breaks there. Axis names, ticks, legends and column heads that were cut off or overlapped are fixed, and names at the ends of lines are moved apart, in order, when they would touch. On narrow screens wide charts are no longer shrunk but scroll sideways (before, only some were drawn at 640px and the rest shrank to 4px text). Spelling on the English pages is now American throughout (cited titles and transcribed data keep their original spelling). No metric value or data table changed; in the data package descriptor (datapackage.json) the version, the date and the spelling of a source description changed."),
    ("1.18", "2026-11-16", "「읽기」 면 2절에 「트랙 길이로 더한 지휘자」를 더했다. bmetr 의 지휘자 36명에 31명(틸레만 · 마젤 · 자발리슈 · 첼리비다케 · 파보 예르비와 「지휘의 계보」 명단의 26명)을 더해, 교향곡 2~8번 2악장 일곱의 길이 지수(메트로놈 이론 길이 ÷ 트랙 길이)를 한 그림에 그렸다. 새 지휘자의 트랙 길이는 MusicBrainz 데이터 덤프(2026-11-14, CC0)에서 가져왔다. 반복 기호가 있는 악장과 피날레는 쓰지 않는다. 같은 36명으로 견주면 길이 지수와 음원 템포의 지휘자 순위 상관은 0.80이다. 일부 교향곡만 있는 지휘자 여섯(정명훈 · 클라이버 · 텐슈테트 · 메타 · 프레빈 · 크나퍼츠부슈)은 그림 밖 표에 MusicBrainz에 있는 녹음 기록을 악단 · 해로 묶어 모두 악장별로 적었다(대표 녹음을 고르지 않는다. 같은 묶음이 같은 공연이라는 뜻은 아니다). 2절 머리에 bpm(1분에 치는 박의 수) 풀이를 더했다. 기존 지표 값은 바뀌지 않았다. 지휘자 이름 「멩엘베르크」를 국립국어원 네덜란드어 표기 용례대로 「멩엘베르흐」로 고쳤다(레퍼토리 지표 면 포함).",
     "Section 2 of the Reading page gains 'Conductors added through track lengths'. To bmetr's 36 conductors it adds 31 (Thielemann, Maazel, Sawallisch, Celibidache, Paavo Järvi and 26 from the conductor-genealogy list) and plots, in one chart, a length index for the seven second movements of Symphonies 2–8 (theoretical duration at the marks ÷ track length). Track lengths for the added conductors come from the MusicBrainz data dump of 2026-11-14 (CC0). Movements with repeat signs and finales are not used. On the same 36 conductors, the length index and the audio tempo rank conductors with a correlation of 0.80. Six conductors with only some of the symphonies (Myung-whun Chung, Carlos Kleiber, Tennstedt, Mehta, Previn, Knappertsbusch) are listed in a table outside the chart with all their MusicBrainz records, grouped by orchestra and year, movement by movement (no representative recording is chosen; a group is not necessarily one concert). A note on bpm (beats per minute) opens section 2. Existing metric values are unchanged. In the Korean edition, Mengelberg's name now follows the National Institute of Korean Language's Dutch example (멩엘베르흐)."),
    ("1.18.1", "2026-11-17", "음악 용어의 첫 풀이를 그 자리에 더했다(7화음 · 부속화음 · 으뜸화음 · 음도 · 센트 · 12평균율 · 순정률 · 피타고라스 음률 · 중전음률 · 선법 · 코랄 · 시즌). 레퍼토리 지표 면의 시즌 표에서 진행 중인 시즌의 줄에 「(진행 중)」을 붙였다. 지표 면의 공식 칸을 문장마다 줄을 나누고, 음표 세는 규칙(두 문장)은 따로 한 줄로 두었다. 「작품·역사」 · 「작곡가와 장르」 면에서 극음악의 색을 초록에서 보라로 바꿨다(실내악의 청록과 가까웠다). 수치는 바뀌지 않았다.",
     "First glosses of music terms where they first appear (seventh chord, applied chord, tonic, scale degree, cent, equal temperament, just intonation, Pythagorean tuning, meantone, mode, chorale, season). In the season tables of the repertoire metrics, the row of the season in progress is marked (in progress). The formula cell of metric pages starts a new line for each sentence, with the note-counting rule (two sentences) on a line of its own. On the Works and history and Composers and genres pages, stage works change from green to purple (green sat too close to the aqua of chamber music). No values change."),
    ("1.19", "2026-11-18", "「악단 비교」 면에 7절 「국내 교향악단의 정기연주회 프로그램」을 더했다. 수원시립교향악단(1982~2024년) · 부천필하모닉오케스트라(2006~2026년) 누리집의 지난 공연 면과 「부산시립교향악단 공연보(1962-2021)」에서 프로그램에 실린 작곡가와 곡목을 옮기고, 서울시립교향악단 공개 자료의 관현악 정기공연과 함께 네 자료가 모두 있는 2009~2021년으로 견줬다. 곡 수를 맞춘 상위 10명 작곡가의 비율, 작곡가별 비율과 코사인 유사도, 자료가 긴 부산시향(1962년부터)과 수원시향(1982년부터)의 10년 단위 표, 자주 실린 작품, 수원시향의 기획 · 특별 공연, 교향악축제 프로그램과 자기 정기연주회의 대조를 실었다. 순위는 매기지 않는다. 수원 · 부천 · 서울은 예고된 프로그램이고 부산은 악단이 펴낸 공연보이며, 실제 연주를 따로 확인한 기록이 아니다. 한계 절은 8절이 되었다. 기존 수치는 바뀌지 않았다.",
     "Added section 7, Korean orchestras' own subscription programs, to the Orchestras page. Composers and works were taken from the past-concert pages of the Suwon Philharmonic (1982–2024) and the Bucheon Philharmonic (2006–2026) and from the Busan Philharmonic's own record book (1962–2021), and compared with the orchestral subscription concerts in the Seoul Philharmonic's public data over 2009–2021, the years all four sources cover: size-matched top-10 share, shares by composer and cosine similarity, tables by decade for the two long series (Busan from 1962, Suwon from 1982), most programmed works, Suwon's planned and special concerts, and Symphony Festival programs set against home programs. No ranking. The Suwon, Bucheon and Seoul data are announced programs and the Busan data the orchestra's own record; none has been checked against what was actually played. Limits are now section 8. Existing values are unchanged."),
    # Kept as an entry of its own so that it does not collide with edits to the entry above; it may be folded into it.
    ("1.19", "2026-11-18", "목차에서 절로 바로 가기. 절이 셋 이상인 면에 절 목록을 두고, 절 제목마다 바로가기 링크를 달았다. 넓은 화면에서는 위쪽 메뉴가 화면에 남는다.",
     "Straight from the contents to a section: a section list on pages with three or more sections, and a link on every section heading. On wide screens the top menu stays on screen."),
    ("1.20", "2026-11-19", "「음계와 조율」 면 3절에 1937년 이집트 카눈 실측을 더해 음계가 49개가 되었다. 모크타르·모샤라파(Nature 140: 548–549)가 조율사 세 사람이 맞춘 카눈의 진동수를 재어 평균한 음 위치 14개와, 그 가운데 라스트 음에서 시작하는 첫째 선법(셋째 음 356센트, 일곱째 음 1047센트)을 실었다. 「아직 넣지 않은 것」에서 이 논문을 빼고 번호를 고쳤다. 기존 음계의 값은 바뀌지 않았다.",
     "The 1937 measurement of an Egyptian qanun added to section 3 of the 'Scales and tuning' page, 49 scales in all: the 14 note positions Mokhtar and Mosharrafa (Nature 140: 548–549) obtained by measuring and averaging a qanun tuned by three tuners, and the first of their modes, starting on the note Rast (third degree 356 cents, seventh 1,047). The paper is removed from 'Not yet included', and that list is renumbered. Existing scale values are unchanged."),
    ("1.21", "2026-11-19", "「음계와 조율」 면에 「먼저 읽기 — 비율로 음을 정하는 법」 절을 1절 앞에 두었다. 진동수의 비와 센트(식과 계산 예), 음정 아홉 개의 순정 · 평균율 값과 평균율로 함께 울릴 때의 맥놀이 수, 배음렬 1~16(그림), 피타고라스 음률 · 삼분손익 · 순정률 · 12평균율의 계산식, 『사기』 「율서」 · 『여씨춘추』 「음률」 원문(독음 · 해석)과 열두 율관 길이 표, 딴이름 한소리(C♯ · D♭)가 두 비율 계산에서 갈리는 값을 실었다. 두 음 이상을 함께 울리는 단추는 1~8배음을 합친 소리를 쓴다(다른 단추의 삼각파는 홀수 배음만 있어 장3도의 맥놀이가 거의 들리지 않는다). 1 · 2절 문단에서 이 절로 링크했다. 「아직 넣지 않은 것」에 실제 악기의 배음을 더했다. 음계와 그 값은 바뀌지 않았다.",
     "A new section, 'Before you start: setting notes by ratio', ahead of section 1 of the 'Scales and tuning' page: frequency ratios and cents (formula and a worked example), just and equal-tempered values of nine intervals with the beats per second of the equal-tempered version, the harmonic series 1-16 (chart), the formulas of Pythagorean tuning, sanfen sunyi, just intonation and equal temperament, the Shiji 'Lüshu' and Lüshi chunqiu 'Yinlü' texts with a table of the twelve pipe lengths, and how the enharmonic pair C♯ / D♭ comes apart in two ratio calculations. In section 2 of the English edition, 'by a third in turn' is now 'by a third' (the steps do not always alternate). Buttons that sound notes together use harmonics 1-8 (the triangle wave of the other buttons has odd harmonics only, so a major third barely beats). Sections 1 and 2 link to it; 'Not yet included' adds harmonics of real instruments. Scales and their values are unchanged."),
    ("1.22", "2026-11-19", "「먼저 읽기」의 음정 표를 고쳤다. 음정을 손으로 고르지 않고, 순정률 장음계 안의 두 음 사이에서 나오는 음정을 모두 모아 반음 크기 열두 가지(증4도·단7도·장7도를 더함)를 기본 줄로, 같은 크기의 다른 비(10/9, 32/27, 27/20, 64/45, 40/27, 27/16, 16/9)를 「다른 비」 줄로, 7배음에서 나오는 7/4를 한 줄 더 실었다. 표는 크기 순으로 놓고, 단순한 비 · 평균율과의 차이 · 맥놀이 순으로 바꾸는 단추를 두었다. 순정 비를 분수와 소수로, 평균율 비를 2^(k/12)와 소수로 나란히 적고, 장음계에서 그 비가 나오는 두 음을 적었다. 한 옥타브를 진동수 비 눈금과 센트 눈금으로 나란히 그린 그림을 더했다(순정 비 점을 누르면 소리가 난다). 다른 절과 음계 값은 바뀌지 않았다.",
     "The interval table of 'Before you start' is rebuilt. The intervals are no longer chosen by hand: every interval between two notes of the just major scale is collected, the twelve sizes (adding the augmented fourth, minor seventh and major seventh) are main rows, other ratios of the same size (10/9, 32/27, 27/20, 64/45, 40/27, 27/16, 16/9) are 'other ratio' rows, and 7/4 from the 7th harmonic is one more row. The table is in order of size, with buttons to reorder it by simplest ratio, distance from equal temperament or beats. Just ratios are given as fraction and decimal beside the equal-tempered 2^(k/12) and its decimal, with the two notes of the major scale each ratio comes from. A new chart sets one octave on a frequency-ratio scale and a cent scale side by side (click a just-ratio dot to hear it). Other sections and scale values are unchanged."),
    ("1.22.1", "2026-11-19", "화면만 고쳤다. 헤더가 화면 위에 붙지 않는 폭(한국어 1,400px, 영어 1,900px 아래)에서 아래로 내려가도 언어를 바꿀 수 있게 오른쪽 아래에 언어 전환 단추를 띄운다. 「먼저 읽기」 음정 표는 「순정 비」 열을 「음정」 바로 뒤로 옮기고, 표를 옆으로 밀어도 두 열이 왼쪽에 남게 했다. 값은 바뀌지 않았다.",
     "Display only. At widths where the header does not stay on screen (below 1,400px in Korean, 1,900px in English) a language switch now floats at the bottom right, so the language can be changed further down the page. In the interval table of 'Before you start' the just-ratio column moves next to the interval name, and both stay at the left when the table is scrolled sideways. No values changed."),
    ("1.22.2", "2026-11-19", "화면만 고쳤다. 「먼저 읽기」 음정 표의 높이를 화면의 80%로 묶고 열 이름 줄을 위에 붙였다. 가로 스크롤 막대가 늘 화면 안에 있어 위쪽 줄에서도 표를 옆으로 밀 수 있다. 값은 바뀌지 않았다.",
     "Display only. The interval table of 'Before you start' is held to 80% of the screen height with its header row fixed at the top, so the horizontal scrollbar is always on screen and the upper rows can be scrolled sideways too. No values changed."),
    ("1.22.3", "2026-11-25", "그래프 설명을 풀어 썼다. 그래프마다 위에 무엇을 그린 그림인지 한 줄을 두고, 아래에 「한눈에」 「그림 보는 법」 「숫자 하나 읽어 보기」 「잘못 읽기 쉬운 것」 「낱말 풀이」를 필요한 만큼 나누어 적었다. 문장 속 수는 그림과 같은 자료에서 계산해 넣었다. 같은 틀로 그리는 그림(지표 면, 작곡가 면, 음계 띠 등)은 틀마다 같은 설명에 그 그림의 값을 끼웠다. 이름만 있던 축 몇 곳(bpm, ×, 코사인, 상위 10명의 몫)에 무엇을 재는지와 어느 쪽이 큰지를 적었다. 그림 앞 단락이나 캡션은 「그림 보는 법」으로 옮겼는데, 대부분 글자 그대로이고 몇 곳은 줄이거나 한 문장을 더했다. 설명 문장은 별도 AI 모델이 자료와 대조했고, 그 지적으로 여러 곳을 바로잡았다 — 공동 1위·꼴찌를 적고(다섯까지는 모두, 여섯 이상이면 이름 셋과 전체 수), 베토벤 템포 차는 악장 끝(코다)에서 잰 값이라고 밝히고, 소프트 페달의 95% 구간(윌슨 구간)과 악단 비교의 재표집 범위를 구별하고, 실측 띠의 표준편차 막대를 초록이라고 바로 적었다. 베토벤 실연 시간 그림의 막대 이름은 「♩=」 대신 「MM=」으로 적는다(표기 숫자가 어느 음표의 박인지는 악장마다 다르고 자료에는 숫자만 있다). A음 그림의 굵은 선은 점이 5개 미만인 구간에서 끊었다. 두 번째 대조의 지적으로 실연 시간 그림의 이론 시간 계산(구간마다 첫째 괄호 마디를 빼고 더한다), 페달 비율의 분모(파일마다 잰 뒤 더한다), 여성 작곡가 점유율 가운데 값의 분모, 실측 띠 본문의 막대 색(초록), 점 그림의 겹침 설명, Ellis 표 II 에 관한 서술을 고쳤다. 세 번째 대조의 지적으로 ASAP 자료의 출처를 MAESTRO 와 이어진 파일(e-콩쿠르 녹음)과 출처를 따로 확인하지 않은 파일로 나눠 적고, 페달 지표가 쓰는 파일 범위(정렬과 상관없이 456파일·359녹음)를 출처 단락에 바로 적고, 여성 작곡가 점유율의 세 값을 각각의 식으로 적었다. 네 번째 대조의 지적으로 출처 단락 첫 문장을 456파일 전체의 소개로 하고 박 단위 지표가 쓰는 444파일을 따로 적었으며, 359녹음을 세는 방법(같은 MAESTRO 경로는 합치고 경로가 없는 파일은 하나를 한 건으로)과 MAESTRO 의 출처(Hawthorne 외 2019)를 적고, 읽기용 판의 템포 산포 문장을 변동계수의 가운데 값으로 바꿨다. 실연 시간 그림은 막대 이름이 길어져 0 축과 막대 폭이 조금 옮겨졌고(값은 그대로), 접은 풀이의 제목에 쓰는 스타일을 더했다. 데이터 값과 판정 규칙은 바뀌지 않았다.",
     "Chart notes written out. Every chart has a line above saying what it draws, and below it, as needed, In short, How the chart works, Reading one value, Easy to misread and Terms. The numbers in these sentences are computed from the same data as the chart. Charts drawn from one template (metric pages, composer pages, scale rulers and others) share one set of notes with that chart's values filled in. A few axes that carried only a symbol (bpm, ×, cosine, top-ten share) now say what they measure and which way is more. Paragraphs and captions that stood before a chart moved into How the chart works, mostly word for word, a few shortened or given one more sentence. The notes were checked against the data by a separate AI model, and several were corrected on its findings: tied highs and lows are named (all of them up to five; with six or more, three names and the number of the rest), the Beethoven tempo difference is said to be measured at the end of the movement (the coda), the 95% interval of the soft pedal (a Wilson interval) is told apart from the resampling range on the orchestra page, and the standard-deviation bars of the measured rulers are called green, as drawn. The bar labels of the Beethoven duration chart read 'MM=' instead of '♩=' (which note value the number counts differs by movement, and the data hold the number only). The thick line of the a′ chart now breaks at bins with fewer than five dots. On a second check, the notes were corrected for the theoretical time of the duration chart (section by section, first-ending bars left out), the denominator of the pedal share (measured per file, then added up), the denominator of the middle value of the women composers' share, the color of the bars in the text of the measured rulers (green), the description of overlap in dot charts, and what is said of Ellis's Table II. After the third check, the ASAP source is described as files linked to MAESTRO (e-Competition recordings) and files whose source was not checked, the source paragraph states the files the pedal metrics use (all 456 files, 359 recordings, aligned or not), and the three values of the women composers' share each have their own formula. After the fourth check the source paragraph opens with all 456 files and states the 444 used by beat-level metrics separately, says how the 359 recordings are counted (files sharing a MAESTRO path are joined, each file without one is one recording) and cites MAESTRO (Hawthorne et al. 2019), and the reading edition states the tempo spread as the middle coefficient of variation. In the duration chart the longer bar labels move the zero axis and the bar widths slightly (values unchanged), and a style for the headings of folded notes was added. No data value or rule changed."),
    ("1.23", "2026-12-19", "「카네기홀」 면을 신설했다. 뉴욕 카네기홀이 공개한 공연 기록(CC0, 1891~2026년, 공연 64,855건)으로 한 공연장에서 무엇이 공연되었는지를 10년 단위로 센다: 공연의 종류, 작곡가 쏠림(곡 수를 맞춘 상위 열 명의 몫), 공연 당시 살아 있던 작곡가의 몫, 연주된 곡의 나이, 그리고 뉴욕 필 공연 기록과의 비교(표). 기록 번호로 미루어 보면 옛 공연이 목록에 나중에 보태져, 연대별 공연 수의 변화는 무대의 변화로 읽지 않는다. 집계 표 25개와 받은 원자료 파일 83개의 SHA-256 해시 목록을 데이터 면에 실었고, 원 기록은 다시 싣지 않는다. 메뉴 항목이 하나 늘어 머리글이 화면에 남는 폭을 다시 쟀다(한국어 1,460px 이상, 영어 1,980px 이상). 다른 면의 값과 글은 바뀌지 않았다.",
     "New page: Carnegie Hall. The hall's public performance records (CC0, 1891-2026, 64,855 events) are used to count, decade by decade, what was put on at one concert hall: the kinds of event, concentration on a few composers (the top-ten share at equal numbers of works), the share of composers alive at the time, the age of the works, and a comparison with the New York Philharmonic performance history (a table). Judging by record numbers, old events were added to the record later, so changes in the number of events per decade are not read as changes on the stage. The 25 aggregate tables and a list of SHA-256 hashes of the 83 downloaded files are on the data page; the raw records are not republished. With one more menu entry, the width from which the header stays on screen was measured again (1,460px in Korean, 1,980px in English). No value or text on any other page changed."),
    ("1.24", "2026-12-19", "「카네기홀」 면에 6절 「홀별로, 그리고 누가 연 공연인가」를 더했다. 2026년 12월 19일에 따로 받은 홀 · 장르 · 주최의 이름과 출연 악단 기록(모두 CC0)을 썼다. 공연 기록은 11월 19일 판 그대로다. 6절은 본홀 · 리사이틀홀 · 잰클홀의 연대별 공연 수와 뒤늦게 등록된 몫, 공연 종류, 작곡가 쏠림, 곡의 나이를 나란히 두고, 1961년 이후 고전음악 공연을 카네기홀 주최와 그 밖 주최로 나누어 작곡가 쏠림을 견준다. 뒤늦게 등록된 몫이 홀마다 크게 달라 홀 사이에는 추세 판정을 하지 않는다. 5절은 뉴욕 필 공연을 가려내는 단서에 출연 악단 기록을 더해 셋으로 했다. 뉴욕 필 공연이 5,028건에서 5,083건으로, 뉴욕 필 기록과 날짜가 겹치는 몫이 98.0%에서 98.8%로 바뀌었고, 코사인 값은 소수 셋째 자리에서 움직였으나 「참고값보다 낮은가」의 답과 값을 싣는 연대는 그대로다. 1.23 의 두 단서 값은 데이터 면에 참고로 남겼다. 장르 칸의 번호가 이름으로 확인되어(33번 = opera) 「확인 전」 표시를 걷었고, 고전음악 공연의 범위는 바뀌지 않았다. 2~4절의 값은 바뀌지 않았다. 자료와 한계 절은 7절, 방법 절은 8절이 되었다. 집계 표 9개를 더해 34개가 되었고, 받은 원자료 파일 목록은 89개가 되었다. 다른 면의 값과 글은 바뀌지 않았다.",
     "Carnegie Hall page: new section 6, By room, and by presenter. It uses the names of rooms, genres and presenters and the orchestra records (all CC0) looked up separately on December 19, 2026; the event records are those of November 19. Section 6 sets side by side, for the main hall, the recital hall and Zankel Hall, the events per decade and the share registered late, the kinds of event, concentration on a few composers and the age of the works, and compares concentration at classical events from 1961 on between the hall's own presentations and other presenters. The share of events registered late differs widely between rooms, so no trend is judged between them. Section 5 now picks out the New York Philharmonic's events by three clues, the orchestra record added. The Philharmonic events went from 5,028 to 5,083 and the share of dates shared with the Philharmonic's archive from 98.0% to 98.8%; the cosines moved in the third decimal place, while the answers to \"below the reference?\" and the decades shown stayed the same. The two-clue values of 1.23 are kept on the data page for reference. The genre numbers are now confirmed by name (33 = opera), so the \"not yet confirmed\" notes are gone; the range of classical events did not change. Sections 2 to 4 did not change. The data and limits section is now section 7, the method section 8. Nine aggregate tables were added, 34 in all, and the list of downloaded files now has 89 entries. No value or text on any other page changed."),
    ("1.24.1", "2026-12-20", "낱말 풀이를 넓혔다. 근음 · 전위 · 감7화음 · 종지(정격 · 반종지 · 변격 · 위종지) · 국소 조 · 이명동음 · 반음계와 온음계 · 셈여림 · 음가 · 4분음표 · 코다 · 통주저음, 그리고 표준편차 · 변동계수 · 순위 상관 · 피어슨 상관 · 백분위 · 로그 값을 그 말을 쓰는 면에서 풀었다. 지표 면과 작곡가 면에만 있던 낱말 풀이를 주제 면(화성 · 지도 · 낭만 · 소나타 · 읽기 · 카네기홀 등)에도 붙였다. 로마 숫자 화음 이름(으뜸화음 · 버금딸림화음 · 딸림화음), 자리바꿈의 첫째 · 둘째 · 셋째, 중앙값 · 사분위 풀이도 그 말을 쓰는 주제 면에 붙였다. 면이 이미 제 말로 풀어 둔 낱말은 대부분 거듭 풀지 않는다(첫 면에는 풀이를 두지 않고, 방법 면은 풀이를 맨 끝에 둔다). 한국어 면에 영어로 남아 있던 표 머리(작곡가 면의 「share」, 연주 지표 면의 Piece · perf. · tempo (median) · Conductor · Style · Rec. · rectified · Movement 등, 방법 면의 대조 표, 데이터 면의 File · rows)를 한국어로 바꾸고, 지휘자 표의 양식 칸을 다른 표와 같은 이름(낭만파 · 시대연주 영향 · 시대연주, 영어판은 HIP-influenced · HIP)으로 적었다. 완전 정격 종지 정의에 PAC 의 원말과, 주석 기준대로 베이스와 위 성부가 모두 으뜸음으로 끝난다는 조건을 적었다. 반음계 비율 정의의 「임시표가 붙는 음」을 「대개 임시표로 표시되는 음」으로 고쳤다(같은 마디에서 앞의 임시표가 계속 유효하면 다시 적지 않아도 된다). 「지역 조」와 「국소 조」로 갈려 있던 local key 의 이름을 「국소 조」로 맞췄다. 그림과 표의 값은 그대로다.",
     "More terms explained: root, inversion, diminished seventh, cadence (authentic, half, plagal, deceptive), local key, enharmonic, chromatic and diatonic, dynamics, note value, quarter note, coda and basso continuo, and standard deviation, coefficient of variation, rank and Pearson correlation, percentile and logarithm, on the pages that use them. The term notes that metric and composer pages had now also appear on the topic pages (Harmony, Map, Romantic, Sonatas, Reading, Carnegie Hall and others); Roman-numeral chord names (tonic, subdominant, dominant), the three inversions, median and quartiles are also explained on the topic pages that use them; a term the page already explains in its own words is mostly not explained again (the home page carries no term notes, and the method page has them at the end). In the conductor table of the coda-tempo page the style column now uses the same names as the other tables (HIP-influenced, HIP), the PAC definition spells out the abbreviation and, as the annotation standard does, requires both bass and top voice to end on the tonic; and the chromatic-ratio definition now says such notes are usually marked with an accidental (within a bar an earlier accidental may stay in force without being written again). The Korean pages' table headers left in English were translated. No value in any chart or table changed."),
    ("1.25", "2026-12-26", "「누가 어떤 작곡가를 골랐나」 면을 신설했다. 작곡가의 순위를 매긴 목록 아홉 개를 만든 방식(작곡가들의 투표, 한두 사람의 판단, 참고 자료로 한 계산, 공연 기록에서 센 수)와 함께 나란히 놓고, 하나의 순위로 합치지 않는다. 어느 목록에서든 10위 안에 든 작곡가가 목록마다 몇 위인지를 한 그림과 표에 두고, 같은 종류의 목록끼리 상위 열 명이 얼마나 겹치고 순서가 얼마나 뒤집히는지를 센다. 청취자의 작품 투표(영국 Classic FM, KBS 클래식 FM)는 1위 곡의 작곡가와 순위표에 가장 많이 오른 작곡가를 짝지어 보인다. 청취자와 관객에게 작곡가를 직접 물은 조사 넷(다섯 칸)은 아홉 목록과 따로 한 표에 두었다. 남이 만든 목록은 30위까지만 옮겼다.",
     "New page: Who picked which composers. Nine lists that rank composers are set side by side with how each was made (a vote among composers, the judgment of one or two people, a computation from reference works, a count from performance records) and are not blended into one ranking. A chart and a table show where every composer in the first ten of any list stands in each list, and lists of one kind are compared by how far their first ten names overlap and how often the order is reversed. Listeners' votes for works (Classic FM in Britain, KBS Classic FM in Korea) are shown as the composer of the top piece next to the composer with most entries. Five columns from four surveys that asked listeners and concert-goers to name composers are set in a table of their own, apart from the nine lists. Other people's lists are copied to place 30 at most."),
    ("1.25.1", "2026-12-26", "「누가 어떤 작곡가를 골랐나」 면 2절의 그림과 표에 「줄 순서」 고르기를 넣었다. 목록 하나를 고르면 작곡가 25명의 줄이 그 목록의 순위 순으로 다시 놓이고, 그림에서는 그 목록의 표시만 진하게 보인다. 처음 순서는 전과 같이 가나다순이다. 수치는 바뀌지 않았다.",
     "Section 2 of 'Who picked which composers' gains a 'Row order' menu for the chart and the table. Picking a list puts the 25 composers' rows in the order of that list, and the chart draws only that list's marks at full strength. The starting order is alphabetical, as before. No figure has changed."),
    ("1.25.2", BUILD_DATE, "「누가 어떤 작곡가를 골랐나」 면 2절의 「줄 순서」를 손봤다. 목록을 골랐을 때 표 머리의 다른 묶음 이름에 배경색이 들던 것을 바로잡았다. 순위를 적지 못한 작곡가를 알리는 문장은 그 목록의 칸에 실제로 적힌 말(「없음」 또는 「10위 밖」)만 든다. 스크립트가 꺼진 화면에서는 고르기 상자와 그 안내 문장이 보이지 않는다. 수치와 줄 순서는 바뀌지 않았다.",
     "Section 2 of 'Who picked which composers': fixes to the 'Row order' menu. Picking a list no longer tints the name of another group in the table head. The sentence about composers without a place now names only the wording that list's column has ('absent' or 'not in the 10'). Without scripts the menu and the sentence about it are not shown. No figure and no row order has changed."),
]

# categorical palette (validated reference palette, slots 1-3), light/dark
PAL = {"light": ["#2a78d6", "#eb6834", "#1baf7a"], "dark": ["#3987e5", "#d95926", "#199e70"]}
COMPOSER_COLOR = {"Bach": 0, "Beethoven": 1, "Mozart": 2}
COMPOSERS = ["Bach", "Beethoven", "Mozart"]
PTYPE_COLOR = {"Romantic": 1, "HI influence": 2, "HI": 0}
# 1.17: where the three groups of conductors come from (the legend used to give the names only)
PTYPE_NOTE = {
    "ko": "<p class='src'>지휘자의 세 갈래는 원자료(Martín-Castro & Ucar 2020의 bmetr 꾸러미, 녹음 표의 ptype 칸)에 적힌 분류를 그대로 썼다. 시대연주는 작곡 당시의 악기와 연주 관행을 따르려는 연주이고(historically informed performance), 시대연주 영향은 원자료가 「그 영향 아래」라고 적은 갈래다.</p>",
    "en": "<p class='src'>The three groups of conductors are the classification given in the source data (the bmetr package of Martín-Castro & Ucar 2020, column ptype of its table of recordings). HIP: historically informed performance (period instruments and practice); HIP-influenced: 'under HI influence' in the source.</p>",
}
# Korean forms (Korean orthography for loanwords) for the top-50 NY Phil composers; others stay in the archive's spelling
KO_NAME = {
    "Beethoven, Ludwig van": "베토벤", "Wagner, Richard": "바그너", "Mozart, Wolfgang Amadeus": "모차르트", "Tchaikovsky, Pyotr Ilyich": "차이콥스키",
    "Brahms, Johannes": "브람스", "Strauss, Richard": "리하르트 슈트라우스", "Bach, Johann Sebastian": "바흐", "Dvorak, Antonín": "드보르자크",
    "Mendelssohn, Felix": "멘델스존", "Ravel, Maurice": "라벨", "Schubert, Franz": "슈베르트", "Stravinsky, Igor": "스트라빈스키",
    "Berlioz, Hector": "베를리오즈", "Debussy, Claude": "드뷔시", "Schumann, Robert": "슈만", "Haydn, Franz Joseph": "하이든",
    "Prokofiev, Sergei": "프로코피예프", "Liszt, Franz": "리스트", "Weber, Carl Maria von": "베버", "Sibelius, Jean": "시벨리우스",
    "Mahler, Gustav": "말러", "Strauss, Johann, II": "요한 슈트라우스 2세", "Saint-Saens [Saint-Saëns], Camille": "생상스", "Gershwin, George": "거슈윈",
    "Copland, Aaron": "코플런드", "Bernstein, Leonard": "번스타인", "Rachmaninoff, Sergei": "라흐마니노프", "Handel, George Frideric": "헨델",
    "Shostakovich, Dmitri": "쇼스타코비치", "Rimsky-Korsakov, Nikolai": "림스키코르사코프", "Bartok [Bartók], Béla": "버르토크", "Rossini, Gioachino": "로시니",
    "Verdi, Giuseppe": "베르디", "Musorgsky, Modest": "무소륵스키", "Chopin, Frédéric": "쇼팽", "Bizet, Georges": "비제",
    "Bruckner, Anton": "브루크너", "Grieg, Edvard": "그리그", "Elgar, Sir Edward": "엘가", "Franck, César": "프랑크",
    "Barber, Samuel": "바버", "Falla, Manuel de": "파야", "Smetana, Bedrich": "스메타나", "Ives, Charles": "아이브스",
    "Respighi, Ottorino": "레스피기", "Vivaldi, Antonio": "비발디", "Sousa, John Philip": "수자", "Bruch, Max": "브루흐",
    "Hindemith, Paul": "힌데미트", "Britten, Benjamin": "브리튼",
}
FLAG_LABEL = {
    "ko": {"person": "작곡가", "traditional": "전승곡", "anthem": "국가(國歌)", "unattributed": "작곡가 미상", "non_work": "작품 아님", "multiple": "공동·복합 표기"},
    "en": {"person": "composer", "traditional": "traditional", "anthem": "anthem", "unattributed": "unattributed", "non_work": "not a work", "multiple": "joint credit"},
}


def ordinal(n: int) -> str:
    n = int(n)
    suf = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suf}"


def slug(name: str) -> str:
    import re
    import unicodedata
    s = unicodedata.normalize("NFKD", re.sub(r"\[.*?\]", "", name)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

T = {
    "ko": dict(
        site="서양 고전 음악 메트릭스", tagline="악보와 연주를 숫자로 읽는다 — 바흐·베토벤·모차르트와 뉴욕 필 180년",
        nav_home="홈", nav_metrics="지표", nav_composers="작곡가", nav_history="작품·역사", nav_orch="악단 비교", nav_carnegie="카네기홀", nav_rankings="순위 목록", nav_harmony="화성의 역사", nav_scales="음계와 조율", nav_sonatas="건반 소나타", nav_romantic="낭만기 소품", nav_map="곡 지도", nav_genres="작곡가와 장르", nav_profiles="음 분포·화음 진행", nav_reading="읽기용 판", nav_data="데이터", nav_method="방법·출처", lang_other="English",
        season="시즌", all_concerts="전체", subscription="정기공연만", v10="1.0 단위", coverage="생몰년 확인", lower="하한", upper="상한",
        perf_u1="작품 연주", perf_u2="전곡 연주", excerpt="발췌 비율", first="첫 시즌", last="마지막 시즌", n_seasons="연주된 시즌 수", born="출생", died="사망",
        rank="순위", category="구분", peak="최고 점유 시즌", top_works="많이 연주된 작품", decade_rank="10년 단위 순위", programs="프로그램",
        layer="층", definition="정의", formula="공식", reading="읽는 법", caveat="한계", source="자료원", unit="단위",
        table="표", download="CSV 내려받기", n="표본", median="중앙값", q1="1사분위", q3="3사분위", min="최소", max="최대",
        collection="모음", composer="작곡가", movements="악장 수", by_collection="모음별 분포", top="상위", bottom="하위",
        all_rows="전체 행", ranking="순위표", license="라이선스", cite="인용", built="생성일", version="판", hub="공개 자료 전체",
        coll={"chorales": "코랄", "english_french_suites": "영국·프랑스 모음곡", "solo_violin_cello_flute": "무반주 바이올린·첼로·플루트",
              "piano_sonatas": "피아노 소나타", "string_quartets": "현악4중주", "chorales_kern370": "코랄(Humdrum)"},
        ptype={"Romantic": "낭만파", "HI influence": "시대연주 영향", "HI": "시대연주"},
        dist_caption="점 하나가 악장 하나. 세로선은 모음의 중앙값.",
        metric_list="지표 목록", search="필터", work="작품", mvt="악장", year="연도", bars="마디", no_harm="(화성 주석 없는 모음은 비어 있다)",
    ),
    "en": dict(
        site="Classical Music Metrics", tagline="Reading scores and performances as numbers — Bach, Beethoven, Mozart and 180 years of the New York Philharmonic",
        nav_home="Home", nav_metrics="Metrics", nav_composers="Composers", nav_history="Works & history", nav_orch="Orchestras", nav_carnegie="Carnegie Hall", nav_rankings="Ranking lists", nav_harmony="Harmony", nav_scales="Scales", nav_sonatas="Keyboard sonatas", nav_romantic="Romantic pieces", nav_map="Piece map", nav_genres="Composers & genres", nav_profiles="Pitch classes & progressions", nav_reading="Reading edition", nav_data="Data", nav_method="Method & sources", lang_other="한국어",
        season="Season", all_concerts="all", subscription="subscription only", v10="1.0 unit", coverage="dated", lower="lower", upper="upper",
        perf_u1="work perf.", perf_u2="complete perf.", excerpt="excerpt share", first="first season", last="last season", n_seasons="seasons played", born="born", died="died",
        rank="rank", category="type", peak="peak season", top_works="Most performed works", decade_rank="Rank by decade", programs="programs",
        layer="Layer", definition="Definition", formula="Formula", reading="How to read it", caveat="Caveats", source="Source", unit="Unit",
        table="Table", download="Download CSV", n="n", median="median", q1="Q1", q3="Q3", min="min", max="max",
        collection="Collection", composer="Composer", movements="movements", by_collection="Distribution by collection", top="Top", bottom="Bottom",
        all_rows="All rows", ranking="Ranking", license="License", cite="Citation", built="Built", version="Version", hub="All public materials",
        coll={"chorales": "Chorales", "english_french_suites": "English and French Suites", "solo_violin_cello_flute": "Solo violin, cello and flute",
              "piano_sonatas": "Piano sonatas", "string_quartets": "String quartets", "chorales_kern370": "Chorales (Humdrum)"},
        ptype={"Romantic": "Romantic", "HI influence": "HIP-influenced", "HI": "HIP"},
        dist_caption="One dot per movement. Vertical bar = collection median.",
        metric_list="All metrics", search="Filter", work="Work", mvt="Movement", year="Year", bars="Bars", no_harm="(blank for collections without harmony annotations)",
    ),
}

CSS = """
/* layout: one quiet column, serif display over sans body; low-saturation slate accent with a sand secondary */
:root{color-scheme:light;
  --bg:#f8f7f4;--bg2:#efede8;--card:#ffffff;--line:#dedbd3;--line2:#ebe8e1;
  --fg:#1d1f24;--fg2:#5a5e68;--fg3:#8a8e98;
  --accent:#3f6a9e;--accent2:#b5833f;
  --s1:#3a6fb0;--s2:#b5833f;--s3:#7f63ad;--s4:var(--fg3);--grid:#e6e3dc;
  --shadow:0 1px 2px rgba(30,32,40,.05),0 6px 18px rgba(30,32,40,.05);
  --display:"Noto Serif KR","Source Serif 4",Georgia,"Times New Roman",serif;
  --body:"Noto Sans KR",-apple-system,"Segoe UI","Apple SD Gothic Neo",Roboto,sans-serif}
@media(prefers-color-scheme:dark){:root:not([data-theme="light"]){color-scheme:dark;
  --bg:#1b1c1f;--bg2:#222326;--card:#232428;--line:#34363c;--line2:#2b2d32;
  --fg:#ebe9e4;--fg2:#b3b1aa;--fg3:#80827f;
  --accent:#7ea4d6;--accent2:#d1a35f;
  --s1:#5a8ccf;--s2:#b5863a;--s3:#9078c4;--grid:#2e3035;
  --shadow:0 1px 2px rgba(0,0,0,.3),0 8px 20px rgba(0,0,0,.25)}}
:root[data-theme="dark"]{color-scheme:dark;
  --bg:#1b1c1f;--bg2:#222326;--card:#232428;--line:#34363c;--line2:#2b2d32;
  --fg:#ebe9e4;--fg2:#b3b1aa;--fg3:#80827f;
  --accent:#7ea4d6;--accent2:#d1a35f;
  --s1:#5a8ccf;--s2:#b5863a;--s3:#9078c4;--grid:#2e3035;
  --shadow:0 1px 2px rgba(0,0,0,.3),0 8px 20px rgba(0,0,0,.25)}
*{box-sizing:border-box}html,body{max-width:100%;overflow-x:hidden}
body{margin:0;font:16px/1.7 var(--body);background:var(--bg);color:var(--fg);overflow-wrap:anywhere;-webkit-font-smoothing:antialiased}
a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline;text-underline-offset:3px}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
header{position:sticky;top:0;z-index:5;background:color-mix(in srgb,var(--bg) 88%,transparent);backdrop-filter:blur(8px);border-bottom:1px solid var(--line);padding:.55rem 1.1rem;display:flex;gap:1.4rem;align-items:center;flex-wrap:wrap}
header .brand{font-family:var(--display);font-weight:600;font-size:1.05rem;color:var(--fg);letter-spacing:-.01em}
header nav{display:flex;gap:1rem;flex-wrap:wrap}header nav a{color:var(--fg2);font-size:.92rem;padding:.2rem 0;border-bottom:2px solid transparent}
header nav a:hover{text-decoration:none;color:var(--fg)}header nav a.on{color:var(--fg);border-bottom-color:var(--accent2)}
header .right{margin-left:auto;display:flex;gap:.6rem;align-items:center}
header .hub{display:inline-flex;align-items:center;gap:.42rem;height:30px;padding:0 .8rem;border:1px solid var(--line);border-radius:999px;background:var(--card);color:var(--fg);font-size:.84rem;font-weight:600;white-space:nowrap;text-decoration:none;transition:border-color .15s,color .15s,background .15s}header .hub::before{content:"";width:.72em;height:.72em;flex:none;background:linear-gradient(var(--accent),var(--accent)) 0 0/42% 42% no-repeat,linear-gradient(var(--accent),var(--accent)) 100% 0/42% 42% no-repeat,linear-gradient(var(--accent),var(--accent)) 0 100%/42% 42% no-repeat,linear-gradient(var(--accent),var(--accent)) 100% 100%/42% 42% no-repeat}header .hub:hover{border-color:var(--accent);color:var(--accent);background:var(--bg2)}
header .lang{font-size:.88rem;color:var(--fg2);border:1px solid var(--line);border-radius:999px;padding:.15rem .7rem}header .lang:hover{text-decoration:none;color:var(--fg);border-color:var(--fg3)}
.theme{border:1px solid var(--line);background:transparent;color:var(--fg2);border-radius:999px;width:30px;height:30px;cursor:pointer;font-size:.9rem;line-height:1;padding:0}.theme:hover{color:var(--fg);border-color:var(--fg3)}
main{max-width:1060px;margin:0 auto;padding:1.6rem 1.1rem 4rem;min-width:0}
h1{font-family:var(--display);font-weight:600;font-size:clamp(1.6rem,3.2vw,2.2rem);line-height:1.25;letter-spacing:-.015em;margin:.3rem 0 .5rem;text-wrap:balance}
h2{font-family:var(--display);font-weight:600;font-size:1.3rem;line-height:1.3;margin:2.4rem 0 .8rem;padding-bottom:.35rem;border-bottom:1px solid var(--line);text-wrap:balance}
h3{font-size:1.02rem;margin:1.4rem 0 .4rem}
.eyebrow{display:flex;gap:.5rem;flex-wrap:wrap;margin-bottom:.4rem}
.tag{display:inline-block;font-size:.74rem;letter-spacing:.04em;padding:.1rem .55rem;border-radius:999px;color:var(--fg2);background:var(--bg2);border:1px solid var(--line2)}
.tag.layer{color:var(--accent);border-color:color-mix(in srgb,var(--accent) 35%,transparent);background:color-mix(in srgb,var(--accent) 9%,transparent)}
.lead{color:var(--fg2);font-size:1.05rem;max-width:70ch;margin:0 0 1.2rem}
.hero{padding:.6rem 0 1.4rem;border-bottom:1px solid var(--line);margin-bottom:1.4rem}
.hero h1{font-size:clamp(1.9rem,4vw,2.7rem)}.hero .lead{font-size:1.12rem}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(235px,1fr));gap:.8rem;margin:.9rem 0 1.4rem}
.card{display:block;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:.85rem 1rem .9rem;box-shadow:var(--shadow);color:var(--fg);transition:transform .15s,border-color .15s}
a.card:hover{text-decoration:none;transform:translateY(-2px);border-color:var(--fg3)}
.card b{display:block;margin-bottom:.25rem;font-size:.98rem;color:var(--accent)}.card small{color:var(--fg2);font-size:.86rem;line-height:1.5;display:block}
.card.layer-A{border-top:3px solid var(--s1)}.card.layer-C{border-top:3px solid var(--s2)}.card.layer-D{border-top:3px solid var(--s3)}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:.8rem;margin:1.2rem 0 1.6rem}
.stat{display:block;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:1rem 1.1rem;box-shadow:var(--shadow);color:var(--fg)}
.stat .n{font-family:var(--display);font-size:2rem;font-weight:600;line-height:1.1;letter-spacing:-.02em;font-variant-numeric:tabular-nums}
.stat small{display:block;color:var(--fg2);margin-top:.35rem;font-size:.86rem;line-height:1.45}
a.stat:hover{text-decoration:none;border-color:var(--fg3)}
:lang(ko) p,:lang(ko) li,:lang(ko) .lead,:lang(ko) .glance dd,:lang(ko) .spec dd,:lang(ko) .card small,:lang(ko) figcaption,:lang(ko) .box{word-break:keep-all;overflow-wrap:anywhere}
.glance{border-left:4px solid var(--accent);background:var(--bg2);border-radius:0 10px 10px 0;padding:.8rem 1.1rem;margin:.6rem 0 1.1rem;max-width:78ch}.glance-h{margin:0 0 .4rem;font-size:.82rem;font-weight:600;letter-spacing:.04em;color:var(--fg2)}.glance dl{margin:0;display:grid;grid-template-columns:auto 1fr;gap:.35rem 1rem}.glance dt{color:var(--fg2);font-size:.9rem;white-space:nowrap}.glance dd{margin:0}
.spec{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:1rem 1.2rem;margin:1rem 0 1.4rem;box-shadow:var(--shadow)}
dl{display:grid;grid-template-columns:max-content 1fr;gap:.55rem 1.4rem;margin:0}dt{color:var(--fg3);font-size:.82rem;letter-spacing:.04em;text-transform:uppercase;padding-top:.15rem}dd{margin:0;min-width:0}
dd.formula{font-family:ui-monospace,"SF Mono",Consolas,"Noto Sans KR",monospace;font-size:.9rem;background:var(--bg2);border-radius:6px;padding:.45rem .65rem;line-height:1.6}
dd.formula span{display:block}dd.formula span+span{margin-top:.25rem}dd.formula .fr{font-family:var(--body);font-size:.88rem}dd.formula .fn{color:var(--fg2)}
@media(max-width:640px){dl{grid-template-columns:1fr}dt{margin-top:.5rem}}
table{border-collapse:collapse;width:100%;font-size:.9rem;margin:.6rem 0}
th,td{border-bottom:1px solid var(--line2);padding:.42rem .6rem;text-align:left;vertical-align:top}
thead th{color:var(--fg2);font-weight:600;font-size:.82rem;letter-spacing:.02em;cursor:pointer;white-space:nowrap;border-bottom:1px solid var(--line)}
thead th:hover{color:var(--fg)}tbody tr:nth-child(even){background:color-mix(in srgb,var(--bg2) 55%,transparent)}tbody tr:hover{background:var(--bg2)}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}td.nw{white-space:nowrap;font-variant-numeric:tabular-nums}td:first-child{white-space:nowrap}
.wrap{overflow-x:auto;border:1px solid var(--line);border-radius:10px;background:var(--card);padding:0 .3rem;margin:.6rem 0 1rem}.wrap table{margin:0}
/* narrow screens: table text breaks between words, never inside one; a long text column keeps a minimum width and the box scrolls sideways */
.wrap th,.wrap td{overflow-wrap:normal;word-break:normal}:lang(ko) .wrap td{word-break:keep-all}td.long{min-width:11em}
figure{margin:1.2rem 0;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:1rem 1rem .8rem;box-shadow:var(--shadow)}
figcaption{font-size:.86rem;color:var(--fg2);margin-top:.5rem;line-height:1.5}
svg{max-width:100%;height:auto;display:block}svg text{font-family:var(--body);font-size:11px}svg text:not([fill]),svg text[fill="var(--fg3)"]{fill:var(--fg2)}svg .ax{stroke:var(--line)}svg .grid{stroke:var(--grid)}
.legend span.hollow::before{display:none}.legend{display:flex;gap:1.1rem;font-size:.86rem;color:var(--fg2);flex-wrap:wrap;margin:.2rem 0 .4rem}.legend span::before{content:"";display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:.4rem;vertical-align:-1px;background:var(--c)}
.note{background:color-mix(in srgb,var(--accent) 7%,var(--card));border:1px solid color-mix(in srgb,var(--accent) 25%,var(--line));border-left:4px solid var(--accent);border-radius:8px;padding:.7rem 1rem;margin:1.2rem 0;font-size:.95rem}
.prose p,.prose ul,.prose .note,.prose .lead{max-width:72ch}.prose p{margin:.8rem 0}.prose ul{padding-left:1.2rem}.prose li{margin:.3rem 0}
.src{color:var(--fg2);font-size:.92rem}.files a{display:inline-block;font-size:.85rem;background:var(--bg2);border:1px solid var(--line2);border-radius:6px;padding:.15rem .55rem;margin:.2rem .3rem .2rem 0;color:var(--fg2)}.files a:hover{color:var(--fg);text-decoration:none;border-color:var(--fg3)}
footer{border-top:1px solid var(--line);color:var(--fg3);font-size:.82rem;padding:1.2rem;text-align:center}
.filter{margin:.5rem 0}.filter input{padding:.4rem .7rem;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--fg);width:min(100%,340px);font:inherit;font-size:.9rem}
.filter input:focus{border-color:var(--accent);outline:none;box-shadow:0 0 0 3px color-mix(in srgb,var(--accent) 20%,transparent)}
.links{display:flex;gap:1.2rem;flex-wrap:wrap;margin-top:2rem;font-size:.95rem}
/* narrow screens: 900-wide charts keep a minimum width inside a sideways-scrolling figure, labels a little larger */
/* 2026-12-19: wide charts keep their own size at every screen width and scroll sideways when the column is narrower (it was narrow screens only, so wider screens drew chart text below 10px) */
.sx{overflow-x:auto;-webkit-overflow-scrolling:touch}.sx>svg{min-width:calc(var(--vw)*1px);max-width:none}
@media(max-width:640px){svg[viewBox^="0 0 440 "] text{font-size:13px}}
@media(prefers-reduced-motion:reduce){.card,a.card:hover{transition:none;transform:none}}
"""

JS = """
(function(){var k="cmm-theme",r=document.documentElement,b=document.getElementById("theme");function ap(v){if(v)r.setAttribute("data-theme",v);else r.removeAttribute("data-theme");if(b)b.textContent=v==="dark"?"\u263E":v==="light"?"\u2600":"\u25D1"}var cur=localStorage.getItem(k)||"";ap(cur);if(b)b.addEventListener("click",function(){cur=cur===""?"light":cur==="light"?"dark":"";if(cur)localStorage.setItem(k,cur);else localStorage.removeItem(k);ap(cur)})})();
document.querySelectorAll('table.sort').forEach(function(t){
  var ths=t.querySelectorAll('th');ths.forEach(function(th,i){th.addEventListener('click',function(){
    var rows=Array.from(t.tBodies[0].rows),asc=th.dataset.asc!=='1';th.dataset.asc=asc?'1':'0';
    rows.sort(function(a,b){var x=a.cells[i].dataset.v||a.cells[i].textContent,y=b.cells[i].dataset.v||b.cells[i].textContent;
      var nx=parseFloat(x),ny=parseFloat(y);if(!isNaN(nx)&&!isNaN(ny))return asc?nx-ny:ny-nx;return asc?x.localeCompare(y):y.localeCompare(x)});
    rows.forEach(function(r){t.tBodies[0].appendChild(r)})})})});
document.querySelectorAll('.filter input').forEach(function(inp){inp.addEventListener('input',function(){
  var q=inp.value.toLowerCase(),t=document.getElementById(inp.dataset.target);
  Array.from(t.tBodies[0].rows).forEach(function(r){r.style.display=r.textContent.toLowerCase().indexOf(q)>=0?'':'none'})})});
"""


def esc(s) -> str:
    return html.escape("" if s is None or (isinstance(s, float) and math.isnan(s)) else str(s))


MINUS = "\u2212"  # displayed negatives use the minus sign; data-v attributes and CSVs keep ASCII


FORMULA_MATH = ("/", "=", "Σ", "×", "−", "≥", "²", "log", "|")


def formula_html(text: str, lang: str) -> str:
    """1.18.1: the formula cell, one sentence per line. Sentences that carry an expression stay in the monospace face,
    rule sentences are set in the body face, and the common note rule (registry.NOTE_RULE) gets its own labeled line.
    Only the layout changes; the text is the registry's, word for word."""
    rule = registry.NOTE_RULE[lang]
    has_rule = rule in text
    main = text.replace(rule, "").strip() if has_rule else text.strip()
    out = []
    for sent in re.split(r"(?<=\.)\s+(?=\S)", main):
        cls = "fx" if any(ch in sent for ch in FORMULA_MATH) else "fr"
        out.append(f"<span class='{cls}'>{esc(sent)}</span>")
    if has_rule:
        out.append(f"<span class='fr fn'>{'음표 세는 규칙: ' if lang == 'ko' else 'Counting notes: '}{esc(rule)}</span>")
    return "".join(out)


TERM_GLOSS = {  # 1.18.1: first gloss of a music term, placed under the lead of each metric page that uses it
    # 1.24.1: more music and statistics terms; topic pages get the same paragraph (page(), under the lead or the 'At a glance' box)
    "ko": [("코랄", "「코랄」은 루터교 회중 찬송가와 그 선율이다. 이 사이트의 바흐 코랄은 그 선율에 네 성부(소프라노·알토·테너·베이스) 화성을 붙인 짧은 곡이다."),
           ("시즌", "「시즌」은 악단의 한 해 공연 주기다. 보통 가을에 시작해 이듬해까지 이어지므로 「2025–26」처럼 두 해로 적는다."),
           ("근음", "「근음」(밑음)은 화음을 3도씩(음계에서 한 음씩 건너뛰며) 쌓아 놓았을 때 맨 아래가 되는 음으로, 화음의 이름이 된다(도·미·솔 화음의 도). 실제로 맨 아래에서 울리는 음과 다를 수 있다."),
           ("전위", "「전위」(자리바꿈)는 근음이 아닌 음을 베이스(맨 아래 음)에 둔 화음이다. 베이스에 3음이 오면 첫째, 5음이면 둘째, 7음이면 셋째 자리바꿈이다."),
           ("감7화음", "「감7화음」은 단3도(반음 셋)를 세 번 쌓은 네 음 화음이다(시·레·파·라♭)."),
           ("딸림화음", "로마 숫자는 그 조의 몇째 음 위에 쌓은 화음인지를 가리킨다(대문자는 장3화음, 소문자는 단3화음). 장조에서 「으뜸화음」(I)은 첫째 음, 「버금딸림화음」(IV)은 넷째 음, 「딸림화음」(V)은 다섯째 음 위의 화음이고, 단조에서는 흔히 i · iv · V 로 적는다."),
           ("종지", "「종지」는 악구를 끝맺는 화음 진행이다. 딸림화음에서 으뜸화음으로 가는 것(장조 V–I, 단조 V–i)을 「정격 종지」라 하고, 그 끝에서 베이스와 위 성부가 모두 으뜸음에 닿으면 「완전 정격 종지」(PAC)다."),
           ("위종지", "「반종지」는 딸림화음에서 멈추는 종지, 「변격」 종지는 버금딸림화음(IV)에서 으뜸화음으로 가는 종지, 「위종지」는 딸림화음 뒤에 으뜸화음 대신 다른 화음이 오는 종지다."),
           ("국소 조", "「국소 조」(local key)는 주석자가 그 대목의 화음을 읽는 기준으로 삼은 조다. 악장의 으뜸조와 같을 수도 있고, 잠깐 다른 조를 강조하는 대목은 흔히 국소 조를 그대로 둔 채 따로 표시한다."),
           ("이명동음", "「이명동음」(딴이름 한소리)은 이름은 다르지만 12평균율에서 높이가 같은 음이다(올림 다 C♯과 내림 라 D♭)."),
           ("반음계", "반음계 비율에서 「반음계」 음은 그 마디의 조표가 정하는 일곱 음 밖의 음이다(단조에서 반음 올린 이끎음도 여기에 든다). 그 일곱 음 안의 음은 「온음계」 음이다."),
           ("셈여림", "「셈여림」은 소리를 여리게 또는 세게 내는 정도다."),
           ("음가", "「음가」는 음표가 나타내는 소리의 길이다(온음표·2분음표·4분음표 등)."),
           ("4분음표", "「4분음표」는 온음표 길이의 4분의 1인 음표다. 악보 지표에서 음표와 화음의 길이는 4분음표를 1로 센다(8분음표는 0.5). 악구와 악장의 길이는 마디로 센다."),
           ("코다", "「코다」는 곡이나 악장의 주요 부분 뒤에 덧붙는 끝맺음 부분이다. 이 사이트의 코다 템포는 녹음 끝 무렵 한 구간에서 잰 추정치로, 형식상 코다인지를 따로 가리지 않았다."),
           ("통주저음", "「통주저음」(바소 콘티누오)은 바로크 음악의 반주 방식으로, 적어 둔 베이스 선율 위에 건반악기 등이 화음을 채워 넣는다."),
           ("중앙값", fig_notes.MEDIAN_TERM["ko"].replace("중앙값 — ", "「중앙값」은 ", 1)),
           ("사분위", fig_notes.QUART_TERM["ko"].replace("1사분위·3사분위 — ", "「1사분위」·「3사분위」는 ", 1)),
           ("표준편차", "「표준편차」는 값들이 평균에서 얼마나 떨어져 흩어져 있는가를 나타내는 수다."),
           ("변동계수", "「변동계수」는 표준편차를 평균으로 나눈 값으로, 평균이 다른 것끼리 흩어진 정도를 견줄 때 쓴다."),
           ("순위 상관", "「순위 상관」(스피어먼)은 두 값으로 각각 줄을 세웠을 때 그 순서가 얼마나 같은지를 −1~1로 나타낸 값이다. 1이면 순서가 같고, −1이면 정반대다. 0에 가까우면 한쪽이 커질 때 다른 쪽이 꾸준히 커지거나 작아지는 경향이 약하다."),
           ("피어슨", "「피어슨 상관」은 두 값이 한 직선을 따라 함께 움직이는 정도를 −1~1로 나타낸 값이다."),
           ("백분위", "「백분위」는 값을 크기 순으로 늘어놓았을 때 아래에서 몇 %째 자리에 오는 값이다. 2.5~97.5 백분위 사이에 대략 가운데 95%가 들어간다."),
           ("길이(로그)", "「길이(로그)」는 길이 자체가 아니라 그 로그 값을 썼다는 뜻이다. 그러면 두 배 차이가 길든 짧든 같은 간격이 된다.")],
    "en": [("chorale", "A chorale is a Lutheran congregational hymn and its tune; the Bach chorales on this site are short four-part (soprano, alto, tenor, bass) harmonizations of such tunes."),
           ("season", "A season is the yearly cycle of an orchestra's concerts; it usually starts in the fall and runs into the next year, hence labels such as 2025–26."),
           ("root", "The root of a chord is the note it is built up from in thirds (skipping every other note of the scale) and named after (C in C–E–G); it need not be the lowest note sounding."),
           ("inversion", "An inversion puts a note other than the root in the bass (the lowest note): the third in the bass makes a first inversion, the fifth a second, the seventh a third."),
           ("diminished seventh", "A diminished seventh chord stacks three minor thirds (three semitones each), four notes in all (B–D–F–A♭)."),
           ("dominant", "Roman numerals name a chord by the scale degree it is built on (upper case a major triad, lower case a minor one): in a major key I, the tonic, is on the first degree, IV, the subdominant, on the fourth and V, the dominant, on the fifth; in a minor key they are usually written i, iv, V."),
           ("cadence", "A cadence is a chord progression that closes a phrase; one that goes from the dominant to the tonic (V–I in major, V–i in minor) is an authentic cadence, and a perfect authentic cadence (PAC) when bass and top voice both end on the tonic."),
           ("deceptive", "A half cadence stops on the dominant, a plagal cadence goes from the subdominant (IV) to the tonic, and a deceptive cadence follows the dominant with a chord other than the tonic."),
           ("local key", "A local key is the key the annotator reads a passage's chords in. It may be the home key of the movement; a passage that briefly stresses another key is usually marked separately while the local key stays as it is."),
           ("enharmonic", "Enharmonic notes have different names but the same pitch in twelve-tone equal temperament (C♯ and D♭)."),
           ("chromatic", "In the chromatic ratio, a chromatic note lies outside the seven notes set by the key signature in force in that bar (the raised leading note of a minor key counts as one); the seven notes are the diatonic ones."),
           ("dynamics", "Dynamics are how soft or loud the notes are played."),
           ("note value", "A note value is the length a note stands for (whole note, half note, quarter note and so on)."),
           ("quarter note", "A quarter note lasts a quarter of a whole note; in the score metrics the lengths of notes and chords count a quarter note as 1 (an eighth note is 0.5), while phrases and movements are measured in bars."),
           ("coda", "A coda is a closing section added after the main body of a piece or movement; the coda tempo on this site is an estimate from one stretch near the end of a recording, not a judgement of where the formal coda starts."),
           ("continuo", "Basso continuo is the Baroque way of accompanying: keyboard and other players fill in chords above a written bass line."),
           ("median", fig_notes.MEDIAN_TERM["en"].replace("Median — ", "The median is ", 1)),
           ("quartile", fig_notes.QUART_TERM["en"].replace("First and third quartile — ", "The first and third quartiles are ", 1)),
           ("standard deviation", "The standard deviation (SD) measures how far values typically spread from their mean."),
           ("coefficient of variation", "The coefficient of variation (CV) is the standard deviation divided by the mean, used to compare spread between things with different means."),
           ("rank correlation", "A rank correlation (Spearman) says how alike two orderings are, from −1 to 1: 1 is the same order, −1 the reverse; near 0, there is little tendency for one to rise or fall steadily as the other rises."),
           ("pearson", "A Pearson correlation says how closely two values move together along a straight line, from −1 to 1."),
           ("percentile", "A percentile is the value a given percentage of the way up the ordered values; roughly the middle 95% lies between the 2.5th and 97.5th percentiles."),
           ("length (log)", "Length (log) means the logarithm of the length was used, so that doubling is the same step whether a movement is long or short.")],
}
# 1.24.1: a gloss is left out where the page already explains the term in its own words
TERM_SKIP = {
    "ko": {"딸림화음": ["국소 조의 로마 숫자"], "전위": ["근음이 아닌 음이 베이스", "근음이 아닌 음을 베이스"], "코다": ["끝부분(코다)"], "순위 상관": ["두 줄 세우기가", "순서가 얼마나 같은지"],
           "코랄": ["루터교 찬송가 선율에 네 성부"], "시즌": ["한 해 공연 주기"], "표준편차": ["있는가(표준편차)"],
           "반음계": ["조표에 들어 있지 않은 음", "반음계(조표 밖 음)", "아르키타스"], "변동계수": ["표준편차 ÷ 평균", "÷ 평균(변동계수)"],
           "중앙값": ["한가운데 값", "가운데 값(중앙값)", "가운데 두 값의 평균"], "사분위": ["4분의 1, 4분의 3 되는 자리", "(1사분위~3사분위)"]},
    "en": {"dominant": ["5 the dominant"], "inversion": ["other than the root in the bass", "other than its root in the bass"], "coda": ["closing section (coda)", "(the coda)"],
           "rank correlation": ["how alike the two orderings", "how alike two orderings"], "chorale": ["four-part harmonizations of lutheran hymn", "four-part setting of a lutheran hymn"],
           "season": ["yearly cycle of concerts"], "standard deviation": ["mean (standard deviation)"], "chromatic": ["not in the key signature", "outside the key signature", "archytas"],
           "coefficient of variation": ["standard deviation ÷ mean", "standard deviation / mean", "(sd ÷ mean)", "(the coefficient of variation)"],
           "median": ["the middle value when", "the mean of the two middle"], "quartile": ["a quarter and three quarters of the way up", "(first to third quartile)"]},
}
# 1.24.1 v1: other spellings that call for the same gloss (the first term of an entry is its key)
TERM_ALSO = {
    "ko": {"근음": ["밑음"], "반음계": ["온음계"], "딸림화음": ["로마 숫자", "로마숫자"]},
    "en": {"enharmonic": ["enharmonically"], "chromatic": ["chromatically", "diatonic"], "quarter note": ["quarter-note"],
           "diminished seventh": ["diminished-seventh"], "length (log)": ["log movement length"], "standard deviation": ["sd"],
           "coefficient of variation": ["cv"], "dominant": ["roman numeral", "roman-numeral"]},
}


def term_gloss(body_html: str, lang: str) -> str:
    """The glosses of TERM_GLOSS whose term occurs in the page text (tags stripped), as one small paragraph."""
    # prose only: tables (work titles such as Franck's organ chorales), links (file names such as
    # tchaikovsky_seasons) and scripts are left out; English terms must be whole words
    prose = re.sub(r"<(table|script|style|a)\b.*?</\1>", " ", body_html, flags=re.S)
    prose = prose.replace("The Seasons", " ")  # 1.18.1 r2: Tchaikovsky's The Seasons is a work title, not an orchestra season
    text = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", prose)))
    low = text.lower()
    if lang == "ko":
        text = text.replace("코다이", " ")   # Kodály is not a coda

    def used(term):
        forms = [term] + TERM_ALSO[lang].get(term, [])
        if lang == "en":
            return any(re.search(rf"\b{re.escape(f)}s?\b", low) for f in forms)
        return any(f in text for f in forms)

    def explained(term, g):
        head = g.split("「", 1)[1].split("」")[0] if lang == "ko" and "「" in g else None
        if head and re.search(rf"「{re.escape(head)}」[은는이가(]", text):   # the page already has 「term」은 ... (v2: not 「term」로 in the edition notes)
            return True
        return any(ph.lower() in low for ph in TERM_SKIP[lang].get(term, []))
    hits = [g for term, g in TERM_GLOSS[lang] if used(term) and not explained(term, g)]
    return f"<p class='src terms'>{'낱말 풀이: ' if lang == 'ko' else 'Terms: '}{esc(' '.join(hits))}</p>" if hits else ""


def with_terms(body: str, lang: str, at_end: bool = False) -> str:
    """1.24.1: the term paragraph on a topic page, after the lead (and the 'At a glance' box when it follows the lead)."""
    if "class='src terms'" in body:
        return body
    g = term_gloss(body, lang)
    if not g:
        return body
    if at_end:
        return body + g
    m = re.search(r"<p class='lead'>.*?</p>(</div>)?", body, flags=re.S) or re.search(r"</h1>(\s*<p\b[^>]*>.*?</p>)?", body, flags=re.S)
    if not m:
        return g + body
    i = m.end()
    if body.startswith("<aside class='glance'>", i):
        i = body.index("</aside>", i) + len("</aside>")
    return body[:i] + g + body[i:]


def minus(s: str) -> str:
    """Hyphen-minus in front of a number -> minus sign (U+2212). Only for numbers this code formats."""
    return re.sub(r"(?<![\w.])-(?=\d)", MINUS, s)


def fmt(v, spec) -> str:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return ""
    try:
        return minus(format(v, spec))
    except Exception:
        return str(v)


CAP_U1U2 = {"ko": '완결 시즌별. 두 선 모두 그 시즌의 작품 연주 전체를 분모로 한다 — 위 선은 이 작곡가의 작품 연주, 아래 선은 그중 전곡 연주(악장 표시 없는 연주)의 몫이다. 두 선의 간격이 그 시즌 전체에서 이 작곡가의 발췌 연주가 차지한 몫이다.',
            "en": "Completed seasons. Both lines use the season's total work performances as denominator: the upper line is this composer's work performances, the lower line the part of them that are complete (no movement named). The gap is this composer's excerpts as a share of the whole season."}


_SC_KEEP = ("n", "r")  # statistical symbols stay lower case


def _cap(m):
    txt = m.group(2)
    word = re.match(r"[^<\s(]*", txt).group(0)
    if word in _SC_KEEP or txt.startswith("a′"):
        return m.group(0)
    return m.group(1) + txt[:1].upper() + txt[1:]


def sentence_case_labels(html: str) -> str:
    """English pages: table headers, legend entries and definition terms start with a capital (sentence case)."""
    html = re.sub(r"(<th\b[^>]*>)([a-z][^<]*)", _cap, html)
    html = re.sub(r"(<dt>)([a-z][^<]*)", _cap, html)
    return re.sub(r'<div class="legend">.*?</div>', lambda b: re.sub(r"(<span\b[^>]*>)([a-z][^<]*)", _cap, b.group(0)), html, flags=re.S)




CSS += ' main.wide{max-width:1300px} .crumbs{font-size:.84rem;color:var(--fg3);margin:-.4rem 0 .9rem} .crumbs .sep{margin:0 .25rem} .crumbs [aria-current]{color:var(--fg2)} .leaf{display:grid;grid-template-columns:220px minmax(0,1fr);gap:2rem;align-items:start} .sibs{position:sticky;top:4.2rem;max-height:calc(100vh - 5rem);overflow:auto;font-size:.84rem;border-right:1px solid var(--line);padding-right:.8rem} .sibs ol,.sibs-m ol{list-style:none;margin:.2rem 0 .8rem;padding:0} .sibs li a,.sibs-m li a{display:block;padding:.18rem .4rem;border-radius:6px;color:var(--fg2)} .sibs li a:hover,.sibs-m li a:hover{background:var(--bg2);text-decoration:none} .sibs a[aria-current],.sibs-m a[aria-current]{background:var(--bg2);color:var(--fg);font-weight:600} .sibs summary,.sibs-m summary{cursor:pointer;font-weight:600;color:var(--fg);margin:.3rem 0} .sibs .sg{font-weight:600;margin:.2rem 0} .sibs-m{display:none;border:1px solid var(--line);border-radius:10px;padding:.4rem .8rem;margin:0 0 1rem;font-size:.9rem} .pn{display:flex;justify-content:space-between;gap:1rem;flex-wrap:wrap;border-top:1px solid var(--line);margin-top:2.4rem;padding-top:1rem;font-size:.92rem} .pn a[rel=next]{margin-left:auto;text-align:right} .pn small{display:block;color:var(--fg3)} @media(max-width:860px){.leaf{display:block}.sibs{display:none}.sibs-m{display:block}} @media print{.crumbs,.sibs,.sibs-m,.pn{display:none}.leaf{display:block}}'
CSS += fig_notes.CSS
JS += ';document.addEventListener("keydown",function(e){if(e.altKey||e.ctrlKey||e.metaKey||e.shiftKey)return;var t=e.target;if(t&&t.closest&&t.closest("input,textarea,select,[contenteditable]"))return;var a=null;if(e.key==="ArrowLeft")a=document.querySelector("a[rel=prev]");else if(e.key==="ArrowRight")a=document.querySelector("a[rel=next]");if(a){location.href=a.href}});var sb=document.querySelector(".sibs"),cu=sb&&sb.querySelector("a[aria-current]");if(cu){sb.scrollTop=cu.offsetTop-sb.clientHeight/2}'

LEAF_T = {"ko": dict(crumbs="위치", sibs="같은 계열", others="이 계열의 다른 면", pn="이전·다음", prev="이전", next="다음", next_group="다음 계열"),
          "en": dict(crumbs="Breadcrumb", sibs="In this series", others="Other pages in this series", pn="Previous and next", prev="Previous", next="Next", next_group="Next series")}


def leaf_html(lang, leaf, body):
    """Breadcrumb, same-series list (sidebar on wide screens, collapsed box on narrow ones) and previous/next links.
    leaf = dict(crumbs=[(label, href)...], groups=[(group label, [(label, href), ...]), ...], cur=href of this page)."""
    L = LEAF_T[lang]
    flat = [(lab, href, gi, glab) for gi, (glab, items) in enumerate(leaf["groups"]) for lab, href in items]
    idx = next(i for i, x in enumerate(flat) if x[1] == leaf["cur"])
    cur_g = flat[idx][2]
    crumbs = " <span class='sep' aria-hidden='true'>›</span> ".join(f'<a href="{h}">{esc(l)}</a>' for l, h in leaf["crumbs"])
    crumbs += f" <span class='sep' aria-hidden='true'>›</span> <span aria-current='page'>{esc(flat[idx][0])}</span>"

    def lists():
        out = []
        many = len(leaf["groups"]) > 1
        for gi, (glab, items) in enumerate(leaf["groups"]):
            lis = "".join(f'<li><a href="{h}"' + (' aria-current="page"' if h == leaf["cur"] else "") + f'>{esc(l)}</a></li>' for l, h in items)
            if many:
                out.append(f'<details{" open" if gi == cur_g else ""}><summary>{esc(glab)} <small>({len(items)})</small></summary><ol>{lis}</ol></details>')
            else:
                out.append(f'<p class="sg">{esc(glab)} <small>({len(items)})</small></p><ol>{lis}</ol>')
        return "".join(out)

    side = f'<aside class="sibs"><nav aria-label="{L["sibs"]}">{lists()}</nav></aside>'
    mobile = f'<details class="sibs-m"><summary>{L["others"]} ({sum(len(i) for _, i in leaf["groups"])})</summary><nav aria-label="{L["sibs"]}">{lists()}</nav></details>'
    pn = []
    if idx > 0:
        p = flat[idx - 1]
        pn.append(f'<a rel="prev" href="{p[1]}">← {esc(p[0])}</a>')
    if idx + 1 < len(flat):
        n = flat[idx + 1]
        note = f'<small>{L["next_group"]}: {esc(n[3])}</small> ' if n[2] != cur_g else ""
        pn.append(f'<a rel="next" href="{n[1]}">{note}{esc(n[0])} →</a>')
    pnav = f'<nav class="pn" aria-label="{L["pn"]}">{"".join(pn)}</nav>'
    return (f'<nav class="crumbs" aria-label="{L["crumbs"]}">{crumbs}</nav><div class="leaf">{side}<div class="leafbody">{mobile}'
            f'{body}{pnav}</div></div>')



def metric_leaf(lang, mid):
    t = T[lang]
    groups = [(LAYERS[lay][lang], [(m[lang]["name"], f'{m["id"]}.html') for m in METRICS if m["layer"] == lay]) for lay in ("A", "C", "D")]
    return dict(crumbs=[(t["nav_home"], "../index.html"), (t["nav_metrics"], "index.html")], cur=f"{mid}.html", groups=[g for g in groups if g[1]])


_WIDE_SVG = re.compile(r"""<svg\b[^>]*\bviewBox=(["'])0 0 (\d+)(?:\.\d+)? [^"']*\1[^>]*>.*?</svg>""", re.S)


def wrap_wide_svgs(body: str) -> str:
    """Put every chart at least 500 units wide in a <div class="sx"> that carries the width (1.17). On a narrow screen the
    stylesheet lets that box scroll sideways and draws the chart at its own size, so the text is the size it was laid out for
    (11px) and nothing in the chart moves; before, only charts inside <figure> with a 900-unit viewBox were treated (drawn at
    640px with 13px text, which made labels collide), and the rest shrank to 4px. On wider screens the box changes nothing."""
    def one(m):
        w = int(m.group(2))
        return f'<div class="sx" style="--vw:{w}">{m.group(0)}</div>' if w >= 500 else m.group(0)
    return _WIDE_SVG.sub(one, body)


# 1.19: from which width the header stays on screen. The rule is the narrowest width at which the header is two lines
# or fewer. With seventeen menu entries (1.25) that is 1,512px in Korean (site_nav.STICKY_FROM = 1536) and 2,056px in English,
# whose entries are longer (with fifteen entries: about 1,380px and 1,880px). Measure again when the menu changes.
NAV_FROM_EN = 2080


def nav_assets(lang: str) -> tuple[str, str]:
    """Navigation stylesheet and script for one language (the English pages take the wider threshold)."""
    css, js = site_nav.NAV_CSS, site_nav.NAV_JS
    if lang == "en":
        a, b = f"@media(min-width:{site_nav.STICKY_FROM}px)", f"SF={site_nav.STICKY_FROM},"
        if css.count(a) != 1 or js.count(b) != 1:
            raise SystemExit("site_nav: the width from which the header stays is not where build_site expects it")
        css, js = css.replace(a, f"@media(min-width:{NAV_FROM_EN}px)"), js.replace(b, f"SF={NAV_FROM_EN},")
    return css, js


def page(lang: str, title: str, body: str, depth: int = 1, desc: str = "", active: str = "", leaf=None) -> str:
    nav_css, nav_js = nav_assets(lang)
    if not leaf and active not in ("metrics", "composers", "home"):   # 1.24.1: topic pages explain the terms they use (metric and composer pages do it themselves)
        body = with_terms(body, lang, at_end=(active == "method"))   # v1: the method page is a long reference; its term list goes last
    # 1.19: every section heading has an id (section_ids.py, the same in both languages) and a link to itself
    body = section_ids.add_ids(body, lang, active, title)
    if leaf:   # 1.4: breadcrumb, same-series list and previous/next on metric and composer pages
        body = leaf_html(lang, leaf, body)
    t = T[lang]
    if lang == "en":
        body = sentence_case_labels(body)
    body = wrap_wide_svgs(body)
    body, _sections = site_nav.anchor_html(body, lang, title)
    if not leaf:  # 1.19: a section list on pages with three or more sections (metric and composer pages keep their series list)
        body = site_nav.with_toc(body, site_nav.page_toc(lang, _sections), lang)
    root = "../" * depth
    other = "en" if lang == "ko" else "ko"
    hub_path = "" if lang == "ko" else "en/"
    # 1.17.1: works and people first (history, genres, orchestras), then tuning and harmony, then the score studies
    nav = [("home", f"{root}{lang}/index.html", t["nav_home"]),
           ("metrics", f"{root}{lang}/metrics/index.html", t["nav_metrics"]),
           ("composers", f"{root}{lang}/composers/index.html", t["nav_composers"]),
           ("history", f"{root}{lang}/history.html", t["nav_history"]),
           ("genres", f"{root}{lang}/genres.html", t["nav_genres"]),
           ("orchestras", f"{root}{lang}/orchestras.html", t["nav_orch"]),
           ("carnegie", f"{root}{lang}/carnegie.html", t["nav_carnegie"]),
           ("rankings", f"{root}{lang}/rankings.html", t["nav_rankings"]),   # 1.25
           ("scales", f"{root}{lang}/scales.html", t["nav_scales"]),
           ("harmony", f"{root}{lang}/harmony.html", t["nav_harmony"]),
           ("sonatas", f"{root}{lang}/sonatas.html", t["nav_sonatas"]),
           ("romantic", f"{root}{lang}/romantic.html", t["nav_romantic"]),
           ("map", f"{root}{lang}/map.html", t["nav_map"]),
           ("profiles", f"{root}{lang}/profiles.html", t["nav_profiles"]),
           ("reading", f"{root}{lang}/reading.html", t["nav_reading"]),
           ("data", f"{root}{lang}/data.html", t["nav_data"]),
           ("method", f"{root}{lang}/method.html", t["nav_method"])]
    on_attr = ' class="on"'
    navh = "".join(f'<a href="{h}"{on_attr if k == active else ""}>{n}</a>' for k, h, n in nav)
    return f"""<!DOCTYPE html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} — {t['site']}</title><meta name="description" content="{esc(desc or t['tagline'])}">
<script>(function(){{var q=new URLSearchParams(location.search).get("theme");if(q==="light"||q==="dark"){{localStorage.setItem("cmm-theme",q)}}else if(q==="auto"){{localStorage.removeItem("cmm-theme")}}var v=localStorage.getItem("cmm-theme");if(v)document.documentElement.setAttribute("data-theme",v)}})();</script>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700&family=Noto+Serif+KR:wght@600&display=swap" rel="stylesheet">
<style>{CSS}{nav_css}</style></head><body>
<header><a class="brand" href="{root}{lang}/index.html">{t['site']}</a>
<nav>{navh}</nav>
<div class="right"><a class="hub" href="https://bowonkwon.github.io/{'' if lang == 'ko' else 'en/'}">{'공개 자료 허브' if lang == 'ko' else 'All public materials'}</a><button id="theme" class="theme" type="button" aria-label="{'테마' if lang == 'ko' else 'Theme'}">\u25D1</button><a class="lang" href="{root}{other}/index.html">{t['lang_other']}</a></div></header>
<main{' class="wide"' if leaf else ''}>{body}</main>
<footer>{t['site']} · {t['version']} {VERSION} · {t['built']} {BUILD_DATE} · <a href="{REPO}">GitHub</a> · {t['hub']} <a href="https://bowonkwon.github.io/{hub_path}">bowonkwon.github.io</a></footer>
<script>{JS}{nav_js}</script></body></html>"""


# ----------------------------------------------------------------- SVG charts

def nice_ticks(lo: float, hi: float, n: int = 5) -> list[float]:
    span = hi - lo
    if span <= 0:
        return [lo]
    raw = span / n
    mag = 10 ** math.floor(math.log10(raw))
    step = min((m * mag for m in (1, 2, 2.5, 5, 10)), key=lambda st: abs(st - raw))
    start = math.floor(lo / step) * step
    ticks, v = [], start
    while v <= hi + step * 1e-9:
        if v >= lo - step * 1e-9:
            ticks.append(round(v, 10))
        v += step
    return ticks

def svg_strip(groups: list[tuple[str, list[float], int]], spec: str, width=900, row_h=34, label_w=230, xlabel="", med_label="median") -> str:
    """Horizontal strip plot: one row per group, dots jittered vertically, median bar (tooltip word in the page language)."""
    vals = [v for _, vs, _ in groups for v in vs if not math.isnan(v)]
    if not vals:
        return ""
    lo, hi = min(vals), max(vals)
    if hi == lo:
        hi = lo + 1
    pad = (hi - lo) * 0.04
    lo, hi = lo - pad, hi + pad
    pw = width - label_w - 30
    h = row_h * len(groups) + 46   # 1.17: six more units below, so that the axis name (with brackets and commas) is not cut at the bottom edge

    def x(v):
        return label_w + (v - lo) / (hi - lo) * pw

    out = [f'<svg viewBox="0 0 {width} {h}" role="img" aria-label="strip plot">']
    # grid: 5 ticks
    for v in nice_ticks(lo, hi):
        out.append(f'<line class="grid" x1="{x(v):.1f}" y1="8" x2="{x(v):.1f}" y2="{h-36}"/>')
        out.append(f'<text x="{x(v):.1f}" y="{h-24}" text-anchor="middle">{fmt(v, spec)}</text>')
    if xlabel:
        out.append(f'<text x="{label_w+pw/2:.0f}" y="{h-7}" text-anchor="middle">{esc(xlabel)}</text>')
    import random
    rnd = random.Random(7)
    for gi, (name, vs, ci) in enumerate(groups):
        cy = 20 + gi * row_h
        out.append(f'<text x="{label_w-8}" y="{cy+4}" text-anchor="end">{esc(name)}</text>')
        col = f"var(--s{ci+1})"
        vs2 = [v for v in vs if not math.isnan(v)]
        for v in vs2:
            jy = cy + rnd.uniform(-row_h * 0.3, row_h * 0.3)
            out.append(f'<circle cx="{x(v):.1f}" cy="{jy:.1f}" r="3.4" fill="{col}" fill-opacity=".6" stroke="var(--card)" stroke-width="1"><title>{fmt(v, spec)}</title></circle>')
        if vs2:
            sv, mid = sorted(vs2), len(vs2) // 2
            med = sv[mid] if len(sv) % 2 else (sv[mid - 1] + sv[mid]) / 2
            out.append(f'<rect x="{x(med)-1.5:.1f}" y="{cy-row_h*0.42:.1f}" width="3" height="{row_h*0.84:.1f}" fill="var(--fg)" rx="1.5"><title>{esc(med_label)} {fmt(med, takeaways.stat_spec(med, spec))}</title></rect>')
    out.append("</svg>")
    return "".join(out)


def svg_lines(series: list[tuple[str, list[tuple[float, float]], int]], spec: str, width=900, height=320, ylabel="", xfmt="d", end_labels=True) -> str:
    xs = [p[0] for _, pts, _ in series for p in pts]
    ys = [p[1] for _, pts, _ in series for p in pts if not math.isnan(p[1])]
    if not xs or not ys:
        return ""
    x0, x1, y0, y1 = min(xs), max(xs), 0.0, max(ys) * 1.05
    L, R, Tp, B = 60, (90 if len(series) > 1 else 20), 22, 36   # 1.17: room for the axis name above the plot
    pw, ph = width - L - R, height - Tp - B

    def X(v):
        return L + (v - x0) / (x1 - x0) * pw

    def Y(v):
        return Tp + ph - (v - y0) / (y1 - y0) * ph

    out = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="line chart">']
    for v in nice_ticks(y0, y1):
        out.append(f'<line class="grid" x1="{L}" y1="{Y(v):.1f}" x2="{width-R}" y2="{Y(v):.1f}"/><text x="{L-6}" y="{Y(v)+4:.1f}" text-anchor="end">{fmt(v, spec)}</text>')
    step = max(1, int((x1 - x0) / 8 / 10) * 10)
    xv = int(math.ceil(x0 / step) * step)
    while xv <= x1:
        out.append(f'<text x="{X(xv):.1f}" y="{height-12}" text-anchor="middle">{xv}</text>')
        xv += step
    if ylabel:
        out.append(f'<text x="{L}" y="13">{esc(ylabel)}</text>')
    ends = []
    for name, pts, ci in series:
        pts = [p for p in pts if not math.isnan(p[1])]
        d = " ".join(f"{'M' if i == 0 else 'L'}{X(x):.1f},{Y(y):.1f}" for i, (x, y) in enumerate(pts))
        out.append(f'<path d="{d}" fill="none" stroke="var(--s{ci+1})" stroke-width="2" stroke-linejoin="round"/>')
        for x, y in pts:
            out.append(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="5" fill="transparent"><title>{esc(name)} · {x}: {fmt(y, spec)}</title></circle>')
        if len(series) > 1 and end_labels:
            lx, ly = pts[-1]
            ends.append([Y(ly) + 4, X(lx) + 4, name])
    ends.sort(key=lambda e: e[0])   # 1.17: names at the ends of lines keep their order but are moved apart when they would touch
    for a, b_ in zip(ends, ends[1:]):
        if b_[0] - a[0] < 16:
            b_[0] = a[0] + 16
    for y_, x_, name in ends:
        out.append(f'<text x="{x_:.1f}" y="{y_:.1f}">{esc(name)}</text>')
    out.append("</svg>")
    return "".join(out)


def svg_bars(items: list[tuple[str, float, int]], spec: str, width=900, row_h=22, label_w=240, xlabel="", zero_line=True) -> str:
    vals = [v for _, v, _ in items]
    # room for the longest row label at the narrow-screen label size (13 units, ~0.58 em per character)
    label_w = max(label_w, int(max(len(n) for n, _, _ in items) * 7.6) + 16)
    lo, hi = min(min(vals), 0.0), max(max(vals), 0.0)
    pad = (hi - lo) * 0.05 or 1
    lo, hi = lo - pad, hi + pad
    pw = width - label_w - 30
    h = row_h * len(items) + 46   # 1.17: room below for the axis name

    def x(v):
        return label_w + (v - lo) / (hi - lo) * pw

    out = [f'<svg viewBox="0 0 {width} {h}" role="img" aria-label="bar chart">']
    for v in nice_ticks(lo, hi):
        out.append(f'<line class="grid" x1="{x(v):.1f}" y1="6" x2="{x(v):.1f}" y2="{h-36}"/><text x="{x(v):.1f}" y="{h-24}" text-anchor="middle">{fmt(v, spec)}</text>')
    if zero_line:
        out.append(f'<line class="ax" x1="{x(0):.1f}" y1="6" x2="{x(0):.1f}" y2="{h-36}" stroke="var(--fg2)"/>')
    if xlabel:
        out.append(f'<text x="{label_w+pw/2:.0f}" y="{h-7}" text-anchor="middle">{esc(xlabel)}</text>')
    for i, (name, v, ci) in enumerate(items):
        y = 8 + i * row_h
        x0, x1 = sorted([x(0), x(v)])
        out.append(f'<text x="{label_w-8}" y="{y+row_h*0.68:.1f}" text-anchor="end">{esc(name)}</text>')
        out.append(f'<rect x="{x0:.1f}" y="{y+2}" width="{max(x1-x0,1):.1f}" height="{row_h-6}" fill="var(--s{ci+1})" rx="3"><title>{esc(name)}: {fmt(v, spec)}</title></rect>')
    out.append("</svg>")
    return "".join(out)


def svg_scatter(points: list[tuple[float, float, int, str]], spec: str, width=900, height=340, xlabel="", ylabel="", line=None) -> str:
    """Scatter plot: (x, y, color slot, tooltip label); optional fitted line (intercept, slope) over the x range."""
    if not points:
        return ""
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys + [0.0]), max(ys + [0.0])
    padx, pady = (x1 - x0) * 0.04 or 1, (y1 - y0) * 0.08 or 1
    x0, x1, y0, y1 = x0 - padx, x1 + padx, y0 - pady, y1 + pady
    L, R, Tp, B = 60, 20, 22, 40   # 1.17: room above for the axis name
    pw, ph = width - L - R, height - Tp - B

    def X(v):
        return L + (v - x0) / (x1 - x0) * pw

    def Y(v):
        return Tp + ph - (v - y0) / (y1 - y0) * ph

    out = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="scatter plot">']
    for v in nice_ticks(y0, y1):
        out.append(f'<line class="grid" x1="{L}" y1="{Y(v):.1f}" x2="{width-R}" y2="{Y(v):.1f}"/><text x="{L-6}" y="{Y(v)+4:.1f}" text-anchor="end">{fmt(v, spec)}</text>')
    out.append(f'<line class="ax" x1="{L}" y1="{Y(0):.1f}" x2="{width-R}" y2="{Y(0):.1f}" stroke="var(--fg2)"/>')
    for v in nice_ticks(x0, x1, 7):
        out.append(f'<text x="{X(v):.1f}" y="{height-22}" text-anchor="middle">{fmt(v, ".0f")}</text>')
    if xlabel:
        out.append(f'<text x="{L+pw/2:.0f}" y="{height-4}" text-anchor="middle">{esc(xlabel)}</text>')
    if ylabel:
        out.append(f'<text x="{L}" y="13">{esc(ylabel)}</text>')
    if line:
        a, b = line
        lx0, lx1 = min(xs), max(xs)
        out.append(f'<line x1="{X(lx0):.1f}" y1="{Y(a+b*lx0):.1f}" x2="{X(lx1):.1f}" y2="{Y(a+b*lx1):.1f}" stroke="var(--fg2)" stroke-width="1.5" stroke-dasharray="5 4"/>')
    for x, y, ci, lab in points:
        out.append(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="4.5" fill="var(--s{ci+1})" fill-opacity=".75" stroke="var(--card)" stroke-width="1"><title>{esc(lab)}: {fmt(y, spec)}</title></circle>')
    out.append("</svg>")
    return "".join(out)


def legend(entries: list[tuple[str, int]]) -> str:
    return '<div class="legend">' + "".join(f'<span style="--c:var(--s{ci+1})">{esc(n)}</span>' for n, ci in entries) + "</div>"


# ----------------------------------------------------------------- tables
def missing_caption(score: pd.DataFrame, mid: str, lang: str) -> str:
    """Name the composer x collection groups that have no value for this metric, and why."""
    t = T[lang]
    out = []
    for (comp, coll), g in score.groupby(["composer", "collection"], sort=False):
        if g[mid].notna().any():
            continue
        has_harm = g["n_chord_labels"].fillna(0).gt(0).any() if "n_chord_labels" in g else False
        if mid in ("cadences_per_100_measures", "pac_ratio_of_cadences") and has_harm:
            why = ("종지 주석이 없어", "no cadence annotation")
        elif not has_harm:
            why = ("화성 주석이 없어", "no harmony annotation")
        else:
            why = ("값이 없어", "no values")
        name = f"{KO_GROUP.get(comp, comp)} {t['coll'][coll]}" if lang == "ko" else f"{comp}'s {t['coll'][coll].lower() if not t['coll'][coll].startswith('English') else t['coll'][coll]}"
        out.append((name, why))
    if not out:
        return ""
    if lang == "ko":
        def topic(w):  # 은/는 by final consonant
            ch = w[-1]
            return w + ("은" if "가" <= ch <= "힣" and (ord(ch) - 0xAC00) % 28 else "는")
        return " ".join(f"{topic(n)} {w[0]} 싣지 않았다." for n, w in out)
    return " ".join(f"{n[0].upper() + n[1:]} {'are' if n.endswith('s') else 'is'} not shown: {w[1]}." for n, w in out)


KO_GROUP = {"Bach": "바흐", "Beethoven": "베토벤", "Mozart": "모차르트"}


LONG_TEXT = 20  # a text column whose longest value exceeds this many characters gets a minimum width (td.long)


def table_html(df: pd.DataFrame, cols: list[tuple[str, str, str | None]], tid: str, lang: str, numeric_class=True, filt=True) -> str:
    """cols: (column, header, fmt spec, a callable value -> spec, or None)."""
    t = T[lang]
    out = []
    if filt:
        out.append(f'<div class="filter"><input placeholder="{t["search"]}…" data-target="{tid}"></div>')
    out.append(f'<div class="wrap"><table class="sort" id="{tid}"><thead><tr>')
    for c, hname, spec in cols:
        out.append(f'<th class="{"num" if spec else ""}">{esc(hname)}</th>')
    out.append("</tr></thead><tbody>")
    long = {c for c, _, spec in cols if not spec and c in df and df[c].astype(str).str.len().max() > LONG_TEXT}
    for _, r in df.iterrows():
        out.append("<tr>")
        for c, hname, spec in cols:
            v = r.get(c)
            if spec:
                sp = spec(v) if callable(spec) else spec  # callable: spec chosen per value (medians, see takeaways.stat_spec)
                out.append(f'<td class="num" data-v="{"" if pd.isna(v) else v}">{fmt(v, sp)}</td>')
            else:
                sv = "" if v is None or (isinstance(v, float) and pd.isna(v)) else str(v)
                # numbers, dates and seasons, and single words up to 24 characters (e.g. Piano_Sonatas_26-3) stay on one line
                nw = bool(sv) and (all(ch.isdigit() or ch in "-–/., " for ch in sv) or (len(sv) <= 24 and not any(ch.isspace() for ch in sv)))
                out.append(f'<td class="nw">{esc(v)}</td>' if nw else (f'<td class="long">{esc(v)}</td>' if c in long else f"<td>{esc(v)}</td>"))
        out.append("</tr>")
    out.append("</tbody></table></div>")
    return "".join(out)


# ----------------------------------------------------------------- data package
LICENSE_URL = {
    "CC-BY-4.0": "https://creativecommons.org/licenses/by/4.0/",
    "CC-BY-NC-SA-4.0": "https://creativecommons.org/licenses/by-nc-sa/4.0/",
    "CC-BY-SA-4.0": "https://creativecommons.org/licenses/by-sa/4.0/",
    "CC-BY-NC-4.0": "https://creativecommons.org/licenses/by-nc/4.0/",
}


def table_licence(keys) -> str:
    """Licence the editor attaches to a derived table, from its source keys."""
    if any(k in ("dcml", "kern370", "asap") for k in keys):
        return "CC-BY-NC-SA-4.0"
    if "imslp" in keys:
        return "CC-BY-SA-4.0"
    if "ordcc32" in keys:
        return "CC-BY-NC-4.0"
    return "CC-BY-4.0"


def write_datapackage(data_dir: Path, data_files: dict) -> None:
    """Frictionless Data Package descriptor: one entry per published CSV with its
    license, the license of its sources and the sources themselves, so that a file
    taken on its own can be traced. Generated from DATA_FILES; nothing is typed twice."""
    resources = []
    for f, (sk, lay) in data_files.items():
        keys = sk.split("+")
        lic = table_licence(keys)
        df = pd.read_csv(data_dir / f)
        res = {
            "name": f.replace("/", "-").removesuffix(".csv").lower(),
            "path": f,
            "format": "csv",
            "mediatype": "text/csv",
            "encoding": "utf-8",
            "layer": LAYERS[lay]["en"],
            "rows": int(len(df)),
            "licenses": [{"name": lic, "path": LICENSE_URL[lic]}],
            "sources": [{"title": SOURCES[k]["en"].split(". ")[0][:160], "path": SOURCES[k]["url"], "license": SOURCES[k]["license"]} for k in keys],
        }
        if f == "scales/scales.csv":
            res["description"] = ("Mixed license: the rows with license=CC-BY-NC-4.0 are rast_cairo and bayati_cairo, computed from ORD-CC32 (CC BY-NC 4.0), "
                                  "and the eight gayageum rows (gy_*, sj_*) transcribed from two master's theses (CC BY-NC-ND 2.0 KR, CC BY-NC-SA 2.0 KR); "
                                  "all other rows are CC BY 4.0. See the per-row 'license' column.")
        if f in ("score_metrics_by_movement.csv", "score_metrics_13_by_movement.csv"):
            res["description"] = ("Mixed license: rows with license=CC0-1.0 (DCML Bach chorales) carry no condition from the editor; "
                                  "all other rows are CC BY-NC-SA 4.0. See the per-row 'license' column.")
        resources.append(res)
    pkg = {
        "profile": "data-package",
        "name": "classical-music-metrics",
        "title": "Classical Music Metrics — derived data",
        "version": VERSION,
        "created": BUILD_DATE,
        "homepage": "https://bowonkwon.github.io/Classical-Music-Metrics/",
        "contributors": [{"title": "Bowon Kwon", "role": "author"}],
        "description": "Derived tables behind the Classical Music Metrics site. Each resource lists the license of the table and the licenses of its sources. "
                       "Original scores, MIDI and audio are not included.",
        "resources": resources,
    }
    (data_dir / "datapackage.json").write_text(json.dumps(pkg, ensure_ascii=False, indent=1), encoding="utf-8")


# ----------------------------------------------------------------- build
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--derived", default=str(ROOT / "data/derived"))
    ap.add_argument("--out", default="site")
    ap.add_argument("--aliases", default=str(ROOT / "data/aliases"))
    a = ap.parse_args()
    D, OUT = Path(a.derived), Path(a.out)
    for sub in ("ko", "en", "data"):  # clean children only (a local server may hold the root)
        if (OUT / sub).exists():
            shutil.rmtree(OUT / sub)
    (OUT / "data").mkdir(parents=True, exist_ok=True)

    score = pd.read_csv(D / "score_metrics_by_movement.csv")
    score = score[score["collection"] != "chorales_kern370"]
    s13 = pd.read_csv(D / "score_metrics_13_by_movement.csv").drop(columns=["license"])  # 1.3 P2 metrics
    score = score.merge(s13, on=["corpus", "piece_id"], how="left")
    s19 = pd.read_csv(D / "score_metrics_19_by_movement.csv")  # 1.9 metrics (key clarity, root motion, key-change distance, compass)
    score = score.merge(s19, on=["corpus", "piece_id"], how="left")
    s110 = pd.read_csv(D / "score_metrics_110_by_movement.csv")  # 1.10 departure from the home key
    score = score.merge(s110, on=["corpus", "piece_id"], how="left")
    s112 = pd.read_csv(D / "score_metrics_112_by_movement.csv")[["corpus", "piece_id", "root_motion_entropy"]]  # 1.12 metrics
    score = score.merge(s112, on=["corpus", "piece_id"], how="left")
    cross =pd.read_csv(D / "chorale_crosscheck_dcml_vs_kern.csv")
    coda = pd.read_csv(D / "beethoven_symphony_coda_tempo.csv")
    cond = pd.read_csv(D / "beethoven_symphony_conductor_summary.csv")
    mvsum = pd.read_csv(D / "beethoven_symphony_movement_summary.csv")
    dur = pd.read_csv(D / "beethoven_symphony_duration_ratio.csv")
    asap_piece = pd.read_csv(D / "asap_piece_summary.csv")
    asap_perf = pd.read_csv(D / "asap_performance_metrics.csv")
    ny_season = pd.read_csv(D / "nyphil_season_summary.csv")
    ny_work = pd.read_csv(D / "nyphil_work_frequency.csv")
    ny_all = pd.read_csv(D / "nyphil_work_frequency_all_top300.csv")
    ny_comp = pd.read_csv(D / "nyphil_composer_summary.csv")
    ny_cs = pd.read_csv(D / "nyphil_composer_season.csv")
    ny_dec = pd.read_csv(D / "nyphil_decade_top.csv")
    ny_turn = pd.read_csv(D / "nyphil_canon_turnover.csv")
    ny_w50 = pd.read_csv(D / "nyphil_work_frequency_top50_composers.csv")
    # 1.4
    trend = pd.read_csv(D / "beethoven_symphony_tempo_trend.csv")
    cyear = pd.read_csv(D / "beethoven_symphony_conductor_year.csv")
    pedal = pd.read_csv(D / "asap_pedal.csv")
    pedal_sum = pd.read_csv(D / "asap_pedal_summary.csv")
    pedal_rec = pd.read_csv(D / "asap_pedal_recordings.csv")
    ny_cond = pd.read_csv(D / "nyphil_conductor_repertoire.csv")
    surv = pd.read_csv(D / "nyphil_new_work_survival.csv")
    surv_sum = pd.read_csv(D / "nyphil_new_work_survival_summary.csv")
    women = pd.read_csv(D / "nyphil_women_share.csv")
    AL = Path(a.aliases)
    ny_done = ny_season[ny_season["season_complete"]]

    # public CSV copies
    DATA_FILES = {
        "score_metrics_by_movement.csv": ("dcml", "A"),
        "score_metrics_13_by_movement.csv": ("dcml", "A"),
        "score_metrics_kern370.csv": ("kern370", "A"),
        "chorale_crosscheck_dcml_vs_kern.csv": ("kern370", "A"),
        "beethoven_symphony_coda_tempo.csv": ("bmetr", "C"),
        "beethoven_symphony_duration_ratio.csv": ("bmetr", "C"),
        "beethoven_symphony_conductor_summary.csv": ("bmetr", "C"),
        "beethoven_symphony_movement_summary.csv": ("bmetr", "C"),
        "beethoven_symphony_marks.csv": ("bmetr", "C"),
        "beethoven_symphony_recordings.csv": ("bmetr", "C"),
        "asap_performance_metrics.csv": ("asap", "C"),
        "asap_piece_summary.csv": ("asap", "C"),
        "nyphil_season_summary.csv": ("nyphil", "D"),
        "nyphil_composer_season.csv": ("nyphil", "D"),
        "nyphil_work_frequency.csv": ("nyphil", "D"),
        "nyphil_work_frequency_all_top300.csv": ("nyphil", "D"),
        "nyphil_orchestra_programs.csv": ("nyphil", "D"),
        "nyphil_composer_summary.csv": ("nyphil+wikidata", "D"),
        "nyphil_decade_top.csv": ("nyphil", "D"),
        "nyphil_canon_turnover.csv": ("nyphil", "D"),
        "nyphil_work_frequency_top50_composers.csv": ("nyphil", "D"),
        "beethoven_symphony_tempo_trend.csv": ("bmetr", "C"),
        "beethoven_symphony_conductor_year.csv": ("bmetr", "C"),
        "beethoven_length_index.csv": ("bmetr+musicbrainz", "C"),   # 1.18
        "beethoven_length_movements.csv": ("bmetr+musicbrainz", "C"),
        "beethoven_length_partial.csv": ("bmetr+musicbrainz", "C"),
        "beethoven_length_candidates.csv": ("musicbrainz", "C"),
        "beethoven_length_checks.csv": ("bmetr+musicbrainz", "C"),
        "beethoven_length_pipeline.csv": ("bmetr+musicbrainz", "C"),
        "beethoven_length_barcode.csv": ("bmetr+musicbrainz", "C"),
        "beethoven_length_dropped.csv": ("musicbrainz", "C"),
        "asap_pedal.csv": ("asap", "C"),
        "asap_pedal_summary.csv": ("asap", "C"),
        "asap_pedal_recordings.csv": ("asap", "C"),
        "nyphil_conductor_repertoire.csv": ("nyphil+wikidata", "D"),
        "nyphil_new_work_survival.csv": ("nyphil+wikidata", "D"),
        "nyphil_new_work_survival_summary.csv": ("nyphil+wikidata", "D"),
        "nyphil_women_share.csv": ("nyphil+wikidata", "D"),
        "aliases/nyphil_composers.csv": ("nyphil", "D"),
        "aliases/nyphil_conductors.csv": ("nyphil", "D"),
        "aliases/composer_wikidata.csv": ("wikidata", "D"),
        "aliases/composer_gender.csv": ("wikidata", "D"),
    }
    import history_pages
    import length_pages
    for f in history_pages.HISTORY_FILES:
        DATA_FILES[f"imslp/{f}"] = ("imslp+nyphil" if "nyphil" in f or "reception" in f else "imslp", "B")
    for f in history_pages.ELLIS_FILES:
        DATA_FILES[f"ellis/{f}"] = ("ellis", "B")
    import orchestra_pages
    ORCH_SRC = {"orch_touring_profiles.csv": "carnegie+nyphil", "orch_check_nyphil_two_sources.csv": "nyphil+carnegie",
                "orch_overlap_nyphil_gewandhaus.csv": "nyphil+gewandhaus", "orch_seoul_vs_nyphil.csv": "seoulphil+nyphil+wikidata",
                "seoulphil_works.csv": "seoulphil", "orch_composer_xwalk.csv": "nyphil+gewandhaus+carnegie",
                "orch_composer_manual.csv": "nyphil+gewandhaus+carnegie", "seoulphil_title_manual.csv": "seoulphil"}
    import orchestra_kr_pages
    for f in orchestra_kr_pages.KR_FILES + orchestra_kr_pages.KR_ALIAS_FILES:
        ORCH_SRC[f] = "krorch+seoulphil+wikidata" if f in ("orch_kr_summary.csv", "orch_kr_cosine.csv", "orch_kr_composer_shares.csv", "orch_kr_coverage_by_year.csv") else "krorch"
    for f in orchestra_pages.ORCH_FILES:
        DATA_FILES[f"orch/{f}"] = (ORCH_SRC[f], "E")
    for f in orchestra_pages.ORCH_ALIAS_FILES:
        DATA_FILES[f"aliases/{f}"] = (ORCH_SRC[f], "E")
    import carnegie_venue_pages   # the Carnegie Hall page: tables under data/derived/carnegie/
    import rankings_pages   # 1.25: read from data/derived/rankings/; not in DATA_FILES, since part of it is copied from other publishers' lists
    for f in carnegie_venue_pages.FILES:
        DATA_FILES[f"carnegie/{f}"] = (carnegie_venue_pages.SRC[f], "F")
    for f in carnegie_venue_pages.ALIAS_FILES:
        DATA_FILES[f"aliases/{f}"] = (carnegie_venue_pages.SRC[f], "F")
    import harmony_pages
    for f in harmony_pages.HARMONY_FILES:
        DATA_FILES[f"dlc/{f}"] = ("dcml", "A")
    for f in harmony_pages.HARMONY_ALIAS_FILES:
        DATA_FILES[f"aliases/{f}"] = ("dcml", "A")
    import scales_pages
    DATA_FILES["scales/scales.csv"] = ("damusc+ordcc32", "B")
    DATA_FILES["scales/scales_cairo1932.csv"] = ("ordcc32", "B")
    DATA_FILES["scales/scales_places.csv"] = ("wikidata_places", "B")  # 1.16: regions, places and coordinates (Wikidata P625)
    assert set(scales_pages.SCALE_FILES) == {"scales.csv", "scales_cairo1932.csv", "scales_places.csv"}
    import sonata_pages
    for f in sonata_pages.SONATA_FILES:
        DATA_FILES[f"sonatas/{f}"] = ("dcml", "A")
    import romantic_pages
    for f in romantic_pages.FILES:
        DATA_FILES[f"romantic/{f}"] = ("dcml", "A")
    import piecemap_pages
    for f in piecemap_pages.FILES:
        DATA_FILES[f"map/{f}"] = ("dcml", "A")
    import genre_pages
    for f in genre_pages.FILES:
        DATA_FILES[f"genres/{f}"] = ("imslp", "B")
    import profile_pages
    for f in profile_pages.FILES:
        DATA_FILES[f"profiles/{f}"] = ("dcml", "A")
    for r in pd.read_csv(D / "ssm_112_index.csv").itertuples():  # one file per sample movement, read by the page on demand
        DATA_FILES[f"profiles/ssm_112/{r.corpus}__{r.piece_id}.json"] = ("dcml", "A")
    for sub in ("aliases", "imslp", "ellis", "orch", "carnegie", "dlc", "scales", "sonatas", "romantic", "map", "genres", "profiles", "profiles/ssm_112"):
        (OUT / "data" / sub).mkdir(exist_ok=True)
    for f in DATA_FILES:
        sub, _, nm = f.partition("/")
        src_f = {"aliases": AL / nm, "imslp": D / nm, "ellis": (ROOT / "data/proto") / nm, "orch": D / nm, "dlc": D / nm, "scales": D / nm, "sonatas": D / nm, "romantic": D / nm, "map": D / nm, "genres": D / nm, "profiles": D / nm}.get(sub, D / f) if nm else D / f
        shutil.copy(src_f, OUT / "data" / f)
    write_datapackage(OUT / "data", DATA_FILES)

    # headline numbers (computed, used in both languages)
    med = score.groupby(["composer", "collection"]).median(numeric_only=True)
    cnt = score.groupby(["composer", "collection"]).size()
    coda_ok = coda[(~coda["unusable"]) & (coda["symphony"] != 9)]
    pt = coda_ok.groupby("ptype")["coda_tempo_diff_bpm"].agg(["median", "size", lambda x: x.quantile(.25), lambda x: x.quantile(.75)])
    pt.columns = ["median", "n", "q1", "q3"]
    ny_first, ny_last = ny_done.iloc[0], ny_done.iloc[-1]  # first and last complete season
    persons = ny_comp[ny_comp["flag"] == "person"]
    # ties on complete performances fall back to the file's own unique rank (U1 performances, then work_id)
    u2_top = ny_all.sort_values(["complete_performances", "rank"], ascending=[False, True], kind="mergesort").iloc[0]
    wag = persons[persons["composer"] == "Wagner, Richard"].iloc[0]
    decade_med = ny_done.assign(dec=ny_done["season_start"] // 10 * 10).groupby("dec")[["living_share", "repertoire_age_median", "excerpt_share"]].median()
    asap_c = asap_piece.groupby("composer").agg(n_pieces=("title", "size"), n_perf=("n_performances", "sum"),
                                                 cv=("tempo_cv_across_performers", "median"), rub=("local_tempo_change_median", "median"),
                                                 vel=("velocity_sd_median", "median"))
    H = dict(
        n_movements=int(len(score)), n_bach=int((score.composer == "Bach").sum()), n_beet=int((score.composer == "Beethoven").sum()),
        n_notes=int(score["n_notes"].sum()),
        rom=pt.loc["Romantic", "median"], hii=pt.loc["HI influence", "median"], hi=pt.loc["HI", "median"],
        rom_n=int(pt.loc["Romantic", "n"]), hii_n=int(pt.loc["HI influence", "n"]), hi_n=int(pt.loc["HI", "n"]),
        rom_q1=pt.loc["Romantic", "q1"], rom_q3=pt.loc["Romantic", "q3"], hi_q1=pt.loc["HI", "q1"], hi_q3=pt.loc["HI", "q3"],
        n_cond=int(cond["conductor"].nunique()), n_tracks=int(len(coda)),
        asap_bach_perf=int(asap_c.loc["Bach", "n_perf"]), asap_beet_perf=int(asap_c.loc["Beethoven", "n_perf"]),
        asap_bach_pieces=int(asap_c.loc["Bach", "n_pieces"]), asap_beet_pieces=int(asap_c.loc["Beethoven", "n_pieces"]),
        asap_bach_cv=asap_c.loc["Bach", "cv"], asap_beet_cv=asap_c.loc["Beethoven", "cv"],
        asap_bach_rub=asap_c.loc["Bach", "rub"], asap_beet_rub=asap_c.loc["Beethoven", "rub"],
        asap_bach_vel=asap_c.loc["Bach", "vel"], asap_beet_vel=asap_c.loc["Beethoven", "vel"],
        ny_programs=int(ny_season["n_programs"].sum()), ny_seasons=int(len(ny_season)),
        ny_first_season=ny_first["season"], ny_last_season=ny_last["season"],
        ny_first_beet=ny_first["beethoven_share"], ny_last_beet=ny_last["beethoven_share"],
        ny_first_hhi=ny_first["hhi"], ny_last_hhi=ny_last["hhi"], ny_first_comp=int(ny_first["distinct_composers"]), ny_last_comp=int(ny_last["distinct_composers"]),
        ny_top_work=ny_work.iloc[0]["work_title"], ny_top_n=int(ny_work.iloc[0]["performances"]), ny_top_rank=int(ny_work.iloc[0]["rank_all_composers"]),
        ny_all_top=ny_all.iloc[0]["work_title"], ny_all_top_composer=ny_all.iloc[0]["composer"], ny_all_top_n=int(ny_all.iloc[0]["performances"]),
        ny_programs_complete=int(ny_done["n_programs"].sum()),
        faster_n=int((coda_ok["coda_tempo_diff_bpm"] > 0).sum()), faster_of=int(len(coda_ok)),
        cross_min_r=float(cross["pearson_r"].min()), cross_n=int(cross["n"].iloc[0]),
        n_moz=int((score.composer == "Mozart").sum()),
        asap_moz_perf=int(asap_c.loc["Mozart", "n_perf"]) if "Mozart" in asap_c.index else 0,
        asap_moz_pieces=int(asap_c.loc["Mozart", "n_pieces"]) if "Mozart" in asap_c.index else 0,
        ny_u1=int(ny_season["work_performances"].sum()), ny_u0=int(ny_season["work_performances_u0"].sum()),
        ny_u2=int(ny_season["complete_performances"].sum()),
        ny_persons=int(len(persons)), ny_strings=int(len(ny_comp)),
        ny_first_moz=ny_first["mozart_share"], ny_last_moz=ny_last["mozart_share"],
        ny_last_living=ny_last["living_share"], ny_last_living_lo=ny_last["living_share_low"], ny_last_living_hi=ny_last["living_share_high"],
        ny_first_age=ny_first["repertoire_age_median"], ny_last_age=ny_last["repertoire_age_median"],
        ny_u2_top=u2_top["work_title"], ny_u2_top_composer=u2_top["composer"], ny_u2_top_n=int(u2_top["complete_performances"]),
        ny_all_top_u2=int(ny_all.iloc[0]["complete_performances"]),
        wag_rank_u1=int(wag["rank_u1"]), wag_rank_u2=int(wag["rank_u2"]), wag_excerpt=wag["excerpt_share"],
        dec_living_1840=decade_med.loc[1840, "living_share"], dec_living_1990=decade_med.loc[1990, "living_share"], dec_living_2020=decade_med.loc[2020, "living_share"],
        dec_excerpt_1840=decade_med.loc[1840, "excerpt_share"], dec_excerpt_1990=decade_med.loc[1990, "excerpt_share"], dec_excerpt_2020=decade_med.loc[2020, "excerpt_share"],
        turn_med10=float(ny_turn["jaccard_top10"].median()),
        **{f"son_{c[:3].lower()}_{k}": med.loc[(c, "piano_sonatas"), k] for c in ("Beethoven", "Mozart")
           for k in ("chromatic_ratio", "applied_chord_ratio", "local_key_changes_per_100_measures", "top_leap_ratio", "chords_per_measure", "pitch_range_semitones")},
    )
    (OUT / "data" / "headline.json").write_text(json.dumps(H, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    # display copies (generated sentences and labels): season 1842-43 -> 1842–43; the raw strings stay in tables and headline.json
    H = dict(H, ny_first_season=takeaways.season(H["ny_first_season"]), ny_last_season=takeaways.season(H["ny_last_season"]))

    for lang in ("ko", "en"):
        t = T[lang]
        base = OUT / lang
        (base / "metrics").mkdir(parents=True)
        L = lambda m: m[lang]  # noqa: E731

        # ---------------- metric pages
        glance_data = dict(score=score, ny_done=ny_done, ny_turn=ny_turn, cond=cond, mvsum=mvsum, asap_piece=asap_piece,
                           trend=trend, pedal_sum=pedal_sum, ny_cond=ny_cond, surv_sum=surv_sum, women=women)
        for m in METRICS:
            ml = L(m)
            body = [f'<div class="eyebrow"><span class="tag layer">{LAYERS[m["layer"]][lang]}</span><span class="tag">{t["unit"]}: {esc(axis.unit(m, lang))}</span></div>',
                    f"<h1>{esc(ml['name'])}</h1>",
                    takeaways.box(m, lang, glance_data, t["coll"], {x["id"]: x for x in METRICS}),
                    f"<p class='lead'>{esc(ml['definition'])}</p>" + (f"<p class='src'>{esc(ml['gloss'])}</p>" if ml.get("gloss") else ""),  # 1.18.1: plain-words gloss of the music term
                    f"<div class='spec'><dl><dt>{t['formula']}</dt><dd class='formula'>{formula_html(ml['formula'], lang)}</dd><dt>{t['reading']}</dt><dd>{esc(ml['reading'])}</dd><dt>{t['caveat']}</dt><dd>{esc(ml['caveat'])}</dd></dl></div>"]
            if m["table"] == "score":
                groups, summ = [], []
                for (comp, coll), g in score.groupby(["composer", "collection"], sort=False):
                    vs = g[m["id"]].astype(float).tolist()
                    if all(math.isnan(v) for v in vs):
                        continue
                    name = f"{axis.composer(comp, lang)} · {t['coll'][coll]}"
                    groups.append((name, vs, COMPOSER_COLOR[comp]))
                    s = pd.Series([v for v in vs if not math.isnan(v)])
                    summ.append(dict(group=name, n=len(s), median=s.median(), q1=s.quantile(.25), q3=s.quantile(.75), mn=s.min(), mx=s.max()))
                order = ["chorales", "english_french_suites", "solo_violin_cello_flute", "string_quartets", "piano_sonatas"]
                groups.sort(key=lambda g: order.index(next(k for k in order if t["coll"][k] in g[0])))
                summ.sort(key=lambda s: order.index(next(k for k in order if t["coll"][k] in s["group"])))
                _i, _p = fig_notes.metric_score(groups, m, lang, missing_caption(score, m['id'], lang))   # 1.22.3: chart notes
                body.append(f"<h2>{t['by_collection']}</h2>{legend([(axis.composer(c, lang), COMPOSER_COLOR[c]) for c in COMPOSERS])}" + fig_notes.fx(svg_strip(groups, m['fmt'], xlabel=axis.axis(m, lang), med_label=t['median']), _i, _p, lang))
                sdf = pd.DataFrame(summ)
                st = lambda v, f=m["fmt"]: takeaways.stat_spec(v, f)  # noqa: E731
                body.append(table_html(sdf, [("group", t["collection"], None), ("n", t["n"], "d"), ("median", t["median"], st), ("q1", t["q1"], st), ("q3", t["q3"], st), ("mn", t["min"], m["fmt"]), ("mx", t["max"], m["fmt"])], f"s_{m['id']}", lang, filt=False))
                rk = score.dropna(subset=[m["id"]]).sort_values([m["id"], "corpus", "piece_id"], ascending=[False, True, True], kind="mergesort").copy()
                rk["work"] = rk["work"].where(rk["work"].notna() & (rk["work"] != ""), rk["piece_id"])
                rk["composed_start"] = rk["composed_start"].astype(str).where(rk["composed_start"].astype(str).str.match(r"^\d{4}"), "")
                body.append(sonata_pages.metric_section(m, lang, svg_strip, legend, table_html, takeaways.stat_spec))
                body.append(romantic_pages.metric_section(m, lang, svg_strip, legend, table_html, takeaways.stat_spec))
                body.append(f"<h2>{t['ranking']}</h2>" + table_html(rk, [("composer", t["composer"], None), ("work", t["work"], None), ("movement_title", t["mvt"], None), ("composed_start", t["year"], None), ("n_measures", t["bars"], "d"), (m["id"], ml["name"], m["fmt"])], f"r_{m['id']}", lang))
                src = "dcml"
            elif m["table"] == "coda":
                items = [(f"{r.conductor.split(',')[0]} ({t['ptype'][r.ptype]}, {str(r.date)[:4]})", r.median_diff_bpm, PTYPE_COLOR[r.ptype]) for r in cond.itertuples()]
                body.append(legend([(t["ptype"][k], v) for k, v in PTYPE_COLOR.items()]) + PTYPE_NOTE[lang])
                _i, _p = fig_notes.metric_coda(items, lang, f"{int(cond['n_movements'].min())}" if cond['n_movements'].nunique() == 1 else f"{int(cond['n_movements'].min())}~{int(cond['n_movements'].max())}", H['faster_n'], H['faster_of'])
                body.append(fig_notes.fx(svg_bars(items, '+.1f', xlabel=axis.axis(m, lang)), _i, _p, lang))   # 1.22.3: axis title names the value (was 'bpm')
                body.append(table_html(cond.assign(pt=cond["ptype"].map(t["ptype"])), [("conductor", "지휘자" if lang == "ko" else "Conductor", None), ("pt", "양식" if lang == "ko" else "Style", None), ("date", "녹음 기간" if lang == "ko" else "Rec.", None), ("n_movements", t["n"], "d"), ("median_diff_bpm", t["median"], "+.1f"), ("q1_diff_bpm", t["q1"], "+.1f"), ("q3_diff_bpm", t["q3"], "+.1f"), ("n_rectified", "배수 보정 건수" if lang == "ko" else "movements corrected (count)", "d")], "cond", lang))
                src = "bmetr"
            elif m["table"] == "duration":
                mv = mvsum.assign(label=mvsum["symphony"].astype(str) + "/" + mvsum["movement"].astype(str) + " " + mvsum["main_character"].astype(object).fillna("") + " MM=" + mvsum["main_mark"].astype(int).astype(str))   # v1 3.02: the beat unit differs by movement and is not in the data
                _items = [(r.label, r.ratio_no_rep_median, 1) for r in mv.itertuples()]
                _i, _p = fig_notes.metric_duration(_items, lang, int(mv['n'].max()))
                body.append(fig_notes.fx(svg_bars(_items, '.2f', xlabel=axis.axis(m, lang), zero_line=False), _i, _p, lang))   # 1.22.3: axis title names the value (was '×')
                body.append(table_html(mv, [("label", "악장" if lang == "ko" else "Movement", None), ("n", t["n"], "d"), ("duration_median_s", "길이 중앙값(초)" if lang == "ko" else "sec (median)", ".0f"), ("ratio_no_rep_median", "실연 ÷ 이론(도돌이 뺌)" if lang == "ko" else "no repeats", ".2f"), ("ratio_with_rep_median", "실연 ÷ 이론(도돌이 넣음)" if lang == "ko" else "with repeats", ".2f")], "mv", lang))
                src = "bmetr"
            elif m["table"] == "asap_piece":
                groups = [(c, asap_piece[asap_piece.composer == c][m["id"]].astype(float).tolist(), COMPOSER_COLOR[c]) for c in ("Bach", "Beethoven")]
                two = m["id"] == "tempo_cv_across_performers"
                cap_ko = "점 하나가 곡 하나" + ("(연주 2개 이상인 곡만)" if two else "(연주가 하나인 곡은 그 연주의 값)") + ". 모차르트(6곡·연주 16개)는 소표본이라 차트에서 빼고 아래 표에만 둔다."
                cap_en = "One dot per piece" + (" (pieces with two or more performances only)" if two else " (a single-performance piece shows that performance's value)") + ". Mozart (6 pieces, 16 performances) is too small a sample for the chart and appears only in the table below."
                _i, _p = fig_notes.metric_asap(groups, m, lang, cap_ko if lang == 'ko' else cap_en)
                body.append(fig_notes.fx(svg_strip(groups, m['fmt'], xlabel=axis.axis(m, lang), med_label=t['median']), _i, _p, lang))
                body.append(table_html(asap_piece.sort_values([m["id"], "composer", "title"], ascending=[False, True, True], kind="mergesort"), [("composer", t["composer"], None), ("title", "곡" if lang == "ko" else "Piece", None), ("n_performances", "연주 수" if lang == "ko" else "performances", "d"), ("tempo_mean_bpm_median", "템포(bpm, 연주별 평균의 중앙값)" if lang == "ko" else "tempo, bpm (median of the performances' means)", ".0f"), (m["id"], ml["name"], m["fmt"])], "ap", lang))
                src = "asap"
            elif m["table"] == "tempo_trend":
                ko_ = lang == "ko"
                fe = trend.set_index("model").loc["movement_fe"]
                cy = cyear.sort_values(["rec_year_mid", "conductor"], kind="mergesort")
                b_, a_ = float(fe["slope_bpm_per_decade"]) / 10, None
                a_ = float(cy["median_diff_bpm"].mean() - b_ * cy["rec_year_mid"].mean())  # line through the conductor means, within-movement slope
                pts = [(float(r.rec_year_mid), float(r.median_diff_bpm), PTYPE_COLOR[r.ptype], f"{r.conductor.split(',')[0]} ({t['ptype'][r.ptype]}, {r.date})") for r in cy.itertuples()]
                body.append(legend([(t["ptype"][k], v) for k, v in PTYPE_COLOR.items()]) + PTYPE_NOTE[lang])
                _i, _p = fig_notes.metric_trend(pts, lang, fmt(fe['slope_bpm_per_decade'], '+.2f'), len(pts))   # 1.22.3: chart notes (the caption's two sentences are now in 'how' and 'easy to misread')
                body.append(fig_notes.fx(svg_scatter(pts, '+.1f', xlabel=('녹음 연도(녹음 기간의 가운데 해)' if ko_ else 'recording year (midpoint of the recording dates)'), ylabel=('지휘자 중앙값, 측정 − 표기 (bpm)' if ko_ else 'conductor median, measured − mark (bpm)'), line=(a_, b_)), _i, _p, lang))
                model_ko = {"movement_fe": "악장 내 기울기(가운데 해)", "movement_fe_start": "악장 내 기울기(녹음 첫해)", "movement_fe_ptype": "악장 내 기울기 + 연주 양식 절편", "conductor_median": "지휘자 중앙값 단순 회귀"}
                model_en = {"movement_fe": "within movement (midpoint year)", "movement_fe_start": "within movement (first year)", "movement_fe_ptype": "within movement + style intercepts", "conductor_median": "conductor medians, simple regression"}
                tr = trend.assign(label=trend["model"].map(model_ko if ko_ else model_en), se_lbl=trend["se_kind"].map(lambda k: ("지휘자 군집" if k.startswith("cluster") else "보통 최소제곱") if ko_ else ("conductor clusters" if k.startswith("cluster") else "classical OLS")))
                body.append(table_html(tr, [("label", "모형" if ko_ else "Model", None), ("n_obs", t["n"], "d"), ("n_conductors", "지휘자" if ko_ else "conductors", "d"),
                                            ("slope_bpm_per_decade", ml["name"], "+.2f"), ("se_bpm_per_decade", "표준오차" if ko_ else "SE", ".2f"), ("se_lbl", "표준오차 종류" if ko_ else "SE type", None),
                                            ("ci95_low", "95% 하한" if ko_ else "95% low", "+.2f"), ("ci95_high", "95% 상한" if ko_ else "95% high", "+.2f")], "trend", lang, filt=False))
                body.append(table_html(cy.assign(pt=cy["ptype"].map(t["ptype"])), [("conductor", "지휘자" if ko_ else "Conductor", None), ("pt", "양식" if ko_ else "Style", None), ("date", "녹음 기간(date)" if ko_ else "Recording dates (date)", None),
                                            ("rec_year_mid", "가운데 해" if ko_ else "midpoint", ".1f"), ("n_movements", t["n"], "d"), ("median_diff_bpm", t["median"], "+.1f")], "cyear", lang))
                src = "bmetr"
            elif m["table"] == "asap_pedal":
                ko_ = lang == "ko"
                groups = [(axis.composer(c, lang), pedal_rec[pedal_rec.composer == c]["sustain_ratio"].astype(float).tolist(), COMPOSER_COLOR[c]) for c in ("Bach", "Beethoven")]
                _mz = pedal_sum.set_index("composer").loc["Mozart"]
                _i, _p = fig_notes.metric_pedal(groups, lang, f'점 하나가 녹음 하나(여러 곡으로 잘린 녹음은 합쳐 하나). 모차르트({int(_mz.n_pieces)}곡·{int(_mz.n_performances)}녹음)는 표에만 둔다.' if ko_ else f'One dot per recording (a recording cut into several pieces counts once). Mozart ({int(_mz.n_pieces)} pieces, {int(_mz.n_performances)} recordings) is in the table only.')
                body.append(fig_notes.fx(svg_strip(groups, m['fmt'], xlabel=axis.axis(m, lang), med_label=t['median']), _i, _p, lang))
                ps = pedal_sum.assign(name=pedal_sum["composer"].map(lambda c: ("전체" if ko_ else "all") if c == "all" else c))
                body.append(table_html(ps, [("name", t["composer"], None), ("n_performances", "녹음" if ko_ else "Recordings", "d"), ("n_asap_files", "ASAP 파일" if ko_ else "ASAP files", "d"), ("n_pieces", "곡" if ko_ else "Pieces", "d"),
                                            ("sustain_ratio_median", t["median"], ".3f"), ("sustain_ratio_q1", t["q1"], ".3f"), ("sustain_ratio_q3", t["q3"], ".3f"),
                                            ("sustain_ratio_any_median", "반 페달 포함 중앙값" if ko_ else "median, any depth", ".3f")], "pedsum", lang, filt=False))
                rk = pedal.sort_values(["sustain_ratio", "composer", "title", "performance"], ascending=[False, True, True, True], kind="mergesort")
                body.append(f"<h2>{t['ranking']}</h2>" + table_html(rk, [("composer", t["composer"], None), ("title", "곡" if ko_ else "Piece", None), ("performance", "연주" if ko_ else "performance", None), ("span_s", "길이(초)" if ko_ else "sec", ".0f"),
                                                                         ("sustain_ratio", ml["name"], ".3f"), ("sustain_ratio_any", "반 페달 포함" if ko_ else "any depth", ".3f")], "ped", lang))
                src = "asap"
            elif m["table"] == "asap_soft":
                ko_ = lang == "ko"
                ps = pedal_sum[pedal_sum.composer != "all"]
                _items = [(axis.composer(r.composer, lang), float(r.soft_used_share), COMPOSER_COLOR[r.composer]) for r in ps.itertuples()]
                _r0 = ps.iloc[0]
                _i, _p = fig_notes.metric_soft(_items, lang, (_items[0][0], float(_r0.soft_used_share), int(_r0.n_performances), float(_r0.soft_used_ci95_low), float(_r0.soft_used_ci95_high)))
                body.append(fig_notes.fx(svg_bars(_items, '.0%', xlabel=axis.axis(m, lang), zero_line=False), _i, _p, lang))
                ps = pedal_sum.assign(name=pedal_sum["composer"].map(lambda c: ("전체" if ko_ else "all") if c == "all" else c))
                body.append(table_html(ps, [("name", t["composer"], None), ("n_performances", "녹음" if ko_ else "Recordings", "d"), ("soft_used_n", "쓴 녹음" if ko_ else "Used", "d"),
                                            ("soft_used_share", ml["name"], ".1%"), ("soft_used_ci95_low", "95% 하한" if ko_ else "95% low", ".1%"), ("soft_used_ci95_high", "95% 상한" if ko_ else "95% high", ".1%"),
                                            ("soft_ratio_median_when_used", "쓴 연주의 밟은 시간 비율(중앙값)" if ko_ else "time share when used (median)", ".3f")], "softsum", lang, filt=False))
                src = "asap"
            elif m["table"] == "nyphil_conductor":
                ko_ = lang == "ko"
                pc = ny_cond[ny_cond["conductor_flag"] == "person"]
                big = pc[pc["perf_u1"] >= 1000].sort_values(["first_season", "conductor"], kind="mergesort")
                _items = [(f'{r.conductor.split(chr(44))[0]} ({takeaways.season(r.first_season)[:4]}–{takeaways.season(r.last_season)[:4]})', float(r.living_share), 2) for r in big.itertuples()]
                _i, _p = fig_notes.metric_conductor(_items, lang, len(big))
                body.append(fig_notes.fx(svg_bars(_items, '.0%', xlabel=('생존 작곡가 점유율 · 오른쪽일수록 연주 당시 살아 있던 작곡가의 작품이 많다' if ko_ else 'living-composer share · further right = more works by composers alive at the time'), zero_line=False), _i, _p, lang))   # 1.22.3: axis title says which way is more
                tab = ny_cond[ny_cond["perf_u1"] >= 200].copy()
                tab["who"] = tab.apply(lambda r: r["conductor"] if r["conductor_flag"] == "person" else f"{r['conductor']} [{r['conductor_flag']}]", axis=1)
                tab["first"] = tab["first_season"].map(takeaways.season)
                tab["last"] = tab["last_season"].map(takeaways.season)
                tab["top"] = tab["top_composer"].map(lambda c: KO_NAME.get(c, c.split(",")[0]) if ko_ else c.split(",")[0])
                body.append(f"<h2>{'지휘자별 (작품 연주 200건 이상)' if ko_ else 'By conductor (200+ work performances)'}</h2>")
                body.append(table_html(tab, [("who", "지휘자" if ko_ else "Conductor", None), ("first", t["first"], None), ("last", t["last"], None), ("perf_u1", t["perf_u1"], "d"),
                                             ("distinct_composers", "작곡가 수" if ko_ else "composers", "d"), ("hhi", "HHI", ".3f"), ("top", "최다 작곡가" if ko_ else "Top composer", None),
                                             ("top_composer_share", "그 점유율" if ko_ else "its share", ".1%"), ("beethoven_share", "베토벤" if ko_ else "Beethoven", ".1%"),
                                             ("excerpt_share", t["excerpt"], ".1%"), ("living_share", "생존 작곡가" if ko_ else "living", ".1%"),
                                             ("living_share_low", t["lower"], ".1%"), ("living_share_high", t["upper"], ".1%")], "condrep", lang))
                src = ["nyphil", "wikidata"]
            elif m["table"] == "nyphil_survival":
                ko_ = lang == "ko"
                coh = [("1843-1899", 0), ("1900-1949", 1), ("1950-1999", 2), ("2000-", 3)]  # slot 4 (--s4) = neutral gray
                ser = []
                for i, (c_, ci) in enumerate(coh):
                    cv = surv[(surv["set"] == "living_composer") & (surv["cohort"] == c_)]
                    pts = [(0, 0.0)] + [(int(r.t), 1 - float(r.surv)) for r in cv.itertuples() if r.t <= 30]
                    ser.append((c_.replace("-", "–") if c_ != "2000-" else ("2000–" if ko_ else "2000 on"), pts, ci))
                body.append(legend([(n, ci) for n, _, ci in ser]))
                _i, _p = fig_notes.metric_survival(ser, lang)
                body.append(fig_notes.fx(svg_lines(ser, '.0%', ylabel=('재연주된 작품의 누적 비율' if ko_ else 'cumulative share re-performed'), end_labels=False), _i, _p, lang))
                set_lbl = {"living_composer": ("작곡가 생존", "living composer"), "living_or_undated": ("생존 + 생몰년 미확인", "living + undated"), "all_works": ("모든 작품", "all works")}
                ss = surv_sum.assign(set_name=surv_sum["set"].map(lambda k: set_lbl[k][0 if ko_ else 1]), coh=surv_sum["cohort"].map(lambda c: ("전체" if ko_ else "all") if c == "all" else c.replace("-", "–")))
                body.append(table_html(ss, [("set_name", "묶음" if ko_ else "Set", None), ("coh", "첫 연주 시기" if ko_ else "First performed", None), ("n_works", "작품" if ko_ else "works", "d"),
                                            ("n_left_truncated", "좌측 절단 제외" if ko_ else "left-truncated (out)", "d"), ("n_reperformed", "재연주됨" if ko_ else "re-performed", "d"),
                                            ("reperf_10y_km", ml["name"], ".1%"), ("reperf_10y_ci95_low", "95% 하한" if ko_ else "95% low", ".1%"), ("reperf_10y_ci95_high", "95% 상한" if ko_ else "95% high", ".1%"),
                                            ("n_full_10y_followup", "10년 다 지켜본 작품" if ko_ else "full 10-year follow-up", "d"), ("reperf_10y_naive", "그 작품 중 단순 비율" if ko_ else "plain share among them", ".1%")], "surv", lang, filt=False))
                src = ["nyphil", "wikidata"]
            elif m["table"] == "nyphil_women":
                ko_ = lang == "ko"
                wc = women[women["season_start"] <= ny_done["season_start"].max()].copy()
                ser = [(("하한" if ko_ else "Lower bound"), [(int(r.season_start), float(r.women_share_low)) for r in wc.itertuples()], 0),
                       (("가운데 값" if ko_ else "Middle value"), [(int(r.season_start), float(r.women_share)) for r in wc.itertuples() if r.women_share == r.women_share], 1),
                       (("상한" if ko_ else "Upper bound"), [(int(r.season_start), float(r.women_share_high)) for r in wc.itertuples()], 2)]
                _i, _p = fig_notes.metric_women(ser, lang, takeaways.season(wc.iloc[-1]['season']))
                body.append(legend([(n, c) for n, _, c in ser]) + fig_notes.fx(svg_lines(ser, '.0%', ylabel=('여성 작곡가 작품 연주 비율' if ko_ else 'share of work performances by women'), end_labels=False), _i, _p, lang))
                wc["decade"] = (wc["season_start"] // 10) * 10
                rows = []
                for dec, g in wc.groupby("decade"):
                    u = g["person_u1"].astype(float); k = u * g["gender_coverage"]
                    rows.append({"decade": f"{int(dec)}s" if not ko_ else f"{int(dec)}년대", "u1": int(u.sum()), "cov": float(k.sum() / u.sum()),
                                 "low": float((g["women_share_low"] * u).sum() / u.sum()), "mid": float((g["women_share"].fillna(0) * k).sum() / k.sum()) if k.sum() else float("nan"),
                                 "high": float((g["women_share_high"] * u).sum() / u.sum())})
                body.append(table_html(pd.DataFrame(rows), [("decade", "시기" if ko_ else "Decade", None), ("u1", "작품 연주(사람 작곡가)" if ko_ else "Work performances (individuals)", ",d"),
                                                            ("cov", "성별 확인 비율" if ko_ else "Gender coverage", ".1%"), ("low", "하한" if ko_ else "Lower bound", ".2%"),
                                                            ("mid", "가운데 값" if ko_ else "Middle value", ".2%"), ("high", "상한" if ko_ else "Upper bound", ".2%")], "women", lang, filt=False))
                src = ["nyphil", "wikidata"]
            elif m["table"] == "nyphil_turnover":
                tt = ny_turn.dropna(subset=["jaccard_top10"])
                ser = [("상위 10" if lang == "ko" else "top 10", [(int(r.decade), float(r.jaccard_top10)) for r in tt.itertuples()], 0),
                       ("상위 25" if lang == "ko" else "top 25", [(int(r.decade), float(r.jaccard_top25)) for r in tt.itertuples()], 1)]
                _last = ny_turn.dropna(subset=["jaccard_top10"]).iloc[-1]
                _done_max = int(ny_done["season_start"].max())
                _open = int(_last.decade) + int(_last.n_seasons) - 1 > _done_max
                _ln = ((f"마지막 {int(_last.decade)}년대는 시즌 {int(_last.n_seasons)}개를 묶었고, 아직 끝나지 않은 {fig_notes.season(_done_max + 1)} 시즌까지 넣은 값이다." if lang == "ko" else
                        f"The last decade, the {int(_last.decade)}s, holds {int(_last.n_seasons)} seasons, including {fig_notes.season(_done_max + 1)}, which is still in progress.") if _open else "")
                _i, _p = fig_notes.metric_turnover(ser, lang, _ln)   # v1 2.10
                body.append(fig_notes.fx(svg_lines(ser, m['fmt'], ylabel=axis.axis(m, lang, 'y')), _i, _p, lang))
                ko_ = lang == "ko"
                body.append(table_html(ny_turn, [("decade", "10년" if ko_ else "decade", None), ("n_seasons", "시즌 수" if ko_ else "seasons", "d"), ("jaccard_top10", "상위 10" if ko_ else "top 10", ".2f"), ("jaccard_top25", "상위 25" if ko_ else "top 25", ".2f"), ("new_in_top10", "상위 10 신규 진입" if ko_ else "new in top 10", None)], "turn", lang, filt=False))
                body.append(f"<h2>{t['decade_rank']}</h2>")
                piv = ny_dec[ny_dec["rank"] <= 10].assign(name=lambda d_: d_["composer"].map(lambda c: KO_NAME.get(c, c.split(',')[0]) if lang == "ko" else c.split(',')[0]))
                piv = piv.pivot(index="rank", columns="decade", values="name").reset_index()
                piv.columns = [str(c) for c in piv.columns]
                body.append(table_html(piv, [(c, c if c != "rank" else t["rank"], None) for c in piv.columns], "dec", lang, filt=False))
                src = "nyphil"
            else:  # nyphil season
                done = ny_done
                ci_main = COMPOSER_COLOR.get(next((c for c in COMPOSERS if c.lower() in m["id"]), ""), 0)
                ser = [(t["all_concerts"], [(int(r.season_start), float(r[m["id"]])) for _, r in done.iterrows()], ci_main)]
                if m.get("sub"):
                    ser.append((t["subscription"], [(int(r.season_start), float(r[m["id"] + "_sub"])) for _, r in done.iterrows() if not pd.isna(r[m["id"] + "_sub"])], (ci_main + 1) % 3))
                if m.get("band"):
                    lo, hi = m["band"]
                    ser = [(ml["name"], ser[0][1], 0), (t["lower"], [(int(r.season_start), float(r[lo])) for _, r in done.iterrows()], 2), (t["upper"], [(int(r.season_start), float(r[hi])) for _, r in done.iterrows()], 1)]
                if len(ser) > 1:
                    body.append(legend([(n, ci) for n, _, ci in ser]))
                cap = ('뉴욕 필하모닉 공연 기록, 완결 시즌별(1842–43 ~ %s). 진행 중인 시즌은 그림에서 빼고 아래 표에만 「(진행 중)」으로 표시해 둔다.' % takeaways.season(ny_last["season"])) if lang == "ko" else ('New York Philharmonic performance history, completed seasons, 1842–43 to %s. The season in progress is left out of the chart and marked (in progress) in the table below.' % takeaways.season(ny_last["season"]))
                if m.get("sub"):
                    cap += (" 「정기공연만」은 행사 유형이 정기공연(원자료 분류: Subscription Season)인 연주회만 센 값이다(스타디움·공원·투어·청소년 음악회를 뺀다)." if lang == "ko"
                            else " \"Subscription only\" counts concerts whose event type is Subscription Season (stadium, parks, tour and young people's concerts are left out).")
                    for fr in done[done["subscription_performances"] < 10].itertuples():   # 1.17: a season with a handful of subscription performances makes that line jump
                        cap += (f" {takeaways.season(fr.season)} 시즌은 정기공연 작품 연주가 {int(fr.subscription_performances)}건뿐이어서 「정기공연만」 선이 크게 튄다." if lang == "ko"
                                else f" The {takeaways.season(fr.season)} season has only {int(fr.subscription_performances)} subscription work performances, so the subscription-only line jumps there.")
                _i, _p = fig_notes.metric_season(ser, m, lang, int(done.iloc[0]['n_programs']), takeaways.season(done.iloc[0]['season']), band=bool(m.get('band')))
                _p["how"] = _p["how"] + " " + cap   # the caption of 1.22.2 (scope, subscription-only rule, seasons with few subscription performances)
                body.append(fig_notes.fx(svg_lines(ser, m['fmt'], ylabel=axis.axis(m, lang, 'y'), end_labels=False), _i, _p, lang))
                cols = [("season", t["season"], None), ("n_programs", t["programs"], "d"), ("work_performances", t["perf_u1"], "d"), (m["id"], ml["name"], m["fmt"])]
                if m.get("sub"):
                    cols.append((m["id"] + "_sub", t["subscription"], m["fmt"]))
                if m.get("v10"):
                    cols.append((m["v10"], t["v10"], m["fmt"]))
                if m.get("band"):
                    cols += [(m["band"][0], t["lower"], m["fmt"]), (m["band"][1], t["upper"], m["fmt"])]
                if m["id"] in ("living_share", "repertoire_age_median"):
                    cols.append(("dated_coverage", t["coverage"], ".0%"))
                nys = ny_season.iloc[::-1].assign(season=lambda d_: d_["season"].where(d_["season_complete"], d_["season"] + (" (진행 중)" if lang == "ko" else " (in progress)")))  # 1.18.1: mark the season in progress in the row itself
                body.append(table_html(nys, cols, "ny", lang))
                if m.get("composer_col"):
                    big = persons[persons["perf_u1"] >= 200].sort_values([m["composer_col"], "composer"], ascending=[False, True], kind="mergesort").copy()
                    big["name"] = big["composer"].map(lambda c: f"{KO_NAME[c]} ({c})" if lang == "ko" and c in KO_NAME else c)
                    body.append(f"<h2>{'작곡가별 (작품 연주 200회 이상)' if lang=='ko' else 'By composer (200+ work performances)'}</h2>")
                    body.append(table_html(big, [("name", t["composer"], None), ("perf_u1", t["perf_u1"], "d"), ("perf_u2", t["perf_u2"], "d"), (m["composer_col"], ml["name"], m["fmt"]), ("rank_u1", t["rank"] + " (U1)", ".0f"), ("rank_u2", t["rank"] + " (U2)", ".0f")], "bycomp", lang))
                src = "nyphil" if m["id"] not in ("living_share", "repertoire_age_median") else ["nyphil", "wikidata"]
            srcs = src if isinstance(src, list) else [src]
            body.append(f"<h2>{t['source']}</h2>")
            for sk in srcs:
                s = SOURCES[sk]
                body.append(f"<p class='src'>{esc(s[lang])} <a href='{s['url']}'>{s['url']}</a> · {t['license']}: {esc(s['license'])}</p>")
            files = [f for f, (sk, _) in DATA_FILES.items() if set(sk.split("+")) & set(srcs)]
            body.append("<p class='files'>" + "".join(f'<a href="../../data/{f}">{f}</a>' for f in files) + "</p>")
            body.insert(4, term_gloss("".join(body), lang))
            (base / "metrics" / f"{m['id']}.html").write_text(page(lang, ml["name"], "".join(body), depth=2, desc=ml["definition"], active="metrics", leaf=metric_leaf(lang, m["id"])), encoding="utf-8")

        # ---------------- metrics index
        body = [f"<h1>{t['metric_list']}</h1>"]
        for lay in ("A", "C", "D"):
            body.append(f"<h2>{LAYERS[lay][lang]}</h2><div class='cards'>")
            for m in METRICS:
                if m["layer"] == lay:
                    body.append(f"<a class='card layer-{lay}' href='{m['id']}.html'><b>{esc(L(m)['name'])}</b><small>{esc(L(m)['definition'])}</small></a>")
            body.append("</div>")
        body.append(term_gloss(re.sub(r"</?a\b[^>]*>", "", "".join(body)), lang))  # 1.18.1: the cards are links, keep their text; 1.24.1: after the cards, the list of terms is long
        (base / "metrics" / "index.html").write_text(page(lang, t["nav_metrics"], "".join(body), depth=2, active="metrics"), encoding="utf-8")

        # ---------------- composers: ranking of every name + top-50 profiles
        (base / "composers").mkdir()
        top50 = set(persons[persons["rank_u1"] <= 50]["composer"])
        cdf = ny_comp.copy()
        cdf["cat"] = cdf["flag"].map(FLAG_LABEL[lang])

        def disp(c):
            return f"{KO_NAME[c]} · {c}" if lang == "ko" and c in KO_NAME else c

        def en_short(c):   # v1 4.03: 'Strauss, Johann, II' -> 'Johann Strauss II'; otherwise the surname
            ps = [x.strip() for x in c.split(",")]
            return f"{ps[1]} {ps[0]} {ps[2]}" if len(ps) == 3 and ps[2] in ("I", "II", "III", "Jr.", "Sr.") else ps[0]

        cdf["name_html"] = cdf["composer"].map(lambda c: f"<a href='{slug(c)}.html'>{esc(disp(c))}</a>" if c in top50 else esc(disp(c)))
        intro = ("뉴욕 필하모닉 공연 기록(1842–43 ~ %s)에 작품이 오른 모든 이름 %s개. 사람 작곡가 %s명과 전승곡·국가·작곡가 미상·공동 표기 등 사람이 아닌 표기를 구분했다. 순위는 사람 작곡가만 매긴다. 상위 50명은 이름을 누르면 프로필 면으로 간다. 작품 연주(U1)는 한 프로그램의 작품 하나 × 연주회 수, 전곡 연주(U2)는 그중 발췌가 아닌 것이다."
                 % (takeaways.season(ny_season.iloc[-1]["season"]), f"{H['ny_strings']:,}", f"{H['ny_persons']:,}")) if lang == "ko" else (
                 "Every name with a work in the New York Philharmonic Performance History (1842–43 to %s): %s names, of which %s are individual composers; traditional, anthem, unattributed and joint credits are labeled separately and not ranked. The top 50 link to profile pages. Work performances (U1) = one work on a program × its concerts; complete performances (U2) exclude excerpts."
                 % (takeaways.season(ny_season.iloc[-1]["season"]), f"{H['ny_strings']:,}", f"{H['ny_persons']:,}"))
        rows = []
        for r in cdf.itertuples():
            rows.append("<tr>" + "".join([
                f"<td class='num' data-v='{'' if pd.isna(r.rank_u1) else int(r.rank_u1)}'>{'' if pd.isna(r.rank_u1) else int(r.rank_u1)}</td>",
                f"<td class='long'>{r.name_html}</td><td>{esc(r.cat)}</td>",
                f"<td class='num' data-v='{r.perf_u1}'>{int(r.perf_u1):,}</td><td class='num' data-v='{r.perf_u2}'>{int(r.perf_u2):,}</td>",
                f"<td class='num' data-v='{r.excerpt_share}'>{r.excerpt_share:.0%}</td>",
                f"<td class='nw'>{esc(r.first_season)}</td><td class='nw'>{esc(r.last_season)}</td><td class='num' data-v='{r.n_seasons}'>{int(r.n_seasons)}</td>",
                f"<td class='num'>{'' if pd.isna(r.birth_year) else int(r.birth_year)}</td><td class='num'>{'' if pd.isna(r.death_year) else int(r.death_year)}</td>",
            ]) + "</tr>")
        heads = [(t["rank"], 1), (t["composer"], 0), (t["category"], 0), (t["perf_u1"], 1), (t["perf_u2"], 1), (t["excerpt"], 1), (t["first"], 0), (t["last"], 0), (t["n_seasons"], 1), (t["born"], 1), (t["died"], 1)]
        tab = (f'<div class="filter"><input placeholder="{t["search"]}…" data-target="allcomp"></div><div class="wrap"><table class="sort" id="allcomp"><thead><tr>'
               + "".join(f'<th class="{"num" if n else ""}">{esc(h)}</th>' for h, n in heads) + "</tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>")
        n_dated = int(ny_comp["wikidata_status"].isin(["ok", "ok_manual"]).sum())
        note = (f"생몰년은 Wikidata(10회 이상 연주된 작곡가를 맞춰 검수, {n_dated}명 확정)에서 왔고 나머지는 비어 있다. 「P.D.Q. 바흐」는 피터 시켈리로 합쳤다. 한국어 표기는 상위 50명에만 붙였고, 국립국어원 외래어 표기 용례를 따랐다(용례에 없는 아이브스는 서울시립교향악단 표기)." if lang == "ko" else
                f"Birth and death years come from Wikidata (composers with 10+ performances, matched and reviewed; {n_dated} confirmed); the rest are blank. 'P.D.Q. Bach' is merged into Peter Schickele.")
        body = [f"<h1>{t['nav_composers']}</h1><p class='lead'>{esc(intro)}</p>", tab, f"<p class='src'>{esc(note)}</p>",
                "<p class='files'>" + "".join(f'<a href="../../data/{f}">{f}</a>' for f in ("nyphil_composer_summary.csv", "aliases/nyphil_composers.csv", "aliases/composer_wikidata.csv")) + "</p>"]
        # 1.18.1: the season range in the lead and the first/last-season columns need the season gloss; say which season is still running
        _prog = [takeaways.season(x) for x in ny_season.loc[~ny_season["season_complete"], "season"]]
        _sg = dict(TERM_GLOSS[lang])["시즌" if lang == "ko" else "season"]
        _sg += ((f" {', '.join(_prog)} 시즌은 아직 진행 중이라, 그 시즌으로 끝나는 칸의 값은 바뀔 수 있다." if lang == "ko" else f" The {', '.join(_prog)} season is still in progress, so values that run to it may change.") if _prog else "")
        body.insert(1, f"<p class='src'>{'낱말 풀이: ' if lang == 'ko' else 'Terms: '}{esc(_sg)}</p>")
        (base / "composers" / "index.html").write_text(page(lang, t["nav_composers"], "".join(body), depth=2, active="composers"), encoding="utf-8")

        comp_leaf = [(disp(x), f"{slug(x)}.html") for x in sorted(top50, key=lambda x: int(persons.loc[persons["composer"] == x, "rank_u1"].iloc[0]))]
        for c in sorted(top50):
            r = persons[persons["composer"] == c].iloc[0]
            g = ny_cs[(ny_cs["composer"] == c)].set_index("season")
            pts1 = [(int(s_.season_start), float(g["share_u1"].get(s_.season, 0.0))) for s_ in ny_done.itertuples()]
            pts2 = [(int(s_.season_start), float(g["perf_u2"].get(s_.season, 0.0)) / float(s_.work_performances)) for s_ in ny_done.itertuples()]
            title = disp(c)
            life = "" if pd.isna(r.birth_year) else f"{int(r.birth_year)}–{'' if pd.isna(r.death_year) else int(r.death_year)}"
            facts = [(t["rank"] + f" ({t['perf_u1']} / {t['perf_u2']})", f"{int(r.rank_u1)} / {int(r.rank_u2)}"), (t["perf_u1"], f"{int(r.perf_u1):,}"), (t["perf_u2"], f"{int(r.perf_u2):,}"),
                     (t["excerpt"], f"{r.excerpt_share:.0%}"), (t["first"] + " – " + t["last"], f"{takeaways.season(r.first_season)}{' ~ ' if lang == 'ko' else ' to '}{takeaways.season(r.last_season)}"), (t["n_seasons"], f"{int(r.n_seasons)}"),
                     (t["peak"], f"{takeaways.season(r.peak_season)} ({r.peak_share:.1%})"), (t["born"] + " – " + t["died"], life or "—")]
            body = [f"<div class='eyebrow'><span class='tag layer'>{LAYERS['D'][lang]}</span><span class='tag'>{'뉴욕 필하모닉 공연 기록' if lang == 'ko' else 'New York Philharmonic performance history'}</span></div><h1>{esc(title)}</h1>",
                    "<p class='lead'>" + esc(
                        (f"{KO_NAME.get(c, c.split(',')[0])}의 작품은 뉴욕 필하모닉 공연 기록에 {takeaways.season(r.first_season)} 시즌부터 {takeaways.season(r.last_season)} 시즌까지 {int(r.n_seasons)}개 시즌에 나온다. "
                         f"작품 연주는 모두 {int(r.perf_u1):,}건으로 작곡가 가운데 {int(r.rank_u1)}위다. 비중이 가장 컸던 시즌은 {takeaways.season(r.peak_season)}{axis.ro(takeaways.season(r.peak_season))}, 그 시즌 작품 연주의 {r.peak_share:.1%}였다."
                         + ("" if r.peak_season in set(ny_done["season"]) else " 이 시즌은 아직 끝나지 않아 값이 바뀔 수 있다."))
                        if lang == "ko" else
                        (f"Works by {en_short(c)} appear in the New York Philharmonic performance history in {int(r.n_seasons)} seasons, from {takeaways.season(r.first_season)} to {takeaways.season(r.last_season)}. "
                         f"They account for {int(r.perf_u1):,} work performances, rank {int(r.rank_u1)} among composers. The largest share came in {takeaways.season(r.peak_season)}: {r.peak_share:.1%} of that season's work performances."
                         + ("" if r.peak_season in set(ny_done["season"]) else " That season is not yet complete, so the value may change."))) + "</p>",
                    "<div class='spec'><dl>" + "".join(f"<dt>{esc(k)}</dt><dd>{esc(v)}</dd>" for k, v in facts) + "</dl></div>",
                    legend([(t["perf_u1"], 0), (t["perf_u2"] + (" (같은 분모)" if lang == "ko" else " (same denominator)"), 1)]),
                    fig_notes.fx(svg_lines([(t['perf_u1'], pts1, 0), (t['perf_u2'], pts2, 1)], '.1%', ylabel=('그 시즌 작품 연주 가운데 이 작곡가의 몫' if lang == 'ko' else "share of the season's work performances"), end_labels=False),
                                 *fig_notes.composer_line(KO_NAME.get(c, c.split(',')[0]) if lang == 'ko' else en_short(c), pts1, lang, takeaways.season(r.peak_season), r.peak_share, r.peak_season in set(ny_done['season'])), lang)]   # 1.22.3: chart notes (CAP_U1U2 is now the 'how' paragraph)
            dr = ny_dec[ny_dec["composer"] == c][["decade", "rank", "share"]].astype({"decade": int, "rank": int})
            dr["decade"] = dr["decade"].astype(str) + ("년대" if lang == "ko" else "s")
            if len(dr):
                body.append(f"<h2>{t['decade_rank']}</h2>" + table_html(dr, [("decade", "10년" if lang == "ko" else "decade", None), ("rank", t["rank"], "d"), ("share", "몫" if lang == "ko" else "share", ".1%")], "dr", lang, filt=False))
            ww = ny_w50[ny_w50["composer"] == c]
            body.append(f"<h2>{t['top_works']}</h2>" + table_html(ww, [("work_title", t["work"], None), ("performances", t["perf_u1"], "d"), ("complete_performances", t["perf_u2"], "d"), ("first_season", t["first"], None), ("last_season", t["last"], None), ("rank", t["rank"] + " (all)", "d")], "ww", lang, filt=False))
            body.append(f"<p class='links'><a href='index.html'>← {t['nav_composers']}</a><a href='../metrics/excerpt_share.html'>{esc(next(L(m)['name'] for m in METRICS if m['id']=='excerpt_share'))} →</a></p>")
            _li = next(i for i, x in enumerate(body) if x.startswith("<p class='lead'>"))
            body.insert(_li + 1, term_gloss("".join(body), lang))  # 1.18.1
            (base / "composers" / f"{slug(c)}.html").write_text(page(lang, title, "".join(body), depth=2, desc=title, active="composers", leaf=dict(
                crumbs=[(t["nav_home"], "../index.html"), (t["nav_composers"], "index.html")], cur=f"{slug(c)}.html",
                groups=[(("상위 50명(작품 연주 순)" if lang == "ko" else "Top 50 (by work performances)"), comp_leaf)])), encoding="utf-8")

        # ---------------- data page
        body = [f"<h1>{t['nav_data']}</h1>"]
        rows = []
        for f, (sk, lay) in DATA_FILES.items():
            n = len(pd.read_csv(OUT / "data" / f))
            derived = table_licence(sk.split("+")).replace("CC-BY-NC-SA-4.0", "CC BY-NC-SA 4.0").replace("CC-BY-SA-4.0", "CC BY-SA 4.0").replace("CC-BY-NC-4.0", "CC BY-NC 4.0").replace("CC-BY-4.0", "CC BY 4.0")
            src_lic = " + ".join(f"{esc(SOURCES[k]['license'])} ({ {'nyphil': 'NY Phil', 'imslp': 'IMSLP', 'wikidata': 'Wikidata', 'ellis': 'Ellis', 'carnegie': 'Carnegie Hall', 'gewandhaus': 'Gewandhaus', 'seoulphil': 'Seoul Phil', 'krorch': 'Suwon and Bucheon sites, Busan record book', 'damusc': 'DaMuSc', 'ordcc32': 'ORD-CC32'}.get(k, k) })" for k in sk.split("+")) if "+" in sk else esc(SOURCES[sk]["license"])
            rows.append(f"<tr><td><a href='../data/{f}'>{f}</a></td><td>{LAYERS[lay][lang]}</td><td class='num'>{n:,}</td><td>{src_lic}</td><td>{derived}</td></tr>")
        body.append(f"<div class='wrap'><table><thead><tr><th>{'파일' if lang=='ko' else 'File'}</th><th>{t['layer']}</th><th class='num'>{'행' if lang=='ko' else 'rows'}</th><th>{'원자료 라이선스' if lang=='ko' else 'Source license'}</th><th>{'이 표의 라이선스' if lang=='ko' else 'This table'}</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>")
        body.append("<p>" + ("「이 표의 라이선스」는 엮은이가 파생 표에 붙인 조건이다. CC BY-NC-SA 원자료(DCML·Sapp·ASAP)에서 만든 표는 그 조건을 이어받아 CC BY-NC-SA 4.0 으로 둔다. DCML 코랄(CC0)에서 나온 행은 NC-SA 행과 한 파일(score_metrics_by_movement.csv)에 섞여 있어 파일 단위로는 NC-SA 로 표시하지만, 그 361행만 따로 쓰는 데에는 엮은이가 조건을 붙이지 않는다. 뉴욕 필·Wikidata 원자료는 CC0 이고, bmetr 는 MIT(코드나 자료를 복제할 때 저작권·허락 고지를 남기는 조건)다. 이 표들은 원자료를 복제한 것이 아니라 엮은이가 계산하거나 검수해 더한 수치이며(aliases/ 의 작곡가 분류표·Wikidata 매칭표 포함), 그 부분에 CC BY 4.0 을 붙인다. bmetr 에서 온 표를 쓸 때는 원저자(Martín-Castro & Ucar 2020)를 함께 밝혀 주기 바란다. imslp/ 의 표는 IMSLP 작품면(CC BY-SA 4.0)을 가공한 것이라 같은 조건(CC BY-SA 4.0)을 이어받는다 — 다른 표와 라이선스가 다르므로 한 파일로 섞지 말기 바란다. ellis/ 의 표는 퍼블릭 도메인 원본(Ellis 1885·1895)을 엮은이가 옮겨 적은 것으로 CC BY 4.0 이다. 원본 악보·MIDI·음원은 이 저장소에 없다." if lang == "ko" else "'This table' is the license the editor attaches to the derived table. Tables built from CC BY-NC-SA sources (DCML, Sapp, ASAP) carry that condition forward as CC BY-NC-SA 4.0. Rows from the DCML chorales (CC0) sit in the same file as NC-SA rows (score_metrics_by_movement.csv), so the file is marked NC-SA, but the editor attaches no condition to those 361 rows used on their own. The NY Phil and Wikidata sources are CC0; bmetr is MIT (copies of its code or data must keep the copyright and permission notice). These tables are not copies of the sources but numbers the editor computed or reviewed (including the composer classification and Wikidata matching tables under aliases/), and CC BY 4.0 applies to that part. When using tables derived from bmetr, please also credit its authors (Martín-Castro & Ucar 2020). Tables under imslp/ are derived from IMSLP work pages (CC BY-SA 4.0) and carry that license forward; please do not merge them into files with differently licensed tables. Tables under ellis/ are the editor's transcription of a public-domain source (Ellis 1885/1895), CC BY 4.0. No original scores, MIDI or audio are redistributed here.") + "</p>")
        body.append("<p>" + ("orch/ 의 표와 aliases/ 의 악단 대조표(1.5)는 뉴욕 필·카네기홀(CC0), 게반트하우스 자료(Hartmann-Enke, CC BY 4.0), 서울시향 공연 정보(공공누리 제1유형)에서 엮은이가 계산하거나 대조한 것으로 CC BY 4.0 이다. 서울시향에서 온 표(seoulphil_works.csv 등)를 쓸 때는 「출처: 서울특별시(서울 열린데이터광장)」를, 게반트하우스에서 온 표를 쓸 때는 원저자를 함께 밝혀 주기 바란다."
                             if lang == "ko" else
                             "Tables under orch/ and the orchestra matching tables under aliases/ (1.5) are the editor's computations and matches from the NY Phil and Carnegie Hall data (CC0), the Gewandhaus data (Hartmann-Enke, CC BY 4.0) and the Seoul Philharmonic data (KOGL Type 1), CC BY 4.0. When using tables derived from the Seoul data (seoulphil_works.csv and others), please credit \"Source: Seoul Metropolitan Government (Seoul Open Data Plaza)\"; for tables from the Gewandhaus data, please credit its author.") + "</p>")
        body.append("<p>" + ("carnegie/ 의 표(홀 · 주최 · 장르의 표와 carnegie/nyphil_comparison_routes12.csv 는 1.24, 나머지는 1.23)와 aliases/carnegie_venue_manual.csv(1.23)는 「카네기홀」 면의 값이다. 카네기홀 공연 기록(CC0)과 뉴욕 필 공연 기록 · Wikidata(CC0)에서 엮은이가 집계하거나 대조한 것으로 CC BY 4.0 이다. 카네기홀의 원 기록은 다시 싣지 않고, 받은 파일의 이름과 SHA-256 해시를 carnegie/raw_files.csv 에 둔다."
                             if lang == "ko" else
                             "Tables under carnegie/ (those by room, presenter and genre and carnegie/nyphil_comparison_routes12.csv from 1.24, the rest from 1.23) and aliases/carnegie_venue_manual.csv (1.23) hold the values of the Carnegie Hall page. They are the editor's counts and matches from the Carnegie Hall performance records (CC0), the NY Phil performance history and Wikidata (CC0), CC BY 4.0. The hall's raw records are not republished; the names and SHA-256 hashes of the downloaded files are in carnegie/raw_files.csv.") + "</p>")
        body.append("<p>" + ("scales/ 의 표(1.6·1.7)는 엮은이가 원 문헌에서 옮기거나 정의에서 계산한 값으로 CC BY 4.0 이다. 다만 1932 카이로 회의 녹음 자료 ORD-CC32(CC BY-NC 4.0)에서 계산한 scales_cairo1932.csv 와 scales.csv 의 두 행(rast_cairo·bayati_cairo)은 원자료 조건을 따라 CC BY-NC 4.0 이다. 석사학위논문 두 편(이용 조건 CC BY-NC-ND·CC BY-NC-SA 2.0 대한민국)에서 수치를 옮긴 가야금 8행(gy_*·sj_*)도 비영리 조건을 따라 CC BY-NC 4.0 으로 둔다. scales.csv 는 이 행들 때문에 파일 단위로 CC BY-NC 4.0 으로 표시하며, 행마다 license 열이 있다."
                             if lang == "ko" else
                             "Tables under scales/ (1.6, 1.7) are values the editor transcribed from the original publications or computed from definitions, CC BY 4.0. The exceptions are scales_cairo1932.csv and two rows of scales.csv (rast_cairo, bayati_cairo), computed from ORD-CC32, the 1932 Cairo Congress recording data (CC BY-NC 4.0), which carry that license; so do the eight gayageum rows (gy_*, sj_*), whose numbers are transcribed from two master's theses licensed CC BY-NC-ND and CC BY-NC-SA 2.0 Korea. Because of those rows scales.csv is marked CC BY-NC 4.0 as a file; each row has a license column.") + "</p>")
        body.append("<p>" + ("파일마다 이 표의 라이선스·원자료·원자료 라이선스를 기계가 읽을 수 있게 적은 목록: <a href='../data/datapackage.json'>datapackage.json</a>(Frictionless Data Package). CSV 만 따로 가져갈 때도 이 목록을 함께 두기 바란다." if lang == "ko" else
                            "A machine-readable list of each file's license, sources and source licenses: <a href='../data/datapackage.json'>datapackage.json</a> (Frictionless Data Package). Please keep it with any CSV you redistribute.") + "</p>")
        # 1.4: two date columns of the bmetr recordings table, which are easy to confuse
        rec_years = pd.read_csv(D / "beethoven_symphony_recordings.csv")["year"]
        odd = sorted(int(v) for v in rec_years.dropna() if v > int(BUILD_DATE[:4]))
        body.append("<h2>" + ("열 설명: 베토벤 교향곡 녹음 표" if lang == "ko" else "Columns: Beethoven symphony recordings") + "</h2><p>" + (
            "beethoven_symphony_recordings.csv(및 이를 이어받은 coda_tempo·duration_ratio 표)의 <b>date</b> 열은 녹음 기간이다 — 원자료(bmetr)의 문자열 그대로이며, 한 해(「1995」)나 기간(「1977-1979」, 「1972- 1975」)으로 적혀 있다. "
            "<b>year</b> 열은 녹음 연도가 아니라 그 전집 음반의 발매 연도다(bmetr 설명서: release date). 원자료의 year 에는 발매 연도로 있을 수 없는 값 %s 이 그대로 들어 있다. "
            "이 사이트에서 녹음 시점이 필요한 곳은 date 를 쓴다: recording_year_start 는 date 의 첫해, 녹음 연도별 템포 추이(beethoven_symphony_conductor_year.csv)의 rec_year_first·rec_year_last·rec_year_mid 는 date 의 첫해·끝해·가운데 해다." % "·".join(map(str, odd))
            if lang == "ko" else
            "In beethoven_symphony_recordings.csv (and the coda_tempo and duration_ratio tables that carry it), <b>date</b> is the recording period, as written in the source (bmetr): a single year ('1995') or a range ('1977-1979', '1972- 1975'). "
            "<b>year</b> is not the recording year but the release year of the album set (bmetr documentation: release date). The source's year column contains the values %s, which cannot be release years, unchanged. "
            "Wherever this site needs the time of recording it uses date: recording_year_start is the first year in date, and rec_year_first, rec_year_last and rec_year_mid in the tempo-trend table (beethoven_symphony_conductor_year.csv) are its first, last and middle years." % " and ".join(map(str, odd))) + "</p>")
        (base / "data.html").write_text(page(lang, t["nav_data"], "".join(body), active="data"), encoding="utf-8")

        # ---------------- method page
        body = [f"<h1>{t['nav_method']}</h1>"]
        if lang == "ko":
            body.append("""<h2>원칙</h2><ul>
<li><b>지표 하나에 정의·공식·표본·한계를 함께 둔다.</b> 야구의 세이버메트릭스가 설득력을 갖는 이유가 그것이라서다.</li>
<li><b>기술 통계와 해석을 가른다.</b> 「반음계 비율이 높다」는 측정이고, 「그래서 더 혁신적이다」는 해석이다. 이 사이트는 앞의 것만 한다.</li>
<li><b>같은 코드가 모든 작곡가를 잰다.</b> 바흐·베토벤·모차르트를 다른 식으로 재면 비교가 아니다.</li>
<li><b>원자료는 공개 코퍼스만 쓴다.</b> 악보·MIDI·음원은 재배포하지 않고 수치만 낸다.</li></ul>""")
        else:
            body.append("""<h2>Principles</h2><ul>
<li><b>Every metric carries its definition, formula, sample and caveats.</b> That is what makes baseball's sabermetrics persuasive.</li>
<li><b>Measurement is kept apart from interpretation.</b> "The chromatic ratio is higher" is a measurement; "so it is more innovative" is a reading. This site does only the former.</li>
<li><b>One codebase measures every composer.</b> Measuring Bach, Beethoven and Mozart differently would not be a comparison.</li>
<li><b>Only open corpora.</b> Scores, MIDI and audio are not redistributed; only the numbers are.</li></ul>""")
        body.append(f"<h2>{t['source']}</h2>")
        for k, s in SOURCES.items():
            body.append(f"<p><b>{k}</b> — {esc(s[lang])} <a href='{s['url']}'>{s['url']}</a> · {t['license']}: {esc(s['license'])}</p>")
        if lang == "ko":
            body.append(f"""<h2>레퍼토리를 세는 단위 (1.1)</h2>
<p>뉴욕 필 기록은 프로그램마다 작품 항목을 적는다. 같은 작품에서 서곡과 아리아를 따로 연주하면 항목이 둘이 된다. 1.0 은 항목 하나를 한 번으로 셌고(U0, 전체 {H['ny_u0']:,}건), 1.1 은 <b>한 프로그램에서 아카이브가 같은 작품 번호로 적은 항목을 한 번</b>으로 센다(U1, {H['ny_u1']:,}건). 같은 원작이라도 다른 작품 번호를 받은 편곡은 따로 센다. 어느 쪽이든 그 프로그램의 연주회 수를 곱한다. 그 가운데 악장·부분 표시가 하나도 없는 것을 전곡 연주(U2, {H['ny_u2']:,}건)로 따로 센다. U2는 기재에서 나온 대리 지표다 — 작품 번호 뒷부분이 부분을 가리키는데 악장 칸이 빈 73쌍은 전곡으로, 표시 없는 항목과 발췌 항목이 섞인 105쌍은 발췌로 잡힌다. 대상은 작곡가가 적힌 작품이 하나라도 있는 프로그램 {H['ny_programs']:,}개다(원자료의 프로그램 기록은 15,074개).</p>
<p>단위에 따라 순위가 달라진다. 바그너는 작품 연주(U1)로 {H['wag_rank_u1']}위지만 발췌가 {H['wag_excerpt']:.0%}여서 전곡 연주(U2)로는 {H['wag_rank_u2']}위다. 그래서 점유율·집중도는 U1 로 내고, 발췌 비율을 따로 지표로 둔다. 1.0 의 네 지표는 표의 「1.0 단위」 열에 옛 정의 그대로 다시 계산해 두었다(완결 시즌 전부에서 1.0 공개값과 일치).</p>
<p>「정기공연만」 계열은 행사 유형이 정기공연(원자료 분류: Subscription Season)인 연주회만 센다. 스타디움·공원·투어·청소년 음악회를 뺀 값이다.</p>
<h2>작곡가 이름 정리</h2>
<p>아카이브의 작곡가 표기는 이미 표준형이어서 악센트·대소문자 변이로 갈리는 이름은 없었다. 대신 사람이 아닌 표기 91개를 분류하고, 한 사람의 필명 1건(P.D.Q. 바흐 → 피터 시켈리)을 합쳤다 — 전승곡(Traditional 등)·국가(Anthem)·작곡가 미상·작품 아님(해설·시연·즉흥)·공동 또는 편곡 복합 표기(「Vivaldi-Bach」, 「Lennon-McCartney」, 사선으로 이은 여러 이름, 밴드·단체명). 이 표기는 모든 분모에 남기되 작곡가로 세지 않는다. 복합 표기를 원작곡가에게 돌리지 않는 것은, 돌리면 편곡자의 몫이 원작곡가 점유율로 들어가기 때문이다. 분류표는 <a href="../data/aliases/nyphil_composers.csv">aliases/nyphil_composers.csv</a>.</p>
<h2>작곡가 생몰년 (Wikidata)</h2>
<p>10회 이상 연주된 작곡가 529명을 Wikidata 에서 이름으로 찾아, 음악 직업을 가진 사람 항목만 후보로 남기고 첫 연주 시즌보다 5년 이상 앞서 태어났는지 대조했다. 후보가 하나뿐이고 대조를 통과한 478명은 자동 확정, 동명이인 후보가 여럿이거나 대조에 걸린 40명은 엮은이가 연주된 작품과 날짜로 하나씩 골랐다(예: 훔퍼딩크는 1936년생 가수가 아니라 1854년생 작곡가). 10명은 확정하지 못해 비워 두었다. 「P.D.Q. 바흐」는 피터 시켈리의 필명이라 작곡가 표에서 시켈리로 합쳤다. 한 항목에 날짜가 여럿이면 선호(preferred) 순위 값을, 없으면 정상 순위 값 가운데 가장 이른 연도를 쓰고, 명백한 오류 1건(과르니에리 몰년 1933 → 1993)은 손으로 고쳤다. 연도는 날짜 값의 연도를 그대로 쓰므로 율리우스력으로 적힌 날짜는 한 해 어긋날 수 있다. 레퍼토리 지표에는 몰년만 쓰이고, 몰년이 없으면 생존으로 본다. 매칭표는 <a href="../data/aliases/composer_wikidata.csv">aliases/composer_wikidata.csv</a>.</p>""")
        else:
            body.append(f"""<h2>Counting unit for repertoire (1.1)</h2>
<p>The NY Phil archive lists work entries per program; an overture and an aria from the same opera are two entries. Version 1.0 counted each entry once (U0, {H['ny_u0']:,} in all); 1.1 counts <b>the entries the archive files under one work number on a program once</b> (U1, {H['ny_u1']:,}). Arrangements given a different work number are counted separately. Either way the count is multiplied by the program's number of concerts. Those with no movement or part named are counted separately as complete performances (U2, {H['ny_u2']:,}). U2 is a proxy from the record: 73 pairs with a part number but an empty movement field count as complete, and 105 pairs mixing unmarked and excerpt entries count as excerpts. The population is the {H['ny_programs']:,} programs with at least one credited work (the source has 15,074 program records).</p>
<p>The unit changes rankings. Wagner is {ordinal(H['wag_rank_u1'])} by work performances (U1) but, with {H['wag_excerpt']:.0%} excerpts, {ordinal(H['wag_rank_u2'])} by complete performances (U2). Shares and concentration therefore use U1, and the excerpt share is its own metric. The four 1.0 metrics are recomputed under the old definition in a '1.0 unit' column (identical to the published 1.0 values for every completed season).</p>
<p>The 'subscription only' series counts only concerts whose event type is Subscription Season, leaving out Stadium, parks, tour and young people's concerts.</p>
<h2>Composer names</h2>
<p>The archive already uses authority forms, so no composer is split by accents or capitalization. Instead, 91 non-person credits are classified and one pen name is merged (P.D.Q. Bach → Peter Schickele): traditional, anthem, unattributed, not a work (talks, demonstrations, improvisation), and joint or arrangement credits ('Vivaldi-Bach', 'Lennon-McCartney', slash-joined names, bands and ensembles). They stay in every denominator but are not counted as composers; joint credits are not assigned to the original composer, since doing so would move an arranger's share into the composer's. Table: <a href="../data/aliases/nyphil_composers.csv">aliases/nyphil_composers.csv</a>.</p>
<h2>Composer dates (Wikidata)</h2>
<p>The 529 composers with 10+ performances were searched by name in Wikidata; only human items with a music occupation were kept and checked against the first NY Phil season (born at least five years earlier). 478 with a single candidate passing the check were accepted automatically; 40 with several same-name candidates or a failed check were resolved by the editor from the works performed and the dates (e.g. Humperdinck the composer, born 1854, not the singer born 1936); 10 remain unresolved and blank. 'P.D.Q. Bach' is Peter Schickele's pen name and is merged into Schickele in the composer tables. Where an item holds several dates the preferred-rank value is used, otherwise the earliest normal-rank year; one clear error (Guarnieri's death, 1933 → 1993) was corrected by hand. Years are taken as written, so a date recorded in the Julian calendar can be one year off. Only death years enter the repertoire metrics; a composer without a death year is treated as living. Table: <a href="../data/aliases/composer_wikidata.csv">aliases/composer_wikidata.csv</a>.</p>""")
        body.append("<h2>" + ("교차 검증" if lang == "ko" else "Cross-check") + "</h2>")
        body.append(("바흐 코랄은 두 개의 독립된 인코딩(DCML MuseScore 판, Sapp Humdrum 판)으로 같은 지표를 계산해 대조했다. 음표 수가 2%% 안에서 일치하는 %d곡에서 아홉 지표의 피어슨 상관은 최소 %.2f 였다." % (H["cross_n"], H["cross_min_r"])) if lang == "ko" else
                    ("The Bach chorales were measured from two independent encodings (DCML MuseScore and Sapp Humdrum). On the %d chorales whose note counts agree within 2%%, the nine metrics correlate at r ≥ %.2f." % (H["cross_n"], H["cross_min_r"])))
        body.append(table_html(cross, [("metric", "지표" if lang == "ko" else "metric", None), ("n", t["n"], "d"), ("dcml_median", "DCML 판 중앙값" if lang == "ko" else "DCML", ".3f"), ("kern_median", "Humdrum 판 중앙값" if lang == "ko" else "Humdrum", ".3f"), ("pearson_r", "피어슨 r" if lang == "ko" else "r", ".3f"), ("median_abs_diff", "차이 절댓값의 중앙값" if lang == "ko" else "|diff| median", ".4f")], "cross", lang, filt=False))
        body.append("<h2>" + ("선행 연구와의 대조" if lang == "ko" else "Comparison with the source paper") + "</h2>")
        body.append(("Martín-Castro & Ucar (2020)는 혼합효과 회귀로 시대연주·시대연주 영향·낭만파 지휘자가 표기보다 각각 6(2)·8(2)·13(2) bpm 느리다고 보고했다. 이 사이트의 단순 중앙값은 %s·%s·%s bpm 으로, 방법이 달라도 같은 그림이다." % (fmt(H["hi"], ".0f"), fmt(H["hii"], ".0f"), fmt(H["rom"], ".1f"))) if lang == "ko" else
                    ("Martín-Castro & Ucar (2020) report, from a mixed-effects regression, that period-instrument (HIP), HIP-influenced and Romantic conductors fall below the marks by 6(2), 8(2) and 13(2) bpm. The plain medians here are %s, %s and %s bpm — the same picture by a simpler route." % (fmt(H["hi"], ".0f"), fmt(H["hii"], ".0f"), fmt(H["rom"], ".1f"))))
        body.append("<h2>" + ("AI 사용 고지" if lang == "ko" else "AI disclosure") + "</h2><p>" + ("지표 설계·코드·본문 초고는 Claude(Anthropic)의 도움으로 작성했고, 엮은이가 원자료와 대조해 검증했다. 수치는 공개 코드로 재현할 수 있다." if lang == "ko" else "Metric design, code and draft text were produced with help from Claude (Anthropic) and verified by the editor against the source data. All numbers are reproducible from the published code.") + "</p>")
        body.append("<h2>" + ("아직 없는 것 (장기 과제)" if lang == "ko" else "Not yet here (long-term)") + "</h2><ul>" + ("".join(f"<li>{x}</li>" for x in ([
            "베토벤 교향곡의 악보 지표 — 기계 판독 총보가 공개돼 있지 않아 악보 인식(OMR)과 사람 교정이 필요하다.",
            "바흐 녹음의 연주 시간 추이(시대연주 운동 전후) — 음반 메타데이터에서 재발매 중복을 걸러야 한다.",
            "지휘자별 템포 통계의 확장 — 베토벤 이외 작곡가.",
            "뉴욕 필 이외 오케스트라의 레퍼토리 — 일괄 공개 데이터가 드물다.",
            "종지 주석이 없는 작품의 종지 지표 — 종지 밀도와 완전 정격 종지 비율은 1.3부터 종지를 주석한 악장에 한해 낸다. 베토벤 현악4중주와 바흐 무반주 바이올린 작품·첼로 모음곡 1·2번은 코퍼스에 종지 주석이 없어 비어 있다."] if lang == "ko" else [
            "Score metrics for the Beethoven symphonies — no open machine-readable full scores; needs OMR plus human correction.",
            "Bach recording durations over time (before/after the period-instrument movement) — requires de-duplicating reissues in release metadata.",
            "Conductor tempo statistics beyond Beethoven.",
            "Repertoire of orchestras other than the New York Philharmonic — bulk open data is rare.",
            "Cadence metrics for works without cadence annotation — cadence density and PAC share have been published since 1.3 for annotated movements only. The Beethoven string quartets, Bach's solo violin works and Cello Suites 1–2 carry no cadence labels in the corpora, so they are blank."]))) + "</ul>")
        body.append("<h2>" + ("변경 이력" if lang == "ko" else "Changelog") + "</h2><ul>" + "".join(f"<li><b>{v}</b> ({d}) — {esc(ko if lang == 'ko' else en)}</li>" for v, d, ko, en in CHANGELOG) + "</ul>")
        (base / "method.html").write_text(page(lang, t["nav_method"], "<div class='prose'>" + "".join(body) + "</div>", active="method"), encoding="utf-8")

        # ---------------- reading edition
        body = [f"<h1>{t['nav_reading']}</h1>"]
        medtab = []
        order = [("Bach", "chorales"), ("Bach", "english_french_suites"), ("Bach", "solo_violin_cello_flute"), ("Beethoven", "string_quartets"), ("Beethoven", "piano_sonatas"), ("Mozart", "piano_sonatas")]
        for comp, coll in order:
            r = {"group": f"{comp} · {t['coll'][coll]}", "n": int(cnt[(comp, coll)])}
            for mid in ["chromatic_ratio", "rhythm_entropy", "offbeat_onset_ratio", "notes_per_quarter", "top_leap_ratio", "chords_per_measure", "seventh_chord_ratio", "local_key_changes_per_100_measures"]:
                r[mid] = med.loc[(comp, coll), mid]
            medtab.append(r)
        medtab = pd.DataFrame(medtab)
        mt_cols = [("group", t["collection"], None), ("n", t["movements"], "d")] + [(mid, L(next(m for m in METRICS if m["id"] == mid))["name"], next(m for m in METRICS if m["id"] == mid)["fmt"]) for mid in medtab.columns[2:]]
        ptype_rows = "".join(f"<tr><td>{t['ptype'][k]}</td><td class='num'>{int(pt.loc[k,'n'])}</td><td class='num'>{fmt(pt.loc[k,'median'], '+.1f')}</td><td class='num'>{fmt(pt.loc[k,'q1'], '+.1f')}</td><td class='num'>{fmt(pt.loc[k,'q3'], '+.1f')}</td></tr>" for k in ("HI", "HI influence", "Romantic"))
        ny_pts_b = [(int(r.season_start), float(r.beethoven_share)) for _, r in ny_done.iterrows()]
        ny_pts_j = [(int(r.season_start), float(r.bach_share)) for _, r in ny_done.iterrows()]
        ny_pts_m = [(int(r.season_start), float(r.mozart_share)) for _, r in ny_done.iterrows()]
        ny_pts_h = [(int(r.season_start), float(r.hhi)) for _, r in ny_done.iterrows()]
        ny_pts_l = [(int(r.season_start), float(r.living_share)) for _, r in ny_done.iterrows()]
        ny_pts_lh = [(int(r.season_start), float(r.living_share_high)) for _, r in ny_done.iterrows()]
        cond_items = [(f"{r.conductor.split(',')[0]} ({t['ptype'][r.ptype]})", r.median_diff_bpm, PTYPE_COLOR[r.ptype]) for r in cond.itertuples()]
        # 1.22.3: chart notes for the reading edition (numbers from the same lists the charts draw)
        _nm = str(int(cond["n_movements"].min())) if cond["n_movements"].nunique() == 1 else f"{int(cond['n_movements'].min())}~{int(cond['n_movements'].max())}"
        _xl_bpm = axis.axis(next(m_ for m_ in METRICS if m_["id"] == "coda_tempo_diff_bpm"), lang)   # the same axis title as the metric page
        RD = {"cond": fig_notes.fx(svg_bars(cond_items, '+.1f', xlabel=_xl_bpm), *fig_notes.metric_coda(cond_items, lang, _nm, H['faster_n'], H['faster_of'], years=False), lang)}
        _ser = [('Beethoven', ny_pts_b, 1), ('Mozart', ny_pts_m, 2), ('Bach', ny_pts_j, 0)]
        _mz = [takeaways.season(r.season) for _, r in ny_done.iterrows() if float(r.mozart_share) > 0.20]
        RD["shares"] = fig_notes.fx(svg_lines(_ser, '.0%', ylabel=('시즌 작품 연주 점유율' if lang == "ko" else 'share of work performances per season')),
                                    *fig_notes.reading_shares(_ser, lang, _mz, float(pd.Series([y for _, y in ny_pts_j]).median())), lang)
        _hhi_txt = ((f"집중도는 {H['ny_first_hhi']:.3f}(그 시즌에 연주된 작곡가 {H['ny_first_comp']}명 — 약 {round(1 / H['ny_first_hhi'])}명이 고르게 나눠 가진 것과 같은 집중도)에서 {H['ny_last_hhi']:.3f}(작곡가 {H['ny_last_comp']}명 — 약 {round(1 / H['ny_last_hhi'])}명 균등 상당)로. 해마다 오르내리지만 첫 시즌과 최근 시즌을 비교하면 레퍼토리는 크게 넓어졌다.")
                    if lang == "ko" else
                    (f"Concentration falls from {H['ny_first_hhi']:.3f} ({H['ny_first_comp']} composers performed that season; as concentrated as about {round(1 / H['ny_first_hhi'])} equal composers) to {H['ny_last_hhi']:.3f} ({H['ny_last_comp']} composers; about {round(1 / H['ny_last_hhi'])} equal ones). It swings from season to season, but comparing the first season with the latest, the repertoire has widened considerably."))
        RD["hhi"] = fig_notes.fx(svg_lines([('HHI', ny_pts_h, 2)], '.3f', ylabel=('작곡가 집중도 (HHI) · 위일수록 소수 작곡가에게 몰려 있다' if lang == "ko" else 'composer concentration (HHI) · higher = more concentrated on a few composers')),
                                 *fig_notes.reading_hhi([('HHI', ny_pts_h, 2)], lang, _hhi_txt), lang)
        _ls = [(('생존 작곡가' if lang == "ko" else 'living composers'), ny_pts_l, 0), (('상한' if lang == "ko" else 'upper bound'), ny_pts_lh, 1)]
        RD["living"] = fig_notes.fx(svg_lines(_ls, '.0%', ylabel=('생존 작곡가 점유율' if lang == "ko" else 'living-composer share')),
                                    *fig_notes.reading_living(_ls, lang, ("완결 시즌별. 상한은 생몰년 미확인 작곡가를 모두 생존으로 둔 값이다." if lang == "ko" else "Completed seasons. The upper bound treats composers without dates as living.")), lang)
        if lang == "ko":
            body.append(f"""<p class="lead">야구는 타율과 OPS로 선수를 읽는다. 서양 고전 음악도 악보와 녹음이 데이터로 공개된 만큼은 같은 일을 할 수 있다. 이 판은 수치 사이트의 핵심 결과를 글로 읽는 판이다. 지표 하나하나의 정의와 전체 표는 <a href="metrics/index.html">지표</a> 면에 있다.</p>
<h2>1. 악보 — 바흐 {H['n_bach']}악장, 베토벤 {H['n_beet']}악장, 모차르트 {H['n_moz']}악장</h2>
<p>공개 주석 코퍼스에서 바흐의 코랄(루터교 찬송가 선율에 네 성부 화성을 붙인 짧은 곡)·영국 및 프랑스 모음곡·무반주 독주곡, 베토벤의 현악4중주 전곡과 피아노 소나타 28곡(22·25·27·28번은 코퍼스에 없다), 모차르트의 피아노 소나타 18곡을 가져와 같은 코드로 쟀다. 음표 {H['n_notes']:,}개다. 아래는 모음별 중앙값이다.</p>
{table_html(medtab, mt_cols, 'medtab', lang, filt=False)}
<p>세 가지가 눈에 띈다. 첫째, <b>반음계 비율</b>은 코랄(0.06)에서 베토벤 소나타(0.15)까지 두 배 넘게 벌어지지만, 바흐 무반주 독주곡(0.11)과 베토벤 4중주(0.13)는 가깝다 — 작곡가 사이의 간격이 편성 사이의 간격보다 작을 수 있다는 뜻이고, 「바로크는 온음계, 고전은 반음계」라는 통념을 이 표만으로 세울 수는 없다(장르를 통제한 비교는 아니다). 둘째, <b>화성 리듬</b>은 반대 방향이다. 바흐 모음곡은 마디당 세 화음, 베토벤은 두 화음 미만으로, 베토벤이 한 화음을 더 오래 끈다. 셋째, <b>최상성부 도약 비율</b>은 코랄 소프라노(0.14)가 가장 낮고 베토벤 소나타(0.50)가 가장 높다. 성악적 선율과 기악적 분산화음의 차이가 숫자로 그대로 나온다.</p>
<p>모차르트와 베토벤의 피아노 소나타는 편성과 장르가 같아 이 사이트에서 가장 통제된 비교다(베토벤은 28곡 91악장, 화성 지표는 화성 주석이 있는 64악장). 반음계 비율은 모차르트 {H['son_moz_chromatic_ratio']:.3f}·베토벤 {H['son_bee_chromatic_ratio']:.3f}, 부속화음 비율은 {H['son_moz_applied_chord_ratio']:.3f}·{H['son_bee_applied_chord_ratio']:.3f}, 최상성부 도약 비율은 {H['son_moz_top_leap_ratio']:.2f}·{H['son_bee_top_leap_ratio']:.2f}{axis.ro(format(H['son_bee_top_leap_ratio'], '.2f'))} 모두 베토벤이 높다. 그런데 100마디당 국지 조성 전환은 모차르트가 {H['son_moz_local_key_changes_per_100_measures']:.1f}회로 베토벤({H['son_bee_local_key_changes_per_100_measures']:.1f}회)보다 많다. 조를 더 자주 옮기면서 조표 밖 음은 덜 쓰는 셈이다. 짧은 거리의 전조를 자주 하는 쪽과 한 조 안에서 반음계를 더 쓰는 쪽의 차이로 읽을 수도 있지만, 이 표만으로 그 해석을 세우지는 않는다.</p>
<div class="note">이 숫자는 「무엇이 다른가」를 말하지 「왜」나 「누가 낫나」를 말하지 않는다. 편성·장르·주석자가 모두 다르다는 점을 표의 한계 칸에 적어 두었다.</div>
<h2>2. 베토벤의 메트로놈 — 지휘자 {H['n_cond']}명은 표기보다 얼마나 느린가</h2>
<p>베토벤은 교향곡 1~8번에 메트로놈 숫자를 남겼고, 그것이 너무 빠르다는 논란이 두 세기째다. Martín-Castro와 Ucar(2020)는 지휘자 36명의 전집 녹음 {H['n_tracks']:,}트랙에서 템포를 추출했다. 그 공개 데이터를 다시 집계하면 다음과 같다(교향곡 9번은 원저자처럼 제외). 표와 그림의 값은 측정한 템포에서 메트로놈 표기를 뺀 차이이고, 단위 bpm 은 1분에 치는 박의 수(beats per minute)다. −12면 표기보다 1분에 12박 느리다는 뜻이다.</p>
<div class="wrap"><table><thead><tr><th>연주 양식</th><th class="num">악장·지휘자 조합</th><th class="num">중앙값 (bpm)</th><th class="num">1사분위</th><th class="num">3사분위</th></tr></thead><tbody>{ptype_rows}</tbody></table></div>
<p>낭만파 지휘자는 중앙값으로 분당 {abs(H['rom']):.1f}박 느리고, 시대악기 지휘자도 {abs(H['hi']):.0f}박 느리다. <b>지휘자별 중앙값이 표기보다 빠른 사람은 36명 중 한 명도 없다.</b> 다만 악장 하나하나로 보면 {H['faster_of']:,}건 가운데 {H['faster_n']}건({H['faster_n']/H['faster_of']:.1%})은 표기보다 빠르다 — 느린 쪽으로 치우친 것이지 모든 연주가 느린 것은 아니다. 원저자는 이 13 bpm 가량의 간격이 그 시대 멜첼 메트로놈 추의 높이(눈금에서 15 mm = 12 bpm)와 맞아떨어진다는 점에서 베토벤이 눈금을 잘못 읽었을 가능성을 제기했다. 그 해석의 옳고 그름과 무관하게, 「지휘자 36명이 모두 평균적으로 느리다」는 사실 자체는 데이터에서 확인된다.</p>
{legend([(t['ptype'][k], v) for k, v in PTYPE_COLOR.items()])}{RD['cond']}
{length_pages.section(lang, D, PTYPE_COLOR, t['ptype'])}
<h2>3. 피아니스트들은 같은 곡을 얼마나 다르게 치는가</h2>
<p>ASAP 데이터셋에서 악보와 박 수가 맞는 연주는 바흐 평균율 {H['asap_bach_pieces']}곡({H['asap_bach_perf']}연주)과 베토벤 소나타 {H['asap_beet_pieces']}악장({H['asap_beet_perf']}연주, 원자료 271개 중 12개 제외)이다. 이 가운데 MAESTRO 와 이어진 연주는 국제 피아노 e-콩쿠르 녹음이고, 나머지의 출처는 따로 확인하지 않았다. 1.1에서 더한 모차르트는 {H['asap_moz_pieces']}곡·{H['asap_moz_perf']}연주뿐이라 아래 비교에서 빼고 지표 면의 표에만 실었다.</p>
<ul><li><b>연주자 간 템포 산포</b>(연주가 2개 이상인 바흐 40곡·베토벤 33악장) 중앙값: 바흐 {H['asap_bach_cv']:.3f}, 베토벤 {H['asap_beet_cv']:.3f}. 곡마다 연주별 평균 템포가 흩어진 정도를 표본 표준편차 ÷ 평균(변동계수)으로 재면, 그 가운데 값이 바흐 {H['asap_bach_cv']:.1%}, 베토벤 {H['asap_beet_cv']:.1%}다.</li>
<li><b>박 단위 템포 흔들림</b>(루바토) 중앙값: 바흐 {H['asap_bach_rub']:.3f}, 베토벤 {H['asap_beet_rub']:.3f}. 베토벤에서 박마다 더 많이 늘고 준다.</li>
<li><b>강약 폭</b>(velocity 표준편차) 중앙값: 바흐 {H['asap_bach_vel']:.1f}, 베토벤 {H['asap_beet_vel']:.1f}. 셈여림 대비는 베토벤이 뚜렷이 크다.</li></ul>
<h2>4. 180년의 레퍼토리 — 뉴욕 필하모닉</h2>
<p>1842년 12월 7일 첫 연주회(베토벤 5번으로 시작했다)부터 {H['ny_last_season']} 시즌(악단의 한 해 공연 주기. 보통 가을에 시작해 이듬해까지 이어져 두 해로 적는다)까지 {H['ny_programs_complete']:,}개 프로그램이 공개돼 있다(진행 중인 시즌까지 {H['ny_programs']:,}개; 뉴욕 심포니·스타디움 콘서트 등 아카이브가 함께 보존한 관련 단체의 프로그램 포함). 작품이 오른 이름은 {H['ny_strings']:,}개, 그중 사람 작곡가가 {H['ny_persons']:,}명이다. 전 작곡가 순위는 <a href="composers/index.html">작곡가</a> 면에 있다.</p>
<p><b>무엇을 한 번으로 세느냐가 먼저다.</b> 기록의 작품 항목 가운데 3분의 1 이상이 서곡·전주곡·아리아 같은 발췌다. 1.1은 한 프로그램에 오른 작품 하나를 한 번으로 세고(작품 연주 {H['ny_u1']:,}건), 그중 발췌가 아닌 것을 전곡 연주({H['ny_u2']:,}건)로 따로 센다. 작품 연주로 가장 많이 오른 것은 {esc(KO_NAME.get(H['ny_all_top_composer'], H['ny_all_top_composer']))}의 {esc(H['ny_all_top'])}(아카이브 표기, {H['ny_all_top_n']:,}회)인데 전곡은 {H['ny_all_top_u2']}회뿐이고 나머지는 1막 전주곡 등 발췌다. 전곡 연주로는 {esc(KO_NAME.get(H['ny_u2_top_composer'], H['ny_u2_top_composer']))}의 {esc(H['ny_u2_top'])}({H['ny_u2_top_n']:,}회)가 1위다. 바그너는 작품 연주로 {H['wag_rank_u1']}위, 전곡 연주로 {H['wag_rank_u2']}위다. 발췌 비율 자체도 1840년대 {H['dec_excerpt_1840']:.0%}(10년 중앙값)에서 1990년대 {H['dec_excerpt_1990']:.0%}까지 내려갔다가 2020년대 {H['dec_excerpt_2020']:.0%}로 올랐다.</p>
{legend([('Beethoven', 1), ('Mozart', 2), ('Bach', 0)])}{RD['shares']}
{RD['hhi']}
<p><b>넓어졌지만 오래된 쪽으로 넓어졌다.</b> 연주 시점에 살아 있던 작곡가의 몫은 1840년대 {H['dec_living_1840']:.0%}(10년 중앙값)에서 1990년대 {H['dec_living_1990']:.0%}까지 떨어졌다가 2020년대 {H['dec_living_2020']:.0%}로 올랐다. 연주된 음악의 작곡가가 사망한 지 몇 년 되었는지(작품 연주로 가중한 중앙값)는 {H['ny_first_season']} 시즌 {H['ny_first_age']:.0f}년에서 {H['ny_last_season']} 시즌 {H['ny_last_age']:.0f}년이다. 다만 최근 시즌은 생몰년을 확인하지 못한 신진 작곡가가 많아, {H['ny_last_season']} 시즌의 생존 작곡가 점유율 {H['ny_last_living']:.1%}는 하한 {H['ny_last_living_lo']:.1%}와 상한 {H['ny_last_living_hi']:.1%} 사이에 있다고 읽어야 한다.</p>
{RD['living']}
<p>최다 연주 작곡가 명단은 생각보다 자주 바뀐다. 10년 단위 상위 10명이 앞 10년과 겹치는 정도(자카드 지수)의 중앙값은 {H['turn_med10']:.2f}로, 10명 중 7명 남짓이 남고 서너 명이 바뀐다(<a href="metrics/canon_turnover.html">정전 회전율</a>).</p>
<h2>5. 한계와 다음</h2>
<p>이 판에 없는 것이 무엇인지가 있는 것만큼 중요하다. 베토벤 교향곡은 연주 지표만 있고 악보 지표가 없다(기계 판독 총보가 없어서다). 바흐의 녹음 데이터는 피아노 연주뿐이고, 시대악기 운동 전후의 연주 시간 변화는 아직 재지 못했다. 레퍼토리는 한 오케스트라의 기록이다. 각 지표의 한계 칸과 <a href="method.html">방법·출처</a> 면의 장기 과제 목록이 그 빈자리를 적어 둔다.</p>""")
        else:
            body.append(f"""<p class="lead">Baseball reads its players through batting average and OPS. Classical music can do the same, to the extent that scores and recordings are available as open data. This is the reading edition of the site's main results; definitions and full tables live under <a href="metrics/index.html">Metrics</a>.</p>
<h2>1. Scores — {H['n_bach']} Bach, {H['n_beet']} Beethoven and {H['n_moz']} Mozart movements</h2>
<p>From open annotated corpora: Bach's chorales (short four-part harmonizations of Lutheran hymn tunes), English and French Suites and solo works; Beethoven's complete string quartets and 28 piano sonatas (Nos. 22, 25, 27 and 28 are not in the corpus); Mozart's 18 piano sonatas — {H['n_notes']:,} notes, measured by one codebase. Medians by collection:</p>
{table_html(medtab, mt_cols, 'medtab', lang, filt=False)}
<p>Three things stand out. First, the <b>chromatic ratio</b> more than doubles from the chorales (0.06) to Beethoven's sonatas (0.15), yet Bach's solo works (0.11) and Beethoven's quartets (0.13) sit close together — the gap between composers can be smaller than the gap between forces, so this table alone cannot establish the cliché "Baroque diatonic, Classical chromatic" (it is not a genre-controlled comparison). Second, <b>harmonic rhythm</b> runs the other way: Bach's suites change chord about three times a bar, Beethoven fewer than twice, so Beethoven holds each chord longer. Third, the <b>top-line leap ratio</b> is lowest in chorale sopranos (0.14) and highest in Beethoven's sonatas (0.50): vocal line versus instrumental figuration, in one number.</p>
<p>Mozart's and Beethoven's piano sonatas share instrument and genre, which makes them the most controlled comparison on this site (Beethoven: 28 sonatas, 91 movements; harmony metrics on the 64 movements with harmony annotations). The chromatic ratio (Mozart {H['son_moz_chromatic_ratio']:.3f}, Beethoven {H['son_bee_chromatic_ratio']:.3f}), the applied-chord ratio ({H['son_moz_applied_chord_ratio']:.3f}, {H['son_bee_applied_chord_ratio']:.3f}) and the top-line leap ratio ({H['son_moz_top_leap_ratio']:.2f}, {H['son_bee_top_leap_ratio']:.2f}) are all higher in Beethoven. Yet Mozart changes local key more often: {H['son_moz_local_key_changes_per_100_measures']:.1f} times per 100 bars against {H['son_bee_local_key_changes_per_100_measures']:.1f}. He moves key more often while using fewer notes outside the signature. One could read this as frequent short-range modulation versus more chromaticism within a key, but the table alone does not establish that reading.</p>
<div class="note">These numbers say what differs, not why or which is better. Forces, genre and annotators all differ; the caveats column on each metric page says so.</div>
<h2>2. Beethoven's metronome — how far below the marks do {H['n_cond']} conductors play?</h2>
<p>Beethoven left metronome marks for Symphonies 1–8, and for two centuries they have been called too fast. Martín-Castro and Ucar (2020) extracted tempi from {H['n_tracks']:,} tracks by 36 conductors. Re-aggregating their open data (Symphony 9 excluded, as in the paper). Values in the table and chart are the measured tempo minus the metronome mark, in bpm (beats per minute): −12 means twelve beats a minute slower than the mark.</p>
<div class="wrap"><table><thead><tr><th>Performance style</th><th class="num">movement × conductor</th><th class="num">median (bpm)</th><th class="num">Q1</th><th class="num">Q3</th></tr></thead><tbody>{ptype_rows}</tbody></table></div>
<p>Romantic conductors sit {abs(H['rom']):.1f} beats a minute below the marks at the median; even period-instrument conductors are {abs(H['hi']):.0f} below. <b>No conductor's median is faster than the marks.</b> Movement by movement, though, {H['faster_n']} of {H['faster_of']:,} readings ({H['faster_n']/H['faster_of']:.1%}) run faster: the distribution leans slow, but not every performance is slow. The authors note that this gap of about 13 bpm matches the height of the weight on a Maelzel metronome of the period (15 mm on its scale = 12 bpm) and suggest Beethoven misread the scale. Whatever one makes of that reading, the fact that all 36 conductors are slower on average is borne out by the data.</p>
{legend([(t['ptype'][k], v) for k, v in PTYPE_COLOR.items()])}{RD['cond']}
{length_pages.section(lang, D, PTYPE_COLOR, t['ptype'])}
<h2>3. How differently do pianists play the same piece?</h2>
<p>ASAP aligns {H['asap_bach_perf']} performances of {H['asap_bach_pieces']} Well-Tempered Clavier pieces and {H['asap_beet_perf']} performances of {H['asap_beet_pieces']} Beethoven sonata movements to their scores, beat by beat (12 of the 271 Beethoven performances whose beat counts do not match the score are left out). Those linked to MAESTRO are International Piano-e-Competition recordings; the source of the rest was not checked. Mozart, added in 1.1, has only {H['asap_moz_pieces']} pieces and {H['asap_moz_perf']} performances, so it is left out of the comparison below and shown only in the metric tables.</p>
<ul><li><b>Across-performer tempo spread</b> (median CV over pieces with two or more performances: 40 Bach, 33 Beethoven): Bach {H['asap_bach_cv']:.3f}, Beethoven {H['asap_beet_cv']:.3f}. Measured as the sample standard deviation of each performance's mean tempo within a piece divided by their mean (the coefficient of variation), the middle value over pieces is {H['asap_bach_cv']:.1%} for Bach and {H['asap_beet_cv']:.1%} for Beethoven.</li>
<li><b>Beat-to-beat tempo change</b> (rubato): Bach {H['asap_bach_rub']:.3f}, Beethoven {H['asap_beet_rub']:.3f}. More stretching per beat in Beethoven.</li>
<li><b>Dynamic spread</b> (velocity SD): Bach {H['asap_bach_vel']:.1f}, Beethoven {H['asap_beet_vel']:.1f}. Markedly wider dynamics in Beethoven.</li></ul>
<h2>4. 180 years of repertoire — the New York Philharmonic</h2>
<p>{H['ny_programs_complete']:,} programs are publicly available, from the first concert on December 7, 1842 (it opened with Beethoven's Fifth) to the {H['ny_last_season']} season (an orchestra's yearly cycle of concerts, which usually starts in the fall and runs into the next year, hence the two years) ({H['ny_programs']:,} including the season in progress; the archive also holds programs of related bodies such as the New York Symphony and the Stadium concerts, which are included). {H['ny_strings']:,} names appear, {H['ny_persons']:,} of them individual composers; the full ranking is on the <a href="composers/index.html">Composers</a> page.</p>
<p><b>What counts as one comes first.</b> More than a third of the archive's work entries are excerpts — overtures, preludes, arias. Version 1.1 counts each work on a program once ({H['ny_u1']:,} work performances) and, separately, those that are not excerpts ({H['ny_u2']:,} complete performances). The most performed work is {esc(H['ny_all_top_composer'].split(',')[0])}'s {esc(H['ny_all_top'])} (as titled in the archive; {H['ny_all_top_n']:,} times), but only {H['ny_all_top_u2']} of those were complete; the rest are excerpts such as the Act I prelude. By complete performances the leader is {esc(H['ny_u2_top_composer'].split(',')[0])}'s {esc(H['ny_u2_top'])} ({H['ny_u2_top_n']:,}). Wagner ranks {ordinal(H['wag_rank_u1'])} by work performances and {ordinal(H['wag_rank_u2'])} by complete performances. The excerpt share itself fell from {H['dec_excerpt_1840']:.0%} in the 1840s (decade median) to {H['dec_excerpt_1990']:.0%} in the 1990s and rose to {H['dec_excerpt_2020']:.0%} in the 2020s.</p>
{legend([('Beethoven', 1), ('Mozart', 2), ('Bach', 0)])}{RD['shares']}
{RD['hhi']}
<p><b>Wider, but wider toward the past.</b> The share of composers alive at the time fell from {H['dec_living_1840']:.0%} in the 1840s (decade median) to {H['dec_living_1990']:.0%} in the 1990s and rose to {H['dec_living_2020']:.0%} in the 2020s. The time since the composers' deaths (median weighted by work performances) went from {H['ny_first_age']:.0f} years in {H['ny_first_season']} to {H['ny_last_age']:.0f} in {H['ny_last_season']}. Recent seasons include many emerging composers without dates, so the {H['ny_last_season']} living share of {H['ny_last_living']:.1%} should be read as lying between {H['ny_last_living_lo']:.1%} and {H['ny_last_living_hi']:.1%}.</p>
{RD['living']}
<p>The list of most-performed composers changes more than one might think. The median overlap (Jaccard) of each decade's top 10 with the previous decade's is {H['turn_med10']:.2f}: roughly seven of ten stay and three or four change (<a href="metrics/canon_turnover.html">canon turnover</a>).</p>
<h2>5. Limits and next steps</h2>
<p>What is missing matters as much as what is here. The Beethoven symphonies have performance metrics but no score metrics (no open machine-readable full scores). Bach's performance data is piano only; the change in recorded durations around the period-instrument movement is not yet measured. The repertoire series is one orchestra. The caveats on each metric page and the long-term list under <a href="method.html">Method & sources</a> record those gaps.</p>""")
        (base / "reading.html").write_text(page(lang, t["nav_reading"], "<div class='prose'>" + "".join(body) + "</div>", active="reading"), encoding="utf-8")

        # ---------------- works & history (1.2)
        history_pages.build(lang, base / "history.html", page)
        orchestra_pages.build(lang, base / "orchestras.html", page)
        carnegie_venue_pages.build(lang, base / "carnegie.html", page)
        rankings_pages.build(lang, base / "rankings.html", page)   # 1.25: ranking lists side by side (tables under data/derived/rankings/)
        harmony_pages.build(lang, base / "harmony.html", page)
        scales_pages.build(lang, base / "scales.html", page)
        sonata_pages.build(lang, base / "sonatas.html", page, svg_strip, legend, table_html, takeaways.stat_spec)
        romantic_pages.build(lang, base / "romantic.html", page, svg_strip, legend, table_html, takeaways.stat_spec)
        piecemap_pages.build(lang, base / "map.html", page, svg_strip, legend, table_html, takeaways.stat_spec)
        genre_pages.build(lang, base / "genres.html", page, table_html)
        profile_pages.build(lang, base / "profiles.html", page, table_html)

        # ---------------- home
        cards = [
            (f"{H['n_movements']}", "악장 측정 (바흐 %d · 베토벤 %d · 모차르트 %d)" % (H['n_bach'], H['n_beet'], H['n_moz']) if lang == "ko" else "movements measured (Bach %d · Beethoven %d · Mozart %d)" % (H['n_bach'], H['n_beet'], H['n_moz']), "metrics/chromatic_ratio.html"),
            (f"{H['ny_persons']:,}", "뉴욕 필 1842~2026에 연주된 작곡가" if lang == "ko" else "composers performed by the NY Phil, 1842–2026", "composers/index.html"),
            ("1361–1885", "A음 높이의 역사 — Ellis 측정표 242건" if lang == "ko" else "the pitch of a′ — 242 measurements tabulated by Ellis", "history.html#s7"),
            (f"{fmt(H['rom'], '+.1f')} bpm", "낭만파 지휘자의 베토벤 표기 대비 중앙값" if lang == "ko" else "Romantic conductors vs Beethoven's marks (median)", "metrics/coda_tempo_diff_bpm.html"),
            (f"{H['asap_bach_perf']+H['asap_beet_perf']}", "박 단위 정렬된 피아노 연주" if lang == "ko" else "beat-aligned piano performances", "metrics/tempo_cv_across_performers.html"),
            (f"{H['ny_first_beet']:.0%} → {H['ny_last_beet']:.0%}", f"뉴욕 필 베토벤 점유율, {H['ny_first_season']} → {H['ny_last_season']}" if lang == "ko" else f"NY Phil Beethoven share, {H['ny_first_season']} → {H['ny_last_season']}", "metrics/beethoven_share.html"),
        ]
        body = [f"<div class='hero'><h1>{t['site']}</h1><p class='lead'>{t['tagline']}</p></div><div class='stats'>" + "".join(f"<a class='stat' href='{h}'><span class='n'>{esc(v)}</span><small>{esc(d)}</small></a>" for v, d, h in cards) + "</div>"]
        body.append(("<p class='lead' style='margin-top:.4rem'>세이버메트릭스가 야구를 바꾼 것은 통계 그 자체가 아니라 <b>지표마다 정의·공식·표본·한계를 공개한 것</b>이었다. 이 사이트는 서양 고전 음악에 같은 틀을 적용한다. 공개 악보 코퍼스와 연주 데이터셋에서 수치를 뽑고, 지표 하나에 페이지 하나를 둔다. 바흐와 베토벤으로 시작해 1.1에서 모차르트와 뉴욕 필의 전 작곡가 레퍼토리를 더했다.</p>" if lang == "ko" else
                     "<p class='lead' style='margin-top:.4rem'>What sabermetrics changed in baseball was not the statistics themselves but <b>publishing each metric's definition, formula, sample and caveats</b>. This site applies that frame to Western classical music: numbers extracted from open score corpora and performance datasets, one page per metric. It began with Bach and Beethoven; version 1.1 added Mozart and the New York Philharmonic's repertoire covering every composer.</p>"))
        for lay in ("A", "C", "D"):
            body.append(f"<h2>{LAYERS[lay][lang]}</h2><div class='cards'>")
            for m in METRICS:
                if m["layer"] == lay:
                    body.append(f"<a class='card layer-{lay}' href='metrics/{m['id']}.html'><b>{esc(L(m)['name'])}</b><small>{esc(L(m)['definition'])}</small></a>")
            body.append("</div>")
        body.append(f"<h2>{LAYERS['B'][lang]}</h2><div class='cards'>" + "".join(
            f"<a class='card layer-D' href='history.html#s{i}'><b>{esc(n)}</b><small>{esc(d)}</small></a>" for i, n, d in (
                (1, "경력 띠" if lang == "ko" else "Career ribbons", "작곡가 10명이 해마다 쓴 작품을 장르별로" if lang == "ko" else "what ten composers wrote each year, by genre"),
                (3, "쓴 시기와 연주 비율" if lang == "ko" else "When it was written, how much it is played", "어느 시기 작품이 뉴욕 필에서 많이 연주되나" if lang == "ko" else "which periods of a composer's output the NY Phil plays"),
                (5, "템포 지시어" if lang == "ko" else "Tempo markings", "교향곡 악장 줄의 템포어 구성과 자국어 지시어" if lang == "ko" else "tempo words in symphony movement lists, and vernacular markings"),
                (6, "악기 사용 변천" if lang == "ko" else "Instrument use", "교향곡 편성란에 이름이 오른 악기의 비율" if lang == "ko" else "share of symphonies naming each instrument"),
                (7, "A음 높이의 역사" if lang == "ko" else "The pitch of a′", "1361~1885년 소리굽쇠·오르간 측정값" if lang == "ko" else "forks and organ pipes measured, 1361–1885"))) + "</div>")
        body.append(f"<p class='links'><a href='reading.html'>{t['nav_reading']} →</a><a href='data.html'>{t['nav_data']} →</a><a href='method.html'>{t['nav_method']} →</a></p>")
        (base / "index.html").write_text(page(lang, t["nav_home"], "".join(body), active="home"), encoding="utf-8")

    # root redirect by browser language
    (OUT / "index.html").write_text("""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Classical Music Metrics</title>
<script>var l=(navigator.language||'').toLowerCase().indexOf('ko')==0?'ko':'en';location.replace(l+'/index.html');</script>
<meta http-equiv="refresh" content="1;url=en/index.html"></head><body><p><a href="ko/index.html">한국어</a> · <a href="en/index.html">English</a></p></body></html>""", encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    # 1.4: language link to the same page in the other language; Korean pages write year ranges with a wave dash
    # (seasons such as 1842–43 keep their dash — they name one season, not a range of years)
    import re as _re
    for lang, other in (("ko", "en"), ("en", "ko")):
        for fp in (OUT / lang).rglob("*.html"):
            rel = fp.relative_to(OUT / lang).as_posix()
            h = fp.read_text(encoding="utf-8")
            h, k = _re.subn(r'(class="lang" href="(?:\.\./)*)' + other + r'/index\.html"', lambda mm: mm.group(1) + other + "/" + rel + '"', h)
            if k != 1:
                raise SystemExit(f"language link not found once in {fp}")
            if lang == "ko":
                parts = _re.split(r"(<script\b.*?</script>|<style\b.*?</style>)", h, flags=_re.S)
                h = "".join(p if p.startswith(("<script", "<style")) else _re.sub(r"(?<![\w./=\"-])(\d{4})[\u2013-](\d{4})(?![\w./-])", r"\1~\2", p) for p in parts)
            fp.write_text(h, encoding="utf-8")
    section_ids.check_pairs(OUT)  # 1.19: the same section ids in Korean and in English on every page
    print("built", OUT, "metrics", len(METRICS))


if __name__ == "__main__":
    main()
