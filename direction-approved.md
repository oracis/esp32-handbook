# 方向批准 · ESP32 全景手册正式版

## 用户选择（原话）
> 「我A 的骨架 + C 的颜色」

时间：2026-11-27。展示三方向初稿（dir-1 数据表主导 / dir-2 工业克制 / dir-3 开发者文档）后，用户当场选定融合方案。

## 方向定义
- **骨架 = A（dir-1「信息作为材料」）**：细线顶栏 → 一句判断的标题区 → 11 款 SoC 宽表居中作主角 → 路线/决策器双栏 → Agent 与资料池长页。首屏不放 hero 大图；header/footer 退到边缘只用细线；芯片 SVG 是表格右上角的「标本图」。骨架、信息架构、组件层级全部沿用 dir-1。
- **颜色 = C（dir-3「开发者文档」）**：编辑器浅灰 `#F7F8FA` 底、纸白 `#FFFFFF` 面板、深墨 `#131820` 文字、细线 `#E1E6EC`；代码/终端面板深墨 `#131820`＋语法高亮（注释 `#7E8FA3` / 字符串 `#E3B07B` / 关键字 `#8FB8E6` / 数字 `#C9A0DC`）；乐鑫红 `#E7352C` 仅作激活、hot 标签与警告点缀；终端绿 `#2E9E6B` / 琥珀 `#C97A1B` 只用于状态。

## 为什么不照搬单一方向
用户明确把「骨架」与「颜色」分开选：要 A 的数据表主角式信息架构，不要它的 PCB 墨绿＋焊盘金；要 C 的浅灰编辑器理性配色，不要它的左 sticky 目录双栏骨架（骨架仍以宽表为中心）。这是融合，不是换皮——三个维度里骨架取 A、色彩家族取 C、字重回到 dir-1 的骨架所需层级（正文 ≥14px、标签 ≥12px、对比度 ≥4.5:1 不变）。

## 展示过的三版（截图路径）
- dir-1 · `design-demos/dir-1.html` · 全页 `design-demos/dir-1-full.png`
- dir-2 · `design-demos/dir-2.html` · 全页 `design-demos/dir-2-full.png`
- dir-3 · `design-demos/dir-3.html` · 全页 `design-demos/dir-3-full.png`

## 豁免登记
本次会话用户明说跳过「三选一」的单一方案约束，改为指定融合：骨架 A + 颜色 C。其余 gate（brand-spec / polish-log）照常执行。

## 追加决策 · 融合版 v2 区隔修复（2026-11-27 16:22）
用户反馈 v1「不协调、满屏都是文字、区隔不明显」，并给出两条路：用 skill 修复融合版 / 退回单一方案不混用。用户选择**修复融合版**。

诊断：v1 只搬了 C 的色值，没搬 C 的区隔机制；A 骨架原本靠深色底 + 金色强调 + 细线区隔，换浅灰后金色被降级成深墨，导致整页只剩「深墨字 + 浅灰底 + 细线」，层级塌陷。按评审标准属「哲学一致性失败」。

修复（保留 A 骨架 + C 配色，仅补区隔机制）：
- 标题区 → C 的白纸卡 + 点阵底纹（内容仍是 A 的一句判断 + 数字条）
- 每个节 → 白纸卡承载，形成「浅灰底 → 白纸卡 → 深墨面板」三级分层
- 红色节号锚点 01–13（CSS counter 自动生成，不侵入内容）
- 表头浅灰底、节间留白节奏

v1 备份为 `index-fusion-v1.html`；v2 为正式交付 `index-fusion.html`。

## 追加决策 · 字号体系（2026-11-27 16:43）
用户反馈「内容文字偏小，方案3的字体和大小搬过来了吗」——核对确认当初只搬了 C 的色值，字号沿用 dir-1 骨架（正文 15px、大量 12–14px）。用户选择「整体采用方案3字号」。
- 字号层改用 dir-3 体系：正文 16px/1.75、段落与列表 15.5px/1.8、次要 13.5px、h2 固定 27px、标题区 lede 16px、judge 16–18px。
- 骨架与配色不动；mono 代码面板/表格数字保持原有小字（dir-3 也是 12.5px）；标签仍守 12px 底线。
- v2 备份为 `index-fusion-v2.html`；当前 `index-fusion.html` 为最终版。

## 追加决策 · 内容对齐线上（2026-11-29）
用户反馈「index-fusion.html 和线上最新的页面内容不一致，请对着线上页面更新」。核对：线上 `https://esp32.ydtgo.top/` 与本地 `index.html` 字节完全一致（md5 `d00eeda…`），即线上 = 旧版式页；融合版是 11-27 基于更早内容快照重排的，缺了 11-26 之后加的一批内容。
做法：**只同步内容，不动版式**（骨架 A + 色彩 C 不变，区块顺序仍是融合版自己的信息架构），落地脚本 `tools/sync_fusion_from_live.py`（幂等，可重复跑；`--check` 只体检不写盘）。

补齐清单：
- AI 区：第三条路线 Needle 2（三路线对比表 + 置信度代码 + 期望校准 3 条 + 资料链接）、「这六个坑是 AI 硬件专有的」6 条、最小 BOM 换成线上版（带「→ 都在采购清单里」）
- 资源库：ND2 / CAC / ND3 三条；资源计数 23 → 26（标题区统计、筛选按钮、meta 描述）
- 视频区：10 条各补「适合：… / 去看 →」脚注；专题深挖补导语
- 代码区：补齐 espnow_pair.c / deep_sleep.ino / sensor.yaml / ota_check.c（原只渲染 2 段，现 6 段与线上一致）
- 案例区：补「你的项目 / 从上面挑一个改」收尾卡
- 术语：补 CQ2-bit / engram / confidence gating
- 路线区：补「版本这件事，别抄旧教程」（IDF 5.2 i2c_master / core 3.x ledcAttach）
- 实验区：补「站内支持 9 种语言」，修掉多出的「）」
- 踩坑区：移除与 AI 区重复的 3 条，回到线上 10 条口径（5V 警告仍在，作为红色关键警告）
- 新增「支持这个项目」区块（Star / Discussions / Ko-fi / 微信收款码）与导航入口
- 页脚换成线上结构（回到顶部 / 实验区 / 支持 / 反馈 / GitHub + 判据句 + 版权 + 免责）
- 顺带修三个 bug：CSS 变量 `--paper` 从未定义（白纸卡实际是透明的）、`.pit` 与译文片段里的条目容器类名冲突（拆成 `.pitrow` / `.pit`）、实验区多一个 `</div>`

新增内容全部沿用线上 i18n 键（data-l10n：A8/A9/A10、SP1–SP15、FT1–FT8、L30/L48/L71–L73），9 语言切换下与线上同译文；译文片段里的原站类名（`.ai-h`/`.cost-h`/`.pit-item`/`.cp`/`.bom`）已补对应样式，复制按钮改事件委托以兼容 `.cp`。
验收：`python tools/sync_fusion_from_live.py --check` 输出「正文文案与线上一致」；`python tests/test_site.py` 79 项全绿；逐区块 headless 截图（zh/en/ru/ja）核对版式。

## 追加决策 · 删除「资料来源」区块（2026-11-29）

用户要求删掉末节「资料来源」（13 号区块，10 条外链清单）。该节是融合版独有、线上 `index.html` 里没有的内容，直接整节移除即可，不影响与线上的一致性。删后 `.band` 共 12 节（编号 CSS 计数器自动变 01–12），页脚紧接「支持这个项目」之后；导航本就无入口，无需改锚点。

## 追加决策 · 子站对齐线上并发布（2026-11-29）

用户：「子站也需要和线上站点内容对齐，请处理」。

核对结论：**子站内容本来就一致，不存在缺内容**——线上 `lab.ydtgo.top` 与仓库 `lab/index-v1-dark.html` 字节一致（md5 f5d4c12a…，深色旧版，2026-11-26 部署）；仓库 `lab/index.html` 是配主站浅色的新版，为线上超集：46 课编号/标题/副标题与主站目录逐条一致（0 处不符）、DOM 骨架 id/class/data-* 集合相同（仅多 9 个 span 用于页脚拆段）、可见文案 93 行逐行相同、译文 1173 条 vs 1128 条（多 45 条）另 5 条英文措辞更准、多 3 处功能修复（`PAGE_TITLE` 切语言改 document.title、`localizeCode()` 代码注释本地化、`renderShelf()` 零件架随语言重渲染）。真正「没对齐」的是**浅色新版做好后一直没发布**。

处理（用户选「发布新版上线」）：
- 修 `<meta name="description">`：仍写「十门原创课」，按实际 46 门改写，并覆盖 46 课主题范围。
- `python tools/deploy_oss.py --lab` 发布到 `esp32-lab-hk`：旧版自动备份 `.workbuddy/backups/oss/esp32-lab-hk.20261129-202519.index.html`（2397 KB）；线上回读 md5 `7f1714eb…` 与本地一致（2485979 字节，gzip 传输 867 KB）。
- 验收：`lab/tests/test_lab.py --live https://lab.ydtgo.top/` 29 项全过（含 3 项线上冒烟）；深链 `#/lessons/42` 正确落在「42 录音机：把 I2S 采样打包成 WAV」并高亮左列。
- 主站 `esp32.ydtgo.top` 仍是旧版 `index.html`（融合版 `index-fusion.html` 未发布），两边现在的关系是：子站浅色新版 + 主站旧版，等主站上新后即统一。

## 追加决策 · 主站发布融合版，两站统一浅色新版（2026-11-29）

用户：「发主站吧，两站统一成浅色新版」。

发布链路调整：`tools/deploy_oss.py` 的 main 目标本地文件由 `index.html` 改为 `index-fusion.html`（键仍是桶根 `index.html`）。`index.html` 保留为上一版线上快照，同时被 `tests/test_site.py`（79 项）当夹具用，不再发布——它仍是 14 节旧结构，融合版是 12 节（env/wizard/path 合并为 routes），直接替换会让整套结构测试失效。
发布前修一处断链：融合版页脚「实验区」原为相对链接 `lab/`（OSS 桶根只有 index.html，必然 404），改绝对地址 `https://lab.ydtgo.top/`。

发布与验收：
- `python tools/deploy_oss.py --main`：旧版备份 `.workbuddy/backups/oss/esp32-handbook-hk.20261129-203311.index.html`（1170 KB）；回读 md5 `db4f29c6…` = 本地，1730475 字节（gzip 传输 674 KB）。
- 线上冒烟：title 正确；9 个带 id 区块（chips/routes/lab-stage/ai/video/buy/res/pit/support）齐全；「46 个实验 / 26 条资源 / 支持这个项目 / Needle 三路线 / AI 六坑 / 版本提醒 / 9 语言说明 / 页脚判据句」全部命中；无相对链接残留；`#support` 有目标。
- 逐语言自检 `?langtest`：9 语言 title 与 h1 全对（en「One Chip, From Flashing LEDs to Mass-Produced HMIs」、zh-TW/ja/ko/es/pt/fr/ru 均本地化）。
- 链接：页脚实验区 → lab.ydtgo.top 200；主站 `#support` 200（子站页脚仍指向它）。
- 旧锚点 `#env/#wizard/#path` 已随三节合并消失，仓库内除 OSS 备份外无引用。
- `tests/test_site.py` 79 项仍全绿（针对未发布的 index.html 夹具）。

## 追加决策 · 旧版归档、融合版接管 index.html、测试迁到新结构（2026-11-29）

用户：「把 index.html 改名归档，测试套件也改到新版结构」。

文件：
- `index.html`（14 节旧版）→ `archive/index-v1-2026-11.html`，只留档，不再发布、不再被测试引用。
- `index-fusion.html` → `index.html`：仓库首页 = 线上发布源 = 测试对象，三者同一份文件。
- `tools/sync_fusion_from_live.py` → `archive/tools/`（融合版上线后该一次性同步脚本退役）。
- `tools/deploy_oss.py` main 目标改回 `index.html`。

测试改造（79 → 78 项；加 `--live` 共 82 项）：
- 区块：`EXPECT_SECTIONS` = 融合版 9 个带 id 的区块（chips/routes/lab-stage/ai/video/buy/res/pit/support），另断言 section 总数 12（含 cases/code/gloss 三个无 id 的 band）；匹配不再依赖属性顺序。
- 锚点：目标 id 直接取自页面（`#wizard`/`#path`/`#lab` 等是区块内小节 id）。
- 词表：`b` 未引用键 130、`t` 死键 59 改为基线棘轮（词表与归档旧版共用，删掉会丢复用价值）；真正的译文一致性交给运行时「切英文后零中文残留」。
- 采购分组 `.buy-g` → `.bg-group`；复制按钮改「每个 codebox 恰好一个 .cp/.copy」（两种类名并存，JS 事件委托统一处理）。
- 决策器 `var DB` → `var recs`，断言改为实际推荐（S3 N16R8 / 走量提示 / H2 蓝牙说明 / P4 协处理器）——旧版「H2+需要蓝牙改推 C6」的规则在融合版里没有。
- 实验区 `#labs` → `#lab-stage`；LBWHOLE 整块译文已不存在，改按 46 条课程标题逐条核对 9 语言词条（纯 ASCII 标签如「I²C · SSD1306」不要求译文）。
- 脚本块 4 → 3；`.rv` 只剩 4 个遗留类且无隐藏样式（融合版没有滚动显现），删掉显现用例，改为「遗留 .rv 不得带 opacity:0」。
- harness：英文残留实测替代旧 TreeWalker 覆盖率；视频第 10 张兜底卡 `data-k="all"` 恒显示计入预期；决策器步骤挪到英文检测之后，避免它写进 `#wzOut` 的中文污染统计。

顺手修的真问题：
1. 390px 下视频卡 6px 横向溢出：grid 子项 `min-width:auto` 被 `.vid-f` 的 nowrap 文本撑破 → `.vid>div{min-width:0}`。
2. 4 条缺译文案补齐 9 语言：导航「支持」、「版本这件事，别抄旧教程。」、「每课都可点开直达实验室」、「全部 26」。
3. 11 个导航标签重译（只改值不改键）：「实验台」原译 Development Board（错译）、「踩坑」→ Montez sur le piège、ru「Восьминедельный маршрут」，1440px 下 ja/fr/ru/es/pt 顶栏超出容器、要横向滚动才看得到「支持」。改后 9 语言在 1280/1440 实测 579–784px，全部一屏放全。

已知遗留（未在本次处理）：
- 决策器结果面板（`#wzOut`）由脚本用中文拼字符串，其它语言下仍是中文（只有点选项后出现）。
- 900–1150px 区间顶栏本就靠横向滚动（设计如此，断点 900 才换行），非本次引入。

## 追加决策 · 决策器面板多语言 + i18n 死词条清理（2026-11-29）

用户：先选「补全决策器多语言（推荐）」，再选「一起清掉」无用词条。

### 一、`#wzOut` 为什么一直是中文

`apply(lang)` 只改两类东西：`[data-l10n]` 块的 `innerHTML`，以及**加载时**用 TreeWalker 收集的那批文本节点。
`renderWz()` 是点选项后重新 `innerHTML` 拼出来的，节点是新的、从没进过 `textNodes`，所以任何语言下都是中文。
同理，复制按钮的 `btn.textContent = '已复制'` 写死在脚本里，切英文后点一次就永久变回「复制」。

### 二、做法：新增 `window.I18N.WZ`（不动原有 t / b）

- 在 `<!-- I18N_MULTI:END -->` 之后注入 `<script id="i18n-wz">`，`window.I18N.WZ = {zh, en, zh-TW, ja, ko, es, pt, fr, ru}`，**9 语言 × 30 条**。
- `renderWz()` 改为查表：`wzLang()` 读 `documentElement.lang`（zh-CN → `zh`，缺则回落 zh），`wz(key, lang)` 逐级回落，`wzEsc()` 转义后拼 HTML。
- `recs` 只留 `chip`（芯片名是产品名，不译），8 组「第一块板 / 为什么」整段搬进 WZ。
- `apply()` 末尾加 `if(window.__wzRender) window.__wzRender();`——切语言时已选结果立即重刷，不用重新点。
- 复制按钮：首次点击记下 `btn.dataset.lbl`（当前语言的原标签），`done()` 用 `wz('copied')`，1.8s 后回写原标签而不是硬编码「复制」；失败文案也走 `wz('copy_fail')`。
- 不塞进 `t`/`b` 的原因：那两本字典被「死键为 0」的测试盯着，WZ 是运行时代码文案，两套用途分开更清楚。

### 三、死词条清理

口径：
- `b`：只装 `data-l10n` 块译文，键必须与页面上的块一一对应。实测 162 个键里只有 32 个被引用，**130 个是归档旧版（14 节结构）的块译文**。
- `t`：键就是页面中文原文。用浏览器实测真实文本节点判定（静态正则会受 `<br>`、实体、空白折叠干扰），得 **60 条**已不在页面上（导航旧标签「开发环境」「学习路线」「产品实例」、旧 WEEK 标题、视频卡副标题、CASE 标题等）。
- 同时从 base 与 7 个 MULTI 语言字典删除（en 那本本来就没有这些键）。

结果：`b` 162 → 32，`t` 330 → 270；文件 **1762003 → 1224619 字节（-525 KB，-30.5%）**，线上页面渲染无任何变化。

### 四、测试

81 项（加 `--live` 共 85 项）：
- 新增 `test_wizard_result_is_localized`：harness 新增 9c 步，中文先选好一组，再依次切 en/ja/ko/es/pt/fr/ru/zh-TW，断言面板里不出现简体中文独有锚点（`第一块板`、`为什么：`；「走量提示」简繁同形不能用作判据），并核对 en/ja/ru/繁中各自的关键词；切回简中要有中文。
- 新增 `test_no_dead_i18n_keys`：harness 用浏览器真实文本节点回报 `dead_t` 与各语言缺译数，两者必须为 0（「站内支持 9 种语言：…」那句按设计不翻译，两处都已排除）。
- 新增 `test_copy_button_label_localized`：英文下复制按钮标签无中文，且源码里不许再有写死的 `已复制`。
- `test_no_orphan_b_keys` / `test_t_keys_appear_in_document`：基线棘轮（130 / 59）改成**卡死为 0**；`test_t_b_dicts_exist` 增加「b 键数 == data-l10n 块数」。
- 删掉 `BASELINE_UNUSED_B` / `BASELINE_DEAD_T` 两个常量。

### 五、发布

`python tools/deploy_oss.py --main`：旧版备份 `esp32-handbook-hk.20261129-211942.index.html`（1691 KB）；回读 md5 `c03a191c6e66` = 本地，1224619 字节。

---

**遗留清单更新：`#wzOut` 中文问题已解决，此项销账。** 900–1150px 顶栏横向滚动属设计行为，保留。

## 追加决策 · 顶栏不再需要横向滚动（2026-11-29）

用户：「顶栏靠横向滚动那条也修一下」。

### 实测（改前）

9 语言 × 12 宽度逐档量 `.nav-links` 的 `scrollWidth / clientWidth` 与末条右边界：

- 断点原来只有 900px：≤900 换双行（正常），**901–1199px 单行放不下**，靠 `overflow-x:auto` 硬撑。
- 单行所需宽度：日语 **864px** ＞ 俄语 784 ＞ 英文 737 ＞ 葡 720 ＞ 西 711 ＞ 简中 706 ＞ 繁中 706 ＞ 法 695 ＞ 韩 676。
- 出问题 31 例：ru 在 900–1150 全中、ja 在 960–1200、en/es/pt 在 960–1040、zh/ko/fr 在 960（含 1000）。

### 改法（两档，不动结构）

1. `@media(max-width:1279px)`：`.nav-links{gap:12px}` + `.nav-links a{font-size:12.5px}`。11 个标签省下 ≈110px，日语从 864 降到 753。
2. `@media(max-width:1180px)`：整体换成双行——把原先写在 `max-width:900px` 块里的 5 条 nav 规则（`flex-wrap`、`logo{flex:1}`、`lang-sw{order:1}`、`.nav-links` 占整行并 `overflow-x:visible`、`section{scroll-margin-top:104px}`）搬到这里，900 块只保留自身的内边距与版面规则。
3. 断点取 1180 的依据：压过间距后最长语种单行需 753px，可用宽度 ≈ 视口 − 350px，1181px 时可用 830px，留 77px 余量；再往下换成双行比硬撑更省事。≥1280 完全维持原样（13.5px / gap 18 / 单行 54px 高）。

锚点偏移随断点自动跟上：`≥1181` 用默认 `66px`，`≤1180` 用 `104px`（双行导航高 88px）。

### 验收

- 探针复测 108 例（9 语言 × 12 宽度，375/560/768/900/1024/1100/1150/1180/1181/1240/1280/1440）：**nav 自身 0 例需要滚动或裁切**；双行模式 navH = 88px，窄屏俄语会自动折成 3 行（最长语种，属预期）。
- 反证：把断点临时改回 900 跑新测试，立刻报 7 例（`en@960`、`ja@960`、`ja@1024`、`es@960`、`pt@960`、`ru@960`、`ru@1024`），确认守卫不是空断言。
- 截图核对：1024 中文/俄文 → 双行、11 条全见；1181 日文 → 单行、`サポート` 完整不压语言按钮。
- 测试 82 项（`--live` 86 项）全绿，新增 `test_nav_fits_without_scrolling`（harness 第 11 步，9 语言 × 5 宽度）。

### 顺带发现（本次未改）

按语言切到 ru/pt/fr 后，**≤900px 存在页面级横向溢出**（ru@375 撑到 482px、@560 撑到 609px、@900 撑到 935px）。定位到 `.notes3` 的三列网格没在 ≤900 收成一列，以及 `.cost .cr` 的金额列在长单词下超界；与顶栏无关，改前改后数值逐位相同，属既有问题。中文下不出现（汉字可任意处换行），所以一直没被发现。
