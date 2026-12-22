# 霜岭雪道巡检志 · 2026 开板前 96 段雪况与风险清查 —— 验收 rubric

> 验收方对本题包逐条判定「是 / 否」。**40 条**：V 视觉与可用性 9、F 功能与交互 12、Q 定量结果 10、S 来源合规与交付 5、D 去重与边界 4；每条含判定问题、达标条件、反例与对应测试/证据。
> **P0**：● 35 条必须全「是」；○ 5 条（V1、V2、V4、V8、V9，人工视觉/可用性）可复核，判「否」须写具体理由。**总判定**：P0 全「是」且 40 条中「是」≥ 38 → 通过。
> 证据位：`evidence/`（`tests.txt`、`oracle.txt`、截图、导出样例、`cross-check.txt`、`identify.txt`、`MANIFEST.sha256` 等，以实际归档为准；本文件不预填通过数）。测试名均为 `tests/test_story.py` 实际函数名（45 项）。

## 一、视觉与可用性（V1–V9）

| # | 级别 | 判定问题 | 达标条件（是） | 反例（否） | 测试 / 证据 |
| --- | --- | --- | --- | --- | --- |
| V1 | ○ 人工 | 1440×960 首屏是否完整、无裁切遮挡？ | 品牌/大标题/副题、六 KPI 一行 6 列、图表卡（5 tab、8 雪道、播放与速度、图表、提示/看点、12 图例）与 312px 右栏（雪道档案、桩段档案、导出区）首屏可见、顶部对齐；留白有呼吸；无整页横滚。 | 反例：KPI 折行；右栏掉到图表下；首屏看不到图表/图例；元素重叠或裁切。 | `test_desktop_layout_single_screen`；`evidence/desktop-trail.png` |
| V2 | ○ 人工 | 五视图是否一眼可区分，标签与标记不重叠？ | trail 盘山线+圆点+关注环；profile 折线+浅填+纵轴刻度；pulse 柱阵+右侧平均雪深；vane 箭头+指北针；ledger 验讫格+右侧安全率/判定；行名/列名/刻度/注记不压标记、不越界；紧凑文字 ≥ 9px。 | 反例：五视图只是换色/换排序；标签压住标记或飞出画布；柱/箭头/格互相遮挡。 | `test_static_layers_content`；五视图 `evidence/desktop-*.png` |
| V3 | ● P0 | 配色是否严格按 `tokens.json` 与语义分工？ | 风险三色 `#2E8B6E/#D99A2B/#D9534F` 只编码风险；橙 `#E07A3F` 仅选中桩段；湖蓝 `#1D5C8C` 用于当前道/行带/关注环/焦点；底 `#F2F6FA`、纸白 `#FFFFFF`、墨 `#12283C`；8 道色仅用于 trail/profile/图例；实际色值 = token；无暗色底。 | 反例：风险色随视图变；橙用于非选中项；湖蓝/橙/风险色互替；token 与页面不一致；暗色或彩色块堆叠。 | `test_design_assets_and_tokens`、`test_csp_no_inline_and_engine_contract` |
| V4 | ○ 人工 | 当前雪道是否在五视图突出且仅一条？ | trail：线 5.2/4.6 + 湖蓝标签 + 关注环/注记；profile：线 2.8/2.2 + 行名湖蓝 + 浅填 0.16/0.18；pulse/vane/ledger：湖蓝行带 0.08 + 行名/分数高亮（ledger 判定按判定色）；切换后高亮迁移；无两道同时「当前」。 | 反例：只有按钮高亮；多道同时高亮；色带/环停在旧道；当前道与档案不一致。 | `test_trail_geometry_oracle`、`test_profile_geometry_oracle`、`test_pulse_geometry_oracle`、`test_vane_arrow_geometry_oracle`、`test_ledger_geometry_oracle`；`evidence/desktop-*.png` |
| V5 | ● P0 | 选中桩段后标记/色带/竖线/档案是否统一联动？ | 该段 8 枚 `opacity=1`、橙描边 2.2；其余 88 枚 `opacity=0.30`、白描边 0.8；pulse/vane/ledger 橙列带（0.08、rx=6）；profile 橙竖虚线；trail 只有关注环/注记；`aria-pressed`、`seg-chip`、`clear-seg`、`live-status` 同步；取消后恢复默认。 | 反例：其它标记仍 >0.30；描边颜色/宽度不符；列带或竖线出现在错误视图；取消后残留橙边。 | `test_seg_selection_and_clear`、`test_profile_geometry_oracle`、`test_pulse_geometry_oracle`、`test_vane_arrow_geometry_oracle`、`test_ledger_geometry_oracle`；`evidence/desktop-selected.png` |
| V6 | ● P0 | 视图/换道是否同一批 96 枚标记连续变形而非淡入淡出？ | 96 个 `path[data-testid="mark"]` 同一批 DOM；中帧 = 起点+(终点−起点)×easeOutCubic；600/420ms；箭头插值 len/rot；静态层交叉淡化；收束 = 目标几何。 | 反例：切换瞬间 DOM 重建/标记数变化；整层淡入淡出；中帧跳变；箭头只改透明度。 | `test_transition_timing_easing_and_midframe`、`test_interrupt_and_rapid_switch_no_residual` |
| V7 | ● P0 | 静态层/色带/环/竖线显隐与移动是否正确，打断与收束是否干净？ | 旧 static 1→0、新 0→1；`row-band` 仅三视图；`seg-band` 仅三视图且选中；`seg-rule` 仅 profile 且选中；`focus-ring`/`note` 仅 trail；位置连续移动；填充/描边过渡开始即切目标语义色；打断从当前帧继续、连点最终 = 最后目标；空闲 1s 无 rAF。 | 反例：旧静态层残留；色带瞬移/错视图；再切跳回起点；空闲仍漂移或 rAF 在跑。 | `test_transition_timing_easing_and_midframe`、`test_interrupt_and_rapid_switch_no_residual`、`test_trail_transition_and_band_ring_midframe`、`test_stress_rapid_interactions` |
| V8 | ○ 人工 | 390×844 是否单栏、无整页横滚、紧凑图表不拥挤？ | 单栏；KPI 2×3；tab 5 等分一行（高 ≥ 36）；雪道 4×2（高 ≥ 36）；触控目标高 ≥ 36；导出按钮整行；图例换行；紧凑图表 `H=400`、`viewBox` 宽 = 容器宽、文字不裁切；`scrollWidth == 390`；数据表仅卡内横滚。 | 反例：整页横向滚动；tab 挤成两行；雪道 8 行单列；图表/图例/标签越界裁切。 | `test_mobile_layout_and_compact_geometry`；`evidence/mobile-trail-full.png` |
| V9 | ○ 人工 | 标题/数字/正文层级与「雪原晨光」配色气质是否成立？ | 宋体标题（STZhongsong/STSong）、雅黑正文、Bahnschrift 数字；H1 › H2 › KPI 数字 › 面板名 › 正文 › 刻度注记层级可辨；冷调雪白 + 纸白 + 深墨 + 湖蓝 + 风险三色 + 橙选中；留白与密度平衡；不暗色、不堆彩色块、无营销感叹号/「赋能」类词；数字格式统一。 | 反例：暗色霓虹/高饱和渐变/彩色块堆叠；标题与正文风格割裂；感叹号或营销话术；83.30% 与 83.3% 混用。 | `test_design_assets_and_tokens`；`evidence/desktop-*.png`、`evidence/mobile-*.png` |

## 二、功能与交互（F1–F12）

| # | 级别 | 判定问题 | 达标条件（是） | 反例（否） | 测试 / 证据 |
| --- | --- | --- | --- | --- | --- |
| F1 | ● P0 | 5 个 tab 切换后图表与文案是否全同步？ | tab 顺序 `trail,profile,pulse,vane,ledger`；`data-view`、`chart-title`、`view-eyebrow`=`视图 N / 5`、`view-subtitle`/`view-hint`、`insight`、`live-status`、`#chart-desc`、`aria-selected`/roving tabindex、当前 static 层 1/其余 0 同步；600ms。 | 反例：点击无反应；标题/提示不换；旧静态层仍显示；`aria-selected` 不更新。 | `test_static_layers_content`、`test_insight_all_views_and_trails` |
| F2 | ● P0 | 换雪道后读数与图形是否更新并保留已选桩段？ | `data-trail`、`chart-title`、`insight`、`trail-detail` 12 行、`seg-detail`（未选→新道关注段；已选→保留该段八道统计）、`focus-ring`/`note`、`row-band`、行名/分数高亮（ledger 判定按判定色）、`live-status`/`#chart-desc`、hash 同步；已选段保留；420ms。 | 反例：档案仍旧道；高亮/环不移动；换道清空已选段；hash 不更新；`seg-chip` 仍旧道名。 | `test_trail_switch_and_tie_rank`、`test_insight_all_views_and_trails`、`test_trail_geometry_oracle` |
| F3 | ● P0 | 点图例/清除桩段是否按契约联动？ | 12 枚 `legend-item`（`S1 0–100 m`）`aria-pressed`；点选/再点取消（260ms）；8 枚橙描边、88 枚 0.30、三视图列带、profile 竖线、`seg-detail` 切该段、`seg-chip`=`已选桩段 · 第 k 段`、`clear-seg` 可见、`live-status` 追加 ` · 已选桩段：S4 · 300–400 m`；`clear-seg`/`Esc` 取消并隐藏提示；点 `col-label` 无变化。 | 反例：只改图例不改图；取消后残留橙边；`seg-detail` 仍显示关注段；点列标签误选；`Esc` 不清。 | `test_seg_selection_and_clear`、`test_marker_click_sets_trail_and_seg_toggle`、`test_click_timings_260_and_280` |
| F4 | ● P0 | 点标记是否按「切道+选段 / 再点取消 / 换道保留段」工作？ | 点标记 = 切道+选段（280ms）；该段已选且道不同 → 换道保留段；同标记已选 → 取消、保留道；点另一段 → 切道并选新段；`data-selected`/`data-seg-selected`、档案、色带/竖线/环、hash 同步。 | 反例：只改段不切道；再点同标记把道重置；点另一道同段把段清空；时长非 280ms。 | `test_marker_click_sets_trail_and_seg_toggle` |
| F5 | ● P0 | 悬停 tooltip 是否逐字、定位合理、隐藏正确？ | 四行逐字 = `brief §4.2`（逐条海拔整数；坡度/风速/能见度 1 位小数；风向带「风」）；`role="tooltip"`；出现在标记旁且完整在视口内（四周 ≥ 8px）；移出/`Esc`/切状态/点击后隐藏；非标记不触发。 | 反例：缺行/数字错/标点不符（`（北风）` 写成 `(北风)`）；贴边裁切；移出仍显示；`Esc` 后仍显示。 | `test_tooltip_exact_hover_and_esc` |
| F6 | ● P0 | 播放/速度/回绕/暂停/重置/减少动态是否合节拍？ | `▶ 巡完全程`↔`⏸ 暂停`、`aria-pressed`、`data-playing` 同步；1× 1400ms、2× 700ms、0.5× 2800ms/道；`t8→t1` 回绕；暂停即停；手动换道/切视图/点标记/选桩段/改速度重置节拍；减少动态 1200ms/道、速度无效、无过渡。 | 反例：速度无效；到 t8 停住；暂停后仍推进；手动操作后旧计时器拉走；减少动态仍补间。 | `test_playback_speed_loop_reset_pause`、`test_reduced_motion_instant_and_play` |
| F7 | ● P0 | 键盘与焦点可见是否完整？ | tab `←/→/Home/End` 回绕、roving tabindex、焦点随选中；雪道 radio 同（含 `↑/↓`）；图表区 `1–5`、`←/→`、`Home/End`、`Space`/`P`、`Esc`；焦点在 `button/select/input/a` 时数字/空格不抢；`:focus-visible` 2px `#1D5C8C`；首个 Tab 为跳过链接到 `main#main`。 | 反例：方向键不移动焦点；tabindex 不变；图表区数字无反应；按钮上按 `2` 误切视图；无焦点样式。 | `test_keyboard_tabs_and_trails`、`test_keyboard_chart_shortcuts`、`test_accessibility_contract` |
| F8 | ● P0 | 深链/hashchange/非法回退/历史长度是否正确？ | 加载恢复 `#view&trail[&seg]`；键序规范；非法逐项回退（view→trail、trail→t1、seg→无）并写回；`#seg=s3&trail=t8&view=vane` → `#view=vane&trail=t8&seg=s3`；空 hash → `#view=trail&trail=t1`；外部 `hashchange` 生效并写回；只用 `replaceState`，`history.length` 不变。 | 反例：非法 view 空白/报错；非规范顺序不生效；`pushState` 使历史增长；hashchange 不更新。 | `test_deeplink_initial_partial_and_invalid`、`test_hashchange_applies_and_writes_back`、`test_history_replace_not_push` |
| F9 | ● P0 | 导出 SVG 是否 1200×840 自包含、完整、无禁用元素？ | 五视图均 1200×840；`frost-ridge-trail-survey-2026-<view>-<trail>.svg`；含品牌/标题/副题/视图行/当前行/KPI 摘要/静态层/96 枚 `export-mark`（全可见）/trail 的环与注记/三风险图例/8 道图例/来源/虚构/MIT；仅 `svg/title/desc/g/rect/line/circle/path/text`；无 `<script>/<image>/foreignObject/href/url(/style=/<style>/on*`；可独立渲染；`export-status`/toast 正确。 | 反例：含禁用元素或外链；缺当前道/判定/安全率/已选段；缺静态层或图例；文件名错；状态不更新。 | `test_export_svg_all_views_self_contained` |
| F10 | ● P0 | 导出 CSV 是否逐字节 = oracle、与状态无关？ | `frost-ridge-trail-survey-2026-readings.csv`；BOM+CRLF+全引号；表头 12 列（第 3 列 `里程(m)`）；96 行 `t1→t8` × `s1→s12`；逐字节 = `oracle.csv_text()`；任意状态相同；`export-status`/toast 正确。 | 反例：缺 BOM/CRLF/引号；表头写成 `里程`；行序随状态变；海拔写 `1740.0`；与 oracle 不一致。 | `test_export_csv_exact_and_state_independent` |
| F11 | ● P0 | 复制链接成功/失败是否都有明确反馈？ | 复制 = 完整 `location.href`（含规范 hash）；成功 `link-status`=`链接已复制`、toast 同文；剪贴板不可用/被拒 → `复制失败：请手动复制地址栏链接`、toast 同文；toast 约 2.2s 隐藏。 | 反例：复制无 hash 地址；失败静默；toast 常驻；状态区不更新。 | `test_copy_link_success_and_failure` |
| F12 | ● P0 | 数据表是否默认折叠、展开后 96×12 逐格 = oracle？ | 默认 `hidden`；`table-toggle` 文本/`aria-expanded`/`aria-controls` 同步；展开后 96 行 × 12 `td` 与 oracle 一致（表头第 3 列 `里程`）；`caption`=`霜岭雪场 2026 开板前巡检数据表（96 行 × 12 列）`；`th[scope="col"]` × 12；仅卡内横滚；状态切换不改行序；再点收起。 | 反例：行/列数不足；单元格格式错（海拔 `.0`、风险值错）；`aria-expanded` 不同步；展开导致整页横滚。 | `test_table_toggle_and_rows` |

## 三、定量结果（Q1–Q10）

| # | 级别 | 判定问题 | 达标条件（是） | 反例（否） | 测试 / 证据 |
| --- | --- | --- | --- | --- | --- |
| Q1 | ● P0 | 风险/需压雪是否按阈值（含端点）逐条正确？ | 高风险 8（t4-s5、t6-s2、t6-s4、t6-s5、t6-s6、t6-s8、t7-s5、t7-s7）、注意 45、安全 43；需压雪 23；边界样本成立：12.0→高、0.8→高、18 cm→高+压雪、29 cm→注意不压雪、30 cm→安全、78→注意+压雪、84→注意+压雪、87→高+压雪、26.6°+29 cm→高、22.3°+32 cm→仅注意。 | 反例：12.0 判注意、0.8 判注意、78 不触发、30 cm 触发注意、29 cm 判压雪；漏掉雪深 24 的 t5-s1 需压雪；硬编码。 | `test_oracle_boundaries_ties_and_thresholds` |
| Q2 | ● P0 | 综合判定与难度是否按规则、边界正确？ | 可开放 t1/t3；整改 t2/t5/t8；暂缓 t4/t6/t7；难度：t5 初级（11.9°）、t1/t3 中级（17.7°/17.2°）、t2/t7 高级（21.8°/23.3°）、t4/t6/t8 专家（24.2°/27.5°/24.2°）；`row-verdict` 色 `#2E8B6E/#B7791F/#C0392B`；`trail-tag`=`<难度> · <朝向>坡`。 | 反例：t2 判可开放（注意 6>4）；t5 判暂缓；t4 归高级；判定色错；`trail-tag` 写成「北坡 · 中级」。 | `test_oracle_boundaries_ties_and_thresholds`、`test_ledger_geometry_oracle`、`test_kpis_and_default_story` |
| Q3 | ● P0 | 安全率/排名是否并列同名次、后续跳号且档案一致？ | t1/t3 83.3% 第 1；t2 50.0% 第 3；t4 41.7% 第 4；t5/t6/t7/t8 25.0% 第 5；`trail-chip`=`当前雪道 · 安全率第 N`、`rank`=`第 N / 8`、ledger `row-score`=`xx.x%` 一致。 | 反例：t2 第 2；t5 第 5、t6 第 6；t1 第 1、t3 第 2；chip 与 rank 行不一致。 | `test_trail_switch_and_tie_rank`、`test_oracle_boundaries_ties_and_thresholds` |
| Q4 | ● P0 | 六 KPI 值与副行是否与 oracle 逐字一致？ | `2 / 8`｜`整改 3 · 暂缓 3`；`8 / 96`｜`占比 8.3% · 涉及 3 条雪道`；`43 / 96`｜`占比 44.8%`；`23 / 96`｜`占比 24.0%`；`36.5 cm`｜`最浅 鹰嘴崖 S2 · 18 cm`；`13.6 m/s`｜`鹰嘴崖 S4 · 西南风`（对应 `kpi-<key>`/`-sub`）。 | 反例：计数错（9/96、44/96、24/96）；漏「涉及 3 条雪道」；最浅写成 S4；段号/风向错。 | `test_kpis_and_default_story` |
| Q5 | ● P0 | 八道关注段与 focus-note 是否按「最高风险、并列取序小」且逐字一致？ | t1 s4、t2 s3、t3 s3、t4 s5、t5 s1、t6 s2、t7 s5、t8 s2；trail 的 `focus-ring` 圆心 = 该段标记、`r=标记 r+9/6`、`focus-note` 按 §4.2；非 trail 不可见；未选时 `seg-detail` 显示该关注段。 | 反例：t1 取 s8、t7 取 s3；注记数字错；非 trail 仍显示；未选时不显示关注段。 | `test_insight_all_views_and_trails`、`test_trail_geometry_oracle` |
| Q6 | ● P0 | 40 条看点、档案与状态文案是否逐字一致？ | 40 条 `insight` = oracle；`live-status`（含/不含 ` · 已选桩段：S4 · 300–400 m`）；`#chart-desc`=`视图：…；…。…`；`trail-detail` 12 行与 `seg-detail` 8 行的 key/标签/值（§4.2）；`seg-chip` 两种；`trail-chip`；全角标点、空格、`（北风）` 逐字一致。 | 反例：看点漏关键数字或模板不符；`live-status` 缺「当前：」或未选却写已选；`chart-desc` 不同步；档案值错。 | `test_insight_all_views_and_trails`、`test_kpis_and_default_story`、`test_tooltip_exact_hover_and_esc` |
| Q7 | ● P0 | 五视图几何/色带/环/竖线/静态层是否与 oracle 一致？ | `x/y/w/h/r/cx/cy/opacity/rot/len`、`fill/stroke/stroke-width`、frame、`row-band/seg-band/seg-rule/focus-ring/focus-note`、静态层文本/颜色、`statics` 透明度 = oracle/§4.3（容差以测试为准）；紧凑按 `W<700`；例：t6-s4 trail r=8.4 桌面/5.6 紧凑；t6-s4 vane 箭长 29.4（紧凑 14.74）、方向 60°；ledger 格 20×20。 | 反例：半径/柱高/箭头方向或长度/格位偏差；紧凑仍用桌面常量；`seg-band` 位置错；t6-s4 箭头按 240° 画反；列名写成 `0–100 m`。 | `test_trail_geometry_oracle`、`test_profile_geometry_oracle`、`test_pulse_geometry_oracle`、`test_vane_arrow_geometry_oracle`、`test_ledger_geometry_oracle`、`test_mobile_layout_and_compact_geometry` |
| Q8 | ● P0 | 12 个桩段均值、最陡/最浅与并列取序是否正确？ | s1 均海拔 1778.9 m、均坡 14.1°、均雪 37.8 cm、均风 5.2 m/s；s2 最浅 鹰嘴崖 18 cm；s4 均海拔 1683.5 m、均坡 20.5°、均雪 38.6 cm、均风 8.2 m/s、最陡 鹰嘴崖 27.5°、最浅 雪狐径 30 cm；s12 最陡 极光道 20.8°；并列取 t 序小者；`seg-detail` 随选中段/关注段更新。 | 反例：用 96 条全局均值；并列取 t8；s4 均海拔算错；`seg-detail` 不更新。 | `test_oracle_boundaries_ties_and_thresholds`、`test_insight_all_views_and_trails` |
| Q9 | ● P0 | CSV 与数据表逐格是否 = oracle（含格式差异）？ | 12 列 × 96 行；`海拔` 逐条整数、`坡度/风速/能见度` 1 位小数、`风向` 整数、`风险等级`=`安全/注意/高风险`、`需压雪`=`是/否`；行序 `t1→t8` × `s1→s12`；CSV 逐字节 = `oracle.csv_text()`；表与 CSV 仅第 3 列头不同（`里程` vs `里程(m)`）；与状态无关。 | 反例：海拔写 `1740.0`；风险写「高/中/低」；行序按安全率；表/CSV 表头混用；缺行串行。 | `test_export_csv_exact_and_state_independent`、`test_table_toggle_and_rows` |
| Q10 | ● P0 | SVG 海报是否含完整当前状态、全局摘要、96 标记与图例？ | 1200×840；`<title>`=`霜岭雪道巡检志 · <视图名> · <道名>`；品牌/副题/`视图 N / 5 · 视图名`；`line1`=`当前：<道名> · <判定> · 安全率 <xx.x>%[ · 已选桩段：<S4>]`；`line2`=KPI 摘要；96 枚 `export-mark` 全可见且与当前一致；trail 含 `focus-ring`/`note`；三风险图例、8 道图例（`名称 难度 安全率`）、来源/MIT 行；`<desc>` 含虚构声明。 | 反例：缺已选段或 KPI 摘要；trail 缺关注环；图例缺道/安全率；标记不足 96；当前道/判定与页面不一致。 | `test_export_svg_all_views_self_contained` |

## 四、来源合规、交付与去重（S1–S5、D1–D4）

| # | 级别 | 判定问题 | 达标条件（是） | 反例（否） | 测试 / 证据 |
| --- | --- | --- | --- | --- | --- |
| S1 | ● P0 | 四部分是否齐全、同一目录/仓库、参考成品可运行？ | `brief.md`、`input/`、`reference/`（index.html/styles.css/data.js/engine.js/app.js，`file://` 可运行）、`rubric.md`；另有 README/SOURCES/LICENSE/identify.py/tests/evidence。 | 反例：缺任一整块；四部分散落；参考成品缺源码或打不开。 | `test_four_parts_present`、`test_readme_commands_and_limits`、`test_offline_boot_no_network` |
| S2 | ● P0 | 数据/品牌/人名/文案是否全部虚构、无真实数据与第三方内容？ | 8 道/12 段/96 读数/品牌/巡检员/机构均虚构；`generate.py` 固定常量表可重建；无真实雪场/测量/人名/隐私/凭证；无第三方库/外链字体/图片/CDN。 | 反例：混入真实雪场或真实统计/人名；引用 CDN/ECharts；数据含来源不明内容。 | `test_sources_license_and_compliance`、`test_data_integrity`、`test_generator_reproducible_and_raw_only` |
| S3 | ● P0 | 是否有 MIT LICENSE 与 SOURCES 逐句授权映射？ | `LICENSE` 为 MIT 标准正文；`SOURCES.md` 映射 `use/copy/modify/merge/publish/distribute/sublicense/sell` → 训练/评测/改写加工可用；保留版权与许可声明；`AS IS` 免责；无额外限制。 | 反例：无 LICENSE；只允许学习不允许训练；SOURCES 未提改写；附加非 MIT 限制。 | `test_sources_license_and_compliance` |
| S4 | ● P0 | 数据、口径、设计稿是否可独立复现且派生值不落盘？ | `generate.py --check` 通过（6 文件逐字节）；`input/data/*` 与 `data.js` 只含原始值；`oracle.py` 只读 `input/data/` 独立复算，页面/CSV 与之一致；`make_design.py --check` 通过；`oracle.py` 可复跑。 | 反例：派生值预存；oracle 引用 `reference/`；设计稿与成品不符；`--check` 失败。 | `test_generator_reproducible_and_raw_only`、`test_oracle_boundaries_ties_and_thresholds`、`test_design_assets_and_tokens` |
| S5 | ● P0 | 证据包是否齐备、实跑可核、README 写明运行/复跑/限制？ | `evidence/tests.txt`、`oracle.txt`、`summary.md`、`fresh-clone.txt`、`repro.txt`、`rewrite-demo.txt`、五视图桌面 + 选中态 + 手机整页、导出 SVG/CSV + 独立渲染、`cross-check.txt`、`identify.txt`、`MANIFEST.sha256`（`--check` 一致）；README 含运行/复跑/限制；证据与磁盘一致。 | 反例：只贴截图不贴实跑输出；缺导出样例；MANIFEST 不一致；README 未写限制；passed 数无 tests.txt 支撑。 | `test_evidence_bundle_and_manifest`、`test_readme_commands_and_limits` |
| D1 | ● P0 | 与同批题包是否逐字节零相同、指纹不同，口径/范围写清？ | `identify.py` 三列指纹与同批均不同；`cross_check.py` 逐文件 SHA-256（跳过 `.git/__pycache__/.pytest_cache/node_modules/.venv/tmp`）相同 0、视图 id 交集无、主题词命中无；实跑 55 个同批包（见 `evidence/cross-check.txt`）；归档 `evidence/cross-check.txt`、`identify.txt`；README §六 写口径与范围；SOURCES §7 差异对照。 | 反例：相同文件 ≥ 1；brief/data 指纹相同；`cross-check.txt` 缺失或与结论不符；口径未声明。 | `test_identify_and_cross_package_dedup`、`evidence/cross-check.txt`、`identify.py` |
| D2 | ● P0 | 视图 id、主题词、场景与题型是否与已占用题材无交集？ | 本包视图 `trail/profile/pulse/vane/ledger` 与已占用视图（`map/radar/fall/chord/sheet`、`light/phase/cmd/seeing/log`、`menu/spectrum/recipe/axes/blind`、`network/load/flow/tide/stress`、`kiln/smoke/cycle/heat/grade`、`ring/line/calendar/range/scatter`、`race/trend/share/value/bump`、`wave/curve/spectrum/score/board`）无交集；`cross_check.py` 主题词（霜岭雪道/霜岭雪场/雪道巡检/FROST RIDGE/白桦径/云杉道/松针坡/寒星道/雪狐径/鹰嘴崖/雾凇岭/极光道/雪深柱阵/风矢场/压雪）在同批 brief 中 0 命中（实跑 55 包均无交集/0 命中）；场景「图表切换过渡 · Visual Coding SVG 与动画 · 困难」：96 标记五视图连续变形，非换皮柱状图。 | 反例：视图 id 重合；主题词命中；切换只是换色/换排序；复用既有「8 实体 × 12」同视图组合。 | `test_identify_and_cross_package_dedup`、`evidence/cross-check.txt`、`test_static_layers_content` |
| D3 | ● P0 | 是否守住不做清单与数据/Token 不可变边界？ | 无后端/数据库/账号/登录/多用户/实时数据/爬虫；无第三方库/外链；无暗色/多语言/原生 App；无真实雪场/测量；不改 `input/data/*` 与 `tokens.json`；派生值不落盘；范围外清单在 brief §4.9 与 README。 | 反例：引入后端/登录/CDN；改原始读数或 token 使口径漂移；写回派生值；声称真实雪场数据。 | `test_data_integrity`、`test_generator_reproducible_and_raw_only`、`test_csp_no_inline_and_engine_contract` |
| D4 | ● P0 | 是否只承诺已实跑环境、如实声明未验证范围、不伪造记录？ | 只承诺 Windows 11 + Chromium 151 桌面（实测见 README/evidence）；Linux/macOS/Firefox/WebKit/Safari/真机/读屏器/Docker/云 CI 明确未跑；文档不出现未实跑 passed 数或跨环境记录；README §七/SOURCES 限制与证据一致。 | 反例：声称 Firefox/WebKit/真机/读屏器/Docker 已验证；伪造 passed 数/截图；把未跑写成「通过」；evidence 与 README 矛盾。 | `test_readme_commands_and_limits`、`test_evidence_bundle_and_manifest`、`evidence/tests.txt` |

## 五、验收原文（5 条）↔ rubric 条目 ↔ 测试/证据

| # | 验收原文 | 本包落点 | rubric 条目 | 测试 / 证据 |
| --- | --- | --- | --- | --- |
| 1 | 一道完整的「B1 Visual Coding SVG 与动画 · 图表切换过渡 · 困难」题：原始需求、输入素材、参考成品、rubric 四部分齐全，放一个目录/仓库。 | `brief.md`、`input/`、`reference/`、`rubric.md`；README 导览 | S1、D2 | `test_four_parts_present`、`test_readme_commands_and_limits`、`test_evidence_bundle_and_manifest` |
| 2 | 参考成品能在干净环境启动运行，与原始需求逐条对应，达可交付水准。 | 离线单页 + 96 标记五视图变形 + 40 看点 + 深链/导出/手机/无障碍；`file://` 零请求零报错 | V1–V9、F1–F12、Q6–Q10、S4、D3 | `test_offline_boot_no_network`、`test_kpis_and_default_story`、五视图几何、`test_transition_timing_easing_and_midframe`、`test_export_svg_all_views_self_contained`、`test_mobile_layout_and_compact_geometry` |
| 3 | rubric 对视觉、功能、定量结果各有可判定的「是 / 否」达标条件，并有反例与验收原文对照。 | 本文件 40 条 + 每条反例 + 边界锚点 + 自检反例 + 验收原文对照 | V1–V9、F1–F12、Q1–Q10、S1–S5、D1–D4 | `test_rubric_yes_no_items_and_mapping`、`test_oracle_boundaries_ties_and_thresholds` |
| 4 | 附素材来源与授权说明（覆盖训练并允许改写）。 | `SOURCES.md`、`LICENSE`（MIT）；全部虚构原创；无外链/第三方库 | S2、S3、D1 | `test_sources_license_and_compliance`、`test_design_assets_and_tokens`、`test_generator_reproducible_and_raw_only` |
| 5 | 属「图表切换过渡 · Visual Coding SVG 与动画 · 困难」场景与题型，不与其他单重复。 | 同一批 96 枚标记五视图连续变形；视图 id 与主题词独立 | D1、D2、V6、F6 | `test_identify_and_cross_package_dedup`、`test_interrupt_and_rapid_switch_no_residual`、`test_playback_speed_loop_reset_pause`、`evidence/cross-check.txt` |

## 六、定量边界锚点表（人工复核 / 自动断言共用）

| 锚点 | 原值 | 期望 |
| --- | --- | --- |
| t4-s5 | 风 12.0 m/s，硬度 82 | 高风险（含端点）+ 需压雪 |
| t7-s3 | 风 11.9 m/s，硬度 80 | 注意 + 需压雪 |
| t7-s7 | 能见度 0.8 km，硬度 68 | 高风险（≤0.8），不压雪 |
| t7-s10 | 能见度 0.9 km | 注意（≤1.2），不压雪 |
| t6-s2 | 雪深 18 cm（最浅） | 高风险 + 需压雪 |
| t5-s8 | 雪深 29 cm | 注意，不压雪 |
| t5-s4 | 雪深 30 cm | 安全 |
| t6-s6 | 硬度 87 | 高风险 + 需压雪 |
| t2-s11 | 硬度 84 | 注意 + 需压雪 |
| t2-s8 | 硬度 78 | 注意 + 需压雪（含端点） |
| t6-s5 | 坡度 26.6° 且雪深 29 cm | 高风险 |
| t7-s4 | 坡度 22.3° 且雪深 32 cm | 仅注意 |
| t1-s4 / t1-s3 | 风向 22° / 23° | 北风 / 东北风 |
| t2-s3 / t2-s4 | 风向 67° / 68° | 东北风 / 东风 |
| t8-s2 / t8-s1 | 风向 337° / 338° | 西北风 / 北风 |
| 安全率并列 | t1=t3=83.3% | 并列第 1；t2 50.0% 第 3；t4 41.7% 第 4；t5–t8 25.0% 并列第 5 |
| 全局 | — | 高风险 8/96（8.3%）、注意 45、安全 43/96（44.8%）、需压雪 23/96（24.0%）、均雪 36.5 cm、可开放 2/8（t1/t3）、整改 3（t2/t5/t8）、暂缓 3（t4/t6/t7） |
| 极值 | — | 最浅 鹰嘴崖 S2 18 cm；最大风速 13.6 m/s（鹰嘴崖 S4 · 西南风）；最陡 27.5°（鹰嘴崖 S4）；最深 50 cm（松针坡 S3） |

## 七、rubric 自检反例（注入式抽检；注入后对应条目必须判「否」）

| # | 注入的错误 | 应判「否」的条目 | 判定依据 |
| --- | --- | --- | --- |
| 1 | 六 KPI 中高风险写 `9 / 96` 或安全写 `42 / 96` | Q1、Q4 | `test_kpis_and_default_story`、`test_oracle_boundaries_ties_and_thresholds` |
| 2 | 风速 12.0 判注意，或能见度 0.8 判注意 | Q1、V4 | `test_oracle_boundaries_ties_and_thresholds`、几何/标签断言 |
| 3 | 排名未跳号（t2 写第 2；t5/t6 写 5/6） | Q3 | `test_trail_switch_and_tie_rank`、`test_insight_all_views_and_trails` |
| 4 | t1 关注段取 S8，或注记数字与 oracle 不符 | Q5、Q6 | `test_insight_all_views_and_trails`、`test_trail_geometry_oracle` |
| 5 | 切视图 601ms 才收束或 520ms 已收束；中帧比例 ≠ 缓动输出 | V6 | `test_transition_timing_easing_and_midframe` |
| 6 | 过渡中再切跳回起点；连点停在中间态；空闲仍 rAF | V7、F1 | `test_interrupt_and_rapid_switch_no_residual`、`test_stress_rapid_interactions` |
| 7 | 选中后其它标记仍 0.5；`seg-band` 出现在 trail；取消后残留橙边 | V5、F3 | `test_seg_selection_and_clear`、三视图几何用例 |
| 8 | 手机 390 整页 `scrollWidth=391`，或 tab 折两行 | V8、F12 | `test_mobile_layout_and_compact_geometry`、`test_resize_preserves_state_and_geometry` |
| 9 | 导出 SVG 含 `<image>`/`<script>`/`href`；export-mark 仅 95 枚；trail 缺关注环 | F9、Q10 | `test_export_svg_all_views_self_contained` |
| 10 | CSV 少 BOM、表头写 `里程`、海拔写 `1740.0`；或行序随雪道变化 | F10、Q9 | `test_export_csv_exact_and_state_independent`、`test_table_toggle_and_rows` |
| 11 | SOURCES 改为「仅限学习」；删 LICENSE；或 SOURCES 不覆盖改写 | S3、S2 | `test_sources_license_and_compliance` |
| 12 | 与同批某包出现 1 个逐字节相同文件；或视图 id 与同批重合 | D1、D2 | `test_identify_and_cross_package_dedup`、`evidence/cross-check.txt` |
| 13 | README/SOURCES 声称 Firefox/WebKit/真机/读屏器已通过；或写入无 tests.txt 支撑的 passed 数 | D4、S5 | `test_readme_commands_and_limits`、`test_evidence_bundle_and_manifest` |
| 14 | 视图切换销毁重建 96 枚标记；或两两视图切换终点 ≠ oracle | V6、Q7 | `test_transition_timing_easing_and_midframe`、`test_all_view_pairs_end_states` |

## 八、P0 达标线与复跑

- **P0（35 条，●）**：V3、V5–V7、F1–F12、Q1–Q10、S1–S5、D1–D4 必须全「是」。
- **非 P0（5 条，○）**：V1、V2、V4、V8、V9 人工复核（对照 `evidence/` 截图与 §六），判「否」须写具体理由。
- **总判定**：P0 全「是」且 40 条中「是」≥ 38 → 通过；否则不通过。
- **复跑**（包根；实跑结果以 `evidence/tests.txt` 与 README §五 为准，本文件不预填通过数）：

```sh
python input/generate.py --check
python tests/oracle.py
python -m pytest -q
python tests/manifest.py --check
python identify.py
python tests/cross_check.py --out evidence/cross-check.txt ../clawhunt-*
```

## 九、人工条目复判示例（V9 / F12 / Q10 各 3 条；列出判定所需截图或字段）

> 目的：让第三方不依赖本机跑测也能复核人工/定量条目。截图见 `evidence/`，字段名与期望值见下表；每条都给出「看哪里 → 判什么」。

| 复判示例 | 条目 | 看哪里（截图 / 字段） | 判「是」的期望 |
| --- | --- | --- | --- |
| 示例 1 | V9 标题/数字层级 | `evidence/desktop-trail.png` 顶部：`h1` 宋体 40px、KPI 数字 Bahnschrift 21px、面板名宋体 20px；`tokens.json` 的 `type` | H1 › H2 › KPI 数字 › 面板名 › 正文 › 刻度层级可辨；无感叹号与营销词；`83.3%`/`40.3 cm` 均为 1 位小数 |
| 示例 2 | V9 配色与「雪原晨光」 | `evidence/desktop-selected.png`：底 `#F2F6FA`、卡 `#FFFFFF`、墨 `#12283C`、湖蓝 `#1D5C8C`（当前道/行带/关注环）、橙 `#E07A3F`（已选 S5 描边/列带）；`tokens.json` | 页面/导出实际色值与 token 逐值一致；风险三色只编码风险；无暗色/高饱和色块堆叠 |
| 示例 3 | V9 留白与不压字 | `evidence/desktop-vane.png`：行名/行分/列名/注记/罗盘；`evidence/mobile-trail-full.png` 紧凑态 | 行名不压箭头、注记不压标记、列名不裁切；紧凑态文字 ≥ 9px 可读；无整页横滚 |
| 示例 4 | F12 数据表展开 | 点击 `table-toggle` 后 `evidence/` 无对应静态截图时用 `evidence/oracle.txt`（96 条读数）+ `evidence/export-readings.csv`；页面 `table` 的 `caption`、`thead th[scope=col]` × 12、`tbody tr[data-key]` × 96 | 行序 `t1→t8` × `s1→s12`；每行 12 格与 `oracle.csv_text()` 同值（仅第 3 列头 `里程` vs `里程(m)` 不同）；`aria-expanded` 同步；展开不引起整页横滚 |
| 示例 5 | F12 表格语义 | `reference/index.html` 的 `data-table-wrap[hidden]`；`tests/conftest.py` 的 `table()` 读取项 | 默认 `hidden=true`；`caption` 含「96 行 × 12 列」；12 个 `th` 均 `scope="col"`；收起后 `hidden=true` 且按钮文案复原 |
| 示例 6 | F12 手机端表内横滚 | `evidence/mobile-trail-full.png`（未展开时无横滚）；`test_mobile_layout_and_compact_geometry` 断言 `wrapScrollW > wrapClientW` 且 `wrapRight - wrapX <= 390` | 数据表只在卡片内横向滚动；整页 `scrollWidth == 390`；展开/收起不改变 KPI 与图表状态 |
| 示例 7 | Q10 海报当前状态 | `evidence/export-trail-t6-s5.svg`：`data-trail="t6"`、`data-seg="s5"`、`<title>`、右上 `视图 1 / 5 · 雪道图`、`当前：鹰嘴崖 · 暂缓开放 · 安全率 25.0% · 已选桩段：S5` | 当前道/判定/安全率/已选桩段与页面一致；`<desc>` 含虚构声明；`export-mark` 96 枚 |
| 示例 8 | Q10 海报几何与图例 | 同上 SVG：`export-mark` 的 `data-x/y/w/h/r/cx/cy`；页脚三风险图例 + 8 道图例 | 几何与 `oracle.geometry("trail","t6","s5",1200,600)` 逐项一致；8 道图例为 `名称 难度 安全率`；MIT 与来源行在页脚 |
| 示例 9 | Q10 独立渲染 | `evidence/export-svg-render.png`：仅打开导出 SVG（无原页 CSS/JS）的 1200×840 渲染 | 画面完整（页眉/图表/页脚）、无控制台报错；`<script>/<image>/href/style=` 均不存在；仅 `xmlns` 一个 `http` 串 |
