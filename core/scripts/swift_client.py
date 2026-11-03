# -*- coding: utf-8 -*-
"""
Swift AI 平台客户端（可移植版）

设计原则
  1. 不写死任何绝对路径。配置从 config.json / 环境变量 / ~/.swiftai/config.json 读
  2. token 有三种来源，按优先级自动选：环境变量 > 文件 > 浏览器登录态 > 手动粘贴
  3. httpx 有就用，没有就退回标准库 urllib，保证新机器不装包也能跑

用法见 core/scripts/README.md
"""
import json
import os
import sys
import time
import shutil
import tempfile
import urllib.request
import urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))


# ---------------------------------------------------------------- 配置

def _config_paths():
    return [
        os.path.join(HERE, 'config.json'),
        os.path.join(REPO_ROOT, 'config.json'),
        os.path.expanduser('~/.swiftai/config.json'),
    ]


def load_config(path=None, profile=None):
    """读配置。找不到就抛出清楚的错误，不要静默用默认值。"""
    paths = [path] if path else _config_paths()
    cfg = None
    for p in paths:
        if p and os.path.isfile(p):
            with open(p, 'r', encoding='utf-8') as f:
                cfg = json.load(f)
            cfg['_from'] = p
            break
    if cfg is None:
        raise SystemExit(
            '找不到配置文件。请先做这一步：\n'
            '  复制 core/scripts/config.example.json 为 core/scripts/config.json\n'
            '  然后把 project_id / canvas_id 改成你要操作的项目\n'
            '查找过这些位置：\n  ' + '\n  '.join(paths)
        )

    # 项目预设
    if profile:
        presets = cfg.get('profiles') or {}
        if profile not in presets:
            raise SystemExit('配置里没有名为 %r 的 profile。可用的有：%s'
                             % (profile, ', '.join(presets) or '（无）'))
        cfg.update(presets[profile])
        cfg['_profile'] = profile
    return cfg


# ---------------------------------------------------------------- HTTP

def _http(method, url, headers, body=None, timeout=90):
    """优先用 httpx，没有就退回 urllib。返回 (status, text)。"""
    data = None
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode('utf-8')
    try:
        import httpx  # noqa
        with httpx.Client(timeout=timeout, follow_redirects=True) as c:
            r = c.request(method, url, headers=headers, content=data)
            return r.status_code, r.text
    except ImportError:
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, r.read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'replace')


def _has_httpx():
    try:
        import httpx  # noqa
        return True
    except ImportError:
        return False


# ---------------------------------------------------------------- token

def _find_edge():
    """自动找 msedge.exe，找不到返回 None。"""
    cands = [
        r'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
        r'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
        os.path.expanduser(
            '~/AppData/Local/Microsoft/Edge/Application/msedge.exe'),
    ]
    for p in cands:
        if os.path.isfile(p):
            return p
    return None


def token_from_browser(cfg):
    """
    从 Edge 登录态里取 token。
    要点：必须把 profile 目录**复制**到临时目录再用，不能直接用原目录
    （Edge 在跑，文件被锁）。用完立刻删。
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise RuntimeError(
            '需要 playwright 才能自动取 token。安装：\n'
            '  python -m pip install playwright -i https://pypi.tuna.tsinghua.edu.cn/simple\n'
            '  python -m playwright install msedge\n'
            '或者改用环境变量 SWIFT_TOKEN / 手动粘贴。'
        )

    src = cfg.get('edge_user_data_dir') or ''
    profile = cfg.get('edge_profile') or 'Profile 1'
    if not src or not os.path.isdir(src):
        raise RuntimeError('配置里的 edge_user_data_dir 不存在：%r' % src)

    exe = cfg.get('edge_executable') or _find_edge()
    if not exe:
        raise RuntimeError('找不到 msedge.exe。请在 config.json 里写 edge_executable。')
    print('[token] 浏览器：%s' % exe, flush=True)
    print('[token] 复制登录态（Profile: %s）…' % profile, flush=True)

    tmp = tempfile.mkdtemp(prefix='swift_profile_')
    try:
        # 只复制登录态相关的目录，跳过缓存与被锁文件
        # （Edge 在跑的时候 Cookies / Lock 文件是锁死的，复制会抛 WinError 32）
        SKIP = shutil.ignore_patterns(
            'Cookies', 'Cookies-journal', 'Lock', 'Lockfile',
            'Cache', 'Cache2', 'Code Cache', 'GPUCache', 'Service Worker',
            'Crashpad', 'BrowserMetrics', 'Storage')

        s = os.path.join(src, 'Local State')
        if os.path.isfile(s):
            try:
                shutil.copy2(s, os.path.join(tmp, 'Local State'))
            except OSError:
                pass

        prof_src = os.path.join(src, profile)
        prof_dst = os.path.join(tmp, profile)
        os.makedirs(prof_dst, exist_ok=True)
        for sub in ['Preferences', 'Network', 'Local Storage',
                    'Session Storage', 'IndexedDB']:
            sp, dp = os.path.join(prof_src, sub), os.path.join(prof_dst, sub)
            try:
                if os.path.isdir(sp):
                    shutil.copytree(sp, dp, dirs_exist_ok=True, ignore=SKIP)
                elif os.path.isfile(sp):
                    shutil.copy2(sp, dp)
            except (OSError, shutil.Error):
                # 单个文件被锁不影响整体，跳过即可
                pass

        url = '%s/projects/%s/canvas-v3/%s' % (
            cfg['base_url'].rstrip('/'), cfg['project_id'], cfg['canvas_id'])

        print('[token] 打开画布取 token…', flush=True)
        with sync_playwright() as p:
            ctx = p.chromium.launch_persistent_context(
                user_data_dir=tmp, headless=True, executable_path=exe,
                args=['--profile-directory=%s' % profile],
                viewport={'width': 1280, 'height': 900})
            try:
                page = ctx.pages[0] if ctx.pages else ctx.new_page()
                page.goto(url, wait_until='domcontentloaded', timeout=60000)
                page.wait_for_timeout(4500)
                raw = page.evaluate("() => localStorage.getItem('ai-video-web:token')")
            finally:
                ctx.close()
        if not raw:
            raise RuntimeError('页面里没有取到 token，可能没有登录')
        print('[token] 取到了', flush=True)
        return json.loads(raw)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def get_token(cfg, allow_prompt=True):
    # 1) 环境变量
    t = os.environ.get('SWIFT_TOKEN')
    if t:
        return t.strip().strip('"')

    # 2) 本地文件（路径可写在 config 里，不会被提交）
    tf = cfg.get('token_file')
    if tf:
        if not os.path.isabs(tf):
            tf = os.path.join(REPO_ROOT, tf)
        if os.path.isfile(tf):
            with open(tf, 'r', encoding='utf-8') as f:
                return f.read().strip().strip('"')
        raise SystemExit('配置里指定了 token_file 但文件不存在：%s' % tf)

    # 3) 浏览器
    if cfg.get('edge_user_data_dir'):
        try:
            return token_from_browser(cfg)
        except Exception as e:
            print('[提示] 从浏览器取 token 失败：%s' % e, file=sys.stderr)

    # 4) 手动粘贴
    if allow_prompt and sys.stdin.isatty():
        print('请粘贴 token 后回车（浏览器 Console 里执行 '
              "copy(JSON.parse(localStorage.getItem('ai-video-web:token'))) 可直接复制）：",
              flush=True)
        t = sys.stdin.readline().strip().strip('"')
        if t:
            return t
    raise SystemExit('没有拿到 token。设置环境变量 SWIFT_TOKEN 或配置 edge_user_data_dir 后再试。')


# ---------------------------------------------------------------- 客户端

class SwiftClient:
    def __init__(self, cfg=None, token=None):
        self.cfg = cfg or load_config()
        self.base = self.cfg['base_url'].rstrip('/')
        self.project_id = str(self.cfg['project_id'])
        self.canvas_id = str(self.cfg['canvas_id'])
        self.client_id = self.cfg.get('client_id') or 'e5cd7e4891bf95d1d19206ce24a7b32e'
        self.token = token or get_token(self.cfg)
        self.headers = {
            'Authorization': 'Bearer ' + self.token,
            'clientid': self.client_id,
            'Content-Type': 'application/json',
            'Accept': 'application/json',
        }

    # -- 底层
    def call(self, method, path, body=None):
        url = self.base + path if path.startswith('/') else path
        status, text = _http(method, url, self.headers, body)
        if status == 401:
            raise SystemExit('401 未授权 —— token 过期了，重新取一个（见 START-HERE.md 第 4 步）')
        try:
            return status, json.loads(text)
        except Exception:
            return status, {'_raw': text[:2000]}

    # -- 画布
    def get_canvas(self):
        """返回 (meta, canvas_obj)。canvas_obj 已从 canvasJson 字符串解析好。"""
        status, js = self.call('GET', '/prod-api/film/canvas/%s' % self.canvas_id)
        if status != 200 or js.get('code') not in (200, '200'):
            raise SystemExit('读画布失败 status=%s resp=%s'
                             % (status, json.dumps(js, ensure_ascii=False)[:500]))
        data = js['data']
        canvas = json.loads(data['canvasJson'])
        return data, canvas

    def put_canvas(self, canvas_obj, meta=None, dry_run=False):
        """整张覆盖保存。revision 用当前值，绝不 +1。"""
        if meta is None:
            meta, _ = self.get_canvas()
        canvas_json = json.dumps(canvas_obj, ensure_ascii=False)
        body = {
            'id': str(meta['id']),
            'projectId': str(meta.get('projectId') or self.project_id),
            'canvasName': meta.get('canvasName') or '未命名画布',
            'layoutVersion': meta.get('layoutVersion') or 3,
            'revision': meta['revision'],
            'canvasJson': canvas_json,
            'nodeCount': len(canvas_obj.get('nodes') or []),
            'lastSavedAt': int(time.time() * 1000),
        }
        if dry_run:
            return 0, {'_dry_run': True, 'revision': body['revision'],
                       'nodeCount': body['nodeCount'],
                       'canvasJson_bytes': len(canvas_json.encode('utf-8'))}
        return self.call('PUT', '/prod-api/film/canvas', body)

    # -- 资产
    def list_assets(self, asset_type, page_size=12, max_pages=50):
        """page_size 必须 <=12，填大会返回空（见 rules R9）。"""
        out, page = [], 1
        total = None
        while page <= max_pages:
            q = ('/prod-api/film/asset/list?projectId=%s&assetType=%s'
                 '&pageNum=%d&pageSize=%d&orderByColumn=createTime&isAsc=desc'
                 % (self.project_id, asset_type, page, page_size))
            status, js = self.call('GET', q)
            if status != 200:
                break
            rows = js.get('rows') or (js.get('data') or {}).get('rows') or []
            if total is None:
                total = js.get('total')
            if not rows:
                break
            out.extend(rows)
            if total and len(out) >= int(total):
                break
            page += 1
        return out

    def list_audio(self):
        status, js = self.call('GET', '/prod-api/film/audio/list?projectId=%s' % self.project_id)
        return js.get('rows') or (js.get('data') or {}).get('rows') or []


# ---------------------------------------------------------------- 小工具

def video_nodes(canvas):
    return [n for n in (canvas.get('nodes') or [])
            if (n.get('data') or {}).get('action') == 'video_generate']


def ensure_out_dir(name='_dump'):
    d = os.path.join(REPO_ROOT, name)
    os.makedirs(d, exist_ok=True)
    return d


if __name__ == '__main__':
    c = SwiftClient()
    print('base    =', c.base)
    print('project =', c.project_id)
    print('canvas  =', c.canvas_id)
    print('httpx   =', _has_httpx())
    meta, cv = c.get_canvas()
    print('revision=', meta.get('revision'))
    print('nodes   =', len(cv.get('nodes') or []))
