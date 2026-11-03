# -*- coding: utf-8 -*-
"""
把本地一份画布 JSON 写回平台（整张覆盖）。

这是**危险操作**。默认 dry-run，必须显式加 --confirm 才真的写。

流程：
  1. dump_canvas.py 导出一份备份
  2. 在备份上改（或读一份已改好的）
  3. put_canvas.py --from <文件> --dry-run     ← 看摘要，确认 revision 对
  4. put_canvas.py --from <文件> --confirm     ← 真写
  5. 再跑 dump_canvas.py 回读验证

用法：
    python put_canvas.py --from _dump/canvas_776.json --dry-run
    python put_canvas.py --from _dump/canvas_776.json --confirm
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from swift_client import SwiftClient, load_config  # noqa


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--from', dest='src', required=True, help='本地画布 JSON')
    ap.add_argument('--dry-run', action='store_true', help='只组装，不发送（默认行为）')
    ap.add_argument('--confirm', action='store_true', help='真的写回平台')
    ap.add_argument('--profile')
    args = ap.parse_args()

    with open(args.src, 'r', encoding='utf-8') as f:
        blob = json.load(f)
    # 兼容两种格式：dump 出来的 {meta, canvas}，或者直接给 canvas 对象
    canvas = blob.get('canvas') if 'canvas' in blob else blob
    if 'nodes' not in canvas:
        raise SystemExit('这个文件里没有 nodes，不像是画布 JSON')

    cfg = load_config(profile=args.profile)
    c = SwiftClient(cfg)

    # 关键：用**平台当前**的 revision，不是文件里那个旧的
    meta_now, _ = c.get_canvas()
    stale = (blob.get('meta') or {}).get('revision')
    if stale is not None and stale != meta_now.get('revision'):
        print('[警告] 文件里的 revision=%s，平台当前 revision=%s' % (stale, meta_now.get('revision')))
        print('       会用平台当前值写入。如果别人也改过画布，你的改动可能覆盖他的。')
        print('       建议先重新 dump 一次看看差异。')

    print('目标：%s / %s' % (c.project_id, c.canvas_id))
    print('节点数：%d' % len(canvas.get('nodes') or []))
    print('edges：%d' % len(canvas.get('edges') or []))
    print('revision：%s' % meta_now.get('revision'))

    if not args.confirm:
        status, resp = c.put_canvas(canvas, meta=meta_now, dry_run=True)
        print('\n[DRY RUN] 没有发送任何东西。')
        print('组装结果：', json.dumps(resp, ensure_ascii=False))
        print('\n确认无误后加 --confirm 真正写入。')
        return

    status, resp = c.put_canvas(canvas, meta=meta_now)
    print('\nHTTP %s' % status)
    print(json.dumps(resp, ensure_ascii=False)[:500])
    if status == 200 and resp.get('code') in (200, '200'):
        print('\n写入成功。请立刻回读验证：python dump_canvas.py')
    else:
        print('\n写入失败。常见原因：revision 已被别人改动（重新 dump 再试）')


if __name__ == '__main__':
    main()
