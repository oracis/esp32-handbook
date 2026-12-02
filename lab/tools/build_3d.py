#!/usr/bin/env python3
"""兼容入口：安全重建 3D 与工作台 bundle。

历史版本只替换 BOARD3D marker，会把嵌套在其中的 WORKBENCH bundle 一起删掉。
现在统一委托 build_all.py，保证两个模块的 marker 始终是互不嵌套的兄弟节点。
用法：python tools/build_3d.py
"""
from build_all import main


if __name__ == "__main__":
    main()
