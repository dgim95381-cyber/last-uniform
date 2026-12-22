#!/usr/bin/env python3
"""디자인·화면 검증용 데모 스냅샷을 만든다.

- 실제 API 키 없이 화면·링크·빈 상태를 시험하기 위한 파일이다. 모든 페이지에 "데모" 표시가 붙는다.
- 가게 이름과 공개 점수 일부는 2026-12-21 GenRank.com 공개 지역 페이지(/ko-kr/r/...)에서 눈으로 확인한 값을
  손으로 옮겨 적은 것이고, AI 서비스별 언급 수·인용 수는 화면 시험용으로 결정적으로 만든 값이다.
- 실제 제출용 데이터는 scripts/fetch_snapshot.py 가 API로 만든 data/snapshot.json 이다. (demo: false)
"""
import hashlib
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

KST = timezone(timedelta(hours=9))
OUT = Path(__file__).resolve().parent.parent / "data" / "demo_snapshot.json"

MODELS = [
    {"model_id": "openai/gpt-6-luna", "name": "ChatGPT", "provider": "OpenAI"},
    {"model_id": "naver/ai-briefing", "name": "네이버 AI 브리핑", "provider": "Naver"},
    {"model_id": "anthropic/claude-haiku-5.5", "name": "Claude", "provider": "Anthropic"},
    {"model_id": "google/gemini-3.5-flash-lite", "name": "Gemini", "provider": "Google"},
    {"model_id": "google/ai-overviews", "name": "구글 AI 개요", "provider": "Google"},
    {"model_id": "naver/ai-tab", "name": "네이버 AI탭", "provider": "Naver"},
]

# (slug, 이름, 전체지역명, sido)
REGIONS = [
    ("seoul-gasan", "가산", "서울특별시 금천구", "서울"),
    ("seoul-gangnam", "강남", "서울특별시 강남구", "서울"),
    ("seoul-gangdong", "강동", "서울특별시 강동구", "서울"),
    ("seoul-gangseo", "강서", "서울특별시 강서구", "서울"),
    ("seoul-geondae", "건대", "서울특별시 광진구", "서울"),
    ("seoul-guro", "구로", "서울특별시 구로구", "서울"),
    ("seoul-nowon", "노원", "서울특별시 노원구", "서울"),
    ("seoul-dobong", "도봉", "서울특별시 도봉구", "서울"),
    ("seoul-mapo", "마포", "서울특별시 마포구", "서울"),
    ("seoul-mokdong", "목동", "서울특별시 양천구", "서울"),
    ("seoul-sadang", "사당", "서울특별시 동작구", "서울"),
    ("seoul-seocho", "서초", "서울특별시 서초구", "서울"),
    ("seoul-seongbuk", "성북", "서울특별시 성북구", "서울"),
    ("seoul-seongsu", "성수", "서울특별시 성동구", "서울"),
    ("seoul-songpa", "송파", "서울특별시 송파구", "서울"),
    ("seoul-suyu", "수유", "서울특별시 강북구", "서울"),
    ("seoul-sillim", "신림", "서울특별시 관악구", "서울"),
    ("seoul-sinchon", "신촌", "서울특별시 서대문구", "서울"),
    ("seoul-yeongdeungpo", "영등포", "서울특별시 영등포구", "서울"),
    ("seoul-yongsan", "용산", "서울특별시 용산구", "서울"),
    ("seoul-eunpyeong", "은평", "서울특별시 은평구", "서울"),
    ("seoul-euljiro", "을지로", "서울특별시 중구", "서울"),
    ("seoul-jongno", "종로", "서울특별시 종로구", "서울"),
    ("seoul-jungnang", "중랑", "서울특별시 중랑구", "서울"),
    ("seoul-cheongnyangni", "청량리", "서울특별시 동대문구", "서울"),
    ("busan", "부산 전체", "부산광역시", "부산"),
    ("busan-seomyeon", "서면", "부산광역시 부산진구", "부산"),
    ("busan-haeundae", "해운대", "부산광역시 해운대구", "부산"),
    ("daegu", "대구 전체", "대구광역시", "대구"),
    ("daegu-suseong", "수성구", "대구광역시 수성구", "대구"),
    ("incheon", "인천 전체", "인천광역시", "인천"),
    ("incheon-bupyeong", "부평", "인천광역시 부평구", "인천"),
    ("incheon-songdo", "송도", "인천광역시 연수구", "인천"),
    ("gwangju", "광주 전체", "광주광역시", "광주"),
    ("gwangju-sangmu", "상무지구", "광주광역시 서구", "광주"),
    ("daejeon", "대전 전체", "대전광역시", "대전"),
    ("daejeon-dunsan", "둔산", "대전광역시 서구", "대전"),
    ("ulsan", "울산 전체", "울산광역시", "울산"),
    ("sejong", "세종 전체", "세종특별자치시", "세종"),
    ("gg-gwangmyeong", "광명", "경기도 광명시", "경기"),
    ("gg-guri", "구리", "경기도 구리시", "경기"),
    ("gg-gimpo", "김포", "경기도 김포시", "경기"),
    ("gg-dasan", "다산", "경기도 남양주시", "경기"),
    ("gg-dongtan", "동탄", "경기도 화성시", "경기"),
    ("gg-bucheon", "부천", "경기도 부천시", "경기"),
    ("gg-bundang", "분당", "경기도 성남시", "경기"),
    ("gg-sanbon", "산본", "경기도 군포시", "경기"),
    ("gg-suwon", "수원", "경기도 수원시", "경기"),
    ("gg-siheung", "시흥", "경기도 시흥시", "경기"),
    ("gg-ansan", "안산", "경기도 안산시", "경기"),
    ("gg-yongin", "용인", "경기도 용인시", "경기"),
    ("gg-uijeongbu", "의정부", "경기도 의정부시", "경기"),
    ("gg-ilsan", "일산", "경기도 고양시", "경기"),
    ("gg-paju", "파주", "경기도 파주시", "경기"),
    ("gg-pyeongchon", "평촌", "경기도 안양시", "경기"),
    ("gg-pyeongtaek", "평택", "경기도 평택시", "경기"),
    ("gg-hanam", "하남", "경기도 하남시", "경기"),
    ("gw-gangneung", "강릉", "강원특별자치도 강릉시", "강원"),
    ("gw-wonju", "원주", "강원특별자치도 원주시", "강원"),
    ("gw-chuncheon", "춘천", "강원특별자치도 춘천시", "강원"),
    ("cb-cheongju", "청주", "충청북도 청주시", "충북"),
    ("cn-asan", "아산", "충청남도 아산시", "충남"),
    ("cn-cheonan", "천안", "충청남도 천안시", "충남"),
    ("jb-iksan", "익산", "전북특별자치도 익산시", "전북"),
    ("jb-jeonju", "전주", "전북특별자치도 전주시", "전북"),
    ("jn-mokpo", "목포", "전라남도 목포시", "전남"),
    ("jn-suncheon", "순천", "전라남도 순천시", "전남"),
    ("jn-yeosu", "여수", "전라남도 여수시", "전남"),
    ("gb-gumi", "구미", "경상북도 구미시", "경북"),
    ("gb-pohang", "포항", "경상북도 포항시", "경북"),
    ("gn-gimhae", "김해", "경상남도 김해시", "경남"),
    ("gn-yangsan", "양산", "경상남도 양산시", "경남"),
    ("gn-jinju", "진주", "경상남도 진주시", "경남"),
    ("gn-changwon", "창원", "경상남도 창원시", "경남"),
    ("jeju", "제주 전체", "제주특별자치도", "제주"),
]

LEAVES = [
    {"key": "services-beauty-hair", "name_ko": "미용실", "name_contains": ["미용실"]},
    {"key": "services-beauty-skincare", "name_ko": "에스테틱 및 피부관리샵", "name_contains": ["에스테틱"]},
    {"key": "services-beauty-nail", "name_ko": "네일숍", "name_contains": ["네일"]},
    {"key": "places-flowers", "name_ko": "꽃집", "name_contains": ["꽃집"]},
    {"key": "places-photo-studio", "name_ko": "사진 스튜디오", "name_contains": ["사진"]},
    {"key": "places-dining-korean", "name_ko": "한식당", "name_contains": ["한식"]},
    {"key": "places-dining-best", "name_ko": "맛집", "name_contains": ["맛집"]},
    {"key": "places-cafes", "name_ko": "카페 및 베이커리", "name_contains": ["카페"]},
]

QUESTION_TEXTS = {
    "services-beauty-hair": "{r} 미용실 추천해 줘",
    "services-beauty-skincare": "{r} 피부관리샵 추천해 줘",
    "services-beauty-nail": "{r} 네일숍 추천해 줘",
    "places-flowers": "{r} 꽃집 추천해 줘",
    "places-photo-studio": "{r} 사진관 추천해 줘",
    "places-dining-korean": "{r} 한식당 추천해 줘",
    "places-dining-best": "{r} 맛집 추천해 줘",
    "places-cafes": "{r} 카페 추천해 줘",
}

# 공개 페이지에서 확인한 가게 이름과 점수 (데모용 손 옮김). AI별 수치는 아래에서 결정적으로 만든다.
DATA = {
    "seoul-mapo": {
        "services-beauty-hair": [("준오헤어 마포공덕점", 34.8), ("보그헤어 로윈마포공덕점", 22.2), ("카이정헤어 마포공덕역점", 18.7)],
        "places-flowers": [("소호앤노호 마포점", 23.3), ("호노보노", 22.0), ("플로라운지 홍대점", 20.7)],
        "places-photo-studio": [("블랑무드", 20.7), ("피엔스튜디오 홍대점", 19.5), ("맑은날 사진관", 16.5)],
        "places-dining-korean": [("조선초가한끼 마포점", 37.4), ("마포나루 아크로점", 28.8), ("마포옥", 27.5)],
        "places-dining-best": [("월화식당 마포본점", 34.8), ("진대감 마포점", 22.3), ("마포옥", 19.7)],
        "places-cafes": [("프릳츠 도화점", 62.9), ("채그로", 21.3), ("환대커피워크", 19.4)],
        "services-beauty-skincare": [("공덕 피부관리 스킨핏 헤드스파 마포공덕점", 22.8), ("로이에스테틱", 17.9), ("타임리스피부과의원 마포점", 14.9)],
    },
    "seoul-gangnam": {
        "services-beauty-hair": [("준오헤어 강남역스퀘어점", 41.2), ("차홍룸 강남역점", 27.4), ("가르시니 강남점", 18.1)],
        "places-dining-korean": [("유니네 고깃간", 33.5), ("강남진해물찜", 24.9), ("청담수라간", 17.8)],
        "places-cafes": [("어퍼앤언더", 29.4), ("센터커피 강남", 21.0), ("카페 오르", 15.6)],
        "places-flowers": [("꽃집 플로레스 강남", 19.8), ("몽블랑 플라워", 17.2), ("꽃배달 하랑", 11.4)],
    },
    "seoul-songpa": {
        "places-dining-korean": [("본디", 31.8), ("송파 동래집", 22.1), ("돌고래솥", 16.3)],
        "places-cafes": [("아키비스트 송파점", 26.7), ("라피네 잠실", 19.2), ("브런치카페 온", 13.0)],
        "services-beauty-hair": [("무이 송파점", 24.9), ("준오헤어 잠실점", 21.5), ("살롱드왈츠", 15.8)],
        "places-photo-studio": [("스튜디오 그날 잠실", 18.3), ("사진관 오늘", 14.7)],
    },
    "seoul-eunpyeong": {
        "places-dining-korean": [("육쯥 녹번점", 29.6), ("은평 장터국밥", 18.4)],
        "places-cafes": [("1인1잔", 33.1), ("연신내 로스터리", 14.9)],
        "services-beauty-skincare": [("은평 피부관리 하람", 15.3)],
    },
    "seoul-seongsu": {
        "places-dining-korean": [("난포", 36.2), ("성수 옥집", 22.4), ("할머니의 레시피", 19.1)],
        "places-cafes": [("대림창고", 44.7), ("어니언 성수", 27.5), ("사이렌 커피", 13.8)],
        "services-beauty-hair": [("차홍룸 서울숲점", 28.4), ("성수 헤어 살롱", 17.6)],
        "places-flowers": [("성수 플라워 마켓", 16.9), ("꽃집 봄", 12.8)],
    },
    "busan": {
        "places-dining-korean": [("합천국밥집", 27.3), ("부산 돼지국밥 원조", 21.6), ("해운대 밀면", 15.2)],
        "places-cafes": [("웨이브온커피", 24.1), ("모모스커피", 19.8), ("커피 스탠다드 부산", 12.4)],
        "services-beauty-hair": [("준오헤어 서면역점", 26.5), ("살롱 봄 서면", 16.2)],
    },
    "busan-haeundae": {
        "places-dining-korean": [("금수복국 해운대본점", 30.1), ("해운대 원조국밥", 17.7)],
        "places-cafes": [("모모스커피 마린시티점", 33.6), ("해운대 로스터", 14.0)],
        "services-beauty-hair": [("마노드제이미 해운대 마린시티점", 22.3), ("살롱 드 해운대", 13.4)],
    },
    "daegu": {
        "places-dining-korean": [("페어링테이블", 28.8), ("대구 국밥집", 18.2)],
        "places-cafes": [("니드오", 24.9), ("대구 커피랩", 13.1)],
        "services-beauty-hair": [("살롱드부래미 범어점", 23.3)],
    },
    "incheon-songdo": {
        "places-dining-korean": [("밥상편지 송도점", 29.8), ("송도 국수집", 15.6)],
        "places-cafes": [("포레스트아웃팅스 송도점", 31.4), ("송도 커피독", 14.4)],
        "services-beauty-hair": [("준오헤어 송도센트럴파크점", 25.7)],
    },
}


def stable_int(*parts, mod):
    h = hashlib.sha1("|".join(parts).encode("utf-8")).hexdigest()
    return int(h[:8], 16) % mod


def build_entity(region, leaf, name, score, order):
    eid = hashlib.sha1(f"{region}|{leaf}|{name}".encode()).hexdigest()[:10]
    korean_part = name.replace(" ", "-")
    slug = f"{korean_part}-{region}"
    n_models = 6 - min(3, order) - stable_int(region, leaf, name, "m", mod=2)
    n_models = max(1, min(6, n_models))
    by_model = []
    mentions_total = 0
    trials_total = 0
    for i, m in enumerate(MODELS):
        named = (i + stable_int(region, leaf, name, m["model_id"], mod=6)) % 6 < n_models
        mentions = (stable_int(region, leaf, name, m["model_id"], "men", mod=5) + 1) if named else 0
        trials = 6
        mentions_total += mentions
        trials_total += trials
        by_model.append({
            "model_id": m["model_id"],
            "name": m["name"],
            "named": named,
            "mentions": mentions,
            "trials": trials,
        })
    cits = [
        ("naver.com", "https://naver.com"),
        ("instagram.com", "https://www.instagram.com"),
        ("blog.naver.com", "https://blog.naver.com"),
    ]
    citations = [
        {"domain": d, "url": u, "title": f"{name} 관련 페이지 ({d})", "responses": 1 + stable_int(region, leaf, name, d, mod=3)}
        for d, u in cits[: 1 + stable_int(region, leaf, name, "c", mod=3)]
    ]
    return {
        "id": eid,
        "slug": slug,
        "name": name,
        "score": score,
        "named_count": sum(1 for x in by_model if x["named"]),
        "models_total": len(MODELS),
        "mentions_4w": mentions_total,
        "trials_4w": trials_total,
        "by_model": by_model,
        "citations": citations,
        "genrank_url": "https://www.genrank.com/ko-kr/e/" + slug,
    }


def main():
    regions = []
    for slug, name, full, sido in REGIONS:
        qs = {}
        for leaf, rows in DATA.get(slug, {}).items():
            qslug = f"{leaf}--{slug}"
            tpl = QUESTION_TEXTS[leaf]
            entities = [build_entity(slug, leaf, n, s, i + 1) for i, (n, s) in enumerate(rows)]
            for i, e in enumerate(entities):
                e["order"] = i + 1
            qs[leaf] = {
                "slug": qslug,
                "text": tpl.format(r=name.replace(" 전체", "")),
                "week_start": "2026-12-20",
                "genrank_url": "https://www.genrank.com/ko-kr/q/" + qslug,
                "entity_count": len(entities),
                "entities": entities,
            }
        regions.append({
            "id": "demo-" + slug,
            "slug": slug,
            "name_ko": name,
            "full_name": full,
            "level": "sido" if name.endswith("전체") else ("district" if sido == "서울" else "sigungu"),
            "sido": sido,
            "published": True,
            "genrank_url": "https://www.genrank.com/ko-kr/r/" + slug,
            "measured_leaf_count": len(qs),
            "questions": qs,
        })

    # 측정 지역이 아닌 곳(데모)은 빈 상태 시험용으로 남겨 둔다.
    leaves = []
    for lf in LEAVES:
        n = sum(1 for r in regions if lf["key"] in r["questions"])
        leaves.append({
            "key": lf["key"],
            "name_ko": lf["name_ko"],
            "genrank_url": "https://www.genrank.com/ko-kr/c/" + lf["key"],
            "regions_count": n,
        })

    snapshot = {
        "meta": {
            "source": "GenRank.com",
            "source_url": "https://www.genrank.com/ko-kr/contest",
            "language": "ko",
            "api_base": "https://www.genrank.com/api/v2",
            "built_at": datetime.now(KST).isoformat(timespec="seconds"),
            "week_start": "2026-12-20",
            "week_end": "2026-12-26",
            "week_number": "2026-52",
            "methodology_version": "7.2",
            "demo": True,
            "demo_note": "화면·링크 점검용 데모입니다. 가게 이름 일부는 2026-12-21 공개 지역 페이지에서 옮겼고, AI별 수치·인용은 화면 시험용입니다. 실제 제출용은 API 키로 다시 빌드합니다.",
            "calls": 0,
            "default_graduation_date": "2027-02-05",
            "models": MODELS,
        },
        "leaves": leaves,
        "regions": regions,
    }
    OUT.write_text(json.dumps(snapshot, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size:,} bytes) — regions={len(regions)} questions={sum(len(r['questions']) for r in regions)}")


if __name__ == "__main__":
    main()
