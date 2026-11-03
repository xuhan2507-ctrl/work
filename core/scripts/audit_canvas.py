# -*- coding: utf-8 -*-
"""
画布结构体检（只读，不改任何东西）

查这些：
  1. @图片N / @音频M 编号越界
  2. 四个顺序数组与列表长度不一致
  3. prompt 与 textList[0] 不一致
  4. 时间码不连续 / 不覆盖总时长 / 单镜头过短
  5. 标题写的时长与 settings.duration 不一致
  6. 残留的干扰块（制作备注 / 本段人物（直写模型） / 段头绑定串）
  7. 失效引用（同上 / 同前光源 / ≤25s / 定格 / 雾 / 薄膜）
  8. 节点重名、空节点
  9. 全画布的模型/比例/分辨率不一致

用法：
    python audit_canvas.py
    python audit_canvas.py --profile changsheng
    python audit_canvas.py --only "EP19"
"""
import argparse
import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from swift_client import SwiftClient, load_config, video_nodes  # noqa

# 时间码，两种写法都要认：
#   镜头1｜0.0—4.0秒｜        （EP17/EP18/EP21/EP22 风格）
#   ## 镜头1（0.0–4.5s）       （EP19/EP20 风格）
TC_RE = re.compile(
    r'(?:[（(【\[]|[｜|])\s*(\d+(?:\.\d+)?)\s*[–\-—~～]\s*(\d+(?:\.\d+)?)\s*(?:s|秒)?')
IMG_RE = re.compile(r'@图片(\d+)')
AUD_RE = re.compile(r'@音频(\d+)')
TOTAL_RE = re.compile(r'总时长[：:]\s*(\d+(?:\.\d+)?)\s*(?:s|秒)')
# 「定格」只有在这类情况下才算问题：同一句里没有被否定，且不是 1 帧定格
def find_freeze(prompt):
    for m in re.finditer('定格', prompt):
        i = m.start()
        left = prompt[max(0, i - 12):i]
        right = prompt[i:i + 5]
        if any(ch in left for ch in '禁不无防勿'):
            continue
        if re.match(r'定格\s*[1一]\s*帧', right):
            continue
        if '钩子' in prompt[max(0, i - 20):i + 5]:
            continue
        return prompt[max(0, i - 20):i + 20].replace('\n', ' ')
    return None

ALLOWED_CATEGORY = {'character', 'prop', 'scene', 'audio', 'reference', None}

BANNED = [
    ('制作备注', '残留制作备注'),
    ('审核说明', '残留审核说明'),
    ('本段人物（直写模型）', '残留「本段人物」汇总块'),
    ('【待确认】', '残留待确认标记'),
    ('同上', '失效引用「同上」'),
    ('同前光源', '失效引用「同前光源」'),
    ('≤25s', '失效引用「≤25s」'),
    ('薄膜', '「薄膜」会渲染成可见薄膜'),
    ('雾包裹', '「雾」会渲染成可见雾'),
    ('不要出现两个相同的人', '防分身负面词太笼统，需要具体写法'),
]


def check_node(n):
    """返回该节点的问题列表 [(severity, msg)]"""
    probs = []
    nd = n.get('data') or {}
    p = nd.get('params') or {}
    st = p.get('settings') or {}
    name = nd.get('name') or '(未命名)'

    prompt = p.get('prompt') or ''
    tl = p.get('textList') or []
    if not prompt.strip():
        return ['ERR [%s] 提示词为空（空节点）' % name]
    if tl and tl[0] != prompt:
        probs.append(('ERR', 'prompt 与 textList[0] 不一致（UI 读 textList）'))

    imgs = p.get('imageList') or []
    auds = p.get('audioList') or []
    iord = p.get('imageListOrder') or []
    aord = p.get('audioListOrder') or []
    mord = p.get('mixedListOrder') or []

    if len(iord) != len(imgs):
        probs.append(('ERR', 'imageListOrder 长度 %d ≠ imageList 长度 %d' % (len(iord), len(imgs))))
    if len(aord) != len(auds):
        probs.append(('ERR', 'audioListOrder 长度 %d ≠ audioList 长度 %d' % (len(aord), len(auds))))
    if mord and len(mord) != len(imgs) + len(auds):
        probs.append(('WARN', 'mixedListOrder 条目 %d ≠ 图+音 %d（可能有残留条目，绑定会错位）'
                      % (len(mord), len(imgs) + len(auds))))

    # 引用越界
    for m in IMG_RE.finditer(prompt):
        k = int(m.group(1))
        if k < 1 or k > len(imgs):
            probs.append(('ERR', '@图片%d 越界（只绑了 %d 张图）' % (k, len(imgs))))
            break
    for m in AUD_RE.finditer(prompt):
        k = int(m.group(1))
        if k < 1 or k > len(auds):
            probs.append(('ERR', '@音频%d 越界（只绑了 %d 条音频）' % (k, len(auds))))
            break

    # 时间码
    spans = [(float(a), float(b)) for a, b in TC_RE.findall(prompt)]
    dur = st.get('duration')
    if spans:
        for i, (a, b) in enumerate(spans):
            if b <= a:
                probs.append(('ERR', '镜头%d 时间码倒置 %.1f–%.1f' % (i + 1, a, b)))
            if b - a < 2.0:
                probs.append(('WARN', '镜头%d 只有 %.1fs（<2s 模型来不及演）' % (i + 1, b - a)))
        for i in range(1, len(spans)):
            if abs(spans[i][0] - spans[i - 1][1]) > 0.15:
                probs.append(('WARN', '镜头%d→%d 时间码不连续（%.1f vs %.1f）'
                              % (i, i + 1, spans[i - 1][1], spans[i][0])))
        if dur:
            last = spans[-1][1]
            if last < float(dur) - 0.6:
                probs.append(('ERR', '时间码只到 %.1fs，但 duration=%s（末尾会静止）' % (last, dur)))
            if last > float(dur) + 0.6:
                probs.append(('ERR', '时间码到 %.1fs，超出 duration=%s（会被截断）' % (last, dur)))
        if spans[0][0] > 0.6:
            probs.append(('WARN', '第一个镜头从 %.1fs 才开始' % spans[0][0]))
    else:
        probs.append(('WARN', '没有解析到镜头时间码'))

    # 标题时长 vs settings
    m = TOTAL_RE.search(prompt)
    if m and dur:
        if abs(float(m.group(1)) - float(dur)) > 0.1:
            probs.append(('ERR', '正文写总时长 %ss，但 settings.duration=%s' % (m.group(1), dur)))

    # 干扰块 / 失效引用
    for kw, why in BANNED:
        if kw in prompt:
            probs.append(('WARN', why))
    fz = find_freeze(prompt)
    if fz:
        probs.append(('WARN', '出现未否定的「定格」，可能变成静帧：…%s…' % fz))

    # 段头绑定串
    if re.search(r'^##\s*P?\d+.*[｜|]\s*@图片', prompt, flags=re.M):
        probs.append(('WARN', '段头残留绑定串（纯干扰项）'))

    # 分类
    for it in imgs:
        cat = it.get('category')
        if cat not in ALLOWED_CATEGORY:
            probs.append(('WARN', '图片 category 异常：%r' % cat))
    for it in imgs + auds:
        if not (it.get('url') or '').startswith('http'):
            probs.append(('ERR', '有绑定项 url 不是 http 开头：%r' % (it.get('url') or '')[:50]))

    return [('%s [%s] %s' % (sev, name, msg)) for sev, msg in probs]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--profile')
    ap.add_argument('--only', help='只查名字包含该字符串的节点')
    args = ap.parse_args()

    cfg = load_config(profile=args.profile)
    c = SwiftClient(cfg)
    meta, canvas = c.get_canvas()
    nodes = video_nodes(canvas)

    print('=' * 70)
    print('画布：%s   revision=%s   视频节点=%d'
          % (meta.get('canvasName'), meta.get('revision'), len(nodes)))
    print('=' * 70)

    all_probs = []
    models, ratios, resos = Counter(), Counter(), Counter()
    names = Counter()

    for n in nodes:
        nd = n.get('data') or {}
        p = nd.get('params') or {}
        st = p.get('settings') or {}
        nm = nd.get('name') or '(未命名)'
        names[nm] += 1
        models[p.get('model')] += 1
        ratios[st.get('ratio')] += 1
        resos[st.get('resolution')] += 1
        if args.only and args.only not in nm:
            continue
        all_probs.extend(check_node(n))

    # 全局一致性
    for nm, cnt in names.items():
        if cnt > 1:
            all_probs.append('ERR [画布] 节点重名 %r 出现 %d 次' % (nm, cnt))
    if len(models) > 1:
        all_probs.append('WARN [画布] 模型不统一：%s' % dict(models))
    if len(ratios) > 1:
        all_probs.append('WARN [画布] 比例不统一：%s' % dict(ratios))
    if len(resos) > 1:
        all_probs.append('WARN [画布] 分辨率不统一：%s' % dict(resos))

    errs = [p for p in all_probs if p.startswith('ERR')]
    warns = [p for p in all_probs if p.startswith('WARN')]

    print('')
    print('--- 错误（必须修）%d 条 ---' % len(errs))
    for p in errs:
        print(' ', p)
    print('')
    print('--- 警告（建议看）%d 条 ---' % len(warns))
    for p in warns:
        print(' ', p)

    print('')
    print('模型：%s' % dict(models))
    print('比例：%s   分辨率：%s' % (dict(ratios), dict(resos)))
    print('')
    print('FLAGS: %s' % ('OK' if not errs else 'HAS_ERRORS'))


if __name__ == '__main__':
    main()
