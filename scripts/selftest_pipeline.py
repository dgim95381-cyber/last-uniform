#!/usr/bin/env python3
"""실제 API 키 없이 '수집 → 스냅샷 → 빌드 → 검사' 전체 파이프라인을 자체 점검한다.

문서(https://www.genrank.com/api/v2/docs.md)의 응답 모양을 본뜬 작은 목(mock) GenRank API v2 서버를
127.0.0.1에 띄우고, fetch_snapshot.py → build_site.py → verify_site.py 를 실제로 실행한다.
(이 스크립트는 공식 API를 부르지 않는다. 목의 가게 이름은 모두 가짜다.)
"""
from __future__ import annotations

import http.server
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parent.parent
MODELS = [
    ("openai/gpt-6-luna", "ChatGPT", "OpenAI"),
    ("naver/ai-briefing", "네이버 AI 브리핑", "Naver"),
    ("anthropic/claude-haiku-5.5", "Claude", "Anthropic"),
    ("google/gemini-3.5-flash-lite", "Gemini", "Google"),
    ("google/ai-overviews", "구글 AI 개요", "Google"),
    ("naver/ai-tab", "네이버 AI탭", "Naver"),
]
LEAVES = [
    ("services-beauty-hair", "미용실", "마포 미용실 추천해 줘", "테스트헤어샵 A", "테스트헤어샵 B", "테스트헤어샵 C"),
    ("services-beauty-skincare", "에스테틱 및 피부관리샵", "마포 피부관리샵 추천해 줘", "테스트피부 A", "테스트피부 B", "테스트피부 C"),
    ("services-beauty-nails", "네일샵", "마포 네일샵 추천해 줘", "테스트네일 A", "테스트네일 B", "테스트네일 C"),
    ("services-events-florists", "꽃집", "마포 꽃집 추천해 줘", "테스트꽃집 A", "테스트꽃집 B", "테스트꽃집 C"),
    ("services-events-photography", "사진 스튜디오", "마포 사진 스튜디오 추천해 줘", "테스트사진관 A", "테스트사진관 B", "테스트사진관 C"),
    ("places-dining-korean", "한식당", "마포 한식당 추천해 줘", "테스트한식 A", "테스트한식 B", "테스트한식 C"),
    ("places-dining", "식당", "마포 맛집 추천해 줘", "테스트맛집 A", "테스트맛집 B", "테스트맛집 C"),
    ("places-cafes", "카페 및 베이커리", "마포 카페 추천해 줘", "테스트카페 A", "테스트카페 B", "테스트카페 C"),
]
REGIONS = [
    {"id": "r-seoul", "slug": "seoul", "name_ko": "서울", "name_en": "Seoul", "level": "sido", "parent_id": None, "published": True,
     "leaves": [{"key": k, "published": True, "weeks_measured": 4} for k, *_ in LEAVES]},
    {"id": "r-mapo", "slug": "seoul-mapo", "name_ko": "마포", "name_en": "Mapo", "level": "district", "parent_id": "r-seoul", "published": True,
     "leaves": [{"key": k, "published": True, "weeks_measured": 4} for k, *_ in LEAVES]},
    {"id": "r-dobong", "slug": "seoul-dobong", "name_ko": "도봉", "name_en": "Dobong", "level": "district", "parent_id": "r-seoul", "published": True,
     "leaves": [{"key": "services-beauty-hair", "published": True, "weeks_measured": 4}, {"key": "services-professional-legal", "published": True, "weeks_measured": 4}]},
    {"id": "r-busan", "slug": "busan", "name_ko": "부산 전체", "name_en": "Busan", "level": "sido", "parent_id": None, "published": True,
     "leaves": [{"key": "places-cafes", "published": True, "weeks_measured": 4}, {"key": "places-dining-korean", "published": False, "weeks_measured": 3}]},
]
EXTRA_CATS = [("services-professional-legal", "법률 서비스"), ("places-cafes", "카페 및 베이커리")]
CATEGORIES = [{"key": k, "name_ko": n} for k, n, *_ in LEAVES] + [
    {"key": "services-professional-legal", "name_ko": "법률 서비스"},
    {"key": "products-baby-toys", "name_ko": "장난감"},
]


def make_result(leaf_key: str, leaf_name: str, text: str, region_slug: str, region_name: str, names: list[str], week: str):
    ids = []
    for i, nm in enumerate(names):
        eid = f"{leaf_key}-{region_slug}-{i+1}"
        ids.append({"id": eid, "slug": f"{nm.replace(' ', '-')}-{region_slug}", "name": nm, "score": round(60 - i * 11.3, 1)})
    responses = []
    cells = []
    for mi, (mid, mname, prov) in enumerate(MODELS):
        ents = []
        for i, e in enumerate(ids):
            if (mi + i) % 3 != 2:  # 일부 AI는 일부 가게를 안 부름
                ents.append({"id": e["id"], "slug": e["slug"], "name": e["name"], "rank": len(ents) + 1})
                cells.append({"entity_id": e["id"], "model_id": mid, "trials": 6, "mentions": max(1, 4 - i), "mean_rank": 1 + i, "cited": 1})
        responses.append({
            "model_id": mid, "status": "ok", "measured_at": week + "T00:00:00Z", "week_start": week, "route": "direct",
            "response_text": f"{region_name} {leaf_name}로는 {', '.join(x['name'] for x in ents)}이 언급되었습니다.",
            "entities": ents,
            "citations": [{"url": "https://blog.naver.com/test", "domain": "blog.naver.com", "title": "테스트 글", "type": "community"}],
        })
    return {
        "question": {"id": "q-" + leaf_key, "slug": f"{leaf_key}--{region_slug}", "text": text, "status": "active",
                     "intent": "best", "topic": "test", "week_start": week, "methodology_version": "7.2"},
        "week_start": week, "methodology_version": "7.2",
        "models": [{"model_id": m[0], "name": m[1], "provider": m[2], "weight": 0.166, "web_search": True, "collection": "api"} for m in MODELS],
        "responses": responses,
        "cells_4w": {"from_week": "2026-11-29", "to_week": week, "cells": cells},
        "entities": ids,
        "missing": [], "unchanged": [],
    }


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, obj, status=200):
        b = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urlparse(self.path)
        path = unquote(u.path)
        if path == "/api/v2/runs":
            scope = "regional" if "regional" in u.query else "national"
            self._json({"meta": {}, "runs": [
                {"id": "r-1", "week_start": "2026-12-27", "scope": scope, "language": "ko", "status": "running", "questions_total": 10, "questions_completed": 2},
                {"id": "r-0", "week_start": "2026-12-20", "scope": scope, "language": "ko", "status": "completed", "questions_total": 10, "questions_completed": 10},
                {"id": "r-old", "week_start": "2026-12-13", "scope": scope, "language": "ko", "status": "completed", "questions_total": 10, "questions_completed": 10},
            ]})
            return
        if path == "/api/v2/methodology":
            self._json({"meta": {}, "current": {"version": "7.2", "effective_from": "2026-12-13"}, "next": None, "changelog": []})
            return
        if path == "/api/v2/models":
            self._json({"meta": {}, "models": [
                {"model_id": m[0], "name": m[1], "provider": m[2], "weight": 0.166, "effective_from": "2026-12-01", "web_search": True, "collection": "api"}
                for m in MODELS], "retired": []})
            return
        if path == "/api/v2/regions":
            self._json({"meta": {}, "regions": REGIONS})
            return
        if path == "/api/v2/categories":
            self._json({"meta": {}, "total": len(CATEGORIES), "categories": CATEGORIES})
            return
        if path.startswith("/api/v2/questions/") and path.endswith("/results"):
            slug = path[len("/api/v2/questions/"):-len("/results")]
            if "--" not in slug:
                self._json({"error": "not found", "code": "NOT_FOUND"}, 404); return
            leaf_key, region_slug = slug.split("--", 1)
            region = next((r for r in REGIONS if r["slug"] == region_slug), None)
            leaf = next((l for l in LEAVES if l[0] == leaf_key), None)
            if not region or not leaf:
                self._json({"error": "not found", "code": "NOT_FOUND"}, 404); return
            rn = region["name_ko"].replace(" 전체", "")
            names = [f"테스트{leaf[1][:2]} {x}" for x in ["A", "B", "C"]]
            text = leaf[2].replace("마포", rn)
            self._json(make_result(leaf_key, leaf[1], text, region_slug, rn, names, "2026-12-20"))
            return
        self._json({"error": "not found", "code": "NOT_FOUND"}, 404)


def main():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    tmp = Path(tempfile.mkdtemp(prefix="lu-selftest-"))
    report = []
    try:
        env = dict(os.environ)
        env["GENRANK_API_KEY"] = "grk_selftest_not_a_real_key_0000"
        cmd1 = [sys.executable, str(ROOT / "scripts" / "fetch_snapshot.py"), "--api-base", f"http://127.0.0.1:{port}/api/v2",
                "--out", str(tmp / "snapshot.json"), "--raw", str(tmp / "raw"), "--pace", "0.01"]
        r1 = subprocess.run(cmd1, env=env, capture_output=True, text=True, timeout=120)
        report.append(("fetch_exit", r1.returncode))
        report.append(("fetch_out", (r1.stdout or r1.stderr).strip()[-300:]))
        if r1.returncode != 0:
            print("\n".join(f"{k}: {v}" for k, v in report)); sys.exit(1)
        snap = json.loads((tmp / "snapshot.json").read_text(encoding="utf-8"))
        m = snap["meta"]
        report.append(("meta", f"demo={m['demo']} week={m['week_start']} regions={m['region_count']} q={m['question_count']} entities={m['entity_count']} calls={m['calls']} window={m['mentions_window']}"))
        report.append(("region_names", [(r["slug"], r["name_ko"], r["full_name"], r["sido"], len(r["questions"])) for r in snap["regions"]]))
        mp = next(r for r in snap["regions"] if r["slug"] == "seoul-mapo")
        e = mp["questions"]["services-beauty-hair"]["entities"][0]
        report.append(("mapo_hair_top", f"{e['name']} named={e['named_count']}/{e['models_total']} 4w={e['mentions_4w']} trials={e['trials_4w']} cits={len(e['citations'])}"))
        assert m["demo"] is False
        assert m["week_start"] == "2026-12-20"
        assert len(mp["questions"]) == 8
        dob = next(r for r in snap["regions"] if r["slug"] == "seoul-dobong")
        assert len(dob["questions"]) == 1  # 이 준비표 업종이 1개만 측정된 동네
        bus = next(r for r in snap["regions"] if r["slug"] == "busan")
        assert bus["questions"]["places-dining-korean"]["provisional"] is True  # published:false(측정 3주)도 담되 임시 표시
        assert mp["questions"]["services-beauty-hair"]["provisional"] is False
        assert e["score"] is None
        assert e["named_count"] >= 2 and e["mentions_4w"] > 0

        r2 = subprocess.run([sys.executable, str(ROOT / "scripts" / "build_site.py"), "--snapshot", str(tmp / "snapshot.json"),
                             "--out", str(tmp / "site"), "--origin", "http://localhost:8080"], capture_output=True, text=True, timeout=180)
        report.append(("build_exit", r2.returncode))
        report.append(("build_out", (r2.stdout or r2.stderr).strip()[-200:]))
        assert r2.returncode == 0
        r3 = subprocess.run([sys.executable, str(ROOT / "scripts" / "verify_site.py"), "--site", str(tmp / "site"),
                             "--out", str(tmp / "verify.json")], capture_output=True, text=True, timeout=120)
        report.append(("verify_exit", r3.returncode))
        report.append(("verify_out", (r3.stdout or r3.stderr).strip()[-300:]))
        assert r3.returncode == 0
        home = (tmp / "site" / "index.html").read_text(encoding="utf-8")
        assert "demo-banner" not in home and "지금은 데모" not in home
        assert "테스트미용 A" in (tmp / "site" / "r" / "seoul-mapo" / "index.html").read_text(encoding="utf-8")
        report.append(("no_demo_banner_in_real_build", True))
        print("\n".join(f"{k}: {v}" for k, v in report))
        print("SELFTEST OK")
    finally:
        srv.shutdown()


if __name__ == "__main__":
    main()
