#!/usr/bin/env python3
"""把 3D 模块与工作台解释器打包成 IIFE 并内联进单文件 lab/index.html。

两个模块的 marker 必须是互不嵌套的兄弟节点。旧版本曾把 WORKBENCH marker 嵌在
BOARD3D marker 内，导致单独运行 build_3d.py 时工作台 bundle 被整段删除。
本脚本会先清除所有旧模块块，再按固定顺序重新插入，顺便修复这种历史嵌套。
用法：python tools/build_all.py
"""
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGE = HERE.parent / "index.html"
ESBUILD = HERE / "node_modules" / ".bin" / (
    "esbuild.cmd" if (HERE / "node_modules/.bin/esbuild.cmd").exists() else "esbuild")

MODULES = [
    ("board3d.js", "_board3d.bundle.js", "<!-- BOARD3D_BUNDLE:START -->", "<!-- BOARD3D_BUNDLE:END -->",
     "window.Board3D"),
    ("workbench.js", "_wb.bundle.js", "<!-- WORKBENCH_BUNDLE:START -->", "<!-- WORKBENCH_BUNDLE:END -->",
     "window.Workbench"),
]


def bundle(src_name, out_name, probe):
    out = HERE / out_name
    cmd = [str(ESBUILD), str(HERE / src_name), "--bundle", "--minify", "--format=iife",
           "--target=es2020", f"--outfile={out}", "--log-level=warning"]
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=str(HERE))
    if r.returncode:
        raise SystemExit(f"esbuild {src_name} failed: {r.stderr[:800]}")
    js = out.read_text(encoding="utf-8")
    if probe not in js:
        raise SystemExit(f"{src_name}: bundle missing {probe}")
    return re.sub(r"</script", r"<\\/script", js, flags=re.I)


def strip_module(src, start, end):
    """删除一个模块的旧块；若 marker 嵌套，也会连同内层一起清掉。"""
    while start in src or end in src:
        a = src.find(start)
        b = src.find(end)
        if a < 0 or b < 0 or b < a:
            raise SystemExit(f"模块 marker 不配对：{start} / {end}")
        src = src[:a] + src[b + len(end):]
    return src


def main():
    src = PAGE.read_text(encoding="utf-8")
    blocks = []
    for src_name, out_name, start, end, probe in MODULES:
        js = bundle(src_name, out_name, probe)
        src = strip_module(src, start, end)
        blocks.append(start + "\n<script>\n" + js + "\n</script>\n" + end)
        print(f"{src_name}: rebuilt, {len(js.encode())} bytes JS")

    # 旧页面把两个 bundle 放在第一段可执行 script 前；保持这个位置，语义最稳定。
    marker = "<script>"
    i = src.find(marker)
    if i < 0:
        i = src.rfind("</body>")
        if i < 0:
            raise SystemExit("页面找不到 script 或 </body>，无法插入 bundle")
    # 固定插入点两侧的换行数量，保证重复构建字节级幂等。
    prefix = src[:i].rstrip("\n")
    suffix = src[i:].lstrip("\n")
    src = prefix + "\n" + "\n".join(blocks) + "\n" + suffix

    # 结构守卫：两个 marker 各出现一次，且 BOARD3D 整段必须在 WORKBENCH 之前结束。
    for _src_name, _out_name, start, end, _probe in MODULES:
        if src.count(start) != 1 or src.count(end) != 1:
            raise SystemExit(f"重建后 marker 数量异常：{start}")
    if not (src.index(MODULES[0][3]) < src.index(MODULES[1][2])):
        raise SystemExit("重建后 bundle marker 仍然嵌套或顺序错误")

    PAGE.write_text(src, encoding="utf-8", newline="")
    print(f"page {PAGE.stat().st_size} bytes; bundle markers normalized")


if __name__ == "__main__":
    main()
