#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 lab/index.html 的 LESSONS 重写主站 #lab-stage 的 46 课目录。

当前主站使用 TreeWalker 多语言方案，课程中文节点由现有 I18N 字典统一翻译；
因此本脚本只更新中文区块，不再寻找已废弃的 #labs / LBWHOLE / SIMCARD 结构。
用法：python tools/labs_section.py
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "index.html"
LAB = ROOT / "lab" / "index.html"

TRACKS = [
    ("入门与基础", "工具链、点灯、按键、串口", "01", "10"),
    ("显示与通信", "SPI/I²C 屏幕、HTTP、WebSocket、MQTT、BLE", "11", "18"),
    ("传感与执行", "蜂鸣器、舵机、超声波、温湿度、红外、触摸", "19", "24"),
    ("系统与进阶", "millis、FreeRTOS、NVS、OTA、看门狗、综合项目", "25", "30"),
    ("RFID 与 NFC", "13.56 MHz、MIFARE、防冲突、写卡、门禁", "31", "38"),
    ("声音与音频", "I2S 麦克风、分贝、录音、FFT、功放、变声", "39", "46"),
]


def grab_lessons():
    s = LAB.read_text(encoding="utf-8")
    i = s.index("const LESSONS = [")
    j = s.index("\n];", i)
    seg = s[i:j]
    out = []
    pat = re.compile(
        r'id:(\d+),\s*no:"([^"]+)",\s*title:"([^"]+)",\s*meta:"([^"]+)",\s*group:"([^"]+)"')
    for m in pat.finditer(seg):
        out.append({"id": int(m.group(1)), "no": m.group(2), "title": m.group(3),
                    "meta": m.group(4), "group": m.group(5)})
    return out


def card_html(L):
    return ('<a class="lab-item" href="https://lab.ydtgo.top/#/lessons/%s" target="_blank" rel="noopener">'
            '<span class="lab-id">%s</span><span class="lab-body"><b>%s</b>'
            '<span class="lab-goal">%s</span></span><span class="lab-arrow">→</span></a>'
            % (L["no"], L["no"], L["title"], L["meta"]))


def build_inner(lessons):
    h = ['<h2 id="lab">动手实验台：46 个能跟着做的 ESP32 实验</h2>',
         '<p class="sec-sub">上面是「怎么选、怎么学」，这里是「直接上手做」。46 课全部跑在<b>我们自己的虚拟实验室</b>里（lab.ydtgo.top）：接线、可复制代码、串口输出、时间轴仿真和真 3D 开发板都在浏览器里，点任一课直接进对应实验，<b>不出站、零外链</b>。课程与仿真均为本站原创，主题编排参考过开源项目 ESP32 Labs（MIT）。</p>',
         '<div class="lab-hint">前提硬件：一块 ESP32 开发板 + 一根 USB-C <b>数据线</b>。前 10 课只需板子；显示与通信要加 ST7789/SSD1306 屏；RFID 8 课要 MFRC522 + MIFARE 卡；声音 8 课要 INMP441 麦克风 + MAX98357A 功放。</div>',
         '<div class="lab-tracks">']
    for name, td, lo, hi in TRACKS:
        items = [L for L in lessons if lo <= L["no"] <= hi]
        h.append('  <div class="lab-track">')
        h.append('    <div class="lab-track-head"><div><b>%s</b><span class="lab-td">%s</span></div>'
                 '<span class="lab-count">%d 课</span></div>' % (name, td, len(items)))
        h.append('    <div class="lab-list">')
        for L in items:
            h.append("      " + card_html(L))
        h.append('    </div>')
        h.append('  </div>')
    h.append('</div>')
    h.append('<p class="sec-sub" style="margin-top:14px">站内支持 9 种语言：简体中文 · English · 繁體中文 · 日本語 · 한국어 · Español · Português · Français · Русский，在实验室顶栏切换。</p>')
    return "\n".join(h) + "\n"


def main():
    lessons = grab_lessons()
    if len(lessons) != 46:
        print("课程数不是 46，实际 %d，停止" % len(lessons))
        return 1

    s = SITE.read_text(encoding="utf-8")
    m = re.search(r'<section\b[^>]*\bid="lab-stage"[^>]*>', s)
    if not m:
        raise SystemExit("主站找不到 #lab-stage 区块")
    start = m.end()
    end = s.index("</section>", start)
    seg = s[start:end]
    tail_at = seg.find('<p class="lab-more">')
    if tail_at < 0:
        raise SystemExit("#lab-stage 找不到 .lab-more，拒绝覆盖尾部入口卡")
    tail = seg[tail_at:]
    section = s[:start] + "\n" + build_inner(lessons) + tail + s[end:]
    SITE.write_text(section, encoding="utf-8", newline="")
    print("主站实验区已重写：%d 课 / 页面 %d 字节" % (len(lessons), len(section.encode())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
