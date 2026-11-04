---
name: video-shot-analysis
description: 对本地视频文件做镜头/摄影分析，找出问题（曝光过暗/过曝、虚焦、抖动、跳切、镜头时长、色温/白平衡突变、构图遮挡、黑场、疑似 AI 生成痕迹等），并产出可视化分析报告图。当用户说「看看这个视频镜头有什么问题」「分析这段视频的镜头/画面」「这个视频拍得怎么样」「诊断视频问题」或给出一个 .mp4/.mov 视频文件要求点评时启用。
agent_created: true
---

# 视频镜头分析（video-shot-analysis）

把本地视频文件 → 客观量化指标 + 代表性帧 + 注解报告图，用于诊断成片/素材的拍摄与剪辑问题。

## 适用
- 用户上传/引用一个视频文件（.mp4/.mov/.mkv/.avi），要求评价镜头、找问题、做技术审查。
- 典型诉求：曝光、对焦、稳定性、构图、景别、跳切、色温一致性、节奏时长、AI 生成痕迹。

## 依赖与环境（关键，先读）
1. **本机 bash（PortableGit shim）PATH 可能损坏**：`dirname`/`cd`/`cat`/`tail`/`ls` 不可用。
   → **禁止在 Bash 里使用管道 `|` 和上述命令**；只用完整路径调用程序 + shell 内置的 `>` 重定向；复杂逻辑全部放进 Python。
2. **PyPI 直连可能极慢**：优先用清华镜像 `-i https://pypi.tuna.tsinghua.edu.cn/simple`（实测 ~9MB/s vs 直连 ~24kB/s）。
3. **托管 venv**（首次创建）：
   ```
   <managed_python> -m venv C:\Users\<user>\.workbuddy\binaries\python\envs\default
   <venv>\Scripts\python.exe -m pip install -i https://pypi.tuna.tsinghua.edu.cn/simple opencv-python-headless numpy pillow
   ```
   `opencv-python-headless` 用于解码；`pillow` 仅用于生成中文注解图（缺省时跳过注解图）。
4. 无 ffmpeg/ffprobe 时用 OpenCV 解码即可，无需安装 ffmpeg。

## 执行步骤
1. 用 `scripts/analyze_video.py` 跑一遍：
   ```
   <venv>\Scripts\python.exe scripts/analyze_video.py --video "<绝对路径>" --out "<输出目录>"
   ```
   它会输出：`summary.json`（元数据 + 逐镜指标）、`contact_sheet.jpg`（时间轴缩略图）、
   `filmstrip.jpg`（抽样帧带时间码）、`shots/shot_XX_*.jpg`（每镜代表帧）、`analysis_report.jpg`（中文注解报告）。
2. **用 Read 工具查看生成的图片**（多模态），结合 `summary.json` 数字做判断——数字只是线索，结论必须看图确认。
3. 需要放大细节（文字/手部/AI 痕迹）时，用 `--zoom` 裁剪并放大再 Read。

## 判读要点（量化 → 结论）
- **曝光**：逐镜平均亮度（0–255）。均值 < 45 偏暗、< 30 严重欠曝；> 200 偏亮。近黑像素占比 > 40% 视为暗部压死。
  注意区分「夜景低照度风格」与「欠曝」：若最亮帧均值也很低（如 < 80）且无高光，多为压暗过度。
- **对焦/清晰度**：Laplacian 方差（320×180 灰度）。< 50 疑似虚焦/糊；> 300 清晰。
- **稳定性**：帧间 MAD（小图）。均值 > 8 或大量尖峰 → 手持抖动/晃动。
- **跳切/镜头数**：帧间 MAD 尖峰即切点；统计镜头数与时长的分布（常规叙事单镜 2–5s；短视频快切可 1–2s）。
  相邻同景别构图且主体位置相近 → 跳切。
- **色温/白平衡一致性**：逐镜 R/B 比。相邻镜头差值过大（如 1.1 → 2.8）→ 跨镜色温突变。
- **构图**：主体是否居中/过小、前景是否遮挡主体（如天线、麦杆、栏杆割裂人脸）、头顶留白、出画方向。
- **AI 生成痕迹**（若适用）：铭牌/文字为乱码状伪字、手部偏大/蜡感/多指、皮肤过度光滑、背景几何不合理、
  无明显动机的场景/服装/光线突变、面部过度对称。
- **其他**：纯黑场（亮度 < 8）、空镜/废镜、片头片尾无过渡。

## 输出规范
- 交付：**结论写在回复正文**（按镜头 + 全局问题分组，量化数字 + 视觉判断），并 `present_files` 展示
  `analysis_report.jpg` / `filmstrip.jpg` 等证据图。
- 结论要分「客观硬伤」（曝光/曝光/跳切/色温）与「疑似/风格性」（AI 痕迹、风格化暗调），不要武断。

## 资源
- `scripts/analyze_video.py` — 主分析脚本（自包含，argparse）。
