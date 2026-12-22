# 来源、授权与去重说明（SOURCES）

## 1. 内容来源总览

| 内容 | 来源 | 可追溯方式 |
| --- | --- | --- |
| 题面、三轮需求与 §4 契约 | ClawHunt **#12266** 任务 API 原文转写（B1 Visual Coding SVG 与动画 · 图表切换过渡 · 困难）；委托背景、三轮演进与验收契约由本题包原创展开 | `brief.md`；任务原文见平台任务记录 |
| 8 条雪道、12 个桩段、96 条读数 | 原创建模虚构；固定常量表，无随机、无时间依赖、无真实测量 | `input/generate.py` 的 `TRAILS/SNOW/HARD/WIND/WDIR/VIS/NOTES`；`input/data/*`；`python input/generate.py --check` |
| 品牌、机构、巡检员、雪道名与文案 | 原创虚构：「霜岭雪场 · FROST RIDGE」「霜岭山地运营中心（虚构）」、8 位巡检员（沈知夏、陆青禾、顾行舟、苏未晚、江照野、韩渡、温以宁、程雪见）、8 条雪道名 | `input/data/trails.json`、`meta.json`；`input/generate.py` 常量表 |
| 派生口径（风险、需压雪、综合判定、难度、安全率、排名、关注段、均值、KPI、看点） | 原创口径，整数定点半入 | `brief.md` §4.1；`input/data/README.md`；`tests/oracle.py` 独立复算；`reference/engine.js` 双实现 |
| 视觉 token、设计说明、目标参考图 | 原创（AI 辅助）；`tokens.json` 与 `design-notes.md` 手写，两张图由 `make_design.py` 从参考成品默认态生成 | `input/design/`；`python input/design/make_design.py --check`（以实际产出为准） |
| 参考成品（HTML/CSS/JS） | 原创（AI 辅助）；无第三方库、无外部字体/图片、无构建 | `reference/index.html`、`styles.css`、`data.js`、`engine.js`、`app.js` |
| rubric、独立 oracle、离线测试、取证脚本、指纹/去重、证据 | 原创（AI 辅助） | `rubric.md`、`tests/`、`evidence/`、`identify.py`、`LICENSE` |

**没有使用任何真实生产数据、真实雪场/机构/个人数据、个人信息、有效凭证或无权对外交付的第三方内容。** 全部雪道、桩段、读数、品牌、人名、机构与文案均为虚构合成，仅用于出题与评测；`readings.csv` 中的 96 条记录为设计好的合成值，不对应任何真实雪场测量。

## 2. 虚构与无真实数据声明

- 不存在真实雪场「霜岭雪场 / FROST RIDGE」、真实机构「霜岭山地运营中心」或真实巡检员；如与现实名称巧合，纯属虚构设定。
- 8 条雪道（白桦径、云杉道、松针坡、寒星道、雪狐径、鹰嘴崖、雾凇岭、极光道）、12 个桩段、96 条读数、全部派生值、看点与档案文案均为本题包原创虚构。
- 数据不含个人隐私、联系方式、位置轨迹、账号、密钥、有效凭证或任何敏感信息；无第三方素材（无外部字体文件、图片、图标、地图、CDN 资源）。
- 参考成品不发起任何网络请求（`file://` 下仅 5 个本地文件）；无 `fetch` / `XMLHttpRequest` / WebSocket / 动态 import / `eval` / `innerHTML`；严格 CSP；导出文件不含脚本、图片、外链或事件属性。

## 3. MIT 条款逐句映射（训练 / 评测 / 改写加工）

`LICENSE` 采用 MIT 标准正文（主代理产出；若正文措辞与下列摘录有差异，以仓库内 `LICENSE` 实际文本为准）；`SOURCES.md` 不额外设限。逐句映射：

| MIT 原句（`LICENSE`） | 覆盖权利 | 本包结论 |
| --- | --- | --- |
| `Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:` | `use` / `copy` / `modify` / `merge` / `publish` / `distribute` / `sublicense` / `sell`；对象为「any person」，不限于人类或非商业 | **AI 模型训练可用**（`copy` / `use` / `modify` / `merge` 覆盖复制、分析、训练与微调）；**评测可用**（`use` / `copy` / `publish` / `distribute` 覆盖基准评测、复现与结果发布）；**改写加工可用**（`modify` / `merge` / `publish` / `distribute` / `sublicense` / `and/or sell` 覆盖改写、再加工、再分发与商用，含加工结果）；**允许商用** |
| `The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.` | 保留声明义务 | 再分发原件或实质部分时，保留 `LICENSE` 中的版权行与许可声明即可；改写/派生作品同样保留 |
| `THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.` | 免责 | 不提供任何明示/默示担保；虚构数据与派生判定不构成真实雪场运营、安全或商业建议 |

补充：本包内容为原创虚构题包，MIT 授权同时覆盖题面（`brief.md`）、数据（`input/data/`）、设计素材（`input/design/`）、参考成品（`reference/`）、测试与证据；不包含任何第三方版权内容，故不存在「未被授权」的部分。无需署名以外的额外条件；`LICENSE` 与 `SOURCES.md` 冲突时以 `LICENSE` 为准。

## 4. 依赖与工具

| 项 | 版本 / 说明 | 许可 |
| --- | --- | --- |
| 运行参考成品 | 仅承诺**桌面 Chromium**（Windows 11 桌面实测 Chromium 151；`file://` 直开，零依赖、零构建、零网络） | 浏览器自带 |
| 复跑自动测试 | Python 3（pytest + Playwright Chromium headless；仅校验题包/驱动浏览器；实际版本与实跑结果见 README §五 与 `evidence/tests.txt`） | 各工具自身开源许可（MIT/BSD/Apache-2.0 等，随工具分发） |
| 字体 | 仅系统字体栈：宋体标题（`STZhongsong` / `STSong` / `Songti SC` / `Noto Serif SC`）、正文（`Microsoft YaHei UI` / `Microsoft YaHei` / `PingFang SC` / `Noto Sans SC`）、数字（`Bahnschrift` / `DIN Alternate` / `Cascadia Mono` / `Consolas`）；**不打包字体文件** | 系统字体 |
| 图表/动画 | 手写 SVG + `requestAnimationFrame`；**无** D3 / ECharts / Chart.js / GSAP / React / Vue 等第三方库 | 无第三方依赖 |

## 5. 逐文件 → 生成方式 → 授权映射

| 文件（组） | 生成 / 维护方式 | 授权 |
| --- | --- | --- |
| `input/data/meta.json`、`trails.json`、`segments.json`、`rules.json`、`readings.csv` | `python input/generate.py`（固定常量表；`--check` 逐字节校验） | MIT |
| `reference/data.js` | 同一次生成（`window.FROST_RIDGE_DATA`；与数据文件同构，只含原始读数/元数据/规则） | MIT |
| `reference/index.html`、`styles.css`、`engine.js`、`app.js` | 手写原创（AI 辅助）；无构建、无外链 | MIT |
| `input/design/tokens.json`、`design-notes.md` | 手写原创（AI 辅助） | MIT |
| `input/design/design-desktop.png`、`design-mobile.png`、`make_design.py` | 由 `make_design.py` 从参考成品默认态生成并校验（以实际产出为准） | MIT |
| `brief.md`、`rubric.md`、`README.md`、`SOURCES.md`、`input/README.md`、`input/data/README.md` | 手写原创（AI 辅助） | MIT |
| `tests/oracle.py`、`test_story.py`、`conftest.py`、`dump_oracle.py`、`capture_evidence.py`、`cross_check.py`、`manifest.py`、`identify.py` | 手写原创（AI 辅助） | MIT |
| `evidence/*` | 由测试/取证/清单脚本实跑生成；`summary.md` 手写（以实际归档为准） | MIT |
| `LICENSE`、`LICENSE` 授权范围说明、`.gitignore`、`.gitattributes`、`pytest.ini` | 手写；`LICENSE` 为唯一授权文本 | MIT |

## 6. 授权改写示例（改强调色 / 改一视图后如何复跑）

> 目标：验证 MIT 的 `modify / merge / publish` 在本题包上可执行，且不破坏数据与独立复算。**在副本中操作**（如 `tmp/deriv/`），不要改原仓库基线；派生作品再分发时保留 `LICENSE` 与版权声明。实跑原文归档在 `evidence/rewrite-demo.txt`，并在 **README §八（授权与改写示例）** 引用；本文件不预填 passed 数。

**示例 A：改强调色（选中橙 `#E07A3F` → 靛蓝 `#3B4FA8`）**

1. 复制题包到副本（排除 `.git`、`tmp`、缓存、`evidence/`）。
2. 先改 3 处颜色：`input/design/tokens.json` 的 `select`、`reference/styles.css` 的 `--select`、`reference/engine.js` 的 `C.select`（含图例/色带/`seg-rule`/`focus-ring` 引用）；如 `rubric.md`/`brief.md`/`design-notes.md` 写了旧橙值，相应改文案。
3. 复跑与预期：
   - `python input/generate.py --check` —— 数据未动，应仍逐字节通过（6 个文件；若失败说明误改了 `input/data/*` 或 `reference/data.js`）。
   - `python input/design/make_design.py --check` —— 默认态无选中橙，应仍通过。
   - 未同步 `tests/oracle.py` 的 `C["select"]` 时，与旧橙强绑定的 token/几何/导出断言按预期转红（`evidence/rewrite-demo.txt` 记录了 `test_design_assets_and_tokens` 因 `token select` 转红、`trail_geometry` 仍通过）；同步 oracle 颜色常量与相关断言后复跑转绿。
   - `python tests/oracle.py` —— 独立复算仍输出同一套派生数值（风险/判定/安全率/均值/KPI 不因颜色而变）；`python -m pytest -o addopts= -q` 全量复跑（实际输出见 `evidence/rewrite-demo.txt` 与 README §八）。
4. 若需同步 `evidence/MANIFEST.sha256`：`python tests/manifest.py --check` 会列出改动文件，按主代理的清单脚本重建后再校验。

**示例 B：改一视图（把 ledger 的验讫格由圆角方块改为圆点，或改 `ledger-note` 文案）**

1. 在副本中改 `reference/engine.js` 的 `ledger` 几何（如 `x/y/w/h/r` 改为圆心 + 半径）与静态层注记；同步 `reference/engine.js` 的 `poster()`（导出海报复用同一几何）。
2. 改 `tests/oracle.py` 的 `ledger` 分支（`r`/`x/y/w/h`、`ledger-note` 期望）与 `tests/test_story.py` 中依赖 ledger 几何/文案的断言；更新 `brief.md` §4.3 与 `input/design/design-notes.md` 对应描述；如改默认态外观，重新 `make_design.py` 生成设计稿。
3. 复跑：`python input/generate.py --check`（数据不动，应通过）→ `python tests/oracle.py`（按新口径输出）→ `python -m pytest -o addopts= -q`（几何/文案/导出断言按新口径通过；其它视图、数据、口径、CSV 与去重断言不受影响）→ `python tests/manifest.py --check`。
4. 结论：数据、独立 oracle、测试、设计稿与参考成品是**可分别改写、再同步**的松耦合结构；MIT 允许上述加工与再分发（保留声明），不锁定「只能原样使用」。

## 7. 跨包去重范围与口径

- **比对对象**：同批「B1 Visual Coding · 图表切换过渡」已交付/在制且本机可见的 `../clawhunt-*` 题包（实跑覆盖 55 个，不含本包）；他人在制单与未交付包不在本机可核验范围，如实声明；全平台唯一性由平台侧按同一口径复核。
- **逐文件 SHA-256**：`python tests/cross_check.py --out evidence/cross-check.txt ../clawhunt-*` 对每个可比对包逐文件计算 SHA-256（跳过 `.git` / `__pycache__` / `.pytest_cache` / `node_modules` / `.venv` / `tmp`）；仅当**相对路径与哈希同时相同**才计为「逐字节相同」。实跑结果：**55 个包合计 0 个逐字节相同文件**；归档 `evidence/cross-check.txt`（逐包文件数、相同数、相同文件清单、合计）。
- **指纹**：`python identify.py` 输出 `brief = SHA-256(brief.md)`、`data = SHA-256(input/data/meta.json + trails.json + segments.json + rules.json + readings.csv 按序拼接)`、`key = SHA-256(brief+data)` 三列，与同批题包逐列比对（以 `identify.py` 实际实现与 `evidence/identify.txt` 为准）。
- **第三方离线复核**：`python identify.py` 无参数即输出本包 `brief` / `data` / `key` 三列指纹，不依赖平台账号或本机同批目录；与平台侧题包指纹/清单比对由验收方按同一算法执行。`evidence/cross-check.txt` 另逐包列出文件数、逐字节相同数、视图 id 集合与主题词命中，可离线直接阅读；`evidence/identify.txt` 逐包列出比对结果。
- **视图 id**：本包 `trail / profile / pulse / vane / ledger`（雪道图 / 纵剖面 / 雪深柱阵 / 风矢场 / 巡检台账）。已占用视图 id（须无交集）：`map/radar/fall/chord/sheet`、`light/phase/cmd/seeing/log`、`menu/spectrum/recipe/axes/blind`、`network/load/flow/tide/stress`、`kiln/smoke/cycle/heat/grade`、`ring/line/calendar/range/scatter`、`race/trend/share/value/bump`、`wave/curve/spectrum/score/board`。`cross-check.py` 同时解析他包 `reference/` 的视图 id 与 `brief.md` 主题词。
- **主题词**：本包专属词（`tests/cross_check.py` 的 `THEME_WORDS`）= 霜岭雪道、霜岭雪场、雪道巡检、FROST RIDGE、白桦径、云杉道、松针坡、寒星道、雪狐径、鹰嘴崖、雾凇岭、极光道、雪深柱阵、风矢场、压雪；主题域词 = 雪道、雪场、滑雪、巡检、雪深、雪面硬度、桩段、压雪、开板、风矢。实跑 55 个同批包：主题词 **0 命中**；视图 id **交集无**（以 `evidence/cross-check.txt` 为准）。已占用题材：票房、潮汐、窑火、轨交、精酿啤酒节、天文台变星、城镇宜居指数、风电场、城市声景；本包主题为虚构雪场开板前巡检，与上述均不同。
- **口径与结论**：逐字节相同 0 只排除「复制粘贴」；是否「同场景换皮」由验收方结合场景、数据、视图家族、视觉与难度来源人工判断。本包与同批同属「图表切换过渡」场景（客户指定题型），但数据域（雪道/桩段/雪况）、实体数（8×12=96）、视图家族（盘山线圆点 / 海拔剖面 / 雪深柱阵 / 风矢场 / 验讫台账）与视觉（雪原晨光冷调雪白 + 湖蓝 + 松绿/琥珀/珊瑚 + 橙选中）均为独立设计。差异对照详见 `README` §六（去重口径）与 `evidence/cross-check.txt`。

## 8. 限制声明（已实跑与未验证范围）

- **只承诺**：Windows 11 x64 桌面 + **Chromium 151**（本机实测版本号与实跑输出见 README §五 与 `evidence/tests.txt`；参考成品本身不需要 Python，任意近期桌面 Chromium 以 `file://` 打开即可）。
- **未验证、不伪造**：Linux / macOS、Firefox / WebKit / Safari、iOS/Android 真机、读屏器（NVDA / VoiceOver / 讲述人）、Docker 镜像内运行、云 CI 均**未跑**。本机无对应环境，**不声称这些环境已跑过或已通过**；参考成品为纯静态 HTML/CSS/JS（无平台相关代码），预期在其他桌面 Chromium 同样运行，但需验收方在对应环境按 README 命令复跑或按最小启动步骤人工核对。
- **不做**：Docker / 云 CI、真实数据/账号/后端、暗色主题、多语言、原生 App、真实雪场/真实测量；不把派生值预存进数据文件。
- **证据边界**：`evidence/` 由实跑生成，截图/导出/测试输出以归档文件为准；`README` §七（限制与未验证范围）与 `evidence/summary.md` 记录未验证范围与限制。任何「N passed」类数字只应来自 `evidence/tests.txt` / `evidence/fresh-clone.txt` 的实跑原文，文档不得预填或编造。
- **文档边界**：本文件与 `brief.md` / `rubric.md` 不写投标、报价、内部评审或平台投标话术；仅保留题号 `ClawHunt #12266` 与 MIT 授权信息。

## 9. 白名单 / 安全声明

- 参考成品零网络：`file://` 下仅加载 `index.html` + `styles.css` + `data.js` + `engine.js` + `app.js`；无 `fetch` / `XMLHttpRequest` / WebSocket / 动态 import / `eval` / `innerHTML`；严格 CSP `default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self' data:`；无内联脚本/内联样式/事件属性（仅通过 CSSOM 设置 tooltip 定位）。
- 导出文件：SVG 仅允许 `svg/title/desc/g/rect/line/circle/path/text`，不含 `<script>`、`<image>`、`foreignObject`、`href`、`url(`、`style=`、`<style>`、事件属性或外链；CSV 为纯文本数据。
- 数据为虚构合成，不含真实个人信息、有效凭证或敏感数据；`input/data/*` 与 `tokens.json` 为只读基线，`generate.py --check` 可校验未被篡改。
