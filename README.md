# bgi-discourse-stm

블루-그린 인프라(BGI)의 기후변화 적응·완화 담론구조를 텍스트 마이닝과 구조적 토픽모형(STM)으로 분석한 석사학위논문의 분석 코드, 분석 문헌 목록, 토픽 코딩표입니다.

> 신은지 (2026). 블루-그린 인프라의 기후변화 적응·완화 담론구조: 텍스트 마이닝과 구조적 토픽모형(STM)을 활용한 국내외 비교 분석. 서울시립대학교 국제도시과학전문대학원 국제개발협력학과 석사학위논문.
>
> Shin, E. (2026). *Climate Change Adaptation and Mitigation Discourse in Blue-Green Infrastructure: A Text-Mining and Structural Topic Model Analysis.* Master's thesis, University of Seoul.

## 구성

| 경로 | 내용 |
|---|---|
| `code/` | 수집·전처리·STM 적합·가설검증·견고성 점검·그림 생성 스크립트(Python, R). 파일 번호는 작업 순서 |
| `data/literature/` | 6개 도메인 최종 분석 문헌 목록(`doc_id`, 출처, 식별자, 링크, 연도, 제목). 영문 학술은 DOI 열 포함(79,801건 중 70,721건)이며, 파일 크기 때문에 `en_academic_documents_part1~3.csv`로 나눔. 원문·초록은 저작권 때문에 포함하지 않음 |
| `data/topic_coding/topic_coding_99.csv` | 99개 토픽의 A/M/I/O 코딩표(비중, 확률순·FREX순 대표어, 대표문헌). 논문 부록 A와 같음 |
| `data/keywords/search_keywords_54.csv` | 검색 키워드 54개와 용어군(A: BGI 관련 개념어 17개, B: 물환경·기후 맥락어 37개). 논문 표 4-1과 같음 |

## 도메인

| 도메인 | 출처 | 최종 문서 수 | STM 토픽 수(K) |
|---|---|---:|---:|
| 국문 학술 `kr_academic` | RISS, KCI | 1,536 | 15 |
| 국문 언론 `kr_news` | BIGKinds(전국일간지 12개사) | 537 | 16 |
| 국문 정책 `kr_policy` | 국가급 법정계획, KEI, KRIHS | 63 | 8 |
| 영문 학술 `en_academic` | Scopus, OpenAlex | 79,801 | 20 |
| 영문 정책 `en_policy` | World Bank, UNEP, EPA, OECD, EEA, IPCC | 958 | 20 |
| 영문 언론 `en_news` | ProQuest Global Newsstream | 2,302 | 20 |

코딩 범주: A = 적응(Adaptation), M = 완화(Mitigation), I = 통합(Integrated), O = 기타(Other).

## 주요 스크립트

| 단계 | 스크립트 |
|---|---|
| 수집·선별·중복 제거 | `01`–`04`, `09`–`12`, `28`, `29`, `39` |
| 코퍼스 조립·형태소 분석 | `05`, `14`, `19`, `23`, `61` |
| searchK와 STM 적합 | `06`–`08`, `15`–`18`, `20`–`22`, `25`, `26`, `30`, `31`, `40`, `44`, `45`, `46`, `53`, `62`, `64`, `73` |
| TF-IDF(S3)·TF·연관어 네트워크 | `32`, `52`, `80`–`83`, `86` |
| 가설검증(H1 부트스트랩, H2 Mann-Kendall, H3 비교) | `41`, `60`, `63`, `65`, `68` |
| 견고성 점검(코딩 시나리오, K 민감도, LDA 비교, 문서 상한) | `42`, `66`, `67`, `69`, `84`, `85` |
| 그림·부록 표 | `27`, `34`–`37`, `43`, `48`–`51`, `54`–`56`, `70`–`78` |

## 실행 환경

- R 4.6: `stm`, `quanteda`, `data.table`, `modifiedmk`, `Kendall`, `trend`, `topicmodels`, `tm`, `jsonlite`
- Python 3: `kiwipiepy`(국문 형태소 분석), `pandas`, `networkx` 3.2(Louvain 군집), `matplotlib`, `wordcloud`
- 스캔 문서 OCR: Tesseract(kor)

스크립트의 `PROJECT_ROOT`, `FONT_DIR`, `DOWNLOADS_DIR`는 로컬 경로로 바꾸어 실행합니다. OpenAlex 수집(`09`)에는 본인 이메일(`mailto`)을, Scopus 수집에는 기관 API 키를 환경변수로 넣어야 합니다. 원문 텍스트는 각 데이터베이스와 기관의 이용 조건 때문에 배포하지 않으므로, 문헌 목록의 식별자로 원문을 다시 내려받아야 결과를 재현할 수 있습니다.

## 인용

```
신은지, 2026, 블루-그린 인프라 기후변화 적응·완화 담론분석 코드 및 문헌 목록(bgi-discourse-stm), GitHub 저장소, https://github.com/notfunnygram/bgi-discourse-stm
```

## 라이선스

코드는 MIT 라이선스를 따릅니다(`LICENSE`). 문헌 목록은 서지 메타데이터이며, 각 문헌의 저작권은 원저작자에게 있습니다.
