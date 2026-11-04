# work — 工作台

> 这是给「下一个接手的 AI」看的资料库，不是给人看的作品集。
> 目标：换一台电脑、换一个 AI，读完就能按同样流程接着干，不需要用户从头教。

## 先读哪个

按顺序，不要跳：

1. **`START-HERE.md`** — 新机器 10 分钟上手（装什么、配什么、怎么验证能跑）
2. **`core/rules.md`** — 铁律。不读这个，做出来的东西一定会被推翻
3. **`core/ai-collaboration.md`** — 怎么和这个用户协作（他的验收标准、禁止事项）
4. **`core/platform-swiftai.md`** — 平台接口怎么调（这是所有项目的地基）
5. **`core/workflow-video-node.md`** — 视频节点怎么做（一段一节点的完整 SOP）
6. **`core/skill-index.md`** — 写提示词用哪个技能、技能本体在哪、哪份是最新
7. **`projects/<你要做的项目>/STATE.md`** — 那个项目现在做到哪、下一步、别碰什么

读完前 6 个才动手。**不要只读项目文件就开始改**——项目文件里的参数可能被 core 层的铁律覆盖。

写提示词之前还有一个必查项：**先看 `core/skill-index.md` 的「第四节 已知漂移」**。融合版 skill 现在有两份内容不同的副本，拿错了会白写一整集。

## 目录说明

```
core/                 跨项目通用的东西。改动这里会同时影响所有项目
  platform-swiftai.md 平台接口：取 token、读画布、写画布、查资产
  workflow-video-node.md  视频节点制作 SOP（提示词结构 + 绑定结构 + 时长算法）
  skill-index.md      写提示词用哪个技能（索引 + 漂移警告 + 新机器装回方法）
  rules.md            铁律清单（每条都对应一次真实事故）
  ai-collaboration.md 协作规范：什么该做、什么绝对不能做
  glossary.md         自造术语表（成本、圣光态、副本节点…）
  skills/             六个提示词技能的本体（纯文本，920 KB；不含图片视频）
  prompts/            资产提示词库：4 套画风锁词 + 可直跑的人物/场景/道具样本
    styles/           市面 6 种流行画风对照包（仿真人/3D国漫/半写实/2D/动态漫/三渲二）
  scripts/            可跑的脚本。能跑 = 不用教

projects/             每个项目一份。只放这个项目独有的东西
  vampire/            《吸血鬼》Swift AI 画布
  changsheng/         《长生》（拾道长生 / 拾荒问长生）
  drama-script/       红果短剧剧本线
  skill-pipeline/     短剧 Skill 流水线（GitHub 上的 skill 项目）

lessons/              经验。写清「为什么不能」，比规则本身更耐读
  network-github.md   github.com 为什么连不上、TUN 和系统代理的区别
  generate-quality.md 分身/站位/静帧——为什么堆提示词救不回来
  asset-image.md      母资产图怎么写：三栏、道具净化、五段式、验收
  deprecated.md       已作废的结论。别按这些做

logs/                 只留 5 份项目结论文档（MEMORY.md）
                     完整 43 份逐日日志在本机 `_logs_archive_full/`，不进仓库
learning/             编程排错课进度
```

## 三条使用原则

**1. `core/` 只有一份，所有项目共用。**
你在《吸血鬼》打磨出的防分身、时长算法、真人质感，不该只属于《吸血鬼》。发现某个项目里的规则其实通用，就搬到 `core/`。

**2. 结论上提，过程不留。**
这个仓库只放三样东西：**流程**（core/）、**技能**（core/skills/）、**经验**（lessons/）。逐日工作日志不进来——43 份按天记录会把注意力拖到「过去发生过什么」，而日志里混着大量后来被推翻的中间判断。

发现一条新教训，先写进 `rules.md` 或 `lessons/`，再决定要不要留那份日志。同一条结论出现多个版本时（比如视频模型从 2.0 改到 2.5），以 `core/` 和 `STATE.md` 的**当前版本**为准，作废版本记在 `lessons/deprecated.md`。

**3. 干完活必须更新 STATE.md。**
新 AI 按过期信息动手，比没有文档更危险。改完画布、改完提示词、定下新规矩，第一件事是回去改 STATE。

## 不许做的事

- 不要把 token、Cookie、密码写进这个仓库的任何文件
- 不要把逐日工作日志塞进 `logs/`（只留 5 份结论性 MEMORY.md；发现新教训就上提成 rules 或 lessons）
- 不要用某个平台专有的功能（skill 机制、记忆文件、私有格式）。这里只放 Markdown 和 Python，换平台还能用
