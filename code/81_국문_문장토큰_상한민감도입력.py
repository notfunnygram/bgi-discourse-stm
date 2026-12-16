# -*- coding: utf-8 -*-
"""
81. 국문 3개 도메인 문장 단위 토큰(연관어 네트워크용) + 국문 정책 문서 상한 민감도 입력(10만/20만/40만 자)
    (2026-12-15, 최종심사 심사위원 의견: 연관어 네트워크 결과 누락, 정책 전문 20만 자 상한 민감도)
원문은 14번(학술·언론)과 23·61번(국문 정책, OCR·국문본 교체 반영) 조립 함수를 그대로 불러와 만든다.
PDF·본문의 단일 줄바꿈은 문장 중간에서 끊긴 것이므로 공백으로 바꾸고 빈 줄만 문단 경계로 둔다. 토큰화는 같은 Kiwi 설정(NNG·NNP·SL, 2글자 이상, 복합어 사용자 사전)이고, 결과 토큰은 각 도메인 최종 STM 입력
어휘(80번 vocab_<d>.txt)로만 거른다. 문장 분리는 Kiwi split_into_sents.
출력(결과_TF_연관어/):
  sent_<d>.tsv.gz        doc_id, sid, tokens(공백 구분)  — 국문 학술·언론은 20,000자, 정책은 200,000자까지(모형과 같은 상한)
  kr_policy_cap<N>.csv   doc_id, source, year, title, n_tokens, doc_text  — N=100000/200000/400000
"""
import gzip, importlib.util, os, sys, re
import pandas as pd
from kiwipiepy import Kiwi

B = "PROJECT_ROOT/STM_분석"; OUT = f"{B}/결과_TF_연관어"

def load(name, path, patch=None):
    src = open(path, encoding="utf-8").read()
    if patch: src = patch(src)
    spec = importlib.util.spec_from_loader(name, loader=None); m = importlib.util.module_from_spec(spec)
    m.__file__ = path; exec(compile(src, path, "exec"), m.__dict__); return m

m14 = load("m14", f"{B}/코드/14_카테고리분리_코퍼스조립.py")
# 23번은 원문을 200,000자에서 자르므로, 상한 민감도를 위해 자르지 않은 원문을 받도록 그 부분만 바꿔 불러온다.
m23 = load("m23", f"{B}/코드/23_국문정책_코퍼스조립.py", lambda s: s.replace('"text": text[:200000]', '"text": text'))
m61 = load("m61", f"{B}/코드/61_국문정책_국가문서정정.py")   # NEW_INPUTS(OCR·국문본 교체)만 사용
m23.NATIONAL_DOCS = [(d, t, y, m61.NEW_INPUTS.get(d, f), h) for (d, t, y, f, h) in m23.NATIONAL_DOCS]

kiwi = Kiwi()
for w in m23.COMPOUND_TERMS: kiwi.add_user_word(w, "NNG", 0)
KEEP = {"NNG", "NNP", "SL"}
def toks_of(tokens, eng_stop):
    return [t.form for t in tokens if t.tag in KEEP and len(t.form) > 1 and not (t.tag == "SL" and t.form.lower() in eng_stop)]

def sentences(text, cap, vocab, eng_stop):
    if not isinstance(text, str) or not text.strip(): return []
    out = []
    t = re.sub(r"[ \t]*\n[ \t]*(?!\n)", " ", text[:cap].replace("\r", ""))   # PDF 줄바꿈(문장 중간)은 공백으로, 빈 줄은 문단 경계로 유지
    for s in kiwi.split_into_sents(t, return_tokens=True):
        w = [x for x in toks_of(s.tokens, eng_stop) if x in vocab]
        if w: out.append(w)
    return out

def write_sents(dom, df, cap, eng_stop):
    vocab = set(open(f"{OUT}/vocab_{dom}.txt", encoding="utf-8").read().split("\n"))
    n_s = 0
    with gzip.open(f"{OUT}/sent_{dom}.tsv.gz", "wt", encoding="utf-8") as f:
        f.write("doc_id\tsid\ttokens\n")
        for i, r in enumerate(df.itertuples()):
            for j, w in enumerate(sentences(r.text, cap, vocab, eng_stop)):
                f.write(f"{r.doc_id}\t{j}\t{' '.join(w)}\n"); n_s += 1
            if i % 200 == 0: print(f"  {dom} {i}/{len(df)}", flush=True)
    print(f"[{dom}] 문서 {len(df)}  문장 {n_s}", flush=True)

which = sys.argv[1:] or ["kr_academic", "kr_news", "kr_policy"]
if "kr_academic" in which:
    ids = pd.read_csv(f"{B}/데이터/카테고리분리_학술_STM입력.csv").doc_id
    raw = pd.concat([m14.build_riss(), m14.build_kci_v2()], ignore_index=True)
    raw = raw[raw.doc_id.isin(set(ids))].drop_duplicates("doc_id"); print("국문 학술 원문", len(raw), "/", len(ids))
    write_sents("kr_academic", raw, 20000, m14.ENG_STOPWORDS)
if "kr_news" in which:
    ids = pd.read_csv(f"{B}/데이터/카테고리분리_언론_STM입력.csv").doc_id
    raw = m14.build_bigkinds(); raw = raw[raw.doc_id.isin(set(ids))].drop_duplicates("doc_id"); print("국문 언론 원문", len(raw), "/", len(ids))
    write_sents("kr_news", raw, 20000, m14.ENG_STOPWORDS)
if "kr_policy" in which:
    fin = pd.read_csv(f"{B}/데이터/카테고리분리_국문정책_STM입력_v3_관련성제외.csv")
    raw = pd.concat([m23.build_national(), m23.build_kei(), m23.build_krihs()], ignore_index=True)
    raw = raw[raw.doc_id.isin(set(fin.doc_id))].drop_duplicates("doc_id"); print("국문 정책 원문", len(raw), "/", len(fin))
    raw["nchar"] = raw.text.str.len(); raw[["doc_id", "nchar"]].to_csv(f"{OUT}/kr_policy_원문길이.csv", index=False)
    print("원문 길이(자) 중앙값", raw.nchar.median(), " 20만 자 초과", (raw.nchar > 200000).sum(), "건  10만 자 초과", (raw.nchar > 100000).sum(), "건")
    write_sents("kr_policy", raw, 200000, m23.ENG_STOPWORDS)
    vocab = set(w for t in fin.doc_text for w in str(t).split())          # 최종 모형 어휘 고정
    meta = fin.set_index("doc_id")
    for cap in (100000, 200000, 400000):
        rows = []
        for r in raw.itertuples():
            w = [x for x in toks_of(kiwi.tokenize(r.text[:cap]), m23.ENG_STOPWORDS) if x in vocab]
            rows.append(dict(doc_id=r.doc_id, source=meta.loc[r.doc_id, "source"], year=meta.loc[r.doc_id, "year"],
                             title=meta.loc[r.doc_id, "title"], n_tokens=len(w), doc_text=" ".join(w)))
        d = pd.DataFrame(rows).set_index("doc_id").loc[list(fin.doc_id)].reset_index()
        d.to_csv(f"{OUT}/kr_policy_cap{cap}.csv", index=False); print(f"  cap {cap}: 토큰 합 {d.n_tokens.sum()}", flush=True)
