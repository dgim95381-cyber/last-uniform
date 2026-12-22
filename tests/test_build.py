import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_site  # noqa: E402
import fetch_snapshot  # noqa: E402


class ParseQuestionTest(unittest.TestCase):
    def _sample(self):
        return {
            "question": {"slug": "services-beauty-hair--seoul-mapo", "text": "마포 미용실 추천해 줘", "week_start": "2026-12-20"},
            "models": [{"model_id": "m1"}, {"model_id": "m2"}],
            "responses": [
                {"model_id": "m1", "status": "ok", "entities": [
                    {"id": "e1", "slug": "준오헤어-마포-seoul-mapo", "name": "준오헤어 마포", "rank": 1},
                    {"id": "e2", "slug": "보그헤어-마포-seoul-mapo", "name": "보그헤어 마포", "rank": 2},
                ], "citations": [{"url": "https://blog.naver.com/x", "domain": "blog.naver.com", "title": "t"}]},
                {"model_id": "m2", "status": "ok", "entities": [
                    {"id": "e1", "slug": "준오헤어-마포-seoul-mapo", "name": "준오헤어 마포", "rank": 1},
                ], "citations": [{"url": "https://naver.com", "domain": "naver.com"}]},
            ],
            "cells_4w": {"from_week": "2026-11-29", "to_week": "2026-12-20", "cells": [
                {"entity_id": "e1", "model_id": "m1", "trials": 6, "mentions": 4, "mean_rank": 1.5},
                {"entity_id": "e1", "model_id": "m2", "trials": 6, "mentions": 3, "mean_rank": 2.0},
                {"entity_id": "e2", "model_id": "m1", "trials": 6, "mentions": 1, "mean_rank": 2.5},
            ]},
            "entities": [{"id": "e1", "slug": "준오헤어-마포-seoul-mapo", "name": "준오헤어 마포", "score": 33.4},
                         {"id": "e2", "slug": "보그헤어-마포-seoul-mapo", "name": "보그헤어 마포", "score": 12.1}],
        }

    def test_parse_question_counts(self):
        models = [{"model_id": "m1", "name": "ChatGPT"}, {"model_id": "m2", "name": "Claude"}]
        out = fetch_snapshot.parse_question(self._sample(), {}, "seoul-mapo", "마포", "services-beauty-hair", models, "2026-12-20")
        self.assertTrue(out.pop("_has_4w"))
        self.assertEqual(out["text"], "마포 미용실 추천해 줘")
        self.assertEqual(len(out["entities"]), 2)
        e1 = out["entities"][0]
        self.assertEqual(e1["name"], "준오헤어 마포")
        self.assertEqual(e1["named_count"], 2)
        self.assertEqual(e1["mentions_4w"], 7)
        self.assertEqual(e1["trials_4w"], 12)
        # 실제 API v2 결과 응답에는 score가 없다 → 만들지 않는다
        self.assertIsNone(e1["score"])
        self.assertEqual(e1["mean_rank_4w"], 1.7)  # (1.5*4 + 2.0*3) / 7
        self.assertEqual(sorted(c["domain"] for c in e1["citations"]), ["blog.naver.com", "naver.com"])
        from urllib.parse import unquote
        self.assertEqual(unquote(e1["genrank_url"]), "https://www.genrank.com/ko-kr/e/" + e1["slug"])
        e2 = out["entities"][1]
        self.assertEqual(e2["named_count"], 1)
        self.assertEqual(e2["mentions_4w"], 1)

    def test_parse_question_without_4w(self):
        data = self._sample()
        data.pop("cells_4w")
        out = fetch_snapshot.parse_question(data, {}, "seoul-mapo", "마포", "services-beauty-hair",
                                            [{"model_id": "m1", "name": "ChatGPT"}, {"model_id": "m2", "name": "Claude"}], "2026-12-20")
        self.assertFalse(out.pop("_has_4w"))
        self.assertEqual(out["entities"][0]["mentions_4w"], 2)  # 이번 주 이름을 낸 AI 수


class DemoBuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "site"
        snap = json.loads((ROOT / "data" / "demo_snapshot.json").read_text(encoding="utf-8"))
        site = build_site.Site(snap, cls.out, "", "http://localhost:8080", gen_og=False)
        site.build()
        cls.snap = snap

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_index_first_html_contains_service_line(self):
        html = (self.out / "index.html").read_text(encoding="utf-8")
        self.assertIn("AI 6곳이 이번 주 답변에서 실제로 이름을 부른 동네 곳", html)
        self.assertIn("<title>", html)
        self.assertIn('property="og:image"', html)
        self.assertIn("출처: GenRank.com", html)
        self.assertIn("마포", html)

    def test_region_page_has_full_plan_in_first_html(self):
        html = (self.out / "r" / "seoul-mapo" / "index.html").read_text(encoding="utf-8")
        self.assertIn("준오헤어 마포공덕점", html)
        self.assertIn('data-d-minus="21"', html)
        self.assertIn("1.15", html)
        self.assertIn("data-slot=\"hair\"", html)
        self.assertIn("id=\"plan-data\"", html)
        self.assertIn("genrank.com/ko-kr/e/", html)  # GenRank 가게 페이지 링크
        self.assertIn("genrank.com/ko-kr/q/", html)  # 질문 페이지 링크
        self.assertIn("2026-12-20", html)
        self.assertIn("class=\"stamp-btn\"", html)

    def test_empty_region_state(self):
        html = (self.out / "r" / "seoul-dobong" / "index.html").read_text(encoding="utf-8")
        self.assertIn("아직 측정되지 않았어요", html)
        self.assertIn("GenRank.com 도봉 페이지", html)

    def test_partial_region_has_both_candidates_and_empty_state(self):
        html = (self.out / "r" / "seoul-eunpyeong" / "index.html").read_text(encoding="utf-8")
        self.assertIn("육쯥 녹번점", html)
        self.assertIn("아직 측정되지 않았어요", html)

    def test_leaf_question_place_pages_exist_with_meta(self):
        for rel in ["r/seoul-mapo/services-beauty-hair/index.html",
                    "q/services-beauty-hair--seoul-mapo/index.html",
                    "p/seoul-mapo/준오헤어-마포공덕점-seoul-mapo/index.html",
                    "c/services-beauty-hair/index.html",
                    "r/index.html", "q/index.html", "about/index.html", "404.html"]:
            p = self.out / rel
            self.assertTrue(p.exists(), rel)
            h = p.read_text(encoding="utf-8")
            self.assertIn('rel="canonical"', h, rel)
            self.assertIn('property="og:image"', h, rel)
            self.assertIn("출처: GenRank.com", h, rel)

    def test_no_key_or_noindex(self):
        for p in self.out.rglob("*.html"):
            h = p.read_text(encoding="utf-8")
            self.assertNotIn("grk_", h)
            self.assertNotIn("noindex", h.lower())
        robots = (self.out / "robots.txt").read_text(encoding="utf-8")
        self.assertIn("Allow: /", robots)
        self.assertIn("Sitemap:", robots)

    def test_fetch_script_refuses_without_key(self):
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "fetch_snapshot.py")],
                           env={"PATH": "/usr/bin:/bin"}, capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 2)
        self.assertIn("GENRANK_API_KEY", r.stderr)


if __name__ == "__main__":
    unittest.main()
