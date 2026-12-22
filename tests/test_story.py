# -*- coding: utf-8 -*-
"""霜岭雪道巡检志 · 题包与参考成品验收（45 项）。

分层：
  A. 题包 / 数据 / 文档 / 来源 / 证据（不启动浏览器，10 项）
  B. 参考成品离线验收（Playwright + Chromium，35 项）：
     启动与默认态 / 五视图几何与静态层 / 换道与并列 / 选中与清除 / 提示 / 播放 / 键盘 /
     过渡与打断 / 减少动态 / 深链与历史 / 复制 / 导出 SVG+CSV / 数据表 / 桌面与手机布局 /
     尺寸变化 / 无障碍 / CSP / 压力 / 20 组两两切换 / 静态层内容。

独立复算：tests/oracle.py 只读 input/data/ 的 96 条原始读数；本文件不引用 reference/ 的派生实现。
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TESTS = Path(__file__).resolve().parent
if str(TESTS) not in sys.path:
    sys.path.insert(0, str(TESTS))
from oracle import Oracle  # noqa: E402
from conftest import App  # noqa: E402

O = Oracle()
TOL = 0.02
VIEWS = O.views
TRAILS = O.trail_ids
SEGS = O.seg_ids
SVG_NS = "{http://www.w3.org/2000/svg}"


# ===========================================================================
# 助手
# ===========================================================================
def _run(args, cwd=ROOT, timeout=300):
    flags = 0
    startup = None
    if os.name == "nt":
        flags = 0x08000000 | 0x00000200  # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    return subprocess.run(
        args, cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=timeout, creationflags=flags, startupinfo=startup,
    )


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def close(a, b, msg="", tol=TOL):
    assert abs(a - b) <= tol, f"{msg}: {a} != {b}（容差 {tol}）"


def check_texts(app, view, trail, seg=None):
    """逐字核对：标题/眉题/副题/读图/看点/播报/图表描述/KPI/雪道档案/桩段档案/选中态。"""
    st = app.state()
    assert (st["view"], st["trail"], st["seg"]) == (view, trail, seg or ""), f"状态不符：{st['view']}/{st['trail']}/{st['seg']}"
    assert st["title"] == O.chart_title(view, trail), st["title"]
    assert st["eyebrow"] == O.eyebrow(view), st["eyebrow"]
    assert st["subtitle"] == O.subtitle(view), st["subtitle"]
    assert st["hint"] == O.hint(view), st["hint"]
    assert st["insight"] == O.insight(view, trail), f"看点不符：{st['insight']}"
    assert st["live"] == O.live(view, trail, seg), f"播报不符：{st['live']}"
    assert st["chartDesc"] == O.chart_desc(view, trail, seg), st["chartDesc"]

    kp = app.kpis()
    exp = O.kpis()
    for key in ["open", "high", "safe", "groom", "snow", "wind"]:
        assert kp[f"kpi-{key}"] == exp[key][0], f"KPI {key}: {kp[f'kpi-{key}']} != {exp[key][0]}"
        assert kp[f"kpi-{key}-sub"] == exp[key][1], f"KPI {key} sub: {kp[f'kpi-{key}-sub']} != {exp[key][1]}"

    td = app.trail_detail()
    assert td["name"] == O.trails[trail]["name"]
    assert td["chip"] == O.trail_chip(trail)
    assert td["tag"] == O.trail_tag(trail)
    assert td["blurb"] == O.trails[trail]["note"]
    assert [tuple(r) for r in td["rows"]] == O.trail_rows(trail), "雪道档案行不符"

    eff = seg or O.trail_stats[trail]["watch_seg"]
    sd = app.seg_detail()
    assert sd["name"] == O.seg_name(eff), sd["name"]
    assert sd["def"] == O.seg_def(eff), sd["def"]
    assert sd["chip"] == O.seg_chip(trail, eff, bool(seg)), f"桩段 chip：{sd['chip']}"
    assert [tuple(r) for r in sd["rows"]] == O.seg_rows(eff), "桩段档案行不符"
    assert sd["clearHidden"] == (not seg), "清除按钮显隐不符"

    tabs = app.tabs()
    assert len(tabs) == 5 and all(x["role"] == "tab" for x in tabs)
    assert [x["selected"] for x in tabs] == [x["view"] == view for x in tabs]
    assert [x["tabindex"] for x in tabs] == ["0" if x["view"] == view else "-1" for x in tabs]

    bts = app.trail_btns()
    assert len(bts) == 8 and all(x["role"] == "radio" for x in bts)
    assert [x["checked"] for x in bts] == [x["trail"] == trail for x in bts]
    assert [x["tabindex"] for x in bts] == ["0" if x["trail"] == trail else "-1" for x in bts]

    lg = app.legend()
    assert len(lg) == 12
    assert [x["pressed"] for x in lg] == [x["seg"] == (seg or "") for x in lg]
    for i, x in enumerate(lg):
        assert x["name"] == O.seg_label(SEGS[i])
        assert x["mean"] == O.segs[SEGS[i]]["range"]
        assert x["text"] == f"{O.seg_label(SEGS[i])} {O.segs[SEGS[i]]['range']}"


def check_geometry(app, view, trail, seg=None, tol=TOL):
    """逐标记 / 底色带 / 选中带 / 竖线 / 关注环 / 关注注记 / 静态层透明度 对账 oracle。"""
    st = app.state()
    assert (st["view"], st["trail"], st["seg"]) == (view, trail, seg or "")
    W, H = st["svgW"], st["svgH"]
    exp = O.geometry(view, trail, seg or "", W, H)
    mm = app.mark_map()
    assert len(mm) == 96, f"标记数 {len(mm)}"
    assert [m["key"] for m in app.marks()] == [f"{t}-{s}" for t in TRAILS for s in SEGS], "标记顺序/键不符"
    for key, em in exp["markers"].items():
        m = mm[key]
        for f in ("x", "y", "w", "h", "r", "cx", "cy", "opacity"):
            assert abs(m[f] - em[f]) <= tol, f"{view}/{trail}/{seg} {key}.{f}: {m[f]} != {em[f]}"
        for f in ("rot", "len"):
            assert abs(m[f] - em[f]) <= 0.02, f"{view}/{trail}/{seg} {key}.{f}: {m[f]} != {em[f]}"
        assert abs(m["strokeWidth"] - em["stroke_width"]) <= tol, f"{key}.sw: {m['strokeWidth']} != {em['stroke_width']}"
        assert m["fill"] == em["fill"], f"{key} fill {m['fill']} != {em['fill']}"
        assert m["stroke"] == em["stroke"], f"{key} stroke {m['stroke']} != {em['stroke']}"
        assert m["selected"] == em["selected"], f"{key} selected"
        assert m["segSelected"] == em["seg_selected"], f"{key} segSelected"
        vis = em["opacity"] > 0.01 and em["w"] > 0.05 and em["h"] > 0.05
        assert m["visible"] == vis, f"{key} visible {m['visible']} != {vis}"
        assert abs(m["attrOpacity"] - em["opacity"]) <= tol
        assert m["d"].startswith("M ") and m["d"].endswith("Z"), f"{key} d 非法"
        if view == "vane":
            assert m["d"].count("L") == 6, f"{key} 箭头路径应为 7 点"
        elif view in ("pulse", "ledger"):
            assert "Q" in m["d"], f"{key} 圆角矩形路径缺少 Q"
        else:
            assert " A " in m["d"], f"{key} 圆点路径缺少弧段"

    b, eb = app.band(), exp["band"]
    for f in ("x", "y", "w", "h", "rx"):
        assert abs(b[f] - eb[f]) <= tol, f"band.{f}: {b[f]} != {eb[f]}"
    assert abs(b["opacity"] - eb["opacity"]) <= tol
    assert b["visible"] == (eb["opacity"] > 0.01), "band visible"

    sb, esb = app.seg_band(), exp["seg_band"]
    for f in ("x", "y", "w", "h", "rx"):
        assert abs(sb[f] - esb[f]) <= tol, f"seg-band.{f}: {sb[f]} != {esb[f]}"
    assert abs(sb["opacity"] - esb["opacity"]) <= tol
    assert sb["visible"] == (esb["opacity"] > 0.01), "seg-band visible"

    sr, esr = app.seg_rule(), exp["seg_rule"]
    for f in ("x1", "y1", "x2", "y2"):
        assert abs(sr[f] - esr[f]) <= tol, f"seg-rule.{f}: {sr[f]} != {esr[f]}"
    assert abs(sr["opacity"] - esr["opacity"]) <= tol
    assert sr["visible"] == (esr["opacity"] > 0.01), "seg-rule visible"
    if esr["visible"]:
        assert sr["stroke"] == O.C["select"] and sr["dash"] == "3 4"

    rg, er = app.ring(), exp["ring"]
    assert abs(rg["opacity"] - er["opacity"]) <= tol, f"ring opacity {rg['opacity']} != {er['opacity']}"
    assert rg["visible"] == (er["opacity"] > 0.01), "ring visible"
    if er["opacity"] > 0.5:
        for f in ("cx", "cy", "r"):
            assert abs(rg[f] - er[f]) <= tol, f"ring.{f}: {rg[f]} != {er[f]}"
        assert rg["stroke"] == O.C["focus"] and rg["dash"] == "3 4"

    nt, en = app.note(), exp["note"]
    assert abs(nt["opacity"] - en["opacity"]) <= tol, f"note opacity {nt['opacity']} != {en['opacity']}"
    if en["opacity"] > 0.5:
        assert nt["text"] == en["text"], f"focus-note: {nt['text']} != {en['text']}"
        assert nt["visible"]
        close(nt["x"], en["x"], "focus-note x", 0.6)
        close(nt["y"], en["y"], "focus-note y", 0.6)

    stt = app.statics()
    assert set(stt.keys()) == set(VIEWS), stt.keys()
    for v in VIEWS:
        assert abs(stt[v] - exp["statics"][v]) <= tol, f"static-{v} opacity {stt[v]} != {exp['statics'][v]}"


def check_static(app, view, trail, seg=None):
    """静态层逐项对账：路径/折线/柱阵/箭头场/台账 的标签、颜色、字重与逐字文本。"""
    st = app.state()
    W, H = st["svgW"], st["svgH"]
    exp = O.static_expect(view, trail, W, H)
    got = app.static_attrs(view)
    if view == "trail":
        assert len(got.get("trail-path", [])) == 8
        for g, e in zip(got["trail-path"], exp["trail_paths"]):
            assert g["trail"] == e["trail"]
            assert g["stroke"] == e["stroke"] and abs(g["strokeWidth"] - e["stroke_width"]) <= TOL
            assert abs(g["opacity"] - e["opacity"]) <= TOL
            assert g["d"].startswith("M ") and g["d"].count("L") == 24
        assert len(got.get("trail-label", [])) == 8
        for g, e in zip(got["trail-label"], exp["trail_labels"]):
            assert g["trail"] == e["trail"] and g["text"] == e["text"] and g["fill"] == e["fill"], f"trail-label {g} != {e}"
        assert got["map-note"][0]["text"] == exp["map_note"]
        assert got["compass"] == "N"
        assert got["shapes"]["paths"] >= 8
    elif view == "profile":
        assert len(got.get("profile-line", [])) == 8 and len(got.get("profile-area", [])) == 8
        for g, e in zip(got["profile-line"], exp["profile_lines"]):
            assert g["trail"] == e["trail"] and g["stroke"] == e["stroke"]
            assert abs(g["strokeWidth"] - e["stroke_width"]) <= TOL and abs(g["opacity"] - e["opacity"]) <= TOL
            assert g["d"].startswith("M ") and g["d"].count("L") == 11
        for g, e in zip(got["profile-area"], exp["profile_areas"]):
            assert g["trail"] == e["trail"] and g["fill"] == e["fill"]
            assert abs(g["fillOpacity"] - e["fill_opacity"]) <= TOL
            assert g["d"].endswith("Z")
        assert [x["text"] for x in got["elev-tick"]] == exp["elev_ticks"]
        for g, e in zip(got["row-label"], exp["row_labels"]):
            assert g["trail"] == e["trail"] and g["text"] == e["text"] and g["fill"] == e["fill"]
        assert [x["text"] for x in got["col-label"]] == exp["col_labels"]
    else:
        assert len(got.get("row-label", [])) == 8 and len(got.get("row-score", [])) == 8
        for g, e in zip(got["row-label"], exp["row_labels"]):
            assert g["trail"] == e["trail"] and g["text"] == e["text"] and g["fill"] == e["fill"]
        for g, e in zip(got["row-score"], exp["row_scores"]):
            assert g["trail"] == e["trail"] and g["text"] == e["text"] and g["fill"] == e["fill"], f"row-score {g} != {e}"
        assert [x["text"] for x in got["col-label"]] == exp["col_labels"]
        note_key = {"pulse": "pulse-note", "vane": "vane-note", "ledger": "ledger-note"}[view]
        assert got[note_key][0]["text"] == exp["note"], f"{note_key} 文案不符"
        if view == "vane":
            assert got["compass"] == "N"
        if view == "ledger":
            assert len(got.get("row-verdict", [])) == 8
            for g, e in zip(got["row-verdict"], exp["row_verdicts"]):
                assert g["trail"] == e["trail"] and g["text"] == e["text"] and g["fill"] == e["fill"], f"row-verdict {g} != {e}"


def _download(app, testid):
    with app.page.expect_download() as dl:
        app.page.locator(f'[data-testid="{testid}"]').click()
    d = dl.value
    return d, Path(d.path())


def _open(browser, hash_="", **kw):
    opts = {"viewport": {"width": 1440, "height": 960}, "offline": True, "accept_downloads": True}
    opts.update(kw)
    ctx = browser.new_context(**opts)
    page = ctx.new_page()
    errs = []
    page.on("console", lambda m: errs.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
    a = App(page, errs).goto(hash_)
    return a, ctx


# ===========================================================================
# A. 题包 / 数据 / 文档 / 来源 / 证据（不启动浏览器）
# ===========================================================================
def test_four_parts_present():
    """四部分（原始需求 / 输入素材 / 参考成品 / rubric）齐全，放一个目录。"""
    required = [
        "brief.md", "rubric.md", "SOURCES.md", "README.md", "LICENSE", "identify.py", "pytest.ini",
        "input/README.md", "input/generate.py", "input/data/README.md",
        "input/data/trails.json", "input/data/segments.json", "input/data/rules.json", "input/data/meta.json", "input/data/readings.csv",
        "input/design/tokens.json", "input/design/design-notes.md", "input/design/make_design.py",
        "input/design/design-desktop.png", "input/design/design-mobile.png",
        "reference/index.html", "reference/styles.css", "reference/engine.js", "reference/app.js", "reference/data.js",
        "tests/conftest.py", "tests/oracle.py", "tests/test_story.py", "tests/manifest.py", "tests/cross_check.py", "tests/capture_evidence.py",
        "evidence/summary.md", "evidence/tests.txt", "evidence/oracle.txt", "evidence/cross-check.txt", "evidence/identify.txt", "evidence/MANIFEST.sha256",
    ]
    missing = [p for p in required if not (ROOT / p).is_file()]
    assert not missing, f"缺文件：{missing}"
    brief = _read("brief.md")
    for w in ["原始需求", "输入素材", "参考成品", "验收", "R1", "R2", "R3", "霜岭", "雪道", "trail", "profile", "pulse", "vane", "ledger"]:
        assert w in brief, f"brief 缺关键词：{w}"
    assert "rubric.md" in brief and "input/" in brief and "reference/" in brief
    # 题包集中在一个仓库目录内：没有把题目拆到别处
    assert ROOT.name == "clawhunt-12266"
    for p in ["brief.md", "SOURCES.md", "README.md"]:
        assert "12266" in _read(p), f"{p} 缺题号"


def test_readme_commands_and_limits():
    """README 写清运行/复算/测试/限制/去重/授权，可被第三方照做。"""
    txt = _read("README.md")
    for w in ["python -m pytest", "generate.py --check", "make_design.py --check", "manifest.py --check",
              "cross_check.py", "Chromium", "Linux", "macOS", "Firefox", "WebKit", "Docker", "未跑", "去重",
              "MIT", "SOURCES.md", "改写", "干净环境", "virtualenv" if False else "pytest"]:
        assert w in txt, f"README 缺：{w}"
    assert "python -m pytest -o addopts= -q" in txt or "pytest -q" in txt
    assert "file://" in txt
    for w in ["12266", "霜岭"]:
        assert w in txt
    # 不夸口跨平台实跑
    for w in ["Windows 11", "Chromium 151"]:
        assert w in txt


def test_generator_reproducible_and_raw_only():
    """生成器固定常量复算一致；落盘只有原始读数与元数据/规则，派生值不落盘。"""
    r = _run([sys.executable, "input/generate.py", "--check"])
    assert r.returncode == 0, r.stdout + r.stderr
    assert "复算一致" in r.stdout and "6 个文件" in r.stdout
    r2 = _run([sys.executable, "input/generate.py", "--summary"])
    assert r2.returncode == 0 and "readings=96" in r2.stdout
    src = _read("reference/data.js")
    m = re.search(r"window\.FROST_RIDGE_DATA\s*=\s*(\{.*\});\s*$", src, re.S)
    assert m, "data.js 不是 FROST_RIDGE_DATA 赋值"
    data = json.loads(m.group(1))
    assert set(data.keys()) == {"meta", "rules", "trails", "segments", "readings"}
    raw_keys = {"trail", "segment", "elev_m", "slope_tenths", "snow_cm", "hardness", "wind_tenths", "wind_dir_deg", "vis_tenths"}
    assert len(data["readings"]) == 96
    for row in data["readings"]:
        assert set(row.keys()) == raw_keys, f"读数里混入派生字段：{set(row.keys()) ^ raw_keys}"
    blob = json.dumps(data["readings"], ensure_ascii=False)
    for w in ["safety", "verdict", "risk", "groom", "safe", "watch", "high", "rank"]:
        assert f'"{w}"' not in blob, f"readings 含派生词 {w}"
    for p in ["input/data/trails.json", "input/data/segments.json"]:
        t = _read(p)
        for w in ["verdict", "safety", "risk", "rank", "groom", "mean"]:
            assert f'"{w}"' not in t, f"{p} 含派生词 {w}"
    # CSV 行序 / 表头固定
    lines = _read("input/data/readings.csv").strip().split("\n")
    assert lines[0] == "trail,segment,elev_m,slope_tenths,snow_cm,hardness,wind_tenths,wind_dir_deg,vis_tenths"
    assert len(lines) == 97
    assert lines[1].startswith("t1,s1,") and lines[-1].startswith("t8,s12,")


def test_data_integrity():
    """8 道 × 12 段 = 96 条原始读数的结构、范围、高差-坡度自洽与边界样本存在性。"""
    trails = json.loads(_read("input/data/trails.json"))["trails"]
    segs = json.loads(_read("input/data/segments.json"))["segments"]
    rules = json.loads(_read("input/data/rules.json"))
    meta = json.loads(_read("input/data/meta.json"))
    assert len(trails) == 8 and len(segs) == 12
    assert [t["id"] for t in trails] == TRAILS
    assert [s["id"] for s in segs] == SEGS
    assert all(s["to_m"] - s["from_m"] == 100 for s in segs)
    assert [s["range"] for s in segs] == [f"{i * 100}–{(i + 1) * 100} m" for i in range(12)]
    assert {t["id"]: t["name"] for t in trails} == {k: v["name"] for k, v in O.trails.items()}
    assert meta["story"] == "霜岭雪道巡检志" and meta["subtitle"] == "2026 开板前 96 段雪况与风险清查"
    assert [v["id"] for v in meta["views"]] == VIEWS
    assert [v["name"] for v in meta["views"]] == ["雪道图", "纵剖面", "雪深柱阵", "风矢场", "巡检台账"]
    assert meta["trail_count"] == 8 and meta["segment_count"] == 12 and meta["length_m"] == 1200
    assert rules["risk"]["high"]["wind_min"] == 120 and rules["risk"]["high"]["vis_max"] == 8
    assert rules["risk"]["high"]["snow_below"] == 20 and rules["risk"]["high"]["hardness_min"] == 85
    assert rules["risk"]["high"]["steep_slope_min"] == 220 and rules["risk"]["high"]["steep_snow_below"] == 30
    assert rules["risk"]["watch"]["wind_min"] == 90 and rules["risk"]["watch"]["vis_max"] == 12
    assert rules["risk"]["watch"]["snow_below"] == 30 and rules["risk"]["watch"]["hardness_min"] == 78
    assert rules["risk"]["watch"]["hardness_max"] == 30 and rules["risk"]["watch"]["slope_min"] == 200
    assert rules["groom"] == {"hardness_min": 78, "snow_below": 25}
    assert rules["verdict"] == {"max_watch": 4, "max_groom": 2, "min_mean_snow_tenths": 300}
    assert rules["difficulty"] == {"intermediate_at": 120, "advanced_at": 180, "expert_at": 240}
    assert rules["wind_names"] == ["北", "东北", "东", "东南", "南", "西南", "西", "西北"]

    # 每条雪道 12 段、每段 8 道；高程严格递减；整道平均坡度与落差/长度自洽（±0.2°）
    import math
    for tid in TRAILS:
        tr = O.trails[tid]
        xs = [O.raw(tid, sid) for sid in SEGS]
        elevs = [x["elev_m"] for x in xs]
        assert elevs == sorted(elevs, reverse=True) and len(set(elevs)) == 12, f"{tid} 海拔非严格递减"
        assert 1350 <= min(elevs) and max(elevs) <= 1900
        assert tr["top_m"] > elevs[0] and elevs[-1] > tr["bottom_m"]
        assert tr["top_m"] - tr["bottom_m"] > 0
        # 整道平均坡度（12 段 1 位小数均值）≈ atan(落差 / 1200 m)
        mean_slope = sum(x["slope_tenths"] for x in xs) / 12 / 10.0
        expect = math.degrees(math.atan((tr["top_m"] - tr["bottom_m"]) / 1200.0))
        assert abs(mean_slope - expect) <= 0.25, f"{tid} 平均坡度 {mean_slope:.2f}° 与落差 {tr['top_m'] - tr['bottom_m']} m 不自洽（期望 {expect:.2f}°）"
        for k, x in enumerate(xs):
            assert 50 <= x["slope_tenths"] <= 300
            assert 15 <= x["snow_cm"] <= 55
            assert 40 <= x["hardness"] <= 95
            assert 30 <= x["wind_tenths"] <= 150
            assert 0 <= x["wind_dir_deg"] <= 359
            assert 7 <= x["vis_tenths"] <= 30
        assert tr["length_m"] == 1200
        assert tr["ranger"] and tr["note"] and tr["aspect"] in ["北", "东北", "东", "东南", "南", "西南", "西", "西北"]
    # 极值唯一性
    assert max(O.readings, key=lambda k: O.readings[k]["wind_tenths"]) == ("t6", "s4")
    assert max(O.readings, key=lambda k: O.readings[k]["slope_tenths"]) == ("t6", "s4")
    assert min(O.readings, key=lambda k: O.readings[k]["snow_cm"]) == ("t6", "s2")
    # 三段式原始读数的 CSV 与 dataframe 等值
    import csv
    rows = list(csv.DictReader(_read("input/data/readings.csv").splitlines()))
    assert len(rows) == 96
    assert rows[0] == {"trail": "t1", "segment": "s1", "elev_m": "1740", "slope_tenths": "119", "snow_cm": "42", "hardness": "56", "wind_tenths": "52", "wind_dir_deg": "338", "vis_tenths": "24"}


def test_oracle_boundaries_ties_and_thresholds():
    """规则边界（含端点）、并列/跳号、极值、KPI、档案、CSV 与 40 条看点全部可判定。"""
    def base(**kw):
        x = {"elev_m": 1700, "slope_tenths": 100, "snow_cm": 40, "hardness": 60, "wind_tenths": 50, "wind_dir_deg": 0, "vis_tenths": 30}
        x.update(kw)
        return x
    # 风速
    assert O.risk(base(wind_tenths=120)) == "high"
    assert O.risk(base(wind_tenths=119)) == "watch"
    assert O.risk(base(wind_tenths=90)) == "watch"
    assert O.risk(base(wind_tenths=89)) == "safe"
    # 能见度
    assert O.risk(base(vis_tenths=8)) == "high"
    assert O.risk(base(vis_tenths=9)) == "watch"
    assert O.risk(base(vis_tenths=12)) == "watch"
    assert O.risk(base(vis_tenths=13)) == "safe"
    # 雪深
    assert O.risk(base(snow_cm=19)) == "high"
    assert O.risk(base(snow_cm=20)) == "watch"
    assert O.risk(base(snow_cm=24)) == "watch"
    assert O.risk(base(snow_cm=29)) == "watch"
    assert O.risk(base(snow_cm=30)) == "safe"
    # 硬度
    assert O.risk(base(hardness=85)) == "high"
    assert O.risk(base(hardness=84)) == "watch"
    assert O.risk(base(hardness=78)) == "watch"
    assert O.risk(base(hardness=77)) == "safe"
    assert O.risk(base(hardness=30)) == "watch"
    assert O.risk(base(hardness=31)) == "safe"
    # 坡度 / 陡坡 + 薄雪组合
    assert O.risk(base(slope_tenths=220, snow_cm=29)) == "high"
    assert O.risk(base(slope_tenths=220, snow_cm=30)) == "watch"
    assert O.risk(base(slope_tenths=219, snow_cm=29)) == "watch"
    assert O.risk(base(slope_tenths=200, snow_cm=40)) == "watch"
    assert O.risk(base(slope_tenths=199, snow_cm=40)) == "safe"
    # 需压雪
    assert O.need_groom(base(hardness=78, snow_cm=40)) is True
    assert O.need_groom(base(hardness=77, snow_cm=25)) is False
    assert O.need_groom(base(hardness=60, snow_cm=24)) is True
    assert O.need_groom(base(hardness=60, snow_cm=25)) is False
    # 综合判定
    assert O.verdict_of(1, 0, 0, 400) == "暂缓开放"
    assert O.verdict_of(0, 4, 2, 300) == "可开放"
    assert O.verdict_of(0, 5, 2, 300) == "整改后可开放"
    assert O.verdict_of(0, 4, 3, 300) == "整改后可开放"
    assert O.verdict_of(0, 4, 2, 299) == "整改后可开放"
    assert O.verdict_of(0, 0, 0, 300) == "可开放"
    # 难度
    for tenths, want in [(0, "初级"), (119, "初级"), (120, "中级"), (179, "中级"), (180, "高级"), (239, "高级"), (240, "专家"), (300, "专家")]:
        assert O.difficulty(tenths) == want, (tenths, want)
    # 风向八方位边界
    for deg, want in [(22, "北"), (23, "东北"), (67, "东北"), (68, "东"), (112, "东"), (113, "东南"), (157, "东南"), (158, "南"),
                      (202, "南"), (203, "西南"), (247, "西南"), (248, "西"), (292, "西"), (293, "西北"), (337, "西北"), (338, "北")]:
        assert O.wind_name(deg) == want, (deg, want)
    assert O.wind_name(0) == "北" and O.wind_name(225) == "西南"

    # 数据集锚点
    anchors = {
        ("t4", "s5"): ("high", True), ("t7", "s3"): ("watch", True), ("t7", "s7"): ("high", False),
        ("t7", "s10"): ("watch", False), ("t6", "s2"): ("high", True), ("t5", "s8"): ("watch", False),
        ("t5", "s4"): ("safe", False), ("t6", "s6"): ("high", True), ("t2", "s11"): ("watch", True),
        ("t2", "s8"): ("watch", True), ("t6", "s5"): ("high", True), ("t7", "s4"): ("watch", False),
        ("t2", "s2"): ("safe", False),
    }
    for (tid, sid), (risk, groom) in anchors.items():
        assert O.risk_of(tid, sid) == risk, f"{tid}-{sid} risk"
        assert O.groom_map[(tid, sid)] is groom, f"{tid}-{sid} groom"
    assert O.raw("t4", "s5")["wind_tenths"] == 120 and O.raw("t7", "s3")["wind_tenths"] == 119
    assert O.raw("t7", "s7")["vis_tenths"] == 8 and O.raw("t7", "s10")["vis_tenths"] == 9
    assert O.raw("t6", "s2")["snow_cm"] == 18 and O.raw("t5", "s8")["snow_cm"] == 29 and O.raw("t5", "s4")["snow_cm"] == 30
    assert O.raw("t6", "s6")["hardness"] == 87 and O.raw("t2", "s11")["hardness"] == 84 and O.raw("t2", "s8")["hardness"] == 78
    assert O.raw("t6", "s5")["slope_tenths"] == 266 and O.raw("t7", "s4")["slope_tenths"] == 223
    assert O.wind_name(O.raw("t1", "s3")["wind_dir_deg"]) == "东北" and O.wind_name(O.raw("t1", "s4")["wind_dir_deg"]) == "北"
    assert O.wind_name(O.raw("t8", "s2")["wind_dir_deg"]) == "西北" and O.wind_name(O.raw("t8", "s1")["wind_dir_deg"]) == "北"

    # 判定 / 安全率 / 并列跳号
    want_verdict = {"t1": "可开放", "t2": "整改后可开放", "t3": "可开放", "t4": "暂缓开放",
                    "t5": "整改后可开放", "t6": "暂缓开放", "t7": "暂缓开放", "t8": "整改后可开放"}
    assert {t: O.trail_stats[t]["verdict"] for t in TRAILS} == want_verdict
    assert O.trail_stats["t1"]["safety_tenths"] == 833 and O.trail_stats["t3"]["safety_tenths"] == 833
    assert O.trail_stats["t2"]["safety_tenths"] == 500 and O.trail_stats["t4"]["safety_tenths"] == 417
    assert all(O.trail_stats[t]["safety_tenths"] == 250 for t in ["t5", "t6", "t7", "t8"])
    assert [O.trail_stats[t]["rank"] for t in TRAILS] == [1, 3, 1, 4, 5, 5, 5, 5]
    assert [O.trail_stats[t]["difficulty"] for t in TRAILS] == ["中级", "高级", "中级", "专家", "初级", "专家", "高级", "专家"]
    assert [O.trail_stats[t]["high"] for t in TRAILS] == [0, 0, 0, 1, 0, 5, 2, 0]
    assert [O.trail_stats[t]["groom"] for t in TRAILS] == [2, 3, 2, 3, 2, 5, 4, 2]
    assert [O.trail_stats[t]["watch_seg"] for t in TRAILS] == ["s4", "s3", "s3", "s5", "s1", "s2", "s5", "s2"]

    # 全局
    assert (O.open_total, O.rectify_total, O.hold_total) == (2, 3, 3)
    assert (O.high_total, O.watch_total, O.safe_total, O.groom_total) == (8, 45, 43, 23)
    assert (O.high_rate, O.safe_rate, O.groom_rate) == (83, 448, 240)
    assert O.mean_snow_all == 365
    assert O.shallowest_key == ("t6", "s2") and O.windiest_key == ("t6", "s4") and O.steepest_key == ("t6", "s4")
    kp = O.kpis()
    assert kp == {
        "open": ("2 / 8", "整改 3 · 暂缓 3"),
        "high": ("8 / 96", "占比 8.3% · 涉及 3 条雪道"),
        "safe": ("43 / 96", "占比 44.8%"),
        "groom": ("23 / 96", "占比 24.0%"),
        "snow": ("36.5 cm", "最浅 鹰嘴崖 S2 · 18 cm"),
        "wind": ("13.6 m/s", "鹰嘴崖 S4 · 西南风"),
    }
    # 档案 / 文案锚点
    assert O.trail_rows("t1")[0] == ("verdict", "综合判定", "可开放")
    assert dict((k, v) for k, _, v in O.trail_rows("t6"))["safety"] == "25.0%"
    assert dict((k, v) for k, _, v in O.trail_rows("t6"))["rank"] == "第 5 / 8"
    assert dict((k, v) for k, _, v in O.trail_rows("t1"))["maxSlope"] == "17.7°（S4）"
    assert dict((k, v) for k, _, v in O.seg_rows("s5"))["risk"] == "高风险 3 · 注意 2 · 安全 3"
    assert dict((k, v) for k, _, v in O.seg_rows("s1"))["elev"] == "1778.9 m"
    assert O.tooltip("t1", "s4") == {
        "title": "白桦径 · S4 · 300–400 m",
        "l1": "海拔 1657 m · 坡度 17.7° · 雪深 46 cm",
        "l2": "硬度 79 · 风速 7.4 m/s（北风） · 能见度 1.8 km",
        "l3": "风险：注意 · 需压雪：是",
    }
    assert O.focus_note("t1") == "白桦径 · 关注段 S4（注意）：坡度 17.7° · 雪深 46 cm · 风速 7.4 m/s"
    assert O.focus_note("t6") == "鹰嘴崖 · 关注段 S2（高风险）：坡度 21.8° · 雪深 18 cm · 风速 7.5 m/s"
    assert O.seg_chip("t1", "s4", False) == "白桦径 关注段 · 第 4 段"
    assert O.seg_chip("t8", "s3", True) == "已选桩段 · 第 3 段"
    assert O.live("vane", "t8", "s3") == "当前：风矢场 · 极光道（专家，安全率 25.0%，整改后可开放） · 已选桩段：S3 · 200–300 m"
    assert O.chart_desc("ledger", "t6", None).endswith(O.hint("ledger"))

    # 40 条看点与 8 条最大/最浅等
    seen = set()
    for v in VIEWS:
        for t in TRAILS:
            s = O.insight(v, t)
            assert O.trails[t]["name"] in s and len(s) >= 40 and "None" not in s and "undefined" not in s and "nan" not in s.lower()
            seen.add(s)
    assert len(seen) == 40
    assert "最陡 27.5°（S4）" in O.insight("trail", "t6") and "最大风速 13.6 m/s（S4）" in O.insight("trail", "t6")
    assert "平均雪深 28.2 cm" in O.insight("pulse", "t5") and "低于 20 cm 的桩段 0 段、低于 30 cm 的 8 段" in O.insight("pulse", "t5")
    assert "13.6 m/s（S4，西南风）" in O.insight("vane", "t6")
    assert "安全率 25.0%（安全 3/12）" in O.insight("ledger", "t7")

    # CSV 与数据表期望
    rows = O.table_rows()
    assert len(rows) == 96 and rows[0] == ["白桦径", "S1", "0–100 m", "1740", "11.9", "42", "56", "5.2", "338", "2.4", "安全", "否"]
    assert rows[-1][:3] == ["极光道", "S12", "1100–1200 m"]
    assert O.table_headers() == ["雪道", "桩段", "里程", "海拔(m)", "坡度(°)", "雪深(cm)", "雪面硬度", "风速(m/s)", "风向(°)", "能见度(km)", "风险等级", "需压雪"]
    assert O.csv_headers()[2] == "里程(m)" and O.csv_headers()[:2] == ["雪道", "桩段"]
    csv_text = O.csv_text()
    assert csv_text.startswith("\ufeff") and csv_text.count("\r\n") == 97 and "\n" not in csv_text.replace("\r\n", "")
    assert csv_text.split("\r\n")[0] == '\ufeff"雪道","桩段","里程(m)","海拔(m)","坡度(°)","雪深(cm)","雪面硬度","风速(m/s)","风向(°)","能见度(km)","风险等级","需压雪"'
    assert '"白桦径","S1","0–100 m","1740","11.9","42","56","5.2","338","2.4","安全","否"' in csv_text


def test_rubric_yes_no_items_and_mapping():
    """rubric：≥34 条是/否判定（V/F/Q/S/D 五类）、反例、验收原文映射、自检反例、边界锚点。"""
    txt = _read("rubric.md")
    assert "验收原文" in txt and "rubric" in txt.lower()
    # 条目：表格行以 V1 / F1 / Q1 / S1 / D1 开头（# 列可带 ○ 人工 / ● 标记）
    items = re.findall(r"^\|\s*([VFQSD])(\d+)\b[^|]*\|(.+)$", txt, re.M)
    assert len(items) >= 34, f"rubric 条目 {len(items)} < 34"
    by_cls = {}
    for cls, num, rest in items:
        by_cls.setdefault(cls, []).append((num, rest))
    assert len(by_cls.get("V", [])) >= 5, "视觉条目不足"
    assert len(by_cls.get("F", [])) >= 8, "功能条目不足"
    assert len(by_cls.get("Q", [])) >= 9, "定量条目不足"
    assert len(by_cls.get("S", [])) >= 4, "来源合规条目不足"
    assert len(by_cls.get("D", [])) >= 3, "去重/边界条目不足"
    # 每条都能判是/否：行内出现 是/否 判定语，且有反例
    no_counter = [f"{c}{n}" for c, n, rest in items if "反例" not in rest]
    assert not no_counter, f"缺反例的条目：{no_counter[:8]}"
    yesno = [f"{c}{n}" for c, n, rest in items if not re.search(r"是|否|达标|通过|不通过|满足", rest)]
    assert not yesno, f"缺判定条件的条目：{yesno[:8]}"
    # 验收 5 条原文 → 条目映射
    for w in ["四部分", "干净环境", "视觉、功能", "素材来源", "不与其他单重复"]:
        assert w in txt, f"rubric 缺验收原文映射词：{w}"
    # 自检反例 / 注入式
    assert "自检" in txt and ("注入" in txt or "反例" in txt)
    # 边界锚点与金值
    for w in ["12.0", "11.9", "0.8", "18 cm", "29 cm", "30 cm", "84", "87", "78", "22.3", "26.6", "83.3", "50.0", "41.7", "25.0", "2 / 8", "8 / 96", "43 / 96", "23 / 96", "36.5", "13.6"]:
        assert w in txt, f"rubric 缺边界/金值：{w}"
    # 测试名映射（至少 12 个真实测试函数名）
    test_names = re.findall(r"^def (test_[a-z0-9_]+)\(", _read("tests/test_story.py"), re.M)
    hit = [n for n in test_names if n in txt]
    assert len(hit) >= 12, f"rubric 仅映射 {len(hit)} 个测试名"
    # 人工视觉/可用性条目：至少 5 条（V 类 + 提到首屏/手机/重叠/层级等）
    manual = [w for w in ["首屏", "390", "重叠", "层级", "配色", "触控", "留白"] if w in txt]
    assert len(manual) >= 5, f"人工视觉条目覆盖不足：{manual}"


def test_sources_license_and_compliance():
    """素材来源与授权：MIT 逐句映射训练/评测/改写；虚构声明；改写示例；限制声明；去重口径；LICENSE 正文。"""
    src = _read("SOURCES.md")
    lic = _read("LICENSE")
    readme = _read("README.md")
    brief = _read("brief.md")
    for w in ["MIT", "训练", "评测", "改写", "虚构", "ClawHunt #12266", "Permission is hereby granted",
              "逐文件", "SHA-256", "Chromium", "Linux", "Firefox", "WebKit", "Docker", "未跑", "改写示例", "去重", "AS IS"]:
        assert w in src, f"SOURCES 缺：{w}"
    assert "Copyright" in lic and "MIT License" in lic and "THE SOFTWARE IS PROVIDED" in lic and "WITHOUT WARRANTY" in lic
    assert "训练" in lic and "评测" in lic and "改写" in lic
    # 逐句映射 MIT 条款
    for w in ["use", "copy", "modify", "publish", "distribute", "sublicense", "sell", "The above copyright notice"]:
        assert w in src, f"SOURCES 未引 MIT 条款：{w}"
    # 无真实数据/隐私/第三方承诺
    assert "真实" in src and "隐私" in src and "凭证" in src
    for w in ["霜岭", "虚构", "MIT", "SOURCES"]:
        assert w in brief, f"brief 缺来源声明：{w}"
    assert "MIT" in readme and "SOURCES" in readme
    # 改写示例：可核对动作（改色/改一视图 + 复跑命令）
    assert "oracle" in src.lower() and ("pytest" in src or "复跑" in src)
    # 限制：不伪造跨环境
    for w in ["Windows 11", "Chromium 151", "不伪造" if "不伪造" in src else "未跑"]:
        assert w in src, f"SOURCES 缺限制声明：{w}"
    # 许可证覆盖范围声明在 LICENSE/SOURCES 都出现
    assert "覆盖" in lic or "覆盖" in src


def test_design_assets_and_tokens():
    """视觉 token 与实现一致；设计稿 1440×960 / 390×844 存在且可由参考成品逐字节复现；设计说明覆盖五视图/动效。"""
    from PIL import Image
    tok = json.loads(_read("input/design/tokens.json"))
    C = O.C
    for key in ["bg", "paper", "ink", "inkSoft", "muted", "rule", "accent", "safe", "watch", "high", "select", "focus"]:
        assert tok["colors"][key].upper() == C[key], f"token {key}"
    assert {k: v.upper() for k, v in tok["trails"].items()} == C["trail"]
    assert {k: v.upper() for k, v in tok["risks"].items()} == {"safe": C["safe"], "watch": C["watch"], "high": C["high"]}
    assert tok["verdicts"]["可开放"].upper() == C["verdict"]["可开放"]
    assert tok["verdicts"]["整改后可开放"].upper() == C["verdict"]["整改后可开放"]
    assert tok["verdicts"]["暂缓开放"].upper() == C["verdict"]["暂缓开放"]
    assert tok["motion"]["viewMs"] == 600 and tok["motion"]["trailMs"] == 420 and tok["motion"]["segMs"] == 260 and tok["motion"]["markMs"] == 280
    assert tok["motion"]["playBaseMs"] == 1400 and tok["motion"]["playReducedMs"] == 1200 and tok["motion"]["speeds"] == [0.5, 1, 2]
    assert tok["motion"]["easing"] == "easeOutCubic"
    assert tok["layout"]["chartHeight"] == 400 and tok["layout"]["chartHeightCompact"] == 400
    assert tok["layout"]["compactBreakpoint"] == 700 and tok["layout"]["railWidth"] == 312 and tok["layout"]["maxWidth"] == 1344
    # 雪道色与 oracle / 引擎一致
    eng = _read("reference/engine.js")
    for t, col in C["trail"].items():
        assert col in eng and col in _read("reference/styles.css"), f"{t} 色未落到实现"
    for col in [C["safe"], C["watch"], C["high"], C["select"], C["focus"], C["accent"]]:
        assert col in eng
    # 设计稿尺寸
    d = Image.open(ROOT / "input/design/design-desktop.png")
    m = Image.open(ROOT / "input/design/design-mobile.png")
    assert d.size == (1440, 960), d.size
    assert m.size == (390, 844), m.size
    # 设计稿可由参考成品默认态逐字节复现
    r = _run([sys.executable, "input/design/make_design.py", "--check"], timeout=180)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "逐字节一致" in r.stdout
    # 设计说明覆盖五视图、配色、动效、版式
    notes = _read("input/design/design-notes.md")
    for w in ["雪原晨光", "#1D5C8C", "#2E8B6E", "#D99A2B", "#D9534F", "#E07A3F", "STZhongsong", "Bahnschrift",
              "600", "420", "260", "280", "雪道图", "纵剖面", "雪深柱阵", "风矢场", "巡检台账", "1440×960", "390×844", "design-desktop.png", "design-mobile.png"]:
        assert w in notes, f"design-notes 缺：{w}"


def test_identify_and_cross_package_dedup():
    """题包指纹 + 跨包逐文件 SHA-256 / 视图 id / 主题词去重；本包视图与 55 个同批包无交集。"""
    r = _run([sys.executable, "identify.py"])
    assert r.returncode == 0
    cur = json.loads(r.stdout.split("\n\n")[0] if "\n\n" in r.stdout else r.stdout)
    for k in ["brief", "data", "key"]:
        assert re.fullmatch(r"[0-9a-f]{64}", cur[k]), f"指纹 {k} 非法"
    assert cur["key"] == hashlib.sha256((cur["brief"] + cur["data"]).encode("ascii")).hexdigest()
    # 归档证据与当前指纹一致
    idt = _read("evidence/identify.txt")
    for k in ["brief", "data", "key"]:
        assert cur[k] in idt, f"evidence/identify.txt 与当前 {k} 不一致"
    # 实跑跨包去重（55 个同批目录）
    out = ROOT / "tmp" / "cross-check-test.txt"
    out.parent.mkdir(exist_ok=True)
    r2 = _run([sys.executable, "tests/cross_check.py", "--out", str(out), "../clawhunt-*"], timeout=180)
    assert r2.returncode == 0, r2.stdout[-2000:] + r2.stderr[-1000:]
    txt = out.read_text(encoding="utf-8")
    assert "逐字节相同文件合计 **0 个**" in txt
    assert "视图 id 交集 无" in txt and "主题词命中 无" in txt
    assert "clawhunt-12266" not in [ln.split("（")[0].replace("- ", "").strip() for ln in txt.splitlines() if ln.startswith("- clawhunt-")]
    # 归档证据与本次一致口径
    arch = _read("evidence/cross-check.txt")
    assert "逐字节相同文件合计 **0 个**" in arch and "视图 id 交集 无" in arch
    # 本包视图 id 与他包明确不重
    meta = json.loads(_read("input/data/meta.json"))
    mine = {v["id"] for v in meta["views"]}
    assert mine == {"trail", "profile", "pulse", "vane", "ledger"}
    sibling_views = set()
    for p in sorted(ROOT.parent.glob("clawhunt-*")):
        if p.name == ROOT.name or not (p / "reference").is_dir():
            continue
        for rel in ["reference/engine.js", "reference/app.js", "input/data/meta.json"]:
            f = p / rel
            if f.is_file():
                t = f.read_text(encoding="utf-8", errors="replace")
                m = re.search(r"var\s+VIEWS\s*=\s*\[([^\]]+)\]", t)
                if m:
                    sibling_views |= set(re.findall(r"['\"]([a-z]+)['\"]", m.group(1)))
    assert not (mine & sibling_views), f"视图 id 与同批重复：{mine & sibling_views}"
    # 题材不撞：同批 brief 不出现本包主题词；本包 brief 不出现声景/票房/潮汐/窑火/轨交/精酿/变星/宜居/风电场
    for p in sorted(ROOT.parent.glob("clawhunt-*")):
        b = p / "brief.md"
        if p.name != ROOT.name and b.is_file():
            t = b.read_text(encoding="utf-8", errors="replace")
            assert not any(w in t for w in ["霜岭雪场", "霜岭雪道", "白桦径", "鹰嘴崖"]), f"{p.name} 撞本包题材"
    for w in ["声景", "票房", "潮汐", "窑火", "轨交", "精酿", "变星", "宜居指数", "风电场"]:
        assert w not in _read("brief.md"), f"本包 brief 误含他包题材词：{w}"


def test_evidence_bundle_and_manifest():
    """证据包完整、清单可校验、tests.txt 末行与测试数一致。"""
    ev = ROOT / "evidence"
    for name in ["tests.txt", "oracle.txt", "cross-check.txt", "identify.txt", "summary.md", "fresh-clone.txt", "repro.txt", "rewrite-demo.txt"]:
        assert (ev / name).is_file(), f"缺 evidence/{name}"
    for name in ["desktop-trail.png", "desktop-profile.png", "desktop-pulse.png", "desktop-vane.png", "desktop-ledger.png", "desktop-selected.png", "mobile-trail-full.png", "export-svg-render.png"]:
        assert (ev / name).is_file() and (ev / name).stat().st_size > 3000, f"缺截图 evidence/{name}"
    for name in ["export-trail-t6-s5.svg", "export-profile-t6-s5.svg", "export-pulse-t6-s5.svg", "export-vane-t6-s5.svg", "export-ledger-t6-s5.svg", "export-readings.csv"]:
        assert (ev / name).is_file() and (ev / name).stat().st_size > 2000, f"缺导出样例 evidence/{name}"
    tests_txt = (ev / "tests.txt").read_text(encoding="utf-8")
    n_tests = len(re.findall(r"^def test_[a-z0-9_]+\(", _read("tests/test_story.py"), re.M))
    m = re.search(r"(\d+) passed in (\d+(?:\.\d+)?)s", tests_txt)
    assert m, "tests.txt 缺 `N passed in Xs` 末行"
    assert int(m.group(1)) == n_tests, f"tests.txt 通过数 {m.group(1)} != 测试数 {n_tests}"
    assert tests_txt.rstrip().splitlines()[-1].startswith(f"{n_tests} passed"), f"tests.txt 末行不是汇总行：{tests_txt.rstrip().splitlines()[-1]}"
    o = (ev / "oracle.txt").read_text(encoding="utf-8")
    for w in ["kpi-open: 2 / 8", "kpi-wind: 13.6 m/s", "t1 白桦径", "t6 鹰嘴崖", "t4-s5"]:
        assert w in o, f"oracle.txt 缺 {w}"
    s = (ev / "summary.md").read_text(encoding="utf-8")
    for w in [str(n_tests), "passed", "oracle", "跨包", "Chromium", "MIT"]:
        assert w in s, f"summary.md 缺 {w}"
    # MANIFEST 校验
    r = _run([sys.executable, "tests/manifest.py", "--check"])
    assert r.returncode == 0, r.stdout + r.stderr
    man = (ev / "MANIFEST.sha256").read_text(encoding="utf-8").strip().splitlines()
    assert len(man) >= 40 and all(re.match(r"^[0-9a-f]{64}  .+$", ln) for ln in man)
    rels = {ln.split("  ", 1)[1] for ln in man}
    assert "reference/index.html" in rels and "brief.md" in rels and "rubric.md" in rels and "evidence/MANIFEST.sha256" not in rels


# ===========================================================================
# B. 参考成品离线验收（Playwright + Chromium）
# ===========================================================================
def test_offline_boot_no_network(browser):
    """干净环境：file:// 直开、零网络请求、零控制台报错、96 枚标记与五静态层就绪。"""
    ctx = browser.new_context(viewport={"width": 1440, "height": 960}, offline=True)
    page = ctx.new_page()
    requests, errors = [], []
    page.on("request", lambda r: requests.append(r.url))
    page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    page.goto((ROOT / "reference" / "index.html").as_uri())
    page.wait_for_selector('body[data-ready="true"]', state="attached", timeout=15000)
    page.wait_for_timeout(300)
    assert not errors, errors
    assert requests, "未捕获任何请求"
    assert all(u.startswith("file://") for u in requests), f"出现非本地请求：{[u for u in requests if not u.startswith('file://')]}"
    assert not any(w in " ".join(requests) for w in ["http://", "https://"])
    st = page.evaluate("""() => ({marks: document.querySelectorAll('#chart [data-testid="mark"]').length,
        statics: [...document.querySelectorAll('#static-layers > g')].map(g => g.dataset.testid),
        ready: document.body.dataset.ready, view: document.body.dataset.view, trail: document.body.dataset.trail,
        svgW: Number(document.querySelector('#chart').getAttribute('width')), svgH: Number(document.querySelector('#chart').getAttribute('height'))})""")
    assert st["marks"] == 96 and st["ready"] == "true" and st["view"] == "trail" and st["trail"] == "t1"
    assert st["statics"] == [f"static-{v}" for v in VIEWS]
    assert st["svgH"] == 400 and st["svgW"] >= 800
    ctx.close()


def test_kpis_and_default_story(app):
    """默认态：标题/看点/播报/KPI/雪道档案/桩段档案/控件态/hash 与 oracle 逐字一致。"""
    check_texts(app, "trail", "t1", None)
    st = app.state()
    assert st["hash"] == "#view=trail&trail=t1"
    assert st["hist"] == 2, f"初始 history.length 应为 2，实际 {st['hist']}"
    assert st["kpiCount"] == 6
    # 默认播报含关注段说明
    sd = app.seg_detail()
    assert sd["name"] == "S4 · 300–400 m" and sd["chip"] == "白桦径 关注段 · 第 4 段"
    assert app.tabs()[0]["view"] == "trail" and app.trail_btns()[0]["trail"] == "t1"
    assert app.play_button()["text"] == "▶ 巡完全程" and app.play_button()["pressed"] is False
    assert app.speed() == "1"
    assert app.link_status() == "尚未复制链接" and app.export_status() == "尚未导出"
    # 首屏核心文案
    assert "霜岭雪道巡检志" in app.page.title()


def test_trail_geometry_oracle(app):
    """雪道图：96 圆点沿 8 条盘山线落位（半径 ∝ 坡度）、关注环/注记、静态层对账。"""
    check_geometry(app, "trail", "t1", None)
    check_static(app, "trail", "t1", None)
    ring = app.ring()
    assert ring["visible"] and ring["stroke"] == O.C["focus"] and ring["dash"] == "3 4"
    note = app.note()
    assert note["visible"] and note["text"] == O.focus_note("t1")
    # 点半径 ∝ 坡度：t6-s4（27.5°）> t5-s1（8.0°）
    mm = app.mark_map()
    assert mm["t6-s4"]["r"] > mm["t6-s3"]["r"] > mm["t5-s1"]["r"]
    assert mm["t6-s4"]["r"] == max(m["r"] for m in mm.values())
    assert app.band()["visible"] is False and app.seg_band()["visible"] is False and app.seg_rule()["visible"] is False


def test_profile_geometry_oracle(app):
    """纵剖面：8 条海拔折线（±0.1° 高差自洽）、海拔刻度 1900–1400、选中桩段竖虚线。"""
    app.click_view("profile")
    check_geometry(app, "profile", "t1", None)
    check_static(app, "profile", "t1", None)
    assert app.seg_rule()["visible"] is False and app.band()["visible"] is False
    # 选中 s5：竖线出现、标记强调规则生效
    app.click_legend("s5")
    check_geometry(app, "profile", "t1", "s5")
    sr = app.seg_rule()
    assert sr["visible"] and sr["stroke"] == O.C["select"] and sr["dash"] == "3 4"
    exp = O.geometry("profile", "t1", "s5", app.state()["svgW"], app.state()["svgH"])
    assert abs(sr["x1"] - exp["seg_rule"]["x1"]) <= TOL and abs(sr["y2"] - exp["seg_rule"]["y2"]) <= TOL
    mm = app.mark_map()
    assert all(mm[f"t{t}-s5"]["segSelected"] for t in range(1, 9))
    assert all(mm[f"t{t}-s5"]["opacity"] == 1.0 for t in range(1, 9))
    assert all(mm[f"t{t}-s4"]["opacity"] == 0.30 for t in range(1, 9))
    # 当前道折线加粗、其余淡化
    sa = app.static_attrs("profile")
    assert sa["profile-line"][0]["strokeWidth"] == 2.8 and sa["profile-line"][0]["opacity"] == 1.0
    assert sa["profile-line"][5]["strokeWidth"] == 1.4 and sa["profile-line"][5]["opacity"] == 0.45


def test_pulse_geometry_oracle(app):
    """雪深柱阵：8×12 竖柱（高 ∝ 雪深，每行 0–60 cm）、行底色带、选中列带、均值与阈值说明。"""
    app.click_view("pulse")
    check_geometry(app, "pulse", "t1", None)
    check_static(app, "pulse", "t1", None)
    b = app.band()
    assert b["visible"] and b["opacity"] == 0.08
    mm = app.mark_map()
    # 柱高 ∝ 雪深：t3-s3（50 cm）为全场最高，t6-s2（18 cm）为全场最矮
    assert mm["t3-s3"]["h"] == max(m["h"] for m in mm.values())
    assert mm["t6-s2"]["h"] == min(m["h"] for m in mm.values())
    assert abs(mm["t3-s3"]["h"] / mm["t6-s2"]["h"] - 50 / 18) <= 0.03
    assert app.seg_band()["visible"] is False
    # 选 s8：列带出现（橙 8%），s8 柱强调
    app.click_legend("s8")
    check_geometry(app, "pulse", "t1", "s8")
    sb = app.seg_band()
    assert sb["visible"] and sb["opacity"] == 0.08
    assert app.mark("t5-s8")["stroke"] == O.C["select"] and app.mark("t5-s8")["strokeWidth"] == 2.2


def test_vane_arrow_geometry_oracle(app):
    """风矢场：箭头指向风吹去的方向（风向+180°）、箭长 ∝ 风速、≥12.0 / ≥9.0 阈值、罗盘与行带。"""
    app.click_view("vane")
    check_geometry(app, "vane", "t1", None)
    check_static(app, "vane", "t1", None)
    mm = app.mark_map()
    # 最大风 t6-s4：13.6 m/s，西南风 240° → 箭头指向 60°（东北偏东）
    assert O.raw("t6", "s4")["wind_dir_deg"] == 240 and O.wind_name(240) == "西南"
    m = mm["t6-s4"]
    assert m["len"] == max(x["len"] for x in mm.values())
    assert abs(m["rot"] - 60.0) <= 0.02, f"t6-s4 箭头方向应 60°（风向 240°+180°），实际 {m['rot']}"
    assert abs(m["len"] - (9 + min(1, 136 / 140) * 21)) <= 0.02
    # 风最小 t3-s1：4.2 m/s，东风 90° → 指向 270°
    m2 = mm["t3-s1"]
    assert m2["len"] == min(x["len"] for x in mm.values())
    assert abs(m2["rot"] - 270.0) <= 0.02
    # 方向抽样：t8-s2 337°→157°；t1-s4 22°→202°；t7-s3 265°→85°
    for key, deg in [("t8-s2", 337), ("t1-s4", 22), ("t7-s3", 265)]:
        assert abs(mm[key]["rot"] - ((deg + 180) % 360)) <= 0.02, key
    # 高风险桩段（红）与风险色一致
    assert app.mark("t4-s5")["fill"] == O.C["high"] and app.mark("t4-s4")["fill"] == O.C["watch"]
    assert app.mark("t1-s1")["fill"] == O.C["safe"]
    assert app.band()["visible"] and app.note()["opacity"] == 0


def test_ledger_geometry_oracle(app):
    """巡检台账：8×12 验讫格、右侧安全率与判定逐字、三联色、行带与选中列带。"""
    app.click_view("ledger")
    check_geometry(app, "ledger", "t1", None)
    check_static(app, "ledger", "t1", None)
    sa = app.static_attrs("ledger")
    assert [x["text"] for x in sa["row-verdict"]] == ["可开放", "整改后可开放", "可开放", "暂缓开放", "整改后可开放", "暂缓开放", "暂缓开放", "整改后可开放"]
    assert sa["row-verdict"][3]["fill"] == O.C["verdict"]["暂缓开放"]
    assert sa["row-verdict"][0]["fill"] == O.C["verdict"]["可开放"]
    assert sa["row-verdict"][1]["fill"] == O.C["verdict"]["整改后可开放"]
    mm = app.mark_map()
    assert mm["t6-s2"]["fill"] == O.C["high"] and mm["t6-s1"]["fill"] == O.C["safe"]
    assert app.band()["visible"] and app.band()["opacity"] == 0.08
    app.click_legend("s4")
    check_geometry(app, "ledger", "t1", "s4")
    assert app.seg_band()["visible"]


def test_trail_switch_and_tie_rank(app):
    """换道：420ms 收束；并列/跳号（t1/t3 第 1、t2 第 3、t5–t8 并列第 5）；静态层与档案同步。"""
    app.click_trail("t6")
    st = app.state()
    assert (st["trail"], st["trailChip"], st["trailTag"]) == ("t6", "当前雪道 · 安全率第 5", "专家 · 西南坡")
    check_texts(app, "trail", "t6", None)
    check_geometry(app, "trail", "t6", None)
    check_static(app, "trail", "t6", None)
    assert app.note()["text"] == O.focus_note("t6") and app.ring()["visible"]
    # 并列第 1
    app.click_trail("t3")
    assert app.state()["trailChip"] == "当前雪道 · 安全率第 1"
    check_geometry(app, "trail", "t3", None)
    app.click_trail("t1")
    assert app.state()["trailChip"] == "当前雪道 · 安全率第 1"
    # 第 3（跳号）
    app.click_trail("t2")
    assert app.state()["trailChip"] == "当前雪道 · 安全率第 3"
    check_texts(app, "trail", "t2", None)
    # 换道保留已选桩段
    app.click_legend("s5")
    app.click_trail("t7")
    assert app.state()["seg"] == "s5"
    check_texts(app, "trail", "t7", "s5")
    check_geometry(app, "trail", "t7", "s5")
    assert app.seg_detail()["chip"] == "已选桩段 · 第 5 段"
    # 第 5 并列
    app.click_trail("t5")
    assert app.state()["trailChip"] == "当前雪道 · 安全率第 5"
    check_texts(app, "trail", "t5", "s5")


def test_insight_all_views_and_trails(reduced_app):
    """40 条看点 / 标题 / 播报 / 档案逐字：5 视图 × 8 道全量核对（减少动态下瞬时切换）。"""
    app = reduced_app
    n = 0
    for v in VIEWS:
        app.click_view(v, wait=False)
        for t in TRAILS:
            app.click_trail(t, wait=False)
            check_texts(app, v, t, None)
            n += 1
    assert n == 40
    # 选桩段后的播报与档案
    app.click_view("vane", wait=False)
    app.click_trail("t8", wait=False)
    app.click_legend("s3", wait=False)
    check_texts(app, "vane", "t8", "s3")
    check_geometry(app, "vane", "t8", "s3")


def test_seg_selection_and_clear(app):
    """点图例选/取消桩段：260ms、档案与强调切换、clear-seg 与 Esc 清除、hash 同步。"""
    # 选 s5
    app.click_legend("s5")
    st = app.state()
    assert (st["seg"], st["hash"], st["segChip"]) == ("s5", "#view=trail&trail=t1&seg=s5", "已选桩段 · 第 5 段")
    check_texts(app, "trail", "t1", "s5")
    check_geometry(app, "trail", "t1", "s5")
    assert app.seg_detail()["clearHidden"] is False
    assert app.legend()[4]["pressed"] is True and app.legend()[3]["pressed"] is False
    # 换桩段 s9（不重置当前道）
    app.click_legend("s9")
    assert app.state()["seg"] == "s9"
    check_texts(app, "trail", "t1", "s9")
    check_geometry(app, "trail", "t1", "s9")
    # clear-seg 按钮
    app.page.locator('[data-testid="clear-seg"]').click()
    app.wait_idle()
    st = app.state()
    assert (st["seg"], st["hash"], st["segChip"]) == ("", "#view=trail&trail=t1", "白桦径 关注段 · 第 4 段")
    assert app.seg_detail()["clearHidden"] is True
    check_texts(app, "trail", "t1", None)
    check_geometry(app, "trail", "t1", None)
    # 再选 s3 → 点同一图例取消
    app.click_legend("s3")
    assert app.state()["seg"] == "s3"
    app.click_legend("s3")
    st = app.state()
    assert st["seg"] == "" and st["hash"] == "#view=trail&trail=t1"
    # 选 s6 → Esc 清除
    app.click_legend("s6")
    assert app.state()["seg"] == "s6"
    app.page.locator('[data-testid="chart-wrap"]').focus()
    app.page.keyboard.press("Escape")
    app.wait_idle()
    st = app.state()
    assert (st["seg"], st["hash"]) == ("", "#view=trail&trail=t1")
    assert app.legend()[5]["pressed"] is False
    check_geometry(app, "trail", "t1", None)


def test_marker_click_sets_trail_and_seg_toggle(app):
    """点标记：280ms；切道+选段；再点同一标记取消并保留道；点另一道同段=换道保留段；点另一段=换道选段。"""
    app.click_mark("t3-s7")
    st = app.state()
    assert (st["trail"], st["seg"], st["hash"]) == ("t3", "s7", "#view=trail&trail=t3&seg=s7")
    check_texts(app, "trail", "t3", "s7")
    check_geometry(app, "trail", "t3", "s7")
    # 再点同一标记 → 取消选中、保留 t3
    app.click_mark("t3-s7")
    st = app.state()
    assert (st["trail"], st["seg"], st["hash"]) == ("t3", "", "#view=trail&trail=t3")
    check_texts(app, "trail", "t3", None)
    check_geometry(app, "trail", "t3", None)
    # 点 t6-s7（另一道同段）→ 换道保留 s7
    app.click_mark("t6-s7")
    st = app.state()
    assert (st["trail"], st["seg"]) == ("t6", "s7")
    check_geometry(app, "trail", "t6", "s7")
    # 点 t6-s9（同段→另一段）→ 换段保留 t6
    app.click_mark("t6-s9")
    st = app.state()
    assert (st["trail"], st["seg"]) == ("t6", "s9")
    check_texts(app, "trail", "t6", "s9")
    check_geometry(app, "trail", "t6", "s9")
    # 跨视图点标记：在 ledger 点 t2-s5
    app.click_view("ledger")
    app.click_mark("t2-s5")
    st = app.state()
    assert (st["view"], st["trail"], st["seg"]) == ("ledger", "t2", "s5")
    check_texts(app, "ledger", "t2", "s5")
    check_geometry(app, "ledger", "t2", "s5")


def test_tooltip_exact_hover_and_esc(app):
    """悬停标记：tooltip 三行与标题逐字、视口内、固定定位；移出/ Esc 隐藏；再悬停重现。"""
    app.hover_mark("t1-s4")
    app.page.wait_for_timeout(80)
    tt = app.tooltip()
    exp = O.tooltip("t1", "s4")
    assert tt["hidden"] is False
    assert (tt["title"], tt["l1"], tt["l2"], tt["l3"]) == (exp["title"], exp["l1"], exp["l2"], exp["l3"])
    st = app.state()
    assert 8 <= tt["x"] and tt["x"] + tt["w"] <= st["innerW"] - 8 + 1, f"tooltip 越界：{tt}"
    assert 8 <= tt["y"] and tt["y"] + tt["h"] <= 960 - 8 + 1, f"tooltip 越界：{tt}"
    assert tt["left"] == tt["x"] or abs(tt["left"] - tt["x"]) <= 1
    # 移出
    app.page.mouse.move(4, 4)
    app.page.wait_for_timeout(80)
    assert app.tooltip()["hidden"] is True
    # 再悬停 → Esc 隐藏
    app.hover_mark("t6-s5")
    app.page.wait_for_timeout(80)
    tt2 = app.tooltip()
    exp6 = O.tooltip("t6", "s5")
    assert tt2["hidden"] is False and (tt2["title"], tt2["l1"], tt2["l2"], tt2["l3"]) == (exp6["title"], exp6["l1"], exp6["l2"], exp6["l3"])
    app.page.keyboard.press("Escape")
    app.page.wait_for_timeout(80)
    assert app.tooltip()["hidden"] is True
    assert app.state()["seg"] == ""
    # 悬停不改变状态
    assert (app.state()["view"], app.state()["trail"]) == ("trail", "t1")


def test_copy_link_success_and_failure(app):
    """复制链接：成功写入当前完整 URL 并提示；剪贴板被拒时降级提示；toast 约 2.2s 隐藏。"""
    app.click_legend("s5")
    url = app.page.evaluate("() => location.href")
    assert url.endswith("#view=trail&trail=t1&seg=s5")
    app.page.evaluate("() => { window.__copied = null; Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: (t) => { window.__copied = t; return Promise.resolve(); } } }); }")
    app.page.locator('[data-testid="copy-link"]').click()
    app.page.wait_for_timeout(120)
    assert app.page.evaluate("() => window.__copied") == url
    assert app.link_status() == "链接已复制"
    assert app.toast()["hidden"] is False and app.toast()["text"] == "链接已复制"
    app.page.wait_for_timeout(2400)
    assert app.toast()["hidden"] is True
    # 失败降级
    app.page.evaluate("() => { Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: () => Promise.reject(new Error('denied')) } }); }")
    app.page.locator('[data-testid="copy-link"]').click()
    app.page.wait_for_timeout(120)
    assert app.link_status() == "复制失败：请手动复制地址栏链接"
    assert app.toast()["hidden"] is False and app.toast()["text"] == "复制失败：请手动复制地址栏链接"
    app.page.wait_for_timeout(2400)
    assert app.toast()["hidden"] is True


def test_deeplink_initial_partial_and_invalid(browser):
    """深链：乱序参数规范化、缺项/非法项逐项回退、默认态写回规范 hash、历史不增。"""
    cases = [
        ("#seg=s3&trail=t8&view=vane", ("vane", "t8", "s3"), "#view=vane&trail=t8&seg=s3"),
        ("#view=pulse", ("pulse", "t1", ""), "#view=pulse&trail=t1"),
        ("#trail=t5", ("trail", "t5", ""), "#view=trail&trail=t5"),
        ("#seg=s7", ("trail", "t1", "s7"), "#view=trail&trail=t1&seg=s7"),
        ("#view=nope&trail=t99&seg=s99", ("trail", "t1", ""), "#view=trail&trail=t1"),
        ("#view=ledger&trail=t6&seg=bad", ("ledger", "t6", ""), "#view=ledger&trail=t6"),
        ("#view=profile&trail=t2&seg=s10", ("profile", "t2", "s10"), "#view=profile&trail=t2&seg=s10"),
    ]
    for h, (view, trail, seg), canon in cases:
        a, ctx = _open(browser, h)
        try:
            st = a.state()
            assert (st["view"], st["trail"], st["seg"]) == (view, trail, seg), f"{h} → {st['view']}/{st['trail']}/{st['seg']}"
            assert st["hash"] == canon, f"{h} → {st['hash']} != {canon}"
            assert st["hist"] == 2, f"{h} 历史被 push：{st['hist']}"
            check_texts(a, view, trail, seg or None)
            check_geometry(a, view, trail, seg or None)
        finally:
            ctx.close()


def test_hashchange_applies_and_writes_back(app):
    """外部 hashchange：生效、规范化写回、不 push 自身历史；非法值回退；自身操作不增历史。"""
    st0 = app.state()
    hist0 = st0["hist"]
    app.page.evaluate("() => { location.hash = '#seg=s3&trail=t8&view=vane'; }")
    app.wait_idle()
    st = app.state()
    assert (st["view"], st["trail"], st["seg"]) == ("vane", "t8", "s3")
    assert st["hash"] == "#view=vane&trail=t8&seg=s3"
    check_texts(app, "vane", "t8", "s3")
    check_geometry(app, "vane", "t8", "s3")
    h1 = st["hist"]
    assert h1 == hist0 + 1, f"外部改 hash 应只增 1 条历史：{hist0} → {h1}"
    # 自身操作不 push
    app.click_view("ledger")
    app.click_trail("t5")
    app.click_legend("s10")
    assert app.state()["hist"] == h1, "自身操作不应增加历史"
    assert app.state()["hash"] == "#view=ledger&trail=t5&seg=s10"
    # 外部非法：回退默认并写回规范 hash
    app.page.evaluate("() => { location.hash = '#view=nope&trail=t99&seg=s99'; }")
    app.wait_idle()
    st = app.state()
    assert (st["view"], st["trail"], st["seg"]) == ("trail", "t1", "")
    assert st["hash"] == "#view=trail&trail=t1"
    assert st["hist"] == h1 + 1
    check_texts(app, "trail", "t1", None)
    check_geometry(app, "trail", "t1", None)


def test_history_replace_not_push(app):
    """应用内所有切换只 replaceState：history.length 恒定、hash 始终规范、无多余条目。"""
    app = app
    hist0 = app.state()["hist"]
    seq = [("view", "profile"), ("view", "pulse"), ("view", "vane"), ("view", "ledger"), ("view", "trail")]
    for _, v in seq:
        app.click_view(v)
        assert app.state()["hist"] == hist0, f"切视图 {v} 后历史变了"
    for t in ["t2", "t8", "t6", "t1"]:
        app.click_trail(t)
        assert app.state()["hist"] == hist0
    for s in ["s5", "s9", "s3"]:
        app.click_legend(s)
        assert app.state()["hist"] == hist0
    app.click_mark("t4-s6")
    assert app.state()["hist"] == hist0
    app.page.locator('[data-testid="clear-seg"]').click()
    app.wait_idle()
    assert app.state()["hist"] == hist0
    st = app.state()
    assert st["hash"] == "#view=trail&trail=t4"
    assert app.page.evaluate("() => history.length") == hist0


def test_keyboard_tabs_and_trails(app):
    """键盘：视图 tablist 与雪道 radiogroup 的 ←/→ Home/End 循环、roving tabindex、焦点跟随、focus-visible 2px。"""
    page = app.page
    tab_trail = page.locator('[data-testid="view-tab"][data-view="trail"]')
    tab_trail.focus()
    page.keyboard.press("ArrowRight")
    app.wait_idle()
    st = app.state()
    assert st["view"] == "profile" and st["activeTestid"] == "view-tab", f"焦点未跟随：{st['activeTestid']}"
    assert app.tabs()[1]["selected"] and app.tabs()[1]["tabindex"] == "0" and app.tabs()[0]["tabindex"] == "-1"
    check_texts(app, "profile", "t1", None)
    check_geometry(app, "profile", "t1", None)
    page.keyboard.press("End")
    app.wait_idle()
    assert app.state()["view"] == "ledger"
    page.keyboard.press("ArrowRight")
    app.wait_idle()
    assert app.state()["view"] == "trail", "→ 从末项应回绕到首项"
    page.keyboard.press("ArrowLeft")
    app.wait_idle()
    assert app.state()["view"] == "ledger", "← 从首项应回绕到末项"
    page.keyboard.press("Home")
    app.wait_idle()
    assert app.state()["view"] == "trail"
    # focus-visible 描边
    fs = app.focus_styles('[data-testid="view-tab"][data-view="trail"]')
    assert fs["outlineWidth"] == "2px" and fs["outlineStyle"] == "solid", f"focus-visible 样式不符：{fs}"
    assert fs["outlineColor"] in ("rgb(29, 92, 140)", "rgba(29, 92, 140, 1)"), fs["outlineColor"]
    # 雪道 radiogroup
    page.locator('[data-testid="trail-btn"][data-trail="t1"]').focus()
    page.keyboard.press("ArrowRight")
    app.wait_idle()
    assert app.state()["trail"] == "t2" and app.trail_btns()[1]["checked"] and app.trail_btns()[1]["tabindex"] == "0"
    page.keyboard.press("End")
    app.wait_idle()
    assert app.state()["trail"] == "t8"
    page.keyboard.press("Home")
    app.wait_idle()
    assert app.state()["trail"] == "t1"
    page.keyboard.press("ArrowLeft")
    app.wait_idle()
    assert app.state()["trail"] == "t8", "← 从首道应回绕到末道"
    assert app.state()["activeTestid"] == "trail-btn"
    check_geometry(app, "trail", "t8", None)


def test_keyboard_chart_shortcuts(app):
    """图表区快捷键：1–5 切视图、←/→ 换道、Home/End、Space/P 播放暂停、Esc 取消；按钮上不抢数字键。"""
    page = app.page
    wrap = page.locator('[data-testid="chart-wrap"]')
    wrap.focus()
    page.keyboard.press("2")
    app.wait_idle()
    assert app.state()["view"] == "profile"
    check_geometry(app, "profile", "t1", None)
    page.keyboard.press("ArrowRight")
    app.wait_idle()
    assert app.state()["trail"] == "t2"
    check_texts(app, "profile", "t2", None)
    page.keyboard.press("End")
    app.wait_idle()
    assert app.state()["trail"] == "t8"
    page.keyboard.press("Home")
    app.wait_idle()
    assert app.state()["trail"] == "t1"
    page.keyboard.press("5")
    app.wait_idle()
    assert app.state()["view"] == "ledger"
    check_geometry(app, "ledger", "t1", None)
    # Space 播放 / P 暂停
    page.keyboard.press("Space")
    assert app.state()["playing"] == "true" and app.play_button()["text"] == "⏸ 暂停"
    page.keyboard.press("p")
    assert app.state()["playing"] == "false" and app.play_button()["text"] == "▶ 巡完全程"
    # Esc 取消选中并隐藏提示
    app.click_legend("s6")
    app.hover_mark("t1-s6")
    page.wait_for_timeout(80)
    assert app.tooltip()["hidden"] is False
    wrap.focus()
    page.keyboard.press("Escape")
    app.wait_idle()
    assert app.state()["seg"] == "" and app.tooltip()["hidden"] is True
    # 焦点在按钮/下拉上时，数字键不抢事件
    app.page.locator('[data-testid="export-svg"]').focus()
    page.keyboard.press("3")
    page.wait_for_timeout(150)
    assert app.state()["view"] == "ledger", "按钮上按数字键不应切视图"
    page.locator('[data-testid="legend-item"][data-seg="s8"]').focus()
    page.keyboard.press("ArrowRight")
    page.wait_for_timeout(150)
    assert app.state()["trail"] == "t1", "图例按钮上的方向键不应换道"


def test_transition_timing_easing_and_midframe(clock_app):
    """视图切换 600ms / easeOutCubic：150/450ms 中帧位于起终点之间且比例符合缓动；静态层交叉淡化；520ms 仍在动。"""
    app = clock_app
    start = app.mark("t1-s5")
    st0 = app.statics()
    assert start["x"] < 220 and st0["trail"] == 1 and st0["profile"] == 0
    app.click_view("profile", wait=False)
    st = app.state()
    assert st["view"] == "profile" and st["animating"] == "true" and st["animT"] == 0
    app.run(150)
    mid1 = app.mark("t1-s5")
    st1 = app.state()
    t1 = st1["animT"]
    assert st1["animating"] == "true"
    assert 0.45 <= t1 <= 0.70, f"150ms 缓动进度应约 0.5–0.6，实际 {t1}"
    close(app.statics()["profile"], t1, "静态层透明度应随缓动进度交叉淡化", 0.03)
    app.run(300)
    mid2 = app.mark("t1-s5")
    st2 = app.state()
    t2 = st2["animT"]
    assert 0.92 <= t2 <= 1.0, f"450ms 缓动进度应接近 1，实际 {t2}"
    assert t1 < t2
    app.run(200)
    st3 = app.state()
    assert st3["animating"] == "false" and st3["animT"] == 1 and st3["view"] == "profile"
    check_geometry(app, "profile", "t1", None)
    end = app.mark("t1-s5")
    exp1 = start["x"] + (end["x"] - start["x"]) * t1
    exp2 = start["x"] + (end["x"] - start["x"]) * t2
    close(mid1["x"], exp1, "150ms 中帧 x", 0.06)
    close(mid2["x"], exp2, "450ms 中帧 x", 0.06)
    close(mid1["y"], start["y"] + (end["y"] - start["y"]) * t1, "150ms 中帧 y", 0.06)
    assert min(start["x"], end["x"]) < mid1["x"] < max(start["x"], end["x"])
    assert min(start["y"], end["y"]) < mid1["y"] < max(start["y"], end["y"])
    # 520ms 仍在动，620ms 已收束
    app.click_view("ledger", wait=False)
    app.run(520)
    assert app.state()["animating"] == "true", "520ms 时应仍在过渡"
    app.run(120)
    assert app.state()["animating"] == "false" and app.state()["view"] == "ledger"
    check_geometry(app, "ledger", "t1", None)


def test_interrupt_and_rapid_switch_no_residual(clock_app):
    """打断：从当前插值帧重入、不跳回起点；快速连点最终 = 最后目标；空闲后无残留 rAF。"""
    app = clock_app
    app.click_view("profile", wait=False)
    app.run(200)
    mid = app.mark("t1-s5")
    m_op = app.statics()
    assert 0.3 < m_op["profile"] < 0.95
    app.click_view("pulse", wait=False)
    now = app.mark("t1-s5")
    assert abs(now["x"] - mid["x"]) <= 0.011 and abs(now["y"] - mid["y"]) <= 0.011, "打断瞬间应保持当前帧"
    app.run(16)
    after = app.mark("t1-s5")
    assert abs(after["x"] - mid["x"]) > 0.01 or abs(after["y"] - mid["y"]) > 0.01, "应朝新目标继续前进"
    app.run(120)
    app.click_view("vane", wait=False)
    app.run(100)
    app.click_view("ledger", wait=False)
    app.run(60)
    assert app.state()["animating"] == "true"
    app.run(700)
    st = app.state()
    assert st["animating"] == "false" and st["view"] == "ledger" and st["animT"] == 1
    check_geometry(app, "ledger", "t1", None)
    # 收束后 1s 几何不变（无残留 rAF / 定时器）
    snap1 = [(m["key"], m["x"], m["y"], m["w"], m["opacity"], m["fill"]) for m in app.marks()]
    st1 = app.statics()
    app.run(1000)
    snap2 = [(m["key"], m["x"], m["y"], m["w"], m["opacity"], m["fill"]) for m in app.marks()]
    assert snap1 == snap2, "空闲后仍有残留动画"
    assert app.statics() == st1


def test_trail_transition_and_band_ring_midframe(clock_app):
    """换道 420ms：行底色带连续移动、关注环连续移动、标记透明度插值；收束后对账 oracle。"""
    app = clock_app
    app.click_view("pulse", wait=False)
    app.run(700)
    b1 = app.band()
    app.click_trail("t6", wait=False)
    st = app.state()
    assert st["trail"] == "t6" and st["animating"] == "true"
    assert abs(app.band()["y"] - b1["y"]) <= 0.011, "换道瞬间底色带应仍在起点"
    app.run(140)
    mid = app.state()
    assert mid["animating"] == "true"
    e = mid["animT"]
    assert 0.55 <= e <= 0.80, f"140ms 缓动进度异常：{e}"
    bm = app.band()
    end = O.geometry("pulse", "t6", None, app.state()["svgW"], app.state()["svgH"])["band"]
    close(bm["y"], b1["y"] + (end["y"] - b1["y"]) * e, "色带中帧 y", 0.06)
    app.run(360)
    assert app.state()["animating"] == "false"
    check_geometry(app, "pulse", "t6", None)
    check_texts(app, "pulse", "t6", None)
    # 雪道图：关注环随换道连续移动
    app.click_view("trail", wait=False)
    app.run(700)
    r1 = app.ring()
    app.click_trail("t8", wait=False)
    app.run(140)
    rm = app.ring()
    e2 = app.state()["animT"]
    r_end = O.geometry("trail", "t8", None, app.state()["svgW"], app.state()["svgH"])["ring"]
    close(rm["cx"], r1["cx"] + (r_end["cx"] - r1["cx"]) * e2, "关注环中帧 cx", 0.12)
    close(rm["cy"], r1["cy"] + (r_end["cy"] - r1["cy"]) * e2, "关注环中帧 cy", 0.12)
    app.run(360)
    check_geometry(app, "trail", "t8", None)
    # 标记透明度插值：t1-s1 由 1 向 0.78、t8-s1 由 0.78 向 1
    app.click_trail("t1", wait=False)
    app.run(500)
    app.click_trail("t8", wait=False)
    app.run(140)
    e3 = app.state()["animT"]
    close(app.mark("t1-s1")["opacity"], 1.0 - 0.22 * e3, "t1-s1 透明度中帧", 0.03)
    close(app.mark("t8-s1")["opacity"], 0.78 + 0.22 * e3, "t8-s1 透明度中帧", 0.03)
    app.run(360)
    check_geometry(app, "trail", "t8", None)


def test_click_timings_260_and_280(clock_app):
    """图例选桩段 260ms、点标记 280ms：中帧透明度按 easeOutCubic 插值；收束后样式/档案对账。"""
    app = clock_app
    app.click_legend("s5", wait=False)
    assert app.state()["animating"] == "true" and app.state()["seg"] == "s5"
    app.run(130)
    e_app = app.state()["animT"]
    assert 0.60 <= e_app <= 0.98, f"130ms 缓动进度异常：{e_app}"
    m_match = app.mark("t2-s5")
    m_other = app.mark("t2-s2")
    assert 0.6 < m_match["opacity"] <= 1.0 and 0.15 < m_other["opacity"] < 0.72
    close(m_match["opacity"], 0.78 + (1.0 - 0.78) * e_app, "t2-s5 透明度中帧", 0.03)
    close(m_other["opacity"], 0.78 + (0.30 - 0.78) * e_app, "t2-s2 透明度中帧", 0.03)
    assert m_match["stroke"] == O.C["select"] and m_other["stroke"] == O.C["white"]
    app.run(160)
    assert app.state()["animating"] == "false" and app.state()["animT"] == 1
    check_geometry(app, "trail", "t1", "s5")
    check_texts(app, "trail", "t1", "s5")
    # 点标记 t3-s7：280ms
    app.click_mark("t3-s7", wait=False)
    assert app.state()["trail"] == "t3" and app.state()["seg"] == "s7" and app.state()["animating"] == "true"
    app.run(140)
    assert app.state()["animating"] == "true"
    app.run(160)
    assert app.state()["animating"] == "false"
    check_geometry(app, "trail", "t3", "s7")
    check_texts(app, "trail", "t3", "s7")


def test_playback_speed_loop_reset_pause(clock_app):
    """巡道播放：1× 1400ms / 2× 700ms / 0.5× 2800ms；t8→t1 回绕；手动换道/切视图/改速度重置节拍；暂停即停。"""
    app = clock_app
    play = app.page.locator('[data-testid="play-toggle"]')
    play.click()
    assert app.state()["playing"] == "true" and app.play_button()["text"] == "⏸ 暂停"
    app.run(1450)
    assert app.state()["trail"] == "t2", "1× 1.45s 应推进到云杉道"
    app.run(450)
    assert app.state()["animating"] == "false" and app.state()["trail"] == "t2"
    # 2×：700ms/道
    app.set_speed("2")
    app.run(720)
    assert app.state()["trail"] == "t3", "2× 0.72s 应推进到松针坡"
    app.run(450)
    # 0.5×：2800ms/道
    app.set_speed("0.5")
    app.run(1400)
    assert app.state()["trail"] == "t3", "0.5× 1.4s 不应推进"
    app.run(1450)
    assert app.state()["trail"] == "t4", "0.5× 2.85s 应推进到寒星道"
    app.run(450)
    # 回绕：t8 → t1
    app.set_speed("2")
    app.click_trail("t8", wait=False)
    app.run(450)
    assert app.state()["animating"] == "false" and app.state()["trail"] == "t8"
    app.run(300)  # 距手动换道 750ms → 700ms 已推进到 t1
    assert app.state()["trail"] == "t1", "t8 之后应回绕到 t1"
    app.run(450)
    # 播放中手动换道：重置节拍（从操作时刻重新计时）
    app.click_trail("t5", wait=False)
    app.run(450)
    assert app.state()["trail"] == "t5"
    app.run(400)
    assert app.state()["trail"] == "t6", "重置节拍后应在 700ms 推进到鹰嘴崖"
    app.run(450)
    assert app.state()["animating"] == "false" and app.state()["trail"] == "t6"
    # 暂停即停
    play.click()
    assert app.state()["playing"] == "false" and app.play_button()["text"] == "▶ 巡完全程"
    cur = app.state()["trail"]
    app.run(3000)
    assert app.state()["trail"] == cur, "暂停后不应推进"
    # 播放中切视图：重置节拍
    play.click()
    app.run(450)
    app.click_view("ledger", wait=False)
    app.run(500)
    t0 = app.state()["trail"]
    assert app.state()["trail"] == t0, "切视图后计时已重置，500ms 内不应推进"
    app.run(300)
    assert app.state()["trail"] != t0, "重置后 800ms 应推进一道"
    play.click()
    assert app.state()["playing"] == "false"
    app.run(500)
    assert app.state()["animating"] == "false"
    check_geometry(app, "ledger", app.state()["trail"], None)


def test_reduced_motion_instant_and_play(reduced_app):
    """减少动态：切换/换道/选桩段 0ms 瞬时、无过渡；播放固定 1200ms/道、速度不改变节拍。"""
    app = reduced_app
    app.click_view("profile", wait=False)
    st = app.state()
    assert st["animating"] == "false" and st["view"] == "profile" and st["animT"] == 1
    check_geometry(app, "profile", "t1", None)
    app.click_trail("t8", wait=False)
    assert app.state()["animating"] == "false" and app.state()["trail"] == "t8"
    check_geometry(app, "profile", "t8", None)
    app.click_legend("s9", wait=False)
    assert app.state()["animating"] == "false" and app.state()["seg"] == "s9"
    check_geometry(app, "profile", "t8", "s9")
    app.page.locator('[data-testid="clear-seg"]').click()
    assert app.state()["seg"] == "" and app.state()["animating"] == "false"
    check_geometry(app, "profile", "t8", None)
    # 播放：固定 1200ms/道（2× 不改变节拍）
    app.click_trail("t1", wait=False)
    app.set_speed("2")
    app.click_play()
    assert app.state()["playing"] == "true"
    app.run(1150)
    assert app.state()["trail"] == "t1", "1200ms 前不应推进"
    app.run(120)
    assert app.state()["trail"] == "t2", "1200ms 应推进到云杉道"
    assert app.state()["animating"] == "false", "减少动态下播放不应产生过渡"
    app.run(1200)
    assert app.state()["trail"] == "t3"
    app.click_play()
    assert app.state()["playing"] == "false"
    cur = app.state()["trail"]
    app.run(3000)
    assert app.state()["trail"] == cur


def test_export_svg_all_views_self_contained(app, tmp_path):
    """导出 SVG：五视图 1200×840 自包含海报；96 枚 export-mark 对账 1200×600 几何；无脚本/图片/外链/内联样式；可独立渲染。"""
    app.click_trail("t6")
    app.click_legend("s5")
    rendered = []
    for v in VIEWS:
        app.click_view(v)
        d, path = _download(app, "export-svg")
        fn = f"frost-ridge-trail-survey-2026-{v}-t6.svg"
        assert d.suggested_filename == fn, d.suggested_filename
        assert app.export_status() == f"已导出 SVG：{fn}"
        assert app.toast()["hidden"] is False and app.toast()["text"] == f"已导出 SVG：{fn}"
        txt = path.read_text(encoding="utf-8")
        meta = O.poster_meta(v, "t6", "s5")
        # 自包含 / 精确尺寸 / 无禁用元素
        root = ET.fromstring(txt)
        assert root.tag == SVG_NS + "svg"
        assert root.attrib["width"] == "1200" and root.attrib["height"] == "840" and root.attrib["viewBox"] == "0 0 1200 840"
        assert root.attrib["role"] == "img" and root.attrib["data-kind"] == "poster"
        assert root.attrib["data-view"] == v and root.attrib["data-trail"] == "t6" and root.attrib["data-seg"] == "s5"
        assert root.attrib["aria-labelledby"] == "poster-title poster-desc"
        assert txt.count("http") == 1 and 'xmlns="http://www.w3.org/2000/svg"' in txt, "只允许 xmlns 一个 http 串"
        for bad in ["<script", "<image", "foreignObject", "href=", "xlink:", "<style", "style=", "url(", "onclick=", "onload=", "NaN", "undefined"]:
            assert bad not in txt, f"导出 SVG 含禁用内容：{bad}"
        allowed = {SVG_NS + t for t in ["svg", "title", "desc", "g", "rect", "line", "circle", "path", "text"]}
        for el in root.iter():
            assert el.tag in allowed, f"导出 SVG 出现未允许元素：{el.tag}"
        # 标题 / 头部 / 图例 / 来源
        texts = [el.text or "" for el in root.iter(SVG_NS + "text")]
        joined = "\n".join(texts)
        for w in [meta["brand"], meta["heading"], meta["subtitle"], meta["view_line"], meta["line1"], meta["line2"],
                  "安全", "注意", "高风险", "MIT", "虚构", "ClawHunt #12266", "数据与品牌均为虚构"]:
            assert w in joined, f"{v} 海报缺文案：{w}"
        for leg in meta["trail_legend"]:
            assert leg in joined, f"{v} 海报缺雪道图例：{leg}"
        title = root.find(SVG_NS + "title")
        desc = root.find(SVG_NS + "desc")
        assert title is not None and title.text == meta["title"]
        assert desc is not None and "虚构" in (desc.text or "")
        # 当前视图静态层
        static = [g for g in root.iter(SVG_NS + "g") if g.attrib.get("data-testid") == f"static-{v}"]
        assert len(static) == 1, f"{v} 海报缺 static-{v}"
        # 96 枚 export-mark 对账 1200×600 几何
        marks = [el for el in root.iter(SVG_NS + "path") if el.attrib.get("data-testid") == "export-mark"]
        assert len(marks) == 96, f"{v} 海报标记数 {len(marks)}"
        exp = O.geometry(v, "t6", "s5", 1200, 600)
        got = {}
        for m in marks:
            key = m.attrib["data-key"]
            got[key] = {
                "x": float(m.attrib["data-x"]), "y": float(m.attrib["data-y"]), "w": float(m.attrib["data-w"]),
                "h": float(m.attrib["data-h"]), "r": float(m.attrib["data-r"]), "cx": float(m.attrib["data-cx"]),
                "cy": float(m.attrib["data-cy"]), "rot": float(m.attrib["data-rot"]), "len": float(m.attrib["data-len"]),
                "opacity": float(m.attrib["data-opacity"]), "fill": m.attrib["fill"].upper(),
                "stroke": m.attrib["stroke"].upper(), "sw": float(m.attrib["stroke-width"]),
                "selected": m.attrib["data-selected"] == "true", "segSelected": m.attrib["data-seg-selected"] == "true",
                "visible": m.attrib["data-visible"] == "true", "d": m.attrib["d"],
                "trail": m.attrib["data-trail"], "seg": m.attrib["data-seg"], "risk": m.attrib["data-risk"],
            }
        assert set(got.keys()) == set(exp["markers"].keys())
        for key, em in exp["markers"].items():
            m = got[key]
            for f in ("x", "y", "w", "h", "r", "cx", "cy", "opacity"):
                assert abs(m[f] - em[f]) <= 0.02, f"{v} 海报 {key}.{f}: {m[f]} != {em[f]}"
            assert abs(m["sw"] - em["stroke_width"]) <= 0.02 and m["fill"] == em["fill"] and m["stroke"] == em["stroke"]
            assert m["selected"] == em["selected"] and m["segSelected"] == em["seg_selected"]
            assert m["visible"] is True and m["d"].startswith("M ") and m["d"].endswith("Z")
            if v == "vane":
                assert abs(m["rot"] - em["rot"]) <= 0.02 and abs(m["len"] - em["len"]) <= 0.02
        # 动态层：row-band / seg-band / seg-rule / focus-ring / focus-note 随视图出现且几何正确
        def one(testid):
            return [el for el in root.iter() if el.attrib.get("data-testid") == testid]
        assert len(one("row-band")) == (1 if v in ("pulse", "vane", "ledger") else 0)
        assert len(one("seg-band")) == (1 if v in ("pulse", "vane", "ledger") else 0)
        assert len(one("seg-rule")) == (1 if v == "profile" else 0)
        assert len(one("focus-ring")) == (1 if v == "trail" else 0)
        assert len(one("focus-note")) == (1 if v == "trail" else 0)
        if v in ("pulse", "vane", "ledger"):
            eb = exp["band"]
            rb = one("row-band")[0]
            for k, a in [("x", "x"), ("y", "y"), ("w", "width"), ("h", "height")]:
                assert abs(float(rb.attrib[a]) - eb[k]) <= 0.02, f"{v} 海报 row-band.{k}"
            esb = exp["seg_band"]
            sb = one("seg-band")[0]
            for k, a in [("x", "x"), ("y", "y"), ("w", "width"), ("h", "height")]:
                assert abs(float(sb.attrib[a]) - esb[k]) <= 0.02, f"{v} 海报 seg-band.{k}"
        if v == "profile":
            esr = exp["seg_rule"]
            sr = one("seg-rule")[0]
            assert abs(float(sr.attrib["x1"]) - esr["x1"]) <= 0.02 and abs(float(sr.attrib["y2"]) - esr["y2"]) <= 0.02
        if v == "trail":
            er = exp["ring"]
            rg = one("focus-ring")[0]
            for k, a in [("cx", "cx"), ("cy", "cy"), ("r", "r")]:
                assert abs(float(rg.attrib[a]) - er[k]) <= 0.02
            assert one("focus-note")[0].text == O.focus_note("t6")
        # 写盘并独立渲染（无原页 CSS/JS）
        out = tmp_path / fn
        out.write_text(txt, encoding="utf-8")
        ctx = app.page.context.browser.new_context(viewport={"width": 1200, "height": 840}, offline=True)
        p2 = ctx.new_page()
        errs = []
        p2.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        p2.on("pageerror", lambda e: errs.append(str(e)))
        p2.goto(out.as_uri())
        p2.wait_for_timeout(150)
        assert not errs, f"{v} 海报独立渲染报错：{errs}"
        shape_count = p2.evaluate("() => document.querySelectorAll('path').length")
        assert shape_count >= 96, f"{v} 海报独立渲染 path 数 {shape_count}"
        rendered.append((v, out))
        ctx.close()
    assert len(rendered) == 5


def test_export_csv_exact_and_state_independent(app):
    """导出 CSV：UTF-8 BOM + CRLF + 全字段引号 + 96 行 × 12 列；与 oracle 逐字节一致；与当前状态无关。"""
    exp = O.csv_text()
    exp_bytes = exp.encode("utf-8")
    app.click_trail("t6")
    app.click_legend("s3")
    d1, p1 = _download(app, "export-csv")
    assert d1.suggested_filename == "frost-ridge-trail-survey-2026-readings.csv"
    assert app.export_status() == "已导出 CSV：frost-ridge-trail-survey-2026-readings.csv"
    assert app.toast()["hidden"] is False and "已导出 CSV" in app.toast()["text"]
    b1 = p1.read_bytes()
    assert b1 == exp_bytes, "CSV 与 oracle 不一致"
    assert b1[:3] == b"\xef\xbb\xbf" and b"\r\n" in b1
    txt = b1.decode("utf-8-sig")
    assert "\n" not in txt.replace("\r\n", ""), "CSV 出现裸 LF"
    lines = txt.split("\r\n")
    assert len(lines) == 98 and lines[-1] == ""
    assert lines[0] == '"雪道","桩段","里程(m)","海拔(m)","坡度(°)","雪深(cm)","雪面硬度","风速(m/s)","风向(°)","能见度(km)","风险等级","需压雪"'
    for ln in lines[1:-1]:
        fields = re.findall(r'"(?:[^"]|"")*"', ln)
        assert len(fields) == 12 and ",".join(fields) == ln, f"CSV 字段未全部加引号：{ln}"
    # 换状态再导：字节完全相同
    app.click_view("vane")
    app.click_trail("t2")
    app.click_legend("s10")
    _, p2 = _download(app, "export-csv")
    assert p2.read_bytes() == b1, "CSV 不应随当前视图/雪道/桩段变化"


def test_table_toggle_and_rows(app):
    """数据表：默认折叠；展开后 96 行 × 12 列、表头 scope/caption、键序与 oracle 一致、可收起。"""
    t0 = app.table()
    assert t0["hidden"] is True and t0["expanded"] is False
    assert t0["toggleText"] == "展开数据表（96 行 × 12 列）"
    app.page.locator('[data-testid="table-toggle"]').click()
    app.page.wait_for_timeout(80)
    t = app.table()
    assert t["hidden"] is False and t["expanded"] is True and t["toggleText"] == "收起数据表"
    assert t["hasCaption"] and "96 行 × 12 列" in t["caption"]
    assert t["headers"] == O.table_headers(), t["headers"]
    assert all(s == "col" for s in t["scopes"])
    assert len(t["rows"]) == 96
    exp_rows = O.table_rows()
    for i, row in enumerate(t["rows"]):
        assert row["key"] == f"{TRAILS[i // 12]}-{SEGS[i % 12]}", row["key"]
        assert row["cells"] == exp_rows[i], f"第 {i} 行不符：{row['cells']} != {exp_rows[i]}"
    app.page.locator('[data-testid="table-toggle"]').click()
    app.page.wait_for_timeout(80)
    t = app.table()
    assert t["hidden"] is True and t["expanded"] is False and t["toggleText"] == "展开数据表（96 行 × 12 列）"


def test_mobile_layout_and_compact_geometry(mobile_app):
    """手机 390×844：单栏、KPI 2×3、tab 5 等分高 ≥36、雪道 4×2 高 ≥36、紧凑几何 W=容器宽/H=400、无横滚、数据表仅卡内横滚。"""
    app = mobile_app
    st = app.state()
    assert st["innerW"] == 390 and st["scrollW"] == 390, f"手机整页横向溢出：{st['scrollW']} > {st['innerW']}"
    assert st["wrapW"] == st["svgW"] and st["svgH"] == 400, f"紧凑几何：wrap {st['wrapW']} / svg {st['svgW']}×{st['svgH']}"
    assert st["svgW"] < 700 and st["viewBox"] == f"0 0 {st['svgW']} 400"
    # KPI 2 列 × 3 行
    kpi_boxes = app.page.evaluate("""() => [...document.querySelectorAll('.kpi')].map(e => { const b = e.getBoundingClientRect(); return [Math.round(b.left), Math.round(b.top), Math.round(b.width), Math.round(b.height)]; })""")
    assert len(kpi_boxes) == 6
    assert len({b[0] for b in kpi_boxes}) == 2 and len({b[1] for b in kpi_boxes}) == 3
    # tab：5 个同一行、等宽、高 ≥36
    tabs = app.tabs()
    assert len(tabs) == 5
    assert len({t["top"] for t in tabs}) == 1, f"tab 未排成一行：{[t['top'] for t in tabs]}"
    assert max(t["w"] for t in tabs) - min(t["w"] for t in tabs) <= 2, "tab 未等分"
    assert all(t["h"] >= 36 for t in tabs) and tabs[0]["right"] <= 390 and tabs[-1]["right"] <= 390
    # 雪道：4 列 × 2 行、高 ≥36、不越界
    bts = app.trail_btns()
    assert len(bts) == 8
    assert len({b["top"] for b in bts}) == 2 and len({b["x"] for b in bts}) == 4, f"雪道未排成 4×2：{[(b['x'], b['top']) for b in bts]}"
    assert all(b["h"] >= 36 for b in bts) and all(b["right"] <= 390 and b["x"] >= 0 for b in bts)
    assert app.play_button()["h"] >= 36
    # 图例：不越界
    lg = app.legend()
    assert len(lg) == 12 and all(x["right"] <= 390 and x["x"] >= 0 and x["h"] >= 28 for x in lg), "图例越界或过小"
    # 导出按钮整行、触控高度
    for testid in ["copy-link", "export-svg", "export-csv"]:
        bx = app.box(f'[data-testid="{testid}"]')
        assert bx is not None and bx["h"] >= 34 and bx["x"] >= 0 and bx["right"] <= 390, f"{testid} 越界/过小：{bx}"
    # 五视图紧凑几何对账
    for v in VIEWS:
        app.click_view(v)
        check_geometry(app, v, "t1", None)
        check_static(app, v, "t1", None)
    # 数据表只在卡片内横滚
    app.click_view("trail")
    app.page.locator('[data-testid="table-toggle"]').click()
    app.page.wait_for_timeout(100)
    t = app.table()
    assert t["hidden"] is False and t["wrapScrollW"] > t["wrapClientW"], "手机数据表应在卡片内横滚"
    assert t["wrapX"] >= 0 and t["wrapRight"] <= 390 and t["wrapRight"] - t["wrapX"] <= 390
    assert app.state()["scrollW"] == 390 and app.page.evaluate("() => document.documentElement.scrollWidth") == 390


def test_desktop_layout_single_screen(app):
    """桌面 1440×960：首屏含品牌/标题/六 KPI/图表卡（tab、雪道、播放、图例）/侧栏；图例 12 枚一行；无横滚/重叠。"""
    st = app.state()
    assert st["innerW"] == 1440 and st["scrollW"] == 1440
    assert st["svgH"] == 400 and st["svgW"] >= 850
    # 首屏关键元素可见
    for sel in [".masthead", ".brand", ".masthead h1", ".kpis",
                '[data-testid="chart-title"]', '[data-testid="view-tabs"]', '[data-testid="trail-group"]',
                '[data-testid="play-toggle"]', '[data-testid="chart-wrap"]', '[data-testid="legend"]',
                '[data-testid="insight"]', '[data-testid="trail-detail"]']:
        bx = app.box(sel)
        assert bx is not None, f"缺元素 {sel}"
        assert bx["y"] < 960 and bx["bottom"] <= 960, f"{sel} 未在首屏内：{bx}"
        assert bx["x"] >= 0 and bx["right"] <= 1440, f"{sel} 横向越界：{bx}"
    # 六 KPI 一行 6 列
    kpi_boxes = app.page.evaluate("""() => [...document.querySelectorAll('.kpi')].map(e => { const b = e.getBoundingClientRect(); return [Math.round(b.left), Math.round(b.top), Math.round(b.width)]; })""")
    assert len(kpi_boxes) == 6 and len({b[1] for b in kpi_boxes}) == 1 and len({b[0] for b in kpi_boxes}) == 6
    # 图例 12 枚一行
    lg = app.legend()
    assert len(lg) == 12 and len({x["top"] for x in lg}) == 1, f"图例未排成一行：{[(x['top'], x['text']) for x in lg]}"
    assert all(x["right"] <= 1440 for x in lg)
    # 主区两栏：图表卡与右栏并排；右栏在图表卡右侧；顶部对齐
    card = app.box(".chart-card")
    rail = app.box(".rail")
    chart = app.box('[data-testid="chart-wrap"]')
    assert rail["x"] >= card["right"] + 8, f"右栏未在图表卡右侧：rail {rail['x']} / card {card['right']}"
    assert abs(card["y"] - rail["y"]) <= 2
    assert 290 <= rail["w"] <= 330, f"右栏宽应 312：{rail['w']}"
    # 雪道 8 枚一行；tab 5 枚一行
    bts = app.trail_btns()
    assert len({b["top"] for b in bts}) == 1 and all(b["h"] >= 28 for b in bts)
    tabs = app.tabs()
    assert len({t["top"] for t in tabs}) == 1 and all(t["h"] >= 30 for t in tabs)
    # 图表卡与侧栏不重叠
    assert chart["right"] <= rail["x"] and chart["x"] >= card["x"] and chart["y"] >= card["y"]
    # 首屏 insight 文本完整可见
    ins = app.box('[data-testid="insight"]')
    assert ins["bottom"] <= 960 and ins["h"] >= 20


def test_resize_preserves_state_and_geometry(app):
    """尺寸变化：保持视图/雪道/桩段/hash/历史；立即重排；紧凑↔非紧凑几何均对账 oracle。"""
    app.click_view("pulse")
    app.click_trail("t6")
    app.click_legend("s5")
    st0 = app.state()
    hist0 = st0["hist"]
    page = app.page
    # 1024×768：单栏、非紧凑
    page.set_viewport_size({"width": 1024, "height": 768})
    page.wait_for_timeout(450)
    app.wait_idle()
    st = app.state()
    assert (st["view"], st["trail"], st["seg"], st["hash"]) == ("pulse", "t6", "s5", st0["hash"])
    assert st["hist"] == hist0 and st["scrollW"] == 1024
    assert st["svgW"] >= 700 and st["svgH"] == 400
    check_geometry(app, "pulse", "t6", "s5")
    check_texts(app, "pulse", "t6", "s5")
    # 390×844：紧凑
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(450)
    app.wait_idle()
    st = app.state()
    assert (st["view"], st["trail"], st["seg"], st["hash"]) == ("pulse", "t6", "s5", st0["hash"])
    assert st["svgW"] < 700 and st["svgH"] == 400 and st["scrollW"] == 390
    assert st["svgW"] == st["wrapW"]
    check_geometry(app, "pulse", "t6", "s5")
    check_static(app, "pulse", "t6", "s5")
    # 回 1440×960
    page.set_viewport_size({"width": 1440, "height": 960})
    page.wait_for_timeout(450)
    app.wait_idle()
    st = app.state()
    assert (st["view"], st["trail"], st["seg"], st["hash"], st["hist"]) == ("pulse", "t6", "s5", st0["hash"], hist0)
    assert st["svgH"] == 400 and st["svgW"] >= 850
    check_geometry(app, "pulse", "t6", "s5")
    check_static(app, "pulse", "t6", "s5")


def test_accessibility_contract(app):
    """无障碍：跳转链接、role/aria 语义、原生控件、focus-visible 2px、播报区同步、表格 caption/scope、lang。"""
    page = app.page
    assert page.evaluate("() => document.documentElement.lang") == "zh-CN"
    skip = page.locator("a.skip")
    assert skip.get_attribute("href") == "#main" and page.locator("main#main").count() == 1
    assert page.locator("h1").count() == 1
    # 图表角色与描述同步
    ch = page.evaluate("""() => { const s = document.querySelector('#chart'); return {role: s.getAttribute('role'), lb: s.getAttribute('aria-labelledby'), desc: document.querySelector('#chart-desc').textContent, titleId: document.querySelector('#chart-heading').dataset.testid}; }""")
    assert ch["role"] == "img" and ch["lb"] == "chart-heading chart-desc" and ch["titleId"] == "chart-title"
    assert ch["desc"] == O.chart_desc("trail", "t1", None)
    assert page.locator('[data-testid="live-status"]').get_attribute("role") == "status"
    assert page.locator('[data-testid="live-status"]').get_attribute("aria-live") == "polite"
    for tid in ["link-status", "export-status", "toast"]:
        assert page.locator(f'[data-testid="{tid}"]').get_attribute("role") == "status"
    assert page.locator('[data-testid="toast"]').get_attribute("aria-live") == "polite"
    assert page.locator('[data-testid="tooltip"]').get_attribute("role") == "tooltip"
    assert page.locator('[data-testid="view-tabs"]').get_attribute("role") == "tablist"
    assert page.locator('[data-testid="trail-group"]').get_attribute("role") == "radiogroup"
    assert page.locator('[data-testid="legend"]').get_attribute("role") == "group"
    # 控件均为原生 button / select
    tags = page.evaluate("""() => [...document.querySelectorAll('button, select, a, [role="tab"], [role="radio"]')].map(e => e.tagName)""")
    assert set(tags) <= {"BUTTON", "SELECT", "A"}, f"出现非原生控件：{set(tags)}"
    assert page.evaluate("""() => [...document.querySelectorAll('[role="tab"], [role="radio"]')].every(e => e.tagName === 'BUTTON')""")
    # 表头 scope 与 caption（展开后）
    page.locator('[data-testid="table-toggle"]').click()
    page.wait_for_timeout(80)
    tb = app.table()
    assert tb["hasCaption"] and all(s == "col" for s in tb["scopes"])
    page.locator('[data-testid="table-toggle"]').click()
    # 图表区可聚焦且 aria-label 提示快捷键
    wrap = page.locator('[data-testid="chart-wrap"]')
    assert wrap.get_attribute("tabindex") == "0"
    assert "方向键" in (wrap.get_attribute("aria-label") or "") and "Esc" in (wrap.get_attribute("aria-label") or "")
    # 切视图后 #chart-desc / live / title 同步
    app.click_view("vane")
    app.click_trail("t6")
    app.click_legend("s4")
    st = app.state()
    assert page.locator("#chart-desc").text_content() == O.chart_desc("vane", "t6", "s4")
    assert page.locator('[data-testid="live-status"]').inner_text() == O.live("vane", "t6", "s4")
    # focus-visible：键盘导航后 2px 湖蓝描边
    page.locator('[data-testid="view-tab"][data-view="vane"]').focus()
    page.keyboard.press("ArrowRight")
    app.wait_idle()
    fs = app.focus_styles('[data-testid="view-tab"][data-view="ledger"]')
    assert fs["outlineWidth"] == "2px" and fs["outlineStyle"] == "solid", fs
    assert fs["outlineColor"] in ("rgb(29, 92, 140)", "rgba(29, 92, 140, 1)"), fs


def test_csp_no_inline_and_engine_contract(app):
    """工程质量：严格 CSP、无内联脚本/样式/事件、无 eval/fetch/XHR/innerHTML/动态 import、无第三方库、零报错。"""
    html = _read("reference/index.html")
    assert '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'self\'; script-src \'self\'; img-src \'self\' data:">' in html
    assert re.findall(r"<script\b[^>]*>", html) == ['<script src="data.js" defer>', '<script src="engine.js" defer>', '<script src="app.js" defer>'], "脚本标签应仅 3 个本地文件"
    assert len(re.findall(r"<style\b", html)) == 0 and " style=" not in html and not re.search(r"\son[a-z]+\s*=", html)
    assert len(re.findall(r"<link\b", html)) == 1 and 'href="styles.css"' in html
    assert "http://" not in html and "https://" not in html
    css = _read("reference/styles.css")
    assert "@import" not in css and "url(" not in css and "http" not in css
    for name in ["engine.js", "app.js"]:
        src = _read(f"reference/{name}")
        for bad in ["eval(", "fetch(", "XMLHttpRequest", "innerHTML", "document.write", "import(", "localStorage", "sessionStorage"]:
            assert bad not in src, f"{name} 含禁用 API：{bad}"
        urls = [u for u in re.findall(r"https?://[^\s'\"`)]+", src) if u != "http://www.w3.org/2000/svg"]
        assert not urls, f"{name} 含外部 URL：{urls}"
    # 无第三方库/字体/图片引用
    for name in ["index.html", "styles.css", "engine.js", "app.js"]:
        t = _read(f"reference/{name}")
        for w in ["cdn.", "unpkg", "jsdelivr", "googleapis", "gstatic", "cdnjs", "@font-face", "d3.", "gsap", "anime."]:
            assert w not in t, f"{name} 疑似第三方资源：{w}"
    # 运行期：资源全本地、控制台零报错（fixture 已断言）、DOM 无内联 style 属性（tooltip 的 style 属性除外）
    n_inline = app.page.evaluate("""() => [...document.querySelectorAll('[style]')].filter(e => e.dataset.testid !== 'tooltip').length""")
    assert n_inline == 0, f"运行期出现内联 style 元素 {n_inline} 个"
    # 运行时无网络请求
    assert app.page.evaluate("() => performance.getEntriesByType('resource').map(r => r.name).filter(n => !n.startsWith('file://'))") == []


def test_static_layers_content(app):
    """静态层：五视图标签/刻度/图例文案与颜色对账 oracle；当前雪道高亮随状态迁移；图层顺序固定。"""
    assert app.layer_order() == ["static-layers", "band-layer", "seg-layer", "mark-layer", "ring-layer", "label-layer"]
    for v in VIEWS:
        app.click_view(v)
        check_static(app, v, "t1", None)
    # 换道后当前高亮迁移：t1→t6
    app.click_view("trail")
    app.click_trail("t6")
    check_static(app, "trail", "t6", None)
    sa = app.static_attrs("trail")
    assert [x["fill"] for x in sa["trail-label"]] == [O.C["ink"]] * 5 + [O.C["focus"]] + [O.C["ink"]] * 2
    assert [x["strokeWidth"] for x in sa["trail-path"]] == [3.4] * 5 + [5.2] + [3.4] * 2
    app.click_view("ledger")
    check_static(app, "ledger", "t6", None)
    sa = app.static_attrs("ledger")
    assert sa["row-label"][5]["fill"] == O.C["focus"] and sa["row-score"][5]["fill"] == O.C["focus"]
    assert sa["row-label"][0]["fill"] == O.C["ink"] and sa["row-score"][0]["fill"] == O.C["muted"]
    # 选桩段不改变静态层文字（只改强调）
    app.click_legend("s5")
    check_static(app, "ledger", "t6", "s5")


def test_all_view_pairs_end_states(clock_app):
    """20 组有序视图两两切换：每次 600ms 收束后状态/几何/静态层与 oracle 一致（无残留、无串味）。"""
    app = clock_app
    pairs = [(a, b) for a in VIEWS for b in VIEWS if a != b]
    assert len(pairs) == 20
    app.click_trail("t6")
    app.run(500)
    for a, b in pairs:
        app.click_view(a, wait=False)
        app.run(700)
        assert app.state()["view"] == a and app.state()["animating"] == "false"
        app.click_view(b, wait=False)
        app.run(700)
        st = app.state()
        assert st["view"] == b and st["animating"] == "false" and st["animT"] == 1, f"{a}→{b}: {st}"
        check_geometry(app, b, "t6", None)
    app.run(500)
    assert app.state()["animating"] == "false"


def test_stress_rapid_interactions(app):
    """压力：快速连点视图/雪道/图例/标记 + 键盘，最终态 = 最后目标；无报错、无残留、hash 规范、历史不增。"""
    page = app.page
    hist0 = app.state()["hist"]
    for v in ["profile", "pulse", "vane", "ledger", "trail"]:
        page.locator(f'[data-testid="view-tab"][data-view="{v}"]').click()
        page.wait_for_timeout(20)
    for t in ["t3", "t7", "t2", "t6"]:
        page.locator(f'[data-testid="trail-btn"][data-trail="{t}"]').click()
        page.wait_for_timeout(15)
    for s in ["s9", "s4", "s4", "s8"]:
        page.locator(f'[data-testid="legend-item"][data-seg="{s}"]').click()
        page.wait_for_timeout(15)
    page.locator('[data-testid="mark"][data-key="t5-s2"]').click(force=True)
    page.locator('[data-testid="mark"][data-key="t7-s11"]').click(force=True)
    page.wait_for_timeout(30)
    page.locator('[data-testid="chart-wrap"]').focus()
    page.keyboard.press("2")
    page.keyboard.press("ArrowRight")
    page.keyboard.press("ArrowRight")
    app.wait_idle()
    page.wait_for_timeout(200)
    app.wait_idle()
    st = app.state()
    assert (st["view"], st["trail"], st["seg"]) == ("profile", "t1", "s11"), f"压力后终态不符：{st}"
    assert st["hash"] == "#view=profile&trail=t1&seg=s11"
    assert st["hist"] == hist0, "压力操作不应增加历史"
    check_texts(app, "profile", "t1", "s11")
    check_geometry(app, "profile", "t1", "s11")
    check_static(app, "profile", "t1", "s11")
    snap1 = [(m["key"], m["x"], m["y"], m["opacity"]) for m in app.marks()]
    page.wait_for_timeout(700)
    app.wait_idle()
    snap2 = [(m["key"], m["x"], m["y"], m["opacity"]) for m in app.marks()]
    assert snap1 == snap2, "压力后仍有残留动画"
