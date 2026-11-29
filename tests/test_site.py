#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ESP32 全景手册站点全量测试套件。

被测文件是仓库根目录的 `index.html`（2026-11-29 起为「骨架 A + 配色 C」融合版，
也是 esp32.ydtgo.top 的发布源）。上一版 14 节旧结构归档在
`archive/index-v1-2026-11.html`，仅作参考，不再测试。

三层：
  A. 静态结构/契约测试 —— 纯 stdlib 解析 index.html，不联网不跑浏览器
  B. 运行时测试 —— headless Chrome 加载 tests/harness.html，驱动 iframe 里的
     真实页面跑全部交互（语言切换/决策器/筛选/搜索/复制/溢出/滚动显现），
     结果 JSON 写入 #PROBE，这里逐项断言
  C. 在线冒烟（--live 或 ALIYUN_LIVE=1）—— 线上站点 HTTPS/字节一致/语义标记

用法：
  python tests/test_site.py            # A + B
  python tests/test_site.py --live     # A + B + C
依赖：requests（仅 --live 用到）、本机 Chrome（B 层用，缺失则 SKIP）。
"""
import html as html_mod
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse, parse_qs, unquote

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "index.html"
HARNESS = ROOT / "tests" / "harness.html"
LAB = ROOT / "lab" / "index.html"   # 子站 lab.ydtgo.top 的发布源
LIVE_URL = "https://esp32.ydtgo.top/"

SRC = SITE.read_text(encoding="utf-8")
# 融合版只给 9 个区块加了 id（cases / code / gloss 三个 band 无 id），顺序即页面顺序
EXPECT_SECTIONS = ["chips", "routes", "lab-stage", "ai", "video", "buy", "res", "pit", "support"]
EXPECT_SECTION_TOTAL = 12          # 含 3 个无 id 的 band
# 2026-11 已清空旧版遗留的死词条（原 130 个 b / 59 个 t），现在卡死为 0

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
]


def chrome_path():
    for p in CHROME_CANDIDATES:
        if os.path.exists(p):
            return p
    return shutil.which("chrome") or shutil.which("chrome.exe")


# ---------------------------------------------------------------- 工具

class _StackParser(HTMLParser):
    """带栈的解析器：检出未闭合标签、.rv 嵌套在 data-l10n 内、data-l10n 嵌套。"""

    VOID = {"br", "img", "meta", "link", "input", "hr", "source", "area",
            "base", "col", "embed", "track", "wbr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.unclosed = []
        self.rv_in_l10n = []
        self.l10n_nested = []
        self.texts = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = (a.get("class") or "").split()
        if "rv" in cls:
            for _t, aa in self.stack:
                if "data-l10n" in aa:
                    self.rv_in_l10n.append((tag, a.get("data-l10n")))
                    break
        if "data-l10n" in a:
            for _t, aa in self.stack:
                if "data-l10n" in aa:
                    self.l10n_nested.append(a.get("data-l10n"))
                    break
        if tag not in self.VOID:
            self.stack.append((tag, a))

    def handle_startendtag(self, tag, attrs):
        pass  # 自闭合不进栈

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                # 只记真正悬空的（i+1 之后），别把匹配到的自己记进去
                for t, _a in self.stack[i + 1:]:
                    if t not in self.VOID:
                        self.unclosed.append(t)
                del self.stack[i:]
                return
        # 多余的闭合标签不记（HTML 容错）

    def handle_data(self, data):
        self.texts.append(data)


def parse_stack():
    p = _StackParser()
    p.feed(SRC)
    return p


def get_i18n():
    """括号计数提取 window.I18N 的 JSON——字典里可能含 '};' 序列，
    non-greedy 正则会提前截断（英文块里带 CSS 时触发）。"""
    key = "window.I18N = "
    i = SRC.find(key)
    assert i >= 0, "window.I18N 字典未找到"
    i += len(key)
    depth = 0; in_str = False; esc = False; end = None
    for k in range(i, len(SRC)):
        c = SRC[k]
        if in_str:
            if esc: esc = False
            elif c == "\\": esc = True
            elif c == '"': in_str = False
            continue
        if c == '"': in_str = True
        elif c == "{": depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                end = k + 1
                break
    assert end, "I18N JSON 括号未闭合"
    return json.loads(SRC[i:end])


def script_blocks():
    return re.findall(r"<script[^>]*>(.*?)</script>", SRC, re.S)


# ================================================================ A. 静态

class TestStructure(unittest.TestCase):
    def test_file_exists_and_size(self):
        self.assertTrue(SITE.exists())
        self.assertGreater(SITE.stat().st_size, 150_000)

    def test_sections_order(self):
        # 融合版给 section 的 id 写在 class 之后（<section class="band" id="buy">），
        # 不能按固定属性顺序匹配
        secs = re.findall(r'<section[^>]*\bid="([^"]+)"', SRC)
        self.assertEqual(secs, EXPECT_SECTIONS)
        self.assertEqual(len(re.findall(r"<section", SRC)), EXPECT_SECTION_TOTAL,
                         "section 总数变了——请确认新增/删除区块后同步 EXPECT_SECTION_TOTAL")

    def test_single_h1(self):
        self.assertEqual(len(re.findall(r"<h1[\s>]", SRC)), 1)

    def test_title_and_meta_desc(self):
        self.assertIn("ESP32 全景手册", re.search(r"<title>(.*?)</title>", SRC).group(1))
        self.assertTrue(re.search(r'<meta name="description" content=".{20,}"', SRC))

    def test_lang_attr_default(self):
        m = re.search(r'<html[^>]*lang="([^"]+)"', SRC)
        self.assertIsNotNone(m)
        self.assertEqual(m.group(1), "zh-CN")

    def test_nav_anchors_resolve(self):
        # 锚点目标从页面实际 id 取（含 #top 与区块内小节 id，如 #wizard / #path / #lab）
        ids = set(re.findall(r'\sid="([^"]+)"', SRC))
        anchors = set(re.findall(r'href="#([a-zA-Z0-9_-]+)"', SRC))
        dead = anchors - ids
        self.assertEqual(dead, set(), f"死锚点: {dead}")

    def test_no_javascript_hrefs(self):
        self.assertNotRe = None  # noqa
        bad = [h for h in re.findall(r'href="javascript:[^"]*"', SRC)]
        self.assertEqual(bad, [])

    def test_i18n_toggle_button_present(self):
        self.assertIn('id="langSw"', SRC)

    def test_search_input_present(self):
        self.assertIn('id="resSearch"', SRC)

    def test_no_bold_glued_to_latin(self):
        """`</b>` 后紧跟拉丁字母/数字且前面也是拉丁字符 → 两个词会粘成一个。

        译文里曾是 `<b>1. XiaoZhi AI</b>Voice front end`、`</b>Это CPU` 这种，
        渲染成「AIVoice」。允许的例外只有两种，都是排版上本就不该加空格的：
        - 前一个字符已经是空格（空格写在粗体内部，如 `años. </b>Los`）；
        - 前一个字符是汉字/假名/全角标点（日语 `ビット</b>Needle`、`。</b>CPU`、
          中文 `难点：</b>P4`），这些语种不靠空格分词。
        """
        def is_cjk(ch):
            o = ord(ch)
            return (0x3000 <= o <= 0x303F or 0x3040 <= o <= 0x30FF or
                    0x3400 <= o <= 0x4DBF or 0x4E00 <= o <= 0x9FFF or
                    0xFF00 <= o <= 0xFFEF)

        glued = []
        for m in re.finditer(r"</b>(?=[0-9A-Za-z\u0410-\u044f\u0401\u0451\u00c0-\u00ff])", SRC):
            prev = SRC[m.start() - 1]
            if prev == " " or is_cjk(prev):
                continue
            glued.append(SRC[max(0, m.start() - 24):m.start() + 12].replace("\n", " "))
        self.assertEqual(glued, [], "这些位置粗体与后面的拉丁词粘在一起，需要补空格：%s" % glued[:6])


class TestI18NStatic(unittest.TestCase):
    """i18n 字典完整性与实现契约（脚本 2 的真实逻辑）。"""

    def setUp(self):
        self.d = get_i18n()

    def test_meta_bilingual(self):
        for k in ("title", "desc", "ph"):
            self.assertIn(k, self.d["meta"])
            self.assertIn("zh", self.d["meta"][k])
            self.assertIn("en", self.d["meta"][k])

    def test_t_b_dicts_exist(self):
        self.assertIn("t", self.d)
        self.assertIn("b", self.d)
        self.assertGreater(len(self.d["t"]), 100)
        # b 只装 data-l10n 块译文，块数就是键数（2026-11 清掉 130 条旧版遗留后从 162 降到 32）
        self.assertEqual(len(self.d["b"]), len(set(re.findall(r'data-l10n="([^"]+)"', SRC))))

    def test_every_l10n_key_in_b(self):
        keys = set(re.findall(r'data-l10n="([^"]+)"', SRC))
        missing = keys - set(self.d["b"])
        self.assertEqual(missing, set(),
                         f"data-l10n 键缺 en 块翻译（切换英文会永久停留在中文）: {missing}")

    def test_no_orphan_b_keys(self):
        """b 字典与 data-l10n 块必须一一对应，不留死词条。

        2026-11 清掉了归档旧版（14 节结构）遗留的 130 条块译文：融合版的正文
        翻译已全部改走 TreeWalker（t 字典）+ MULTI，b 里只剩 32 个仍被引用的块。
        """
        keys = set(re.findall(r'data-l10n="([^"]+)"', SRC))
        orphan = sorted(set(self.d["b"]) - keys)
        self.assertEqual(orphan, [],
                         f"b 字典有 {len(orphan)} 个键没有任何 data-l10n 引用: {orphan[:6]}")

    def test_en_values_contain_no_cjk(self):
        def cjk(s):
            return re.search(r"[\u4e00-\u9fff]", s)
        # LBWHOLE 里的 9 语言原生名列表（简体中文 · 繁體中文 · 日本語）是有意保留的
        NATIVE = ("简体中文", "繁體中文", "日本語", "한국어")
        bad_t = [k for k, v in self.d["t"].items() if cjk(v)]
        bad_b = [k for k, v in self.d["b"].items()
                 if cjk(v) and not all(n in v for n in NATIVE)]
        self.assertEqual(bad_t, [], f"t 英文译文含中文: {bad_t[:5]}")
        self.assertEqual(bad_b, [], f"b 英文译文含中文: {bad_b[:5]}")

    def test_t_keys_all_contain_cjk(self):
        """TreeWalker 只匹配含 CJK 的文本节点，不含中文的 t 键永远命中不了。"""
        dead = [k for k, v in self.d["t"].items()
                if not re.search(r"[\u4e00-\u9fff]", k)]
        self.assertEqual(dead, [], f"永远不会命中的 t 键: {dead[:5]}")

    def test_t_keys_appear_in_document(self):
        """t 键必须对得上页面上的真实文案，不留死键。

        2026-11 清掉 60 条（导航旧标签「开发环境」「学习路线」、旧 WEEK 标题、
        视频卡副标题等）。运行时还有更严的一道：harness 用浏览器真实文本节点
        复核同一件事（counts.dead_t 必须为 0）。
        """
        text = html_mod.unescape(re.sub(r"<script.*?</script>", "", SRC, flags=re.S))

        def norm(s):
            return re.sub(r"\s+", " ", s).strip()

        nodes = {norm(c) for c in re.split(r"<[^>]+>", text) if norm(c)}
        dead = [k for k in self.d["t"] if norm(k) not in nodes]
        self.assertEqual(dead, [],
                         f"t 字典有 {len(dead)} 个键在页面上找不到: {[k[:20] for k in dead[:6]]}")


class TestRvPitfall(unittest.TestCase):
    """历史坑：data-l10n 块切换时 innerHTML 整体替换，内部 .rv 会丢 .in 类
    导致 opacity:0 不可见。测试守住「不许嵌套」。"""

    def test_no_rv_inside_l10n(self):
        p = parse_stack()
        self.assertEqual(p.rv_in_l10n, [],
                         f".rv 嵌套在 data-l10n 内，切语言会不可见: {p.rv_in_l10n}")

    def test_no_nested_l10n(self):
        p = parse_stack()
        self.assertEqual(p.l10n_nested, [],
                         f"data-l10n 嵌套，外层切换会连带销毁内层: {p.l10n_nested}")

    def test_rv_leftovers_are_inert(self):
        """融合版没有滚动显现动画，正文里还留着 4 个 `.rv` 类名（历史遗留）。

        这些类不能再带「初始隐藏」样式，否则内容会永远看不见——守住这条。
        """
        style = re.search(r"<style>([\s\S]*?)</style>", SRC).group(1)
        rules = re.findall(r"([^\n{}]*\.rv[^\n{}]*)\{([^}]*)\}", style)
        hiding = [(sel, body) for sel, body in rules
                  if re.search(r"opacity\s*:\s*0(?![.\d])", body)]
        self.assertEqual(hiding, [], f".rv 带隐藏样式，内容会不可见: {hiding}")


class TestInteractiveContracts(unittest.TestCase):
    """脚本 0/3 依赖的 DOM 契约。"""

    def test_chip_filter_values_cover_groups(self):
        btns = set(re.findall(r'data-f="([^"]+)"', SRC))
        groups = set(re.findall(r'<tr[^>]*\bdata-g="([^"]+)"', SRC))
        self.assertIn("all", btns)
        self.assertEqual(groups - btns, set(), "芯片行 data-g 没有对应筛选按钮")

    def test_chip_rows_have_group(self):
        rows = re.findall(r'<tr[^>]*>', SRC)
        tbody_rows = [r for r in rows if "data-g" in r]
        self.assertGreaterEqual(len(tbody_rows), 11)

    def test_video_filter_values_cover_cards(self):
        """筛选按钮引用的词必须真实存在；data-k 允许有元标签（如 cn=中文来源）
        不设按钮 —— 显式列入 META 白名单，新增无按钮词会被拦下。"""
        META_TOKENS = {"cn"}
        btns = set(re.findall(r'data-vf="([^"]+)"', SRC))
        tokens = set()
        for m in re.finditer(r'class="vid[^"]*"[^>]*data-k="([^"]+)"', SRC):
            tokens.update(m.group(1).split())
        self.assertIn("all", btns)
        self.assertTrue(btns - {"all"} <= tokens, "筛选按钮引用了不存在的词")
        orphan = tokens - btns - META_TOKENS
        self.assertEqual(orphan, set(), f"视频卡 data-k 词没有对应筛选按钮: {orphan}")
        self.assertGreaterEqual(len(re.findall(r'class="vid[^"]*"', SRC)), 10)

    def test_res_filter_values_cover_items(self):
        btns = set(re.findall(r'data-rf="([^"]+)"', SRC))
        tokens = set()
        items = re.findall(r'class="res[^"]*"[^>]*data-k="([^"]+)"', SRC)
        for m in items:
            tokens.update(m.split())
        self.assertIn("all", btns)
        self.assertEqual(tokens - btns, set(), "资源 data-k 词没有对应筛选按钮")
        self.assertEqual(len(items), 26, "资源库数量应为 26")

    def test_res_items_have_k(self):
        res_blocks = re.findall(r'<(div|a)[^>]*class="res[" ][^>]*>', SRC)
        self.assertTrue(res_blocks)

    def test_buy_groups_match_buttons(self):
        bf = set(re.findall(r'data-bf="([^"]+)"', SRC))
        bg = set(re.findall(r'class="bg-group"[^>]*data-g="([^"]+)"', SRC))
        self.assertIn("all", bf)
        self.assertEqual(bf, bg | {"all"}, f"采购分组与筛选按钮不一致: bf={bf} bg={bg}")
        self.assertEqual(len(re.findall(r'class="bg-group"', SRC)), 5,
                         "采购分组应为 5 组（board/display/sensor/av/power）")

    def test_wizard_groups_and_options(self):
        keys = re.findall(r'wz-opts[^>]*data-key="([^"]+)"', SRC)
        self.assertEqual(keys, ["purpose", "bt", "scale"])
        vals = re.findall(r'class="wz-opt[^"]*"[^>]*data-v="([^"]+)"', SRC)
        self.assertEqual(set(vals[:8]),
                         {"learn", "cheap", "display", "bigdisp",
                          "vision", "audio", "matter", "battery"})
        self.assertEqual(set(vals[8:]), {"any", "need", "no", "proto", "mass"})

    def test_wizard_db_covers_purpose_options(self):
        block = re.search(r"var recs = \{(.*?)var wzOut", SRC, re.S)
        assert block, "决策器 recs 数据未找到"
        db_keys = set(re.findall(r"(\w+):\s+\{", block.group(1)))
        self.assertEqual(db_keys, {"learn", "cheap", "display", "bigdisp",
                                   "vision", "audio", "matter", "battery"})

    def test_required_ids(self):
        for i in ("chipTable", "vidList", "resList", "resSearch",
                  "wzOut", "langSw"):
            self.assertIn(f'id="{i}"', SRC)

    def test_copy_buttons_have_codebox(self):
        """每个代码块恰好一个复制按钮。融合版两种类名并存：新版写 .cp，
        译文片段（旧版块）里是 .copy，JS 用事件委托统一处理。"""
        boxes = re.findall(r'<div class="codebox[^"]*"[\s\S]*?(?=<div class="codebox|</section>)', SRC)
        self.assertGreaterEqual(len(boxes), 6)
        for i, box in enumerate(boxes):
            n = len(re.findall(r'class="(?:cp|copy)"', box))
            self.assertEqual(n, 1, f"第 {i + 1} 个 codebox 的复制按钮数为 {n}")


class TestNeedleContent(unittest.TestCase):
    """Needle 2 第三路线：事实边界、置信度路由、i18n、资源与术语。"""

    def _a10(self):
        m = re.search(r'<div data-l10n="A10">(.*?)\n    </div>', SRC, re.S)
        self.assertIsNotNone(m, "缺少 data-l10n=A10 块")
        return m.group(1)

    def test_a10_block_present(self):
        blk = self._a10()
        self.assertIn("Needle 2", blk)
        for token in ("45M", "14MB", "28MB"):
            self.assertIn(token, blk)

    def test_three_routes_compared(self):
        blk = self._a10()
        for token in ("小智 AI", "ESP-Claw", "Needle 2", "断网时"):
            self.assertIn(token, blk)

    def test_confidence_routing_code(self):
        blk = self._a10()
        for token in ("confidence_route.py", "confidence", "suppressed_calls",
                      "escalate_to_cloud", "confirm("):
            self.assertIn(token, blk)

    def test_honest_bounds(self):
        blk = self._a10()
        for token in ("ESP32-P4", "32MB PSRAM", "1.86 tok/s", "40 秒",
                      "legacy", "cactus-compute&lt;4", "Needle 3", "13 个部署目标"):
            self.assertIn(token, blk)

    def test_needle_links_in_a10(self):
        blk = self._a10()
        for u in ("github.com/cactus-compute/cactus/tree/legacy",
                  "cactuscompute.com/blog/needle-2",
                  "cactuscompute.com/blog/needle-supported-devices"):
            self.assertIn(u, blk)

    def test_a10_en_block(self):
        en = get_i18n()["b"]["A10"]
        for token in ("Needle 2", "14 MB", "28 MB", "ESP32-P4",
                      "confidence", "legacy", "It does not chat"):
            self.assertIn(token, en)
        self.assertNotRegex(en, r"[\u4e00-\u9fff]", "英文 A10 块残留中文")

    def test_glossary_entries(self):
        b = get_i18n()["b"]
        for k in ("L71", "L72", "L73"):
            self.assertIn('data-l10n="%s"' % k, SRC, f"术语 {k} 缺中文块")
            self.assertIn("<b>", b[k], f"术语 {k} 缺英文块")
            self.assertNotRegex(b[k], r"[\u4e00-\u9fff]", f"术语 {k} 英文残留中文")

    def test_resources_added(self):
        for u in ("github.com/cactus-compute/cactus/tree/legacy",
                  "cactuscompute.com/blog/needle-2",
                  "cactuscompute.com/blog/needle-supported-devices"):
            self.assertIn(u, SRC)

    def test_hero_count_matches_resources(self):
        n = len(re.findall(r'class="res[^"]*"[^>]*data-k="([^"]+)"', SRC))
        m = re.search(r'<div class="stat"><b>(\d+)</b><span[^>]*>精选资源入口</span>', SRC)
        self.assertIsNotNone(m)
        self.assertEqual(int(m.group(1)), n, "Hero 资源计数与实际条目不一致")


class TestLinks(unittest.TestCase):
    def setUp(self):
        self.links = re.findall(r'href="(https?://[^"]+)"', SRC)

    def test_links_present(self):
        self.assertGreaterEqual(len(self.links), 80)

    def test_all_https(self):
        bad = [u for u in self.links if u.startswith("http://")]
        self.assertEqual(bad, [], f"不安全 http 链接: {bad}")

    def test_no_spaces_or_bare_cjk(self):
        bad = [u for u in self.links if " " in u or re.search(r"[\u4e00-\u9fff]", u)]
        self.assertEqual(bad, [], f"URL 含空格/裸中文（未编码）: {bad[:3]}")

    def test_urls_parseable(self):
        for u in self.links:
            p = urlparse(u)
            self.assertTrue(p.netloc, u)
            self.assertNotIn("..", p.path, u)

    def test_taobao_search_links(self):
        tb = [u for u in self.links if "taobao.com" in u]
        self.assertGreater(len(tb), 30, "淘宝搜索直达链接应保留 30+ 条")
        for u in tb:
            p = urlparse(u)
            self.assertEqual(p.netloc, "s.taobao.com", u)
            self.assertEqual(p.path, "/search", u)
            q = parse_qs(p.query).get("q", [""])[0]
            self.assertTrue(q, f"淘宝链接缺 q 参数: {u}")
            self.assertTrue(re.search(r"[\u4e00-\u9fffA-Za-z0-9]", unquote(q)), u)

    def test_no_youtube(self):
        self.assertEqual([u for u in self.links if "youtube" in u.lower()], [],
                         "YouTube 链接应已移除（IP 不可达决策）")

    def test_github_and_espressif_cores(self):
        hosts = {urlparse(u).netloc for u in self.links}
        for h in ("github.com", "docs.espressif.com"):
            self.assertIn(h, hosts)


class TestLabCatalog(unittest.TestCase):
    """动手实验区必须是我们自己的 46 课目录：全站内链、零外链。"""

    def setUp(self):
        m = re.search(r'<section[^>]*\bid="lab-stage"[^>]*>', SRC)
        self.assertIsNotNone(m, "找不到实验台区块（id=lab-stage）")
        i = m.start()
        j = SRC.index("</section>", i)
        self.seg = SRC[i:j]

    def test_card_count(self):
        self.assertEqual(self.seg.count('class="lab-item"'), 46,
                         "动手实验区卡片数不是 46")

    def test_links_point_to_own_lab(self):
        hrefs = re.findall(r'<a class="lab-item" href="([^"]+)"', self.seg)
        bad = [h for h in hrefs if not re.match(r"^https://lab\.ydtgo\.top/#/lessons/\d{2}$", h)]
        self.assertEqual(bad, [], f"存在非本站深链: {bad[:3]}")

    def test_links_cover_all_lessons_in_order(self):
        hrefs = re.findall(r'<a class="lab-item" href="([^"]+)"', self.seg)
        nos = [h.rsplit("/", 1)[-1] for h in hrefs]
        self.assertEqual(nos, ["%02d" % n for n in range(1, 47)])

    def test_no_external_lab_site_anywhere(self):
        """课程卡片零外链；esp-labs-web / pages.dev 全页零出现（署名区块已按需求删除）。"""
        for token in ("esp-labs-web", "pages.dev"):
            self.assertEqual(SRC.count(token), 0, f"页面仍含外部实验室引用 {token}")
        # 实验区与课程卡片内不得出现任何外链
        self.assertNotIn("esp-labs-web", self.seg)

    def test_heading_mentions_46(self):
        self.assertIn("46 个能跟着做的 ESP32 实验", self.seg)

    def test_lesson_titles_translated_in_all_languages(self):
        """46 课标题与副标题在 9 种语言里都要有译文。

        融合版不再用 LBWHOLE 整块译文，改为 TreeWalker 逐节点查 t 字典
        （MULTI[lang].t 优先，回退英文基础字典），所以这里按条核对。
        """
        i18n = get_i18n()
        base = i18n["t"]                      # 英文基础字典（ET）
        multi = get_multi(i18n) or {}
        items = re.findall(
            r'<span class="lab-id">\d+</span><span class="lab-body">'
            r'<b>([^<]+)</b><span class="lab-goal">([^<]+)</span>', self.seg)
        self.assertEqual(len(items), 46, "实验区课程条数不是 46")
        self.assertGreaterEqual(len(multi), 7, "MULTI 语言字典不足 7 种")
        miss = []
        cjk = re.compile(r"[\u4e00-\u9fff]")
        for lang, obj in multi.items():
            # 运行时按 MULTI[lang].t 优先、ET 兜底取词
            d = obj.get("t", {})
            for title, goal in items:
                for s in (html_mod.unescape(title).strip(), html_mod.unescape(goal).strip()):
                    # 不含中文的标签（I²C · SSD1306 / Wi-Fi · MQTT 等）本身就是各语言通用写法，
                    # TreeWalker 不会去翻它们，这里也不要求有词条
                    if not cjk.search(s):
                        continue
                    if not d.get(s) and not base.get(s):
                        miss.append((lang, s))
        self.assertEqual(miss, [], f"这些语言缺课程译文: {miss[:6]}")


def get_multi(i18n=None):
    """提取 window.I18N.MULTI（9 语言字典）；不存在时返回 None。"""
    key = "window.I18N.MULTI = "
    i = SRC.find(key)
    if i < 0:
        return None
    i += len(key)
    depth, in_str, esc = 0, False, False
    for k in range(i, len(SRC)):
        c = SRC[k]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
            continue
        if c == '"':
            in_str = True
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return json.loads(SRC[i:k + 1])
    return None


class TestLabSupport(unittest.TestCase):
    """子站的支持弹层（lab/index.html）。

    子站是 100vh 应用外壳，塞不下长页面区块，所以同一套内容做成了弹层，
    由页脚「支持这个项目」打开。文案与主站 #support 同源，但子站的 i18n 是
    「中文原文当键 + data-i18n 换 textContent」，带 <b> 的两条改走
    data-i18n-html（innerHTML），否则加粗会被抹平。
    """

    @classmethod
    def setUpClass(cls):
        cls.src = LAB.read_text(encoding="utf-8")
        i = cls.src.index("window.I18N = ") + len("window.I18N = ")
        cls.base, _ = json.JSONDecoder().raw_decode(cls.src[i:])
        j = cls.src.index("window.I18N.MULTI = ") + len("window.I18N.MULTI = ")
        cls.multi, _ = json.JSONDecoder().raw_decode(cls.src[j:])
        # 支持弹层的词条是追加式 Object.assign，单独从源码里解出来合并
        pat = re.compile(r'Object\.assign\(window\.I18N(?:\.MULTI\["([^"]+)"\])?\.t,\s*')
        for m in pat.finditer(cls.src):
            obj, _ = json.JSONDecoder().raw_decode(cls.src[m.end():])
            if m.group(1) is None:
                cls.base["t"].update(obj)
            else:
                cls.multi.setdefault(m.group(1), {}).setdefault("t", {}).update(obj)
        a = cls.src.index('id="supOvl"')
        b = cls.src.index('<footer id="labFoot">')
        cls.seg = cls.src[a:b]

    def test_modal_markup(self):
        self.assertIn('role="dialog"', self.seg)
        self.assertIn('aria-modal="true"', self.seg)
        self.assertIn('id="supOvl" hidden', self.src, "弹层默认应收起")
        self.assertIn('id="supOpen"', self.src, "页脚缺少打开弹层的入口")
        self.assertIn('class="sup-head"', self.seg, "标题与关闭按钮应在同一条吸顶行")

    def test_footer_link_falls_back_to_main_site(self):
        """脚本没跑时仍是普通链接，跳主站 #support，不会变成死按钮。"""
        m = re.search(r'<a id="supOpen"[^>]*href="([^"]+)"', self.src)
        self.assertIsNotNone(m)
        self.assertEqual(m.group(1), "https://esp32.ydtgo.top/#support")
        self.assertIn('e.preventDefault()', self.src)

    def test_every_key_translated(self):
        keys = set(re.findall(r'data-i18n="([^"]+)"', self.seg))
        keys |= set(re.findall(r'data-i18n-html="([^"]+)"', self.seg))
        keys |= set(re.findall(r'data-i18n-aria="([^"]+)"', self.seg))
        self.assertGreaterEqual(len(keys), 15, f"弹层词条只剩 {len(keys)} 条？")
        miss_en = [k for k in keys if k not in self.base["t"]]
        self.assertEqual(miss_en, [], f"缺英文：{miss_en}")
        for lg in ("zh-TW", "ja", "ko", "es", "pt", "fr", "ru"):
            miss = [k for k in keys if k not in self.multi[lg]["t"]]
            self.assertEqual(miss, [], f"{lg} 缺译文（会回落成中文）：{miss}")

    def test_qr_and_links(self):
        seg = self.seg
        self.assertIn('class="sup-qr"', seg)
        self.assertRegex(seg, r'src="data:image/png;base64,[A-Za-z0-9+/=]{1000,}"')
        for url in ("github.com/oracis/esp32-handbook", "github.com/oracis/esp32-handbook/discussions",
                    "ko-fi.com/robinzhou"):
            self.assertIn(url, seg, f"弹层缺少链接 {url}")

    def test_inline_tags_not_flattened(self):
        """带 <b> 的条目必须走 innerHTML，否则 applyStatic 的 textContent 会抹平标签。"""
        self.assertIn('document.querySelectorAll("[data-i18n-html]")', self.src)
        self.assertEqual(self.seg.count("data-i18n-html="), 2)

    def test_back_to_top_button(self):
        """弹层内回顶按钮：默认收起、只按面板 scrollTop 判定、点击平滑滚回顶部。

        判据必须是 .sup-panel 的 scrollTop（弹层自己滚），不是 document 的滚动静止值；
        否则长页面滚到底再开弹层，按钮会一进来就亮着。
        """
        self.assertRegex(self.seg, r'id="supTop"[^>]*\bhidden\b', "按钮应默认收起")
        self.assertIn('class="sup-top"', self.seg)
        self.assertIn('data-i18n-aria="回到顶部"', self.seg, "回顶按钮缺 aria 键（9 语种要靠它）")
        self.assertRegex(self.src, r'\.sup-top\[hidden\]\{display:none\}')
        self.assertRegex(self.src, r'panel\.scrollTop\s*>\s*180')
        self.assertIn("panel.scrollTo({ top: 0", self.src)
        self.assertIn("prefers-reduced-motion: reduce", self.src, "应尊重系统的减少动效")
        # 位置按面板矩形算，断点变化后面板宽高变了也对得上
        self.assertIn("getBoundingClientRect()", self.src)

    def test_sticky_head_covers_padding_band(self):
        """滚动容器带 padding 时 sticky 只贴到 padding 内边缘，顶部那条会漏出内容。

        实测（390 宽）：panel.top=12、head.top=33，差 21px ≈ padding-top。
        所以 .sup-head 需要一个 -26px / -20px 的伪元素把这条补成面板底色。
        """
        self.assertRegex(self.src, r'\.sup-head::before\{[^}]*top:-26px[^}]*height:26px[^}]*background:var\(--panel\)')
        self.assertRegex(self.src, r'\.sup-head::before\{left:-16px;right:-16px;top:-20px;height:20px\}',
                         "≤560 断点的 padding 是 20/16，伪元素数值要跟着改")

    def test_header_support_entry(self):
        """顶栏「支持」入口与页脚同开一个弹层，且保留 href 作无 JS 回退。"""
        m = re.search(r'<a class="sup-entry" id="supOpenTop"[^>]*>', self.src)
        self.assertIsNotNone(m, "顶栏缺少支持入口")
        tag = m.group(0)
        self.assertIn('data-sup-open', tag)
        self.assertIn('href="https://esp32.ydtgo.top/#support"', tag)
        self.assertIn('data-i18n-aria="支持这个项目"', tag)
        # 两个入口共用一套绑定，关掉后焦点要回到点开的那个
        self.assertIn('querySelectorAll("[data-sup-open]")', self.src)
        self.assertIn("lastTrigger", self.src)
        # 页脚那条也必须挂同一个钩子，否则把 footer 入口悄悄打死
        self.assertRegex(self.src, r'<a id="supOpen"[^>]*data-sup-open')

    def test_header_support_keys_translated(self):
        """顶栏新增的 3 个键（支持 / 课程 / 工作台）9 语齐全。"""
        keys = ["支持", "课程", "工作台"]
        miss = [k for k in keys if k not in self.base["t"]]
        self.assertEqual(miss, [], f"缺英文：{miss}")
        for lg in ("zh-TW", "ja", "ko", "es", "pt", "fr", "ru"):
            miss = [k for k in keys if k not in self.multi[lg]["t"]]
            self.assertEqual(miss, [], f"{lg} 缺译文（会回落成中文）：{miss}")

    def test_header_compresses_before_scrolling(self):
        """顶栏压缩梯度：≤860 丢 logo 副标、≤620 丢语言名、≤560 换短标签。

        修复前 pt@320 溢出 204px；且 ≤860 是 `overflow-x:auto`，本身就让顶栏横向滚，
        顺带把语言下拉裁掉（overflow-x 非 visible 时 overflow-y 计算成 auto）。
        """
        self.assertRegex(self.src, r'@media\(max-width:860px\)\{[^@]*overflow:visible')
        # 副标在 760 才收：761–860 是平板宽度，放得下就留着
        self.assertRegex(self.src, r'@media\(max-width:760px\)\{[^@]*\.logo>span\{display:none\}')
        self.assertNotRegex(self.src, r'@media\(max-width:860px\)\{[^@]*\.logo>span\{display:none\}')
        # 「支持」的文字不再按断点死收：默认只留图标，脚本量到有空间再加 .se-fit 放回文字
        # （ru「Поддержать」在 780 放不下，zh/en/ja/ko/es/fr 放得下，写死断点做不到）
        self.assertRegex(self.src, r'@media\(max-width:860px\)\{[^@]*\.sup-entry \.se-txt\{display:none\}')
        self.assertIn('header.se-fit .sup-entry{width:auto;padding:0 10px}', self.src)
        self.assertIn('header.se-fit .sup-entry .se-txt{display:inline}', self.src)
        self.assertIn("window.__fitSup = fit", self.src)
        self.assertIn("if (window.__fitSup) window.__fitSup();", self.src)  # 切语言后要重量
        self.assertRegex(self.src, r'#langBtn \.lname\{display:none\}')
        self.assertIn('.modeSw .m-short{display:none}', self.src)
        self.assertRegex(self.src, r'@media\(max-width:560px\)\{[^@]*\.modeSw \.m-long\{display:none\}')
        # 模式按钮的 aria 仍是全称，短标签只影响视觉
        self.assertRegex(self.src, r'data-mode="course"[^>]*aria-label="零基础课程"')
        self.assertRegex(self.src, r'data-mode="wb"[^>]*aria-label="进阶工作台"')

    def test_wide_header_degrades_before_overflow(self):
        """861–1440 的满配顶栏：空间不够时按「统计末项 → 整条统计 → pill → 支持文字」逐级撤。

        以前这一段从来没测过：861 一上来就是满配（pill + 统计 + 支持文字），ru@861 溢出
        153px，语言按钮直接被推出屏幕；而统计条是 flex-shrink:1，被挤时只会自己裁掉半行
        字（「12 可点部」），既不溢出也不报错，所以溢出判定必须把「被挤」也算进去。

        末项「原创内容」是三个数字里唯一没有信息量的，先单独撤它（多留一档），整条撤是
        最后手段——46 课 / 12 可点部件 才是有效信息。
        """
        self.assertRegex(self.src, r'<span class="hs-last" data-i18n="原创内容">')
        self.assertRegex(self.src, r'header\.se-lastoff \.hstat \.hs-last\{display:none\}')
        self.assertRegex(self.src, r'header\.se-nostat \.hstat\{display:none\}')
        self.assertRegex(self.src, r'header\.se-nopill \.pill\{display:none\}')
        self.assertRegex(self.src, r'header\.se-nostat \.sup-entry\{margin-left:auto\}')
        self.assertIn('var steps = ["se-lastoff", "se-nostat", "se-nopill", "se-compact"]', self.src)
        # 阶梯里 se-lastoff 必须排第一，否则整条统计会先被撤，这一档等于没用上
        self.assertIn('["se-lastoff", "se-nostat"', self.src)
        self.assertIn("function squeezed()", self.src, "统计被挤也算溢出，否则 861–1000 会带着半截统计硬撑")
        # pill 会折行：ja@861 实测折成 4 行 122px，塞进 54px 的顶栏里会压到正文上
        self.assertRegex(self.src, r'\.pill\{[^}]*white-space:nowrap')

    def test_lesson_strip_scrollbar_is_thin(self):
        """课程条是 46 节排成 9117px 的横向条，9px 的系统滚动条像条灰带子压在标签下面。"""
        self.assertRegex(self.src, r'aside::-webkit-scrollbar\{height:5px\}')
        self.assertRegex(self.src, r'aside::-webkit-scrollbar-button\{display:none')
        self.assertRegex(self.src, r'aside::-webkit-scrollbar-thumb\{background:#cbd4e0')
        # Chrome 一旦看到标准 scrollbar-width 就忽略 ::-webkit-scrollbar，退回系统细条
        # （Windows 上还带一对小箭头，比原来更丑），所以 aside 规则里一个字都不能写
        m = re.search(r'\n  aside\{[^}]*\}', self.src)
        self.assertIsNotNone(m)
        self.assertNotIn("scrollbar-width", m.group(0))
        self.assertIn("@supports (-moz-appearance:none)", self.src, "Firefox 要另一条路给细条")
        # 右缘渐隐 26px：提示后面还有 41 节，而不是硬切掉半个字
        self.assertRegex(self.src, r'aside\{[^}]*mask-image:linear-gradient\(to right,#000 calc\(100% - 26px\),transparent\)')

    def test_legend_separator_spacing(self):
        """图例「板载 LED · GPIO2」的间隔号两侧要有空格，和「电源灯 · 常亮」统一。"""
        self.assertNotIn("LED·GPIO2", self.src, "还有没加空格的 · GPIO2")
        n = self.src.count("板载 LED · GPIO2")
        self.assertGreaterEqual(n, 10, f"图例键只剩 {n} 处（9 语种键 + 标记 + 中文原文）")
        for lg in ("zh-TW", "ja", "ko", "es", "pt", "fr", "ru"):
            self.assertIn("板载 LED · GPIO2", self.multi[lg]["t"], f"{lg} 的图例键没跟着改（会回落成中文）")


class TestHtmlSanity(unittest.TestCase):
    def test_tag_balance(self):
        p = parse_stack()
        self.assertEqual(p.unclosed, [], f"未闭合标签: {set(p.unclosed)}")

    def test_no_leftovers(self):
        for pat in (r"TODO", r"FIXME", r"Lorem ipsum", r"\{\{", r"PLACEHOLDER_"):
            self.assertIsNone(re.search(pat, SRC), f"残留 {pat}")

    def test_no_debug_output(self):
        self.assertNotIn("console.log(", SRC.replace("/*", "").replace("*/", ""),
                         "不应残留 console.log")

    def test_no_inline_event_handlers(self):
        bad = re.findall(r'\son(click|error|load)="', SRC)
        self.assertEqual(bad, [], "不应有内联事件处理器（CSP 友好）")

    def test_viewport_meta(self):
        self.assertTrue(re.search(r'<meta name="viewport" content="[^"]*width=device-width', SRC))


class TestScriptSyntax(unittest.TestCase):
    """node --check 逐块校验 JS 语法（node 缺失则 SKIP）。"""

    def setUp(self):
        self.node = shutil.which("node")

    def test_scripts_compile(self):
        if not self.node:
            self.skipTest("node 不可用")
        blocks = script_blocks()
        self.assertGreaterEqual(len(blocks), 3,
                                "融合版 3 段脚本：i18n 基础字典 / MULTI 8 语言 / 交互")
        with tempfile.TemporaryDirectory() as td:
            for i, b in enumerate(blocks):
                p = Path(td) / f"s{i}.js"
                p.write_text(b, encoding="utf-8")
                r = subprocess.run([self.node, "--check", str(p)],
                                   capture_output=True, text=True)
                self.assertEqual(r.returncode, 0,
                                 f"script#{i} 语法错误: {r.stderr[:300]}")

    def test_i18n_is_valid_json(self):
        get_i18n()  # json.loads 抛错即失败


# ================================================================ B. 运行时

def _run_harness():
    """跑一次 headless Chrome harness，返回 (results_dict, console_errors)。缓存。"""
    global _HARNESS_CACHE
    if _HARNESS_CACHE is not None:
        return _HARNESS_CACHE
    exe = chrome_path()
    if not exe:
        _HARNESS_CACHE = (None, None)
        return _HARNESS_CACHE
    with tempfile.TemporaryDirectory(prefix="esp32test_") as td:
        cmd = [exe, "--headless=new", "--disable-gpu",
               "--allow-file-access-from-files",
               "--enable-logging=stderr", "--v=0",
               "--no-first-run", "--no-default-browser-check",
               f"--user-data-dir={td}",
               "--virtual-time-budget=10000", "--dump-dom",
               HARNESS.as_uri()]
        r = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=180, errors="replace")
        out = r.stdout
        m = re.search(r'<div id="PROBE">(.*?)</div>', out, re.S)
        console = [ln for ln in r.stderr.splitlines()
                   if re.search(r"Uncaught|ERROR:CONSOLE", ln)]
        if not m:
            _HARNESS_CACHE = (None, console)
            return _HARNESS_CACHE
        try:
            data = json.loads(html_mod.unescape(m.group(1)))
        except json.JSONDecodeError:
            _HARNESS_CACHE = (None, console)
            return _HARNESS_CACHE
        _HARNESS_CACHE = (data, console)
        return _HARNESS_CACHE


_HARNESS_CACHE = None


_LAB_HEAD_CACHE = None


def _run_lab_head():
    """量子站顶栏在 9 语言 × 5 宽度下是否横向溢出。

    一个 iframe 反复改宽度 + 切语言，比开 45 个窗口快得多。修复前最差是
    pt@320 溢出 204px（`overflow-x:auto` 把它藏成「可以横向滚」，实际用户看到的是
    语言按钮被推出屏幕、下拉被裁掉）。
    """
    global _LAB_HEAD_CACHE
    if _LAB_HEAD_CACHE is not None:
        return _LAB_HEAD_CACHE
    exe = chrome_path()
    if not exe:
        _LAB_HEAD_CACHE = None
        return None
    langs = ["zh", "en", "zh-TW", "ja", "ko", "es", "pt", "fr", "ru"]
    # 861 起是桌面满配（pill + 统计都在），这一段以前没测，ru/pt 会把语言按钮顶出屏幕
    widths = [320, 390, 560, 780, 860, 861, 900, 1000, 1180, 1440]
    cases = [[w, lg] for w in widths for lg in langs]
    page = """<!doctype html><meta charset="utf-8">
<style>html,body{margin:0}iframe{border:0;display:block;width:320px;height:600px}
#PROBE{position:fixed;left:-9999px}</style>
<iframe id="f" src="__SRC__"></iframe><div id="PROBE">pending</div>
<script>
var cases=__CASES__, res=[], i=0, f=document.getElementById('f');
function step(){
  if(i>=cases.length){ document.getElementById('PROBE').textContent='J='+JSON.stringify(res); return; }
  var w=cases[i][0], lg=cases[i][1]; i++;
  f.style.width=w+'px';
  var d=f.contentDocument;
  var b=d.querySelector("#langMenu [data-lang='"+lg+"']");
  if(b) b.dispatchEvent(new MouseEvent('click',{bubbles:true}));
  setTimeout(function(){
    var h=d.querySelector('header');
    var tt=d.querySelector('.sup-entry .se-txt'), pl=d.querySelector('.pill');
    var hs=d.querySelector('.hstat'), kids=hs?[].slice.call(hs.children).filter(function(c){
      return c.getBoundingClientRect().width>0; }):[];
    res.push({w:w,lang:lg,sw:h.scrollWidth,cw:h.clientWidth,over:h.scrollWidth-h.clientWidth,
              cls:h.className,txt:tt?Math.round(tt.getBoundingClientRect().width):-1,
              pillH:pl?Math.round(pl.getBoundingClientRect().height):0,
              hsN:kids.length,hsTxt:kids.map(function(c){return c.textContent.trim();}).join('|')});
    step();
  }, 250);
}
f.onload=function(){ setTimeout(step, 500); };
</script>"""
    page = page.replace("__SRC__", LAB.as_uri()).replace("__CASES__", json.dumps(cases))
    with tempfile.TemporaryDirectory(prefix="esp32labhead_") as td:
        p = os.path.join(td, "p.html")
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(page)
        cmd = [exe, "--headless=new", "--disable-gpu", "--hide-scrollbars",
               "--allow-file-access-from-files", "--no-first-run",
               "--user-data-dir=" + os.path.join(td, "ud"),
               "--virtual-time-budget=30000", "--dump-dom",
               "file:///" + p.replace("\\", "/")]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=300, errors="replace")
        m = re.search(r'<div id="PROBE">(.*?)</div>', r.stdout, re.S)
        if not m or "J=" not in m.group(1):
            _LAB_HEAD_CACHE = []
            return _LAB_HEAD_CACHE
        _LAB_HEAD_CACHE = json.loads(html_mod.unescape(m.group(1)).split("J=", 1)[1])
        return _LAB_HEAD_CACHE


def _run_langtest():
    """?langtest 自检：逐语言切换，title 回读 LANGS JSON。缓存。"""
    global _LANG_CACHE
    if _LANG_CACHE is not None:
        return _LANG_CACHE
    exe = chrome_path()
    if not exe:
        _LANG_CACHE = None
        return None
    with tempfile.TemporaryDirectory(prefix="esp32lang_") as td:
        cmd = [exe, "--headless=new", "--disable-gpu",
               f"--user-data-dir={td}", "--virtual-time-budget=6000",
               "--dump-dom", SITE.as_uri() + "?langtest"]
        r = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=120, errors="replace")
        m = re.search(r'data-langtest="([^"]*)"', r.stdout)
        if not m:
            _LANG_CACHE = None
            return None
        _LANG_CACHE = json.loads(html_mod.unescape(m.group(1).split(" ", 1)[1]))
        return _LANG_CACHE


_LANG_CACHE = None


@unittest.skipUnless(chrome_path(), "本机无 Chrome，跳过运行时测试")
class TestRuntime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.R, cls.console = _run_harness()

    def _skip_if_no_results(self):
        if self.R is None:
            self.skipTest("harness 未产出 PROBE（Chrome 失败或 JSON 解析失败）")

    def test_harness_completed(self):
        self._skip_if_no_results()
        self.assertGreater(len(self.R.get("checks", {})), 15, "harness 步骤未全部执行")

    def test_no_js_errors(self):
        self._skip_if_no_results()
        self.assertEqual(self.R["js_errors"], [], f"页面 JS 异常: {self.R['js_errors']}")
        self.assertEqual(self.console or [], [],
                         f"Chrome 控制台错误: {(self.console or [])[:3]}")

    def test_lang_restore_from_localstorage(self):
        self._skip_if_no_results()
        c = self.R["checks"]
        self.assertTrue(c.get("storage_readback"), "localStorage 写入/读回失败")
        self.assertTrue(c.get("restore_en"), "预置 esp32-lang=en 后未恢复英文")
        self.assertTrue(c.get("restore_title_en"), "恢复英文后 <title> 不是英文")

    def test_switch_back_to_zh(self):
        self._skip_if_no_results()
        c = self.R["checks"]
        self.assertTrue(c.get("switch_back_zh"))
        self.assertTrue(c.get("title_zh"))

    def test_all_l10n_keys_have_en_blocks_runtime(self):
        self._skip_if_no_results()
        self.assertTrue(self.R["checks"].get("all_l10n_in_b"),
                        f"缺块翻译: {self.R['lists'].get('missing_block_keys')}")

    def test_en_residue(self):
        """切英文后页面里不应再有中文（语言菜单的原生语言名、9 语言说明那句除外）。"""
        self._skip_if_no_results()
        self.assertTrue(self.R["checks"].get("en_no_residue"),
                        f"英文下仍有中文: {self.R['lists'].get('en_residue')}")
        self.assertGreater(self.R["counts"].get("en_cjk_nodes", 0), 0,
                           "没数到任何中文节点，残留检测可能失效")

    def test_anchors_resolve_runtime(self):
        self._skip_if_no_results()
        self.assertTrue(self.R["checks"].get("anchors_ok"),
                        f"死锚点: {self.R['lists'].get('dead_anchors')}")

    def test_structure_runtime(self):
        self._skip_if_no_results()
        self.assertEqual(self.R["counts"].get("h1"), 1)
        self.assertEqual(self.R["counts"].get("sections"), len(EXPECT_SECTIONS))

    def test_no_horizontal_overflow(self):
        self._skip_if_no_results()
        self.assertLessEqual(self.R["counts"].get("overflow_390", 9999), 395,
                             "390px 视口横向溢出")
        self.assertLessEqual(self.R["counts"].get("overflow_1280", 9999), 1285,
                             "1280px 视口横向溢出")

    def test_wizard_decisions(self):
        self._skip_if_no_results()
        c = self.R["checks"]
        self.assertTrue(c.get("wz_learn"), "决策器 learn 应推荐 S3 N16R8")
        self.assertTrue(c.get("wz_mass_trap"), "量产路径应给走量提示")
        self.assertTrue(c.get("wz_battery_h2"), "电池场景应推 H2 并说明蓝牙情况")
        self.assertTrue(c.get("wz_bigdisp_p4"), "大屏应推 P4 且提示无射频")

    def test_wizard_result_is_localized(self):
        """#wzOut 由脚本 innerHTML 拼出，不在 TreeWalker 收录范围，
        必须单独查 I18N.WZ；否则非中文语言下会蹦出中文。"""
        self._skip_if_no_results()
        c, counts = self.R["checks"], self.R["counts"]
        self.assertTrue(c.get("wz_zh_baseline"), "中文下应有「第一块板」「走量提示」")
        self.assertTrue(c.get("wz_no_zh_left"),
                        "切到其它语言后结果面板仍有简体中文：%s"
                        % (self.R["lists"].get("wz_zh_left"),))
        self.assertTrue(c.get("wz_en_kw"), "英文结果缺「First board」「Volume note」")
        self.assertTrue(c.get("wz_ja_kw"), "日文结果缺「最初のボード」")
        self.assertTrue(c.get("wz_ru_kw"), "俄文结果缺「Первая плата」")
        self.assertTrue(c.get("wz_tw_kw"), "繁中结果缺「第一塊板」")
        self.assertTrue(c.get("wz_back_zh"), "切回简中后面板未恢复中文")
        self.assertIn("ESP32-S3", counts.get("wz_en_text", ""),
                      "切语言后面板应保留已选结果（芯片名）")

    def test_chip_filter(self):
        self._skip_if_no_results()
        c = self.R["counts"]
        self.assertEqual(c.get("chip_rows"), 11)
        self.assertEqual(c.get("chip_all_visible"), 11)
        self.assertLess(c.get("chip_c_visible", 99), 11)
        self.assertTrue(self.R["checks"].get("chip_filter_c"))
        self.assertTrue(self.R["checks"].get("chip_filter_reset"))

    def test_video_filter(self):
        self._skip_if_no_results()
        self.assertEqual(self.R["counts"].get("vid_cards"), 10)
        self.assertTrue(self.R["checks"].get("vid_filter_idf"))
        self.assertTrue(self.R["checks"].get("vid_filter_changed"), "idf 筛选后可见数应减少")
        self.assertTrue(self.R["checks"].get("vid_filter_reset"))
    def test_res_search_and_filter(self):
        self._skip_if_no_results()
        self.assertEqual(self.R["counts"].get("res_items"), 26)
        self.assertTrue(self.R["checks"].get("res_search_hit"))
        self.assertTrue(self.R["checks"].get("res_search_miss"))
        self.assertTrue(self.R["checks"].get("res_filter_tool"))

    def test_buy_filter(self):
        self._skip_if_no_results()
        self.assertTrue(self.R["checks"].get("buy_filter_sensor"))
        self.assertTrue(self.R["checks"].get("buy_filter_reset"))

    def test_copy_button(self):
        self._skip_if_no_results()
        self.assertTrue(self.R["checks"].get("copy_button"),
                        f"复制按钮点击后状态异常: {self.R['lists'].get('copy_btn_text')}")

    def test_en_translation_sample(self):
        self._skip_if_no_results()
        c = self.R["checks"]
        self.assertTrue(c.get("en_doc_lang"))
        self.assertTrue(c.get("en_ai_sub_no_cjk"), "切英文后 #ai 简介仍含中文")

    def test_i18n_dict_sizes_runtime(self):
        self._skip_if_no_results()
        self.assertGreater(self.R["counts"].get("i18n_t", 0), 100)
        # b 只剩 data-l10n 块译文，数量等于块数
        self.assertGreaterEqual(self.R["counts"].get("i18n_b", 0), 30)

    def test_no_dead_i18n_keys(self):
        """死词条清理后卡死为 0：t 键必须对得上浏览器里的真实文本节点，
        且 9 种语言对页面上每个中文节点都要有译文（不许回落到中文）。"""
        self._skip_if_no_results()
        counts = self.R["counts"]
        self.assertEqual(counts.get("dead_t"), 0,
                         "t 字典里有页面上不存在的键: %s"
                         % [k[:18] for k in self.R["lists"].get("dead_t", [])[:6]])
        cov = counts.get("missing_by_lang") or {}
        self.assertTrue(cov, "harness 未回报各语言缺译数")
        bad = {lg: n for lg, n in cov.items() if n}
        self.assertEqual(bad, {}, "这些语言的文本节点没有译文，会回落成中文: %s" % bad)

    def test_nav_fits_without_scrolling(self):
        """顶栏在 960–1280px、9 种语言下都不许出现横向滚动或被裁切。

        原断点 900px 只够覆盖到 900：901–1199 之间单行放不下（日语需 864px、
        俄语 784px），.nav-links 靠 overflow-x 滚动，最右的「支持」要拖才看得到。
        """
        self._skip_if_no_results()
        self.assertEqual(self.R["counts"].get("nav_cases"), 45, "应覆盖 9 语言 × 5 宽度")
        self.assertTrue(self.R["checks"].get("nav_no_scroll"),
                        "顶栏在某些语言/宽度下仍需横向滚动或被裁：%s"
                        % (self.R["lists"].get("nav_bad"),))

    def test_narrow_no_horizontal_overflow(self):
        """320 / 375 / 900px 下页面不许横向滚动（译文最长的 5 个语种）。

        修复前 ru@375 文档宽 482px（视口 360），三处源头：
        - `.notes3` 三列在 ≤900 没并成一列，每列 ~120px 顶不住俄语长词；
        - 金额列 `.tot` 定宽 84/110px 且 nowrap，译文最长 185–200px；
        - `.vid-d` 里 `GPIO/EXTI/UART/Timer/LEDC/IIC/SPI/LCD/ADC` 这类无空格长 token。

        320 那一档盯的是 ≤380 窄机规则：长标识符（`esp_wifi_set_ps(WIFI_PS_NONE)`）
        与斜杠串会把 `1fr` 列的 min-content 顶到 240–300px，只有
        `overflow-wrap:anywhere` 能压下去；视频卡 92px 缩略图栏改单列。
        """
        self._skip_if_no_results()
        self.assertEqual(self.R["counts"].get("narrow_cases"), 15,
                         "应覆盖 5 语言 × 3 宽度")
        self.assertTrue(self.R["checks"].get("narrow_no_overflow"),
                        "窄屏仍要横向滚动：%s（实测 scrollWidth/clientWidth：%s）"
                        % (self.R["lists"].get("narrow_bad"),
                           self.R["lists"].get("narrow_widths")))

    def test_label_not_glued_to_text(self):
        """粗体标签与后面的正文之间不许粘连（拉丁语系）。

        源文件写的是中文 `难点：</b>开机直接进面板`，中文不需要空格；换成葡语后
        就成了 `Desafio:Arrancar diretamente no painel`。`apply()` 按「上一个节点
        以拉丁/数字/冒号句号结尾 + 下一个节点以拉丁/数字开头 → 补一个空格」处理，
        中日韩两侧是汉字/假名/全角标点时自然不触发。
        """
        self._skip_if_no_results()
        self.assertEqual(self.R["counts"].get("glue_cases"), 5,
                         "应覆盖 5 种拉丁语系")
        self.assertTrue(self.R["checks"].get("no_label_glue"),
                        "标签与正文粘连：%s" % (self.R["lists"].get("glue_bad"),))

    def test_copy_button_label_localized(self):
        """复制按钮的「已复制」原来是脚本里写死的中文，切英文后点一次就变回中文。"""
        self._skip_if_no_results()
        self.assertTrue(self.R["checks"].get("copy_label_localized"),
                        "英文下复制按钮标签仍是中文：%r"
                        % self.R["counts"].get("copy_label_en"))
        self.assertNotIn("textContent = '\u5df2\u590d\u5236'", SRC,
                         "脚本里还有写死的「已复制」，应改查 I18N.WZ")


class TestLabHeaderRuntime(unittest.TestCase):
    """子站顶栏 9 语言 × 5 宽度不许横向溢出（加了「支持」入口之后更紧）。

    这不是纯静态能守住的：modeSw 的宽度随译文长度变（`Banco de trabalho avançado`
    334px vs `零基础课程` 165px），只有真跑一遍才知道哪一档被挤爆。
    """

    @classmethod
    def setUpClass(cls):
        cls.R = _run_lab_head()

    def test_probe_ran(self):
        if not self.R:
            self.skipTest("headless Chrome 未产出结果")
        self.assertEqual(len(self.R), 90, "应覆盖 9 语言 × 10 宽度")

    def test_header_never_overflows(self):
        if not self.R:
            self.skipTest("headless Chrome 未产出结果")
        bad = [(x["w"], x["lang"], x["over"]) for x in self.R if x["over"] > 0]
        self.assertEqual(bad, [], f"顶栏仍要横向滚（宽/语言/超出px）：{bad}")

    def test_support_label_back_on_tablet(self):
        """平板宽度（761–860）能放下就把「支持」文字放回来，放不下才只留图标。

        以前 ≤860 一律只留 30px 图标，是因为 ru「Поддержать」带文字时 780 会溢出 37px；
        但 zh/en/ja/ko/es/fr 在 780 明明放得下。现在由脚本实测决定。
        """
        if not self.R:
            self.skipTest("headless Chrome 未产出结果")
        d = {(x["w"], x["lang"]): x for x in self.R}
        for lg in ("zh", "en", "ja", "ko", "es", "fr"):
            self.assertGreater(d[(780, lg)]["txt"], 0, f"{lg}@780 放得下文字却没放")
            self.assertEqual(d[(780, lg)]["cls"].strip(), "se-fit", f"{lg}@780 应带 se-fit")
        # ru 在这个宽度确实放不下（实测带文字溢出 37px），留图标是对的
        self.assertEqual(d[(780, "ru")]["txt"], 0, "ru@780 不该放文字")

    def test_pill_never_wraps(self):
        """「脚本化仿真 · 非真编译」不许折行：顶栏只有 54px，两行就会压到正文上。"""
        if not self.R:
            self.skipTest("headless Chrome 未产出结果")
        bad = [(x["w"], x["lang"], x["pillH"]) for x in self.R if x.get("pillH", 0) > 34]
        self.assertEqual(bad, [], f"pill 折行了（宽/语言/高度）：{bad}")

    def test_stats_keep_two_items_before_dropping_all(self):
        """空间不够时先只撤「原创内容」，剩下两格照样显示，别整条撤。

        以前 1000–1440 这一段整条统计会一起消失（es@1440 差 200+px 直接全撤），
        但「46 课 / 12 可点部件」才是有效信息，末项那句口号没什么用。
        """
        if not self.R:
            self.skipTest("headless Chrome 未产出结果")
        saved = [x for x in self.R if "se-lastoff" in x["cls"] and "se-nostat" not in x["cls"]]
        self.assertGreaterEqual(len(saved), 3,
                                f"没有一条用例停在「只撤末项」这档，等于白加（{[(x['w'], x['lang'], x['cls']) for x in self.R if 'se-lastoff' in x['cls']]}）")
        for x in saved:
            self.assertEqual(x["hsN"], 2, f"{x['w']}@{x['lang']} 撤了末项却只剩 {x['hsN']} 格")
            self.assertNotIn("原创内容", x["hsTxt"], f"{x['w']}@{x['lang']} 末项没被撤掉")
        # 整条撤掉的用例里，统计真的不可见（不是还留着半条）
        gone = [x for x in self.R if "se-nostat" in x["cls"]]
        self.assertEqual([(x["w"], x["lang"]) for x in gone if x["hsN"]],
                         [], "标了 se-nostat 却还有统计格可见")


# ================================================================ C. 在线

class TestLive(unittest.TestCase):
    """--live 或 ALIYUN_LIVE=1 时启用。全部只读。"""

    @classmethod
    def setUpClass(cls):
        if not (LIVE := "--live" in sys.argv or os.environ.get("ALIYUN_LIVE") == "1"):
            raise unittest.SkipTest("跳过在线冒烟（加 --live 启用）")
        import requests
        cls.sess = requests.Session()
        cls.sess.trust_env = False  # 绕过本地代理污染
        r = cls.sess.get(LIVE_URL, timeout=60)
        cls.resp = r

    def test_https_200(self):
        self.assertEqual(self.resp.status_code, 200)
        self.assertIn("text/html", self.resp.headers.get("Content-Type", ""))

    def test_bytes_match_local(self):
        self.assertEqual(len(self.resp.content), SITE.stat().st_size,
                         "线上字节数与本地不一致——站点未重新部署？")

    def test_content_markers(self):
        body = self.resp.text
        for marker in ("大模型 Agent", "采购清单", "data-l10n", "langSw"):
            self.assertIn(marker, body)

    def test_live_l10n_count(self):
        self.assertEqual(len(re.findall(r'data-l10n="', self.resp.text)),
                         len(re.findall(r'data-l10n="', SRC)),
                         "线上 data-l10n 数量与本地不一致")


class TestMultiLang(unittest.TestCase):
    """9 语言运行时自检：标题、正文块、语言集合。"""

    def setUp(self):
        self.R = _run_langtest()
        if self.R is None:
            self.skipTest("?langtest 未产出 LANGS 结果")

    def test_nine_language_codes(self):
        self.assertEqual([x[0] for x in self.R],
                         ["zh-CN", "en", "zh-TW", "ja", "ko", "es", "pt", "fr", "ru"])

    def test_titles_translated(self):
        bad = [x[0] for x in self.R
               if x[0] != "zh-CN" and (not x[1] or x[1].startswith("ESP32 全景手册"))]
        self.assertEqual(bad, [], f"未翻译的标题: {bad}")

    def test_blocks_no_cjk_residue(self):
        # 日语正文用汉字、繁体本身是汉字，只看拉丁/谚文/西里尔语言是否还夹中文
        CJK = re.compile(r"[\u4e00-\u9fff]")
        bad = [x[0] for x in self.R
               if x[0] not in ("zh-CN", "zh-TW", "ja") and x[2] and CJK.search(x[2])]
        self.assertEqual(bad, [], f"非中文语言仍有中文正文: {bad}")


if __name__ == "__main__":
    unittest.main(verbosity=2, argv=[sys.argv[0]])
