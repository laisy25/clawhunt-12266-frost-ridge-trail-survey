# -*- coding: utf-8 -*-
"""霜岭雪道巡检志 · 独立复算 oracle。

只读 `input/data/` 的原始读数、雪道/桩段元数据与 rules.json；不引用 `reference/` 的任何派生实现。
参考成品（reference/engine.js）与验收断言（tests/test_story.py）都以本文件为第三方对账口径。

用法：
  python tests/oracle.py                # 打印全量派生值与边界锚点（供出题/复核）
  python tests/oracle.py --out FILE     # 写入 evidence/oracle.txt
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "input" / "data"

# 颜色（与 input/design/tokens.json、reference/engine.js 一致）
C = {
    "bg": "#F2F6FA", "paper": "#FFFFFF", "ink": "#12283C", "inkSoft": "#33475B", "muted": "#5C7286",
    "faint": "#8FA3B5", "rule": "#D5E1EB", "ruleSoft": "#E6EEF5",
    "accent": "#1D5C8C", "accentDeep": "#164A73", "accentSoft": "#E6F0F8",
    "safe": "#2E8B6E", "watch": "#D99A2B", "high": "#D9534F", "white": "#FFFFFF",
    "select": "#E07A3F", "focus": "#1D5C8C",
    "trail": {
        "t1": "#2B5F8E", "t2": "#3C7FB0", "t3": "#5B6FA8", "t4": "#7C5E9E",
        "t5": "#8E5A86", "t6": "#2E7E86", "t7": "#5E7A99", "t8": "#8A6A4F",
    },
    "verdict": {"可开放": "#2E8B6E", "整改后可开放": "#B7791F", "暂缓开放": "#C0392B"},
}
RISK_NAME = {"safe": "安全", "watch": "注意", "high": "高风险"}
RISK_COLOR = {"safe": C["safe"], "watch": C["watch"], "high": C["high"]}
RISK_SEVERITY = {"safe": 0, "watch": 1, "high": 2}

# 视图几何常量（与 brief §4.3 一致）
VIEW_IDS = ["trail", "profile", "pulse", "vane", "ledger"]
DUR = {"view": 600, "trail": 420, "seg": 260, "mark": 280}
PLAY_MS = 1400
PLAY_REDUCED_MS = 1200
SPEEDS = [0.5, 1, 2]

# 桩段标签（由 segments.json 生成，这里只做兜底）
SEG_LABELS = ["0–100 m", "100–200 m", "200–300 m", "300–400 m", "400–500 m", "500–600 m",
              "600–700 m", "700–800 m", "800–900 m", "900–1000 m", "1000–1100 m", "1100–1200 m"]


def half_up(num: int, den: int) -> int:
    """非负整数半入：floor((2*num + den) / (2*den))。"""
    return (2 * num + den) // (2 * den)


def f1(tenths: int) -> str:
    """十分位整数 → 1 位小数字符串。"""
    return f"{tenths / 10:.1f}"


def esc(s) -> str:
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


class Oracle:
    def __init__(self, data_dir: Path | None = None):
        self.C = C
        d = Path(data_dir) if data_dir else DATA
        self.trails = {x["id"]: x for x in json.loads((d / "trails.json").read_text(encoding="utf-8"))["trails"]}
        self.trail_ids = list(self.trails.keys())
        self.segs = {x["id"]: x for x in json.loads((d / "segments.json").read_text(encoding="utf-8"))["segments"]}
        self.seg_ids = list(self.segs.keys())
        self.rules = json.loads((d / "rules.json").read_text(encoding="utf-8"))
        self.meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
        self.views = [v["id"] for v in self.meta["views"]]
        self.view = {v["id"]: v for v in self.meta["views"]}
        self.hints = {v["id"]: v["hint"] for v in self.meta["views"]}
        rows = (d / "readings.csv").read_text(encoding="utf-8").strip().split("\n")
        head = rows[0].split(",")
        self.readings = {}
        for line in rows[1:]:
            vals = line.split(",")
            x = dict(zip(head, vals))
            key = (x["trail"], x["segment"])
            self.readings[key] = {
                "trail": x["trail"], "segment": x["segment"],
                "elev_m": int(x["elev_m"]), "slope_tenths": int(x["slope_tenths"]),
                "snow_cm": int(x["snow_cm"]), "hardness": int(x["hardness"]),
                "wind_tenths": int(x["wind_tenths"]), "wind_dir_deg": int(x["wind_dir_deg"]),
                "vis_tenths": int(x["vis_tenths"]),
            }
        self.trail_index = {t: i for i, t in enumerate(self.trail_ids)}
        self.seg_index = {s: i for i, s in enumerate(self.seg_ids)}
        self._build()

    # ------------------------------------------------------------------ 规则/派生
    def wind_name(self, deg: int) -> str:
        r = self.rules
        idx = int(((deg + r["wind_name_offset"]) % 360) // r["wind_name_step"]) % 8
        return r["wind_names"][idx]

    def risk(self, x: dict) -> str:
        r = self.rules["risk"]
        h, w = r["high"], r["watch"]
        if (x["wind_tenths"] >= h["wind_min"] or x["vis_tenths"] <= h["vis_max"]
                or x["snow_cm"] < h["snow_below"] or x["hardness"] >= h["hardness_min"]
                or (x["slope_tenths"] >= h["steep_slope_min"] and x["snow_cm"] < h["steep_snow_below"])):
            return "high"
        if (x["wind_tenths"] >= w["wind_min"] or x["vis_tenths"] <= w["vis_max"]
                or x["snow_cm"] < w["snow_below"] or x["hardness"] >= w["hardness_min"]
                or x["hardness"] <= w["hardness_max"] or x["slope_tenths"] >= w["slope_min"]):
            return "watch"
        return "safe"

    def need_groom(self, x: dict) -> bool:
        g = self.rules["groom"]
        return x["hardness"] >= g["hardness_min"] or x["snow_cm"] < g["snow_below"]

    def difficulty(self, max_slope_tenths: int) -> str:
        d = self.rules["difficulty"]
        if max_slope_tenths < d["intermediate_at"]:
            return "初级"
        if max_slope_tenths < d["advanced_at"]:
            return "中级"
        if max_slope_tenths < d["expert_at"]:
            return "高级"
        return "专家"

    def verdict_of(self, high: int, watch: int, groom: int, mean_snow_tenths: int) -> str:
        v = self.rules["verdict"]
        if high >= 1:
            return "暂缓开放"
        if watch <= v["max_watch"] and groom <= v["max_groom"] and mean_snow_tenths >= v["min_mean_snow_tenths"]:
            return "可开放"
        return "整改后可开放"

    def _build(self):
        self.risk_map = {}
        self.groom_map = {}
        self.wind_name_map = {}
        for key, x in self.readings.items():
            self.risk_map[key] = self.risk(x)
            self.groom_map[key] = self.need_groom(x)
            self.wind_name_map[key] = self.wind_name(x["wind_dir_deg"])

        # ---- 雪道级
        self.trail_stats = {}
        for tid in self.trail_ids:
            tr = self.trails[tid]
            xs = [self.readings[(tid, s)] for s in self.seg_ids]
            ks = [(tid, s) for s in self.seg_ids]
            risks = [self.risk_map[k] for k in ks]
            high, watch, safe = risks.count("high"), risks.count("watch"), risks.count("safe")
            groom = sum(1 for k in ks if self.groom_map[k])
            snow_sum = sum(x["snow_cm"] for x in xs)
            hard_sum = sum(x["hardness"] for x in xs)
            slope_sum = sum(x["slope_tenths"] for x in xs)
            wind_sum = sum(x["wind_tenths"] for x in xs)
            mean_snow = half_up(snow_sum * 10, 12)
            mean_hard = half_up(hard_sum * 10, 12)
            mean_slope = half_up(slope_sum, 12)
            mean_wind = half_up(wind_sum, 12)
            safety = half_up(safe * 1000, 12)
            max_slope = max(x["slope_tenths"] for x in xs)
            max_slope_seg = next(s for s in self.seg_ids if self.readings[(tid, s)]["slope_tenths"] == max_slope)
            max_wind = max(x["wind_tenths"] for x in xs)
            max_wind_seg = next(s for s in self.seg_ids if self.readings[(tid, s)]["wind_tenths"] == max_wind)
            min_snow = min(x["snow_cm"] for x in xs)
            min_snow_seg = next(s for s in self.seg_ids if self.readings[(tid, s)]["snow_cm"] == min_snow)
            max_snow = max(x["snow_cm"] for x in xs)
            max_snow_seg = next(s for s in self.seg_ids if self.readings[(tid, s)]["snow_cm"] == max_snow)
            min_wind = min(x["wind_tenths"] for x in xs)
            min_wind_seg = next(s for s in self.seg_ids if self.readings[(tid, s)]["wind_tenths"] == min_wind)
            n20 = sum(1 for x in xs if x["snow_cm"] < 20)
            n30 = sum(1 for x in xs if x["snow_cm"] < 30)
            n90 = sum(1 for x in xs if x["wind_tenths"] >= 90)
            n120 = sum(1 for x in xs if x["wind_tenths"] >= 120)
            # 关注段：风险严重度最高、并列取桩段序小者
            sev = [RISK_SEVERITY[self.risk_map[(tid, s)]] for s in self.seg_ids]
            watch_seg = self.seg_ids[sev.index(max(sev))]
            verdict = self.verdict_of(high, watch, groom, mean_snow)
            self.trail_stats[tid] = {
                "id": tid, "high": high, "watch": watch, "safe": safe, "groom": groom,
                "safety_tenths": safety, "mean_snow_tenths": mean_snow, "mean_hard_tenths": mean_hard,
                "mean_slope_tenths": mean_slope, "mean_wind_tenths": mean_wind,
                "max_slope_tenths": max_slope, "max_slope_seg": max_slope_seg,
                "max_wind_tenths": max_wind, "max_wind_seg": max_wind_seg,
                "min_snow_cm": min_snow, "min_snow_seg": min_snow_seg,
                "max_snow_cm": max_snow, "max_snow_seg": max_snow_seg,
                "min_wind_tenths": min_wind, "min_wind_seg": min_wind_seg,
                "n20": n20, "n30": n30, "n90": n90, "n120": n120,
                "watch_seg": watch_seg, "verdict": verdict,
                "difficulty": self.difficulty(max_slope),
                "drop_m": tr["top_m"] - tr["bottom_m"],
            }
        # 安全率排名：并列同名次、后续跳号
        for tid in self.trail_ids:
            s = self.trail_stats[tid]["safety_tenths"]
            self.trail_stats[tid]["rank"] = 1 + sum(
                1 for u in self.trail_ids if self.trail_stats[u]["safety_tenths"] > s)

        # ---- 桩段级
        self.seg_stats = {}
        for sid in self.seg_ids:
            xs = [self.readings[(t, sid)] for t in self.trail_ids]
            ks = [(t, sid) for t in self.trail_ids]
            risks = [self.risk_map[k] for k in ks]
            groom = sum(1 for k in ks if self.groom_map[k])
            mean_elev = half_up(sum(x["elev_m"] for x in xs) * 10, 8)
            mean_slope = half_up(sum(x["slope_tenths"] for x in xs), 8)
            mean_snow = half_up(sum(x["snow_cm"] for x in xs) * 10, 8)
            mean_wind = half_up(sum(x["wind_tenths"] for x in xs), 8)
            steep_t = max(self.trail_ids, key=lambda t: (self.readings[(t, sid)]["slope_tenths"], -self.trail_index[t]))
            shallow_t = min(self.trail_ids, key=lambda t: (self.readings[(t, sid)]["snow_cm"], self.trail_index[t]))
            self.seg_stats[sid] = {
                "id": sid, "mean_elev_tenths": mean_elev, "mean_slope_tenths": mean_slope,
                "mean_snow_tenths": mean_snow, "mean_wind_tenths": mean_wind,
                "high": risks.count("high"), "watch": risks.count("watch"), "safe": risks.count("safe"),
                "groom": groom, "steepest": steep_t,
                "steepest_slope_tenths": self.readings[(steep_t, sid)]["slope_tenths"],
                "shallowest": shallow_t,
                "shallowest_snow_cm": self.readings[(shallow_t, sid)]["snow_cm"],
            }

        # ---- 全局
        all_keys = [(t, s) for t in self.trail_ids for s in self.seg_ids]
        self.all_keys = all_keys
        self.high_total = sum(1 for k in all_keys if self.risk_map[k] == "high")
        self.watch_total = sum(1 for k in all_keys if self.risk_map[k] == "watch")
        self.safe_total = sum(1 for k in all_keys if self.risk_map[k] == "safe")
        self.groom_total = sum(1 for k in all_keys if self.groom_map[k])
        self.mean_snow_all = half_up(sum(self.readings[k]["snow_cm"] for k in all_keys) * 10, 96)
        self.open_total = sum(1 for t in self.trail_ids if self.trail_stats[t]["verdict"] == "可开放")
        self.rectify_total = sum(1 for t in self.trail_ids if self.trail_stats[t]["verdict"] == "整改后可开放")
        self.hold_total = sum(1 for t in self.trail_ids if self.trail_stats[t]["verdict"] == "暂缓开放")
        self.high_rate = half_up(self.high_total * 1000, 96)
        self.safe_rate = half_up(self.safe_total * 1000, 96)
        self.groom_rate = half_up(self.groom_total * 1000, 96)
        self.high_trails = [t for t in self.trail_ids if self.trail_stats[t]["high"] >= 1]
        self.shallowest_key = min(all_keys, key=lambda k: (self.readings[k]["snow_cm"], all_keys.index(k)))
        self.windiest_key = max(all_keys, key=lambda k: (self.readings[k]["wind_tenths"], -all_keys.index(k)))
        self.steepest_key = max(all_keys, key=lambda k: (self.readings[k]["slope_tenths"], -all_keys.index(k)))

    # ------------------------------------------------------------------ 基础访问
    def trail(self, tid):
        return self.trails[tid]

    def seg(self, sid):
        return self.segs[sid]

    def seg_label(self, sid):
        return self.segs[sid]["label"]

    def key(self, tid, sid):
        return f"{tid}-{sid}"

    def raw(self, tid, sid):
        return self.readings[(tid, sid)]

    def risk_of(self, tid, sid):
        return self.risk_map[(tid, sid)]

    def risk_text(self, tid, sid):
        return RISK_NAME[self.risk_map[(tid, sid)]]

    # ------------------------------------------------------------------ 文案
    def chart_title(self, view, tid):
        return f"{self.view[view]['name']} · {self.trails[tid]['name']}"

    def eyebrow(self, view):
        return f"视图 {self.view[view]['index']} / 5"

    def subtitle(self, view):
        return self.view[view]["subtitle"]

    def hint(self, view):
        return self.hints[view]

    def live(self, view, tid, seg=None):
        t = self.trail_stats[tid]
        s = f"当前：{self.view[view]['name']} · {self.trails[tid]['name']}（{t['difficulty']}，安全率 {f1(t['safety_tenths'])}%，{t['verdict']}）"
        if seg:
            s += f" · 已选桩段：{self.seg_name(seg)}"
        return s

    def chart_desc(self, view, tid, seg=None):
        return f"视图：{self.view[view]['name']}；{self.live(view, tid, seg)}。{self.hints[view]}"

    def kpis(self):
        sh = self.shallowest_key
        wi = self.windiest_key
        return {
            "open": (f"{self.open_total} / 8", f"整改 {self.rectify_total} · 暂缓 {self.hold_total}"),
            "high": (f"{self.high_total} / 96", f"占比 {f1(self.high_rate)}% · 涉及 {len(self.high_trails)} 条雪道"),
            "safe": (f"{self.safe_total} / 96", f"占比 {f1(self.safe_rate)}%"),
            "groom": (f"{self.groom_total} / 96", f"占比 {f1(self.groom_rate)}%"),
            "snow": (f"{f1(self.mean_snow_all)} cm",
                     f"最浅 {self.trails[sh[0]]['name']} {self.seg_label(sh[1])} · {self.readings[sh]['snow_cm']} cm"),
            "wind": (f"{f1(self.readings[wi]['wind_tenths'])} m/s",
                     f"{self.trails[wi[0]]['name']} {self.seg_label(wi[1])} · {self.wind_name(self.readings[wi]['wind_dir_deg'])}风"),
        }

    def trail_chip(self, tid):
        return f"当前雪道 · 安全率第 {self.trail_stats[tid]['rank']}"

    def trail_tag(self, tid):
        tr = self.trails[tid]
        return f"{self.trail_stats[tid]['difficulty']} · {tr['aspect']}坡"

    def trail_rows(self, tid):
        t = self.trail_stats[tid]
        return [
            ("verdict", "综合判定", t["verdict"]),
            ("safety", "安全率", f"{f1(t['safety_tenths'])}%"),
            ("rank", "安全率排名", f"第 {t['rank']} / 8"),
            ("risk", "风险段", f"高风险 {t['high']} · 注意 {t['watch']} · 安全 {t['safe']}"),
            ("groom", "需压雪", f"{t['groom']} / 12 段"),
            ("meanSnow", "平均雪深", f"{f1(t['mean_snow_tenths'])} cm"),
            ("meanHardness", "平均硬度", f"{f1(t['mean_hard_tenths'])}"),
            ("maxSlope", "最大坡度", f"{f1(t['max_slope_tenths'])}°（{self.seg_label(t['max_slope_seg'])}）"),
            ("maxWind", "最大风速", f"{f1(t['max_wind_tenths'])} m/s（{self.seg_label(t['max_wind_seg'])}）"),
            ("drop", "落差", f"{t['drop_m']} m"),
            ("difficulty", "难度", t["difficulty"]),
            ("ranger", "巡检员", self.trails[tid]["ranger"]),
        ]

    def seg_name(self, sid):
        return f"{self.seg_label(sid)} · {self.segs[sid]['range']}"

    def seg_chip(self, tid, sid, selected):
        k = self.seg_index[sid] + 1
        if selected:
            return f"已选桩段 · 第 {k} 段"
        return f"{self.trails[tid]['name']} 关注段 · 第 {k} 段"

    def seg_def(self, sid):
        return f"桩段 {self.seg_label(sid)} 覆盖 {self.segs[sid]['range']}；八条雪道同段横向比较海拔、坡度、雪深与风速。"

    def seg_rows(self, sid):
        s = self.seg_stats[sid]
        return [
            ("elev", "平均海拔", f"{f1(s['mean_elev_tenths'])} m"),
            ("slope", "平均坡度", f"{f1(s['mean_slope_tenths'])}°"),
            ("snow", "平均雪深", f"{f1(s['mean_snow_tenths'])} cm"),
            ("wind", "平均风速", f"{f1(s['mean_wind_tenths'])} m/s"),
            ("risk", "风险分布", f"高风险 {s['high']} · 注意 {s['watch']} · 安全 {s['safe']}"),
            ("groom", "需压雪", f"{s['groom']} / 8"),
            ("steepest", "最陡雪道", f"{self.trails[s['steepest']]['name']} {f1(s['steepest_slope_tenths'])}°"),
            ("shallowest", "最浅雪道", f"{self.trails[s['shallowest']]['name']} {s['shallowest_snow_cm']} cm"),
        ]

    def insight(self, view, tid):
        tr = self.trails[tid]
        t = self.trail_stats[tid]
        if view == "trail":
            return (f"{tr['name']}（{t['difficulty']}）判定「{t['verdict']}」：安全率 {f1(t['safety_tenths'])}%，"
                    f"高风险 {t['high']} 段、注意 {t['watch']} 段、需压雪 {t['groom']} 段；"
                    f"最陡 {f1(t['max_slope_tenths'])}°（{self.seg_label(t['max_slope_seg'])}），"
                    f"最大风速 {f1(t['max_wind_tenths'])} m/s（{self.seg_label(t['max_wind_seg'])}）。"
                    f"全场可开放 {self.open_total}/8，高风险 {self.high_total}/96。")
        if view == "profile":
            return (f"{tr['name']}纵剖面：起点 {tr['top_m']} m → 终点 {tr['bottom_m']} m，落差 {t['drop_m']} m；"
                    f"平均坡度 {f1(t['mean_slope_tenths'])}°、最大坡度 {f1(t['max_slope_tenths'])}°（{self.seg_label(t['max_slope_seg'])}）；"
                    f"平均雪深 {f1(t['mean_snow_tenths'])} cm，平均硬度 {f1(t['mean_hard_tenths'])}。")
        if view == "pulse":
            return (f"{tr['name']}雪深柱阵：平均雪深 {f1(t['mean_snow_tenths'])} cm，"
                    f"最浅 {t['min_snow_cm']} cm（{self.seg_label(t['min_snow_seg'])}）、最深 {t['max_snow_cm']} cm（{self.seg_label(t['max_snow_seg'])}）；"
                    f"低于 20 cm 的桩段 {t['n20']} 段、低于 30 cm 的 {t['n30']} 段；需压雪 {t['groom']} 段。")
        if view == "vane":
            wn = self.wind_name(self.readings[(tid, t["max_wind_seg"])]["wind_dir_deg"])
            return (f"{tr['name']}风矢场：平均风速 {f1(t['mean_wind_tenths'])} m/s、最大风速 {f1(t['max_wind_tenths'])} m/s"
                    f"（{self.seg_label(t['max_wind_seg'])}，{wn}风）；≥ 9.0 m/s 的桩段 {t['n90']} 段、≥ 12.0 m/s 的 {t['n120']} 段；"
                    f"最弱 {f1(t['min_wind_tenths'])} m/s（{self.seg_label(t['min_wind_seg'])}）。")
        if view == "ledger":
            return (f"{tr['name']}巡检台账：安全率 {f1(t['safety_tenths'])}%（安全 {t['safe']}/12），判定「{t['verdict']}」；"
                    f"高风险 {t['high']} 段、注意 {t['watch']} 段、需压雪 {t['groom']} 段；平均雪深 {f1(t['mean_snow_tenths'])} cm。")
        raise KeyError(view)

    def focus_note(self, tid):
        t = self.trail_stats[tid]
        sid = t["watch_seg"]
        x = self.readings[(tid, sid)]
        return (f"{self.trails[tid]['name']} · 关注段 {self.seg_label(sid)}（{self.risk_text(tid, sid)}）："
                f"坡度 {f1(x['slope_tenths'])}° · 雪深 {x['snow_cm']} cm · 风速 {f1(x['wind_tenths'])} m/s")

    def tooltip(self, tid, sid):
        tr = self.trails[tid]
        x = self.readings[(tid, sid)]
        r = self.risk_of(tid, sid)
        return {
            "title": f"{tr['name']} · {self.seg_label(sid)} · {self.segs[sid]['range']}",
            "l1": f"海拔 {x['elev_m']} m · 坡度 {f1(x['slope_tenths'])}° · 雪深 {x['snow_cm']} cm",
            "l2": f"硬度 {x['hardness']} · 风速 {f1(x['wind_tenths'])} m/s（{self.wind_name(x['wind_dir_deg'])}风） · 能见度 {f1(x['vis_tenths'])} km",
            "l3": f"风险：{RISK_NAME[r]} · 需压雪：{'是' if self.groom_map[(tid, sid)] else '否'}",
        }

    # ------------------------------------------------------------------ 表格 / CSV
    def table_headers(self):
        return ["雪道", "桩段", "里程", "海拔(m)", "坡度(°)", "雪深(cm)", "雪面硬度", "风速(m/s)", "风向(°)", "能见度(km)", "风险等级", "需压雪"]

    def csv_headers(self):
        h = self.table_headers()
        h[2] = "里程(m)"
        return h

    def table_rows(self):
        out = []
        for tid in self.trail_ids:
            for sid in self.seg_ids:
                x = self.readings[(tid, sid)]
                out.append([
                    self.trails[tid]["name"], self.seg_label(sid), self.segs[sid]["range"],
                    str(x["elev_m"]), f1(x["slope_tenths"]), str(x["snow_cm"]), str(x["hardness"]),
                    f1(x["wind_tenths"]), str(x["wind_dir_deg"]), f1(x["vis_tenths"]),
                    RISK_NAME[self.risk_map[(tid, sid)]], "是" if self.groom_map[(tid, sid)] else "否",
                ])
        return out

    def csv_text(self):
        lines = [",".join(f'"{h}"' for h in self.csv_headers())]
        for row in self.table_rows():
            lines.append(",".join('"' + c.replace('"', '""') + '"' for c in row))
        return "\ufeff" + "\r\n".join(lines) + "\r\n"

    # ------------------------------------------------------------------ 几何
    @staticmethod
    def compact_of(W):
        return W < 700

    def marker_style(self, view, tid, sid, sel_trail, sel_seg, risk):
        cur = tid == sel_trail
        if sel_seg:
            if sid == sel_seg:
                return 1.0, C["select"], 2.2
            return 0.30, C["white"], 0.8
        table = {
            "trail": (1.0, 0.78, 1.6, 1.2),
            "profile": (1.0, 0.68, 1.6, 1.1),
            "pulse": (1.0, 0.62, 1.4, 1.0),
            "vane": (1.0, 0.68, 1.2, 0.8),
            "ledger": (1.0, 0.64, 1.6, 1.0),
        }
        on, off, sw_on, sw_off = table[view]
        return (on if cur else off), C["white"], (sw_on if cur else sw_off)

    # 各视图画框（与 reference/engine.js 的 *Frame 一一对应）
    def frame(self, view, W, H):
        cp = self.compact_of(W)
        if view == "trail":
            return {"compact": cp, "padL": 16 if cp else 40, "padR": 16 if cp else 32,
                    "padT": 44 if cp else 56, "padB": 36 if cp else 34,
                    "plotW": W - (16 if cp else 40) - (16 if cp else 32),
                    "plotH": H - (44 if cp else 56) - (36 if cp else 34),
                    "bandW": (W - (16 if cp else 40) - (16 if cp else 32)) / 8,
                    "sway": 5.5 if cp else 13.0}
        if view == "profile":
            padL, padR = (84, 14) if cp else (114, 22)
            padT, padB = (34, 40) if cp else (46, 46)
            return {"compact": cp, "padL": padL, "padR": padR, "padT": padT, "padB": padB,
                    "plotW": W - padL - padR, "plotH": H - padT - padB, "yMin": 1350, "yMax": 1900}
        if view == "pulse":
            padL, padR = (68, 48) if cp else (98, 60)
            padT, padB = (36, 34) if cp else (46, 40)
            return {"compact": cp, "padL": padL, "padR": padR, "padT": padT, "padB": padB,
                    "plotW": W - padL - padR, "plotH": H - padT - padB,
                    "colW": (W - padL - padR) / 12, "rowH": (H - padT - padB) / 8}
        if view == "vane":
            padL, padR = (68, 54) if cp else (96, 78)
            padT, padB = (44, 34) if cp else (54, 40)
            return {"compact": cp, "padL": padL, "padR": padR, "padT": padT, "padB": padB,
                    "plotW": W - padL - padR, "plotH": H - padT - padB,
                    "colW": (W - padL - padR) / 12, "rowH": (H - padT - padB) / 8,
                    "lenMin": 6.0 if cp else 9.0, "lenMax": 15.0 if cp else 30.0,
                    "headHalf": 2.4 if cp else 3.6, "shaftHalf": 0.9 if cp else 1.3,
                    "headLen": 4.5 if cp else 7.0}
        if view == "ledger":
            padL, padR = (68, 88) if cp else (96, 122)
            padT, padB = (38, 32) if cp else (48, 38)
            return {"compact": cp, "padL": padL, "padR": padR, "padT": padT, "padB": padB,
                    "plotW": W - padL - padR, "plotH": H - padT - padB,
                    "colW": (W - padL - padR) / 12, "rowH": (H - padT - padB) / 8}
        raise KeyError(view)

    def trail_xy(self, tid, k, W, H):
        f = self.frame("trail", W, H)
        i = self.trail_index[tid]
        xc = f["padL"] + (i + 0.5) * f["bandW"]
        t = (k + 0.5) / 12.0
        return xc + f["sway"] * math.sin(t * 5.2 + i * 1.1), f["padT"] + t * f["plotH"]

    def profile_xy(self, sid, elev_m, W, H):
        f = self.frame("profile", W, H)
        k = self.seg_index[sid]
        x = f["padL"] + (k + 0.5) * f["plotW"] / 12.0
        y = f["padT"] + (f["yMax"] - elev_m) / (f["yMax"] - f["yMin"]) * f["plotH"]
        return x, y

    def pulse_bar(self, sid, snow_cm, W, H):
        f = self.frame("pulse", W, H)
        k = self.seg_index[sid]
        colW, rowH = f["colW"], f["rowH"]
        barW = max(3.0, min(7.0, colW * 0.42)) if f["compact"] else max(6.0, min(13.0, colW * 0.38))
        x = f["padL"] + (k + 0.5) * colW - barW / 2.0
        bar_max = rowH * 0.78
        return x, barW, bar_max

    def vane_arrow(self, wind_tenths, wind_dir_deg, W, H):
        f = self.frame("vane", W, H)
        L = f["lenMin"] + min(1.0, wind_tenths / 140.0) * (f["lenMax"] - f["lenMin"])
        deg = (wind_dir_deg + 180) % 360
        return L, deg, f["headHalf"], f["shaftHalf"], f["headLen"]

    def ledger_tile(self, W, H):
        f = self.frame("ledger", W, H)
        if f["compact"]:
            side = min(10.5, f["colW"] * 0.72, f["rowH"] * 0.5)
        else:
            side = min(20.0, f["colW"] * 0.42, f["rowH"] * 0.58)
        return side

    def row_band(self, view, tid, W, H):
        """当前雪道行底色带；仅 pulse / vane / ledger 可见。"""
        if view not in ("pulse", "vane", "ledger"):
            return {"x": 0.0, "y": 0.0, "w": 0.0, "h": 0.0, "rx": 0.0, "opacity": 0.0, "visible": False}
        f = self.frame(view, W, H)
        i = self.trail_index[tid]
        cy = f["padT"] + (i + 0.5) * f["rowH"]
        return {"x": f["padL"] - 5.0, "y": cy - f["rowH"] / 2.0 + 1.0,
                "w": f["plotW"] + 10.0, "h": f["rowH"] - 2.0, "rx": 8.0,
                "opacity": 0.08, "visible": True}

    def seg_band(self, view, sid, W, H):
        """选中桩段的列高亮带；仅 pulse / vane / ledger 可见。"""
        if view not in ("pulse", "vane", "ledger"):
            return {"x": 0.0, "y": 0.0, "w": 0.0, "h": 0.0, "rx": 0.0, "opacity": 0.0, "visible": False}
        f = self.frame(view, W, H)
        k = self.seg_index[sid]
        return {"x": f["padL"] + k * f["colW"] + 2.0, "y": f["padT"],
                "w": f["colW"] - 4.0, "h": f["plotH"], "rx": 6.0, "opacity": 0.08, "visible": True}

    def seg_rule(self, view, sid, W, H):
        """选中桩段的竖向参考线；仅 profile 可见。"""
        if view != "profile":
            return {"x1": 0.0, "y1": 0.0, "x2": 0.0, "y2": 0.0, "opacity": 0.0, "visible": False}
        f = self.frame("profile", W, H)
        k = self.seg_index[sid]
        x = f["padL"] + (k + 0.5) * f["plotW"] / 12.0
        return {"x1": x, "y1": f["padT"], "x2": x, "y2": f["padT"] + f["plotH"], "opacity": 1.0, "visible": True}

    def focus_ring(self, view, tid, W, H):
        """关注环：仅 trail 视图可见，位于当前雪道关注段标记外。"""
        f = self.frame("trail", W, H)
        sid = self.trail_stats[tid]["watch_seg"]
        x, y = self.trail_xy(tid, self.seg_index[sid], W, H)
        slope = self.readings[(tid, sid)]["slope_tenths"]
        r_min, r_max = (2.2, 5.6) if f["compact"] else (3.0, 8.4)
        r = r_min + (slope / 275.0) * (r_max - r_min)
        ring_r = r + (6.0 if f["compact"] else 9.0)
        return {"cx": x, "cy": y, "r": ring_r,
                "opacity": 1.0 if view == "trail" else 0.0,
                "visible": view == "trail"}

    def focus_note_geo(self, view, tid, W, H):
        f = self.frame("trail", W, H)
        return {"text": self.focus_note(tid), "x": 10.0 if f["compact"] else 14.0,
                "y": H - (8.0 if f["compact"] else 10.0),
                "opacity": 1.0 if view == "trail" else 0.0, "visible": view == "trail"}

    def geometry(self, view, sel_trail, sel_seg, W, H):
        """返回：markers（96）/ band / seg_band / seg_rule / ring / note / statics / 静态层预期。"""
        assert view in VIEW_IDS
        assert sel_trail in self.trails
        if sel_seg:
            assert sel_seg in self.segs
        cp = self.compact_of(W)
        f = self.frame(view, W, H)
        markers = {}
        for tid in self.trail_ids:
            for sid in self.seg_ids:
                x = self.readings[(tid, sid)]
                risk = self.risk_map[(tid, sid)]
                op, stroke, sw = self.marker_style(view, tid, sid, sel_trail, sel_seg, risk)
                fill = RISK_COLOR[risk]
                cx = cy = 0.0
                r = 0.0
                rot = 0.0
                ln = 0.0
                kind = "dot"
                if view == "trail":
                    i = self.trail_index[tid]
                    k = self.seg_index[sid]
                    cx, cy = self.trail_xy(tid, k, W, H)
                    r_min, r_max = (2.2, 5.6) if cp else (3.0, 8.4)
                    r = r_min + (x["slope_tenths"] / 275.0) * (r_max - r_min)
                    x0, y0, w0, h0 = cx - r, cy - r, 2 * r, 2 * r
                elif view == "profile":
                    cx, cy = self.profile_xy(sid, x["elev_m"], W, H)
                    r = (3.3 if tid == sel_trail else 2.1) if cp else (4.4 if tid == sel_trail else 2.8)
                    x0, y0, w0, h0 = cx - r, cy - r, 2 * r, 2 * r
                elif view == "pulse":
                    i = self.trail_index[tid]
                    k = self.seg_index[sid]
                    colW, rowH = f["colW"], f["rowH"]
                    cy_row = f["padT"] + (i + 0.5) * rowH
                    rowBase = cy_row + rowH * 0.40
                    barW = max(3.0, min(7.0, colW * 0.42)) if cp else max(6.0, min(13.0, colW * 0.38))
                    barH = (x["snow_cm"] / 60.0) * (rowH * 0.78)
                    x0 = f["padL"] + (k + 0.5) * colW - barW / 2.0
                    y0 = rowBase - barH
                    w0, h0 = barW, barH
                    r = min(2.5, barW / 2.0)
                    cx, cy = x0 + w0 / 2.0, y0 + h0 / 2.0
                    kind = "bar"
                elif view == "vane":
                    i = self.trail_index[tid]
                    k = self.seg_index[sid]
                    cx = f["padL"] + (k + 0.5) * f["colW"]
                    cy = f["padT"] + (i + 0.5) * f["rowH"]
                    ln, rot, head_half, _, _ = self.vane_arrow(x["wind_tenths"], x["wind_dir_deg"], W, H)
                    half = ln / 2.0 + head_half
                    x0, y0, w0, h0 = cx - half, cy - half, 2 * half, 2 * half
                    r = 0.0
                    kind = "arrow"
                elif view == "ledger":
                    i = self.trail_index[tid]
                    k = self.seg_index[sid]
                    cx = f["padL"] + (k + 0.5) * f["colW"]
                    cy = f["padT"] + (i + 0.5) * f["rowH"]
                    side = self.ledger_tile(W, H)
                    x0, y0, w0, h0 = cx - side / 2.0, cy - side / 2.0, side, side
                    r = side * 0.28
                    kind = "tile"
                markers[self.key(tid, sid)] = {
                    "key": self.key(tid, sid), "trail": tid, "seg": sid, "kind": kind,
                    "x": x0, "y": y0, "w": w0, "h": h0, "r": r, "cx": cx, "cy": cy,
                    "rot": rot, "len": ln,
                    "opacity": op, "stroke_width": sw, "fill": fill, "stroke": stroke,
                    "selected": tid == sel_trail, "seg_selected": sid == sel_seg if sel_seg else False,
                    "visible": op > 0.01 and w0 > 0.05 and h0 > 0.05,
                }
        seg_band = self.seg_band(view, sel_seg, W, H) if (sel_seg and view in ("pulse", "vane", "ledger")) else {
            "x": 0.0, "y": 0.0, "w": 0.0, "h": 0.0, "rx": 0.0, "opacity": 0.0, "visible": False}
        seg_rule = self.seg_rule(view, sel_seg, W, H) if (sel_seg and view == "profile") else {
            "x1": 0.0, "y1": 0.0, "x2": 0.0, "y2": 0.0, "opacity": 0.0, "visible": False}
        statics = {v: (1.0 if v == view else 0.0) for v in VIEW_IDS}
        return {
            "markers": markers,
            "band": self.row_band(view, sel_trail, W, H),
            "seg_band": seg_band,
            "seg_rule": seg_rule,
            "ring": self.focus_ring(view, sel_trail, W, H),
            "note": self.focus_note_geo(view, sel_trail, W, H),
            "statics": statics,
            "compact": cp,
            "frame": f,
        }

    # 静态层预期（逐项对账）
    def static_expect(self, view, sel_trail, W, H):
        f = self.frame(view, W, H)
        cp = f["compact"]
        out = {}
        if view == "trail":
            i = self.trail_index[sel_trail]
            out["trail_paths"] = [
                {"trail": tid, "stroke": C["trail"][tid],
                 "stroke_width": (4.6 if cp else 5.2) if tid == sel_trail else (3.0 if cp else 3.4),
                 "opacity": 1.0 if tid == sel_trail else 0.62}
                for tid in self.trail_ids
            ]
            out["trail_labels"] = [
                {"trail": tid,
                 "text": self.trails[tid]["name"] if cp else f"{self.trails[tid]['name']} · {self.trail_stats[tid]['difficulty']}",
                 "fill": C["focus"] if tid == sel_trail else C["ink"]}
                for tid in self.trail_ids
            ]
            out["map_note"] = "山顶 1660–1900 m · 山脚 1370–1460 m"
        elif view == "profile":
            out["profile_lines"] = [
                {"trail": tid, "stroke": C["trail"][tid],
                 "stroke_width": (2.2 if cp else 2.8) if tid == sel_trail else (1.2 if cp else 1.4),
                 "opacity": 1.0 if tid == sel_trail else 0.45}
                for tid in self.trail_ids
            ]
            out["profile_areas"] = [
                {"trail": tid, "fill": C["trail"][tid],
                 "fill_opacity": (0.18 if cp else 0.16) if tid == sel_trail else (0.05 if cp else 0.04)}
                for tid in self.trail_ids
            ]
            out["elev_ticks"] = ["1900", "1800", "1700", "1600", "1500", "1400"]
            out["row_labels"] = [{"trail": tid, "text": self.trails[tid]["name"],
                                  "fill": C["focus"] if tid == sel_trail else C["ink"]} for tid in self.trail_ids]
            out["col_labels"] = [self.seg_label(s) for s in self.seg_ids]
        elif view == "pulse":
            out["row_labels"] = [{"trail": tid, "text": self.trails[tid]["name"],
                                  "fill": C["focus"] if tid == sel_trail else C["ink"]} for tid in self.trail_ids]
            out["row_scores"] = [{"trail": tid, "text": f"{f1(self.trail_stats[tid]['mean_snow_tenths'])} cm",
                                  "fill": C["focus"] if tid == sel_trail else C["muted"]} for tid in self.trail_ids]
            out["col_labels"] = [self.seg_label(s) for s in self.seg_ids]
            out["note"] = "柱高 = 雪深（每行 0–60 cm）· 右侧 = 平均雪深"
        elif view == "vane":
            out["row_labels"] = [{"trail": tid, "text": self.trails[tid]["name"],
                                  "fill": C["focus"] if tid == sel_trail else C["ink"]} for tid in self.trail_ids]
            out["row_scores"] = [{"trail": tid, "text": f"{f1(self.trail_stats[tid]['mean_wind_tenths'])} m/s",
                                  "fill": C["focus"] if tid == sel_trail else C["muted"]} for tid in self.trail_ids]
            out["col_labels"] = [self.seg_label(s) for s in self.seg_ids]
            out["note"] = "箭头指向风吹去的方向（风向 + 180°）· 箭长 ∝ 风速"
            out["compass"] = "N"
        elif view == "ledger":
            out["row_labels"] = [{"trail": tid, "text": self.trails[tid]["name"],
                                  "fill": C["focus"] if tid == sel_trail else C["ink"]} for tid in self.trail_ids]
            out["row_scores"] = [{"trail": tid, "text": f"{f1(self.trail_stats[tid]['safety_tenths'])}%",
                                  "fill": C["focus"] if tid == sel_trail else C["muted"]} for tid in self.trail_ids]
            out["row_verdicts"] = [{"trail": tid, "text": self.trail_stats[tid]["verdict"],
                                    "fill": C["verdict"][self.trail_stats[tid]["verdict"]]} for tid in self.trail_ids]
            out["col_labels"] = [self.seg_label(s) for s in self.seg_ids]
            out["note"] = "每格一枚验讫标记 · 右侧为安全率与综合判定"
        return out

    # 导出 SVG 海报期望（与 reference 的 poster() 对应）
    def poster_meta(self, view, tid, seg=None):
        t = self.trail_stats[tid]
        line1 = f"当前：{self.trails[tid]['name']} · {t['verdict']} · 安全率 {f1(t['safety_tenths'])}%"
        if seg:
            line1 += f" · 已选桩段：{self.seg_label(seg)}"
        kp = self.kpis()
        line2 = (f"可开放 {kp['open'][0]} · 高风险 {kp['high'][0]} · 安全 {kp['safe'][0]} · "
                 f"需压雪 {kp['groom'][0]} · 平均雪深 {kp['snow'][0]} · 最大风速 {kp['wind'][0]}")
        return {
            "title": f"霜岭雪道巡检志 · {self.view[view]['name']} · {self.trails[tid]['name']}",
            "brand": "霜岭雪场 · FROST RIDGE",
            "heading": "霜岭雪道巡检志",
            "subtitle": "2026 开板前 96 段雪况与风险清查",
            "view_line": f"视图 {self.view[view]['index']} / 5 · {self.view[view]['name']}",
            "line1": line1,
            "line2": line2,
            "risk_legend": "安全 / 注意 / 高风险",
            "trail_legend": [f"{self.trails[t]['name']} {self.trail_stats[t]['difficulty']} {f1(self.trail_stats[t]['safety_tenths'])}%"
                             for t in self.trail_ids],
            "source": "数据与品牌均为虚构，仅用于出题与评测 · 参考成品 MIT License · ClawHunt #12266",
            "filename": f"frost-ridge-trail-survey-2026-{view}-{tid}.svg",
        }


# 供测试直接引用的便捷常量
HINTS = None  # 由 Oracle().hints 提供


def _main(argv):
    o = Oracle()
    lines = []
    p = lines.append
    p("霜岭雪道巡检志 · 独立复算 oracle（只读 input/data/）")
    p("=" * 72)
    kv = o.kpis()
    p("【六 KPI】")
    for k, (v, sub) in kv.items():
        p(f"  kpi-{k}: {v} ｜ {sub}")
    p("")
    p("【雪道（按 t1→t8；安全率降序 = 展示排名口径）】")
    for tid in o.trail_ids:
        t = o.trail_stats[tid]
        p(f"  {tid} {o.trails[tid]['name']}: 判定={t['verdict']} 安全率={f1(t['safety_tenths'])}% 第{t['rank']} "
          f"风险 H{t['high']}/W{t['watch']}/S{t['safe']} 压雪={t['groom']} 均雪={f1(t['mean_snow_tenths'])}cm "
          f"均硬={f1(t['mean_hard_tenths'])} 均坡={f1(t['mean_slope_tenths'])}° 均风={f1(t['mean_wind_tenths'])}m/s "
          f"最大坡={f1(t['max_slope_tenths'])}°({t['max_slope_seg']}) 最大风={f1(t['max_wind_tenths'])}m/s({t['max_wind_seg']}) "
          f"最浅={t['min_snow_cm']}cm({t['min_snow_seg']}) 最深={t['max_snow_cm']}cm({t['max_snow_seg']}) "
          f"难度={t['difficulty']} 关注段={t['watch_seg']} 落差={t['drop_m']}m")
    p("")
    p("【桩段（s1→s12）】")
    for sid in o.seg_ids:
        s = o.seg_stats[sid]
        p(f"  {sid} {o.segs[sid]['range']}: 均海拔={f1(s['mean_elev_tenths'])}m 均坡={f1(s['mean_slope_tenths'])}° "
          f"均雪={f1(s['mean_snow_tenths'])}cm 均风={f1(s['mean_wind_tenths'])}m/s "
          f"H{s['high']}/W{s['watch']}/S{s['safe']} 压雪={s['groom']} 最陡={o.trails[s['steepest']]['name']}"
          f" {f1(s['steepest_slope_tenths'])}° 最浅={o.trails[s['shallowest']]['name']} {s['shallowest_snow_cm']}cm")
    p("")
    p("【边界与并列锚点】")
    for tid, sid, note in [
        ("t4", "s5", "风速 12.0 m/s → 高风险（阈值含端点）"),
        ("t7", "s3", "风速 11.9 m/s → 注意（未达 12.0）"),
        ("t7", "s7", "能见度 0.8 km → 高风险（≤0.8）"),
        ("t7", "s10", "能见度 0.9 km → 注意（≤1.2）"),
        ("t6", "s2", "雪深 18 cm → 高风险 + 需压雪；最浅雪"),
        ("t5", "s8", "雪深 29 cm → 注意，不压雪"),
        ("t5", "s4", "雪深 30 cm → 安全（30 不触发注意/压雪）"),
        ("t6", "s6", "硬度 87 → 高风险 + 需压雪"),
        ("t2", "s11", "硬度 84 → 注意 + 需压雪"),
        ("t2", "s8", "硬度 78 → 注意 + 需压雪（阈值含端点）"),
        ("t6", "s5", "坡度 26.6° 且雪深 29 cm → 高风险（陡坡 + 薄雪）"),
        ("t7", "s4", "坡度 22.3° 但雪深 32 cm → 仅注意"),
        ("t2", "s2", "坡度 18.3°、雪深 39 cm → 安全（<20.0）"),
        ("t1", "s3", "风向 23° → 东北风"),
        ("t1", "s4", "风向 22° → 北风"),
        ("t2", "s3", "风向 67° → 东北风"),
        ("t2", "s4", "风向 68° → 东风"),
        ("t8", "s2", "风向 337° → 西北风"),
        ("t8", "s1", "风向 338° → 北风"),
    ]:
        x = o.readings[(tid, sid)]
        p(f"  {tid}-{sid}: 坡={f1(x['slope_tenths'])}° 雪深={x['snow_cm']}cm 硬度={x['hardness']} 风={f1(x['wind_tenths'])}m/s "
          f"风向={x['wind_dir_deg']}°({o.wind_name(x['wind_dir_deg'])}) 能见度={f1(x['vis_tenths'])}km → "
          f"{o.risk_text(tid, sid)}｜压雪={'是' if o.groom_map[(tid, sid)] else '否'}｜{note}")
    p("")
    p("【并列/跳号】安全率：t1/t3 并列第 1；t2 第 3（跳号）；t4 第 4；t5/t6/t7/t8 并列第 5。")
    p("【可开放】t1、t3（2/8）；整改：t2、t5、t8（3/8）；暂缓：t4、t6、t7（3/8）。")
    p("")
    p("【各视图 × 各雪道 看点（40 条）】")
    for v in o.views:
        for tid in o.trail_ids:
            p(f"  [{v}] {o.insight(v, tid)}")
    p("")
    p("【全量 96 条读数与派生】")
    for tid in o.trail_ids:
        for sid in o.seg_ids:
            x = o.readings[(tid, sid)]
            p(f"  {o.key(tid, sid)}: elev={x['elev_m']}m slope={f1(x['slope_tenths'])}° "
              f"snow={x['snow_cm']}cm hard={x['hardness']} wind={f1(x['wind_tenths'])}m/s dir={x['wind_dir_deg']}° "
              f"vis={f1(x['vis_tenths'])}km → {o.risk_text(tid, sid)} groom={'是' if o.groom_map[(tid, sid)] else '否'}")
    text = "\n".join(lines) + "\n"
    if "--out" in argv:
        out = Path(argv[argv.index("--out") + 1])
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8", newline="\n")
        print(f"写入 {out}（{len(text)} 字）")
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    _main(sys.argv[1:])
