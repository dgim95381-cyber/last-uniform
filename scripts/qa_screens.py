#!/usr/bin/env python3
"""로컬 정적 서버를 띄우고 Playwright로 화면·상호작용을 검사한다.

사용: python3 scripts/qa_screens.py [--out ../../qa-screens] [--full]
"""
from __future__ import annotations

import argparse
import functools
import http.server
import threading
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = functools.partial(Quiet, directory=str(SITE))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8765), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT.parent / "qa-screens"))
    ap.add_argument("--base", default="")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    srv = serve()
    url = f"http://127.0.0.1:8765{args.base}"
    report = []
    with sync_playwright() as p:
        exe = None
        for cand in [Path('/workspace/.pw/chromium_headless_shell-1259/chrome-headless-shell-linux64/chrome-headless-shell')]:
            if cand.exists():
                exe = str(cand)
        browser = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="ko-KR")
        page = ctx.new_page()
        errors = []
        page.on("console", lambda m: errors.append(f"console {m.type}: {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        # 랜딩
        page.goto(url + "/", wait_until="networkidle")
        page.wait_for_timeout(600)
        page.screenshot(path=str(out / "01-home-mobile.png"), full_page=True)
        report.append(("home_title", page.title()))
        report.append(("home_h1", page.inner_text("h1")))
        # 폼 제출 → 마포
        page.select_option("#f-region", "seoul-mapo")
        page.fill("#f-date", "2027-02-05")
        page.click("button[type=submit]")
        page.wait_for_url("**/r/seoul-mapo/**")
        page.wait_for_timeout(1200)
        page.screenshot(path=str(out / "02-region-mapo-mobile.png"), full_page=True)
        page.screenshot(path=str(out / "02b-region-top-viewport.png"))
        page.locator(".slot").first.scroll_into_view_if_needed()
        page.wait_for_timeout(250)
        page.screenshot(path=str(out / "02c-region-slot-viewport.png"))
        page.locator("details.more").first.locator("summary").click()
        page.wait_for_timeout(250)
        page.locator("details.more").first.scroll_into_view_if_needed()
        page.screenshot(path=str(out / "02d-region-details-viewport.png"))
        report.append(("region_url", page.url))
        report.append(("region_h1", page.inner_text("#region-title")))
        report.append(("slots", page.locator(".slot").count()))
        report.append(("candidates", page.locator(".cand").count()))
        # 도장 2개 + 체크박스 1개
        page.locator(".stamp-btn").first.click()
        page.locator(".stamp-btn").nth(3).click()
        page.wait_for_timeout(200)
        report.append(("chosen_count", page.inner_text("#chosen-count")))
        page.locator(".checklist input[type=checkbox]").first.check()
        report.append(("my_picks", page.inner_text("#my-picks").replace("\n", " | ")))
        # 날짜 바꾸기
        page.fill("#plan-date", "2027-01-29")
        page.dispatch_event("#plan-date", "change")
        page.wait_for_timeout(200)
        report.append(("dday_after_date", page.locator(".slot .dday").first.inner_text()))
        report.append(("head_dday", page.inner_text("#head-dday")))
        # 역할 바꾸기
        page.locator('input[name="plan-role"][value="parent"]').check()
        page.wait_for_timeout(200)
        report.append(("first_slot_title_parent", page.locator(".slot .slot-title").first.inner_text()))
        # .ics 다운로드
        with page.expect_download() as dl:
            page.click("#btn-ics")
        d = dl.value
        p = out / "test.ics"
        d.save_as(str(p))
        report.append(("ics_bytes", p.stat().st_size))
        # PNG 카드 다운로드
        with page.expect_download() as dl2:
            page.click("#btn-card")
        d2 = dl2.value
        png = out / "test-card.png"
        d2.save_as(str(png))
        report.append(("card_png_bytes", png.stat().st_size))
        # 데스크톱 화면
        page.set_viewport_size({"width": 1280, "height": 900})
        page.evaluate("window.scrollTo(0,0)")
        page.wait_for_timeout(400)
        page.screenshot(path=str(out / "03-region-desktop.png"), full_page=True)
        # 빈 동네(도봉)
        page.goto(url + "/r/seoul-dobong/", wait_until="networkidle")
        page.wait_for_timeout(500)
        report.append(("empty_region_empties", page.locator(".slot-empty").count()))
        page.screenshot(path=str(out / "04-region-empty.png"), full_page=True)
        # 가게 페이지
        page.goto(url + "/r/seoul-mapo/", wait_until="networkidle")
        href = page.locator("a.cand-name").first.get_attribute("href")
        page.goto(url + href, wait_until="networkidle")
        page.wait_for_timeout(400)
        report.append(("place_url", page.url))
        report.append(("place_h1", page.inner_text("h1")))
        page.screenshot(path=str(out / "05-place-mobile.png"), full_page=True)
        # 질문 페이지
        page.goto(url + "/r/seoul-mapo/", wait_until="networkidle")
        qh = page.locator(".cand-links a").nth(1).get_attribute("href")
        page.goto(url + qh, wait_until="networkidle")
        page.wait_for_timeout(300)
        report.append(("question_title", page.title()[:60]))
        # 목록·소개
        for path, name in [("/r/", "06-regions"), ("/about/", "07-about"), ("/c/services-beauty-hair/", "08-category")]:
            page.goto(url + path, wait_until="networkidle")
            page.wait_for_timeout(300)
            page.screenshot(path=str(out / (name + ".png")), full_page=False)
            report.append((name + "_status", page.title()[:50]))
        # 느린 응답/실패 안내: meta.json 차단
        page.goto(url + "/r/seoul-mapo/", wait_until="networkidle")
        page.route("**/data/meta.json*", lambda route: route.abort())
        page.reload(wait_until="networkidle")
        page.wait_for_timeout(800)
        report.append(("fresh_fail_visible", page.locator("#fresh-fail").is_visible()))
        page.screenshot(path=str(out / "09-region-offline-notice.png"), full_page=False)
        page.unroute("**/data/meta.json*")
        # 콘솔 오류(차단 테스트 이전 것만)
        report.append(("console_errors", errors[:10]))
        browser.close()
    srv.shutdown()
    for k, v in report:
        print(f"{k}: {v}")
    print("screens:", out)


if __name__ == "__main__":
    main()
