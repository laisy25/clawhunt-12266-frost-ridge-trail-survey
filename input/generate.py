# -*- coding: utf-8 -*-
"""霜岭雪道巡检志 · 输入素材生成器（唯一数据源；固定常量 → 5 份数据 + reference/data.js）。

用法：
  python input/generate.py            # 生成 input/data/* 与 reference/data.js
  python input/generate.py --check    # 只校验磁盘文件与内存复算逐字节一致（不写盘）
  python input/generate.py --summary  # 打印数据分布/边界摘要（不改文件）

所有数值为**原创建模的虚构数据**（无真实雪场、真实人员或真实测量），授权 MIT（见 SOURCES.md）。
原始值以整数定点落盘：坡度 = 0.1°、风速 = 0.1 m/s、能见度 = 0.1 km、海拔/雪深 = 整数；
全部派生值（风险等级、需压雪、综合判定、安全率、KPI、档案文案）由参考成品与独立 oracle 实时计算，
**不得**预存进数据文件。
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "input" / "data"
REF = ROOT / "reference" / "data.js"

# ---------------------------------------------------------------------------
# 固定原始数据（8 条雪道 × 12 个桩段 = 96 条巡检记录）
# ---------------------------------------------------------------------------
TRAILS = [
    # id, 名称, 英文, 朝向, 朝角度, 巡检员, 起点海拔, 12 段高差（每段 100 m，合计 = 落差）
    ("t1", "白桦径", "Birch Run", "北", 0, "沈知夏", 1750, [21, 26, 30, 32, 30, 27, 24, 22, 23, 24, 25, 26]),
    ("t2", "云杉道", "Spruce Line", "东北", 45, "陆青禾", 1840, [28, 33, 38, 40, 37, 34, 31, 30, 31, 32, 33, 33]),
    ("t3", "松针坡", "Pine Needle", "东", 90, "顾行舟", 1700, [22, 25, 28, 31, 29, 26, 24, 22, 22, 23, 24, 24]),
    ("t4", "寒星道", "Cold Star", "东南", 135, "苏未晚", 1880, [27, 32, 37, 43, 45, 41, 37, 34, 31, 30, 30, 33]),
    ("t5", "雪狐径", "Snow Fox", "南", 180, "江照野", 1660, [14, 16, 18, 19, 20, 21, 20, 19, 18, 19, 20, 21]),
    ("t6", "鹰嘴崖", "Eagle Crag", "西南", 225, "韩渡", 1900, [34, 40, 47, 52, 50, 45, 40, 36, 34, 33, 32, 37]),
    ("t7", "雾凇岭", "Rime Ridge", "西", 270, "温以宁", 1780, [27, 32, 37, 41, 43, 39, 35, 32, 31, 30, 30, 33]),
    ("t8", "极光道", "Aurora Track", "西北", 315, "程雪见", 1820, [29, 34, 39, 43, 45, 41, 37, 33, 31, 30, 30, 38]),
]

SNOW = {  # 雪深 cm
    "t1": [42, 45, 48, 46, 44, 41, 38, 36, 35, 34, 36, 39],
    "t2": [36, 39, 42, 44, 43, 41, 38, 36, 35, 34, 35, 37],
    "t3": [45, 47, 50, 48, 46, 43, 40, 38, 37, 36, 38, 41],
    "t4": [41, 39, 37, 35, 34, 33, 32, 33, 35, 37, 39, 42],
    "t5": [24, 26, 28, 30, 31, 32, 30, 29, 28, 27, 26, 27],
    "t6": [36, 18, 33, 31, 29, 32, 35, 38, 40, 39, 37, 36],
    "t7": [38, 36, 34, 32, 31, 33, 35, 37, 36, 34, 33, 35],
    "t8": [40, 42, 44, 43, 41, 38, 36, 35, 34, 33, 35, 38],
}
HARD = {  # 雪面硬度 0–100
    "t1": [56, 60, 64, 79, 62, 58, 66, 81, 63, 57, 59, 61],
    "t2": [54, 58, 63, 67, 60, 80, 64, 78, 61, 56, 84, 62],
    "t3": [58, 62, 79, 66, 60, 64, 68, 72, 82, 59, 61, 63],
    "t4": [60, 64, 81, 68, 82, 66, 79, 62, 58, 55, 57, 61],
    "t5": [79, 58, 63, 67, 71, 80, 66, 62, 57, 54, 56, 60],
    "t6": [70, 76, 81, 83, 79, 87, 72, 68, 65, 62, 60, 66],
    "t7": [62, 66, 80, 70, 74, 82, 68, 79, 64, 60, 58, 81],
    "t8": [56, 79, 66, 70, 62, 68, 60, 81, 58, 54, 57, 63],
}
WIND = {  # 风速 0.1 m/s
    "t1": [52, 61, 68, 74, 81, 77, 69, 63, 58, 55, 62, 70],
    "t2": [48, 55, 66, 79, 84, 76, 68, 61, 57, 54, 60, 67],
    "t3": [42, 50, 58, 64, 69, 72, 65, 59, 54, 49, 55, 62],
    "t4": [56, 64, 92, 78, 120, 84, 76, 70, 95, 66, 101, 72],
    "t5": [45, 52, 91, 60, 67, 74, 80, 86, 94, 88, 71, 63],
    "t6": [62, 75, 84, 136, 88, 79, 93, 70, 66, 96, 82, 73],
    "t7": [58, 66, 119, 74, 121, 80, 72, 68, 95, 61, 70, 77],
    "t8": [50, 58, 65, 91, 78, 72, 86, 64, 94, 68, 88, 61],
}
WDIR = {  # 风向（度；气象约定：风吹来的方向，0° = 正北）
    "t1": [338, 350, 23, 22, 15, 8, 5, 350, 338, 20, 45, 23],
    "t2": [45, 50, 67, 68, 60, 45, 30, 23, 45, 67, 68, 50],
    "t3": [90, 95, 110, 88, 100, 120, 135, 112, 98, 85, 92, 105],
    "t4": [135, 140, 128, 150, 160, 145, 138, 125, 132, 148, 155, 140],
    "t5": [180, 190, 170, 200, 185, 175, 165, 195, 205, 188, 172, 178],
    "t6": [225, 230, 215, 240, 225, 210, 200, 225, 235, 240, 250, 230],
    "t7": [270, 280, 265, 290, 300, 275, 260, 285, 295, 310, 272, 282],
    "t8": [338, 337, 315, 300, 337, 338, 315, 300, 270, 290, 315, 300],
}
VIS = {  # 能见度 0.1 km
    "t1": [24, 22, 20, 18, 17, 16, 15, 16, 18, 20, 22, 25],
    "t2": [20, 19, 17, 16, 15, 14, 15, 17, 18, 19, 20, 21],
    "t3": [26, 24, 22, 20, 19, 18, 17, 18, 20, 22, 24, 26],
    "t4": [18, 16, 15, 10, 14, 11, 12, 14, 15, 16, 17, 19],
    "t5": [20, 18, 17, 16, 15, 14, 13, 12, 11, 14, 15, 16],
    "t6": [22, 19, 17, 14, 13, 16, 15, 7, 15, 14, 16, 18],
    "t7": [18, 16, 15, 14, 13, 14, 8, 15, 13, 9, 14, 16],
    "t8": [24, 22, 20, 18, 17, 13, 16, 18, 20, 14, 17, 22],
}

NOTES = {  # 雪道一句话（档案用）
    "t1": "北坡林间缓坡，压雪后雪面均匀，适合作为开板首日的热身道。",
    "t2": "东北向长坡，中段坡度抬升，雪深充足但硬度偏高，需要多跑两趟压雪车。",
    "t3": "东坡向阳，雪面稳定、风小，是八条道里雪况最省心的一条。",
    "t4": "东南向陡坡，横风与低能见度叠加，复测后仍有 1 段高风险。",
    "t5": "南坡短道，坡度最缓，但整体雪深偏薄，需补雪后再开放。",
    "t6": "西南向崖壁道，最陡、风最大，也是本次巡检高风险最集中的雪道。",
    "t7": "西坡雾凇带，能见度与横风波动明显，雾段需设警示旗。",
    "t8": "西北向长坡，坡度变化大但雪深与雪面状态良好，整改后可开放。",
}

# ---------------------------------------------------------------------------
# 规则（与 brief §4 / input/data/README.md 一一对应）
# ---------------------------------------------------------------------------
RULES = {
    "units": {
        "slope": "0.1°（tenths of degree）",
        "wind": "0.1 m/s",
        "vis": "0.1 km",
        "elev": "m",
        "snow": "cm",
        "hardness": "0–100 整数",
        "wind_dir": "度（0–359；气象约定：风吹来的方向，0°=正北）",
    },
    "risk": {
        "high": {
            "wind_min": 120, "vis_max": 8, "snow_below": 20,
            "hardness_min": 85, "steep_slope_min": 220, "steep_snow_below": 30,
        },
        "watch": {
            "wind_min": 90, "vis_max": 12, "snow_below": 30,
            "hardness_min": 78, "hardness_max": 30, "slope_min": 200,
        },
    },
    "groom": {"hardness_min": 78, "snow_below": 25},
    "verdict": {"max_watch": 4, "max_groom": 2, "min_mean_snow_tenths": 300},
    "difficulty": {"intermediate_at": 120, "advanced_at": 180, "expert_at": 240},
    "wind_names": ["北", "东北", "东", "东南", "南", "西南", "西", "西北"],
    "wind_name_offset": 22.5,
    "wind_name_step": 45,
}

META = {
    "story": "霜岭雪道巡检志",
    "subtitle": "2026 开板前 96 段雪况与风险清查",
    "brand": "霜岭雪场 · FROST RIDGE",
    "client": "霜岭山地运营中心（虚构）",
    "year": 2026,
    "season": "2026–27 雪季",
    "trail_count": 8,
    "segment_count": 12,
    "length_m": 1200,
    "views": [
        {
            "id": "trail", "name": "雪道图", "index": 1,
            "subtitle": "八条雪道蜿蜒而下，96 枚桩段标记按海拔落位",
            "hint": "每条雪道一条盘山线，从上到下 12 枚桩段标记；点越大坡度越陡，绿 = 安全、琥珀 = 注意、珊瑚 = 高风险；当前雪道外有虚线关注环。",
        },
        {
            "id": "profile", "name": "纵剖面", "index": 2,
            "subtitle": "八条雪道的海拔剖面，落差与坡度一眼对账",
            "hint": "八条雪道各一条海拔剖面线，横轴 = 12 个桩段（0–1200 m），纵轴 = 海拔；点 = 该段巡检读数，当前雪道线加粗并浅填。",
        },
        {
            "id": "pulse", "name": "雪深柱阵", "index": 3,
            "subtitle": "八行雪道 × 十二列桩段，雪深柱与风险三色",
            "hint": "每行一条雪道、每列一个桩段；柱高 = 雪深（每行 0–60 cm），柱色 = 风险等级；右侧为平均雪深；当前雪道行有底色带。",
        },
        {
            "id": "vane", "name": "风矢场", "index": 4,
            "subtitle": "风向与风速的 8×12 场：箭头指向风吹去的方向",
            "hint": "每枚箭头 = 该桩段的风：箭杆指向风吹去的方向（风向 + 180°），箭长随风速增大；12.0 m/s 及以上判高风险，9.0 m/s 及以上判注意。",
        },
        {
            "id": "ledger", "name": "巡检台账", "index": 5,
            "subtitle": "八行雪道 × 十二列桩段的验讫格，右侧为安全率与综合判定",
            "hint": "每格一枚验讫标记 = 该桩段风险等级；右侧为安全率与综合判定（可开放 / 整改后可开放 / 暂缓开放）；当前雪道行有底色带。",
        },
    ],
}

SEG_LABELS = ["0–100 m", "100–200 m", "200–300 m", "300–400 m", "400–500 m", "500–600 m",
              "600–700 m", "700–800 m", "800–900 m", "900–1000 m", "1000–1100 m", "1100–1200 m"]


def half_up(num: int, den: int) -> int:
    """非负整数半入（round half up）：floor((2*num + den) / (2*den))。"""
    return (2 * num + den) // (2 * den)


def build() -> dict:
    readings = []
    for tid, name, en, asp, adeg, ranger, top, deltas in TRAILS:
        cum = 0
        for k, d in enumerate(deltas):
            seg = f"s{k + 1}"
            elev = half_up(2 * top - 2 * cum - d, 2)
            slope = int(round(math.degrees(math.atan(d / 100.0)) * 10))
            readings.append({
                "trail": tid, "segment": seg, "elev_m": elev, "slope_tenths": slope,
                "snow_cm": SNOW[tid][k], "hardness": HARD[tid][k],
                "wind_tenths": WIND[tid][k], "wind_dir_deg": WDIR[tid][k],
                "vis_tenths": VIS[tid][k],
            })
            cum += d
    trails = []
    for tid, name, en, asp, adeg, ranger, top, deltas in TRAILS:
        trails.append({
            "id": tid, "name": name, "en": en, "aspect": asp, "aspect_deg": adeg,
            "ranger": ranger, "top_m": top, "bottom_m": top - sum(deltas),
            "length_m": 1200, "note": NOTES[tid],
        })
    segments = []
    for k in range(12):
        segments.append({
            "id": f"s{k + 1}", "label": f"S{k + 1}", "from_m": k * 100, "to_m": (k + 1) * 100,
            "range": SEG_LABELS[k],
        })
    return {
        "meta": META, "rules": RULES, "trails": trails, "segments": segments,
        "readings": readings,
    }


def validate(data: dict) -> None:
    """把设计意图钉成断言：边界样本与分布必须存在，防止后期改动破坏题面。"""
    r = data["rules"]
    by = {(x["trail"], x["segment"]): x for x in data["readings"]}
    assert len(by) == 96 and len(data["trails"]) == 8 and len(data["segments"]) == 12

    def risk(x):
        if (x["wind_tenths"] >= 120 or x["vis_tenths"] <= 8 or x["snow_cm"] < 20
                or x["hardness"] >= 85
                or (x["slope_tenths"] >= 220 and x["snow_cm"] < 30)):
            return "high"
        if (x["wind_tenths"] >= 90 or x["vis_tenths"] <= 12 or x["snow_cm"] < 30
                or x["hardness"] >= 78 or x["hardness"] <= 30 or x["slope_tenths"] >= 200):
            return "watch"
        return "safe"

    risks = {k: risk(v) for k, v in by.items()}
    assert sum(1 for v in risks.values() if v == "high") == 8
    assert sum(1 for v in risks.values() if v == "watch") == 45
    assert sum(1 for v in risks.values() if v == "safe") == 43
    assert sum(1 for v in by.values() if v["hardness"] >= 78 or v["snow_cm"] < 25) == 23
    # 边界样本（题面与 rubric 引用的锚点）
    assert risk(by[("t4", "s5")]) == "high" and by[("t4", "s5")]["wind_tenths"] == 120   # 风速 12.0 → 高风险
    assert risk(by[("t7", "s3")]) == "watch" and by[("t7", "s3")]["wind_tenths"] == 119  # 风速 11.9 → 注意
    assert risk(by[("t7", "s7")]) == "high" and by[("t7", "s7")]["vis_tenths"] == 8      # 能见度 0.8 → 高风险
    assert risk(by[("t7", "s10")]) == "watch" and by[("t7", "s10")]["vis_tenths"] == 9   # 能见度 0.9 → 注意
    assert risk(by[("t6", "s2")]) == "high" and by[("t6", "s2")]["snow_cm"] == 18        # 雪深 18 → 高风险
    assert risk(by[("t5", "s8")]) == "watch" and by[("t5", "s8")]["snow_cm"] == 29       # 雪深 29 → 注意不压雪
    assert risk(by[("t5", "s4")]) == "safe" and by[("t5", "s4")]["snow_cm"] == 30        # 雪深 30 → 安全
    assert risk(by[("t6", "s6")]) == "high" and by[("t6", "s6")]["hardness"] == 87       # 硬度 87 → 高风险
    assert risk(by[("t2", "s11")]) == "watch" and by[("t2", "s11")]["hardness"] == 84    # 硬度 84 → 注意 + 压雪
    assert risk(by[("t2", "s8")]) == "watch" and by[("t2", "s8")]["hardness"] == 78      # 硬度 78 → 注意 + 压雪
    assert risk(by[("t6", "s5")]) == "high" and by[("t6", "s5")]["slope_tenths"] == 266 and by[("t6", "s5")]["snow_cm"] == 29  # 陡坡+薄雪
    assert risk(by[("t7", "s4")]) == "watch" and by[("t7", "s4")]["slope_tenths"] == 223 and by[("t7", "s4")]["snow_cm"] == 32  # 陡坡但雪够厚
    assert risk(by[("t2", "s2")]) == "safe" and by[("t2", "s2")]["slope_tenths"] < 200 and by[("t2", "s2")]["snow_cm"] >= 30
    # 难度边界：t5 最大 11.9°（初级）、t4/t8 最大 24.2°（专家）、t1 17.7°（中级）
    for tid, want in [("t5", "初级"), ("t1", "中级"), ("t2", "高级"), ("t4", "专家"), ("t6", "专家")]:
        mx = max(x["slope_tenths"] for x in data["readings"] if x["trail"] == tid)
        got = ("初级" if mx < 120 else "中级" if mx < 180 else "高级" if mx < 240 else "专家")
        assert got == want, (tid, mx, got)
    # 极值唯一性：最大风速与最大坡度都在 t6-s4；最浅雪在 t6-s2
    assert max(data["readings"], key=lambda x: x["wind_tenths"]) == by[("t6", "s4")]
    assert max(data["readings"], key=lambda x: x["slope_tenths"]) == by[("t6", "s4")]
    assert min(data["readings"], key=lambda x: x["snow_cm"]) == by[("t6", "s2")]
    # 风向八方位边界
    for tid, seg, deg, want in [("t1", "s4", 22, "北"), ("t1", "s3", 23, "东北"), ("t2", "s3", 67, "东北"),
                                ("t2", "s4", 68, "东"), ("t8", "s2", 337, "西北"), ("t8", "s1", 338, "北")]:
        x = by[(tid, seg)]
        assert x["wind_dir_deg"] == deg, (tid, seg, x["wind_dir_deg"])
        got = r["wind_names"][int(((deg + r["wind_name_offset"]) % 360) // r["wind_name_step"]) % 8]
        assert got == want, (deg, got, want)


def dumps(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def _file_map(data: dict) -> dict:
    """磁盘文件 → 期望文本。"""
    files = {
        DATA / "trails.json": dumps({"trails": data["trails"]}),
        DATA / "segments.json": dumps({"segments": data["segments"]}),
        DATA / "rules.json": dumps(data["rules"]),
        DATA / "meta.json": dumps(data["meta"]),
    }
    lines = ["trail,segment,elev_m,slope_tenths,snow_cm,hardness,wind_tenths,wind_dir_deg,vis_tenths"]
    for x in data["readings"]:
        lines.append(",".join(str(x[k]) for k in
                              ["trail", "segment", "elev_m", "slope_tenths", "snow_cm", "hardness",
                               "wind_tenths", "wind_dir_deg", "vis_tenths"]))
    files[DATA / "readings.csv"] = "\n".join(lines) + "\n"
    payload = {
        "meta": data["meta"], "rules": data["rules"], "trails": data["trails"],
        "segments": data["segments"], "readings": data["readings"],
    }
    files[REF] = ("// 由 input/generate.py 生成：只含原始巡检读数、雪道/桩段元数据与规则；\n"
                  "// 风险等级、需压雪、判定、安全率、KPI 与文案均由 reference/engine.js 实时计算。\n"
                  "window.FROST_RIDGE_DATA = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n")
    return files


def main(argv):
    data = build()
    validate(data)
    files = _file_map(data)
    if "--check" in argv:
        bad = []
        for path, want in files.items():
            if not path.exists():
                bad.append(f"缺文件 {path.relative_to(ROOT)}")
                continue
            got = path.read_text(encoding="utf-8")
            if got != want:
                bad.append(f"不一致 {path.relative_to(ROOT)}（磁盘 {len(got)} 字 / 期望 {len(want)} 字）")
        if bad:
            print("❌ 复算不一致：")
            for b in bad:
                print("   -", b)
            return 1
        print(f"✅ 复算一致：{len(files)} 个文件逐字节相同（{len(data['readings'])} 条原始读数）")
        return 0
    if "--summary" in argv:
        rs = data["readings"]
        print(f"trails={len(data['trails'])} segments={len(data['segments'])} readings={len(rs)}")
        print("snow range", min(x["snow_cm"] for x in rs), max(x["snow_cm"] for x in rs))
        print("wind range", min(x["wind_tenths"] for x in rs), max(x["wind_tenths"] for x in rs))
        print("slope range", min(x["slope_tenths"] for x in rs), max(x["slope_tenths"] for x in rs))
        return 0
    for path, text in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        print(f"写入 {path.relative_to(ROOT)}（{len(text)} 字）")
    print("✅ 已生成 5 份数据文件 + reference/data.js")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
