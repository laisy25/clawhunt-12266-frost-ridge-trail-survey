# 输入素材（`input/`）——给做题者

本目录是题目四部分中的 **② 输入素材**：一份 96 条读数的虚构「霜岭雪场开板前巡检」原始数据、一份视觉 token 与设计说明、两张目标参考图，以及可复现的生成器。**参考成品**（`../reference/`）、**验收 rubric**（`../rubric.md`）、**测试**（`../tests/`）与**证据**（`../evidence/`）由验收方持有；做题者只需读 `../brief.md` 与本目录。

## 目录

| 路径 | 内容 | 用途 |
| --- | --- | --- |
| `data/meta.json` | 标题、副题、品牌、五视图定义（`trail/profile/pulse/vane/ledger`）及各自 `subtitle`/`hint` | 视图名、副题、读图提示的唯一来源 |
| `data/trails.json` | 8 条雪道：`id, name, en, aspect, aspect_deg, ranger, top_m, bottom_m, length_m, note` | 雪道元数据、朝向、巡检员、起终点与档案一句话 |
| `data/segments.json` | 12 个桩段：`id, label, from_m, to_m, range`（`S1 0–100 m` … `S12 1100–1200 m`） | 桩段名与里程范围 |
| `data/rules.json` | 风险 high/watch/safe、需压雪、综合判定、难度、风向八方位阈值与名称 | 全部判定的阈值来源 |
| `data/readings.csv` | 96 行原始读数（8 道 × 12 段），9 列：`trail,segment,elev_m,slope_tenths,snow_cm,hardness,wind_tenths,wind_dir_deg,vis_tenths` | **唯一原始数据**；不许改数、不许把派生值写回 |
| `data/README.md` | 数据字典、8 道/12 段清单、全部派生口径、边界锚点、复算命令 | 口径对照（必读） |
| `design/tokens.json` | 颜色、字体栈、布局、动效、标记、导出常量 | 视觉与动效的 token 来源 |
| `design/design-notes.md` | 视觉说明：气质、配色纪律、版式、五视图编码、动效、响应式、海报版式 | 做题者的视觉规范（必读） |
| `design/design-desktop.png` | 1440×960 默认态（雪道图 · 白桦径、未选桩段）目标参考图 | 视觉目标（由 `make_design.py` 从参考成品默认态生成；以实际文件为准） |
| `design/design-mobile.png` | 390×844 同状态手机目标参考图 | 视觉目标（以实际文件为准） |
| `design/make_design.py` | 从参考成品默认态重建两张设计稿；`--check` 逐字节比对 | 验证设计稿与成品一致 |
| `generate.py` | 唯一数据源：固定常量表 → `data/*` 与 `reference/data.js`；`--check` 逐字节校验 | 复现数据、校验只含原始值 |

## 先读哪些

1. `../brief.md`：R1–R3 原始需求 + §4 可判定契约（口径、文案、五视图几何、DOM、动效、深链、导出、响应式、无障碍、范围外）。
2. `data/README.md`：字段/单位/定点/取值范围、全部派生规则、边界锚点、CSV 行序。
3. `design/design-notes.md` 与 `design/tokens.json`：气质、颜色纪律、字体层级、版式、五视图编码、动效与海报。
4. `data/readings.csv`、`data/trails.json`、`data/segments.json`、`data/rules.json`、`data/meta.json`：动手实现前逐项核对；两张参考图用于对齐默认态视觉。

## 快速自检

```sh
python input/generate.py --check     # 数据与生成器逐字节一致（6 个文件：5 份 data + reference/data.js）
python -m pytest -q                  # 做题者自测；验收方另有独立 tests/ 与 oracle
```

- 口径对账：验收方以只读 `input/data/` 的独立 `tests/oracle.py` 复算全部派生值与几何；做题者应按 `brief.md` §4 与 `data/README.md` 自行实现同一口径，**不要依赖预存的派生值**。
- 环境：任意近期桌面 Chromium，`file://` 直接打开 `index.html` 即可；零构建、零网络、零环境变量、零第三方库；不要求 Docker / CI。
- 禁止：修改 `input/data/*` 的原始读数、`data/rules.json` 阈值与 `design/tokens.json`；把派生值写回数据文件（`generate.py --check` 会拦截）；替换为真实雪场/真实测量/真实人名。

## 做题者要交付什么

按 `../brief.md` 的 R1–R3 与 §4 契约，交付一个**离线可运行的单页数据故事**（HTML + CSS + 原生 JS，零构建、零网络、零第三方库）：

- 同一批 **96 枚标记**（雪道 × 桩段）在 **雪道图 / 纵剖面 / 雪深柱阵 / 风矢场 / 巡检台账** 五种视图间连续变形（600ms，可打断，可播放，可导出）；
- 同一页可核对：六 KPI、40 条看点、雪道档案、桩段档案、12 枚桩段图例、可选桩段、数据表、SVG/CSV 导出与复制链接；
- 桌面 1440×960 与手机 390×844 均无整页横向溢出；键盘、深链、减少动态、严格 CSP 与无障碍契约见 `brief.md` §4；数值与文案以 `../tests/oracle.py` 的独立复算为准（验收方持有）。

## 来源与授权

- 全部雪道、桩段、读数、品牌、巡检员与文案为**原创虚构合成**（`generate.py` 固定常量表；无随机、无真实数据、无个人隐私、无有效凭证、无第三方素材）。
- 视觉 token、设计说明、参考图、参考成品与测试均为原创，随包以 **MIT License** 授权（覆盖 AI 模型训练、评测与改写加工）；详见 `../LICENSE`、`../SOURCES.md`。
