# -*- coding: utf-8 -*-
"""
23. 국문정책 도메인 코퍼스 조립 — 원본 9종 + 신규 확보 15종(이전 차수) + KEI 51건 + KRIHS 6건 = 81건
배경: v35~v36에서 국내정책 코퍼스를 9건→81건으로 확장(이전 차수 문서 발굴 + KEI/KRIHS 키워드스크리닝).
     이번 스크립트는 이 81건을 하나의 국문정책 도메인 코퍼스로 조립해 14/17-18번(학술/언론)과
     동일한 방식으로 별도 STM 도메인을 구성한다.
입력: 코퍼스_수집/정책_국내/ (PDF/HWP 원문), kei_포함.csv, krihs_포함_v2.csv
출력: STM_분석/데이터/카테고리분리_국문정책_STM입력.csv

[2026-09-28 수정] 문서당 텍스트 cutoff를 20,000자 → 200,000자로 상향(지도교수 피드백 반영).
20,000자 기준 재점검 결과 NATIONAL_DOCS 24건 중 18건(75%)이 절단되었고 일부는 13~19배
손실(제2차 국가안전관리기본계획 388,262자, 제4차 317,181자 등 원문 대비 5%만 남음)되어
문서 도입부만으로 STM이 학습된 상태였음을 확인. 200,000자는 영문정책 코퍼스의 문서 길이
중앙값(196,021자)에 맞춘 값 — 도메인분리를 애초에 도입한 이유(소스 간 토큰볼륨 불균형)와
동일 논리로, 상한을 완전히 없애면 EPA 문서 중 하나(101,536,668자)처럼 극단적으로 긴 문서가
코퍼스 전체 어휘를 지배할 위험이 있어 상한 자체는 유지하되 충분히 높였다.
"""
import os
import subprocess

import pandas as pd
from kiwipiepy import Kiwi

BASE = "PROJECT_ROOT"
POLICY_DIR = f"{BASE}/코퍼스_수집/정책_국내"
STM_DIR = f"{BASE}/STM_분석"
OUT_DIR = f"{STM_DIR}/데이터"

# ---------------------------------------------------------------
# 1) 원본 9종 + 신규 15종 국가급 문서 메타데이터(수기 정리)
#    text_files: 여러 파일(본책+별책, 본문+부록)은 이어붙임. is_hwp=True면 hwp5txt 사용.
# ---------------------------------------------------------------
NATIONAL_DOCS = [
    # (doc_id, title, year, [파일목록], is_hwp)
    ("NP_01", "국가물관리기본계획(변경) 2021-2030", 2021, ["01_국가물관리기본계획_변경_2021-2030.pdf"], False),
    ("NP_02", "한강유역물관리종합계획 2021-2030", 2021, ["02_한강유역물관리종합계획_2021-2030.pdf"], False),
    ("NP_03", "낙동강유역물관리종합계획 2021-2030", 2021, ["03_낙동강유역물관리종합계획_2021-2030.pdf"], False),
    ("NP_04", "금강유역물관리종합계획 2021-2030", 2021, ["04_금강유역물관리종합계획_2021-2030.pdf"], False),
    ("NP_05", "영산강섬진강제주권유역물관리종합계획 2021-2030", 2021, ["05_영산강섬진강제주권유역물관리종합계획_2021-2030.pdf"], False),
    ("NP_06", "제2차 물환경관리기본계획 2016-2025", 2016, ["06_제2차물환경관리기본계획_2016-2025.pdf"], False),
    ("NP_07", "제4차 국가기후위기적응대책", 2023, ["OCR:07_제4차국가기후위기적응대책_전체본.txt"], False),
    ("NP_08", "탄소중립·녹색성장 기본계획 제1차 2023", 2023, ["08_탄소중립녹색성장기본계획_제1차_2023.pdf"], False),
    ("NP_09", "제5차 국가안전관리기본계획 2025-2029", 2025, ["09_제5차국가안전관리기본계획_2025-2029.pdf"], False),
    ("NP_10", "제1차 물환경관리기본계획 2006-2015", 2006, ["제1차_물환경관리기본계획_2006-2015.hwp"], True),
    ("NP_11", "제1차 국가기후변화적응대책 2011-2015", 2010, ["제1차_국가기후변화적응대책_2011-2015_원본.hwp"], True),
    ("NP_12", "제2차 국가기후변화적응대책 2016-2020", 2015, ["제2차_국가기후변화적응대책_2016-2020.pdf"], False),
    ("NP_13", "제3차 국가기후변화적응대책 2021-2025", 2020, ["제3차_국가기후변화적응대책_2021-2025.pdf"], False),
    ("NP_14", "제3차 국가기후위기 적응 강화대책 2023-2025", 2023, ["제3차_국가기후위기적응강화대책_2023-2025.pdf"], False),
    ("NP_15", "제2차 국가안전관리기본계획 2010-2014", 2009, ["제2차_국가안전관리기본계획_2010-2014_본책.pdf", "제2차_국가안전관리기본계획_2010-2014_별책.pdf"], False),
    ("NP_16", "제3차 국가안전관리기본계획 2015-2019", 2015, ["제3차_국가안전관리기본계획_2015-2019.pdf"], False),
    ("NP_17", "제4차 국가안전관리기본계획 2020-2024", 2019, ["제4차_국가안전관리기본계획_2020-2024.pdf"], False),
    ("NP_18", "제3차 강우유출 비점오염원관리종합대책 2021-2025", 2020, ["제3차_강우유출비점오염원관리종합대책_2021-2025.pdf"], False),
    ("NP_19", "저영향개발(LID) 기술요소 가이드라인 2013", 2013, ["저영향개발LID_기술요소_가이드라인_2013_본문.pdf", "저영향개발LID_기술요소_가이드라인_2013_부록.pdf"], False),
    ("NP_20", "제2차 국가하수도종합계획 2016-2025", 2015, ["제2차_국가하수도종합계획_2016-2025.pdf"], False),
    ("NP_21", "제5차 국가생물다양성전략 2024-2028", 2023, ["제5차_국가생물다양성전략_2024-2028.pdf"], False),
    ("NP_22", "2050 탄소중립 시나리오안 2021", 2021, ["2050탄소중립시나리오안_2021.pdf"], False),
    ("NP_23", "2030 NDC 상향안 2021", 2021, ["2030_NDC_상향안_제출본원문_2021.pdf"], False),
    ("NP_24", "2030 국가온실가스감축목표(NDC) 최초제출본 2020", 2020, ["2030_국가온실가스감축목표_NDC_2020년12월_최초제출본.pdf"], False),
]


def extract_text(files, is_hwp):
    parts = []
    for fn in files:
        if fn.startswith("OCR:"):
            ocr_path = f"{STM_DIR}/데이터/ocr_output/{fn[4:]}"
            if not os.path.exists(ocr_path):
                print(f"  [경고] OCR 결과 없음(아직 실행 전?): {ocr_path}")
                continue
            with open(ocr_path, encoding="utf-8", errors="replace") as f:
                parts.append(f.read())
            continue
        path = f"{POLICY_DIR}/{fn}"
        if not os.path.exists(path):
            print(f"  [경고] 파일 없음: {fn}")
            continue
        if is_hwp:
            r = subprocess.run(["hwp5txt", path], capture_output=True, timeout=120)
        else:
            r = subprocess.run(["pdftotext", path, "-"], capture_output=True, timeout=120)
        parts.append(r.stdout.decode("utf-8", errors="replace"))
    return " ".join(parts)


def build_national():
    rows = []
    for doc_id, title, year, files, is_hwp in NATIONAL_DOCS:
        text = extract_text(files, is_hwp)
        rows.append({"doc_id": doc_id, "source": "국가급정책", "domain": "정책(국내)",
                     "title": title, "year": year, "text": text[:200000]})
        print(f"  {doc_id}: {len(text)}자 추출 ({title})")
    return pd.DataFrame(rows)


def build_kei():
    df = pd.read_csv(f"{POLICY_DIR}/kei_포함.csv")
    rows = []
    for _, r in df.iterrows():
        cid = r["c_id"]
        # kei_pdfs/<c_id>_<제목일부>.pdf 패턴으로 저장되어 있음
        matches = [f for f in os.listdir(f"{POLICY_DIR}/kei_pdfs") if f.startswith(f"{cid}_")]
        if not matches:
            print(f"  [경고] KEI PDF 없음: {cid} {r['title']}")
            continue
        path = f"{POLICY_DIR}/kei_pdfs/{matches[0]}"
        res = subprocess.run(["pdftotext", path, "-"], capture_output=True, timeout=120)
        text = res.stdout.decode("utf-8", errors="replace")
        rows.append({"doc_id": f"KEI_{cid}", "source": "KEI", "domain": "정책(국내)",
                     "title": r["title"], "year": r["pub_year"], "text": text[:200000]})
    print(f"  KEI: {len(rows)}건 추출")
    return pd.DataFrame(rows)


def build_krihs():
    # 6건만 실제 다운로드됨(11건은 API 미지원으로 보류) — krihs_pdfs 폴더의 실제 파일 기준으로 조립
    titles = {
        "6161448": ("신기후체제(Paris Agreement)에 대응한 국토교통 그린인프라성능지수 활용방안 연구", 2021),
        "6162589": ("포스트 코로나19 시대의 도시 그린인프라 계획모형 구축방안 연구", 2021),
        "6166465": ("신기후체계에 대응한 국토교통 그린인프라성능지수 활용방안 연구(요약)", 2021),
        "6166825": ("포스트 코로나19 시대의 도시 그린인프라 계획모형 구축방안 연구(요약)", 2021),
        "6585425": ("국토정책Brief 제344호 도시 빗물관리 개선을 위한 미국 저영향개발 적용사례와 시사점", 2022),
        "6585953": ("국토정책Brief 제872호 뉴노멀시대의 도시 그린인프라 계획모형 제안", 2022),
    }
    rows = []
    seen_cids = set()
    for fn in sorted(os.listdir(f"{POLICY_DIR}/krihs_pdfs")):
        cid = fn.split("_")[0]
        if cid not in titles or cid in seen_cids:
            continue  # 조사단계 샘플·중복 파일(같은 cid 재다운로드) 제외
        seen_cids.add(cid)
        title, year = titles[cid]
        path = f"{POLICY_DIR}/krihs_pdfs/{fn}"
        res = subprocess.run(["pdftotext", path, "-"], capture_output=True, timeout=120)
        text = res.stdout.decode("utf-8", errors="replace")
        rows.append({"doc_id": f"KRIHS_{cid}", "source": "KRIHS", "domain": "정책(국내)",
                     "title": title, "year": year, "text": text[:200000]})
    print(f"  KRIHS: {len(rows)}건 추출")
    return pd.DataFrame(rows)


COMPOUND_TERMS = [
    "자연기반해법", "그린인프라", "블루인프라", "블루그린인프라", "녹색인프라", "청색인프라", "녹색청색인프라",
    "저영향개발", "스펀지도시", "투수성포장", "불투수면", "생태계서비스", "생태인프라",
    "물환경", "물순환", "물관리", "물재이용", "우수관리", "재생수", "수생태", "생물다양성", "자연환경",
    "온실가스", "블루카본", "도시열섬", "도시숲", "기후위기", "강우유출", "우수유출", "비점오염", "유역관리",
    "기후변화", "탄소중립", "탄소흡수원",
]
ENG_STOPWORDS = set("the of and in on at by for with from to as is are was were be been being".split())
KR_STOPWORDS = set("""
연구 분석 결과 이용 통해 대한 위한 경우 기존 최근 본고 논문 자료 방법 검토 조사
필요 관련 이상 이하 대해 대상 실시 활용 목적 효과 가능 전체 각각 이러한 다양
개발 향후 제시 파악 확인 도출 우리 사용 진행 측면 부분 문제 상황 비교 참고
지역 국가 기관 시행 계획 추진 마련 강화 지원 제도 정책 사업 관리 운영 구축
""".split())


def tokenize_corpus(df):
    kiwi = Kiwi()
    for w in COMPOUND_TERMS:
        kiwi.add_user_word(w, "NNG", 0)

    def tok(text):
        if not isinstance(text, str) or not text.strip():
            return []
        tokens = kiwi.tokenize(text[:200000])
        keep = {"NNG", "NNP", "SL"}
        out = []
        for t in tokens:
            if t.tag in keep and len(t.form) > 1:
                if t.tag == "SL" and t.form.lower() in ENG_STOPWORDS:
                    continue
                out.append(t.form)
        return out

    df = df.copy()
    df["tokens"] = df["text"].apply(tok)
    from collections import Counter
    dfc = Counter()
    for toks in df["tokens"]:
        for w in set(toks):
            dfc[w] += 1
    n = len(df)
    vocab = {w for w, c in dfc.items() if c >= 3 and c / n <= 0.5 and w not in KR_STOPWORDS}
    print("필터 후 어휘 수:", len(vocab))
    df["tokens_f"] = df["tokens"].apply(lambda t: [w for w in t if w in vocab])
    df["doc_text"] = df["tokens_f"].apply(lambda t: " ".join(t))
    df["n_tokens"] = df["tokens_f"].apply(len)
    return df[df["n_tokens"] > 0].copy()


def main():
    print("국가급 문서 추출:")
    national = build_national()
    print("KEI 추출:")
    kei = build_kei()
    print("KRIHS 추출:")
    krihs = build_krihs()

    combined = pd.concat([national, kei, krihs], ignore_index=True)
    print("\n통합 코퍼스:", len(combined), "건")
    print(combined.groupby("source").size())

    combined = tokenize_corpus(combined)
    print("토큰화 후:", len(combined), "건")
    print(combined.groupby("source")["n_tokens"].agg(["count", "mean", "median"]))

    out_path = f"{OUT_DIR}/카테고리분리_국문정책_STM입력.csv"
    combined[["doc_id", "source", "domain", "year", "title", "n_tokens", "doc_text"]].to_csv(out_path, index=False)
    print("\n저장 완료:", out_path)


if __name__ == "__main__":
    main()
