# -*- coding: utf-8 -*-
"""test_imagegen_mcp.py — 自检 imagegen MCP 是否可用

默认只调 list_image_models（不花钱）。加 --gen 才真正生成一张图。

用法：
    python test_imagegen_mcp.py
    python test_imagegen_mcp.py --gen
"""
import argparse
import asyncio
import json
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

PY = sys.executable
SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "imagegen_mcp.py")


async def run(do_gen, prompt):
    params = StdioServerParameters(command=PY, args=[SCRIPT])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as s:
            init = await s.initialize()
            info = getattr(init, "server_info", None)
            print("服务已启动:", getattr(info, "name", "?"))

            tools = await s.list_tools()
            names = [t.name for t in tools.tools]
            print("工具列表:", names)

            print("\n--- list_image_models ---")
            res = await s.call_tool("list_image_models", {})
            for c in res.content:
                text = getattr(c, "text", str(c))
                print(text)
                try:
                    data = json.loads(text)
                    if not data.get("ok"):
                        print("!! 失败，检查 key 与 base_url")
                        return 2
                    if "gpt-image-2" not in (data.get("image_models") or []):
                        print("!! 没看到 gpt-image-2，上游可能换了模型名")
                except ValueError:
                    pass

            if do_gen:
                print("\n--- generate_image（会消耗额度） ---")
                res = await s.call_tool("generate_image", {
                    "prompt": prompt,
                    "size": "1024x1024",
                    "quality": "low",
                    "n": 1,
                })
                for c in res.content:
                    print(getattr(c, "text", str(c)))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gen", action="store_true", help="真正生成一张图（会花钱）")
    ap.add_argument("--prompt", default="一只戴围巾的柯基犬趴在雪地里，写实摄影")
    args = ap.parse_args()
    if not os.path.exists(SCRIPT):
        raise SystemExit("找不到 imagegen_mcp.py：%s" % SCRIPT)
    sys.exit(asyncio.run(run(args.gen, args.prompt)))


if __name__ == "__main__":
    main()
