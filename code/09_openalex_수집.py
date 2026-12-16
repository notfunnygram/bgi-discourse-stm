# -*- coding: utf-8 -*-
"""OpenAlex 대량 수집: Cluster A AND Cluster B, 2000-2025, article|review"""
import json, time, urllib.request, urllib.parse, sys

CLUSTER_A = ["nature-based solution","NbS","green infrastructure","blue infrastructure",
"blue-green infrastructure","blue green infrastructure","low impact development","LID",
"sponge city","sponge cities","permeable pavement","permeab","impervious surface",
"ecosystem service","sustainable urban drainage","SUDS","SuDS","best management practice",
"BMP","water sensitive urban design","WSUD","integrated urban water management","IUWM",
"ecological infrastructure"]

CLUSTER_B = ["water environment","water cycle","hydrologic cycle","water management",
"water reuse","water recycling","water resource","water quality","groundwater","rainwater",
"stormwater management","reclaimed water","recycled water","watershed","river basin","lake",
"reservoir","river","stream","riparian","aquatic ecosystem","coastal zone","coastal area",
"wetland","biodiversity","natural environment","climate change","greenhouse gas","GHG",
"carbon","blue carbon","urban heat island","UHI","green space","urban forest","heatwave",
"heat wave","climate crisis","flood","inundation","drought","rainfall runoff",
"stormwater runoff","nonpoint source pollution","non-point source pollution","detention",
"retention basin","watershed management","greening"]

def q(terms):
    return "|".join(f'"{t}"' for t in terms)

filt = (
    f"title_and_abstract.search:{q(CLUSTER_A)},"
    f"title_and_abstract.search:{q(CLUSTER_B)},"
    f"publication_year:2000-2025,"
    f"type:article|review"
)
SELECT = "id,title,publication_year,primary_location,language,type,abstract_inverted_index,authorships"
BASE = "https://api.openalex.org/works"
MAILTO = "YOUR_EMAIL@example.com"
import os
OPENALEX_API_KEY = None
_env_path = os.path.expanduser("~/.config/bgi_research/openalex_key.env")
if os.path.exists(_env_path):
    for line in open(_env_path):
        if line.startswith("OPENALEX_API_KEY="):
            OPENALEX_API_KEY = line.strip().split("=", 1)[1]

def reconstruct_abstract(inv):
    if not inv:
        return ""
    positions = {}
    maxpos = 0
    for word, idxs in inv.items():
        for i in idxs:
            positions[i] = word
            if i > maxpos:
                maxpos = i
    return " ".join(positions.get(i, "") for i in range(maxpos + 1))

def fetch_page(cursor):
    params = {
        "filter": filt,
        "select": SELECT,
        "per-page": "200",
        "cursor": cursor,
        "mailto": MAILTO,
    }
    if OPENALEX_API_KEY:
        params["api_key"] = OPENALEX_API_KEY
    url = BASE + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": f"thesis-research/1.0 (mailto:{MAILTO})"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def main():
    out_path = "/tmp/openalex_works.jsonl"
    cursor = "*"
    total = None
    fetched = 0
    with open(out_path, "w", encoding="utf-8") as f:
        while cursor:
            for attempt in range(8):
                try:
                    data = fetch_page(cursor)
                    break
                except Exception as e:
                    wait = min(60, 5 * (2 ** attempt))
                    print(f"에러(재시도 {attempt+1}/8, {wait}초 대기): {e}", flush=True)
                    time.sleep(wait)
            else:
                print("8회 재시도 실패, 중단", flush=True)
                break

            if total is None:
                total = data["meta"]["count"]
                print(f"총 건수: {total}", flush=True)

            for w in data["results"]:
                rec = {
                    "id": w["id"],
                    "title": w.get("title"),
                    "publication_year": w.get("publication_year"),
                    "language": w.get("language"),
                    "type": w.get("type"),
                    "source": (((w.get("primary_location") or {}).get("source")) or {}).get("display_name"),
                    "abstract": reconstruct_abstract(w.get("abstract_inverted_index")),
                }
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fetched += len(data["results"])
            if fetched % 2000 < 200:
                print(f"{fetched}/{total} 수집됨", flush=True)

            cursor = data["meta"].get("next_cursor")
            if not data["results"]:
                break
            time.sleep(0.2)

    print(f"완료: {fetched}건 저장 -> {out_path}", flush=True)

if __name__ == "__main__":
    main()
