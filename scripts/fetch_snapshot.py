#!/usr/bin/env python3
"""GenRank.com API v2로 실제 스냅샷(data/snapshot.json)을 만든다.

- API 키: 환경변수 GENRANK_API_KEY (절대 저장소·화면에 쓰지 않는다)
- 한도: 대회 개발 트랙 키 기준 30/분 · 1,000/일 · 10,000/월. 이 스크립트는 분당 28건 이하로 요청한다.
- 중간에 끊겨도 이어서 받는다: data/raw/ 에 응답을 저장하고, 이미 받은 것은 건너뛴다.
  --max-calls 로 한 번에 받을 건수를 제한할 수 있다(셸 호출 시간 제한 대응). 다 받으면 스냅샷을 만든다.
- 429/503: Retry-After(또는 retry_after_seconds)만큼 기다렸다 다시 요청. 401/403은 즉시 멈춘다.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote, urlparse

import requests

ROOT = Path(__file__).resolve().parent.parent
KST = timezone(timedelta(hours=9))
API = "https://www.genrank.com/api/v2"
LANG = "ko"
DEFAULT_GRAD = "2027-02-05"
# (slot, 별칭, 이름 대안들) — 왼쪽부터 시도해 지역 leaves에 실제로 있는 첫 업종을 고른다
# 실제 API v2(2026-12-21) categories: 미용실 / 에스테틱 및 피부관리샵 / 네일샵 / 꽃집 /
# 사진 스튜디오(services-events-photography) / 한식당(places-dining-korean) / 식당(places-dining, 질문은 "○○ 맛집 추천해 줘") / 카페 및 베이커리
TARGET_LEAVES = [
    ("hair", "미용실", ["미용실"]),
    ("hair", "에스테틱", ["에스테틱", "피부관리"]),
    ("hair", "네일", ["네일숍", "네일"]),
    ("flowers", "꽃집", ["꽃집"]),
    ("photo", "사진", ["사진 스튜디오", "사진관", "사진"]),
    ("dinner", "한식당", ["한식당"]),
    ("dinner", "맛집", ["맛집", "식당"]),
    ("friends", "카페", ["카페 및 베이커리", "카페"]),
]
MAX_ENTITIES = 8
PACE_SECONDS = 2.15  # 28/min — 한도 30/min 보다 여유
_session = requests.Session()
_session.headers.update({"Accept": "application/json", "User-Agent": "last-uniform/1.0 (GenRank contest dev track)"})


class ApiError(RuntimeError):
    pass


def now_kst() -> datetime:
    return datetime.now(KST)


def safe_name(s: str) -> str:
    out = []
    for ch in s:
        if ch.isalnum() or ch in "._-":
            out.append(ch)
        else:
            out.append("_")
    return "".join(out)[:120] or "x"


class Client:
    def __init__(self, key: str, raw_dir: Path, pace: float, max_calls: int | None, api_base: str = API):
        self.key = key
        self.raw_dir = raw_dir
        self.pace = pace
        self.max_calls = max_calls
        self.api_base = api_base.rstrip("/")
        self.calls = 0
        self.last = 0.0
        self.headers = {"Authorization": f"Bearer {key}"}

    def _sleep_pace(self):
        dt = time.monotonic() - self.last
        if dt < self.pace:
            time.sleep(self.pace - dt)

    def get(self, path: str, params: dict | None = None, cache_rel: str | None = None, allow_404: bool = False):
        """GET with raw cache. cache_rel 이 있으면 data/raw 아래에 저장하고 재사용."""
        cache_file = (self.raw_dir / cache_rel) if cache_rel else None
        if cache_file and cache_file.exists():
            return json.loads(cache_file.read_text(encoding="utf-8"))
        if self.max_calls is not None and self.calls >= self.max_calls:
            raise StopIteration()
        url = f"{self.api_base}{path}"
        attempt = 0
        while True:
            self._sleep_pace()
            self.calls += 1
            self.last = time.monotonic()
            r = _session.get(url, params=params, headers=self.headers, timeout=40)
            if r.status_code == 200:
                data = r.json()
                if cache_file:
                    cache_file.parent.mkdir(parents=True, exist_ok=True)
                    cache_file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
                return data
            if r.status_code == 304:
                if cache_file and cache_file.exists():
                    return json.loads(cache_file.read_text(encoding="utf-8"))
                return None
            if r.status_code in (400, 404):
                if allow_404:
                    return {"__error__": r.status_code, "body": r.text[:300]}
                raise ApiError(f"{r.status_code} {path} {params}: {r.text[:300]}")
            if r.status_code in (401, 403):
                raise ApiError(f"{r.status_code} {path}: 키가 거부되었습니다 — {r.text[:200]}")
            if r.status_code in (429, 503, 500):
                attempt += 1
                if attempt > 5:
                    raise ApiError(f"{r.status_code} 반복: {path} {r.text[:200]}")
                wait = None
                try:
                    body = r.json()
                    wait = body.get("retry_after_seconds")
                except Exception:
                    body = {}
                if wait is None:
                    try:
                        wait = int(r.headers.get("Retry-After", "5"))
                    except Exception:
                        wait = 5
                wait = min(max(float(wait) + 1.0, 2.0), 120.0)
                print(f"  {r.status_code} — {wait:.0f}s 기다렸다 다시 시도 ({path})", flush=True)
                time.sleep(wait)
                continue
            raise ApiError(f"예상 밖 응답 {r.status_code} {path}: {r.text[:200]}")


def flatten_cells(data: dict):
    """cells_4w 모양을 유연하게 읽어 (entity_id|slug, model_id) -> {mentions, trials, mean_rank} 로."""
    out: dict[tuple[str, str], dict] = {}

    def add(eid, mid, mentions, trials, mean_rank=None, cited=None):
        if not eid:
            return
        k = (str(eid), str(mid))
        cur = out.setdefault(k, {"mentions": 0, "trials": 0, "mean_rank": None, "cited": None})
        try:
            cur["mentions"] += int(mentions or 0)
            cur["trials"] += int(trials or 0)
        except Exception:
            pass
        if mean_rank is not None:
            cur["mean_rank"] = mean_rank
        if cited is not None:
            cur["cited"] = cited

    def walk(obj, eid=None):
        if isinstance(obj, dict):
            e = obj.get("entity_id") or eid or obj.get("id") or obj.get("slug")
            if "model_id" in obj and ("mentions" in obj or "trials" in obj):
                add(e, obj.get("model_id"), obj.get("mentions", 0), obj.get("trials", 0), obj.get("mean_rank"), obj.get("cited"))
            for k, v in obj.items():
                if isinstance(v, (list, dict)) and k not in ("models", "responses"):
                    walk(v, e)
        elif isinstance(obj, list):
            for x in obj:
                walk(x, eid)

    c4 = data.get("cells_4w")
    if isinstance(c4, dict):
        walk(c4.get("cells"), None)
    return out


def parse_question(data: dict, region: dict, region_slug: str, region_name: str, leaf_key: str, models: list, week_start: str, published: bool = True):
    """질문 결과 응답 → 스냅샷용 질문 하나.

    실제 API v2의 /questions/{slug}/results 응답에는 최상위 entities[]가 {id, slug, name}만 있고
    점수(score)나 순위가 없다(문서 QuestionResultsResponse에도 score 없음). 그래서 후보 순서는 응답에서
    직접 셀 수 있는 값으로 정한다: 이번 주 답변에서 이름을 낸 AI 서비스 수(named_count) ↓,
    최근 4주 언급 횟수(cells_4w.mentions 합) ↓, 4주 답변 내 평균 위치(평균 mean_rank, 낮을수록 앞) ↑,
    4주 답변 수(trials) ↓, 이름 순. GenRank.com 공식 점수는 API로 주지 않으므로 만들지 않는다(score=None).
    """
    q = data.get("question") or {}
    qslug = q.get("slug") or f"{leaf_key}--{region_slug}"
    qtext = q.get("text") or ""
    responses = data.get("responses") or []
    model_ids = [m["model_id"] for m in models]
    model_name = {m["model_id"]: m["name"] for m in models}
    responses_per_model: dict[str, int] = {}
    ent: dict[str, dict] = {}

    def key_of(e):
        return str(e.get("id") or e.get("slug") or e.get("name") or "")

    for resp in responses:
        mid = str(resp.get("model_id") or "")
        if not mid or resp.get("status") not in (None, "ok"):
            continue
        responses_per_model[mid] = responses_per_model.get(mid, 0) + 1
        ents = resp.get("entities") or []
        cits = resp.get("citations") or []
        for idx, e in enumerate(ents):
            k = key_of(e)
            if not k:
                continue
            rec = ent.setdefault(k, {"id": e.get("id", ""), "slug": e.get("slug", ""), "name": e.get("name", ""),
                                     "models": {}, "citations": {}, "first_seen": None})
            if rec["first_seen"] is None:
                rec["first_seen"] = len(ent)
            if mid not in rec["models"]:
                rec["models"][mid] = {"named": True, "rank": e.get("rank", idx + 1)}
            for c in cits:
                dom = c.get("domain") or urlparse(c.get("url", "")).netloc
                if not dom:
                    continue
                cc = rec["citations"].setdefault(dom, {"domain": dom, "url": c.get("url", ""), "title": c.get("title", ""), "responses": 0})
                cc["responses"] += 1
                if not cc.get("url") and c.get("url"):
                    cc["url"] = c["url"]

    # top-level entities (id, slug, name) — 응답에 나온 모든 측정 대상을 담는다(점수·순위 필드는 없음)
    top_ents = data.get("entities") or []
    for e in top_ents:
        k = key_of(e)
        if not k:
            continue
        rec = ent.setdefault(k, {"id": e.get("id", ""), "slug": e.get("slug", ""), "name": e.get("name", ""),
                                 "models": {}, "citations": {}, "first_seen": len(ent)})
        if not rec.get("slug") and e.get("slug"):
            rec["slug"] = e["slug"]
        if not rec.get("name") and e.get("name"):
            rec["name"] = e["name"]

    cells = flatten_cells(data)
    has_4w = bool(cells)
    # 셀의 model_id는 services의 model_id와 문자열이 같다. 엔티티 id → {model_id: cell}
    per_entity_cells: dict[str, dict[str, dict]] = {}
    for (eid, mid), c in cells.items():
        per_entity_cells.setdefault(str(eid), {})[str(mid)] = c

    out_entities = []
    for k, rec in ent.items():
        if not rec.get("slug") or not rec.get("name"):
            continue
        chosen_cells = None
        for cand in (rec.get("id"), rec.get("slug"), k):
            if cand and str(cand) in per_entity_cells:
                chosen_cells = per_entity_cells[str(cand)]
                break
        cmap = chosen_cells or {}
        bm = []
        mentions_4w = 0
        trials_4w = 0
        mr_wsum = 0.0
        mr_w = 0
        for mid in model_ids:
            named = mid in rec["models"]
            c = cmap.get(mid) or {}
            m4 = int(c.get("mentions") or 0) if c else 0
            t4 = int(c.get("trials") or 0) if c else (responses_per_model.get(mid, 0) if not has_4w else 0)
            mr = c.get("mean_rank") if c else None
            mentions_4w += m4
            trials_4w += t4
            if m4 and isinstance(mr, (int, float)):
                mr_wsum += float(mr) * m4
                mr_w += m4
            bm.append({
                "model_id": mid,
                "name": model_name.get(mid, mid),
                "named": named,
                "mentions": 1 if named else 0,
                "mentions_4w": m4,
                "trials": t4,
                "mean_rank": mr,
            })
        named_count = sum(1 for m in bm if m["named"])
        if has_4w:
            mean_rank_4w = round(mr_wsum / mr_w, 1) if mr_w else None
        else:
            # 4주 셀이 없으면 이번 주 응답으로 계산
            mentions_4w = named_count
            trials_4w = sum(responses_per_model.get(mid, 0) for mid in model_ids)
            ranks = [rec["models"][mid]["rank"] for mid in model_ids if mid in rec["models"]]
            mean_rank_4w = round(sum(ranks) / len(ranks), 1) if ranks else None
        cits = sorted(rec["citations"].values(), key=lambda c: -c["responses"])[:6]
        out_entities.append({
            "id": rec.get("id", ""),
            "slug": rec["slug"],
            "name": rec["name"],
            "score": None,
            "named_count": named_count,
            "models_total": len(model_ids) or 6,
            "mentions_4w": mentions_4w,
            "trials_4w": trials_4w,
            "mean_rank_4w": mean_rank_4w,
            "by_model": bm,
            "citations": cits,
            "genrank_url": "https://www.genrank.com/ko-kr/e/" + quote(rec["slug"], safe=""),
        })

    # 답변에 한 번도 이름을 내지 않은 곳(4주 언급 0)은 후보에서 뺀다
    out_entities = [e for e in out_entities if e["named_count"] or e["mentions_4w"]]
    out_entities.sort(key=lambda e: (
        -e["named_count"],
        -e["mentions_4w"],
        e["mean_rank_4w"] if e["mean_rank_4w"] is not None else 1e9,
        -e["trials_4w"],
        e["name"],
    ))
    out_entities = out_entities[:MAX_ENTITIES]

    return {
        "slug": qslug,
        "text": qtext,
        "week_start": data.get("week_start") or week_start,
        "genrank_url": "https://www.genrank.com/ko-kr/q/" + quote(qslug, safe=""),
        "provisional": not published,
        "entity_count": len(out_entities),
        "entities": out_entities,
        "_has_4w": has_4w,
    }


def choose_leaves(categories: list, region_leaves: set[str]):
    """이름 대안으로 대상 업종(leaf) key를 고른다. 지역 leaves에 실제로 있는 key만."""
    chosen: list[tuple[str, str, dict]] = []  # (slot, 별칭, cat)
    used: set[str] = set()
    for slot, alias, alts in TARGET_LEAVES:
        pick = None
        for alt in alts:
            cands = [c for c in categories if c["key"] in region_leaves and c["key"] not in used and c["name_ko"] == alt]
            if not cands:
                # 부분 일치는 이름 첫머리만 (예: "네일" → "네일샵", "에스테틱" → "에스테틱 및 피부관리샵",
                # "식당"이 "중식당·일식당"에 걸리지 않게)
                cands = [c for c in categories if c["key"] in region_leaves and c["key"] not in used and c["name_ko"].startswith(alt)]
            if cands:
                cands.sort(key=lambda c: (len(c["name_ko"]), c["name_ko"]))
                pick = cands[0]
                break
        if pick:
            chosen.append((slot, alias, pick))
            used.add(pick["key"])
    return chosen


def iso_week_label(d: datetime) -> str:
    # GenRank.com의 측정 주는 일요일 시작이지만 주 번호는 그 주 월요일 기준 ISO 주(예: 2026-12-20 → 2026-52)
    y, w, _ = (d + timedelta(days=1)).isocalendar()
    return f"{y}-{w:02d}"


def build_snapshot(client: Client, raw_dir: Path, fetch_missing: bool):
    """메타·지역·업종 목록을 읽고, 빠진 질문 응답을 받아 스냅샷을 조립한다."""
    meta_cache = raw_dir / "_meta"
    meta_cache.mkdir(parents=True, exist_ok=True)

    runs = client.get("/runs", {"language": LANG, "scope": "regional", "weeks": 6}, "_meta/runs_regional.json")
    runs_nat = client.get("/runs", {"language": LANG, "weeks": 6}, "_meta/runs_national.json")
    meth = client.get("/methodology", {"language": LANG}, "_meta/methodology.json")
    models_resp = client.get("/models", {"language": LANG}, "_meta/models.json")
    regions_resp = client.get("/regions", {"language": LANG}, "_meta/regions.json")
    cats_resp = client.get("/categories", {"language": LANG, "limit": 1000}, "_meta/categories.json")

    week_start = None
    for run in sorted(runs.get("runs", []), key=lambda r: r.get("week_start", ""), reverse=True):
        if run.get("status") == "completed":
            week_start = run["week_start"]
            break
    if not week_start:
        for run in sorted(runs_nat.get("runs", []), key=lambda r: r.get("week_start", ""), reverse=True):
            if run.get("status") == "completed":
                week_start = run["week_start"]
                break
    if not week_start:
        raise ApiError("완료된 측정 주를 찾지 못했습니다 (/runs)")

    models = [{"model_id": m["model_id"], "name": m.get("name") or m["model_id"], "provider": m.get("provider", "")}
              for m in models_resp.get("models", [])]
    regions = regions_resp.get("regions", [])
    cats = [c for c in cats_resp.get("categories", []) if c.get("key")]
    by_id = {r.get("id"): r for r in regions}
    all_leaves = set()
    for r in regions:
        for lf in r.get("leaves", []) or []:
            # published=False(예: 식당·한식당 계열, 측정 3주차)도 결과는 API로 읽을 수 있다.
            # 아직 측정된 적 없는(weeks_measured 0) 공개 leaf만 뺀다.
            if lf.get("key") and (lf.get("published", True) or int(lf.get("weeks_measured") or 0) >= 1):
                all_leaves.add(lf["key"])
    chosen = choose_leaves(cats, all_leaves)
    chosen_keys = [c[2]["key"] for c in chosen]

    def sido_of(r):
        cur = r
        seen = 0
        while cur and seen < 6:
            pid = cur.get("parent_id")
            if not pid or pid not in by_id:
                break
            cur = by_id[pid]
            seen += 1
        nm = (cur or r).get("name_ko", "") or ""
        return nm.replace(" 전체", "").strip() or "기타"

    def leaf_gate(r):
        """지역의 측정 leaf key → published(정식 공개) 여부. 측정 수가 0인 leaf는 뺀다."""
        out = {}
        for lf in (r.get("leaves") or []):
            key = lf.get("key")
            if not key:
                continue
            pub = bool(lf.get("published", True))
            if pub or int(lf.get("weeks_measured") or 0) >= 1:
                out[key] = pub
        return out

    out_regions = []
    pairs: list[tuple[dict, str, dict, bool]] = []
    for r in sorted(regions, key=lambda x: (sido_of(x), x.get("name_ko", ""))):
        rl = leaf_gate(r)
        r_leaves = [c for c in chosen if c[2]["key"] in rl]
        if not r_leaves:
            continue  # 이 준비표가 쓰는 업종이 하나도 측정되지 않은 지역(시·도 상위 등)은 뺀다
        sido = sido_of(r)
        name = r.get("name_ko", r.get("slug", ""))
        full = name if name.endswith("전체") else (f"{sido} {name}" if sido and not name.startswith(sido) else name)
        item = {
            "id": r.get("id", ""),
            "slug": r.get("slug", ""),
            "name_ko": name,
            "full_name": full,
            "level": r.get("level", ""),
            "sido": sido,
            "published": True,
            "genrank_url": f"https://www.genrank.com/ko-kr/r/{r.get('slug','')}",
            "measured_leaf_count": len(r_leaves),
            "questions": {},
        }
        out_regions.append(item)
        for slot, kw, cat in r_leaves:
            pairs.append((item, cat["key"], cat, rl[cat["key"]]))

    # 질문 응답: 캐시에 없으면 받는다
    missing = 0
    stopped = False
    has_4w_any = False
    for item, leaf_key, cat, pub in pairs:
        qslug = f"{leaf_key}--{item['slug']}"
        rel = f"q/{safe_name(item['slug'])}/{safe_name(leaf_key)}.json"
        cache_file = raw_dir / rel
        if not cache_file.exists():
            missing += 1
            if stopped:
                continue
            try:
                data = client.get(f"/questions/{quote(qslug, safe='')}/results", {"language": LANG}, rel, allow_404=True)
            except StopIteration:
                stopped = True
                continue
            if isinstance(data, dict) and data.get("__error__") == 404:
                continue
        else:
            data = json.loads(cache_file.read_text(encoding="utf-8"))
        if not data:
            continue
        try:
            parsed = parse_question(data, item, item["slug"], item["name_ko"], leaf_key, models, week_start, published=pub)
        except Exception as e:  # 한 질문이 깨져도 전체를 멈추지 않는다
            print(f"  parse 실패 {item['slug']} {leaf_key}: {e}", flush=True)
            continue
        if parsed.pop("_has_4w", False):
            has_4w_any = True
        if parsed["entities"]:
            item["questions"][leaf_key] = parsed

    pending = 0
    if stopped:
        for item, leaf_key, cat, pub in pairs:
            rel = f"q/{safe_name(item['slug'])}/{safe_name(leaf_key)}.json"
            if not (raw_dir / rel).exists():
                pending += 1
        return None, pending, len(pairs), client.calls

    # 다 받음 → 스냅샷 조립
    ws = datetime.strptime(week_start, "%Y-%m-%d")
    week_end = (ws + timedelta(days=6)).strftime("%Y-%m-%d")
    n_ent = sum(len(q["entities"]) for r in out_regions for q in r["questions"].values())
    leaves_out = []
    for slot, kw, cat in chosen:
        leaves_out.append({
            "key": cat["key"],
            "name_ko": cat["name_ko"],
            "region_count": sum(1 for r in out_regions if cat["key"] in r["questions"]),
            "genrank_url": f"https://www.genrank.com/ko-kr/c/{cat['key']}",
        })
    snapshot = {
        "meta": {
            "source": "GenRank.com",
            "source_url": "https://www.genrank.com/ko-kr/contest",
            "language": LANG,
            "api_base": client.api_base,
            "built_at": now_kst().isoformat(timespec="seconds"),
            "week_start": week_start,
            "week_end": week_end,
            "week_number": iso_week_label(ws),
            "methodology_version": (meth.get("current") or {}).get("version", ""),
            "mentions_window": "4w" if has_4w_any else "1w",
            "demo": False,
            "calls": client.calls,
            "default_graduation_date": DEFAULT_GRAD,
            "models": models,
            "category_count": len(cats),
            "region_total": len(regions),
            "leaf_count": len(leaves_out),
            "region_count": len(out_regions),
            "question_count": sum(len(r["questions"]) for r in out_regions),
            "entity_count": n_ent,
        },
        "leaves": leaves_out,
        "regions": out_regions,
    }
    return snapshot, 0, len(pairs), client.calls


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "data" / "snapshot.json"))
    ap.add_argument("--raw", default=str(ROOT / "data" / "raw"))
    ap.add_argument("--max-calls", type=int, default=None)
    ap.add_argument("--pace", type=float, default=PACE_SECONDS)
    ap.add_argument("--build-only", action="store_true", help="API를 부르지 않고 캐시만으로 스냅샷 조립")
    ap.add_argument("--reset-meta", action="store_true", help="_meta 캐시만 지우고 다시 읽기")
    ap.add_argument("--api-base", default=os.environ.get("GENRANK_API_BASE", API), help="API 주소 (자체 점검용 목 서버에 쓸 때만 바꿈)")
    args = ap.parse_args()

    raw_dir = Path(args.raw)
    raw_dir.mkdir(parents=True, exist_ok=True)
    if args.reset_meta and (raw_dir / "_meta").exists():
        import shutil
        shutil.rmtree(raw_dir / "_meta")

    key = os.environ.get("GENRANK_API_KEY", "").strip()
    if not key:
        print("GENRANK_API_KEY 환경변수가 없습니다. 볼트에 저장한 뒤 그 값을 환경변수로 넘겨 실행하세요.", file=sys.stderr)
        sys.exit(2)
    client = Client(key, raw_dir, args.pace, 0 if args.build_only else args.max_calls, api_base=args.api_base)
    snap, pending, total, calls = build_snapshot(client, raw_dir, fetch_missing=True)
    if snap is None:
        print(f"진행 중: 질문 {total - pending}/{total} 받음 · 남음 {pending} · 이번 호출 {calls}건. 이어서 다시 실행하세요.")
        sys.exit(0)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(snap, ensure_ascii=False), encoding="utf-8")
    m = snap["meta"]
    print(f"wrote {out} ({out.stat().st_size:,} bytes) · week {m['week_start']} · regions {m['region_count']} · questions {m['question_count']} · entities {m['entity_count']} · calls {calls}")


if __name__ == "__main__":
    main()
