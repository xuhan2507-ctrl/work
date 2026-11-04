# logs/ — 只留结论，不留流水账

这里**不放逐日工作日志**（2026-11-04 已整体移出仓库）。

原因：43 份按天记录会把接手者的注意力拖到「过去发生过什么」，而不是「现在该怎么做」。而且日志里混着大量已被推翻的中间判断——按过期信息动手比没有文档更危险。

## 这里还剩什么

只有 5 份 `MEMORY.md`，也就是**每个项目当年沉淀下来的结论**，不是过程：

| 文件 | 里面是什么 |
|---|---|
| `archive/vampire/MEMORY.md` | 《吸血鬼》角色/道具参考图核验结论、音频身份、绑定结构、EP17 挡箭几何 |
| `archive/changsheng-canvas/MEMORY.md` | 《长生》画布 API 实测细节：batch 删除格式、nodes.update 整体替换事故、@提及机制、素材主表 |
| `archive/changsheng-script/MEMORY.md` | 融合版 skill 的四次演进决策、资产图三栏负向约束原文、改编哲学、连续性 LOCK |
| `archive/changsheng-agent/MEMORY.md` | A/B/C 工作流的早期设计记忆（黑盒/只读/多图排开三铁律的来源） |
| `archive/skill-pipeline/MEMORY.md` | 短剧 skill 仓库整合的结论 |

## 完整日志在哪

在本机，不在仓库：

```text
D:\work\2026-10-23-17-51-28\_logs_archive_full\logs\archive\
```

那是 43 份原始日志（296.7 KB），按 `vampire/` `changsheng-*/` `drama-script/` `novel-crawl/` `env-ops/` `voice-clip/` 分目录。

需要时当**证据**去查，不要当规范读。

## 结论去哪了

日志里真正有价值的内容已经上提成三类：

```text
禁止项           → core/rules.md（27 条，每条对应一次事故）
为什么不能        → lessons/（网络 / 生成质量 / 作废结论 / 资产图）
某个项目现在怎样   → projects/<项目>/STATE.md
```

**判断标准**：如果你在日志里发现一条新教训，先把它写进 `rules.md` 或 `lessons/`，再决定要不要留那份日志。没被提炼过的日志留着也没人读。
