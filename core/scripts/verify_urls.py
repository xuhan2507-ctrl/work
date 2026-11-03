# -*- coding: utf-8 -*-
"""
检查画布里所有绑定 URL 是否还能访问。

背景：曾经有一批节点绑的图片 URL 被截断（缺扩展名/哈希尾段），
      接口 200、节点正常、但画面里图不显示。肉眼看不出来，只能 HEAD 验证。

用法：
    python verify_urls.py
    python verify_urls.py --profile changsheng --only EP21
"""
import argparse
import os
import sys
import urllib.request
import urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from swift_client import SwiftClient, load_config, video_nodes  # noqa


def head(url, timeout=20):
    req = urllib.request.Request(url, method='HEAD')
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.headers.get('Content-Length')
    except urllib.error.HTTPError as e:
        return e.code, None
    except Exception as e:
        return 'ERR:%s' % type(e).__name__, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--profile')
    ap.add_argument('--only', help='只查名字包含该字符串的节点')
    args = ap.parse_args()

    cfg = load_config(profile=args.profile)
    c = SwiftClient(cfg)
    meta, canvas = c.get_canvas()
    nodes = video_nodes(canvas)

    cache = {}
    bad = 0
    checked = 0

    for n in nodes:
        nd = n.get('data') or {}
        nm = nd.get('name') or '(未命名)'
        if args.only and args.only not in nm:
            continue
        p = nd.get('params') or {}
        items = [('图', it) for it in (p.get('imageList') or [])] + \
                [('音', it) for it in (p.get('audioList') or [])]
        for kind, it in items:
            url = it.get('url') or ''
            if url not in cache:
                cache[url] = head(url)
                checked += 1
            status, size = cache[url]
            ok = status == 200
            if not ok:
                bad += 1
            print('%-4s %-24s %s %-6s %s' % (
                kind, nm[:24], 'OK ' if ok else 'BAD', status, url[:100]))

    print('')
    print('检查 %d 个节点，去重后 %d 个 URL，其中 %d 个不可访问'
          % (len(nodes), checked, bad))
    print('FLAGS: %s' % ('OK' if bad == 0 else 'HAS_BROKEN_URL'))


if __name__ == '__main__':
    main()
