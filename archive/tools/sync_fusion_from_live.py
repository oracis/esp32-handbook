# -*- coding: utf-8 -*-
"""[已归档] 一次性工具：把线上页面（esp32.ydtgo.top 的 index.html）的新增内容同步进融合版 index-fusion.html。

2026-11-29 融合版已改名为 index.html 并发布上线，本脚本随之退役，仅留档。


用法：
    python tools/sync_fusion_from_live.py                # 同步（默认读 .workbuddy/tmp/live.html）
    python tools/sync_fusion_from_live.py --live X.html  # 指定线上快照
    python tools/sync_fusion_from_live.py --check        # 只体检：报告线上有、融合版还缺的文案

线上快照获取：
    curl --noproxy '*' -o .workbuddy/tmp/live.html https://esp32.ydtgo.top/

设计：融合版是「骨架 A + 颜色 C」的独立版式，区块顺序与类名都和线上不同，所以本脚本
只做**内容同步**——把线上有、融合版缺的文案/条目/代码块/区块搬进来，沿用线上原有的
i18n 键（data-l10n），版式与配色仍是融合版自己的。每步都有幂等判断，重复跑会跳过。
"""
import html
import re
import sys

FUSION = "index.html"  # 融合版已改名为 index.html；本脚本仅留档
LIVE = ".workbuddy/tmp/live.html"

CSS_ADD = """
/* ===== 与线上内容同步时新增的样式（2026-11-29） ===== */
.vid-f{margin-top:auto;padding-top:9px;border-top:1px dashed var(--line-soft);display:flex;justify-content:space-between;align-items:center;gap:10px;font-size:13px;color:var(--ink-3)}
.vid-f .who{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.vid-f .go{font-family:var(--mono);font-size:12.5px;color:var(--red);border:0;flex:none;white-space:nowrap}
.vid-f .go:hover{color:var(--ink)}
/* AI 章节小标题：data-l10n 切语言后替换进来的片段也用这套类名 */
.ai-h{font-size:16px;margin:28px 0 10px;font-weight:700;display:flex;align-items:flex-start;gap:9px}
.ai-h::before{content:"";width:14px;height:2px;background:var(--red);border-radius:2px;flex:none;margin-top:10px}
.ai-note{font-size:15px;color:var(--ink-3);margin-top:10px;line-height:1.7}
.ai-note a{color:var(--red);border-bottom-color:var(--red)}
/* 三路线对比表 */
.cost-h,.cost-r{display:grid;grid-template-columns:1fr 190px 110px;gap:12px;padding:12px 0;border-bottom:1px solid var(--line-soft);font-size:15px;align-items:baseline}
.cost-h{font-family:var(--mono);font-size:12px;color:var(--ink-3);letter-spacing:.06em}
.cost-r>span:first-child{color:var(--ink-2)}
.cost-r b{color:var(--ink);display:block}
.cost-r em{font-family:var(--mono);font-style:normal;font-size:13px;color:var(--ink-3)}
.cost-r .tot{font-family:var(--mono);font-size:14px;color:var(--accent);text-align:right;white-space:nowrap}
/* 原站风格的坑位条目（译文片段里也是这套类名） */
.pit-item{display:grid;grid-template-columns:24px 1fr;gap:12px;padding:11px 0;border-bottom:1px solid var(--line-soft);font-size:15px;color:var(--ink-2)}
.pit-item .warn{font-family:var(--mono);font-size:13px;color:var(--red)}
.pit-item b{color:var(--ink)}
.codebox .cp{margin-left:auto;flex:none;border:1px solid #2E3947;background:#1B232E;color:#AEBCCA;font-size:12px;padding:3px 9px;border-radius:5px;cursor:pointer;line-height:1.4}
.codebox .cp:hover{border-color:#46536A;color:#fff}
.codebox .cp.done{color:var(--ok);border-color:#2E6B50}
.bom{margin-top:22px;border-left:3px solid var(--ok);background:#F3FAF6;padding:13px 16px;font-size:15px;line-height:1.75;color:var(--ink-2);border-radius:0 6px 6px 0}
.bom b{color:var(--ink)}
.bom a{color:var(--red);font-family:var(--mono);font-size:13px;white-space:nowrap;border-bottom:1px solid var(--red)}
.case-extra{border:1px dashed var(--red);background:#FEF7F6;padding:16px 18px;border-radius:6px}
/* 支持区块 */
.sup-lead{font-size:15.5px;line-height:1.8;color:var(--ink-3);margin:0 0 20px;max-width:74ch}
.sup-ways{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:18px}
.sup-card{border:1px solid var(--line);border-radius:9px;padding:20px 22px;display:flex;flex-direction:column;align-items:flex-start;gap:9px;background:var(--bg)}
.sup-card h3{margin:0;font-size:15.5px;font-weight:700}
.sup-card p{margin:0;font-size:15px;line-height:1.7;color:var(--ink-2)}
.sup-btn{display:inline-flex;align-items:center;gap:6px;margin-top:auto;padding:9px 16px;border:1px solid var(--red);background:var(--red);color:#fff;font-size:13.5px;font-weight:600;border-radius:7px}
.sup-btn:hover{background:#C42B23;border-color:#C42B23;color:#fff}
.sup-btn.ghost{background:transparent;border-color:var(--line);color:var(--ink-2)}
.sup-btn.ghost:hover{border-color:var(--red);color:var(--ink)}
.sup-tip{display:grid;grid-template-columns:minmax(0,1fr) 238px;gap:26px;align-items:center;padding:20px 24px;border:1px solid var(--line);border-radius:9px;background:var(--bg)}
.sup-tip-main h3{margin:0 0 8px;font-size:15.5px;font-weight:700}
.sup-tip-main p{margin:0 0 12px;font-size:15px;line-height:1.7;color:var(--ink-2)}
.sup-list{margin:0 0 16px;padding-left:1.15em;color:var(--ink-2);font-size:15px;line-height:1.8}
.sup-list b{color:var(--ink)}
.sup-note{margin:14px 0 0;font-size:13px;color:var(--ink-3)}
.sup-qr{margin:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:8px;align-self:stretch;border-left:1px solid var(--line);padding-left:24px}
.sup-qr img{display:block;width:176px;height:auto;padding:7px;border-radius:10px;background:#fff;border:1px solid var(--line)}
.sup-qr figcaption{font-family:var(--mono);font-size:12px;color:var(--ink-3)}
/* 页脚：与线上同构 */
.foot-in{display:flex;flex-direction:column;align-items:center;gap:11px;text-align:center}
.foot-nav{display:flex;flex-wrap:wrap;justify-content:center;gap:7px 20px}
.foot-nav a{font-size:13.5px;color:var(--ink-2);border:0;border-bottom:1px solid transparent;padding-bottom:1px}
.foot-nav a:hover{color:var(--red);border-bottom-color:var(--red)}
.foot-note{margin:0;font-size:14px;color:var(--ink-2);max-width:76ch}
.foot-copy{margin:0;font-family:var(--mono);font-size:12.5px;letter-spacing:.03em;color:var(--ink-3)}
.foot-legal{margin:0;font-size:13px;line-height:1.7;color:var(--ink-3);max-width:78ch}
@media(max-width:900px){
  .sup-ways,.sup-tip{grid-template-columns:1fr}
  .sup-qr{border-left:0;border-top:1px solid var(--line);padding:16px 0 0;align-self:auto}
  .cost-h,.cost-r{grid-template-columns:1fr 116px 84px;gap:8px;font-size:14px}
}
"""


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def write(p, s):
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)


def grab(html, start, end, include_end=True):
    i = html.find(start)
    if i < 0:
        raise SystemExit("!! 线上快照里找不到片段: %r" % start[:70])
    j = html.find(end, i)
    if j < 0:
        raise SystemExit("!! 结束标记找不到: %r" % end[:50])
    return html[i:j + (len(end) if include_end else 0)]


def strip_tags(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s)).strip()


def secs(html_text):
    """按 <section> 切块，去掉脚本/样式后返回 {id: 无空白纯文本}。"""
    s = re.sub(r"<script[\s\S]*?</script>", "", html_text, flags=re.I)
    s = re.sub(r"<style[\s\S]*?</style>", "", s, flags=re.I)
    s = re.sub(r"<!--[\s\S]*?-->", "", s)
    marks = []
    for m in re.finditer(r"<section([^>]*)>", s):
        idm = re.search(r'id="([^"]+)"', m.group(1))
        marks.append((idm.group(1) if idm else "noId%d" % len(marks), m.start()))
    out = {}
    for i, (sid, pos) in enumerate(marks):
        end = marks[i + 1][1] if i + 1 < len(marks) else len(s)
        out[sid] = re.sub(r"\s+", "", html.unescape(re.sub(r"<[^>]+>", "", s[pos:end])))
    return out


def shingle_cover(seg, hay, k=8):
    """seg 的 k 字滑窗有多少比例出现在 hay 里。"""
    if len(seg) <= k:
        return 1.0 if seg in hay else 0.0
    hits = sum(1 for i in range(len(seg) - k + 1) if seg[i:i + k] in hay)
    return hits / float(len(seg) - k + 1)


def check(live_path):
    """体检：逐区块做字符级对比，报告线上有、融合版正文没有的片段。"""
    import difflib
    import html as html_mod

    global html
    html = html_mod
    A = secs(read(live_path))
    B = secs(read(FUSION))
    whole = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", "", read(FUSION), flags=re.I)
    whole = re.sub(r"\s+", "", html.unescape(re.sub(r"<[^>]+>", "", whole)))
    pairs = [("ai", "ai"), ("chips", "chips"), ("env", "routes"), ("labs", "lab-stage"),
             ("video", "video"), ("buy", "buy"), ("res", "res"), ("cases", "noId7"),
             ("code", "noId8"), ("pit", "pit"),
             ("gloss", "noId10"), ("support", "support")]
    total = 0
    for a, b in pairs:
        if a not in A:
            continue
        if b not in B:
            print("!! 融合版缺整个区块：%s（线上 id=%s）" % (b, a))
            total += 1
            continue
        sm = difflib.SequenceMatcher(None, A[a], B[b], autojunk=False)
        gaps = [A[a][i1:i2] for tag, i1, i2, j1, j2 in sm.get_opcodes()
                if tag in ("delete", "replace") and i2 - i1 >= 8]
        # 顺序不同 / 跨区块被误判的片段：用 8 字滑窗覆盖率复核，覆盖够高的不算缺
        gaps = [g for g in gaps if shingle_cover(g, whole) < 0.8]
        if gaps:
            total += len(gaps)
            print("· %-10s ↔ %-10s 缺 %d 段" % (a, b, len(gaps)))
            for g in gaps[:3]:
                print("    + " + g[:90])
    print("\n体检结果：线上有而融合版缺 %d 段文案" % total if total else "\n体检结果：正文文案与线上一致")
    return 0 if total == 0 else 1


def main():
    live_path = LIVE
    args = sys.argv[1:]
    if "--live" in args:
        live_path = args[args.index("--live") + 1]

    if "--check" in args:
        return check(live_path)

    live = read(live_path)
    doc = read(FUSION)
    body = re.sub(r"<script[\s\S]*?</script>", "", doc)  # 幂等判断只看正文，避免命中 i18n 词表
    log = []

    # 1. 定义 --paper（原文件漏定义，导致「白纸卡」其实是透明的）
    if "--paper:#FFFFFF" not in doc:
        doc = doc.replace("  --panel:#FFFFFF;\n", "  --panel:#FFFFFF;\n  --paper:#FFFFFF;\n", 1)
        log.append("CSS：补上 --paper 变量，白纸卡恢复白底（原文件引用了未定义变量）")

    # 2. 追加新样式
    if ".foot-nav{" not in doc:
        doc = doc.replace("\n/* 页脚细线 */", CSS_ADD + "\n/* 页脚细线 */", 1)
        log.append("CSS：新增视频脚注 / AI 小标题 / 三路线表 / 支持区 / 页脚样式")

    # 3. 导航加「支持」
    if 'href="#support"' not in doc:
        doc = doc.replace('      <a href="#pit">踩坑</a>\n',
                          '      <a href="#pit">踩坑</a>\n      <a href="#support">支持</a>\n', 1)
        log.append("导航：新增「支持」入口")

    # 4. 资源计数 23 → 26
    if "<b>23</b><span data-i18n=\"st4\">" in doc:
        doc = doc.replace('<div class="stat"><b>23</b><span data-i18n="st4">',
                          '<div class="stat"><b>26</b><span data-i18n="st4">')
        doc = doc.replace('data-rf="all" type="button">全部 23<', 'data-rf="all" type="button">全部 26<')
        doc = doc.replace("10 条中文视频、23 条资源、39 件采购清单", "10 条中文视频、26 条资源、39 件采购清单")
        log.append("统计：资源入口 23 → 26，资源库筛选计数与 meta 描述同步")

    # 5. 路线区补「版本这件事，别抄旧教程」
    if 'data-l10n="L30"' not in doc:
        l30 = grab(live, '<p style="font-size:13.8px;color:var(--text-2);margin:0" data-l10n="L30">', "</p>")
        inner = re.sub(r"^<p[^>]*>|</p>$", "", l30)
        block = ('        <div class="warnline"><span class="wl">版本</span><span>'
                 '<b>版本这件事，别抄旧教程。</b> <span data-l10n="L30">' + inner + "</span>"
                 "</span></div>\n")
        anchor = ('<div class="week"><span class="w">之后</span><b>选一个垂直方向深挖</b>'
                  '<p>LVGL 图形、ESP-ADF 音频、esp-matter 智能家居、ESP-NOW 自组网 —— 四条都能独立成职业方向。</p></div>\n        </div>\n')
        assert anchor in doc, "路线区锚点没找到"
        doc = doc.replace(anchor, anchor + block, 1)
        log.append("路线区：补「版本这件事，别抄旧教程」（IDF 5.2 / core 3.x API 变更）")

    # 6. 实验区补「站内支持 9 种语言」，并修掉多出的「）」
    doc = doc.replace('<p class="lab-more">每课都可点开直达实验室）', '<p class="lab-more">每课都可点开直达实验室')
    if "站内支持 9 种语言" not in doc:
        doc = doc.replace('<p class="lab-more">每课都可点开直达实验室',
                          '<p class="sec-sub" style="margin-top:14px">站内支持 9 种语言：简体中文 · English · 繁體中文 · 日本語 · 한국어 · Español · Português · Français · Русский，在实验室顶栏切换。</p>\n<p class="lab-more">每课都可点开直达实验室', 1)
        log.append("实验区：补「站内支持 9 种语言」说明，修掉多出的「）」")

    # 7. AI 区补第三条路线（Needle 2）
    if 'data-l10n="A10"' not in doc:
        a10 = grab(live, '<div data-l10n="A10">', '\n\n    <div data-l10n="A4">', include_end=False)
        assert a10.rstrip().endswith("</div>"), "A10 片段截取异常"
        anchor = '    <div class="minihead">一句话说完的数据流</div>'
        assert anchor in doc, "AI 数据流锚点没找到"
        doc = doc.replace(anchor, "    " + a10.strip() + "\n\n" + anchor, 1)
        log.append("AI 区：补「第三条路线：Needle 2」整块（三路线对比 + 置信度代码 + 期望校准 + 资料）")

    # 8. AI 区补「这六个坑是 AI 硬件专有的」
    if 'data-l10n="A8"' not in doc:
        a8 = grab(live, '<div data-l10n="A8">', '\n\n    <div class="bom"', include_end=False).rstrip()
        assert a8.endswith("</div>"), "A8 片段截取异常"
        anchor = '    <p class="fine">最小 BOM：'
        assert anchor in doc, "最小 BOM 锚点没找到"
        doc = doc.replace(anchor, "    " + a8.strip() + "\n\n" + anchor, 1)
        log.append("AI 区：补「这六个坑是 AI 硬件专有的」6 条")

    # 9. 最小 BOM 换成线上版本（带「→ 都在采购清单里」，A9 可翻译）
    m = re.search(r'    <p class="fine">最小 BOM：[\s\S]*?</p>\n', doc)
    if m:
        bom = grab(live, '<div class="bom" data-l10n="A9">', "</div>")
        doc = doc[:m.start()] + "    " + bom + "\n" + doc[m.end():]
        log.append("AI 区：最小 BOM 换成线上版本（含「→ 都在采购清单里」链接）")

    # 10. 视频条目补「适合：… / 去看 →」
    if 'class="vid-f"' not in doc:
        pairs = re.findall(r'<span class="ep">(\d\d)</span>[\s\S]*?<span class="who">([\s\S]*?)</span>'
                           r'(?:\s*<a class="go"[^>]*>([\s\S]*?)</a>)?', live)
        who = {p[0]: (strip_tags(p[1]), (strip_tags(p[2]) if p[2] else "去看 →")) for p in pairs}
        assert len(who) == 10, "线上视频脚注数量异常: %d" % len(who)

        def add_f(mo):
            line = mo.group(0)
            ep = re.search(r'vid-ep">(\d\d)', line)
            if not ep or ep.group(1) not in who:
                return line
            w, go = who[ep.group(1)]
            href = re.search(r'class="vid-t" href="([^"]+)"', line)
            extra = ('<div class="vid-f"><span class="who">%s</span>'
                     '<a class="go" href="%s" target="_blank" rel="noopener">%s</a></div>'
                     % (w, href.group(1) if href else "#", go))
            return line[:line.rfind("</p></div></div>")] + "</p>" + extra + "</div></div>"

        doc, n = re.subn(r'(?m)^      <div class="vid" data-k="[^"]*">.*$', add_f, doc)
        assert n == 10, "视频条目替换数量异常: %d" % n
        log.append("视频区：10 条各补「适合：… / 去看 →」脚注")

    # 10b. 视频「专题深挖」补一句导语
    if "入门课满地都是" not in body:
        lead = grab(live, "入门课满地都是", "</p>", include_end=False).strip()
        anchor2 = '    <div class="minihead">专题深挖：这 5 个方向讲得最细</div>\n'
        assert anchor2 in doc, "专题深挖锚点没找到"
        doc = doc.replace(anchor2, anchor2 + '    <p class="sec-sub">' + lead + "</p>\n", 1)
        log.append("视频区：专题深挖补导语（「入门课满地都是…」）")

    # 11. 资源库补 3 条 Needle 条目
    if "Needle 2 · legacy 分支 README" not in body:
        items = re.findall(r'<div class="res" data-k="doc"><div class="ico">(ND2|CAC|ND3)</div>'
                           r'<div class="body"><a class="t" href="([^"]+)"[^>]*>(.*?)</a>'
                           r'<div class="d">([\s\S]*?)</div></div></div>', live)
        assert len(items) == 3, "线上 Needle 条目数量异常: %d" % len(items)
        block = ""
        for ico, href, title, desc in items:
            block += ('      <div class="res" data-k="doc"><div class="res-ico">%s</div><div>'
                      '<a class="res-t" href="%s" target="_blank" rel="noopener">%s</a>'
                      '<p class="res-d">%s</p></div></div>\n' % (ico, href, title, desc))
        doc = doc.replace('<div class="res-list" id="resList">\n',
                          '<div class="res-list" id="resList">\n' + block, 1)
        log.append("资源库：补 3 条 Needle（ND2 / CAC / ND3）")

    # 12. 案例区补「你的项目」收尾卡
    if "从上面挑一个改，比从零想强" not in body:
        l48 = grab(live, '<div class="why" data-l10n="L48">', "</div>")
        card = ('      <div class="case case-extra"><div class="cat">你的项目</div>'
                '<b class="ttl">从上面挑一个改，比从零想强</b><div class="stack"><i>建议</i></div>'
                '<p>复刻不是抄。选一个案例，先跑通它的最小闭环，再换掉其中一个模块（换传感器、换屏、换通信），'
                '改动量控制在 30% 以内 —— 这样你既学到了结构，又真的产出了自己的东西。</p>'
                + l48.replace('class="why"', 'class="hard"') + "</div>\n")
        anchor = ('<div class="hard"><b>难点：</b>不在功能，在于把它们做「稳」：断网自恢复、内存不泄漏、'
                  '长时间运行不重启。</div></div>\n    </div>\n  </section>')
        assert anchor in doc, "案例区锚点没找到"
        doc = doc.replace(anchor, anchor[:anchor.rfind("    </div>")] + card + "    </div>\n  </section>", 1)
        log.append("案例区：补「你的项目 / 从上面挑一个改」收尾卡")

    # 13. 代码区补 4 段代码
    if 'class="fn">espnow_pair.c' not in doc:
        boxes = []
        for fn in ("espnow_pair.c", "deep_sleep.ino", "sensor.yaml", "ota_check.c"):
            pat = (r'<div class="codebox[^"]*">\s*<div class="bar"><span class="fn">%s</span>'
                   r'[\s\S]*?</pre>\s*</div>') % re.escape(fn)
            mo = re.search(pat, live)
            if not mo:
                raise SystemExit("!! 线上找不到代码块 " + fn)
            boxes.append(mo.group(0))
        anchor = '      </div>\n    </div>\n  </section>\n\n  <!-- 踩坑 -->'
        assert anchor in doc, "代码区锚点没找到"
        add = "".join("      " + b + "\n" for b in boxes)
        doc = doc.replace(anchor, "      </div>\n" + add + "    </div>\n  </section>\n\n  <!-- 踩坑 -->", 1)
        log.append("代码区：补 espnow_pair.c / deep_sleep.ino / sensor.yaml / ota_check.c 四段")

    # 14. 踩坑区去掉与 AI 区「六个坑」重复的三条
    removed = 0
    for key in ("麦克风和喇叭装在一个腔体里，一说话就啸叫", "把 API Key 硬编码进固件", "Wi-Fi 省电模式让音频一顿一顿"):
        doc, n = re.subn(r'\n\s*<div class="pit"><span class="pm">\d\d</span><span><b>%s[\s\S]*?</span></div>' % re.escape(key), "", doc)
        removed += n
    if removed:
        log.append("踩坑区：移除与 AI 区「六个坑」重复的 %d 条（回到线上 10 条口径）" % removed)

    # 15. 术语补 3 条
    if "confidence gating" not in body:
        items = re.findall(r'<div data-l10n="(L7[123])">([\s\S]*?)</div>', live)
        assert len(items) == 3, "线上术语条目数量异常"
        add = "".join('        <div data-l10n="%s">%s</div>\n' % (k, inner) for k, inner in items)
        anchor = '<div><b>menuconfig</b>IDF 的图形化配置树，产出 sdkconfig。串口、分区表、组件开关都在这。</div>\n'
        assert anchor in doc, "术语区锚点没找到"
        doc = doc.replace(anchor, anchor + add, 1)
        log.append("术语区：补 CQ2-bit / engram / confidence gating")

    # 16. 新增支持区块
    if 'id="support"' not in doc:
        sup = grab(live, '<section id="support">', "</section>")
        sup = sup.replace('<section id="support">', '<section class="band" id="support">', 1)
        sup = sup.replace('<div class="sec-head"><span class="sec-num">13</span><h2 data-l10n="SP1">支持这个项目</h2></div>',
                          '<h2 data-l10n="SP1">支持这个项目</h2>', 1)
        assert 'class="sec-head"' not in sup, "支持区块仍是线上标题结构"
        anchor = "  <!-- 来源 -->"
        assert anchor in doc, "来源区锚点没找到"
        doc = doc.replace(anchor, "  <!-- 支持 -->\n" + sup + "\n\n" + anchor, 1)
        log.append("新增区块：支持这个项目（Star / Discussions / Ko-fi / 微信收款码）")

    # 17. 页脚换成线上结构
    if 'class="foot-nav"' not in doc:
        foot = grab(live, "<footer>", "</footer>")
        i = doc.find("  <footer>")
        j = doc.find("</footer>", i) + len("</footer>")
        assert i > 0, "融合版页脚没找到"
        doc = doc[:i] + "  " + foot + doc[j:]
        log.append("页脚：换成线上结构（回到顶部/实验区/支持/反馈/GitHub + 判据句 + 版权 + 免责）")

    # 18. 复制按钮改事件委托，兼容译文片段里的 .cp
    if "ev.target.closest ? ev.target.closest('.codebox .copy" not in doc:
        old = """  /* ---------- 代码一键复制 ---------- */
  var copyBtns = document.querySelectorAll('.codebox .copy');
  Array.prototype.forEach.call(copyBtns, function(btn){
    btn.addEventListener('click', function(){
      var box = btn.closest('.codebox');"""
        new = """  /* ---------- 代码一键复制（事件委托：兼容 .copy 与译文片段里的 .cp） ---------- */
  document.addEventListener('click', function(ev){
    var btn = ev.target.closest ? ev.target.closest('.codebox .copy, .codebox .cp') : null;
    if(!btn) return;
    (function(btn){
      var box = btn.closest('.codebox');"""
        assert old in doc, "复制按钮 JS 锚点没找到"
        doc = doc.replace(old, new, 1)
        old2 = """        fallback();
      }
    });
  });

  /* ---------- 导航：滚动高亮当前节 ---------- */"""
        new2 = """        fallback();
      }
    })(btn);
  });

  /* ---------- 导航：滚动高亮当前节 ---------- */"""
        assert old2 in doc, "复制按钮 JS 收尾锚点没找到"
        doc = doc.replace(old2, new2, 1)
        log.append("JS：复制按钮改事件委托（新代码块译文片段里的 .cp 也能复制）")

    write(FUSION, doc)
    print("同步完成，共 %d 项：" % len(log))
    for i, x in enumerate(log, 1):
        print("  %2d. %s" % (i, x))
    return 0


if __name__ == "__main__":
    sys.exit(main())
