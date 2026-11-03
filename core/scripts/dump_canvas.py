# -*- coding: utf-8 -*-
"""
把画布完整导出到本地，并把每个视频节点的提示词单独存成 txt。

用法：
    python dump_canvas.py
    python dump_canvas.py --profile changsheng
    python dump_canvas.py --out my_dump

输出：
    <repo>/_dump/canvas_<revision>.json      完整画布（可用于回滚）
    <repo>/_dump/nodes/<序号>_<节点名>.txt   单个节点的提示词
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from swift_client import SwiftClient, load_config, video_nodes, ensure_out_dir  # noqa


def safe_name(s):
    s = re.sub(r'[\\/:*?"<>|\s]+', '_', s or 'unnamed')
    return s[:60]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--profile', help='config.json 里的项目预设名')
    ap.add_argument('--out', default='_dump', help='输出目录名')
    args = ap.parse_args()

    cfg = load_config(profile=args.profile)
    c = SwiftClient(cfg)
    meta, canvas = c.get_canvas()
    rev = meta.get('revision')

    out_dir = ensure_out_dir(args.out)
    full = os.path.join(out_dir, 'canvas_%s.json' % rev)
    with open(full, 'w', encoding='utf-8') as f:
        json.dump({'meta': meta, 'canvas': canvas}, f, ensure_ascii=False, indent=1)

    nodes = video_nodes(canvas)
    ndir = os.path.join(out_dir, 'nodes')
    os.makedirs(ndir, exist_ok=True)
    for old in os.listdir(ndir):
        if old.endswith('.txt'):
            os.remove(os.path.join(ndir, old))

    print('revision   =', rev)
    print('canvasName =', meta.get('canvasName'))
    print('nodes      =', len(canvas.get('nodes') or []))
    print('video nodes=', len(nodes))
    print('edges      =', len(canvas.get('edges') or []))
    print('')
    print('%-4s %-30s %-5s %-4s %-4s %-4s' % ('idx', 'name', 'dur', 'img', 'aud', 'chars'))
    for i, n in enumerate(nodes, 1):
        nd = n.get('data') or {}
        p = nd.get('params') or {}
        st = p.get('settings') or {}
        txt = p.get('prompt') or (p.get('textList') or [''])[0]
        name = nd.get('name') or 'unnamed'
        print('%-4s %-30s %-5s %-4s %-4s %-4s' % (
            i, name[:30], st.get('duration'),
            len(p.get('imageList') or []), len(p.get('audioList') or []), len(txt)))
        fn = os.path.join(ndir, '%02d_%s.txt' % (i, safe_name(name)))
        with open(fn, 'w', encoding='utf-8') as f:
            f.write('# node id: %s\n' % n.get('id'))
            f.write('# duration: %s   ratio: %s   resolution: %s\n'
                    % (st.get('duration'), st.get('ratio'), st.get('resolution')))
            f.write('# model: %s\n' % p.get('model'))
            f.write('# images: %d   audios: %d\n' % (
                len(p.get('imageList') or []), len(p.get('audioList') or [])))
            f.write('\n' + txt)

    print('')
    print('saved ->', full)
    print('prompts ->', ndir)


if __name__ == '__main__':
    main()
