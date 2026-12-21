# -*- coding: utf-8 -*-
"""Metric registry: one entry per published metric, in Korean and English.
The site builder reads this; nothing about a metric is defined elsewhere.

Fields
  id        column name in the derived CSV
  layer     A score / C performance / D repertoire
  table     derived CSV the metric lives in
  unit      display unit
  fmt       python format spec
  ko/en     name, definition, formula (plain text), reading (how to read it), caveat
"""

LAYERS = {
    "A": {"ko": "악보 지표", "en": "Score metrics"},
    "C": {"ko": "연주 지표", "en": "Performance metrics"},
    "D": {"ko": "레퍼토리 지표", "en": "Repertoire metrics"},
    "B": {"ko": "작품 활동·역사", "en": "Works & history"},
    "E": {"ko": "악단 비교", "en": "Orchestra comparison"},
    "F": {"ko": "공연장", "en": "Concert hall"},
}

SOURCES = {
    "dcml": {
        "ko": "DCML 코퍼스(EPFL 디지털·인지 음악학 연구실). 베토벤 현악4중주(ABC, Neuwirth·Harasim·Moss·Rohrmeier 2018)·피아노 소나타(Hentschel 외 2024), 바흐 영국·프랑스 모음곡·무반주 독주곡(Hentschel 외 2025), 바흐 코랄(Kaiser 2002 판 변환), 모차르트 피아노 소나타 18곡(Hentschel·Neuwirth·Rohrmeier 2021, 신 모차르트 전집 기준; 1.1에서 추가). 악보는 MuseScore 파일에서 ms3 로 추출한 음표·마디·화성 표.",
        "en": "DCML corpora (Digital and Cognitive Musicology Lab, EPFL): Beethoven string quartets (ABC; Neuwirth, Harasim, Moss & Rohrmeier 2018), Beethoven piano sonatas (Hentschel et al. 2024), Bach English and French Suites and solo works (Hentschel et al. 2025), Bach chorales (converted from Kaiser 2002), Mozart's 18 piano sonatas (Hentschel, Neuwirth & Rohrmeier 2021, after the Neue Mozart-Ausgabe; added in 1.1). Note, measure and harmony tables extracted from MuseScore files with ms3.",
        "license": "CC BY-NC-SA 4.0 (chorales: CC0 1.0)",
        "url": "https://github.com/DCMLab",
    },
    "kern370": {
        "ko": "Craig Sapp, Bach 370 chorales (Humdrum **kern, Breitkopf & Härtel 번호). 코랄 지표의 교차 검증용 두 번째 인코딩.",
        "en": "Craig Sapp, Bach 370 chorales (Humdrum **kern, Breitkopf & Härtel numbering). Second, independent encoding used to cross-check the chorale metrics.",
        "license": "CC BY-NC-SA 4.0",
        "url": "https://github.com/craigsapp/bach-370-chorales",
    },
    "bmetr": {
        "ko": "Martín-Castro & Ucar (2020), \"Conductors' tempo choices shed light over Beethoven's metronome\", PLOS ONE 15(12): e0243616. 지휘자 36명의 베토벤 교향곡 전집 녹음(1,332 트랙)의 길이·코다 템포 추정치와 악보의 메트로놈 표기·마디 수. R 패키지 bmetr.",
        "en": "Martín-Castro & Ucar (2020), \"Conductors' tempo choices shed light over Beethoven's metronome\", PLOS ONE 15(12): e0243616. Track lengths and coda tempo estimates for 36 conductors' complete Beethoven symphony cycles (1,332 tracks), plus metronome marks and bar counts from the scores. R package bmetr.",
        "license": "MIT",
        "url": "https://github.com/Enchufa2/bmetr",
    },
    "musicbrainz": {   # 1.18
        "ko": "MusicBrainz 데이터 덤프(전체 내보내기 20261114-002230, mbdump.tar.bz2). 공동 편집 음반 데이터베이스의 핵심 자료. 베토벤 교향곡 악장 작품에 이어진 녹음, 그 지휘자 · 관현악단 관계, 그 녹음이 실린 트랙의 길이(밀리초)와 음반 · 바코드. 위키데이터 번호로 지휘자를 맞췄다.",
        "en": "MusicBrainz data dump (full export 20261114-002230, mbdump.tar.bz2), the core data of the collaboratively edited music database: recordings linked to Beethoven symphony movement works, their conductor and orchestra relationships, the lengths (milliseconds) of the tracks carrying them, and releases with barcodes. Conductors matched by Wikidata ID.",
        "license": "CC0 1.0",
        "url": "https://musicbrainz.org/doc/MusicBrainz_Database/Download",
    },
    "asap": {
        "ko": "ASAP 데이터셋(Foscarin 외, ISMIR 2020). 피아노 MIDI 연주 456파일 — 바흐 평균율 169개, 베토벤 소나타 271개, 1.1에서 더한 모차르트 16개(K.310 1악장, K.331 3악장, K.332 세 악장의 다섯 악장과 환상곡 K.475 한 곡). 템포·셈여림처럼 박 단위로 재는 지표는 이 가운데 악보와 박 수가 맞는 정렬 확인본 444파일(바흐 169·베토벤 259·모차르트 16개)만 쓰고, 모차르트는 곡당 연주 1~5개라 표에만 싣고 비교 차트에는 넣지 않는다. 페달 지표는 MIDI 의 페달 신호만 보므로 456파일을 모두 쓴다. 녹음 수는 MAESTRO 경로가 같은 파일(한 녹음을 나눈 것)을 하나로 합치고, 경로가 없는 파일은 파일 하나를 녹음 한 건으로 세어 359녹음이다(댐퍼 페달 그림은 바흐·베토벤만 그리고, 소프트 페달 그림에는 모차르트도 든다). 파일 가운데 MAESTRO 경로가 있는 277개는 MAESTRO(Hawthorne 외, ICLR 2019 — 자료 안내면에 따르면 국제 피아노 e-콩쿠르 열 해 동안 야마하 디스클라비어로 기록한 연주)에서 온 것이고, 경로가 없는 179개의 출처는 이 자료로 따로 확인하지 않았다.",
        "en": "ASAP dataset (Foscarin et al., ISMIR 2020). 456 piano MIDI performance files: 169 Bach (Well-Tempered Clavier), 271 Beethoven (sonatas) and, added in version 1.1, 16 Mozart (five movements, K.310/i, K.331/iii and the three movements of K.332, plus the Fantasia K.475). Beat-level metrics such as tempo and dynamics use only the 444 files whose beat counts match the score (169 Bach, 259 Beethoven, 16 Mozart); Mozart has one to five performances per piece, so it appears in tables but not in comparison charts. The pedal metrics read only the MIDI pedal signals, so they use all 456 files. For the recording count, files sharing a MAESTRO path (pieces cut from one recording) are joined, and each file without a MAESTRO path counts as one recording, giving 359 recordings (the damper chart draws Bach and Beethoven only; the soft-pedal chart includes Mozart). The 277 files with a MAESTRO path come from MAESTRO (Hawthorne et al., ICLR 2019; its dataset page describes ten years of International Piano-e-Competition performances recorded on Yamaha Disklaviers); the source of the 179 without one was not checked separately here.",
        "license": "CC BY-NC-SA 4.0",
        "url": "https://github.com/fosfrancesco/asap-dataset",
    },
    "nyphil": {
        "ko": "뉴욕 필하모닉 공연 기록(Performance History). 1842년 12월 첫 연주회부터 현재 시즌까지 15,000여 프로그램의 작품·작곡가·지휘자. 뉴욕 필 본 공연 외에 아카이브가 함께 보존한 뉴욕 심포니·스타디움 콘서트·실내악 시리즈 등의 프로그램도 들어 있고, 이 사이트는 이를 거르지 않는다. 매일 갱신.",
        "en": "New York Philharmonic Performance History: works, composers and conductors on more than 15,000 programs from the first concert in December 1842 to the current season. Besides the Philharmonic proper, the archive holds programs of the New York Symphony, the Stadium concerts and chamber series; this site does not filter them out. Updated nightly.",
        "license": "CC0 1.0",
        "url": "https://github.com/nyphilarchive/PerformanceHistory",
    },
    "wikidata": {
        "ko": "Wikidata(위키미디어 재단)의 사람 항목 — 출생 연도(P569)·사망 연도(P570). 뉴욕 필에서 10회 이상(U1) 연주된 작곡가를 이름으로 찾아 음악 직업을 가진 사람 항목만 후보로 두고, 첫 연주 시즌보다 5년 이상 앞서 태어났는지 대조했다. 후보가 여럿이거나 대조에 걸린 이름은 엮은이가 하나씩 확인했다. 매칭표(composer_wikidata.csv)를 공개한다.",
        "en": "Wikidata (Wikimedia Foundation) person items: year of birth (P569) and death (P570). Composers with at least 10 NY Phil performances (U1) were searched by name; only human items with a music occupation were kept and checked against the composer's first season (born at least five years earlier). Names with several candidates or a failed check were resolved one by one by the editor. The matching table (composer_wikidata.csv) is published.",
        "license": "CC0 1.0",
        "url": "https://www.wikidata.org/",
    },
    "wikidata_places": {
        "ko": "Wikidata(위키미디어 재단)의 장소 항목 좌표(P625) — 음계 자료가 도시나 장소를 밝힌 줄의 지도 위치(1.16). 지역 구분(여섯 문화권)과 장소 수준은 엮은이가 정했다.",
        "en": "Coordinates (P625) of Wikidata (Wikimedia Foundation) place items, for the scale rows whose sources name a city or a site (1.16). The six cultural regions and the place levels were assigned by the editor.",
        "license": "CC0 1.0",
        "url": "https://www.wikidata.org/",
    },
    "imslp": {
        "ko": "IMSLP(국제 악보 도서관 프로젝트) 작품면의 작곡 연도·장르 태그·편성·악장 칸. 작곡가 범주 10명과 교향곡 범주를 MediaWiki API 로 받아(robots.txt 허용, 요청 간격 2초) 엮은이가 파싱했다. 1.2에서 추가.",
        "en": "Composition year, genre tags, instrumentation and movement fields of IMSLP (International Music Score Library Project) work pages: ten composer categories and the Symphonies category, fetched through the MediaWiki API (allowed by robots.txt, two seconds between requests) and parsed by the editor. Added in 1.2.",
        "license": "CC BY-SA 4.0",
        "url": "https://imslp.org/",
    },
    "ellis": {
        "ko": "Helmholtz, On the Sensations of Tone, A. J. Ellis 영역 3판(1895), 부록 XX 섹션 H 의 역사적 음고 표(Table I·II). 엮은이가 쪽 이미지에서 옮겨 적고 2판(1885)과 전부 대조했다. 퍼블릭 도메인. 1.2에서 추가.",
        "en": "Helmholtz, On the Sensations of Tone, tr. A. J. Ellis, 3rd ed. (1895), Appendix XX, Section H: tables of historical pitch (Tables I and II), transcribed from the page images by the editor and checked against the 2nd edition (1885). Public domain. Added in 1.2.",
        "license": "Public domain",
        "url": "https://archive.org/details/onsensationsofto00helmrich",
    },
    "carnegie": {
        "ko": "카네기홀 공연 기록(Carnegie Hall Data Lab, SPARQL). 1891년 이후 카네기홀 공연의 출연 단체와 연주 작품. 공연 31,317행·작품 129,338행을 요청 간격 11초로 받았다. 작곡가 이름은 뉴욕 필 표기에 맞춰 엮은이가 대조했다(orch_composer_xwalk.csv). 1.5에서 추가.",
        "en": "Carnegie Hall performance history (Carnegie Hall Data Lab, SPARQL): performing ensembles and works for Carnegie Hall concerts since 1891. 31,317 performance rows and 129,338 work rows were fetched eleven seconds apart. Composer names were matched to NY Phil spellings by the editor (orch_composer_xwalk.csv). Added in 1.5.",
        "license": "CC0 1.0",
        "url": "https://data.carnegiehall.org/",
    },
    "gewandhaus": {
        "ko": "Linus Hartmann-Enke, 라이프치히 게반트하우스 연주회 프로그램 1781–1895(Zenodo 5995965). 곡 단위 17,237행, 마지막 연주회는 1895년 3월 28일. 1.5에서 추가.",
        "en": "Linus Hartmann-Enke, Leipzig Gewandhaus concert programs 1781–1895 (Zenodo 5995965): 17,237 work rows; the last concert is 28 March 1895. Added in 1.5.",
        "license": "CC BY 4.0",
        "url": "https://doi.org/10.5281/zenodo.5995965",
    },
    "damusc": {
        "ko": "음계 자료: McBride·Passmore·Tlusty(2023)의 음계 데이터베이스 DaMuSc(PLoS ONE 18(12): e0284851)에 정리된 실측값(자와 가믈란·우간다 하프·기니 실로폰)과, 원 논문에서 옮긴 값(Garzoli 2015 타이, Bozkurt 외 2009 터키, Shafiei 2021 페르시아, 유준희 외 2011 편경). 비율로 정의된 음률은 엮은이가 계산했다. 1.6에서 추가. 1.7에서 1차 출처에서 읽은 값을 더했다: Smith 1847(무샤카), 『나티야샤스트라』 Ghosh 영역 1961, 우에하라 1895, Ellis 1885, Tracey 1948·1958, 고유동 2021, 양수연 2013, 임경미 2013. 1.20에서 Mokhtar·Mosharrafa 1937(이집트 카눈 실측)을 더했다.",
        "en": "Scale data: measured values compiled in DaMuSc, the scale database of McBride, Passmore & Tlusty (2023, PLoS ONE 18(12): e0284851) (Javanese gamelan, Ganda harp, Malinke xylophone), and values taken from the original papers (Garzoli 2015, Thai; Bozkurt et al. 2009, Turkish; Shafiei 2021, Persian; Yoo et al. 2011, Korean stone chimes). Ratio-defined tunings were computed by the editor. Added in 1.6. 1.7 added values read in primary sources: Smith 1847 (Mushāqa), the Nāṭyaśāstra tr. Ghosh 1961, Uehara 1895, Ellis 1885, Tracey 1948 and 1958, Ko 2021, Yang 2013, Lim 2013. 1.20 added Mokhtar & Mosharrafa 1937 (Egyptian qanun, measured).",
        "license": "CC BY 4.0",
        "url": "https://github.com/jomimc/DaMuSc",
    },
    "ordcc32": {
        "ko": "Bozkurt(2025), 1932 카이로 아랍 음악 회의 녹음의 공개 연구 자료 ORD-CC32(arXiv:2506.14503, Zenodo 15682346). 음높이 추출값·주음 표시·히스토그램. 엮은이가 마캄·지역별로 주음 기준 히스토그램을 평균해 정점을 계산했다(src/cairo1932_peaks.py). 1.7에서 추가.",
        "en": "Bozkurt (2025), ORD-CC32, an open research dataset of the 1932 Cairo Congress of Arab Music recordings (arXiv:2506.14503, Zenodo 15682346): pitch tracks, tonic labels and histograms. The editor averaged the tonic-aligned histograms by maqam and region and computed the peaks (src/cairo1932_peaks.py). Added in 1.7.",
        "license": "CC BY-NC 4.0",
        "url": "https://doi.org/10.5281/zenodo.15682346",
    },
    "seoulphil": {
        "ko": "서울시립교향악단 공연 정보(서울 열린데이터광장 OA-22909 국문·OA-22910 영문, 출처: 서울특별시). 곡목은 곡명 문자열이고 작곡가 칸이 없어, 엮은이가 곡명·작품번호·공연 페이지로 작곡가를 붙였다(seoulphil_works.csv·seoulphil_title_manual.csv). 예정 프로그램 기준이라 취소·변경된 공연이 섞여 있다. 1.5에서 추가.",
        "en": "Seoul Philharmonic Orchestra concert data (Seoul Open Data Plaza OA-22909 Korean, OA-22910 English; source: Seoul Metropolitan Government). The program field holds titles without composers; the editor attached composers from titles, opus numbers and concert pages (seoulphil_works.csv, seoulphil_title_manual.csv). The data list planned programs, so canceled or changed concerts are included. Added in 1.5.",
        "license": "KOGL Type 1 (attribution)",
        "url": "https://data.seoul.go.kr/dataList/OA-22909/S/1/datasetView.do",
    },
    "krorch": {
        "ko": "수원시립예술단(연간공연일정과 공연 상세 면) · 부천시립예술단(아카이브 「공연모음」) 누리집의 지난 공연 면과, 부산문화회관 누리집 시립교향악단 「공연보」 게시글에 실린 「부산시립교향악단 공연보(1962-2021)」. 2026년 11월 17일에 읽어, 프로그램 난에 적힌 작곡가와 곡목만 표로 옮겼다(orch_kr_works.csv). 수원 · 부천에서 곡목이 그림으로만 있는 공연은 빠져 있다. 수원 · 부천은 예고된 프로그램, 부산은 악단이 정리한 공연보이며 실제 연주를 따로 확인한 기록이 아니다. 공연 면과 공연보 자체는 싣지 않는다. 1.19에서 추가.",
        "en": "Past-concert pages on the websites of the Suwon City Arts Group (yearly listings and concert pages) and the Bucheon City Arts Group (concert archive), and the Busan Philharmonic's record book 1962–2021 (부산시립교향악단 공연보), posted on the orchestra's pages of the Busan Cultural Center website; read on 17 November 2026. Only the composers and works named in the program blocks were tabulated (orch_kr_works.csv); Suwon and Bucheon concerts whose program exists only as an image are missing. The Suwon and Bucheon data are announced programs and the Busan data the orchestra's own record; neither has been checked against what was actually played. The pages and the booklet themselves are not reproduced. Added in 1.19.",
        "license": "website pages and a record book, rights with each organization (only works and composers tabulated)",
        "url": "http://www.artsuwon.or.kr/?p=12",
    },
}

METRICS = [
    # ---------------- A. score: pitch
    dict(id="pitch_range_semitones", layer="A", group="pitch", table="score", unit="semitones", fmt=".0f", higher="wider",
         ko=dict(name="음역", definition="악장 안에서 가장 높은 음과 가장 낮은 음의 거리.", formula="max(MIDI) − min(MIDI)",
                 reading="12 = 한 옥타브. 4성부 코랄은 29~43반음(중앙값 36, 세 옥타브), 피아노 소나타 악장은 45~72반음(중앙값 60, 다섯 옥타브)이다.",
                 caveat="편성에 따라 달라지는 값이라 편성이 다른 곡끼리의 비교는 뜻이 약하다."),
         en=dict(name="Pitch range", definition="Distance between the highest and lowest note in the movement.", formula="max(MIDI) − min(MIDI)",
                 reading="12 = one octave. Four-part chorales span 29–43 semitones (median 36, three octaves); piano sonata movements 45–72 (median 60, five octaves).",
                 caveat="Depends on the forces, so comparisons across different forces say little.")),
    dict(id="chromatic_ratio", layer="A", group="pitch", table="score", unit="ratio", fmt=".3f", higher="more chromatic",
         ko=dict(name="반음계 비율", definition="그 마디의 조표에 들어 있지 않은 음(대개 임시표로 표시되는 음)의 비율.", formula="조표의 온음계 7음 밖에 있는 음표 수 / 전체 음표 수. 온음계 판정은 5도권 음이름(tpc)으로 한다: 조표에 올림표가 k개이면 tpc k−1 … k+5 가 온음계.",
                 reading="0.06이면 음표 100개 중 6개가 조표 밖 음이다. 전조가 많거나 반음계 진행이 많은 악장일수록 높다.",
                 caveat="조표 기준이라, 조표를 바꾸지 않은 채 전조한 구간에서는 새 조의 음이라도 원래 조표 밖이면 「반음계」로 잡힌다. DCML 코랄 판본은 임시표 오류가 있다는 경고가 있어 Humdrum 판본과 교차 대조했다(상관 0.98)."),
         en=dict(name="Chromatic ratio", definition="Share of notes outside the key signature in force in that bar (usually marked with an accidental).", formula="notes outside the seven diatonic pitch classes of the key signature / all notes. Diatonic membership uses tonal pitch class (line of fifths): with k sharps, tpc k−1 … k+5 is diatonic.",
                 reading="0.06 means 6 of every 100 notes lie outside the key signature. Movements that modulate often or move chromatically score higher.",
                 caveat="Keyed to the signature, so in a modulation without a signature change, notes of the new key that lie outside the original signature count as chromatic. The DCML chorale encoding warns of accidental errors; it was cross-checked against the Humdrum encoding (r = 0.98).")),
    dict(id="pitch_class_entropy", layer="A", group="pitch", table="score", unit="bits", fmt=".2f", higher="more even",
         ko=dict(name="음고류 엔트로피", definition="12개 음고류(pitch class, 옥타브를 무시한 음이름)가 얼마나 고르게 쓰였는가.", formula="H = −Σ pᵢ log₂ pᵢ, pᵢ 는 음표 가운데 음고류 i 인 것의 비율(음 길이로 가중하지 않는다). 최대 log₂12 ≈ 3.58.",
                 reading="온음계 7음만 고르게 쓰면 약 2.8, 12음을 다 고르게 쓰면 3.58. 값이 클수록 음재료가 넓다.",
                 caveat="음의 길이를 무시하고 음표 수로만 센다."),
         en=dict(name="Pitch-class entropy", definition="How evenly the twelve pitch classes are used.", formula="H = −Σ pᵢ log₂ pᵢ, where pᵢ is the share of notes on pitch class i (not weighted by duration); maximum log₂12 ≈ 3.58.",
                 reading="Seven diatonic notes used evenly give about 2.8; all twelve evenly give 3.58. Higher means a wider pitch vocabulary.",
                 caveat="Counts notes, not durations.")),
    # ---------------- A. score: rhythm
    dict(id="rhythm_entropy", layer="A", group="rhythm", table="score", unit="bits", fmt=".2f", higher="more varied",
         ko=dict(name="리듬 엔트로피", definition="음표 길이의 종류가 얼마나 고르게 섞여 있는가.", formula="H = −Σ pᵢ log₂ pᵢ, pᵢ 는 길이값 i 의 빈도. 길이는 4분음표 단위이고, 붙임줄로 이어진 조각은 같은 음높이·이어지는 시각의 앞 음에 합쳐 하나의 길이로 센다. 합치지 못한 조각(전체 20,900개 중 183개)은 음표 수와 이 지표에서 빠지고, 최상성부 계산에서만 울리는 음으로 남는다.",
                 reading="한 가지 음가만 쓰면 0, 두 가지를 반반 쓰면 1. 바흐 독주곡 중앙값 1.08은 거의 균일한 음가, 베토벤 소나타 2.04는 음가가 네 종류 이상 고르게 섞인 것이다.",
                 caveat="템포·박자와 무관한 상대 척도다."),
         en=dict(name="Rhythm entropy", definition="How evenly different note durations are mixed.", formula="H = −Σ pᵢ log₂ pᵢ over duration values in quarter notes. Tied fragments are merged into the preceding note of the same pitch at the matching time and counted as one duration. Fragments that cannot be matched (183 of 20,900) are left out of the note count and of this metric; they remain as sounding notes only for the top-line computation.",
                 reading="A single duration gives 0; two durations in equal proportion give 1. Bach's solo works (median 1.08) are nearly uniform motion; Beethoven's sonatas (2.04) mix four or more durations in balance.",
                 caveat="A relative measure independent of tempo and meter.")),
    dict(id="offbeat_onset_ratio", layer="A", group="rhythm", table="score", unit="ratio", fmt=".3f", higher="more off-beat",
         ko=dict(name="비박 시작 비율", definition="박자표의 박 단위(예: 3/4 이면 4분음표) 위에 시작하지 않는 음표의 비율.", formula="마디 안 시작 위치가 박 단위의 정수배가 아닌 음표 수 / 전체 음표 수",
                 reading="코랄처럼 4분음표 중심이면 낮고(0.2), 16분음표가 흐르는 모음곡·독주곡은 0.5를 넘는다. 당김음이 아니라 「박 사이에서 시작하는 음이 얼마나 많은가」를 잰다.",
                 caveat="엄밀한 당김음(syncopation) 지표가 아니다. 잔음표(grace note)는 제외했다."),
         en=dict(name="Off-beat onset ratio", definition="Share of notes that do not start on a beat of the time signature's unit (the quarter in 3/4).", formula="notes whose position within the bar is not a multiple of the beat unit / all notes",
                 reading="Quarter-note chorales are low (0.2); suites and solo works flowing in sixteenths exceed 0.5. It measures how much starts between beats, not syncopation.",
                 caveat="Not a strict syncopation measure. Grace notes excluded.")),
    dict(id="notes_per_quarter", layer="A", group="rhythm", table="score", unit="notes/♩", fmt=".2f", higher="denser",
         ko=dict(name="음표 밀도", definition="4분음표 한 박에 울리기 시작하는 음표의 수(모든 성부 합계).", formula="시작 음표 수 / 악장 길이. 길이는 코퍼스 메타데이터의 length_qb(반복 펼치지 않은 악보 길이, 4분음표 수)이고, Humdrum 판은 music21 이 읽은 총 길이.",
                 reading="4성부 코랄은 박마다 네 음이 움직이므로 4 안팎, 독주 선율은 2~3.",
                 caveat="템포를 모르므로 「초당 음표 수」가 아니다."),
         en=dict(name="Note density", definition="Number of note onsets per quarter-note beat, all parts combined.", formula="note onsets / movement length. Length is the corpus metadata length_qb (score length without unfolding repeats, in quarter notes); for the Humdrum encoding, the total length read by music21.",
                 reading="Four-part chorales sit near 4 (four voices move each beat); solo lines 2–3.",
                 caveat="Tempo is unknown, so this is not notes per second.")),
    # ---------------- A. score: texture / melody
    dict(id="mean_simultaneity", layer="A", group="texture", table="score", unit="notes", fmt=".2f", higher="thicker",
         ko=dict(name="평균 동시음 수", definition="음이 새로 시작하는 시점마다 함께 시작하는 음표 수의 평균.", formula="시작 음표 수 / 서로 다른 시작 시점 수",
                 reading="1에 가까우면 단선율, 코랄은 3에 가깝다(네 성부가 함께 움직이되 가끔 한 성부만 움직인다).",
                 caveat="울리고 있는 음이 아니라 시작하는 음만 센다 — 지속음은 빠진다."),
         en=dict(name="Mean simultaneity", definition="Average number of notes starting together at each onset position.", formula="note onsets / distinct onset positions",
                 reading="Near 1 is a single line; chorales approach 3 (four voices move together, sometimes one alone).",
                 caveat="Counts starting notes, not sounding ones; held notes drop out.")),
    dict(id="top_leap_ratio", layer="A", group="melody", table="score", unit="ratio", fmt=".3f", higher="more leaps",
         ko=dict(name="최상성부 도약 비율", definition="가장 높은 성부의 이웃한 두 음 사이가 단3도 이상 벌어지는 비율.", formula="최상성부 = 각 시작 시점에서 울리고 있는 가장 높은 음. 붙임줄로 이어진 음은 이어진 길이만큼 계속 울리는 것으로 보고, 그 최고음이 바로 그 시점에 시작할 때만 선율에 넣는다. 음정 ≥ 3반음인 이동 수 / 전체 이동 수",
                 reading="코랄의 소프라노는 거의 순차진행이라 중앙값 0.14, 아르페지오가 많은 무반주 독주곡은 0.42, 베토벤 소나타는 0.50이다.",
                 caveat="「최상성부」는 성부 지정이 아니라 가장 높은 음의 연쇄라서 성부 교차 구간에서는 실제 선율과 다를 수 있다. 같은 높이의 음이 겹치면 먼저 끝나는 음을 최상성부로 보고, 그 사이 같은 높이로 새로 친 음은 건너뛴다. 동률을 다르게 처리하면 일부 악장 값이 조금 달라진다."),
         en=dict(name="Top-line leap ratio", definition="Share of moves in the top line that span a minor third or more.", formula="top line = highest sounding note at each onset position; tied notes keep sounding for their merged length, and a position is kept only where that highest note itself starts there. moves ≥ 3 semitones / all moves",
                 reading="Chorale sopranos are nearly all stepwise (median 0.14); arpeggiated solo works reach 0.42 and Beethoven's sonatas 0.50.",
                 caveat="The 'top line' is the chain of highest notes, not a designated voice, so it can differ from the true melody where voices cross. When notes of the same highest pitch overlap, the one ending first is taken, and a re-struck note of that pitch in the meantime is skipped; a different tie rule changes some movement values slightly.")),
    dict(id="top_mean_interval_semitones", layer="A", group="melody", table="score", unit="semitones", fmt=".2f", higher="wider moves",
         ko=dict(name="최상성부 평균 음정", definition="최상성부에서 이웃한 두 음 사이 거리의 평균(반음 수).", formula="Σ|Δ MIDI| / 이동 수 (최상성부 정의는 도약 비율과 같다)",
                 reading="코랄 소프라노 1.8(평균 장2도 미만, 순차진행 중심), 베토벤 소나타 4.5(분산화음 선율).", caveat="같은 음 반복(0)도 평균에 들어간다."),
         en=dict(name="Top-line mean interval", definition="Average distance in semitones between neighboring notes of the top line.", formula="Σ|Δ MIDI| / moves (top line as in leap ratio)",
                 reading="Chorale sopranos 1.8 (under a major second on average, mostly stepwise); Beethoven sonatas 4.5 (arpeggiated melody).", caveat="Repeated notes (0) count toward the mean.")),
    # ---------------- A. score: harmony (annotated corpora only)
    dict(id="chords_per_measure", layer="A", group="harmony", table="score", unit="labels/bar", fmt=".2f", higher="faster harmonic rhythm",
         ko=dict(name="화성 리듬", definition="마디당 화음 기호 수. 주석자가 붙인 화성 분석 기호(로마숫자)를 센다.", formula="화음 기호 수 / 마디 수. 마디 수는 코퍼스 메타데이터의 last_mn(반복 펼치지 않은 마지막 마디 번호).",
                 reading="1이면 마디마다 한 화음, 3이면 3박자 마디에서 박마다 바뀌는 셈이다. 바흐 모음곡 중앙값 3.05, 베토벤 소나타·4중주 1.8.",
                 caveat="주석이 있는 코퍼스에만 있다(코랄 제외). 주석자의 분석 단위가 코퍼스마다 조금 다르다."),
         en=dict(name="Harmonic rhythm", definition="Chord labels per bar, from the annotators' Roman-numeral analysis.", formula="chord labels / bars, where bars is the corpus metadata last_mn (last bar number without unfolding repeats)",
                 reading="1 means one chord a bar; 3 means a change every beat in triple meter. Bach suites median 3.05, Beethoven sonatas and quartets 1.8.",
                 caveat="Only for annotated corpora (not chorales). Annotation granularity differs slightly between corpora.")),
    dict(id="chord_vocabulary_per_100_labels", layer="A", group="harmony", table="score", unit="types/100", fmt=".1f", higher="more varied",
         ko=dict(name="화음 어휘 다양도", definition="화음 기호 100개당 서로 다른 기호의 수.", formula="100 × 서로 다른 화음 기호 수 / 화음 기호 수",
                 reading="같은 몇 개 화음을 되풀이하면 낮고, 기호가 계속 바뀌면 높다. 짧은 악장일수록 커지는 편향이 있다.",
                 caveat="길이 편향: 기호가 적은 악장은 값이 커진다. 기호 수와 함께 본다."),
         en=dict(name="Chord vocabulary", definition="Distinct chord labels per 100 labels.", formula="100 × distinct chord labels / chord labels",
                 reading="Low when a few chords recur; high when labels keep changing. Short movements are biased upward.",
                 caveat="Length bias: movements with few labels score higher. Read together with the label count.")),
    dict(id="applied_chord_ratio", layer="A", group="harmony", table="score", unit="ratio", fmt=".3f", higher="more applied chords",
         ko=dict(name="부속화음 비율", definition="다른 조의 으뜸화음을 향하는 화음(V/V 처럼 「/」가 붙는 부속화음)의 비율.", gloss="으뜸화음은 그 조의 중심 화음(첫 음 위에 쌓은 화음)이다. 부속화음은 다른 화음을 잠깐 으뜸화음처럼 삼아 그쪽을 향하는 화음으로, 대개 그 화음으로 이어진다. 다장조에서 V/V 는 솔 화음(V)을 향하는 레·파♯·라 화음이다. 이 지표는 주석에 「/」가 붙은 기호를 셀 뿐, 실제로 이어졌는지는 따지지 않는다.", formula="relativeroot 가 있는 기호 수 / 화음 기호 수",
                 reading="0.2면 다섯 화음 중 하나가 일시적으로 다른 조를 가리킨다.", caveat="주석 표준(DCML)의 판단을 그대로 따른다."),
         en=dict(name="Applied-chord ratio", definition="Share of chords applied to another key's tonic (secondary dominants such as V/V).", gloss="The tonic chord is the home chord of a key, built on its first note. An applied chord briefly treats another chord as a temporary tonic and points toward it, usually resolving to it: in C major, V/V is the D–F♯–A chord aimed at the G chord (V). The metric counts labels with a slash; it does not check whether the target actually follows.", formula="labels with a relative root / chord labels",
                 reading="0.2 means one chord in five points momentarily to another key.", caveat="Follows the DCML annotation standard's judgment.")),
    dict(id="seventh_chord_ratio", layer="A", group="harmony", table="score", unit="ratio", fmt=".3f", higher="more sevenths",
         ko=dict(name="7화음 비율", definition="7음이 들어 있는 화음의 비율.", gloss="7화음은 밑음 위에 3도씩 쌓은 네 음 화음이다(예: 솔·시·레·파). 「7음」은 일곱 개의 음이 아니라 밑음에서 7도 위에 있는 구성음으로, 어느 성부에 놓여도(맨 아래에 와도) 7음이다.", formula="숫자저음이 7·65·43·2(또는 42) 인 기호 수 / 화음 기호 수",
                 reading="베토벤 소나타·4중주는 0.3 안팎으로 바흐 모음곡(0.24)보다 높다.", caveat="9화음·부가음은 따로 세지 않았다. 분모인 화음 기호에는 「화음 없음」 표지(@none)도 들어간다(드물다)."),
         en=dict(name="Seventh-chord ratio", definition="Share of chords containing a seventh.", gloss="A seventh chord stacks thirds on a root to make four notes (e.g. G–B–D–F); the seventh is the chord member a seventh above the root, wherever it is voiced (even in the bass).", formula="labels with figured bass 7, 65, 43 or 2 (also 42) / chord labels",
                 reading="Beethoven sonatas and quartets sit near 0.3, above Bach suites (0.24).", caveat="Ninths and added tones are not counted separately. The denominator of chord labels includes the rare no-chord label (@none).")),
    dict(id="local_key_changes_per_100_measures", layer="A", group="harmony", table="score", unit="changes/100 bars", fmt=".1f", higher="more modulation",
         ko=dict(name="전조 빈도", definition="주석자가 표시한 국소 조(local key)가 바뀌는 횟수, 100마디당.", formula="100 × 국소 조 변경 수 / 마디 수",
                 reading="7이면 열네 마디(100 ÷ 7 ≈ 14.3)에 한 번꼴로 조가 바뀐다.", caveat="주석자의 조 판단에 좌우된다. 짧은 토니시제이션은 부속화음으로 처리되어 여기 들어가지 않는다."),
         en=dict(name="Modulation rate", definition="Number of changes of the annotated local key, per 100 bars.", formula="100 × local-key changes / bars",
                 reading="7 means a key change roughly every 14 bars (100 ÷ 7 ≈ 14.3).", caveat="Depends on the annotators' key reading. Brief tonicizations are labeled as applied chords and are not counted here.")),
    # ---------------- C. performance: Beethoven symphonies
    dict(id="coda_tempo_diff_bpm", layer="C", group="symphony", table="coda", unit="bpm", fmt="+.1f", higher="faster than marked",
         ko=dict(name="메트로놈 대비 템포 차", definition="녹음의 악장 끝부분(코다)에서 측정한 템포에서 베토벤의 메트로놈 표기를 뺀 값.", formula="측정 템포 − 메트로놈 표기. 측정값이 표기의 0.6배 아래이거나 1.4배 위면 템포 추정기의 배수 오차로 보고 1/3·1/2·2/3·3/2·2·3 중 가장 가까운 배수로 바로잡았다(1,332건 중 17건 — 모두 요약에서 제외하는 교향곡 9번이라, 1~8번 1,188건에는 보정이 없다).",
                 reading="−12면 분당 12박 느리다. 낭만파 지휘자 중앙값 −12.7, 시대연주 영향 −8, 시대연주 −6. 지휘자별 33악장 중앙값은 36명 모두 음수지만, 악장 하나하나로는 1,188건 중 152건(12.8%)이 표기보다 빠르다.",
                 caveat="템포는 원저자가 Marsyas 템포 추정기로 뽑은 값이고, 코다 구간 하나만 표본한 것이다. 교향곡 9번은 원저자가 분석에서 제외했으므로 요약에서도 뺐다."),
         en=dict(name="Tempo minus metronome mark", definition="Tempo measured near the end of the track (the coda) minus Beethoven's metronome mark for that section.", formula="measured tempo − mark. Where the measurement fell below 0.6× or above 1.4× the mark it was treated as a tempo-tracker harmonic and corrected by the nearest factor among 1/3, 1/2, 2/3, 3/2, 2, 3 (17 of 1,332 rows, all in Symphony 9, which the summaries exclude; none of the 1,188 Symphony 1–8 rows is corrected).",
                 reading="−12 means twelve beats a minute slower. Median −12.7 for Romantic conductors, −8 for HIP-influenced conductors, −6 for period-instrument conductors. Every conductor's 33-movement median is negative, yet 152 of the 1,188 single movements (12.8%) run faster than the mark.",
                 caveat="Tempi are the original authors' Marsyas estimates from a single coda sample. Symphony 9 is excluded from summaries, as in the source paper.")),
    dict(id="ratio_no_repeats", layer="C", group="symphony", table="duration", unit="×", fmt=".2f", higher="slower than marked",
         ko=dict(name="실연 시간 / 메트로놈 이론 시간", definition="트랙 길이를, 메트로놈 표기대로 반복 없이 연주했을 때의 이론 길이로 나눈 값.", formula="트랙 길이(초) / Σ구간 [(마디 수 − 1번 괄호 마디 수) × 박 수 / 메트로놈 × 60]. 반복을 모두 한 경우의 하한도 함께 낸다(ratio_with_repeats).",
                 reading="1.00이면 표기대로, 1.20이면 연주 시간이 20% 길다(템포로는 1/1.2, 약 17% 느리거나, 반복을 한 것이다). 반복 여부를 모르므로 두 비율 사이가 실제 값의 범위다. 이 표에는 교향곡 9번도 들어 있다.",
                 caveat="악장 전체 평균이라 템포 변화·루바토·페르마타가 섞인다. 반복 여부는 녹음마다 다르고 데이터에 없다."),
         en=dict(name="Performed / metronome duration", definition="Track length divided by the theoretical length if played at Beethoven's marks without repeats.", formula="track seconds / Σ sections [(bars − first-ending bars) × beats per bar / mark × 60]. A lower bound assuming all repeats is also given (ratio_with_repeats).",
                 reading="1.00 means as marked; 1.20 means the performance is 20% longer (a tempo of 1/1.2, about 17% slower, or repeats taken). Since repeats are unknown, the truth lies between the two ratios. Symphony 9 is included in this table.",
                 caveat="A whole-movement average, so tempo changes, rubato and fermatas are folded in. Repeat choices vary by recording and are not in the data.")),
    # ---------------- C. performance: ASAP piano
    dict(id="tempo_cv_across_performers", layer="C", group="piano", table="asap_piece", unit="CV", fmt=".3f", higher="more disagreement",
         ko=dict(name="연주자 간 템포 산포", definition="같은 곡을 친 연주자들의 평균 템포가 서로 얼마나 다른가.", formula="연주별 평균 템포(60 / 평균 박 간격)의 표본 표준편차(n−1) / 평균. 연주가 2개 이상인 곡(바흐 40·베토벤 33·모차르트 4)에서만 정의된다.",
                 reading="0.05면 연주별 평균 템포의 표준편차가 곡 평균 템포의 5%다(모든 연주가 ±5% 안에 든다는 뜻은 아니다). 0.1을 넘으면 해석이 크게 갈린다.",
                 caveat="MAESTRO 와 이어진 연주는 국제 피아노 e-콩쿠르 녹음이고, 정렬 확인본 444파일 가운데 이어지지 않은 173개의 출처는 따로 확인하지 않았다 — 상업 음반 연주자의 표본으로 읽을 근거는 없다. 곡당 연주 수가 1~25개로 고르지 않고, 연주가 하나뿐인 곡(바흐 19·베토벤 23·모차르트 2)은 이 지표에서 빠진다."),
         en=dict(name="Across-performer tempo spread", definition="How much performers of the same piece differ in average tempo.", formula="sample SD (n−1) / mean of each performance's mean tempo (60 / mean inter-beat interval); defined only for pieces with two or more performances (40 Bach, 33 Beethoven, 4 Mozart)",
                 reading="0.05 means the SD of the performances' mean tempi is 5% of the piece's mean tempo (not that every performance lies within ±5%); above 0.1 interpretations diverge markedly.",
                 caveat="Performances linked to MAESTRO are International Piano-e-Competition recordings; the source of the 173 of the 444 beat-aligned files without that link was not checked separately. There is no basis for reading them as a sample of commercial recording artists. Performances per piece range from 1 to 25; pieces with a single performance (19 Bach, 23 Beethoven, 2 Mozart) drop out of this metric.")),
    dict(id="local_tempo_change_median", layer="C", group="piano", table="asap_piece", unit="log₂ ratio", fmt=".3f", higher="more rubato",
         ko=dict(name="박 단위 템포 흔들림", definition="이웃한 두 박 간격의 비율이 1에서 얼마나 벗어나는가의 중앙값. 루바토의 크기.", formula="연주마다 median |log₂(IBIᵢ / IBIᵢ₋₁)| 을 구하고, 곡의 값은 그 연주별 값의 중앙값. IBI = 박 간격.",
                 reading="0.06이면 박마다 약 4%(2^0.06 − 1) 씩 늘고 준다. 바흐 평균율보다 베토벤 소나타가 크다.",
                 caveat="박 위치는 원저자가 주석한 것이고, 주석되지 않은 박(bR)은 뺐다."),
         en=dict(name="Beat-to-beat tempo change", definition="Median deviation of the ratio of neighboring beat intervals from 1 — the amount of rubato.", formula="per performance, median |log₂(IBIᵢ / IBIᵢ₋₁)|; the piece value is the median across performances. IBI = inter-beat interval.",
                 reading="0.06 means about 4% (2^0.06 − 1) stretch or squeeze per beat. Beethoven sonatas run higher than Bach's Well-Tempered Clavier.",
                 caveat="Beat positions are the dataset's annotations; unannotated beats (bR) are dropped.")),
    dict(id="ibi_cv_median", layer="C", group="piano", table="asap_piece", unit="CV", fmt=".2f", higher="more tempo contrast",
         ko=dict(name="연주 안 템포 변동", definition="한 연주 안에서 박 간격이 얼마나 흩어지는가(변동계수). 루바토뿐 아니라 느린 도입부와 빠른 주부 같은 구간 대비도 들어간다.", formula="연주마다 sd(IBI)/mean(IBI)(모집단 표준편차), 곡의 값은 연주별 중앙값",
                 reading="0.3이면 박 간격의 표준편차가 평균의 30%다. 템포가 바뀌는 구간이 있는 악장(소나타 17번 1악장 Largo–Allegro, 1.10)은 1을 넘는다.",
                 caveat="구간 템포 변화와 루바토를 구분하지 못한다. 구분은 박 단위 흔들림 지표가 맡는다."),
         en=dict(name="Within-performance tempo variation", definition="Dispersion of beat intervals within one performance (coefficient of variation), including sectional contrasts such as slow introduction vs fast main section, not only rubato.", formula="per performance sd(IBI)/mean(IBI) (population SD); piece value is the median across performances",
                 reading="0.3 means the SD of beat intervals is 30% of their mean. Movements with tempo changes (Sonata 17/i, Largo–Allegro, 1.10) exceed 1.",
                 caveat="Cannot separate sectional tempo changes from rubato; the beat-to-beat metric does that.")),
    dict(id="velocity_sd_median", layer="C", group="piano", table="asap_piece", unit="MIDI velocity", fmt=".1f", higher="wider dynamics",
         ko=dict(name="강약 폭", definition="연주에서 건반을 누른 세기(MIDI velocity, 0~127)의 표준편차.", formula="연주마다 sd(velocity)(모집단 표준편차), 곡의 값은 연주별 중앙값",
                 reading="바흐 평균율 약 11, 베토벤 소나타 약 17 — 베토벤 쪽이 셈여림 대비가 크다.",
                 caveat="MIDI velocity 는 음량의 대리 지표이며 악기·녹음 환경에 따라 눈금이 다르다. 같은 데이터셋 안의 상대 비교에만 쓴다."),
         en=dict(name="Dynamic spread", definition="Standard deviation of key-strike velocity (MIDI velocity, 0–127) within a performance.", formula="per performance sd(velocity) (population SD); piece value is the median across performances",
                 reading="About 11 for Bach's Well-Tempered Clavier, about 17 for Beethoven sonatas — wider dynamic contrast in Beethoven.",
                 caveat="MIDI velocity is a proxy for loudness and its scale depends on instrument and setup. Use only for relative comparison within the dataset.")),
    # ---------------- D. repertoire (unit changed in 1.1: one work per program, see method page)
    dict(id="beethoven_share", layer="D", group="repertoire", table="nyphil_season", unit="share", fmt=".1%", higher="more Beethoven", sub=True, v10="beethoven_share_v10",
         ko=dict(name="베토벤 점유율", definition="한 시즌의 작품 연주 가운데 베토벤 작품이 차지하는 비율.", formula="베토벤 작품 연주 수 / 전체 작품 연주 수. 작품 연주 1건 = 한 프로그램에 오른 작품 하나 × 그 프로그램의 연주회 수(아카이브가 같은 작품 번호로 적은 항목은 여럿이어도 1건).",
                 reading="1842–43 시즌 19.4%에서 2025–26 시즌 2.0%로(2022–23 시즌 3.3%). 정기공연만 세면 25.0%에서 3.1%로.",
                 caveat="1.1부터 세는 단위가 바뀌어 1.0 수치(1842–43 17.6%, 2025–26 1.8%)와 다르다. 표의 「1.0 단위」 열이 옛 값이다. 한 아카이브의 기록이며 뉴욕 심포니·스타디움 콘서트 등 관련 단체의 프로그램이 섞여 있다. 초기 시즌은 연주회 수가 적어 비율이 거칠다(1842–43은 31건). 진행 중인 시즌(2026–27)은 표에만 있고 요약에는 쓰지 않는다."),
         en=dict(name="Beethoven share", definition="Share of a season's work performances that are Beethoven.", formula="Beethoven work performances / all work performances. One work performance = one work on a program × that program's number of concerts (entries the archive files under the same work number count once).",
                 reading="From 19.4% in 1842–43 to 2.0% in 2025–26 (3.3% in 2022–23). Subscription concerts only: 25.0% to 3.1%.",
                 caveat="The counting unit changed in 1.1, so values differ from 1.0 (17.6% in 1842–43, 1.8% in 2025–26); the '1.0 unit' column keeps the old values. One archive's record, which mixes in programs of related bodies (New York Symphony, Stadium concerts). Early seasons have few concerts, so shares are coarse (31 work performances in 1842–43). The season in progress (2026–27) appears in the table but not in summaries.")),
    dict(id="mozart_share", layer="D", group="repertoire", table="nyphil_season", unit="share", fmt=".1%", higher="more Mozart", sub=True,
         ko=dict(name="모차르트 점유율", definition="한 시즌의 작품 연주 가운데 W. A. 모차르트 작품이 차지하는 비율(1.1 신설).", formula="모차르트 작품 연주 수 / 전체 작품 연주 수",
                 reading="시즌 중앙값 4.0%. 최고는 1990–91 시즌 23.2%·1991–92 시즌 20.4%(서거 200주년 전후)로, 기념 시즌의 효과가 바흐·베토벤보다 크게 나타난다. 2025–26 시즌 4.3%.",
                 caveat="「Mozart, Wolfgang Amadeus」 표기만 센다(아버지 레오폴트 모차르트는 별개). 편곡도 모차르트로 센다."),
         en=dict(name="Mozart share", definition="Share of a season's work performances that are W. A. Mozart (new in 1.1).", formula="Mozart work performances / all work performances",
                 reading="Season median 4.0%. Peaks at 23.2% in 1990–91 and 20.4% in 1991–92, around the bicentenary of his death — anniversary effects are larger than for Bach or Beethoven. 4.3% in 2025–26.",
                 caveat="Counts the name 'Mozart, Wolfgang Amadeus' only (Leopold Mozart is separate). Arrangements count as Mozart.")),
    dict(id="bach_share", layer="D", group="repertoire", table="nyphil_season", unit="share", fmt=".1%", higher="more Bach", sub=True, v10="bach_share_v10",
         ko=dict(name="바흐 점유율", definition="한 시즌의 작품 연주 가운데 J. S. 바흐 작품이 차지하는 비율.", formula="바흐 작품 연주 수 / 전체 작품 연주 수",
                 reading="시즌 중앙값 1.7%. 완결 184시즌 중 32시즌은 0%, 최고는 1901–02 시즌 7.7%. 1.0에서 최고였던 2019–20 시즌(9.8%)은 새 단위로 4.8% — 한 작품의 여러 곡을 따로 적은 항목이 많았다.",
                 caveat="편곡(스토코프스키 편곡 등)도 바흐로 센다. 작곡가 칸이 「Bach, Johann Sebastian」인 항목만 센다. 「Vivaldi-Bach」 같은 복합 표기는 바흐로 세지 않는다."),
         en=dict(name="Bach share", definition="Share of a season's work performances that are J. S. Bach.", formula="Bach work performances / all work performances",
                 reading="Season median 1.7%. Zero in 32 of 184 completed seasons; the peak is 7.7% in 1901–02. The 1.0 peak, 2019–20 (9.8%), is 4.8% in the new unit — many entries listed several pieces of one work separately.",
                 caveat="Arrangements (e.g. Stokowski) count as Bach. Only entries whose composer is 'Bach, Johann Sebastian' are counted; joint credits such as 'Vivaldi-Bach' are not.")),
    dict(id="hhi", layer="D", group="repertoire", table="nyphil_season", unit="index", fmt=".3f", higher="more concentrated", sub=True, v10="hhi_v10",
         ko=dict(name="레퍼토리 집중도 (HHI)", definition="시즌의 작품 연주가 소수 작곡가에게 얼마나 몰려 있는가. 산업조직론의 허핀달-허시만 지수를 작곡가 점유율에 적용했다.", formula="Σ (작곡가 i 의 점유율)². 1이면 한 작곡가뿐, 작곡가 N명이 균등하면 1/N. 전승곡·국가·작곡가 미상·작품 아님·공동 표기는 분류마다 한 덩어리로 넣는다.",
                 reading="1842–43 시즌 0.099(작곡가 약 10명이 균등한 것과 같은 집중도)에서 2025–26 시즌 0.011(약 89명 균등 상당)로. 단조 감소는 아니다 — 완결 시즌 사이의 전환 183회 중 92회는 올랐다.",
                 caveat="1.1부터 단위와 작곡가 판정이 바뀌었다(1.0: 2025–26 0.016). 정기공연만 세면 표본과 곡목 구성이 달라져 값도 달라진다(2025–26 정기공연만 0.016, 전체 0.011)."),
         en=dict(name="Repertoire concentration (HHI)", definition="How concentrated a season's work performances are among few composers — the Herfindahl–Hirschman index applied to composer shares.", formula="Σ (share of composer i)². 1 = a single composer; N equal composers give 1/N. Traditional, anthem, unattributed, not-a-work and joint credits enter as one bucket per category.",
                 reading="From 0.099 in 1842–43 (about 10 equal composers) to 0.011 in 2025–26 (about 89). Not a monotonic decline: it rose in 92 of the 183 steps between completed seasons.",
                 caveat="Unit and composer rules changed in 1.1 (1.0 gave 0.016 for 2025–26). Restricting the count to subscription concerts changes the sample and the program mix, and therefore the value (2025–26: 0.016 subscription only, 0.011 all concerts).")),
    dict(id="distinct_composers", layer="D", group="repertoire", table="nyphil_season", unit="composers", fmt=".0f", higher="broader", sub=True, v10="distinct_composers_v10",
         ko=dict(name="시즌 작곡가 수", definition="한 시즌에 작품이 연주된 서로 다른 작곡가 수.", formula="시즌 내 작곡가(사람) 이름의 고유 수. 전승곡·국가·작곡가 미상·공동 표기는 세지 않는다.",
                 reading="1842–43 시즌 16명, 2025–26 시즌 207명(2022–23 시즌 201명). 최다는 2015–16 시즌 298명.",
                 caveat="1.1부터 사람이 아닌 표기를 빼므로 1.0(2025–26 221명)보다 적다. 연주회 수가 늘면 함께 는다. 점유율·HHI와 같이 본다."),
         en=dict(name="Composers per season", definition="Number of distinct composers performed in a season.", formula="distinct composer (person) names in the season; traditional, anthem, unattributed and joint credits are not counted",
                 reading="16 in 1842–43, 207 in 2025–26 (201 in 2022–23). The maximum is 298 in 2015–16.",
                 caveat="From 1.1 non-person credits are excluded, so counts are lower than in 1.0 (221 in 2025–26). Grows with the number of concerts; read with shares and HHI.")),
    dict(id="excerpt_share", layer="D", group="repertoire", table="nyphil_season", unit="share", fmt=".1%", higher="more excerpts", composer_col="excerpt_share",
         ko=dict(name="발췌 비율", definition="작품 연주 가운데 전곡이 아니라 일부(악장·서곡·아리아 등)만 연주한 비율(1.1 신설).", formula="1 − 전곡 연주 수 / 작품 연주 수. 「전곡 연주」는 그 프로그램에서 그 작품의 어느 항목에도 악장·부분 표시가 없는 연주다 — 실제 전곡 공연을 확인한 값이 아니라 기재에서 나온 대리 지표다.",
                 reading="완결 시즌의 10년 중앙값으로 1840년대 42%·1850년대 43%에서 1990년대 15%까지 내려갔다가 2020년대 23%. 작곡가별로는 스메타나 94%, 로시니 91%, 바그너 86% — 바그너는 작품 연주로 2위지만 전곡 연주로는 27위다. 브루크너·베베른은 2~3%.",
                 caveat="아카이브의 악장 칸 기재에 따른다. 옛 프로그램에서 협주곡 한 악장을 악장 표시 없이 적었으면 전곡으로 잡힌다. 오페라의 전곡 공연과 관현악 발췌를 구별하는 정보는 이 칸뿐이다. 작품 번호 뒷부분이 부분을 가리키는데 악장 칸이 비어 전곡으로 잡힌 경우가 73쌍(연주회 가중 88회), 한 프로그램에 같은 작품의 표시 없는 항목과 발췌 항목이 섞여 발췌로 잡힌 경우가 105쌍이다. 같은 원작이라도 아카이브가 다른 작품 번호를 준 편곡(예: 「명가수」 중 Preislied 편곡)은 따로 센다."),
         en=dict(name="Excerpt share", definition="Share of work performances that give only part of a work (a movement, overture, aria …) rather than the whole (new in 1.1).", formula="1 − complete performances / work performances. A 'complete performance' is one where none of the work's entries on that program names a movement or part — a proxy from the record, not a verified complete performance.",
                 reading="Decade medians over completed seasons: 42% in the 1840s and 43% in the 1850s, down to 15% in the 1990s, 23% in the 2020s. By composer: Smetana 94%, Rossini 91%, Wagner 86% — Wagner is 2nd by work performances but 27th by complete performances. Bruckner and Webern 2–3%.",
                 caveat="Depends on the archive's movement field. An old program that listed one concerto movement without marking it counts as complete. The movement field is the only information separating staged operas from orchestral excerpts. 73 program–work pairs (88 weighted by concerts) have a part number but no movement and so count as complete; 105 pairs mix unmarked and excerpt entries and so count as excerpts. Arrangements that the archive files under a different work number (e.g. arrangements of the Prize Song from Die Meistersinger) are counted separately.")),
    dict(id="living_share", layer="D", group="repertoire", table="nyphil_season", unit="share", fmt=".1%", higher="more living composers", band=("living_share_low", "living_share_high"),
         ko=dict(name="생존 작곡가 점유율", definition="연주 시점에 살아 있던 작곡가의 작품이 차지하는 비율(1.1 신설).", formula="시즌 시작 연도에 생존한 작곡가의 작품 연주 수 / 생몰년이 확인된 작곡가의 작품 연주 수. 생몰년은 Wikidata(10회 이상 연주된 529명 검수). 하한·상한은 생몰년 미확인 작곡가를 모두 사망·모두 생존으로 둔 값.",
                 reading="10년 중앙값으로 1840년대 41%, 1900년대 22%, 1970~2000년대 7~11%, 2020년대 14%(모두 완결 시즌). 최저는 1993–94 시즌 3.7%. 2025–26 시즌 15.8%(하한 11.3%·상한 39.7%).",
                 caveat="최근 시즌은 10회 미만 연주된 신진 작곡가가 많아 생몰년 확인 비율이 2020년대 시즌에 72~81%로 떨어진다. 미확인 작곡가는 대부분 생존해 있을 것이므로 최근 값은 실제보다 낮을 가능성이 크다 — 상한과 함께 읽는다. 「시즌 시작 연도에 생존」은 연 단위 근사다."),
         en=dict(name="Living-composer share", definition="Share of work performances by composers alive at the time (new in 1.1).", formula="work performances by composers alive in the season's start year / work performances by composers with known dates. Dates from Wikidata (529 composers with 10+ performances, reviewed). Lower and upper bounds treat composers without dates as all dead / all living.",
                 reading="Decade medians: 41% in the 1840s, 22% in the 1900s, 7–11% from the 1970s to the 2000s, 14% in the 2020s (all completed seasons). The minimum is 3.7% in 1993–94. 2025–26: 15.8% (bounds 11.3%–39.7%).",
                 caveat="Recent seasons have many emerging composers with fewer than 10 performances, so date coverage falls to 72–81% in the 2020s. Most of them are presumably alive, so recent values are likely too low — read them with the upper bound. 'Alive in the start year' is a year-level approximation.")),
    dict(id="repertoire_age_median", layer="D", group="repertoire", table="nyphil_season", unit="years", fmt=".0f", higher="older",
         ko=dict(name="레퍼토리 나이", definition="연주된 음악이 사망한 지 몇 년 된 작곡가의 것인가 — 작품 연주로 가중한 중앙값(1.1 신설).", formula="작품 연주마다 (시즌 시작 연도 − 작곡가 사망 연도), 생존 작곡가는 0. 생몰년이 확인된 작품 연주에 대한 가중 중앙값(누적 가중치가 절반에 처음 닿는 값).",
                 reading="1842–43 시즌 15년, 1922–23 시즌 36년, 1962–63 시즌 61년, 1982–83 시즌 83년, 2025–26 시즌 76년. 10년 중앙값은 2010년대 96년이 최고.",
                 caveat="작품의 작곡 연도가 아니라 작곡가의 사망 연도를 쓴다(작품 연도는 공개 데이터에 결측이 많다). 생몰년 미확인 작곡가는 빠지므로 최근 시즌은 값이 높게 나올 수 있다. 생존 작곡가 점유율과 함께 본다."),
         en=dict(name="Repertoire age", definition="How long the composers whose music is played have been dead — the median, weighted by work performances (new in 1.1).", formula="per work performance (season start year − composer's death year), 0 for living composers; weighted median over performances with known dates (the first value at which the cumulative weight reaches half).",
                 reading="15 years in 1842–43, 36 in 1922–23, 61 in 1962–63, 83 in 1982–83, 76 in 2025–26. The highest decade median is 96 years in the 2010s.",
                 caveat="Uses the composer's death year, not the work's date (work dates are largely missing in open data). Composers without dates drop out, which may push recent values up. Read with the living-composer share.")),
    dict(id="canon_turnover", layer="D", group="repertoire", table="nyphil_turnover", unit="Jaccard", fmt=".2f", higher="more stable",
         ko=dict(name="정전 회전율", definition="10년 단위 최다 연주 작곡가 명단이 앞 10년과 얼마나 겹치는가(1.1 신설).", formula="자카드 지수 |A ∩ B| / |A ∪ B|, A·B는 이번·앞 10년의 상위 10명(또는 25명). 1이면 명단이 같고 0이면 하나도 겹치지 않는다.",
                 reading="상위 10명 기준 중앙값 0.54(10명 중 7명 남짓 유지), 범위 0.33(1850년대)~0.82(1930·2000년대). 상위 25명 기준은 2020년대가 0.85로 가장 높다.",
                 caveat="1840년대는 8시즌, 2020년대는 진행 중 시즌까지 7시즌으로 짧다. 순위 경계에서 동률은 이름순으로 끊으므로 경계의 한 명이 바뀌면 지수가 크게 움직인다."),
         en=dict(name="Canon turnover", definition="How much each decade's list of most-performed composers overlaps with the previous decade's (new in 1.1).", formula="Jaccard index |A ∩ B| / |A ∪ B| for the top 10 (or 25) composers of this and the previous decade. 1 = same list, 0 = no overlap.",
                 reading="Top 10: median 0.54 (roughly seven of ten stay), range 0.33 (1850s) to 0.82 (1930s, 2000s). Top 25: highest in the 2020s at 0.85.",
                 caveat="The 1840s have 8 seasons and the 2020s 7 including the one in progress. Ties at the cut-off are broken alphabetically, so one name changing at the boundary moves the index a lot.")),
]

# 1.3: score metrics already computed by score_metrics.py, published from 1.3 (definitions in registry_13.py)
from registry_13 import METRICS_13  # noqa: E402

_after_score = max(i for i, m in enumerate(METRICS) if m["layer"] == "A") + 1
METRICS[_after_score:_after_score] = METRICS_13

# 1.9: four new score metrics (score_metrics_19.py), after the other score metrics
from registry_19 import METRICS_19  # noqa: E402

_after_score = max(i for i, m in enumerate(METRICS) if m["layer"] == "A") + 1
METRICS[_after_score:_after_score] = METRICS_19

# 1.10: departure from the home key (score_metrics_110.py)
from registry_110 import METRICS_110  # noqa: E402

_after_score = max(i for i, m in enumerate(METRICS) if m["layer"] == "A") + 1
METRICS[_after_score:_after_score] = METRICS_110

# 1.12: semitone clustering and root-motion variety (score_metrics_112.py; the two candidates that passed gates_112.py)
from registry_112 import METRICS_112  # noqa: E402

_after_score = max(i for i, m in enumerate(METRICS) if m["layer"] == "A") + 1
METRICS[_after_score:_after_score] = METRICS_112

# 1.4: P3 performance metrics after the other performance metrics, P4 repertoire metrics at the end
from registry_14 import METRICS_14  # noqa: E402

_after_perf = max(i for i, m in enumerate(METRICS) if m["layer"] == "C") + 1
METRICS[_after_perf:_after_perf] = [m for m in METRICS_14 if m["layer"] == "C"]
METRICS += [m for m in METRICS_14 if m["layer"] == "D"]

METRIC_BY_ID = {m["id"]: m for m in METRICS}

# 1.8.1: state the common note preprocessing on every metric counted from the notes
# (score_metrics.note_metrics: grace notes dropped, tied continuations merged into the note they continue)
NOTE_RULE = {"ko": "음표는 꾸밈음을 빼고, 붙임줄로 이어진 뒷음은 앞 음에 합쳐 한 음으로 센다. 이어지는 앞 음을 찾지 못한 뒷음은 새 음으로 세지 않는다(그런 뒷음은 최상성부 지표에서만 「울리고 있는 음」으로 친다).",
             "en": "Grace notes are left out, and a tied continuation is merged into the note it continues and counted once. A continuation whose preceding note cannot be found is not counted as a new note (it remains a sounding note only for the top-line metrics)."}
for _m in METRICS:
    if _m.get("table") == "score" and _m.get("group") in ("pitch", "rhythm", "texture", "melody") and _m["id"] != "rhythm_entropy":  # rhythm_entropy states the tie handling itself
        for _l in ("ko", "en"):
            _m[_l]["formula"] = _m[_l]["formula"].rstrip() + " " + NOTE_RULE[_l]
