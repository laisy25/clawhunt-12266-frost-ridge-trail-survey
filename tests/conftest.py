# -*- coding: utf-8 -*-
"""霜岭雪道巡检志 · Playwright 夹具与页面读取助手。

约定：
  - 页面通过 file:// 打开 reference/index.html，上下文 offline=True，禁止网络。
  - 每个测试结束断言未出现 console.error / pageerror。
  - 过渡中帧 / 打断 / 播放 / 减少动态用 Playwright Clock（install → pause_at → run_for）推进虚拟时钟；
    页面以 body[data-anim-t] 暴露缓动进度（easeOutCubic 输出，0→1），body[data-animating] 表示是否过渡中。
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
TESTS = Path(__file__).resolve().parent
if str(TESTS) not in sys.path:
    sys.path.insert(0, str(TESTS))
APP_URL = (ROOT / "reference" / "index.html").as_uri()


class App:
    def __init__(self, page, errors, clock=False):
        self.page = page
        self.errors = errors
        self.clock = clock

    # ---------- 导航 / 时钟 ----------
    def goto(self, hash_=""):
        self.page.goto(APP_URL + hash_)
        self.page.wait_for_selector('body[data-ready="true"]', state="attached", timeout=15000)
        if self.clock:
            self.page.wait_for_timeout(80)
        else:
            self.wait_idle()
            self.page.wait_for_timeout(60)
        return self

    def run(self, ms):
        assert self.clock, "run() 只用于 clock 夹具"
        self.page.clock.run_for(ms)
        return self

    def wait_idle(self, timeout=9000):
        self.page.wait_for_selector('body[data-animating="false"]', state="attached", timeout=timeout)
        return self

    def click_view(self, view, wait=True):
        self.page.locator(f'[data-testid="view-tab"][data-view="{view}"]').click()
        if wait and not self.clock:
            self.wait_idle()
        return self

    def click_trail(self, trail, wait=True):
        self.page.locator(f'[data-testid="trail-btn"][data-trail="{trail}"]').click()
        if wait and not self.clock:
            self.wait_idle()
        return self

    def click_legend(self, seg, wait=True):
        self.page.locator(f'[data-testid="legend-item"][data-seg="{seg}"]').click()
        if wait and not self.clock:
            self.wait_idle()
        return self

    def click_mark(self, key, wait=True, force=True):
        self.page.locator(f'[data-testid="mark"][data-key="{key}"]').click(force=force)
        if wait and not self.clock:
            self.wait_idle()
        return self

    def click_play(self):
        self.page.locator('[data-testid="play-toggle"]').click()
        return self

    def set_speed(self, value):
        self.page.locator('[data-testid="speed-select"]').select_option(str(value))
        return self

    def hover_mark(self, key):
        self.page.locator(f'[data-testid="mark"][data-key="{key}"]').hover(force=True)
        return self

    # ---------- 状态读取 ----------
    def state(self):
        return self.page.evaluate(
            """() => {
              const b = document.body, q = (s) => document.querySelector(s);
              return {
                ready: b.dataset.ready, view: b.dataset.view, trail: b.dataset.trail, seg: b.dataset.seg || '',
                animating: b.dataset.animating, animT: Number(b.dataset.animT || '1'), playing: b.dataset.playing,
                hash: location.hash, hist: history.length,
                title: q('[data-testid="chart-title"]').textContent,
                eyebrow: q('[data-testid="view-eyebrow"]').textContent,
                subtitle: q('[data-testid="view-subtitle"]').textContent,
                hint: q('[data-testid="view-hint"]').textContent,
                insight: q('[data-testid="insight"]').textContent,
                live: q('[data-testid="live-status"]').textContent,
                chartDesc: q('#chart-desc').textContent,
                trailChip: q('[data-testid="trail-chip"]').textContent,
                trailTag: q('[data-testid="trail-tag"]').textContent,
                trailBlurb: q('[data-testid="trail-blurb"]').textContent,
                trailName: q('[data-testid="trail-name"]').textContent,
                segChip: q('[data-testid="seg-chip"]').textContent,
                segName: q('[data-testid="seg-name"]').textContent,
                scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth,
                scrollH: document.documentElement.scrollHeight,
                svgW: Number(q('#chart').getAttribute('width')), svgH: Number(q('#chart').getAttribute('height')),
                viewBox: q('#chart').getAttribute('viewBox'),
                wrapW: Math.round(q('[data-testid="chart-wrap"]').clientWidth),
                activeTestid: (document.activeElement && document.activeElement.dataset && document.activeElement.dataset.testid) || '',
                activeTag: (document.activeElement && document.activeElement.tagName) || '',
                kpiCount: document.querySelectorAll('.kpi').length,
              };
            }"""
        )

    def marks(self):
        return self.page.evaluate(
            """() => [...document.querySelectorAll('#chart [data-testid="mark"]')].map(m => ({
              key: m.dataset.key, trail: m.dataset.trail, seg: m.dataset.seg,
              x: Number(m.dataset.x), y: Number(m.dataset.y), w: Number(m.dataset.w), h: Number(m.dataset.h),
              r: Number(m.dataset.r), cx: Number(m.dataset.cx), cy: Number(m.dataset.cy),
              rot: Number(m.dataset.rot), len: Number(m.dataset.len),
              opacity: Number(m.dataset.opacity), visible: m.dataset.visible === 'true',
              selected: m.dataset.selected === 'true', segSelected: m.dataset.segSelected === 'true',
              fill: (m.getAttribute('fill') || '').toUpperCase(), stroke: (m.getAttribute('stroke') || '').toUpperCase(),
              strokeWidth: Number(m.getAttribute('stroke-width')), d: m.getAttribute('d') || '',
              attrOpacity: Number(m.getAttribute('opacity')),
            }))"""
        )

    def mark_map(self):
        return {m["key"]: m for m in self.marks()}

    def mark(self, key):
        m = self.mark_map().get(key)
        assert m is not None, f"找不到标记 {key}"
        return m

    def band(self):
        return self.page.evaluate(
            """() => { const b = document.querySelector('#chart [data-testid="row-band"]'); return {
              x: Number(b.getAttribute('x')), y: Number(b.getAttribute('y')), w: Number(b.getAttribute('width')),
              h: Number(b.getAttribute('height')), rx: Number(b.getAttribute('rx')),
              opacity: Number(b.getAttribute('opacity')), visible: b.dataset.visible === 'true' }; }"""
        )

    def seg_band(self):
        return self.page.evaluate(
            """() => { const b = document.querySelector('#chart [data-testid="seg-band"]'); return {
              x: Number(b.getAttribute('x')), y: Number(b.getAttribute('y')), w: Number(b.getAttribute('width')),
              h: Number(b.getAttribute('height')), rx: Number(b.getAttribute('rx')),
              opacity: Number(b.getAttribute('opacity')), visible: b.dataset.visible === 'true' }; }"""
        )

    def seg_rule(self):
        return self.page.evaluate(
            """() => { const l = document.querySelector('#chart [data-testid="seg-rule"]'); return {
              x1: Number(l.getAttribute('x1')), y1: Number(l.getAttribute('y1')),
              x2: Number(l.getAttribute('x2')), y2: Number(l.getAttribute('y2')),
              opacity: Number(l.getAttribute('opacity')), visible: l.dataset.visible === 'true',
              stroke: (l.getAttribute('stroke') || '').toUpperCase(), dash: l.getAttribute('stroke-dasharray') }; }"""
        )

    def ring(self):
        return self.page.evaluate(
            """() => { const c = document.querySelector('#chart [data-testid="focus-ring"]'); return {
              cx: Number(c.getAttribute('cx')), cy: Number(c.getAttribute('cy')), r: Number(c.getAttribute('r')),
              opacity: Number(c.getAttribute('opacity')), visible: c.dataset.visible === 'true',
              stroke: (c.getAttribute('stroke') || '').toUpperCase(), dash: c.getAttribute('stroke-dasharray') }; }"""
        )

    def note(self):
        return self.page.evaluate(
            """() => { const t = document.querySelector('#chart [data-testid="focus-note"]'); return {
              text: t.textContent, x: Number(t.getAttribute('x')), y: Number(t.getAttribute('y')),
              opacity: Number(t.getAttribute('opacity')), visible: Number(t.getAttribute('opacity')) > 0.01 }; }"""
        )

    def statics(self):
        return self.page.evaluate(
            """() => Object.fromEntries([...document.querySelectorAll('#static-layers > g')].map(g => [g.dataset.testid.replace('static-', ''), Number(g.getAttribute('opacity'))]))"""
        )

    def static_attrs(self, view):
        return self.page.evaluate(
            """(v) => { const g = document.querySelector(`[data-testid="static-${v}"]`); if (!g) return {};
              const out = {};
              ['trail-path','trail-label','map-note','profile-line','profile-area','elev-tick','row-label','row-score','row-verdict','col-label','pulse-note','vane-note','ledger-note'].forEach(id => {
                const els = g.querySelectorAll(`[data-testid="${id}"]`);
                if (els.length) out[id] = [...els].map(e => ({
                  text: e.textContent, trail: e.dataset.trail || '', seg: e.dataset.seg || '',
                  fill: (e.getAttribute('fill') || '').toUpperCase(), stroke: (e.getAttribute('stroke') || '').toUpperCase(),
                  strokeWidth: Number(e.getAttribute('stroke-width') || 'NaN'), opacity: Number(e.getAttribute('opacity') || 'NaN'),
                  fillOpacity: Number(e.getAttribute('fill-opacity') || 'NaN'), d: e.getAttribute('d') || '' }));
              });
              const comp = g.querySelector('[data-testid="compass"]');
              out.compass = comp ? comp.textContent.trim() : '';
              out.shapes = { circles: g.querySelectorAll('circle').length, rects: g.querySelectorAll('rect').length, lines: g.querySelectorAll('line').length, paths: g.querySelectorAll('path').length };
              return out; }""",
            view,
        )

    def layer_order(self):
        return self.page.evaluate(
            """() => [...document.querySelector('#chart').children].map(g => g.id || g.dataset.testid || '')"""
        )

    # ---------- 文案区 ----------
    def kpis(self):
        return self.page.evaluate(
            """() => Object.fromEntries([...document.querySelectorAll('[data-testid^="kpi-"]')].map(e => [e.dataset.testid, e.textContent]))"""
        )

    def trail_detail(self):
        return self.page.evaluate(
            """() => { const d = document.querySelector('[data-testid="trail-detail"]');
              return { name: d.querySelector('[data-testid="trail-name"]').textContent,
                chip: d.querySelector('[data-testid="trail-chip"]').textContent,
                tag: d.querySelector('[data-testid="trail-tag"]').textContent,
                blurb: d.querySelector('[data-testid="trail-blurb"]').textContent,
                rows: [...d.querySelectorAll('[data-key]')].map(r => [r.dataset.key, r.querySelector('.row-label').textContent, r.querySelector('.row-value').textContent]),
              }; }"""
        )

    def seg_detail(self):
        return self.page.evaluate(
            """() => { const d = document.querySelector('[data-testid="seg-detail"]');
              return { name: d.querySelector('[data-testid="seg-name"]').textContent,
                chip: d.querySelector('[data-testid="seg-chip"]').textContent,
                def: d.querySelector('[data-testid="seg-def"]').textContent,
                clearHidden: d.querySelector('[data-testid="clear-seg"]').hidden,
                rows: [...d.querySelectorAll('[data-key]')].map(r => [r.dataset.key, r.querySelector('.row-label').textContent, r.querySelector('.row-value').textContent]),
              }; }"""
        )

    def tabs(self):
        return self.page.evaluate(
            """() => [...document.querySelectorAll('[data-testid="view-tab"]')].map(e => ({
              view: e.dataset.view, selected: e.getAttribute('aria-selected') === 'true',
              tabindex: e.getAttribute('tabindex'), role: e.getAttribute('role'),
              text: e.textContent.trim(),
              h: Math.round(e.getBoundingClientRect().height), w: Math.round(e.getBoundingClientRect().width),
              x: Math.round(e.getBoundingClientRect().left), right: Math.round(e.getBoundingClientRect().right),
              top: Math.round(e.getBoundingClientRect().top) }))"""
        )

    def trail_btns(self):
        return self.page.evaluate(
            """() => [...document.querySelectorAll('[data-testid="trail-btn"]')].map(e => ({
              trail: e.dataset.trail, checked: e.getAttribute('aria-checked') === 'true',
              tabindex: e.getAttribute('tabindex'), role: e.getAttribute('role'),
              text: e.textContent.trim(),
              h: Math.round(e.getBoundingClientRect().height), w: Math.round(e.getBoundingClientRect().width),
              x: Math.round(e.getBoundingClientRect().left), right: Math.round(e.getBoundingClientRect().right),
              top: Math.round(e.getBoundingClientRect().top) }))"""
        )

    def legend(self):
        return self.page.evaluate(
            """() => [...document.querySelectorAll('[data-testid="legend-item"]')].map(e => {
              const name = e.querySelector('.lg-name').textContent, mean = e.querySelector('.lg-mean').textContent;
              return {
                seg: e.dataset.seg, pressed: e.getAttribute('aria-pressed') === 'true',
                name, mean, text: e.textContent.trim(),
                h: Math.round(e.getBoundingClientRect().height), w: Math.round(e.getBoundingClientRect().width),
                x: Math.round(e.getBoundingClientRect().left), right: Math.round(e.getBoundingClientRect().right),
                top: Math.round(e.getBoundingClientRect().top) };
            })"""
        )

    def play_button(self):
        return self.page.evaluate(
            """() => { const b = document.querySelector('[data-testid="play-toggle"]'); return { text: b.textContent.trim(), pressed: b.getAttribute('aria-pressed') === 'true', h: Math.round(b.getBoundingClientRect().height) }; }"""
        )

    def speed(self):
        return self.page.evaluate("() => document.querySelector('[data-testid=\"speed-select\"]').value")

    def tooltip(self):
        return self.page.evaluate(
            """() => { const t = document.querySelector('[data-testid="tooltip"]'); return {
              hidden: t.hidden, text: t.innerText.replace(/\\s+/g, ' ').trim(),
              title: t.querySelector('.tt-title').textContent, l1: t.querySelector('.tt-l1').textContent,
              l2: t.querySelector('.tt-l2').textContent, l3: t.querySelector('.tt-l3').textContent,
              left: parseFloat(t.style.left || 'NaN'), top: parseFloat(t.style.top || 'NaN'),
              x: Math.round(t.getBoundingClientRect().left), y: Math.round(t.getBoundingClientRect().top),
              w: Math.round(t.getBoundingClientRect().width), h: Math.round(t.getBoundingClientRect().height) }; }"""
        )

    def toast(self):
        return self.page.evaluate("() => { const t = document.querySelector('[data-testid=\"toast\"]'); return { hidden: t.hidden, text: t.textContent }; }")

    def link_status(self):
        return self.page.locator('[data-testid="link-status"]').inner_text()

    def export_status(self):
        return self.page.locator('[data-testid="export-status"]').inner_text()

    def table(self):
        return self.page.evaluate(
            """() => { const t = document.querySelector('[data-testid="data-table"]'); const w = document.querySelector('[data-testid="data-table-wrap"]'); const b = document.querySelector('[data-testid="table-toggle"]');
              return { rows: [...t.querySelectorAll('tbody tr')].map(tr => ({ key: tr.dataset.key, cells: [...tr.querySelectorAll('td')].map(td => td.textContent) })),
                headers: [...t.querySelectorAll('thead th')].map(th => th.textContent), scopes: [...t.querySelectorAll('thead th')].map(th => th.getAttribute('scope')),
                hasCaption: !!t.querySelector('caption'), caption: (t.querySelector('caption') || {}).textContent || '',
                hidden: w.hidden, expanded: b.getAttribute('aria-expanded') === 'true', toggleText: b.textContent.trim(),
                wrapScrollW: w.scrollWidth, wrapClientW: w.clientWidth,
                wrapX: Math.round(w.getBoundingClientRect().left), wrapRight: Math.round(w.getBoundingClientRect().right) }; }"""
        )

    def box(self, sel):
        return self.page.evaluate(
            """(s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return {x: Math.round(b.left), y: Math.round(b.top), w: Math.round(b.width), h: Math.round(b.height), right: Math.round(b.right), bottom: Math.round(b.bottom)}; }""",
            sel,
        )

    def focus_styles(self, sel):
        return self.page.evaluate(
            """(s) => { const e = document.querySelector(s); const c = getComputedStyle(e); return {outlineWidth: c.outlineWidth, outlineStyle: c.outlineStyle, outlineColor: c.outlineColor}; }""",
            sel,
        )


def _make_context(browser, **kwargs):
    opts = {"viewport": {"width": 1440, "height": 960}, "offline": True, "accept_downloads": True}
    opts.update(kwargs)
    return browser.new_context(**opts)


def _attach(page):
    errors = []
    page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    return errors


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        yield b
        b.close()


@pytest.fixture
def app(browser):
    ctx = _make_context(browser)
    page = ctx.new_page()
    errors = _attach(page)
    a = App(page, errors).goto()
    yield a
    assert not a.errors, f"页面出现错误：{a.errors}"
    ctx.close()


@pytest.fixture
def clock_app(browser):
    """虚拟时钟：过渡中帧、打断、播放与精确时长断言。"""
    ctx = _make_context(browser)
    page = ctx.new_page()
    errors = _attach(page)
    page.clock.install()
    a = App(page, errors, clock=True).goto()
    page.clock.pause_at(page.evaluate("new Date(Date.now() + 1000).toISOString()"))
    yield a
    assert not a.errors, f"页面出现错误：{a.errors}"
    ctx.close()


@pytest.fixture
def mobile_app(browser):
    ctx = _make_context(browser, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=2)
    page = ctx.new_page()
    errors = _attach(page)
    a = App(page, errors).goto()
    yield a
    assert not a.errors, f"页面出现错误：{a.errors}"
    ctx.close()


@pytest.fixture
def reduced_app(browser):
    """减少动态 + 虚拟时钟：瞬时切换、固定 1200ms/道的播放。"""
    ctx = _make_context(browser, reduced_motion="reduce")
    page = ctx.new_page()
    errors = _attach(page)
    page.clock.install()
    a = App(page, errors, clock=True).goto()
    page.clock.pause_at(page.evaluate("new Date(Date.now() + 1000).toISOString()"))
    yield a
    assert not a.errors, f"页面出现错误：{a.errors}"
    ctx.close()
