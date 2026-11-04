# Skill 索引（写提示词用的技能）

> **这是一张指针表，不是技能本体。**
> 本体在 `core/skills/` 下（纯文本副本，约 920 KB）。改规则时改「事实源」，再同步副本。
> 最后核实：2026-11-04（对本机 `~/.workbuddy/skills/` 与桌面逐份比对）

---

## 一、为什么放副本，会不会把仓库撑大

不会。GitHub 单仓库软上限约 1 GB，单文件超过 50 MB 才会警告。

| 项 | 体积 |
|---|---|
| `core/skills/` 全部 6 个技能（纯文本） | **919.6 KB / 85 文件** |
| 整个 `work` 仓库（约 160 文件，无二进制） | **约 1.4 MB** |
| GitHub 单文件警告线 / 硬限制 | 50 MB / 100 MB |

放副本的理由：换一台电脑时，仓库里没有技能本体，索引就是空指针。

**不放的东西**：图片、视频、zip、docx、pdf、逐日日志、`.git`、`__pycache__`。桌面的 `长生skill` 文件夹显示 128 MB，其中 130 MB 是 `第七集.zip`，与技能无关——这类东西永不进仓库，已在 `.gitignore` 里拦住。

---

## 二、六个技能，按用途分层

### 主力层（写提示词直接调用）

| 技能 | 用途 | 触发场景 | 副本路径 |
|---|---|---|---|
| `short-drama-video-prompt-fused` | 融合版短剧视频提示词（漫剧九段式 × Seedance 2.5 电影化纪律）。**《长生》的唯一执行标准** | 写/改视频提示词、分镜转提示词、`@图片N` 绑定与负向约束 | `core/skills/short-drama-video-prompt-fused/` |

版本 `2.2.0-fused`，10 条项目永久铁律（16:9 锁定 / 无字幕无 BGM / 无旁白 / 每段自包含 / ≤25s / 剧情优先 / 无对白快剪 / 台词内联 / 风格显式 / 特效因果链）。

### 技术审计层（校验规格、诊断、改写）

| 技能 | 用途 | 触发场景 | 副本路径 |
|---|---|---|---|
| `seedance-shot-design` | 即梦 Seedance 2.5 分镜设计：文生/图生/首尾帧/多模态参考、4–30s 与 30–180s 超长、延长、智能编辑、局部替换、多宫格分镜 | 要「模式选对 + 时间可控 + 资产绑定清楚」的 Seedance 提示词 | `core/skills/seedance-shot-design/` |
| `seedance-2-5-video-director` | Dreamina Seedance 2.5 导演层：时间轴、长视频、黏土渲染、无缝转场、真人对话、人物与服装锁定、音色参考、绿幕合成 | 诊断/改写已有提示词，或要导演阐述与逐秒时间轴 | `core/skills/seedance-2-5-video-director/` |

这两个**只做审计和补规格，不动自有标准**。外部 skill 不与融合版并行覆盖（见 `projects/skill-pipeline/STATE.md`）。

### 图像层（母资产）

| 技能 | 用途 | 触发场景 | 副本路径 |
|---|---|---|---|
| `visual-image`（内部 name: `image`） | Nano Banana / GPT Image 2.5 图像提示词：模型+画质+尺寸+提示词；角色三栏、多宫格、产品图、分镜关键帧 | 生成 `assets.json` 里的 prompt（人物三栏 / 场景空镜 / 道具） | `core/skills/visual-image/` |

### 视频语义层（分镜语法与剪辑逻辑）

| 技能 | 用途 | 触发场景 | 副本路径 |
|---|---|---|---|
| `visual-video`（内部 name: `video`） | AI 导演/编剧/剪辑：戏剧性（dramaturgy）、场面调度、镜头语言、蒙太奇、连续性、节奏 | 判断「这个镜头为什么不对」、拆分镜、剪辑节奏审计 | `core/skills/visual-video/` |

### 质检层

| 技能 | 用途 | 触发场景 | 副本路径 |
|---|---|---|---|
| `video-shot-analysis` | 对本地 mp4/mov 做镜头分析：曝光、虚焦、抖动、跳切、时长、色温突变、构图遮挡、黑场、AI 痕迹 | 成片出来后挑毛病，回改提示词 | `core/skills/video-shot-analysis/` |

---

## 三、三个项目，标准载体不一样

这是新接手最容易搞错的地方：

| 项目 | 提示词标准放在哪 | 载体 |
|---|---|---|
| 《长生》 | 桌面 `长生skill\SKILL.md` + 本机 `~/.workbuddy/skills/short-drama-video-prompt-fused/` | **真 skill** |
| 《吸血鬼》 | `core/workflow-video-node.md` | **markdown SOP**，没有绑定 skill |
| 资产图（两边共用） | 本文档 + `assets.json` 生成 SOP | 依赖 `visual-image` + 平台 UI 流程 |

**规则**：写《长生》提示词 → 先调 `short-drama-video-prompt-fused`；写《吸血鬼》提示词 → 按 `core/workflow-video-node.md`，不要硬套《长生》的 16:9 与「≤25s」（吸血鬼是 9:16 / 720p）。

---

## 四、已知漂移（必须知道）

`short-drama-video-prompt-fused` 现在有**两份内容不同的副本**，版本号都写着 `2.2.0-fused`：

| 位置 | 大小 | 修改时间 | 判断 |
|---|---|---|---|
| 本机 `~/.workbuddy/skills/…` | 44.3 KB | 2026-10-29 10:06 | **内容最新** |
| 桌面 `长生skill\SKILL.md` | 34.6 KB | 2026-10-20 15:12 | 落后约 10 KB |
| 项目内 `拾道长生\融合Skill\SKILL.md` | 34.6 KB | 2026-10-20 15:12 | 与桌面同版 |

结论：**「桌面是唯一事实源」这条旧记录已经不成立了**。10-20 之后在本机改过（铁律 8 台词内联等），没回写桌面。

处理方式（未执行，等用户拍板）：
1. 把本机 44.3 KB 版回写桌面与项目内，恢复单源；或
2. 改认本机版为事实源，桌面临时目录作废。

在此之前：**以本机那份为准，不要拿桌面那份覆写本机**——会把 10-20 之后的修改冲掉。

---

## 五、已废弃 / 不可用

| 对象 | 状态 |
|---|---|
| `storyboard-prompt-writer`（桌面） | **已废弃**。格式 B+，被融合版取代（2026-10-16 用户终审） |
| `~/.workbuddy/skills/ai-short-drama-skill/` | **不可用**。目录里只剩 `docs/`（6 份学习报告），**没有 SKILL.md**，不会被识别为 skill |
| `asset-image-prompts-zh` | **本机未安装**。原始来源是一份飞书 docx，只剩学习报告，规范内容需从 `visual-image` + 桌面 SOP 重建 |

---

## 六、同步规则（照做就不会漂）

```text
改提示词规则
   ↓
改「事实源」（当前 = 本机 fused 那份）
   ↓
同步到：core/skills/ 副本 → 桌面 → 项目内镜像
   ↓
四份内容一致才算完成
```

- **只改一处，等于制造第五份拷贝。**
- 外部 skill（`seedance-*`、`visual-*`）**不要改**，它们只做审计层；要改就等上游更新后整份替换。
- 副本进仓库前必须确认：只有 `.md / .py / .json / .yaml`，没有图片视频。

---

## 七、新机器怎么装回来

仓库只有文本副本，装回本机是复制目录，不需要联网：

```powershell
# 在 work 仓库根目录执行
$src = ".\core\skills"
$dst = "$env:USERPROFILE\.workbuddy\skills"
New-Item -ItemType Directory -Force -Path $dst | Out-Null
Copy-Item "$src\short-drama-video-prompt-fused" $dst -Recurse -Force
Copy-Item "$src\video-shot-analysis"           $dst -Recurse -Force
Copy-Item "$src\seedance-shot-design"          $dst -Recurse -Force
Copy-Item "$src\seedance-2-5-video-director"   $dst -Recurse -Force
# visual-skills 是插件包，两个子技能要放回原结构
Copy-Item "$src\visual-image" "$dst\visual-skills\image" -Recurse -Force
Copy-Item "$src\visual-video" "$dst\visual-skills\video" -Recurse -Force
```

装完新开一个对话，问「有哪些 skill 可用」，能列出 `short-drama-video-prompt-fused` 即成功。

---

## 八、第三方来源与许可

| 技能 | 来源 | 许可 |
|---|---|---|
| `visual-image` / `visual-video` | `github.com/smixs/visual-skills` | CC-BY-4.0，**必须署名 Serge Shima** |
| `seedance-shot-design` | `woodfantasy/Seedance-ShotDesign-Skills` | 见副本内 README |
| `seedance-2-5-video-director` | `liyue-aigc/seedance-2-5-video-director` | 见副本内 README |
| `short-drama-video-prompt-fused` | 自有（漫剧skill × Seedance 2.5 电影化，用户逐条打磨） | 自有 |
| `video-shot-analysis` | 自有 | 自有 |

CC-BY 的两个技能**转载时必须保留署名**，不要删掉 SKILL.md 里的 `license:` 行。
