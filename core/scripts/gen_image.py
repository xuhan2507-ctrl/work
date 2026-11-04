# -*- coding: utf-8 -*-
"""gen_image.py — 通过 OpenAI 兼容接口生图（默认复用 Codex 里配好的中转站）

跟 Swift AI 平台的母资产流程**无关**：那个走平台 UI（会建素材主表）。
这个只是本地调 /v1/images/generations，用来快速出图、做原型、或批量生成草稿。

用法：
    python gen_image.py --prompt "一只坐在窗台上的橘猫，午后阳光"
    python gen_image.py --prompt "..." --size 1024x1536 --quality high --out cat.png
    python gen_image.py --prompt "..." --n 3 --out-dir ./out
    python gen_image.py --list-models

密钥来源（优先级从高到低）：
    1. --api-key 参数
    2. 环境变量 OCTOKEN_API_KEY / OPENAI_API_KEY
    3. ~/.codex/config.toml 里的 experimental_bearer_token（Codex 已配好的）
**不要把密钥写进这个文件，也不要提交到仓库。**

尺寸：gpt-image-2 支持任意边为 16 倍数、单边 ≤3840；常用 1024x1024 / 1024x1536 / 1536x1024。
质量：low / medium / high / auto（部分上游还支持 xhigh、max，不支持会报参数错误，降到 high 试）。
"""
import argparse
import base64
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

try:
    import httpx
except ImportError:
    httpx = None

CODEX_CONFIG = os.path.expanduser("~/.codex/config.toml")
DEFAULT_BASE = "https://octoken.com.cn/v1"
DEFAULT_MODEL = "gpt-image-2"


def _from_codex_config():
    """从 Codex 的 config.toml 取 base_url 和 token"""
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


def resolve(args):
    base = args.base_url or os.environ.get("OCTOKEN_BASE_URL")
    token = args.api_key or os.environ.get("OCTOKEN_API_KEY") or os.environ.get("OPENAI_API_KEY")
    if not (base and token):
        cfg_base, cfg_token = _from_codex_config()
        base = base or cfg_base
        token = token or cfg_token
    base = (base or DEFAULT_BASE).rstrip("/")
    if not token:
        raise SystemExit(
            "没找到 API key。三种给法：\n"
            "  1) --api-key sk-xxx\n"
            "  2) set OCTOKEN_API_KEY=sk-xxx   （PowerShell: $env:OCTOKEN_API_KEY=\"sk-xxx\"）\n"
            "  3) 先让 Codex 配好供应商（~/.codex/config.toml 里已有 token）"
        )
    return base, token


def http_get(url, headers, timeout=30):
    if httpx:
        r = httpx.get(url, headers=headers, timeout=timeout, follow_redirects=True)
        return r.status_code, r.text
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


def http_post_json(url, headers, payload, timeout=300):
    body = json.dumps(payload).encode("utf-8")
    if httpx:
        r = httpx.post(url, headers=headers, content=body, timeout=timeout, follow_redirects=True)
        return r.status_code, r.text
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


def list_models(base, token):
    code, text = http_get(base + "/models", {"Authorization": "Bearer " + token})
    if code != 200:
        print("拉模型列表失败 HTTP %s\n%s" % (code, text[:400]))
        return
    try:
        ids = [m.get("id") for m in (json.loads(text).get("data") or [])]
    except ValueError:
        print("返回不是 JSON：%s" % text[:400])
        return
    img = [
        i for i in ids
        if i and re.search(r"image|dall[-_]?e|flux|seedream|nano[-_ ]?banana|imagen", i, re.I)
    ]
    print("共 %d 个模型，其中疑似生图：%d 个" % (len(ids), len(img)))
    for i in img:
        print("  " + i)
    if not img:
        print("  （没找到生图模型，试试 --model 手动指定）")


def save_image(item, out_path, out_dir, idx):
    if not out_path:
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, "img_%s_%d.png" % (time.strftime("%Y%m%d_%H%M%S"), idx))
    b64 = item.get("b64_json")
    if b64:
        raw = base64.b64decode(b64)
        with open(out_path, "wb") as f:
            f.write(raw)
        return out_path, len(raw)
    url = item.get("url")
    if url:
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=120) as resp:
            raw = resp.read()
        with open(out_path, "wb") as f:
            f.write(raw)
        return out_path, len(raw)
    return None, 0


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    ap = argparse.ArgumentParser(description="OpenAI 兼容接口生图")
    ap.add_argument("--prompt", help="提示词")
    ap.add_argument("--prompt-file", help="从 txt/md 读提示词（长提示词用这个，避免命令行截断）")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--size", default="1024x1024")
    ap.add_argument("--quality", default="auto", help="low / medium / high / auto")
    ap.add_argument("--n", type=int, default=1)
    ap.add_argument("--out", help="单张输出的文件路径")
    ap.add_argument("--out-dir", default=r"D:\work\_ai_images", help="多张输出的目录（默认 D 盘）")
    ap.add_argument("--base-url", help="覆盖 base_url，如 https://xxx/v1")
    ap.add_argument("--api-key", help="直接给 key（会出现在命令行历史里，不推荐）")
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--list-models", action="store_true", help="只列模型，不生图")
    args = ap.parse_args()

    base, token = resolve(args)

    if args.list_models:
        list_models(base, token)
        return

    if args.prompt_file:
        with open(args.prompt_file, encoding="utf-8") as f:
            args.prompt = f.read().strip()

    if not args.prompt:
        raise SystemExit("需要 --prompt 或 --prompt-file，或者加 --list-models 只看模型列表")

    payload = {
        "model": args.model,
        "prompt": args.prompt,
        "size": args.size,
        "n": max(1, args.n),
    }
    if args.quality and args.quality != "auto":
        payload["quality"] = args.quality

    print("POST %s/images/generations" % base)
    print("  model=%s size=%s n=%d quality=%s" % (args.model, args.size, payload["n"], args.quality))
    t0 = time.time()
    code, text = http_post_json(
        base + "/images/generations",
        {"Authorization": "Bearer " + token, "Content-Type": "application/json"},
        payload,
        timeout=args.timeout,
    )
    cost = time.time() - t0

    if code != 200:
        print("\n失败 HTTP %s（耗时 %.1fs）" % (code, cost))
        print(text[:800])
        if code == 400 and "size" in text.lower():
            print("\n提示：这个 size 上游不支持，试试 --size 1024x1024")
        if code == 400 and "quality" in text.lower():
            print("\n提示：这个 quality 档位不支持，试试 --quality high 或去掉")
        if code in (401, 403):
            print("\n提示：key 无效或没权限，检查 --api-key / 环境变量")
        if code == 404:
            print("\n提示：这个中转站可能没开 /v1/images/generations")
        raise SystemExit(1)

    try:
        data = json.loads(text)
    except ValueError:
        print("返回不是 JSON：%s" % text[:400])
        raise SystemExit(1)

    items = data.get("data") or []
    if not items:
        print("返回里没有 data：%s" % text[:400])
        raise SystemExit(1)

    print("\n成功（耗时 %.1fs），共 %d 张" % (cost, len(items)))
    for i, item in enumerate(items, 1):
        path, size = save_image(item, args.out if len(items) == 1 else None, args.out_dir, i)
        if path:
            print("  [%d] %s  %.1f KB" % (i, os.path.abspath(path), size / 1024))
            if item.get("revised_prompt"):
                print("      revised: %s" % item["revised_prompt"][:160])
        else:
            print("  [%d] 返回里既没有 b64_json 也没有 url" % i)


if __name__ == "__main__":
    main()
