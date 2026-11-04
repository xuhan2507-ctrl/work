# -*- coding: utf-8 -*-
"""imagegen_mcp.py — 给 Codex 用的生图 MCP 服务（stdio）

链路：Codex → 本进程 → octoken /v1/images/generations → 图存本地 → 返回路径
MCP 只做转接，真正出图的是中转站的 gpt-image-2，扣的是该账户余额。

启动方式由 Codex 负责（stdio），不要手动跑。
配置写在 Codex 的 config.toml：

    [mcp_servers.imagegen]
    command = "<python.exe 绝对路径>"
    args = ["<本文件绝对路径>"]
    startup_timeout_sec = 120

密钥来源（优先级从高到低）：
    1. 环境变量 OCTOKEN_API_KEY / OPENAI_API_KEY
    2. ~/.codex/config.toml 里的 experimental_bearer_token（跟随当前供应商）
    3. 同文件的 base_url（跟随当前供应商）

⚠️ 本进程的 stdout 是 MCP 协议通道，任何 print() 必须走 stderr。
"""
import base64
import json
import os
import re
import sys
import tempfile
import time

import httpx
from mcp.server.mcpserver import MCPServer

CODEX_CONFIG = os.path.expanduser("~/.codex/config.toml")
DEFAULT_BASE = "https://octoken.com.cn/v1"
DEFAULT_MODEL = "gpt-image-2"
DEFAULT_OUT = r"D:\work\_ai_images"
FALLBACK_OUT = os.path.join(os.path.expanduser("~"), "Pictures", "codex-images")
MAX_N = 4


def log(msg):
    # stdout 归 MCP 协议所有，日志只能走 stderr
    print("[imagegen] " + str(msg), file=sys.stderr, flush=True)


def read_codex_config():
    base, token = None, None
    if not os.path.exists(CODEX_CONFIG):
        return base, token
    try:
        with open(CODEX_CONFIG, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return base, token
    m = re.search(r'base_url\s*=\s*"([^"]+)"', text)
    if m:
        base = m.group(1)
    m = re.search(r'experimental_bearer_token\s*=\s*"([^"]+)"', text)
    if m:
        token = m.group(1)
    return base, token


def endpoint():
    base = os.environ.get("OCTOKEN_BASE_URL")
    token = os.environ.get("OCTOKEN_API_KEY") or os.environ.get("OPENAI_API_KEY")
    if not (base and token):
        cfg_base, cfg_token = read_codex_config()
        base = base or cfg_base
        token = token or cfg_token
    base = (base or DEFAULT_BASE).rstrip("/")
    if not token:
        raise RuntimeError(
            "没找到 API key：环境变量 OCTOKEN_API_KEY 未设置，"
            "且 ~/.codex/config.toml 里没有 experimental_bearer_token"
        )
    return base, token


def _writable(path):
    try:
        os.makedirs(path, exist_ok=True)
        probe = os.path.join(path, ".write_test")
        with open(probe, "w") as f:
            f.write("ok")
        os.remove(probe)
        return True
    except OSError:
        return False


def pick_dir(out_dir):
    """优先 D 盘；D 盘不可用才回退（C 盘 Pictures → 系统临时目录）"""
    target = (out_dir or "").strip() or DEFAULT_OUT
    for cand in (target, FALLBACK_OUT, os.path.join(tempfile.gettempdir(), "codex-images")):
        if _writable(cand):
            if os.path.normcase(os.path.abspath(cand)) != os.path.normcase(os.path.abspath(target)):
                log("写不进 %s，回退到 %s" % (target, cand))
            return cand
    raise RuntimeError("找不到可写的输出目录：%s" % target)


def save_one(item, target_dir, idx):
    name = "img_%s_%d.png" % (time.strftime("%Y%m%d_%H%M%S"), idx)
    path = os.path.join(target_dir, name)
    b64 = item.get("b64_json")
    if b64:
        raw = base64.b64decode(b64)
        with open(path, "wb") as f:
            f.write(raw)
        return path, len(raw)
    url = item.get("url")
    if url:
        with httpx.Client(timeout=180, follow_redirects=True) as c:
            r = c.get(url)
            r.raise_for_status()
            with open(path, "wb") as f:
                f.write(r.content)
        return path, len(r.content)
    return None, 0


mcp = MCPServer(
    name="imagegen",
    instructions=(
        "生图工具。用户要画图、出图、生成图片、做原型图时调用 generate_image。"
        "图片会保存到本地磁盘，工具返回文件绝对路径，不会把图片内容塞进对话。"
    ),
)


@mcp.tool(
    description=(
        "用 gpt-image-2 生成图片并保存到本地，返回保存路径。"
        "适合：原型图、配图、草稿、参考图。"
        "prompt 用中文或英文描述画面；size 形如 1024x1024 / 1024x1536 / 1536x1024；"
        "quality 取 low/medium/high/auto（low 最省，high 最细）；n 最多 %d 张。" % MAX_N
    )
)
async def generate_image(
    prompt: str,
    size: str = "1024x1024",
    quality: str = "auto",
    n: int = 1,
    out_dir: str = "",
) -> str:
    base, token = endpoint()
    count = max(1, min(MAX_N, int(n or 1)))
    payload = {"model": DEFAULT_MODEL, "prompt": prompt, "size": size, "n": count}
    if quality and quality != "auto":
        payload["quality"] = quality

    log("POST %s/images/generations n=%d size=%s q=%s" % (base, count, size, quality))
    t0 = time.time()
    try:
        async with httpx.AsyncClient(timeout=300, follow_redirects=True) as c:
            r = await c.post(
                base + "/images/generations",
                headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
                json=payload,
            )
    except Exception as e:
        return json.dumps({"ok": False, "error": "请求异常：%s" % e,
                           "hint": "检查网络、代理，或 base_url 是否可访问"}, ensure_ascii=False)

    elapsed = round(time.time() - t0, 1)

    if r.status_code != 200:
        body = r.text[:600]
        hint = ""
        low = body.lower()
        if r.status_code == 400 and "size" in low:
            hint = "这个尺寸上游不支持，改用 1024x1024"
        elif r.status_code == 400 and "quality" in low:
            hint = "这个质量档位不支持，改用 high 或 auto"
        elif r.status_code in (401, 403):
            hint = "key 无效或无权限，检查 config.toml 里的 token"
        elif r.status_code == 404:
            hint = "该站可能没开 /v1/images/generations"
        elif r.status_code == 429:
            hint = "限流或额度不足，等一会儿再试"
        return json.dumps({"ok": False, "status": r.status_code, "error": body, "hint": hint},
                          ensure_ascii=False)

    try:
        data = r.json()
    except ValueError:
        return json.dumps({"ok": False, "error": "返回不是 JSON：%s" % r.text[:300]},
                          ensure_ascii=False)

    items = data.get("data") or []
    if not items:
        return json.dumps({"ok": False, "error": "返回里没有 data：%s" % r.text[:300]},
                          ensure_ascii=False)

    target = pick_dir(out_dir)
    saved = []
    for i, item in enumerate(items, 1):
        path, size_bytes = save_one(item, target, i)
        if path:
            saved.append({"path": os.path.abspath(path), "kb": round(size_bytes / 1024, 1)})
            log("saved %s (%.1f KB)" % (path, size_bytes / 1024))

    if not saved:
        return json.dumps({"ok": False, "error": "返回里既没有 b64_json 也没有 url"},
                          ensure_ascii=False)

    return json.dumps({
        "ok": True,
        "model": DEFAULT_MODEL,
        "provider": re.sub(r"^https?://([^/]+).*$", r"\1", base),
        "elapsed_sec": elapsed,
        "images": saved,
    }, ensure_ascii=False)


@mcp.tool(description="列出当前中转站可用的生图模型，用来确认配置是否指向了正确的服务。")
async def list_image_models() -> str:
    try:
        base, token = endpoint()
    except Exception as e:
        return json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False)
    try:
        async with httpx.AsyncClient(timeout=60, follow_redirects=True) as c:
            r = await c.get(base + "/models", headers={"Authorization": "Bearer " + token})
    except Exception as e:
        return json.dumps({"ok": False, "error": "请求异常：%s" % e}, ensure_ascii=False)

    if r.status_code != 200:
        return json.dumps({"ok": False, "status": r.status_code, "error": r.text[:400]},
                          ensure_ascii=False)
    try:
        ids = [m.get("id") for m in (r.json().get("data") or [])]
    except ValueError:
        return json.dumps({"ok": False, "error": "返回不是 JSON"}, ensure_ascii=False)

    image_models = [
        i for i in ids
        if i and re.search(r"image|dall[-_]?e|flux|seedream|nano[-_ ]?banana|imagen", i, re.I)
    ]
    return json.dumps({
        "ok": True,
        "provider": re.sub(r"^https?://([^/]+).*$", r"\1", base),
        "total": len(ids),
        "image_models": image_models,
    }, ensure_ascii=False)


if __name__ == "__main__":
    log("starting, config=%s" % CODEX_CONFIG)
    mcp.run(transport="stdio")
