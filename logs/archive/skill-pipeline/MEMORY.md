# 项目长期记忆：短剧 Skill 流水线

## 目标
把短剧生成流水线化，做成一个高星标 GitHub skill 项目。

## 用户资产
- GitHub 用户名：`xuhan2507-ctrl`
- 主仓库：`xuhan2507-ctrl/ai-short-drama-skill`（PUBLIC，默认分支 `main`）
  - 已是活跃开发的短剧 skill 仓库：含 `SKILL.md`(production v2)、`README.md`、`docs/` 多篇研究。
  - 本地镜像：`D:/work/2026-10-12-08-46-44/research/`（git 仓，remote=origin 指向该库，不含 token）。
- 用户自有 Seedance 提示词模板（v02/v03 skill，命名带 sd25=2.5）。**用户于 2026-10-12 明确强调：实际使用的是 Seedance 2.0 视频生成模型。** 2.0 与 2.5 提示词方言高度通用（`@`引用、分时段、运镜术语一致），故 2.0 外部 skill 可直接当结构/参考层；本地 v02/v03 仍是最优先的"Seedance 方言"标准，需与 2.0 对齐。
- v03 含多人防穿帮模块 `SPATIAL_WEIGHT_CAMERA.md` —— 是差异化核心资产。

## 关键约束
- 本机无 SSH key / gh CLI / git credential；推 GitHub 必须靠 classic PAT 或 fine-grained token，用 `git -c url."https://TOKEN@github.com/".insteadOf=https://github.com/` 一次性注入，避免 token 落盘。
- GitHub 直连间歇性 502（代理），大仓 clone 易失败，优先 WebFetch 单文件。

## 已完成的整合
- 已将 3 个高星标短剧 skill 项目（drama-skills / shuohao-skills / short-drama-maker）的 **19 个 SKILL.md + LICENSE/README** 聚合进 `skills/third_party/`，每个来源带 `SOURCE.md` 标注出处/星标/许可证（drama & short 为 MIT，shuohao 为 Apache-2.0）。
- 推送方式：因代理 502 阻断 `git push`（github.com CONNECT 隧道失败，但 api.github.com 通），改用 **GitHub REST API**（blobs→tree→commit→ref）一次性推送成功。后续若 git 不通可用同法。
- 注意：`research/` 本地 git 仓的 `origin/main` 引用已落后于远程（远程为 API 推送的 commit），后续若用 `git push` 需先同步或继续走 API。
