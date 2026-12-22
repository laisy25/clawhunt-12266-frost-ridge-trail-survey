# -*- coding: utf-8 -*-
"""实跑证据采集：桌面五视图截图、选中态、手机整页、五视图导出 SVG、CSV、独立渲染图。

用法（包根）：
    python tests/capture_evidence.py
输出（evidence/）：
    desktop-trail.png / desktop-profile.png / desktop-pulse.png / desktop-vane.png / desktop-ledger.png
    desktop-selected.png（雪道图 · 鹰嘴崖 · 已选 S5）
    mobile-trail-full.png / mobile-pulse-full.png（390×844 DPR2 整页）
    export-trail-t6-s5.svg … export-ledger-t6-s5.svg、export-readings.csv
    export-svg-render.png（导出海报独立打开渲染）
"""
from __future__ import annotations

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
EV = ROOT / "evidence"
REF = (ROOT / "reference" / "index.html").as_uri()
VIEWS = ["trail", "profile", "pulse", "vane", "ledger"]


def ready(page):
    page.wait_for_selector('body[data-ready="true"]', state="attached", timeout=15000)
    page.wait_for_selector('body[data-animating="false"]', state="attached", timeout=8000)
    page.wait_for_timeout(280)


def capture():
    EV.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True)
        # ---- 桌面 1440×960
        ctx = b.new_context(viewport={"width": 1440, "height": 960}, offline=True, accept_downloads=True)
        page = ctx.new_page()
        errs = []
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(REF)
        ready(page)
        for v in VIEWS:
            page.locator(f'[data-testid="view-tab"][data-view="{v}"]').click()
            ready(page)
            page.screenshot(path=str(EV / f"desktop-{v}.png"), full_page=False)
        # 选中态：雪道图 · 鹰嘴崖 · 已选 S5
        page.locator('[data-testid="view-tab"][data-view="trail"]').click()
        ready(page)
        page.locator('[data-testid="trail-btn"][data-trail="t6"]').click()
        ready(page)
        page.locator('[data-testid="legend-item"][data-seg="s5"]').click()
        ready(page)
        page.screenshot(path=str(EV / "desktop-selected.png"), full_page=False)
        # 导出五视图 SVG + CSV（当前态 = t6 + s5）
        for v in VIEWS:
            page.locator(f'[data-testid="view-tab"][data-view="{v}"]').click()
            ready(page)
            with page.expect_download() as dl:
                page.locator('[data-testid="export-svg"]').click()
            d = dl.value
            name = f"export-{v}-t6-s5.svg"
            d.save_as(str(EV / name))
            assert d.suggested_filename == f"frost-ridge-trail-survey-2026-{v}-t6.svg", d.suggested_filename
        with page.expect_download() as dl:
            page.locator('[data-testid="export-csv"]').click()
        dl.value.save_as(str(EV / "export-readings.csv"))
        assert not errs, f"桌面采集报错：{errs}"
        ctx.close()

        # ---- 导出海报独立渲染（无原页 CSS/JS）
        ctx2 = b.new_context(viewport={"width": 1200, "height": 840}, offline=True)
        p2 = ctx2.new_page()
        e2 = []
        p2.on("console", lambda m: e2.append(m.text) if m.type == "error" else None)
        p2.on("pageerror", lambda e: e2.append(str(e)))
        p2.goto((EV / "export-trail-t6-s5.svg").as_uri())
        p2.wait_for_timeout(350)
        p2.screenshot(path=str(EV / "export-svg-render.png"), full_page=False)
        assert not e2, f"海报独立渲染报错：{e2}"
        ctx2.close()

        # ---- 手机 390×844（DPR2 整页）
        ctxm = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                             device_scale_factor=2, offline=True)
        pm = ctxm.new_page()
        em = []
        pm.on("console", lambda m: em.append(m.text) if m.type == "error" else None)
        pm.on("pageerror", lambda e: em.append(str(e)))
        pm.goto(REF)
        ready(pm)
        pm.screenshot(path=str(EV / "mobile-trail-full.png"), full_page=True)
        pm.locator('[data-testid="view-tab"][data-view="pulse"]').click()
        ready(pm)
        pm.screenshot(path=str(EV / "mobile-pulse-full.png"), full_page=True)
        assert not em, f"手机采集报错：{em}"
        ctxm.close()
        b.close()
    files = sorted(p.name for p in EV.iterdir() if p.is_file() and (p.suffix in (".png", ".svg", ".csv")))
    print(f"✅ 证据采集完成：{len(files)} 个截图/导出文件")
    for f in files:
        print("  ", f, (EV / f).stat().st_size, "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(capture())
