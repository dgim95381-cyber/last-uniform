#!/usr/bin/env python3
"""빌드된 site/를 심사 조건·자체 점검표에 맞춰 검사한다.

사용: python3 scripts/verify_site.py [--site site] [--base ""] [--out data/verify.json]
"""
from __future__ import annotations

import argparse
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parent.parent


class Head(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.metas: dict[str, str] = {}
        self.links: list[dict] = []
        self.hrefs: list[str] = []
        self.has_jsonld = False
        self._in_title = False
        self._in_jsonld = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title":
            self._in_title = True
        elif tag == "meta":
            k = a.get("name") or a.get("property")
            if k:
                self.metas[k] = a.get("content", "")
        elif tag == "link":
            self.links.append(a)
            if a.get("rel") == "canonical":
                self.metas["canonical"] = a.get("href", "")
        elif tag == "a" and a.get("href"):
            self.hrefs.append(a["href"])
        elif tag == "img" and a.get("src"):
            self.hrefs.append(a["src"])
        elif tag == "script" and a.get("type") == "application/ld+json":
            self.has_jsonld = True
        elif tag == "script" and a.get("src"):
            self.hrefs.append(a["src"])

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default=str(ROOT / "site"))
    ap.add_argument("--base", default="")
    ap.add_argument("--out", default=str(ROOT / "data" / "verify.json"))
    args = ap.parse_args()
    site = Path(args.site)
    base = args.base.rstrip("/")

    pages = sorted(p for p in site.rglob("*") if p.is_file() and p.suffix == ".html")
    errs: list[str] = []
    warns: list[str] = []
    n_og_checked = 0
    for p in pages:
        rel = str(p.relative_to(site))
        html = p.read_text(encoding="utf-8", errors="replace")
        h = Head()
        try:
            h.feed(html)
        except Exception as e:
            errs.append(f"{rel}: HTML 파싱 오류 {e}")
            continue
        if not h.title.strip():
            errs.append(f"{rel}: title 없음")
        for key in ("description", "og:title", "og:description", "og:image", "og:url", "canonical"):
            if not h.metas.get(key, "").strip():
                errs.append(f"{rel}: meta {key} 없음")
        if "noindex" in html.lower():
            errs.append(f"{rel}: noindex 발견")
        if "출처: GenRank.com" not in html:
            errs.append(f"{rel}: '출처: GenRank.com' 없음")
        og = h.metas.get("og:image", "")
        if og.startswith("http"):
            path = urlparse(og).path
            if base and path.startswith(base):
                path = path[len(base):]
            f = site / path.lstrip("/")
            n_og_checked += 1
            if not f.exists():
                errs.append(f"{rel}: og:image 파일 없음 {path}")
        # 내부 링크 검사
        canon = h.metas.get("canonical", "")
        if canon and not canon.startswith("http"):
            errs.append(f"{rel}: canonical 이 절대 주소가 아님")
        for href in h.hrefs:
            if href.startswith(("http://", "https://", "mailto:", "tel:", "#", "data:", "blob:")):
                continue
            u = urlparse(href)
            path = unquote(u.path)
            if base:
                if not path.startswith(base + "/") and path != base:
                    if path.startswith("/"):
                        errs.append(f"{rel}: base({base}) 밖 링크 {href}")
                    continue
                path = path[len(base):] or "/"
            if not path.startswith("/"):
                # 상대 링크는 현재 디렉터리 기준
                target = (p.parent / path).resolve()
            else:
                target = (site / path.lstrip("/")).resolve()
            if path.endswith("/") or target.is_dir():
                target = target / "index.html"
            if not target.exists():
                errs.append(f"{rel}: 깨진 링크 {href}")

    # 키 노출·금지 문자열
    for p in site.rglob("*"):
        if p.is_file() and p.suffix in (".html", ".js", ".json", ".css", ".xml", ".txt"):
            try:
                txt = p.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            if re.search(r"grk_[A-Za-z0-9]{8,}", txt):
                errs.append(f"{p.relative_to(site)}: API 키 패턴(grk_…) 발견")

    for req in ("robots.txt", "sitemap.xml", "404.html", "index.html", "data/meta.json", "data/snapshot.json"):
        if not (site / req).exists():
            errs.append(f"필수 파일 없음: {req}")
    robots = (site / "robots.txt").read_text(encoding="utf-8") if (site / "robots.txt").exists() else ""
    if "Disallow: /\n" in robots:
        errs.append("robots.txt 가 전체를 막음")
    sm = (site / "sitemap.xml").read_text(encoding="utf-8") if (site / "sitemap.xml").exists() else ""
    sm_urls = re.findall(r"<loc>(.*?)</loc>", sm)
    if len(sm_urls) < len(pages) - 2:
        warns.append(f"sitemap URL {len(sm_urls)}개 < 페이지 {len(pages)}개")
    # sitemap URL → 파일 존재
    for loc in sm_urls:
        path = unquote(urlparse(loc).path)
        if base and path.startswith(base):
            path = path[len(base):]
        t = site / path.lstrip("/")
        if path.endswith("/"):
            t = t / "index.html"
        if not t.exists():
            errs.append(f"sitemap URL 파일 없음: {loc}")

    meta = json.loads((site / "data" / "meta.json").read_text(encoding="utf-8")) if (site / "data" / "meta.json").exists() else {}
    report = {
        "pages": len(pages),
        "og_checked": n_og_checked,
        "sitemap_urls": len(sm_urls),
        "demo": bool(meta.get("demo")),
        "week_start": meta.get("week_start"),
        "errors": errs[:80],
        "error_count": len(errs),
        "warnings": warns[:30],
        "checked_at": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
    }
    Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"pages={len(pages)} og_checked={n_og_checked} sitemap={len(sm_urls)} errors={len(errs)} warnings={len(warns)} demo={report['demo']}")
    for e in errs[:20]:
        print("  ERR", e)
    for w in warns[:10]:
        print("  WARN", w)
    raise SystemExit(1 if errs else 0)


if __name__ == "__main__":
    main()
