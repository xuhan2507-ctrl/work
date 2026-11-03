# 为什么 GitHub 连不上（一次真实排障的全过程）

> 事故日期：2026-11-03
> 现象：WorkBuddy 里点「连接 GitHub」永远失败，网页上却能登录。

## 一、先分清两件事

用户一开始的判断是「账号没授权」，于是反复去 GitHub 后台删授权、重新授权。**删了三次，问题没变。**

关键区分：

| 状态 | 含义 | 该往哪查 |
|---|---|---|
| `auth-required` | 没授权 | 授权流程 |
| `unavailable` | 授权有了，但服务连不上 | **网络** |

`auth-required` 和 `unavailable` 是两回事。前者去授权，后者去查网络。
用户当时卡在「一直以为是授权问题」，实际上授权早就成功了，卡在第二步。

## 二、打开一个网站要过四道关

```
1. 域名解析    域名 → IP
2. 建立连接    连到 IP 的 443 端口
3. TLS 握手    双方协商加密
4. 取内容      发请求、收响应
```

这次实测结果：

| 关卡 | 结果 |
|---|---|
| `nslookup github.com` → `20.205.243.166` | ✅ 解析正常 |
| 连 443 端口 | ✅ 通 |
| TLS 握手 | ❌ 超时 / 握手中断 |
| 取授权页面 | ❌ 没到达 |

**结论：断了，但断在第三步。** 不是「连不上」，而是「连上了、加密通道建不起来」。

这个区别很重要：看到「超时」不要一律认为连不上，有可能是连上了但握手被干扰。

## 三、不是整个 GitHub 被墙，只有 `github.com` 这个入口

实测同一时刻的四个域名：

| 域名 | 结果 |
|---|---|
| `github.com` | ❌ 超时 / 502 |
| `api.github.com` | ✅ 200 |
| `raw.githubusercontent.com` | ✅ 200 |
| `codeload.github.com` | ✅ 200 |

而 **GitHub OAuth 的授权页和换 token 都在 `github.com` 上**，所以授权流程永远走不完。

这解释了一个困惑：用户在后台删授权，却看不到 WorkBuddy 的授权记录——因为**授权记录从未被创建过**。

## 四、开了 VPN 为什么还不够

这是最容易被忽略的一层。VPN 有两种接管方式：

| 方式 | 原理 | 谁受影响 |
|---|---|---|
| **系统代理** | 在 Windows 里写一条「要用代理找我」 | 只对**自觉遵守**系统代理的程序生效（浏览器会遵守） |
| **TUN 虚拟网卡** | 建一块假网卡，在系统底层截住所有出网流量 | **所有程序**，程序自己怎么配都没用 |

当时的 Clash Verge 配置：

```yaml
enable_tun_mode: false      # ← TUN 关闭
enable_system_proxy: true   # ← 只开了系统代理
mode: rule
mixed-port: 7897
```

结果就是：**浏览器能开 GitHub，但 WorkBuddy 不能。**
因为 WorkBuddy 进程带着自己的 `http_proxy=127.0.0.1:64064`（内部出口代理），它不理会系统代理，也没链到 Clash。

### 证据

| 测试 | 结果 |
|---|---|
| `curl https://github.com` 直连 | 超时 |
| `curl https://github.com` 走 `127.0.0.1:7897` | ✅ **200** |
| `curl https://github.com/login/oauth/authorize` 走 7897 | ✅ 302 |
| `curl https://github.com` 走 WorkBuddy 内部代理 64064 | 超时 |

**VPN 是通的，7897 端口完全可用。** 问题只是流量没被导进去。

## 五、为什么换了个节点就好了

同一个 VPN，不同节点的**出口 IP 不同**。

- 有些出口 IP 已经被盯得很紧，TLS 握手会被打断
- 有些比较干净，能正常握手

这解释了一个诡异现象：同一台机器、同一个代理端口，
`git ls-remote` 成功，`git clone` 却报 `schannel: failed to receive handshake`。

**不是配置错，是出口质量在波动。**

## 六、还有一个更隐蔽的坑：不同域名走了不同的策略组

连接器状态变成 `unavailable` 之后，查插件自己的配置：

```json
"github": {
  "url": "https://api.githubcopilot.com/mcp/",
  "type": "streamable-http"
}
```

**桌面软件的 GitHub 连接器压根不访问 `github.com`**，它访问的是 `api.githubcopilot.com`（GitHub 官方远程 MCP 服务）。

而这个域名三条路全都不通：

| 测试 | 结果 |
|---|---|
| `api.githubcopilot.com` 直连 | ❌ 28 秒超时 |
| 走 Clash 7897 | ❌ 20 秒超时 |
| 走 WorkBuddy 内部代理 | ❌ 20 秒超时 |

日志里每 50 秒刷一次：

```
[MCP] Failed to listTools from server "github": MCP error -32001: Request timed out
```

原因在 Clash 分流规则：

```yaml
DOMAIN-SUFFIX,github.com,🚀节点选择        ← 这个组能通
DOMAIN,api.githubcopilot.com,🤖AI网站      ← 这个组不通
DOMAIN,api.githubcopilot.com,🎬媒体解锁    ← 备用，也不通
```

**两个域名走了两个不同的出口。** `github.com` 换了节点通了，但 `api.githubcopilot.com` 还挂在那个坏掉的组上。

修法：在 Clash Verge 的「代理」页，把「🤖AI网站」组也换成和 `github.com` 同一个节点，或改规则让它跟 `github.com` 走同组。

## 七、可复用的检查顺序

以后遇到「某个网站打不开」，按这个顺序走，不要一上来怀疑账号：

```
1. nslookup 域名              → 解析出来了吗
2. 连端口（直连 / 加代理）      → 超时（连不上）还是握手失败（连上了但对不上暗号）
3. 换条路（加代理再试）         → 能通就是链路问题，不是封号
4. 确认程序本身走没走代理       ← 最容易漏的一步
5. 换出口（换节点 / 开 TUN）
6. 如果程序连的是别的域名        → 单独查那个域名，别以为和主站一样
```

第 4 步和第 6 步是这次真正卡了两个小时的地方。

## 八、应急方案：绕开连接器

连接器不通不代表干不了活。当时用下面三条路都成功了：

```bash
# 1. REST API 读（最稳）
curl https://api.github.com/repos/xuhan2507-ctrl/ai-short-drama-skill

# 2. codeload 下载整包
curl -L -o repo.zip https://codeload.github.com/xuhan2507-ctrl/ai-short-drama-skill/zip/refs/heads/main

# 3. 镜像代理克隆
git clone https://ghfast.top/https://github.com/xuhan2507-ctrl/ai-short-drama-skill.git
git clone https://gh-proxy.com/https://github.com/xuhan2507-ctrl/ai-short-drama-skill.git
```

**推送**建议直接走 REST API（blobs → tree → commit → ref），比 `git push` 稳。

## 九、一条通用结论

**「软件显示失败」和「功能不能用」是两件事。**

连接器面板显示 `unavailable` 的时候，实际 API 调用已经成功了。判断标准应该是「能不能真取到数据」，不是「面板显示什么颜色」。
