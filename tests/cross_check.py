# -*- coding: utf-8 -*-
"""跨题包逐文件 SHA-256 比对 + 视图 / 主题词去重核对（去重证据）。

用法（包根）：
    python tests/cross_check.py --out evidence/cross-check.txt ../clawhunt-*
"""
from __future__ import annotations

import argparse
import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "node_modules", ".venv", "tmp"}
THEME_WORDS = ["霜岭雪道", "霜岭雪场", "雪道巡检", "FROST RIDGE", "白桦径", "云杉道", "松针坡", "寒星道", "雪狐径", "鹰嘴崖", "雾凇岭", "极光道", "雪深柱阵", "风矢场", "压雪"]
MY_VIEWS = {"trail", "profile", "pulse", "vane", "ledger"}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def collect(root: Path):
    out = {}
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        out[str(rel).replace("\\", "/")] = sha256(p.read_bytes())
    return out


def view_ids(path: Path):
    views = set()
    for rel in ["reference/engine.js", "reference/app.js", "reference/index.html", "reference/data.js", "input/data/meta.json"]:
        f = path / rel
        if not f.is_file():
            continue
        try:
            txt = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for m in re.findall(r"data-view=\"([a-z]+)\"", txt):
            views.add(m)
        m = re.search(r"var\s+VIEWS\s*=\s*\[([^\]]+)\]", txt)
        if m:
            views |= set(re.findall(r"['\"]([a-z]+)['\"]", m.group(1)))
        m = re.search(r'"views"\s*:\s*\[(.*?)\]', txt)
        if m:
            views |= set(re.findall(r'"id"\s*:\s*"([a-z]+)"', m.group(1)))
    return views


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="")
    ap.add_argument("others", nargs="*")
    args = ap.parse_args()
    mine = collect(ROOT)
    lines = [
        "# 跨题包逐文件 SHA-256 比对（去重核对）",
        f"本包：{ROOT.name}（霜岭雪道巡检志 · 2026 开板前 96 段雪况与风险清查），共 {len(mine)} 个文件（排除 .git / 缓存 / tmp）。",
        "",
        "## 比对范围与算法",
        "- 范围：同批「B1 Visual Coding 图表切换过渡」系列已交付/在制题包（`../clawhunt-*`，不含本包）；他人在制单与未交付包不在本机可核验范围。",
        "- 文件哈希：逐文件 SHA-256；仅当相对路径与哈希同时相同才计为「逐字节相同」。",
        "- 视图家族：本包视图 id = `trail / profile / pulse / vane / ledger`（雪道图 / 纵剖面 / 雪深柱阵 / 风矢场 / 巡检台账）；对照他包 `input/data/meta.json` 或 `reference/` 的视图 id 集合。",
        "- 主题词：本包专属词 = 霜岭雪道、霜岭雪场、雪道巡检、FROST RIDGE、白桦径、云杉道、松针坡、寒星道、雪狐径、鹰嘴崖、雾凇岭、极光道、雪深柱阵、风矢场、压雪；检查是否出现在他包 `brief.md`。",
        "- 复跑：`python tests/cross_check.py --out evidence/cross-check.txt ../clawhunt-*`；指纹：`python identify.py`。",
        "",
        "## 比对结果",
    ]
    total_same = 0
    targets = []
    for other in args.others:
        if any(ch in other for ch in "*?["):
            targets.extend(sorted(str(p) for p in ROOT.glob(other) if p.is_dir() and p.resolve() != ROOT))
        else:
            targets.append(other)
    overlap = []
    hit_words = []
    for other in targets:
        path = (ROOT / other).resolve() if not Path(other).is_absolute() else Path(other)
        label = path.name
        if not path.is_dir():
            lines.append(f"- {label}：目录不存在，跳过")
            continue
        theirs = collect(path)
        same = sorted(f for f, h in mine.items() if theirs.get(f) == h)
        total_same += len(same)
        views = view_ids(path)
        common = sorted(views & MY_VIEWS)
        if common and path.name != ROOT.name:
            overlap.append((label, common))
        brief = path / "brief.md"
        topic_hits = []
        if brief.is_file():
            txt = brief.read_text(encoding="utf-8", errors="replace")
            topic_hits = [w for w in THEME_WORDS if w in txt]
            if topic_hits:
                hit_words.append((label, topic_hits))
        lines.append(f"- {label}（{len(theirs)} 个文件）：逐字节相同 {len(same)} 个；其视图 id 集合 = {sorted(views) or '未解析'}；主题词命中 {topic_hits or '无'}")
        for f in same:
            lines.append(f"    · {f}")
    lines += [
        "",
        "## 结论",
        f"- 与所比对的 {len(targets)} 个同批题包逐字节相同文件合计 **{total_same} 个**；视图 id 交集 {overlap or '无'}；主题词命中 {hit_words or '无'}。",
        "- 题面（霜岭雪场开板前巡检：8 条雪道 × 12 个桩段 = 96 段原始读数）、场景（雪场雪道/压雪/风矢）、视图家族（盘山雪道点图 / 海拔纵剖面 / 雪深柱阵 / 风向风速箭头场 / 巡检验讫台账）、视觉（雪原晨白 + 深湖蓝 + 松绿/琥珀/珊瑚 + 宋体标题 + 纯蓝/紫/棕雪道色）、数据与测试均为独立内容。",
        "- 逐字节相同为 0 只排除「复制粘贴」；语义近似由验收方结合上表场景/数据/视图/机制人工判断。",
    ]
    text = "\n".join(lines) + "\n"
    if args.out:
        (ROOT / args.out).write_bytes(text.encode("utf-8"))
    print(text)
    return 0 if (total_same == 0 and not overlap and not hit_words) else 1


if __name__ == "__main__":
    raise SystemExit(main())
