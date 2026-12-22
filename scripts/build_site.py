#!/usr/bin/env python3
"""교복 마지막 날 — 졸업식 준비표 정적 사이트 빌더.

data/snapshot.json (실제 API 스냅샷; 없으면 data/demo_snapshot.json)을 읽어
site/ 아래에 정적 HTML·OG 그림·sitemap을 만든다.
화면 내용은 첫 HTML에 그대로 들어간다(검색엔진·AI 검색이 읽을 수 있게).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).resolve().parent.parent
KST = timezone(timedelta(hours=9))

# ---- 준비 단계 정의 (졸업식 날짜에서 거꾸로 계산) ---------------------------------
SLOTS = [
    {
        "id": "hair",
        "d_minus": 21,
        "order": {"student": 1, "parent": 5},
        "titles": {"student": "헤어 · 단장 예약", "parent": "아이 헤어 예약"},
        "leaf_keywords": ["미용실", "에스테틱", "네일"],
        "notes": {
            "student": "졸업식 아침은 헤어숍이 가장 붐빕니다. 3주 전에 시간을 잡아 두면 당일 아침에 줄 서지 않습니다. 상담할 때 교복·모자 여부와 원하는 머리 길이를 미리 말하세요.",
            "parent": "아이와 같은 시간에 미용실을 잡아 두면 졸업식 아침이 훨씬 수월합니다. 3주 전에 상담까지 마치면 당일에는 다듬기만 하면 됩니다.",
        },
    },
    {
        "id": "flowers",
        "d_minus": 10,
        "order": {"student": 2, "parent": 2},
        "titles": {"student": "꽃다발 주문 — 선생님·부모님께", "parent": "꽃다발 주문 — 아이에게"},
        "leaf_keywords": ["꽃집", "꽃"],
        "notes": {
            "student": "졸업식 꽃다발은 당일 아침에 주문이 몰립니다. 열흘 전에 꽃 종류와 크기, 포장 색을 정해 두면 당일에 줄 서지 않고 찾을 수 있습니다.",
            "parent": "졸업식에서 아이에게 건넬 꽃다발은 열흘 전 주문이 안전합니다. 꽃 종류(카네이션·튤립·장미)와 포장지 색을 미리 정해 두세요.",
        },
    },
    {
        "id": "photo",
        "d_minus": 7,
        "order": {"student": 3, "parent": 1},
        "titles": {"student": "졸업식 사진 남기기", "parent": "졸업식 사진 예약"},
        "leaf_keywords": ["사진"],
        "notes": {
            "student": "교복 입은 모습을 제대로 남길 수 있는 마지막 기회입니다. 일주일 전에 스튜디오를 정해 두면 당일 가족·친구와 찍을 시간을 아낄 수 있습니다.",
            "parent": "졸업식 당일 가족사진을 찍을 곳은 일주일 전에 예약해야 시간이 남습니다. 교복·학사모를 쓴 가족사진을 남겨 보세요.",
        },
    },
    {
        "id": "dinner",
        "d_minus": 10,
        "order": {"student": 4, "parent": 3},
        "titles": {"student": "가족 식사 예약", "parent": "가족 식사 예약"},
        "leaf_keywords": ["한식당", "맛집", "식당"],
        "notes": {
            "student": "졸업식이 끝나는 시간은 학교마다 비슷해 식당이 한꺼번에 붐빕니다. 열흘 전에 인원과 시간을 말하고 예약하세요. 부모님·조부모님이 오시면 한식당이 무난합니다.",
            "parent": "졸업식 뒤 가족 식사는 열흘 전에 인원과 시간을 정해 예약해야 합니다. 어르신이 함께라면 한식당·맛집 중 미리 자리를 잡아 두세요.",
        },
    },
    {
        "id": "friends",
        "d_minus": 5,
        "order": {"student": 5, "parent": 4},
        "titles": {"student": "친구들과 마지막 모임", "parent": "식사 뒤 차 한 잔"},
        "leaf_keywords": ["카페"],
        "notes": {
            "student": "졸업식 뒤 친구들과 헤어지기 전에 들를 카페를 미리 정해 두면 당일 시간을 아낍니다. 교복 입고 사진 남기기 좋은 곳을 골라 보세요.",
            "parent": "가족 식사 뒤 차 한 잔 마시며 이야기를 나눌 카페를 같이 정해 두세요.",
        },
    },
    {
        "id": "day",
        "d_minus": 0,
        "order": {"student": 6, "parent": 6},
        "titles": {"student": "교복 마지막 날", "parent": "교복 마지막 날"},
        "leaf_keywords": [],
        "notes": {
            "student": "교복을 마지막으로 입는 날입니다. 꽃다발과 카메라를 챙기고, 정한 곳과 시간을 한 번 더 확인하세요.",
            "parent": "아이가 교복을 마지막으로 입는 날입니다. 꽃다발·카메라·식사 시간을 한 번 더 확인하세요.",
        },
        "checklist": [
            {"id": "flowers", "label": "꽃다발 찾기 — 주문한 꽃집에 열쇠(찾을 시간)를 확인했나요?"},
            {"id": "battery", "label": "휴대폰·카메라 충전, 사진 찍을 사람과 함께 찍을 순서 정하기"},
            {"id": "uniform", "label": "교복·나비넥타이·학사모(학교에서 받는 경우) 챙기기"},
            {"id": "dinner-time", "label": "가족 식사 예약 시간·인원 다시 확인하기"},
            {"id": "thank-you", "label": "선생님·부모님께 전할 한마디 준비하기"},
        ],
    },
]

CHECKLIST = SLOTS[-1]["checklist"]

WEEKDAYS = ["월", "화", "수", "목", "금", "토", "일"]


def match_leaves(snapshot) -> dict[str, list[str]]:
    """슬롯별로 스냅샷에 있는 업종(leaf) key를 이름 키워드로 찾는다."""
    leaves = snapshot["leaves"]
    used: set[str] = set()
    out: dict[str, list[str]] = {}
    for slot in SLOTS:
        keys = []
        for kw in slot["leaf_keywords"]:
            for lf in leaves:
                nm = lf["name_ko"]
                if kw in nm and lf["key"] not in keys and lf["key"] not in used:
                    keys.append(lf["key"])
                    used.add(lf["key"])
                    break
        out[slot["id"]] = keys
    return out


def short_hash(s: str, n: int = 10) -> str:
    return hashlib.sha1(s.encode("utf-8")).hexdigest()[:n]


def fmt_long(d: date) -> str:
    return f"{d.year}년 {d.month}월 {d.day}일 ({WEEKDAYS[d.weekday()]})"


def fmt_dot(d: date) -> str:
    return f"{d.month}.{d.day} ({WEEKDAYS[d.weekday()]})"


def parse_ymd(s: str) -> date | None:
    try:
        return datetime.strptime(s[:10], "%Y-%m-%d").date()
    except Exception:
        return None


def dday_text(today: date, target: date) -> str:
    n = (target - today).days
    if n > 0:
        return f"D-{n}"
    if n == 0:
        return "D-DAY"
    return f"D+{-n}"


def dday_head_text(today: date, target: date) -> str:
    n = (target - today).days
    if n > 0:
        return f"졸업식까지 D-{n}"
    if n == 0:
        return "오늘이 졸업식입니다"
    return f"졸업식이 {-n}일 지났어요"


class Site:
    def __init__(self, snapshot: dict, out: Path, base: str, origin: str, gen_og: bool, og_limit: int | None = None):
        self.snap = snapshot
        self.meta = snapshot["meta"]
        self.out = out
        self.base = base.rstrip("/") if base and base != "/" else ""
        self.origin = origin.rstrip("/")
        self.gen_og = gen_og
        self.og_limit = og_limit
        self.og_requests: list[tuple[str, str, str, str, str]] = []
        self.og_seen: set[str] = set()
        self.place_seen: set[tuple[str, str]] = set()
        self.sitemap: list[tuple[str, str, str]] = []
        self.leaves = {lf["key"]: lf for lf in snapshot["leaves"]}
        self.slot_leaves = match_leaves(snapshot)
        self.models = self.meta.get("models", [])
        self.model_names = ", ".join(m["name"] for m in self.models)
        self.grad = parse_ymd(self.meta.get("default_graduation_date", "2027-02-05")) or date(2027, 2, 5)
        built = parse_ymd(self.meta.get("built_at", "")) or date.today()
        self.today = built
        env = Environment(
            loader=FileSystemLoader(str(ROOT / "templates")),
            autoescape=select_autoescape(["html", "xml"]),
            trim_blocks=True,
            lstrip_blocks=True,
        )
        env.globals.update(base=self.base, meta=self.meta)
        self.env = env

    # ---- URL helpers --------------------------------------------------------
    def region_href(self, slug: str) -> str:
        return f"{self.base}/r/{slug}/"

    def leaf_region_href(self, slug: str, leaf_key: str) -> str:
        return f"{self.base}/r/{slug}/{leaf_key}/"

    def category_href(self, leaf_key: str) -> str:
        return f"{self.base}/c/{leaf_key}/"

    def question_href(self, qslug: str) -> str:
        return f"{self.base}/q/{quote(qslug, safe='')}/"

    def place_href(self, region_slug: str, entity_slug: str) -> str:
        return f"{self.base}/p/{region_slug}/{quote(entity_slug, safe='')}/"

    def abs_url(self, href: str) -> str:
        return self.origin + href

    def cfg_json(self) -> str:
        cfg = {
            "base": self.base,
            "weekStart": self.meta["week_start"],
            "weekEnd": self.meta["week_end"],
            "weekNumber": self.meta.get("week_number", ""),
            "methodology": self.meta.get("methodology_version", ""),
            "demo": bool(self.meta.get("demo")),
            "defaultDate": self.meta.get("default_graduation_date", "2027-02-05"),
        }
        return json.dumps(cfg, ensure_ascii=False)

    # ---- OG -----------------------------------------------------------------
    def add_og(self, token: str, kicker: str, title: str, sub: str, stamp: str = "졸업") -> str:
        if token not in self.og_seen:
            self.og_seen.add(token)
            self.og_requests.append((token, kicker, title, sub, stamp))
        return f"{self.base}/og/{token}.png"

    # ---- render -------------------------------------------------------------
    def write(self, rel_path: str, html: str):
        p = self.out / rel_path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(html, encoding="utf-8")

    def page(self, template: str, page: dict, **ctx) -> str:
        tpl = self.env.get_template(template)
        full = dict(
            page=page,
            cfg_json=self.cfg_json(),
            base=self.base,
            meta=self.meta,
            model_names=self.model_names,
            models=self.models,
            models_count=len(self.models) or 6,
            window_label=("4주" if self.meta.get("mentions_window", "4w") == "4w" else "이번 주"),
        )
        full.update(ctx)
        return tpl.render(**full)

    def add_sitemap(self, href: str, lastmod: str, priority: str = "0.6"):
        self.sitemap.append((self.abs_url(href), lastmod, priority))

    # ---- entity view --------------------------------------------------------
    def entity_view(self, region_slug: str, leaf_key: str, e: dict) -> dict:
        bm = []
        for m in e.get("by_model", []):
            bm.append({
                "name": m.get("name", m.get("model_id", "")),
                "named": bool(m.get("named")),
                "mentions": m.get("mentions", 0),
                "trials": m.get("trials", 0),
                "mentions_4w": m.get("mentions_4w"),
            })
        return {
            "id": e.get("id", ""),
            "slug": e.get("slug", ""),
            "name": e.get("name", ""),
            "score": e.get("score"),
            "named_count": e.get("named_count", 0),
            "models_total": e.get("models_total", len(self.models) or 6),
            "mentions_4w": e.get("mentions_4w", 0),
            "trials_4w": e.get("trials_4w", 0),
            "mean_rank_4w": e.get("mean_rank_4w"),
            "by_model": bm,
            "citations": e.get("citations", []),
            "genrank_url": e.get("genrank_url") or f"https://www.genrank.com/ko-kr/e/{quote(e.get('slug',''), safe='')}",
            "href": self.place_href(region_slug, e.get("slug", "")),
        }

    # =====================================================================
    def build(self):
        out = self.out
        if out.exists():
            # og/는 이어 그리기(이미 그린 og 그림은 다시 그리지 않음) 위해 남기고 나머지만 지운다
            for child in list(out.iterdir()):
                if child.name == "og":
                    continue
                if child.is_dir():
                    shutil.rmtree(child)
                else:
                    child.unlink()
        (out / "assets").mkdir(parents=True, exist_ok=True)
        (out / "data").mkdir(parents=True, exist_ok=True)
        (out / "og").mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / "assets" / "style.css", out / "assets" / "style.css")
        shutil.copy(ROOT / "assets" / "app.js", out / "assets" / "app.js")
        (out / ".nojekyll").write_text("", encoding="utf-8")

        self.build_home()
        self.build_regions()
        for r in self.snap["regions"]:
            self.build_region(r)
        self.build_categories()
        self.build_questions_index()
        self.build_about_404()

        # data files
        (out / "data" / "snapshot.json").write_text(json.dumps(self.snap, ensure_ascii=False), encoding="utf-8")
        meta_out = dict(self.meta)
        meta_out["pages"] = len(self.sitemap)
        meta_out["base"] = self.base
        (out / "data" / "meta.json").write_text(json.dumps(meta_out, ensure_ascii=False, indent=1), encoding="utf-8")

        # robots & sitemap
        robots = (
            "User-agent: *\nAllow: /\n\n"
            f"Sitemap: {self.origin}{self.base}/sitemap.xml\n"
        )
        (out / "robots.txt").write_text(robots, encoding="utf-8")
        lines = ['<?xml version="1.0" encoding="UTF-8"?>',
                 '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
        for loc, lastmod, prio in self.sitemap:
            lines.append(f"  <url><loc>{loc.replace('&', '&amp;')}</loc><lastmod>{lastmod}</lastmod><priority>{prio}</priority></url>")
        lines.append("</urlset>")
        (out / "sitemap.xml").write_text("\n".join(lines) + "\n", encoding="utf-8")

        # OG images — --og-limit 은 이번 실행에서 새로 그릴 그림 수 상한(이미 그린 파일은 건너뜜)
        if self.gen_og:
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            import gen_og
            reqs = self.og_requests
            made = 0
            for (token, kicker, title, sub, stamp) in reqs:
                target = out / "og" / f"{token}.png"
                if target.exists():
                    continue
                if self.og_limit is not None and made >= self.og_limit:
                    break
                gen_og.render(token, kicker, title, sub, stamp, out / "og")
                made += 1
                if made % 200 == 0:
                    print(f"  og {made}/{len(reqs)}", flush=True)
            print(f"  og rendered {made} new (total queued {len(reqs)})", flush=True)
        print(f"built {len(self.sitemap)} pages · og {len(self.og_requests)} queued · demo={bool(self.meta.get('demo'))}")

    # ---- home ---------------------------------------------------------------
    def build_home(self):
        regs = []
        for r in self.snap["regions"]:
            regs.append({
                "slug": r["slug"],
                "name_ko": r["name_ko"],
                "href": self.region_href(r["slug"]),
                "measured": len(r.get("questions", {})),
                "sido": r.get("sido", "기타"),
            })
        # sido order by first appearance in snapshot
        order = []
        groups: dict[str, list] = {}
        for r in regs:
            s = r["sido"]
            if s not in groups:
                groups[s] = []
                order.append(s)
            groups[s].append(r)
        region_groups = [(s, groups[s]) for s in order]

        # sample: first region with entities in the first slot
        sample = None
        for r in self.snap["regions"]:
            for lk in self.slot_leaves["hair"]:
                q = r.get("questions", {}).get(lk)
                if q and q.get("entities"):
                    lf = self.leaves.get(lk, {})
                    ents = [self.entity_view(r["slug"], lk, e) for e in q["entities"][:3]]
                    sample = {
                        "slug": r["slug"], "name_ko": r["name_ko"], "full_name": r.get("full_name", ""),
                        "href": self.region_href(r["slug"]),
                        "first_step": {
                            "title": SLOTS[0]["titles"]["student"],
                            "when": f"{dday_text(self.today, self.grad - timedelta(days=21))} · {fmt_dot(self.grad - timedelta(days=21))}",
                            "candidates": ents,
                        },
                    }
                    break
            if sample:
                break
        thin = next((r["name_ko"] for r in self.snap["regions"] if len(r.get("questions", {})) <= 3), "")
        og_home = self.add_og("home", f"{self.meta['week_start']} 측정 · 전국 {len(regs)}개 동네",
                              "교복 마지막 날", "졸업식 D-day 준비표 — AI 6곳이 이번 주 답변에 이름을 올린 동네 곳으로 헤어·꽃다발·사진관·식사를 준비합니다.", "졸업")
        jsonld = json.dumps({
            "@context": "https://schema.org", "@type": "WebSite", "name": "교복 마지막 날 — 졸업식 준비표",
            "url": self.abs_url(f"{self.base}/"), "inLanguage": "ko",
            "description": "GenRank.com 지역 데이터로 졸업식 D-day 준비표를 만드는 정적 웹 서비스",
        }, ensure_ascii=False)
        page = {
            "title": "교복 마지막 날 — 졸업식 준비표 (동네·날짜만 넣으면 D-day 준비표)",
            "desc": "졸업식 날짜와 동네를 넣으면 AI 6곳이 이번 주 답변에서 실제로 이름을 부른 동네의 미용실·꽃집·사진관·식당으로 헤어·꽃다발·사진·식사까지 D-day 준비표를 짜 드립니다. GenRank.com 지역 데이터, 출처: GenRank.com.",
            "canonical": self.abs_url(f"{self.base}/"),
            "og_image": self.abs_url(og_home),
            "jsonld": jsonld,
            "genrank_link": "https://www.genrank.com/ko-kr/r",
        }
        html = self.page("index.html", page,
                         region_groups=region_groups, region_count=len(regs),
                         default_date=self.grad.isoformat(), default_date_long=fmt_long(self.grad),
                         default_dday_text=dday_head_text(self.today, self.grad),
                         today_long=fmt_long(self.today), sample=sample, thin_example=thin or "업종이 적은 동네")
        self.write("index.html", html)
        self.add_sitemap(f"{self.base}/", self.today.isoformat(), "1.0")

    # ---- regions list -------------------------------------------------------
    def build_regions(self):
        regs = []
        for r in self.snap["regions"]:
            regs.append({
                "slug": r["slug"], "name_ko": r["name_ko"], "href": self.region_href(r["slug"]),
                "measured": len(r.get("questions", {})), "sido": r.get("sido", "기타"),
            })
        order, groups = [], {}
        for r in regs:
            if r["sido"] not in groups:
                groups[r["sido"]] = []
                order.append(r["sido"])
            groups[r["sido"]].append(r)
        region_groups = [(s, groups[s]) for s in order]
        og = self.add_og("regions", f"{self.meta['week_start']} 측정 · 전국 {len(regs)}곳", "동네별 졸업식 준비표",
                         "동네 이름을 고르면 이번 주 AI 6곳 답변에 이름이 나온 동네 곳으로 졸업식 준비표를 만듭니다.", "동네")
        page = {
            "title": "동네별 졸업식 준비표 — 전국 동네 목록 | 교복 마지막 날",
            "desc": f"전국 {len(regs)}개 동네의 졸업식 준비표. 동네별로 이번 주 AI 6곳 지역 질문 답변에 이름이 나온 미용실·꽃집·사진관·식당 후보를 봅니다. 측정 주 {self.meta['week_start']}, 출처: GenRank.com.",
            "canonical": self.abs_url(f"{self.base}/r/"), "og_image": self.abs_url(og),
            "genrank_link": "https://www.genrank.com/ko-kr/r",
        }
        self.write("r/index.html", self.page("regions.html", page, region_groups=region_groups, region_count=len(regs)))
        self.add_sitemap(f"{self.base}/r/", self.today.isoformat(), "0.9")

    # ---- region page + leaf/question/place pages -----------------------------
    def build_region(self, r: dict):
        slug = r["slug"]
        name = r["name_ko"]
        qs = r.get("questions", {})
        measured_leaves = []
        slot_order = {s["id"]: i for i, s in enumerate(SLOTS)}
        leaf_to_slot = {}
        for s in SLOTS:
            for k in self.slot_leaves[s["id"]]:
                leaf_to_slot[k] = slot_order[s["id"]]
        for k, q in sorted(qs.items(), key=lambda kv: (leaf_to_slot.get(kv[0], 99), self.leaves.get(kv[0], {}).get("name_ko", kv[0]))):
            lf = self.leaves.get(k, {"name_ko": k, "key": k})
            measured_leaves.append({
                "key": k, "name_ko": lf["name_ko"], "href": self.leaf_region_href(slug, k),
                "count": len(q.get("entities", [])),
            })

        slots_present = []
        for slot in SLOTS:
            dm = slot["d_minus"]
            d = self.grad - timedelta(days=dm)
            groups = []
            for lk in self.slot_leaves[slot["id"]]:
                q = qs.get(lk)
                if not q or not q.get("entities"):
                    continue
                lf = self.leaves.get(lk, {"name_ko": lk, "key": lk})
                ents = [self.entity_view(slug, lk, e) for e in q["entities"][:3]]
                groups.append({
                    "leaf": {
                        "key": lk, "name_ko": lf["name_ko"], "href": self.leaf_region_href(slug, lk),
                        "count": len(q.get("entities", [])),
                        "question_href": self.question_href(q["slug"]),
                        "genrank_question_url": q.get("genrank_url", ""),
                        "question_text": q.get("text", ""),
                    },
                    "entities": ents,
                })
            leaf_names_all = [self.leaves.get(k, {}).get("name_ko", "") for s2 in SLOTS if s2["id"] == slot["id"] for k in self.slot_leaves[slot["id"]]]
            slots_present.append({
                "id": slot["id"], "d_minus": dm,
                "order": slot["order"],
                "titles": slot["titles"],
                "notes": slot["notes"],
                "is_day": slot["id"] == "day",
                "checklist": CHECKLIST if slot["id"] == "day" else [],
                "dday_text": dday_text(self.today, d),
                "date_text": fmt_dot(d) + (" 졸업식" if dm == 0 else ""),
                "groups": groups,
                "leaves_text": "·".join(x for x in leaf_names_all if x) or "이",
            })

        plan_json = json.dumps({"region": {"slug": slug, "name_ko": name}, "week": self.meta["week_start"]}, ensure_ascii=False).replace("</", "<\\/")
        og = self.add_og("r-" + slug, f"{r.get('full_name', name)} · 측정 주 {self.meta['week_start']}",
                         f"{name} 졸업식 준비표",
                         "헤어·꽃다발·사진관·가족 식사까지 — AI 6곳이 이번 주 답변에 이름을 올린 동네 곳으로 졸업식 날짜에 맞춰 준비합니다.", "졸업")
        page = {
            "title": f"{name} 졸업식 준비표 — 미용실·꽃집·사진관·식당 AI 추천 후보 | 교복 마지막 날",
            "desc": f"{r.get('full_name', name)} 졸업식 D-day 준비표. {self.meta['week_start']} 주 AI 6곳 지역 질문 답변에 이름이 나온 {name}의 미용실·꽃집·사진관·한식당·맛집·카페 후보와 예약 시기, .ics 캘린더·이미지 저장. 출처: GenRank.com.",
            "canonical": self.abs_url(self.region_href(slug)),
            "og_image": self.abs_url(og),
            "genrank_link": r.get("genrank_url", "https://www.genrank.com/ko-kr/r/" + slug),
            "jsonld": json.dumps({
                "@context": "https://schema.org", "@type": "WebPage", "name": f"{name} 졸업식 준비표",
                "url": self.abs_url(self.region_href(slug)), "inLanguage": "ko",
                "isBasedOn": r.get("genrank_url", "https://www.genrank.com/ko-kr/r/" + slug),
                "dateModified": self.meta.get("built_at", ""),
            }, ensure_ascii=False),
        }
        html = self.page("region.html", page,
                         region={**r, "href": self.region_href(slug), "measured_leaves": measured_leaves,
                                 "genrank_url": r.get("genrank_url", "https://www.genrank.com/ko-kr/r/" + slug)},
                         slots_present=slots_present,
                         default_date=self.grad.isoformat(), default_date_long=fmt_long(self.grad),
                         default_dday_text=dday_head_text(self.today, self.grad),
                         plan_json=plan_json,
                         district_label=r.get("full_name", name))
        self.write(f"r/{slug}/index.html", html)
        self.add_sitemap(self.region_href(slug), self.today.isoformat(), "0.9")

        # leaf×region, question, place pages
        for lk, q in qs.items():
            self.build_leaf_region(r, lk, q)

    def build_leaf_region(self, r: dict, lk: str, q: dict):
        slug, name = r["slug"], r["name_ko"]
        lf = self.leaves.get(lk, {"key": lk, "name_ko": lk, "genrank_url": f"https://www.genrank.com/ko-kr/c/{lk}"})
        ents_raw = q.get("entities", [])
        ents = [self.entity_view(slug, lk, e) for e in ents_raw]
        qslug = q["slug"]
        measure = self.meta["week_start"]

        # --- leaf×region page
        og = self.add_og(f"v-{slug}-{lk}", f"{r.get('full_name', name)} · {lf['name_ko']} · 측정 주 {measure}",
                         f"{name} {lf['name_ko']} AI 추천 후보",
                         f"“{q.get('text','')}” — AI {len(self.models) or 6}곳 답변에 이름이 나온 {name} {lf['name_ko']} {len(ents)}곳. 이름이 나온 순서이며 품질 순위는 아닙니다.", "후보")
        page = {
            "title": f"{name} {lf['name_ko']} AI 추천 후보 {len(ents)}곳 — 측정 주 {measure} | 교복 마지막 날",
            "desc": f"{r.get('full_name', name)} {lf['name_ko']} 질문 “{q.get('text','')}”에 대한 {measure} 주 AI {len(self.models) or 6}곳 답변에서 이름이 나온 {len(ents)}곳. AI별 차이·4주 언급·인용 출처·GenRank.com 링크. 출처: GenRank.com.",
            "canonical": self.abs_url(self.leaf_region_href(slug, lk)),
            "og_image": self.abs_url(og),
            "genrank_link": f"https://www.genrank.com/ko-kr/c/{lk}/r/{slug}",
            "jsonld": json.dumps({
                "@context": "https://schema.org", "@type": "ItemList", "name": f"{name} {lf['name_ko']} AI 추천 후보",
                "numberOfItems": len(ents), "itemListElement": [
                    {"@type": "ListItem", "position": i + 1, "name": e["name"], "url": self.abs_url(e["href"])} for i, e in enumerate(ents[:10])
                ],
            }, ensure_ascii=False),
        }
        region_view = {**r, "href": self.region_href(slug), "measured_leaves": self._measured_leaves(r),
                       "genrank_url": r.get("genrank_url", "")}
        leaf_view = {"key": lk, "name_ko": lf["name_ko"], "href": self.category_href(lk),
                     "genrank_url": lf.get("genrank_url", f"https://www.genrank.com/ko-kr/c/{lk}"),
                     "region_genrank_url": f"https://www.genrank.com/ko-kr/c/{lk}/r/{slug}"}
        question_view = {"slug": qslug, "text": q.get("text", ""), "href": self.question_href(qslug),
                         "genrank_url": q.get("genrank_url", f"https://www.genrank.com/ko-kr/q/{qslug}"),
                         "provisional": bool(q.get("provisional", False))}
        html = self.page("leaf.html", page, region=region_view, leaf=leaf_view, question=question_view, entities=ents)
        self.write(f"r/{slug}/{lk}/index.html", html)
        self.add_sitemap(self.leaf_region_href(slug, lk), self.today.isoformat(), "0.8")

        # --- question page
        ogq = self.add_og(f"q-{slug}-{lk}", f"{r.get('full_name', name)} · 질문 · 측정 주 {measure}",
                          f"“{q.get('text','')}”",
                          f"측정 주 {measure} AI {len(self.models) or 6}곳 답변에 이름이 나온 {name} {lf['name_ko']} {len(ents)}곳.", "질문")
        pageq = {
            "title": f"“{q.get('text','')}” — AI 답변에 이름이 나온 {name} {lf['name_ko']} {len(ents)}곳 | 교복 마지막 날",
            "desc": f"{r.get('full_name', name)} {lf['name_ko']} 질문 “{q.get('text','')}”의 {measure} 주 AI 답변 결과. AI별 이름 언급, 4주 언급 횟수, GenRank.com 질문 페이지 링크. 출처: GenRank.com.",
            "canonical": self.abs_url(self.question_href(qslug)),
            "og_image": self.abs_url(ogq),
            "genrank_link": question_view["genrank_url"],
        }
        htmlq = self.page("question.html", pageq, region=region_view, leaf=leaf_view, leaf_region={"href": self.leaf_region_href(slug, lk)},
                          question=question_view, entities=ents)
        self.write(f"q/{qslug}/index.html", htmlq)
        self.add_sitemap(self.question_href(qslug), self.today.isoformat(), "0.7")

        # --- place pages
        for e in ents:
            self.build_place(r, lk, q, e)

    def _measured_leaves(self, r: dict) -> list[dict]:
        qs = r.get("questions", {})
        out = []
        for lk in qs:
            lf = self.leaves.get(lk, {"name_ko": lk, "key": lk})
            out.append({"key": lk, "name_ko": lf["name_ko"], "href": self.leaf_region_href(r["slug"], lk),
                        "count": len(qs[lk].get("entities", []))})
        return out

    def build_place(self, r: dict, lk: str, q: dict, e: dict):
        slug, name = r["slug"], r["name_ko"]
        # 같은 가게가 그 동네의 두 업종(예: 한식당·식당)에 함께 나오면 가게 페이지 주소가 같다 → 처음 한 번만 만든다
        if (slug, e["slug"]) in self.place_seen:
            return
        self.place_seen.add((slug, e["slug"]))
        lf = self.leaves.get(lk, {"key": lk, "name_ko": lk, "genrank_url": f"https://www.genrank.com/ko-kr/c/{lk}"})
        qslug = q["slug"]
        measure = self.meta["week_start"]
        token = f"p-{slug}-{lk}-{short_hash(e['slug'])}"
        og = self.add_og(token, f"{name} {lf['name_ko']} · 측정 주 {measure}",
                         e["name"], f"AI {e['models_total']}곳 중 {e['named_count']}곳이 이번 주 답변에 이름을 냄 · 4주 {e['mentions_4w']}회 언급 · “{q.get('text','')}”", "가게")
        page = {
            "title": f"{e['name']} — {name} {lf['name_ko']} AI 추천 후보 ({measure} 주) | 교복 마지막 날",
            "desc": f"{r.get('full_name', name)} {lf['name_ko']} 질문 “{q.get('text','')}”에 대한 {measure} 주 AI 답변에서 AI {e['models_total']}곳 중 {e['named_count']}곳이 이름을 낸 {e['name']}. 4주 {e['mentions_4w']}회 언급, 함께 인용된 출처. 출처: GenRank.com.",
            "canonical": self.abs_url(e["href"]), "og_image": self.abs_url(og),
            "genrank_link": e["genrank_url"],
            "jsonld": json.dumps({
                "@context": "https://schema.org", "@type": "LocalBusiness", "name": e["name"],
                "url": self.abs_url(e["href"]), "areaServed": r.get("full_name", name),
                "isBasedOn": e["genrank_url"],
            }, ensure_ascii=False),
        }
        slots_for = []
        for s in SLOTS:
            if lk in self.slot_leaves[s["id"]]:
                dd = self.grad - timedelta(days=s["d_minus"])
                slots_for.append({"id": s["id"], "title": s["titles"]["student"],
                                  "dday": "D-DAY" if s["d_minus"] == 0 else f"D-{s['d_minus']}",
                                  "date": fmt_dot(dd)})
        region_view = {**r, "href": self.region_href(slug), "measured_leaves": self._measured_leaves(r),
                       "genrank_url": r.get("genrank_url", "")}
        leaf_view = {"key": lk, "name_ko": lf["name_ko"], "href": self.category_href(lk),
                     "genrank_url": lf.get("genrank_url", f"https://www.genrank.com/ko-kr/c/{lk}")}
        question_view = {"slug": qslug, "text": q.get("text", ""), "href": self.question_href(qslug),
                         "genrank_url": q.get("genrank_url", f"https://www.genrank.com/ko-kr/q/{qslug}"),
                         "provisional": bool(q.get("provisional", False))}
        entity = dict(e)
        entity["slots"] = slots_for
        html = self.page("place.html", page, region=region_view, leaf=leaf_view,
                         leaf_region={"href": self.leaf_region_href(slug, lk)},
                         question=question_view, entity=entity)
        self.write(f"p/{slug}/{e['slug']}/index.html", html)
        self.add_sitemap(e["href"], self.today.isoformat(), "0.5")

    # ---- categories ---------------------------------------------------------
    def build_categories(self):
        for lf in self.snap["leaves"]:
            lk = lf["key"]
            measured = []
            for r in self.snap["regions"]:
                if lk in r.get("questions", {}):
                    measured.append({"name_ko": r["name_ko"], "href": self.leaf_region_href(r["slug"], lk),
                                     "count": len(r["questions"][lk].get("entities", []))})
            token = "c-" + lk
            og = self.add_og(token, f"업종 안내 · 측정 주 {self.meta['week_start']}",
                             f"{lf['name_ko']} — 졸업식 준비표 업종",
                             f"전국 {len(self.snap['regions'])}곳 중 {len(measured)}개 동네에서 측정. AI 답변에 이름이 나온 동네 곳을 봅니다.", "업종")
            page = {
                "title": f"{lf['name_ko']} — 졸업식 준비표 업종 안내 | 교복 마지막 날",
                "desc": f"졸업식 준비표의 {lf['name_ko']} 칸. GenRank.com이 전국 {len(self.snap['regions'])}곳 중 {len(measured)}개 동네에서 “○○ {lf['name_ko']} 추천해 줘”를 물어 답변에 이름이 나온 곳. 측정 주 {self.meta['week_start']}, 출처: GenRank.com.",
                "canonical": self.abs_url(self.category_href(lk)), "og_image": self.abs_url(og),
                "genrank_link": lf.get("genrank_url", f"https://www.genrank.com/ko-kr/c/{lk}"),
            }
            leaf_view = {"key": lk, "name_ko": lf["name_ko"], "href": self.category_href(lk),
                         "genrank_url": lf.get("genrank_url", f"https://www.genrank.com/ko-kr/c/{lk}")}
            html = self.page("category.html", page, leaf=leaf_view, measured_regions=measured,
                             measured_count=len(measured), region_total=len(self.snap["regions"]))
            self.write(f"c/{lk}/index.html", html)
            self.add_sitemap(self.category_href(lk), self.today.isoformat(), "0.7")

    def build_questions_index(self):
        groups = []
        count = 0
        for r in self.snap["regions"]:
            qs = r.get("questions", {})
            if not qs:
                continue
            items = [{"href": self.question_href(q["slug"]), "text": q.get("text", ""), "count": len(q.get("entities", []))}
                     for k, q in qs.items()]
            groups.append({"region_name": r["name_ko"], "full_name": r.get("full_name", ""), "questions": items})
            count += len(items)
        og = self.add_og("questions", f"질문별 페이지 · 측정 주 {self.meta['week_start']}", "같은 동네 질문들",
                         f"GenRank.com이 AI 서비스 {len(self.models) or 6}곳에 실제로 물은 지역 질문 {count}개와 답변에 이름이 나온 동네 곳.", "질문")
        page = {
            "title": f"동네 질문 목록 {count}개 — AI가 실제로 답한 동네 질문과 가게 | 교복 마지막 날",
            "desc": f"GenRank.com 지역 질문 {count}개. “마포 미용실 추천해 줘” 같은 질문별로 {self.meta['week_start']} 주 AI 답변에 이름이 나온 동네 곳을 봅니다. 출처: GenRank.com.",
            "canonical": self.abs_url(f"{self.base}/q/"), "og_image": self.abs_url(og),
            "genrank_link": "https://www.genrank.com/ko-kr/r",
        }
        self.write("q/index.html", self.page("questions.html", page, groups=groups, question_count=count))
        self.add_sitemap(f"{self.base}/q/", self.today.isoformat(), "0.6")

    # ---- about, 404 ----------------------------------------------------------
    def build_about_404(self):
        og = self.add_og("about", "만든 이야기 · 읽을거리", "졸업식 준비표를 만든 이유",
                         "2027년 2월 고교 졸업을 앞둔 사람이, 동네와 날짜만으로 졸업식 준비 순서를 정리하는 서비스를 만들었습니다.", "이야기")
        page = {
            "title": "만든 이야기 — 졸업식 준비표를 만든 이유와 데이터 읽는 법 | 교복 마지막 날",
            "desc": "교복 마지막 날(졸업식 준비표)을 만든 이유, GenRank.com API v2 지역 지수를 쓰는 방법, 숫자의 한계, 개인정보(localStorage만), AI 도구 사용 내역, 출처 표기를 밝힙니다.",
            "canonical": self.abs_url(f"{self.base}/about/"), "og_image": self.abs_url(og),
            "genrank_link": "https://www.genrank.com/ko-kr/contest",
        }
        self.write("about/index.html", self.page("about.html", page))
        self.add_sitemap(f"{self.base}/about/", self.today.isoformat(), "0.4")

        page404 = {
            "title": "404 — 이 주소에는 준비표가 없어요 | 교복 마지막 날",
            "desc": "찾는 페이지가 없습니다. 동네 목록에서 졸업식 준비표를 다시 찾아보세요.",
            "canonical": self.abs_url(f"{self.base}/404.html"), "og_image": self.abs_url(og),
        }
        self.write("404.html", self.page("404.html", page404))


def load_snapshot(path_arg: str | None) -> tuple[dict, Path]:
    if path_arg:
        p = Path(path_arg)
        if not p.is_absolute():
            p = ROOT / p
        return json.loads(p.read_text(encoding="utf-8")), p
    real = ROOT / "data" / "snapshot.json"
    if real.exists():
        return json.loads(real.read_text(encoding="utf-8")), real
    demo = ROOT / "data" / "demo_snapshot.json"
    return json.loads(demo.read_text(encoding="utf-8")), demo


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", default=None, help="data/snapshot.json 경로 (기본: 있으면 실제, 없으면 데모)")
    ap.add_argument("--out", default=str(ROOT / "site"))
    ap.add_argument("--base", default=os.environ.get("BASE_PATH", ""), help="사이트 하위 경로 (예: /last-uniform)")
    ap.add_argument("--origin", default=os.environ.get("SITE_ORIGIN", "https://last-uniform.example"), help="사이트 절대 주소(끝 / 없이)")
    ap.add_argument("--no-og", action="store_true")
    ap.add_argument("--og-limit", type=int, default=None)
    args = ap.parse_args()

    snap, src = load_snapshot(args.snapshot)
    print(f"snapshot: {src} ({'demo' if snap['meta'].get('demo') else 'real'}) · week {snap['meta']['week_start']} · regions {len(snap['regions'])}")
    site = Site(snap, Path(args.out), args.base, args.origin, gen_og=not args.no_og, og_limit=args.og_limit)
    site.build()


if __name__ == "__main__":
    main()
