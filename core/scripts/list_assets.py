# -*- coding: utf-8 -*-
"""
列出项目资产。默认按类型过滤，输出 id / 名称 / 封面 URL。

用法：
    python list_assets.py --type character
    python list_assets.py --type prop --grep 戒
    python list_assets.py --type audio --profile changsheng
    python list_assets.py --type scene --json out.json

注意：pageSize 必须 <=12，否则接口返回空（见 rules R9）。本脚本自动翻页。
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from swift_client import SwiftClient, load_config  # noqa

TYPES = ['character', 'prop', 'scene', 'audio']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--type', required=True, choices=TYPES)
    ap.add_argument('--grep', help='只看名称包含该字符串的')
    ap.add_argument('--json', help='把结果写成 JSON 文件')
    ap.add_argument('--profile')
    args = ap.parse_args()

    cfg = load_config(profile=args.profile)
    c = SwiftClient(cfg)

    if args.type == 'audio':
        # 音频走专用接口，asset/list 里 voiceFileUrl 是 null
        rows = c.list_audio()
        if not rows:
            rows = c.list_assets('audio')
    else:
        rows = c.list_assets(args.type)

    if args.grep:
        rows = [r for r in rows if args.grep in (r.get('assetName') or '')]

    print('共 %d 条（assetType=%s, project=%s）' % (len(rows), args.type, c.project_id))
    print('%-22s %-30s %s' % ('id', 'name', 'coverUrl'))
    for r in rows:
        url = r.get('coverUrl') or r.get('fileUrl') or r.get('url') or ''
        print('%-22s %-30s %s' % (str(r.get('id')), (r.get('assetName') or '')[:30], url[:110]))

    if args.json:
        with open(args.json, 'w', encoding='utf-8') as f:
            json.dump(rows, f, ensure_ascii=False, indent=1)
        print('\nsaved ->', args.json)


if __name__ == '__main__':
    main()
