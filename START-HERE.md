# 新机器上手（10 分钟）

换电脑之后，从这里开始。做完 5 步就能跑通读写画布。

## 这个项目依赖什么

| 依赖 | 是否必需 | 说明 |
|---|---|---|
| Python 3.10+ | 必需 | 脚本都是纯 Python，无第三方包也能读，装 `httpx` 更好 |
| `httpx` | 推荐 | `pip install httpx -i https://pypi.tuna.tsinghua.edu.cn/simple` |
| `playwright` + Edge | 可选 | 只有想「自动从浏览器登录态取 token」才需要 |
| 平台账号 | 必需 | 用户已有，不在此文件记录任何凭据 |

> 网络提示：国内直连 PyPI 很慢，务必用清华镜像（上面已带）。实测约 9 MB/s。

## 第 1 步：确认 Python

```powershell
python --version
python -c "import sys; print(sys.executable)"
```

第一条告诉你版本，第二条告诉你**实际用的是哪个 Python**。这两条不一样很常见，排查依赖装不上时先看这里。

## 第 2 步：装依赖

```powershell
python -m pip install httpx -i https://pypi.tuna.tsinghua.edu.cn/simple
```

如果只想读不想写，`httpx` 也可以省，脚本会退回 `urllib`。

## 第 3 步：建配置

把 `core/scripts/config.example.json` 复制成 `core/scripts/config.json`，填这些值：

```json
{
  "base_url": "https://swiftstorm.cn",
  "project_id": "2084833405637513217",
  "canvas_id": "1792741545373168",
  "client_id": "e5cd7e4891bf95d1d19206ce24a7b32e"
}
```

这些是**公开的标识**，不是密钥，可以放在仓库里。真正需要保密的只有 token。

## 第 4 步：拿 token（三种方式，选一种）

### 方式 A：自动从浏览器登录态读（同机最省事）

前置：本机已登录平台，且装了 `playwright`。配置里加：

```json
"edge_user_data_dir": "C:/Users/<你的用户名>/AppData/Local/Microsoft/Edge/User Data",
"edge_profile": "Profile 1"
```

脚本会**复制**一份登录态到临时目录再打开（不能直接用原目录，Edge 运行时锁文件），读完 token 立刻删临时目录。**不会修改你正在用的浏览器。**

### 方式 B：手动粘贴（换机器最可靠）

1. 浏览器打开平台并登录
2. 按 `F12` 打开开发者工具 → 切到 **Console**
3. 粘贴这一行，回车：

```javascript
copy(JSON.parse(localStorage.getItem('ai-video-web:token')))
```

`copy()` 会直接把结果放进剪贴板（不加 `JSON.parse` 会多出一层引号）。

4. 运行脚本时它会提示「请粘贴 token」，按 `Ctrl+V` 回车。

### 方式 C：存在系统环境变量里

```powershell
$env:SWIFT_TOKEN = "粘贴到这里"
```

只在当前窗口有效。想长期有效就用「系统属性 → 环境变量」新建 `SWIFT_TOKEN`。

优先级：环境变量 > 手动粘贴 > 浏览器读取。配置文件里**不要**写 token。

## 第 5 步：验证能跑

```powershell
python core/scripts/dump_canvas.py
```

期望输出类似：

```
revision   = 776
canvasName = 徐翰宇画布
nodes      = 31
video nodes= 31
saved -> _dump/canvas_776.json
```

看到 `revision` 和节点数就算通了。

## 然后再验证能写（可选，但重要）

```powershell
python core/scripts/audit_canvas.py
```

这一步只读不写，会检查节点结构有没有问题。

要验证写入链路：

```powershell
python core/scripts/put_canvas.py --dry-run
```

`--dry-run` 只做「读取 → 组装 PUT 请求体 → 打印摘要」，**不会真的发出去**。确认摘要里的 `revision` 和你刚看到的一致，再决定要不要去掉 `--dry-run`。

## 换机器最容易失败的 5 个地方

1. **路径写死**：老脚本里有 `D:/work/2026-10-23-17-51-28/...`。新机器没有这个目录。所有新脚本都从 `config.json` 读路径，不要改回硬编码。
2. **token 过期**：token 有有效期。报 401 就是过期了，重新拿一个。
3. **revision 冲突**：报「数据已被他人修改」说明你手上的 revision 是旧的。重新读一次再写，**不要把 revision 手动 +1**。
4. **代理**：平台在国内可直连。如果配了全局代理反而连不上，先 `--noproxy` 试一次。
5. **中文乱码**：`python xxx.py | Select-Object -First 20` 会让中文全变 `澶у叕`。这**不是脚本坏了**，是 PowerShell 5.1 的管道编码问题。要么不接管道，要么先 `chcp 65001`。详见 `core/scripts/README.md`。

## 确认清单

- [ ] `python --version` 有输出
- [ ] `dump_canvas.py` 能拿到 revision 和节点数
- [ ] `audit_canvas.py` 能跑完并给出结论
- [ ] 读了 `core/rules.md` 和 `core/ai-collaboration.md`
- [ ] 打开对应项目的 `STATE.md`，知道下一步做什么、什么不能碰
