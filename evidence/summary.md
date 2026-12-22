# 霜岭雪道巡检志 · 交付摘要（ClawHunt #12266）

> 本文件是证据索引与事实摘要；数字以 `evidence/tests.txt`、`evidence/fresh-clone.txt`、`evidence/oracle.txt`、`evidence/cross-check.txt` 的实跑原文为准。

## 1. 交付物（一道题的四部分 + 支撑）

- **原始需求**：`brief.md`（虚构委托「霜岭山地运营中心」三轮演进 R1/R2/R3 + §4 契约 + 交付与自测）
- **输入素材**：`input/data/`（8 道 × 12 段 = 96 条原始读数、规则、元数据、字典）+ `input/design/`（token、设计说明、两张参考图）+ `input/generate.py`
- **参考成品**：`reference/`（离线单页：五视图、96 标记连续变形、播放、键盘、深链、SVG/CSV 导出、复制链接、数据表、响应式、无障碍、严格 CSP）
- **验收 rubric**：`rubric.md`（40 条是/否：V1–V9 / F1–F12 / Q1–Q10 / S1–S5 / D1–D4；每条反例 + 验收原文映射 + 自检反例 + 边界表）
- **支撑**：`tests/`（独立 oracle、45 项离线验收、证据采集、去重、清单）、`evidence/`、`SOURCES.md`、`LICENSE`（MIT）、`identify.py`、`README.md`

## 2. 选题与去重

- 选题：**雪场雪道**——虚构「霜岭雪场」开板前 8 条雪道 × 12 个桩段 = 96 段雪况/风险巡检；五视图 `trail/profile/pulse/vane/ledger`（雪道图 / 纵剖面 / 雪深柱阵 / 风矢场 / 巡检台账）。
- 跨包去重：同批 55 个 `../clawhunt-*` 题包逐文件 SHA-256：**逐字节相同 0 个**；视图 id **0 交集**；主题词 **0 命中**（`evidence/cross-check.txt`）。
- 与已占用题材（票房、潮汐、窑火、轨交、精酿啤酒节、天文台变星、城镇宜居指数、风电场、城市声景）均不同；本包 brief 不含上述题材词，同批 brief 不含本包雪道主题词。

## 3. 实跑与测试

- 运行环境：Windows 11 x64 · Python 3.14.0 · pytest 9.2.0 · Playwright 1.62.0 · Chromium 151.0.7922.34（headless）· Pillow 12.1.1。
- 本机实跑：`python -m pytest -o addopts= -q` → **45 passed in 131.88s**（45 项：A 层 10 项题包/数据/文档/证据 + B 层 35 项离线 Playwright；原文 `evidence/tests.txt`）。
- 独立复算：`tests/oracle.py` 只读 `input/data/`；`python tests/dump_oracle.py` 输出 `evidence/oracle.txt`（KPI、8 道、12 段、边界、40 条看点、tooltip、96 条读数）。
- 复算/设计稿/清单/去重/指纹命令实跑见 `evidence/repro.txt`。
- fresh clone（仓库外空目录，基线 commit `a26bcf0`）：`generate.py --check` ✓、`make_design.py --check` ✓、`manifest.py --check` ✓、`pytest -o addopts= -q` → **45 passed in 122.22s**（原文 `evidence/fresh-clone.txt`）。
- 证据：五视图桌面截图 + 选中态 + 手机整页 + 五视图导出 SVG + CSV + 独立渲染图；`MANIFEST.sha256` 覆盖除忽略项外全部文件，`--check` 通过。
- 改写示例：副本中把选中橙 `#E07A3F` 改为 `#3B4FA8` 后，`generate.py --check` 仍通过、oracle 可复算、与旧色强绑定的断言按预期转红并同步后转绿（`evidence/rewrite-demo.txt`）。

## 4. 授权与合规

- 全部原创内容 **MIT License**（`LICENSE` 正文 + 授权范围说明）：覆盖 AI 训练、评测与基准、改写加工与再分发/商用；条件为保留版权与许可声明；按「AS IS」提供。`SOURCES.md` §3 逐句映射 MIT 条款。
- 数据、品牌、人名、机构全部原创建模虚构；不含真实雪场、真实测量、凭证、个人隐私或无权对外交付的第三方内容；参考成品无第三方库/外链字体/图片/CDN。

## 5. 限制与未验证范围

- 只承诺 **Windows 11 + Chromium 151** 桌面实测；Linux / macOS、Firefox / WebKit / Safari、真机、读屏器、Docker、云 CI **未跑、不伪造**；参考成品为纯静态页面，预期其他近期桌面 Chromium 可运行，需验收方按 README 复跑或最小启动验收。
- 不做：后端/数据库/账号/登录/多用户/实时数据/爬虫；第三方库/字体/图片；暗色主题/多语言/原生 App；真实雪场/真实测量；Docker/云 CI；不预存派生值；不改 `input/data/*` 原始读数与 `tokens.json`。
- 详细声明见 `SOURCES.md` §8 与 `README.md` §七。
