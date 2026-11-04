# 短剧 Skill 流水线 · 当前状态

> 这条线是把短剧制作方法沉淀成可复用的 Skill，推在 GitHub 上。
> 最后更新：2026-11-03

## 仓库

| 项 | 值 |
|---|---|
| 仓库 | `xuhan2507-ctrl/ai-short-drama-skill` |
| 可见性 | **PUBLIC** |
| 默认分支 | `main` |
| 最新提交 | `63987de9`（2026-10-12）`feat: 聚合三个高星标短剧 skill 项目到 skills/third_party` |
| 文件数 | 38 |

### 顶层结构

```
SKILL.md          (8217 B)  生产级 v2
README.md
docs/                        短剧 Skill 深度学习报告
third_party/
  drama-skills/              MIT
  short-drama-maker/         MIT
  shuohao-skills/            Apache-2.0
```

每个第三方来源都带 `SOURCE.md`，标注出处、星标数、许可证。

## SKILL.md 有什么能力

11 条路由，其中和「剧本」直接相关的三条：

| 路由 | 作用 |
|---|---|
| `novel-analyze` | 长篇原著抽样改编 |
| `develop` | 可追溯改编 / 分集地图 |
| `write` | 单集因果节拍 → 可拍剧本 |

`third_party/drama-skills` 里另有 `short-drama-novel-analyze` 和 `short-drama-write`。

> **注意**：「小说→剧本」这一步不是没有能力，而是这个 skill **没被安装到** `~/.workbuddy/skills/`。
> 新机器上如果要用，先把它装到本地的 skills 目录，或者直接从仓库读 SKILL.md 按里面流程走。

## 本机已安装的技能（2026-11-04 实测）

`~/.workbuddy/skills/` 下实际有 8 个目录，其中 **6 个可用**：

| 技能 | 用途 | 大小 | 来源 |
|---|---|---|---|
| `short-drama-video-prompt-fused` | 短剧视频提示词主力（融合版） | 44.3 KB | 自有 |
| `seedance-shot-design` | 即梦 Seedance 2.5 分镜设计/延长/编辑 | 336.6 KB | 外部 |
| `seedance-2-5-video-director` | Dreamina Seedance 2.5 导演/诊断 | 81.5 KB | 外部 |
| `visual-skills/image` | Nano Banana / GPT Image 2.5 图像提示词 | 230.4 KB | smixs（CC-BY-4.0） |
| `visual-skills/video` | 分镜语法/蒙太奇/剪辑节奏 | 206.3 KB | smixs（CC-BY-4.0） |
| `video-shot-analysis` | 成片镜头质检 | 14.2 KB | 自有 |

两个**不可用**：

- `ai-short-drama-skill/` —— 目录里只剩 `docs/`（6 份学习报告），**SKILL.md 已不存在**，不会被识别为技能
- `visual-skills/` 本身是插件包容器，不是技能，实际技能在它的 `image/` `video/` 子目录

完整索引、触发词、新机器装回命令见 **`core/skill-index.md`**；六个技能的本体已存进 `core/skills/`（纯文本 920 KB）。

### ⚠️ 融合版 skill 存在两份内容不同的副本

| 位置 | 大小 | 修改时间 |
|---|---|---|
| 本机 `~/.workbuddy/skills/short-drama-video-prompt-fused/` | **44.3 KB** | 2026-10-29 |
| 桌面 `长生skill\SKILL.md` | 34.6 KB | 2026-10-20 |
| 项目内 `拾道长生\融合Skill\SKILL.md` | 34.6 KB | 2026-10-20 |

版本号都写 `2.2.0-fused`，但本机那份多约 10 KB（含 10-20 之后新增的铁律）。**「桌面是唯一事实源」这条旧结论已失效**，在用户拍板前以本机那份为准，不要反向着覆写。

## 本地镜像

`D:/work/2026-10-12-08-46-44/research/`（git 仓，origin 指向该库，**不含 token**）

注意：本地 `origin/main` 落后于远程（远程最后一次是用 API 直接推的 commit）。要用 git push 得先同步。

## 访问这个仓库的三条路

网络情况是关键。`github.com` 在国内经常连不上，但其他子域可能通：

| 路径 | 命令/地址 | 适用 |
|---|---|---|
| GitHub REST API | `api.github.com` | **最稳**。读写都能做 |
| 镜像克隆 | `git clone https://ghfast.top/https://github.com/...` | 拉代码 |
| 直连 | `git clone https://github.com/...` | 需要稳定出口，容易握手失败 |

推送首选 **REST API**（blobs → tree → commit → ref）。历史上 `git push` 因代理 502 失败，就是改用 API 一次推成的。

详细原因见 `lessons/network-github.md`。

## 私有仓库的访问方式

`xuhan2507-ctrl/work`（这个库本身）是**私有**，连接器看不到。用 fine-grained PAT：

- 只授权 `work` 一个仓库
- 只给 `Contents: Read and write`
- 设过期时间
- **存在本机文件里，不进仓库、不进聊天**

token 文件路径写进 `core/scripts/config.json`（该文件被 `.gitignore` 排除）。

## 待办

0. **【最高优先】修融合版单源**：把本机 44.3 KB 那份回写桌面与项目内，或正式改认本机版 —— 二选一，由用户拍板。现状四份拷贝随时可能写错
1. 把本仓库（work）里沉淀的方法论，反向提炼进 `ai-short-drama-skill` 的合适位置
2. `docs/` 里的研究报告需要按 2026 年现状更新
3. `third_party/` 有 4 个候选项目值得加（见下）

### 值得参考的外部 Skill（2026-10 调研）

| 项目 | 用途 | 怎么用 |
|---|---|---|
| `woodfantasy/Seedance-ShotDesign-Skills` | Seedance 2.5 模式路由、资产绑定、连续性、提示词验证 | 作**技术审计**参考 |
| `liyue-aigc/seedance-2-5-video-director` | 提示词诊断、人物/服装锁定、续写编辑 | 作技术审计参考 |
| `zenstory-ai/drama-skills` | 短剧全链路 + review | 只按需取 review/assets 模块 |
| `smixs/visual-skills` | Blocking、镜头语法、蒙太奇、剪辑逻辑 | 查镜头动机 |
| `YvonneMovingon/short-drama-skills` | 叙事拆解、情绪/动作、提示词润色 | 辅助 |

**结论：不要用外部 Skill 替换或并行覆盖自有的融合版。** 它们是审计层，不是主流程。

## 不能碰

1. **不要用外部 skill 覆盖自有融合版** —— 融合版是用户逐条打磨出来的事实标准
2. **不要把 token 推上去** —— 这个仓库是 PUBLIC
3. **不要改 `logs/`、`docs/` 里的历史结论** —— 它们是研究记录，改了就没法追溯
