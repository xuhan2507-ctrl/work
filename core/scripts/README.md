# 脚本说明

这些脚本的设计目标是：**换一台电脑、换一个 AI，照样能跑。**
所以没有一处写死绝对路径，所有项目标识都从 `config.json` 读。

## 先配一次

```powershell
copy config.example.json config.json
```

改 `config.json` 里的 `project_id` 和 `canvas_id`（换项目时改这里，或加一个 profile）。

`config.json` 已被 `.gitignore` 排除在仓库外，不会被提交——因为里面可能填 token 文件路径。

## 画布脚本（跟 Swift AI 平台打交道）

| 脚本 | 干什么 | 会不会写数据 |
|---|---|---|
| `swift_client.py` | 公共库，不直接跑（跑起来会做一次连通性自检） | 否 |
| `dump_canvas.py` | 导出整张画布 + 每个节点的提示词 txt | 否 |
| `audit_canvas.py` | 结构体检：引用越界、时间码、干扰块、重名 | 否 |
| `verify_urls.py` | 逐个 HEAD 检查绑定的图/音 URL 是否还能访问 | 否 |
| `list_assets.py` | 列资产（角色/道具/场景/音频），自动翻页 | 否 |
| `put_canvas.py` | 把本地画布 JSON 写回平台 | **是**（需 `--confirm`） |

只有最后一个会改平台数据，而且默认是 dry-run。

## 生图脚本（跟画布**无关**）

这三个走 OpenAI 兼容接口（默认读 Codex 里配的 octoken 中转），不经过 Swift AI 平台，也不建素材主表。

| 脚本 | 干什么 | 花不花钱 |
|---|---|---|
| `gen_image.py` | 命令行生图，落盘到本地 | 会（按张计费） |
| `imagegen_mcp.py` | 同上，但包成 MCP 服务，供 Codex 直接调用 | 会 |
| `test_imagegen_mcp.py` | 自检 MCP 是否正常（默认只查模型列表，不花钱） | 默认不花 |

```powershell
# 直接生图
python core/scripts/gen_image.py --prompt "一只橘猫" --size 1024x1024 --quality low

# 看有哪些模型
python core/scripts/gen_image.py --list-models

# 自检 MCP
python core/scripts/test_imagegen_mcp.py
```

**输出位置**：默认存 **`D:\work\_ai_images`**（不占 C 盘）。D 盘不可写时才回退到 `~/Pictures/codex-images`，再不行才用系统临时目录。想换目录：命令行加 `--out-dir`，MCP 调用时传 `out_dir`。

**成本提醒**：Swift AI 平台的 `gpt-image-2` 是免费的。生短剧母资产应该走平台（`gen_assets.py`），别在这里花钱。这里适合原型图、配图、草稿。

### 把生图挂进 Codex（MCP）

在 `~/.codex/config.toml` 里加：

```toml
[mcp_servers.imagegen]
command = '<你的 python.exe 绝对路径>'
args = ['<本文件所在目录>\imagegen_mcp.py']
startup_timeout_sec = 120
```

改完**重启 Codex**，然后说「画一张…」就能直接出图。

- MCP 只做转接，出图的还是中转站的 `gpt-image-2`，扣的是该账户余额
- 图片落盘后返回**文件路径**，不会把图片内容塞进对话（图太大，文本模型也用不上）
- 换供应商只改 `base_url` 和 key，Codex 侧不用动

## 典型用法

### 开工前先看一眼现状

```powershell
python core/scripts/dump_canvas.py
python core/scripts/audit_canvas.py
```

第一条给你 revision 和节点清单，第二条告诉你哪几段有问题。

### 换项目

```powershell
python core/scripts/dump_canvas.py --profile changsheng
```

`--profile` 对应 `config.json` 里 `profiles` 下的名字。

### 查资产

```powershell
python core/scripts/list_assets.py --type character
python core/scripts/list_assets.py --type prop --grep 戒
python core/scripts/list_assets.py --type audio
```

### 改完画布

```powershell
python core/scripts/put_canvas.py --from _dump/canvas_776.json --dry-run
python core/scripts/put_canvas.py --from _dump/canvas_776.json --confirm
python core/scripts/dump_canvas.py          # 回读验证
```

**最后一步不能省。** PUT 返回 200 不代表写进去了。

## 输出目录

`<仓库根>/_dump/`：

```
_dump/
  canvas_776.json          完整画布，可用于回滚
  nodes/01_EP17_第P2段.txt  单节点提示词
  nodes/02_...
```

`_dump/` 已被 `.gitignore` 排除——它是工作现场，不是交付物。

## Windows PowerShell 下中文乱码（2026-11-04 实测）

脚本本身没问题，是 PowerShell 的输出编码在作怪。**同一个脚本，两种情况两种结果**：

| 跑法 | 结果 |
|---|---|
| `python core/scripts/list_assets.py --type character` | ✅ 中文正常 |
| `python core/scripts/list_assets.py --type character \| Select-Object -First 20` | ❌ 全变乱码 |

原因：PowerShell 5.1 的控制台代码页默认是 936（GBK），Python 直接写控制台时按这个编码输出，正常；一旦接了管道，`Select-Object` 会按 UTF-8 重新解释字节，中文就成了 `澶у叕`。

**三种正确做法**：

```powershell
# 1. 不要接管道，直接看全部输出
python core/scripts/list_assets.py --type character

# 2. 要截取就先把控制台切成 UTF-8
chcp 65001
python core/scripts/list_assets.py --type character | Select-Object -First 20

# 3. 要存档就读时指定编码（重定向写出的是 GBK，读时必须用 Default）
python core/scripts/verify_urls.py > _dump\verify.txt
Get-Content _dump\verify.txt -Encoding Default
```

第 3 条容易踩：用 `-Encoding UTF8` 读 GBK 写的文件，同样会乱。

## 换机器报错对照

| 报错 | 原因 | 怎么做 |
|---|---|---|
| `找不到配置文件` | 没复制 `config.example.json` | 复制成 `config.json` |
| `401 未授权` | token 过期 | 重新取，见 `START-HERE.md` 第 4 步 |
| `ModuleNotFoundError: httpx` | 没装 | 会自动退回 urllib，可以忽略；想装就 `pip install httpx` |
| `需要 playwright` | 想用「自动从浏览器取 token」但没装 | 装 playwright，或改用环境变量 |
| `数据已被他人修改` | revision 过期 | 重新 `dump_canvas.py` 再写 |
| `edge_user_data_dir 不存在` | 配置里的浏览器路径是本机的 | 改成新机器的路径，或改用环境变量 |

## 写新脚本时的规矩

1. **不要写死路径**。用 `swift_client.REPO_ROOT` 或 `config.json`
2. **不要写死 project_id / canvas_id**。从 config 读
3. **不要实现「自动点生成」**。生成按钮只归用户（rules R23）
4. **改画布前先 dump 备份**
5. **PUT 之后一定回读验证**
