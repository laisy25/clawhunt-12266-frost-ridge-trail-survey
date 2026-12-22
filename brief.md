# 霜岭雪道巡检志 · 2026 开板前 96 段雪况与风险清查 —— Visual Coding 出题委托（R1–R3）

> 委托方：霜岭山地运营中心 · 雪季编务组（虚构机构）｜执行方：你（前端 / 数据可视化工程师）
> 交付物：一个可离线运行的单页数据故事（HTML + CSS + 原生 JS，零构建、零外链、零第三方库）+ 源码 + 运行说明
> 输入素材：`input/data/`（8 条雪道 × 12 个桩段 = 96 条原始读数与口径）、`input/design/`（视觉 token、设计说明、目标参考图）
> 说明：本 brief 与 `input/` 发给做题者；`reference/`（参考成品）、`rubric.md`、`tests/`、`evidence/` 由验收方持有。全部雪道、品牌、人名、读数与文案均为**原创建模虚构**，不含真实雪场、真实测量、凭证或隐私；授权 MIT（见 `SOURCES.md`）。

## 原始需求（客户委托 · 三轮演进）

### 委托背景

2026–27 雪季开板前，霜岭雪场对 **8 条雪道 × 12 个桩段 = 96 段**完成雪况与风险巡检（`input/data/readings.csv`）。雪季编务组要在开板发布页上线互动数据故事《霜岭雪道巡检志》，要求只有一句话——**"同一批 96 段，五种看法；切换看法时标记要连得上，像剪辑，不像翻页；每一段都要能带走、能上手、能过审。"**

数据在 `input/data/`：`readings.csv`、`trails.json`、`segments.json`、`rules.json`、`meta.json`；口径见 `input/data/README.md` 与本文 §4.1。数据为**原创虚构合成**，不得替换为真实雪场、真实测量或真实人员。

### R1 · 第一轮：把 96 段讲成五张图（静态五视图与口径）

1. **单页作品**：1440×960 首屏可见品牌、标题、六 KPI、图表卡（五视图 tab、八雪道切换、播放与速度、图例）与右栏（雪道档案、桩段档案、导出区）；断网 `file://` 直开可运行。
2. **五种视图**（同一批 96 枚「雪道 × 桩段」标记，切换只改编码，不换数据、不重建标记）：**雪道图 trail**（8 条盘山线各布 12 点；半径 ∝ 坡度，色 = 风险；当前道加粗湖蓝，关注段外加湖蓝虚线环与注记；指北针 + 山顶/山脚说明）；**纵剖面 profile**（8 条海拔折线 + 浅填，纵轴 1350–1900 m；当前道加粗湖蓝；选中段画橙竖虚线）；**雪深柱阵 pulse**（8 行 × 12 列竖柱，行内 0–60 cm，色 = 风险；右侧平均雪深；当前行湖蓝带、选中列橙带）；**风矢场 vane**（8×12 箭头指向风吹去的方向 = 风向 + 180°，箭长 ∝ 风速，色 = 风险；指北针；右侧平均风速）；**巡检台账 ledger**（8×12 圆角验讫格，色 = 风险；右侧安全率与综合判定；行带/列带同上）。
3. **换雪道与选桩段**：8 个雪道按钮切当前道；12 枚桩段图例（`S1 0–100 m` … `S12 1100–1200 m`）点选/再点取消；点标记 = 切道并选该段；选中段 8 枚橙描边满透明、其余 88 枚降透明，并联动色带/竖线/档案；「清除桩段」或 `Esc` 清除（同时隐藏提示框）。**列标签 `col-label` 是静态文字，不可点。**
4. **读数与叙事**：六 KPI 卡；「看点」40 条（5 视图 × 8 道）；「雪道档案」12 行；「桩段档案」未选时显示当前道关注段、选中时显示该段八道横向统计（`clear-seg` 仅选中时可见）；可展开「巡检数据表」96 行 × 12 列；12 枚图例是**桩段选择器**（非指标图例），风险三色靠读图提示与页脚说明。
5. **口径可复算**：风险、需压雪、综合判定、难度、安全率、排名、均值、关注段、桩段统计、KPI 全按 §4.1 整数定点半入、实时计算；**派生值不得写进数据文件**（`generate.py --check` 会拦截）。
6. **视觉**：按 `tokens.json` 与 `design-notes.md`；`design-desktop.png`（1440×960）与 `design-mobile.png`（390×844）是默认态（雪道图 · 白桦径、未选桩段）目标。气质「雪原晨光」：冷调雪白纸面、纸白卡、深墨正文、湖蓝作当前道/关注环、松绿/琥珀/珊瑚风险三色、橙仅作选中桩段；宋体标题 + 雅黑正文 + Bahnschrift 数字；不暗色、不堆彩色块、不写营销感叹号。

### R2 · 第二轮：切换要像剪辑，不像翻页（连续变形与交互）

1. **连续变形**：切视图 600ms、换雪道 420ms，96 枚标记从当前几何连续过渡（easeOutCubic），不是整层淡入淡出/硬切；同一批 `<path data-testid="mark">` 不重建；各视图形态（圆点/柱/箭头/验讫格）插值 x/y/w/h/r/cx/cy/opacity/stroke-width（箭头另含 len/rot）；静态层交叉淡化；行带、列带、竖线、关注环与注记连续移动/淡入淡出。
2. **可打断**：过渡中再切从**当前插值帧**继续，不跳回起点、不重播；快速连点只保留最后目标；收束后无残留 rAF/定时器/重复标记。
3. **播放**：`▶ 巡完全程` / `⏸ 暂停` + `0.5× / 1× / 2×`；1× 1400ms、2× 700ms、0.5× 2800ms/道；`t8 → t1` 回绕；暂停即停；播放中手动换道/切视图/点标记/选桩段/改速度都重置节拍；减少动态固定 1200ms/道、速度不改变节拍且无过渡。
4. **键盘**：视图 tablist `←/→/Home/End` 回绕、roving tabindex、焦点随选中；雪道 radiogroup 同理（含 `↑/↓`）；图表区聚焦后 `1–5` 切视图、`←/→` 换道、`Home/End` 首末道、`Space` 或 `P` 播放、`Esc` 清桩段并隐藏提示；焦点在原生按钮/下拉时数字键不抢事件；`:focus-visible` 2px 湖蓝描边；跳过链接 `a.skip[href="#main"]` → `main#main`。
5. **悬停与选中**：悬停标记显示 tooltip，移出/`Esc`/状态切换时隐藏。点标记 = 切道 + 选段（280ms）；再点**同一标记** = 取消选中、保留该道；再点**另一道同一段** = 换道、保留该段；点另一段 = 切道并选该段。换雪道（按钮/键盘/播放/点标记）默认**保留**已选桩段；点图例 = 选/再点取消（260ms）。`clear-seg` 或 `Esc` 清除并隐藏提示。
6. **减少动态**：`prefers-reduced-motion: reduce` 时全部切换/选中 0ms、无补间、`data-animating=false`、`data-anim-t=1`；播放固定 1200ms/道、速度不改变节拍。
7. **URL 深链**：`#view=<trail|profile|pulse|vane|ledger>&trail=<t1..t8>[&seg=<s1..s12>]`（键序 view、trail、seg）；加载恢复；操作后 `history.replaceState` 写规范 hash（不堆历史）；`hashchange` 生效；非法值逐项回退（view→trail、trail→t1、seg→无）并写回。

### R3 · 第三轮：开板前收口（导出、分享、手机、无障碍与工程质量）

1. **复制链接**：写入当前完整 URL（含 hash）；成功 `link-status` = `链接已复制` + toast；剪贴板不可用/被拒时降级 `复制失败：请手动复制地址栏链接` + toast；toast 约 2.2s 自动隐藏。
2. **导出 SVG**：1200×840 自包含海报（§4.7）；文件名 `frost-ridge-trail-survey-2026-<view>-<trail>.svg`；可独立打开渲染。
3. **导出 CSV**：96 行 × 12 列（与状态无关）；UTF-8 BOM、CRLF、全字段双引号；文件名 `frost-ridge-trail-survey-2026-readings.csv`。
4. **手机 390×844**：单栏、KPI 2×3、tab 5 等分一行、雪道 4×2、按钮高 ≥ 36px、图例换行不越界、紧凑图表（容器宽 < 700 时 `viewBox` 宽 = 容器宽、高 400）；任何视口无整页横滚；数据表仅卡内横滚。
5. **无障碍**：跳过链接；`role="img"` + `aria-labelledby="chart-heading chart-desc"` + 同步 `#chart-desc`；tablist/radiogroup/图例/播放/数据表 ARIA；`role="status"` 播报区与状态；`caption` + `th[scope="col"]`；原生 `button`/`select`。
6. **工程质量**：严格 CSP（`default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self' data:`）；无内联脚本/内联样式/事件属性；无 `eval`/`fetch`/`XMLHttpRequest`/`innerHTML`/动态 import；无第三方库/外链字体/图片；控制台零报错；resize 瞬时重排且保持状态/hash/历史长度。

## §4 验收契约（可自动核对）

> 派生答案以 `tests/oracle.py` 为准（只读 `input/data/` 独立复算；`python tests/oracle.py` 打印全量派生值与边界锚点）。本节阈值、文案模板、DOM 名称与测试 id 与参考成品、测试逐项对应。

### 4.1 数据与口径（整数定点、半入；所有派生值实时计算）

**原始读数**（96 行，行序 `t1→t8` × `s1→s12`）：`elev_m` 整数 m（1387–1883）；`slope_tenths` 0.1°（80–275 = 8.0°–27.5°）；`snow_cm` 整数 cm（18–50）；`hardness` 0–100 整数（54–87）；`wind_tenths` 0.1 m/s（42–136 = 4.2–13.6 m/s）；`wind_dir_deg` 0–359°（**气象约定：风吹来的方向，0°=正北**）；`vis_tenths` 0.1 km（7–26 = 0.7–2.6 km）。雪道/桩段/巡检员/朝向/起终点见 `input/data/README.md`。

**半入**：`half_up(num, den) = ⌊(2·num + den)/(2·den)⌋`（round half up）；均值/率/安全率先算到 0.1 定点再显示；逐条海拔保持整数，桩段平均海拔 1 位小数。

- **风险**（含端点）：`high` 风速 ≥ 120（12.0 m/s）或 能见度 ≤ 8（0.8 km）或 雪深 < 20 cm 或 硬度 ≥ 85 或（坡度 ≥ 220（22.0°）且 雪深 < 30 cm）；`watch`（非高风险时）风速 ≥ 90（9.0 m/s）或 能见度 ≤ 12（1.2 km）或 雪深 < 30 cm 或 硬度 ≥ 78 或 硬度 ≤ 30 或 坡度 ≥ 200（20.0°）；其余 `safe`。
- **需压雪**：硬度 ≥ 78 或 雪深 < 25 cm。**综合判定**：高风险 ≥ 1 段 → `暂缓开放`；否则 注意 ≤ 4 且 需压雪 ≤ 2 且 平均雪深 ≥ 30.0 cm → `可开放`；否则 `整改后可开放`。
- **难度**（按该道最大坡度）：< 120 初级；< 180 中级；< 240 高级；否则 专家。
- **雪道统计**：`meanSnow = half_up(Σsnow×10, 12)`（0.1 cm）；`meanHard = half_up(Σhard×10, 12)`；`meanSlope = half_up(Σslope, 12)`；`meanWind = half_up(Σwind, 12)`；`safety = half_up(safe×1000, 12)`（0.1%）；**排名** = 1 + 安全率严格更高的道数（并列同名次、后续跳号）；**关注段** = 风险严重度最高（高 > 注意 > 安全）、并列取桩段序小者。
- **风向八方位**：`idx = ⌊(((deg + 22.5) mod 360)/45)⌋ mod 8`，依次 北/东北/东/东南/南/西南/西/西北；展示加「风」。
- **桩段统计**（8 道算术平均）：`meanElev = half_up(Σelev×10, 8)`（0.1 m）；`meanSlope = half_up(Σslope, 8)`；`meanSnow = half_up(Σsnow×10, 8)`；`meanWind = half_up(Σwind, 8)`；最陡 = 坡度最大、最浅 = 雪深最小，**并列取道序小者（t1→t8）**。
- **全局**：高风险 **8/96**（8.3%，涉及 t4/t6/t7 三条道）；注意 **45/96**；安全 **43/96**（44.8%）；需压雪 **23/96**（24.0%）；平均雪深 **36.5 cm**；可开放 **2/8**（t1、t3）、整改 **3**（t2、t5、t8）、暂缓 **3**（t4、t6、t7）；最浅 **鹰嘴崖 S2 · 18 cm**；最大风速 **13.6 m/s**（鹰嘴崖 S4 · 西南风）；最陡 **27.5°**（鹰嘴崖 S4）。

**八道锚点**（判定 / 安全率 / 排名 / 最大坡度→难度 / 关注段）：

| 雪道 | 判定 | 安全率 | 排名 | 最大坡度→难度 | 关注段 |
| --- | --- | --- | --- | --- | --- |
| t1 白桦径 | 可开放 | 83.3% | 1 | 17.7°→中级 | S4 |
| t2 云杉道 | 整改后可开放 | 50.0% | 3 | 21.8°→高级 | S3 |
| t3 松针坡 | 可开放 | 83.3% | 1 | 17.2°→中级 | S3 |
| t4 寒星道 | 暂缓开放 | 41.7% | 4 | 24.2°→专家 | S5 |
| t5 雪狐径 | 整改后可开放 | 25.0% | 5 | 11.9°→初级 | S1 |
| t6 鹰嘴崖 | 暂缓开放 | 25.0% | 5 | 27.5°→专家 | S2 |
| t7 雾凇岭 | 暂缓开放 | 25.0% | 5 | 23.3°→高级 | S5 |
| t8 极光道 | 整改后可开放 | 25.0% | 5 | 24.2°→专家 | S2 |

**已知边界（必须全部成立）**：t4-s5 风 12.0 → 高风险（含端点，硬度 82 需压雪）；t7-s3 风 11.9 → 注意（硬度 80 需压雪）；t7-s7 能见度 0.8 → 高风险（不压雪）；t7-s10 能见度 0.9 → 注意（不压雪）；t6-s2 雪深 18 → 高风险 + 需压雪（最浅）；t5-s8 雪深 29 → 注意不压雪；t5-s4 雪深 30 → 安全；t6-s6 硬度 87 → 高风险 + 需压雪；t2-s11 硬度 84 → 注意 + 需压雪；t2-s8 硬度 78 → 注意 + 需压雪（含端点）；t6-s5 坡 26.6° 且雪深 29 → 高风险；t7-s4 坡 22.3° 但雪深 32 → 仅注意；t2-s2 坡 18.3° 雪深 39 → 安全；风向 22→北（t1-s4）、23→东北（t1-s3）、67→东北（t2-s3）、68→东（t2-s4）、337→西北（t8-s2）、338→北（t8-s1）。**并列/跳号**：t1/t3 83.3% 并列第 1；t2 50.0% 第 3（跳号）；t4 41.7% 第 4；t5/t6/t7/t8 25.0% 并列第 5。**派生值不落盘**：`input/data/*` 与 `reference/data.js` 只含原始读数、元数据与规则。

**六 KPI**（`kpi-<key>` / `kpi-<key>-sub`）：`open` `2 / 8` / `整改 3 · 暂缓 3`；`high` `8 / 96` / `占比 8.3% · 涉及 3 条雪道`；`safe` `43 / 96` / `占比 44.8%`；`groom` `23 / 96` / `占比 24.0%`；`snow` `36.5 cm` / `最浅 鹰嘴崖 S2 · 18 cm`；`wind` `13.6 m/s` / `鹰嘴崖 S4 · 西南风`。

### 4.2 文案与档案（逐字一致；`—` 处不得留空）

- **标题/状态**：`chart-title` = `<视图名> · <雪道名>`（`雪道图 · 白桦径`）；`view-eyebrow` = `视图 N / 5`；`view-subtitle`/`view-hint` 取 `meta.json`；`live-status` = `当前：<视图名> · <雪道名>（<难度>，安全率 <xx.x>%，<判定>）`，选中时追加 ` · 已选桩段：<S4 · 300–400 m>`；`#chart-desc` = `视图：<视图名>；<live-status>。<view-hint>`。
- **看点**（`insight`，40 条，逐字按模板；`<S?>` = 桩段标签如 `S4`）：
  - `trail`：`<道名>（<难度>）判定「<判定>」：安全率 <xx.x>%，高风险 <H> 段、注意 <W> 段、需压雪 <G> 段；最陡 <maxSlope>°（<S?>），最大风速 <maxWind> m/s（<S?>）。全场可开放 2/8，高风险 8/96。`
  - `profile`：`<道名>纵剖面：起点 <top> m → 终点 <bottom> m，落差 <drop> m；平均坡度 <meanSlope>°、最大坡度 <maxSlope>°（<S?>）；平均雪深 <meanSnow> cm，平均硬度 <meanHard>。`
  - `pulse`：`<道名>雪深柱阵：平均雪深 <meanSnow> cm，最浅 <minSnow> cm（<S?>）、最深 <maxSnow> cm（<S?>）；低于 20 cm 的桩段 <n20> 段、低于 30 cm 的 <n30> 段；需压雪 <G> 段。`
  - `vane`：`<道名>风矢场：平均风速 <meanWind> m/s、最大风速 <maxWind> m/s（<S?>，<风向>风）；≥ 9.0 m/s 的桩段 <n90> 段、≥ 12.0 m/s 的 <n120> 段；最弱 <minWind> m/s（<S?>）。`
  - `ledger`：`<道名>巡检台账：安全率 <xx.x>%（安全 <S>/12），判定「<判定>」；高风险 <H> 段、注意 <W> 段、需压雪 <G> 段；平均雪深 <meanSnow> cm。`
  - 例：`白桦径（中级）判定「可开放」：安全率 83.3%，高风险 0 段、注意 2 段、需压雪 2 段；最陡 17.7°（S4），最大风速 8.1 m/s（S5）。全场可开放 2/8，高风险 8/96。`
- **雪道档案**（`trail-detail`）：`trail-name` 道名；`trail-chip` = `当前雪道 · 安全率第 N`；`trail-tag` = `<难度> · <朝向>坡`；`trail-blurb` = `note`；`[data-key]` 12 行（t1 例）：`verdict` 综合判定 `可开放`；`safety` 安全率 `83.3%`；`rank` 安全率排名 `第 1 / 8`；`risk` 风险段 `高风险 0 · 注意 2 · 安全 10`；`groom` 需压雪 `2 / 12 段`；`meanSnow` 平均雪深 `40.3 cm`；`meanHardness` 平均硬度 `63.8`；`maxSlope` 最大坡度 `17.7°（S4）`；`maxWind` 最大风速 `8.1 m/s（S5）`；`drop` 落差 `310 m`；`difficulty` 难度 `中级`；`ranger` 巡检员 `沈知夏`。
- **桩段档案**（`seg-detail`）：`seg-name` = `S4 · 300–400 m`；`seg-chip` = 选中 `已选桩段 · 第 k 段`，未选 `<当前道名> 关注段 · 第 k 段`；`seg-def` = `桩段 <S4> 覆盖 <300–400 m>；八条雪道同段横向比较海拔、坡度、雪深与风速。`；`[data-key]` 8 行（s4 例）：`elev` 平均海拔 `1683.5 m`；`slope` 平均坡度 `20.5°`；`snow` 平均雪深 `38.6 cm`；`wind` 平均风速 `8.2 m/s`；`risk` 风险分布 `高风险 1 · 注意 5 · 安全 2`；`groom` 需压雪 `2 / 8`；`steepest` 最陡雪道 `鹰嘴崖 27.5°`；`shallowest` 最浅雪道 `雪狐径 30 cm`（未选时显示当前道关注段，如 t1→s4、t6→s2）。
- **关注注记**（`focus-note`，仅雪道图）：`<道名> · 关注段 <S4>（<注意>）：坡度 <17.7>° · 雪深 <46> cm · 风速 <7.4> m/s`；例 `白桦径 · 关注段 S4（注意）：坡度 17.7° · 雪深 46 cm · 风速 7.4 m/s`。
- **Tooltip**（`role="tooltip"`，`hidden` 切换；四行）：`.tt-title` = `<道名> · <S4> · <300–400 m>`；`.tt-l1` = `海拔 <1657> m · 坡度 <17.7>° · 雪深 <46> cm`（逐条海拔为整数）；`.tt-l2` = `硬度 <79> · 风速 <7.4> m/s（<北>风） · 能见度 <1.8> km`；`.tt-l3` = `风险：<注意> · 需压雪：<是>`。示例（t1-s4）：`白桦径 · S4 · 300–400 m` / `海拔 1657 m · 坡度 17.7° · 雪深 46 cm` / `硬度 79 · 风速 7.4 m/s（北风） · 能见度 1.8 km` / `风险：注意 · 需压雪：是`。
- **Toast**：`链接已复制`、`已导出 SVG：<文件名>`、`已导出 CSV：<文件名>`、`复制失败：请手动复制地址栏链接`；约 2.2s 自动隐藏。

### 4.3 五视图几何（`W` = `chart-wrap` 的 `clientWidth`；`H` = 400；紧凑 = `W < 700`，改 padding/字号/标记尺寸）

统一：96 枚标记恒为 `#chart path[data-testid="mark"]` 的同一批 DOM（`t1→t8` × `s1→s12`），`data-key=<trail>-<seg>`；`fill`/`stroke`/`stroke-width`/`opacity` 与 `data-*` 同步。圆点 = 圆角矩形特例（`w=h=2r`、圆角 `=r`）；柱/格为圆角矩形；箭头为路径（`data-rot`/`data-len`）。全部几何以 `tests/oracle.py` 的 `frame/geometry/static_expect` 为准。**层序**：`#static-layers`（5 组 `static-<view>`，当前 1、其余 0）→ `row-band` → `seg-band` → `seg-rule` → `mark` ×96 → `focus-ring` → `focus-note`。

**标记样式**（fill = 风险色：安全 `#2E8B6E`、注意 `#D99A2B`、高风险 `#D9534F`；描边默认白 `#FFFFFF`）：

| 视图 | 当前道 op | 其余道 op | 当前道描边宽 | 其余道描边宽 |
| --- | --- | --- | --- | --- |
| trail | 1.0 | 0.78 | 1.6 | 1.2 |
| profile | 1.0 | 0.68 | 1.6 | 1.1 |
| pulse | 1.0 | 0.62 | 1.4 | 1.0 |
| vane | 1.0 | 0.68 | 1.2 | 0.8 |
| ledger | 1.0 | 0.64 | 1.6 | 1.0 |

> 选中桩段时：该段 8 枚 `opacity=1`、描边 `#E07A3F`、宽 2.2；其余 88 枚一律 `opacity=0.30`、白描边 0.8（覆盖上表；`data-selected` 仍 = 当前道，`data-seg-selected` = 选中段）。`data-visible` = `opacity > 0.01 && w > 0.05 && h > 0.05`（五视图 96 枚均可见）。

- **trail**：`padL/padR/padT/padB = 40/32/56/34`（紧凑 `16/16/44/36`）；`plotW=W−padL−padR`，`plotH=H−padT−padB`，`bandW=plotW/8`，`sway=13`（5.5）。第 i 道（t1=0…t8=7）、第 k 段：`xc=padL+(i+0.5)·bandW`，`t=(k+0.5)/12`，`x=xc+sway·sin(5.2t+1.1i)`，`y=padT+t·plotH`；`r=rMin+(slope_tenths/275)(rMax−rMin)`，`rMin/rMax=3.0/8.4`（2.2/5.6）。静态：8 `trail-path`（道色；宽 5.2/3.4，紧凑 4.6/3.0；op 1/0.62）；8 `trail-label`（桌面 `名称 · 难度`、紧凑仅 `名称`；当前 `#1D5C8C`、其余 `#12283C`）；`map-note` = `山顶 1660–1900 m · 山脚 1370–1460 m`；`compass` 含 `N`。`focus-ring`：圆心 = 当前道关注段标记 `(x,y)`，`r=标记 r+9`（+6），`stroke=#1D5C8C`、宽 1.6、虚线 `3 4`、`fill=#1D5C8C` `fill-opacity=0.04`；`focus-note`：`x=14`（10）、`y=H−10`（`H−8`）。
- **profile**：`padL/padR/padT/padB = 114/22/46/46`（`84/14/34/40`）；`yMin=1350, yMax=1900`；`x=padL+(k+0.5)·plotW/12`；`y=padT+(1900−elev_m)/550·plotH`；圆点半径当前 4.4（3.3）/其余 2.8（2.1）。静态：8 `profile-line`（道色；宽 2.8/1.4，紧凑 2.2/1.2；op 1/0.45）；8 `profile-area`（道色；`fill-opacity` 0.16/0.04，紧凑 0.18/0.05）；`elev-tick` = `1900,1800,1700,1600,1500,1400`；8 `row-label`（当前道 `#1D5C8C`）；12 `col-label`（`S1..S12`）。选中时 `seg-rule`：`x=padL+(k+0.5)·plotW/12`，`y1=padT`，`y2=padT+plotH`，`#E07A3F`、宽 1.6、虚线 `3 4`，仅 profile 可见。
- **pulse**：`padL/padR/padT/padB = 98/60/46/40`（`68/48/36/34`）；`colW=plotW/12`、`rowH=plotH/8`；`cyRow=padT+(i+0.5)·rowH`，`rowBase=cyRow+0.40·rowH`；`barW=max(6,min(13,0.38·colW))`（紧凑 `max(3,min(7,0.42·colW))`）；`barH=(snow_cm/60)·(0.78·rowH)`；`x=padL+(k+0.5)·colW−barW/2`，`y=rowBase−barH`，`r=min(2.5,barW/2)`。静态：`row-label`×8 + `row-score`×8（平均雪深，如 `40.3 cm`；当前 `#1D5C8C`、其余 `#5C7286`）；`col-label`×12；`pulse-note` = `柱高 = 雪深（每行 0–60 cm）· 右侧 = 平均雪深`。
- **vane**：`padL/padR/padT/padB = 96/78/54/40`（`68/54/44/34`）；`colW=plotW/12`、`rowH=plotH/8`；中心 `(padL+(k+0.5)·colW, padT+(i+0.5)·rowH)`；`L=lenMin+min(1, wind_tenths/140)(lenMax−lenMin)`，`lenMin/lenMax=9/30`（6/15）；`deg=(wind_dir_deg+180) mod 360`；杆半宽 1.3（0.9）、头半宽 3.6（2.4）、头长 7.0（4.5）；包围盒 `half=L/2+3.6`（`+2.4`），`x=cx−half,y=cy−half,w=h=2half,r=0`，`data-rot=deg`、`data-len=L`。静态：`row-label`×8 + `row-score`×8（平均风速，如 `6.6 m/s`）；`col-label`×12；`vane-note` = `箭头指向风吹去的方向（风向 + 180°）· 箭长 ∝ 风速`；`compass`（`N`）。
- **ledger**：`padL/padR/padT/padB = 96/122/48/38`（`68/88/38/32`）；`colW=plotW/12`、`rowH=plotH/8`；中心同上；`side=min(20, 0.42·colW, 0.58·rowH)`（紧凑 `min(10.5, 0.72·colW, 0.50·rowH)`），`r=0.28·side`，`x=cx−side/2,y=cy−side/2`。静态：`row-label`×8 + `row-score`×8（安全率，如 `83.3%`）+ `row-verdict`×8（判定；色：可开放 `#2E8B6E` / 整改后可开放 `#B7791F` / 暂缓开放 `#C0392B`）；`col-label`×12；`ledger-note` = `每格一枚验讫标记 · 右侧为安全率与综合判定`。
- **色带/竖线/环/注记**：`row-band` 仅 pulse/vane/ledger 可见：`x=padL−5`，`y=padT+(i+0.5)·rowH−rowH/2+1`，`w=plotW+10`，`h=rowH−2`，`rx=8`，`fill=#1D5C8C`，`opacity=0.08`；其余视图 `opacity=0`、`data-visible=false`。`seg-band` 仅 pulse/vane/ledger 且选中时可见：`x=padL+k·colW+2`，`y=padT`，`w=colW−4`，`h=plotH`，`rx=6`，`fill=#E07A3F`，`opacity=0.08`。

### 4.4 DOM 契约（验收自动化依赖）

- **根**：`body[data-view][data-trail][data-seg][data-animating][data-anim-t][data-playing][data-ready]`；默认 `view=trail, trail=t1, seg=""`；`data-ready="true"` 表示初始化完成；`data-anim-t` 为缓动进度 0→1（收束 `1`）；`data-animating` 过渡中 `true`、收束 `false`。
- **图表**：`svg#chart[data-testid="chart"]`，`viewBox="0 0 W H"`、`width=W`、`height=H`、`role="img"`、`aria-labelledby="chart-heading chart-desc"`；`h2#chart-heading[data-testid="chart-title"]`；`p#chart-desc.sr-only`；`chart-wrap[data-testid="chart-wrap"]`（`tabindex="0"`、`role="group"`、`aria-label` 含快捷键）；`view-eyebrow`、`view-subtitle`、`view-hint`、`insight`、`live-status`（`role="status" aria-live="polite"`）。
- **标记**：`path[data-testid="mark"][data-key][data-trail][data-seg][data-x][data-y][data-w][data-h][data-r][data-cx][data-cy][data-rot][data-len][data-opacity][data-visible][data-selected][data-seg-selected]` + `fill/stroke/stroke-width/opacity`；`data-selected`=当前道，`data-seg-selected`=选中段（未选 `false`）。
- **视图 tab**：`view-tabs[role="tablist"]` 内 5 个 `button[data-testid="view-tab"][data-view]`（`role="tab"`、`aria-selected`、`aria-controls="chart"`、roving `tabindex`；顺序 `trail,profile,pulse,vane,ledger`；文本 = 视图名）。**雪道**：`trail-group[role="radiogroup"]` 内 8 个 `button[data-testid="trail-btn"][data-trail]`（`role="radio"`、`aria-checked`、roving `tabindex`；文本 = 雪道名，可含 `aria-hidden` 色点）。
- **播放**：`play-toggle[data-testid="play-toggle"]`（`aria-pressed`；文本 `▶ 巡完全程` / `⏸ 暂停`）；`select[data-testid="speed-select"]`（值 `0.5/1/2`，文本 `0.5×`/`1×`/`2×`）。
- **图例**：`legend[data-testid="legend"]`（`role="group"`）内 12 个 `button[data-testid="legend-item"][data-seg]`（`aria-pressed`；s1..s12；整项文本 `S1 0–100 m`，`.lg-name`=`S1`、`.lg-mean`=`0–100 m`，中间空格）。
- **侧栏**：`trail-detail`（`trail-name`、`trail-chip`、`trail-tag`、`trail-blurb`、`trail-rows` 内 12 个 `[data-key]` 行）；`seg-detail`（`seg-name`、`seg-chip`、`seg-def`、`seg-rows` 内 8 个 `[data-key]` 行、`clear-seg` 仅选中时可见）；`copy-link`、`export-svg`、`export-csv`、`link-status`（`role="status"`，初始 `尚未复制链接`）、`export-status`（`role="status"`，初始 `尚未导出`）。
- **提示/提示条**：`tooltip[data-testid="tooltip"]`（`role="tooltip"`、`hidden`；`.tt-title`/`.tt-l1`/`.tt-l2`/`.tt-l3`）；`toast[data-testid="toast"]`（`role="status"`、`hidden`，约 2.2s 自动隐藏）。
- **数据表**：`table-toggle`（`aria-expanded`、`aria-controls="data-table-wrap"`、文本 `展开数据表（96 行 × 12 列）` / `收起数据表`）；`data-table-wrap`（默认 `hidden`）；`table[data-testid="data-table"]`（`caption` = `霜岭雪场 2026 开板前巡检数据表（96 行 × 12 列）`；`thead th[scope="col"]` × 12；`tbody tr[data-key=<trail>-<seg>]` × 96；每行 12 `td`）。表列：`雪道 / 桩段 / 里程 / 海拔(m) / 坡度(°) / 雪深(cm) / 雪面硬度 / 风速(m/s) / 风向(°) / 能见度(km) / 风险等级 / 需压雪`；行序 `t1→t8` × `s1→s12`；与状态无关。
- **KPI**：`kpi-<open|high|safe|groom|snow|wind>` 与 `-sub`（§4.1）。

### 4.5 动效与播放

- **时长**：切视图 600ms、换雪道 420ms、选/取消桩段 260ms、点标记 280ms；一律 `easeOutCubic`（`1−(1−t)³`；`data-anim-t` 暴露缓动输出）。减少动态时全部 0ms、`data-animating=false`、`data-anim-t=1`。
- **过渡**：状态变更同步置 `data-animating="true"` 与 `data-view/trail/seg`；收束置 `false`；中帧 = 起点 + (终点−起点)×进度（标记 x/y/w/h/r/cx/cy/opacity/stroke-width，箭头另含 len/rot；色带/竖线/关注环/静态层透明度按同一进度插值）；填充/描边颜色在过渡开始即切目标语义色；色带/环/注记/静态层可见性按目标态。
- **打断**：过渡中再切从当前插值帧继续；快速连点只保留最后目标；收束后无残留 rAF（空闲 1s 几何不变）。
- **播放**：`data-playing` 与按钮文本/`aria-pressed` 同步；手动操作重置节拍；暂停清定时器；减少动态固定 1200ms/道、忽略速度、无过渡。

### 4.6 URL 深链

- 规范：`#view=<v>&trail=<t1..t8>[&seg=<s1..s12>]`（键序 view、trail、seg）。加载时解析并逐项校验；缺省/非法项回退默认（`trail` / `t1` / 无 seg），随后 `history.replaceState` 写回；例 `#seg=s3&trail=t8&view=vane` → `#view=vane&trail=t8&seg=s3`；空 hash → `#view=trail&trail=t1`。
- 应用内只 `replaceState`（`history.length` 不变）；外部 `hashchange` 生效并写回规范 hash；非法值逐项回退。

### 4.7 导出契约

- **SVG 海报**：`xmlns="http://www.w3.org/2000/svg"`、`width="1200" height="840" viewBox="0 0 1200 840"`、`role="img"`、`aria-labelledby="poster-title poster-desc"`、`data-kind="poster" data-view data-trail data-seg`（未选 `""`）、`<title>`/`<desc>`。内容：雪白底 + 深蓝顶条 → 品牌行 → `霜岭雪道巡检志` + 副题 → 右上 `视图 N / 5 · 视图名` → 当前行 `<雪道名> · <判定> · 安全率 <xx.x>%[ · 已选桩段：<S4>]` → KPI 摘要行 `可开放 2 / 8 · 高风险 8 / 96 · 安全 43 / 96 · 需压雪 23 / 96 · 平均雪深 36.5 cm · 最大风速 13.6 m/s` → 当前视图静态层（`W=1200, H=600`，`translate(0,150)`）→ 96 枚 `export-mark`（`data-testid="export-mark"`，含 `data-key/trail/seg/kind/risk/x/y/w/h/r/cx/cy/rot/len/opacity/visible/selected/seg-selected`、`d`、`fill`、`stroke`、`stroke-width`、`opacity`；96 枚全部可见）→ trail 含 `focus-ring`/`focus-note` → 三风险图例（安全/注意/高风险）与 `颜色 = 风险等级；当前雪道 = 湖蓝；已选桩段 = 橙` → 8 道图例（`名称 难度 安全率`，如 `白桦径 中级 83.3%`）→ 来源/虚构/MIT 行（`数据与品牌均为虚构，仅用于出题与评测 · 参考成品 MIT License · ClawHunt #12266`）。文件名 `frost-ridge-trail-survey-2026-<view>-<trail>.svg`。
  - 仅允许 `svg/title/desc/g/rect/line/circle/path/text`；禁止 `<script>`、`<image>`、`foreignObject`、`href`、`url(`、`style=`、`<style>`、事件属性、外链；样式全用显式 SVG 属性；可独立打开渲染。导出后 `export-status` = `已导出 SVG：<文件名>`，toast 同文。
- **CSV**：`frost-ridge-trail-survey-2026-readings.csv`；BOM（`\uFEFF`）开头、CRLF、每字段双引号（内部 `"` 转 `""`）；表头 `雪道,桩段,里程(m),海拔(m),坡度(°),雪深(cm),雪面硬度,风速(m/s),风向(°),能见度(km),风险等级,需压雪`；96 行 `t1→t8` × `s1→s12`；`海拔(m)` 逐条整数，`坡度/风速/能见度` 1 位小数，`风向` 整数，`风险等级` = `安全/注意/高风险`，`需压雪` = `是/否`；与状态无关。首行样例：`"白桦径","S1","0–100 m","1740","11.9","42","56","5.2","338","2.4","安全","否"`。导出后 `export-status` = `已导出 CSV：<文件名>`，toast 同文。
- **数据表**：同 CSV 的 12 列与行序，但第 3 列列头为 `里程`（值为 `0–100 m` 等）；`caption` 见 §4.4；仅 `data-table-wrap` 内横滚；默认折叠。
- **复制链接**：成功 `link-status` = `链接已复制`、toast 同文；剪贴板不可用/被拒时 `link-status` = `复制失败：请手动复制地址栏链接`、toast 同文；复制内容 = 当前完整 `location.href`（含规范 hash）。

### 4.8 响应式与无障碍

- **断点**：`W < 700` 紧凑（`H=400`、`viewBox` 宽 = 容器宽）；`>1120px` 两栏（图表卡 + 312px 右栏）；`≤1120px` 主区单栏、右栏两列、导出区跨两列；`>1180px` KPI 6 列、`≤1180px` 3 列、`≤720px` 2 列；`≤720px` 单栏、tab 5 等分一行、雪道 4×2、播放/导出按钮整行（高 ≥ 36px）、图例换行不越界；`≤400px` 可微调字号。任何视口 `document.documentElement.scrollWidth == window.innerWidth`；数据表仅 `data-table-wrap` 内横滚；resize 瞬时重排、保持视图/雪道/桩段/hash/历史长度；紧凑文字 ≥ 9px。
- **桌面 1440×960**：品牌/标题/六 KPI 一行 6 列/图表卡（5 tab、8 雪道按钮、播放与速度、图表、提示与看点、12 枚图例）/312px 右栏（雪道档案、桩段档案、导出区）首屏可见；图表卡与右栏顶部对齐；无裁切/重叠/整页横滚。
- **手机 390×844**：单栏；KPI 2×3；tab 5 等分同一行；雪道 4×2；图例/按钮不越界；紧凑图表高 400；数据表展开仅卡内横滚、`scrollWidth == 390`。
- **无障碍**：跳过链接 `a.skip[href="#main"]` → `main#main`；`#chart` `role="img"` + `aria-labelledby`；`#chart-desc` 同步；tablist/radiogroup/图例 `role=group`/tooltip `role=tooltip`/toast 与状态 `role=status`；播放 `aria-pressed`；`:focus-visible` 2px `#1D5C8C`；原生 `button`/`select`；roving tabindex 与 R2.4 键盘行为。

### 4.9 范围与不做清单

- 不接后端/数据库/账号/登录/多用户；不做实时数据/爬虫；不接第三方图表/动画库/字体/图片；不做暗色主题、多语言、原生 App；不做真实雪场/真实测量；不提供 Docker/云 CI（本机离线 Chromium 等价验证）；不把派生值预存进数据文件。
- 不改变 `input/data/*` 原始读数、`rules.json` 阈值与 `tokens.json`；`input/generate.py` 为唯一数据源，`--check` 须通过。

## §5 交付与自测（给做题者）

- 交付一个仓库/目录：`index.html`、样式、脚本、数据（可引用 `input/data/` 或内联只读副本）、`README.md`（运行 + 口径 + 自测）；建议附 `tests/`（独立复算 + 离线 Playwright）与 `evidence/`（实跑输出、截图、导出样例），写明环境与未验证范围。
- 运行环境：任意近期桌面 Chromium，`file://` 直接打开；零构建、零网络、零环境变量；不要求 Docker/CI。
- 自测：`python -m pytest -q`（或等价脚本）；`python input/generate.py --check`；口径对账 `python tests/oracle.py`（验收方独立 oracle，只读 `input/data/`）；每条 §4 契约给可核对断言；不得伪造或预填未实跑结果。
- 验收方持有 `reference/`、`rubric.md`、`tests/`、`evidence/`；实跑结果与证据归档在 `README` §五（本机实跑与证据包）与 `evidence/`，本文不预填通过数。

## 验收方式（客户 / 验收方）

1. 四部分齐全（本 brief、`input/`、参考成品、`rubric.md`）并在一个目录/仓库。
2. 参考成品在干净环境可启动运行、与原始需求逐条对应、达可交付水准。
3. `rubric.md` 对视觉、功能、定量结果各有可判定的「是/否」条件，并有反例、定量边界锚点与验收原文对照。
4. 附素材来源与授权说明（覆盖训练、评测并允许改写）；全部虚构、无真实数据/凭证/隐私/第三方内容。
5. 属「图表切换过渡 · Visual Coding SVG 与动画 · 困难」场景与题型，不与其他单重复（去重口径见 `SOURCES.md` 与 `README` §六）。
