# -*- coding: utf-8 -*-
"""把独立复算 oracle 的全量派生值 / 边界锚点 / 40 条看点写入 evidence/oracle.txt。

用法（包根）：
    python tests/dump_oracle.py            # 写 evidence/oracle.txt
    python tests/dump_oracle.py --out X    # 写指定文件

只读 input/data/ 的 96 条原始读数与元数据/规则；不引用 reference/ 的任何实现。
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TESTS = Path(__file__).resolve().parent
if str(TESTS) not in sys.path:
    sys.path.insert(0, str(TESTS))
from oracle import Oracle, f1  # noqa: E402


def main(argv):
    out = ROOT / "evidence" / "oracle.txt"
    if "--out" in argv:
        out = Path(argv[argv.index("--out") + 1])
    o = Oracle()
    lines = []
    p = lines.append
    p("霜岭雪道巡检志 · 独立复算 oracle（只读 input/data/；不引用 reference/）")
    p("=" * 72)
    kv = o.kpis()
    p("【六 KPI】")
    for k, (v, sub) in kv.items():
        p(f"  kpi-{k}: {v} ｜ {sub}")
    p("")
    p("【8 条雪道（t1→t8；安全率排名并列同名次、后续跳号）】")
    for tid in o.trail_ids:
        t = o.trail_stats[tid]
        p(f"  {tid} {o.trails[tid]['name']}: 判定={t['verdict']} 安全率={f1(t['safety_tenths'])}% 第{t['rank']} "
          f"风险 H{t['high']}/W{t['watch']}/S{t['safe']} 压雪={t['groom']} 均雪={f1(t['mean_snow_tenths'])}cm "
          f"均硬={f1(t['mean_hard_tenths'])} 均坡={f1(t['mean_slope_tenths'])}° 均风={f1(t['mean_wind_tenths'])}m/s "
          f"最大坡={f1(t['max_slope_tenths'])}°({t['max_slope_seg']}) 最大风={f1(t['max_wind_tenths'])}m/s({t['max_wind_seg']}) "
          f"最浅={t['min_snow_cm']}cm({t['min_snow_seg']}) 最深={t['max_snow_cm']}cm({t['max_snow_seg']}) "
          f"难度={t['difficulty']} 关注段={t['watch_seg']} 落差={t['drop_m']}m")
    p("")
    p("【12 个桩段（s1→s12；八道均值 1 位小数；极值并列取雪道序小者）】")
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
          f"风向={x['wind_dir_deg']}°({o.wind_name(x['wind_dir_deg'])}风) 能见度={f1(x['vis_tenths'])}km → "
          f"{o.risk_text(tid, sid)}｜压雪={'是' if o.groom_map[(tid, sid)] else '否'}｜{note}")
    p("")
    p("【并列/跳号】安全率：t1/t3 并列第 1；t2 第 3（跳号）；t4 第 4；t5/t6/t7/t8 并列第 5。")
    p("【可开放】t1、t3（2/8）；整改：t2、t5、t8（3/8）；暂缓：t4、t6、t7（3/8）。")
    p("【全场极值】最浅 t6-s2 18 cm；最大风速 t6-s4 13.6 m/s（西南风）；最陡 t6-s4 27.5°。")
    p("")
    p("【各视图 × 各雪道 看点（40 条，页面 insight 逐字核对）】")
    for v in o.views:
        for tid in o.trail_ids:
            p(f"  [{v}] {o.insight(v, tid)}")
    p("")
    p("【tooltip / focus-note 样例】")
    for tid, sid in [("t1", "s4"), ("t6", "s2"), ("t6", "s5"), ("t7", "s7")]:
        tt = o.tooltip(tid, sid)
        p(f"  {tid}-{sid}: title={tt['title']} ｜ l1={tt['l1']} ｜ l2={tt['l2']} ｜ l3={tt['l3']}")
    for tid in o.trail_ids:
        p(f"  focus-note[{tid}] = {o.focus_note(tid)}")
    p("")
    p("【96 条原始读数与派生】")
    for tid in o.trail_ids:
        for sid in o.seg_ids:
            x = o.readings[(tid, sid)]
            p(f"  {o.key(tid, sid)}: elev={x['elev_m']}m slope={f1(x['slope_tenths'])}° "
              f"snow={x['snow_cm']}cm hard={x['hardness']} wind={f1(x['wind_tenths'])}m/s dir={x['wind_dir_deg']}° "
              f"vis={f1(x['vis_tenths'])}km → {o.risk_text(tid, sid)} groom={'是' if o.groom_map[(tid, sid)] else '否'}")
    text = "\n".join(lines) + "\n"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8", newline="\n")
    print(f"写入 {out}（{len(text)} 字）")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
