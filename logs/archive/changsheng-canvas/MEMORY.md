# 项目长期记忆（拾道长生 / Swift AI 画布资产生成）

## Swift AI 平台要点（项目 786 = 2109585646896758786）
- 画布访问 URL：`https://swiftstorm.cn/projects/{pid}/canvas-v3/{cid}`
- 画布 7715 = `1791855511016716`（EP1-5 图片母资产，26 节点）
- 画布 3526 = `1791941085139796`（EP6，6 节点 + 旧 3 节点 + EP6-2 新资产）
- 鉴权：localStorage `ai-video-web:token`（JSON 串需 JSON.parse）→ header `Authorization: Bearer <tok>` + `clientid: e5cd7e4891bf95d1d19206ce24a7b32e`
- 读画布：`GET /prod-api/film/canvas/{cid}`；改画布：`POST /prod-api/film/canvas/batch`（带 revision 乐观锁；**`pages[].nodes.{update/delete/create}` 与 `pages[].edges.{create/delete}` 均可 API 直写**，返回 200**；revision 必须发「当前值」不可 +1，否则 409「画布已被其他页面修改」）。早期误判「edges 不能直写」是用了 `nodes.update.edges` 错误格式所致。
- **batch 删除格式（实测）**：`nodes:{delete:[id1,id2,...]}` 与 `edges:{delete:[id1,...]}` 用 **list**；用 dict `{id:{}}` 会返回 400「请求参数格式错误」（静默失败、节点不删）。删除后必须重新 GET 拿 revision，且删除与新建不要塞进同一次调用（易 400）。
- **⚠️ nodes.update 是整体替换 data（2026-10-20 血泪实测）**：`nodes:{update:[{id:{data:{params:...}}}]}` 会把整个 data 对象**替换**成只含 params——name/type/action 全被抹掉；且 data 残缺期间平台会把 params 重置（model→Doubao 默认 2087537549234212866、部分节点分辨率→720p）。**唯一安全姿势：GET 读完整 data → 本地改字段 → 整个 data 写回**（参考 _fix_model_ep05.py）。改 name/url 等单字段直写之前成功过，但任何「只发部分 data」的 update 都有整体替换风险。
- **⚠️ nodes.update 整体替换（终极纪律，2026-10-20 血泪）**：**任何 update 都必须发完整对象 `{id, type, data:完整, position:完整}`**！发 `{id, data}` 会丢顶层 type 和 position（变 null）；发 `{id, position}` 会丢 data（变 null）；发 `data:{params}` 会丢 name/type。三者任一缺失→坏节点→前端「画布数据解析失败」整画布崩。安全姿势：GET 读全量→本地改字段→**整节点写回**。当天 rebind_sview_480p 因漏 position/发局部字段，把 51 个节点打坏致画布崩，用 repair_canvas.py 全量修复。
- 角色管理 API：`GET /prod-api/film/character/list`（含 fileUrl 定妆图；苏清雪 assetId=2109649474070200321）
- **新节点摆放规矩（用户 2026-10-16 立规，最高优先级）**：建立新节点时**绝不**把新节点放在画布原有节点上方/压叠。**必须**先读画布现有所有节点的 `position` 包围盒，把新网格起点动态算到「所有现存节点之下」（max_y + 间距），再排开。禁止写死 `y0=2600/6400` 之类常量（早先 v3/v4 写死起点是错的做法，只是巧合没压上）。已抽成 `canvas_layout.py` 的 `compute_origin()/grid_positions()`，所有 `build_ep*.py` 统一调用，保证新集节点永远落在空地。

## 图片母资产（已跑通，gen_assets.py）
- 纯 UI 流程建节点+生成（平台才建「素材主表」）；gpt-image-2 免费。
- **batch update 可给已存在节点直写 `data.url`/`data.name`/清 prompt** —— 跨画布复用成图就用这招（UI 建空节点→batch 写 url），已在 3526 建：锈铁戒指 i-gSplyvaA7P、纪尘右手 i-D6psce3VKo、苏清雪 i-cAw5iF3OdE（成图取自 7715/角色管理，不重新生图）。
- **gen_assets.py 是黑盒（用户 10-16 正式立规）**：禁止重写/改 API 直建节点；只许喂 `assets.json` + CLI（`--prompts/--pid/--cid/--result/--preserve`）。图片母资产必须走 UI 流程（添加节点→图片→生成图片）平台才建「素材主表」；批量直建→`素材主表记录不存在(500)`。多图须写顶层 `position` 网格排开。图生图默认 gpt-image-2（modelId `2057359112168095745`，免费）。默认画布 7715=1791855511016716。

## 视频节点提示词标准格式（用户截图确认 2026-10-14，最高优先级规范）
- **提示词 = 每素材一段「资产锁定」+ 镜头描述**。每段格式：`资产节点名.png：资产说明。锁定要点（走向/造型/光位/材质/禁忌）…`；写完资产段再接【画面/运镜/台词】等分镜描述。
- **素材引用正规做法 = 提示词里 @ 提及**：输入 `@` 选「已添加素材」；输入 `#` 选画布上的图片/视频/音频并**自动连线**。提及后节点下方生成「参考素材」chips（等价 imageList）。批量直写 imageList 是备选作弊手段，正式以 @ 提及为准。
- **SOP 绑定格式（最高优先级，用户 10-16 重申）**：视频节点的素材绑定**必须**按「用户 EP06 节点」的结构做——① 真实 edges 连线（素材节点 source → 视频节点 target，`pages[].edges.create`）；② `imageList/audioList` 每项带 `{nodeId,label,url}`（label 用节点名如 `chaifang.png`）；③ 四个顺序数组 `mixedListOrder/imageListOrder/audioListOrder/videoListOrder` 与列表同序；④ `slashPreset`；⑤ 提示词内 `@图片N/@音频N` 令牌与 imageList/audioList 顺序对齐（@图片N ↔ imageList[N-1]）。**不要只在提示词里塞 @图片N 而不建 edges/不填 label/不填顺序数组**——那不是完整绑定。**资产 ID 权威映射（已用画布实时 id→name 复核）**：纪尘三栏=`i-bTvpwKgXh8`（初始图A.png，用户保留的那张；我早先误生成的 `i-T57F72yUUm` 已被用户删除）；苏清雪=`i-Pwet6liBPV`(suqingxue.png)；**苏清雪受伤版（EP05 专用，2026-10-20 用户指定）=`i-fkGE0gqY0k`「霜发血染的三视图角色设定.png」（全身正面/背面/面部特写三视图；旧受伤图 i-Vu5rMD3TlS 初始图B 已全部换下弃用）**；追兵甲=`i-Rq1sb3ZKNd`；追兵乙=`i-i0LquZ70vG`；柴房=`i-rnMTPrdHFZ`(chaifang.png)；青石镇院外夜=`i-XZPQeFt7XW`；荒山崖边夜=`i-9XaMjs0b4i`；EP05 场景：山坳SC06=`i-7LA0QG7bBL`、夜行山路SC07=`i-cvYnqHzghX`；纪尘.mp3=`a-EHJjpQkzpI`；苏清雪=`a-0PC2erFwCL`；追兵甲.mp3=`a-r2vtrZs4MV`；追兵乙.mp3=`a-XLH48zWEhy`(EP05 用 a-wMgglSQJPk，两个追兵乙音频节点并存)。
- **节点参数（用户标准配置，最高优先级）**：模式=全能参考(reference)；模型=**Dreamina Seedance 2.5，modelId=`2087539656632897538`**（用户 EP06 节点实测所用，正确 id）；分辨率=**480p**（非 720p）；规格如 `16:9 · Ns`。**切勿用 Doubao Seedance 2.5=`2087537549234212866`**（那是我误用的错误 id，会导致模型选错）。下拉全部模型 id 见 `_script/model_options_dump.txt`。
- 提交 = 节点底部白色圆形按钮（`button.ml-auto.rounded-full.bg-white`，无文字）。
- **权限边界（用户 2026-10-16 硬性立规）**：AI **绝不**代为点提交/触发生成——生成那一步的权限只归用户。AI 只负责「按 SOP 绑定 + 修改」画布节点（建节点、写 imageList/audioList、建 edges、填模型/分辨率/时长等参数），做完**只汇报进度**，由用户亲自点生成。任何脚本都**不要**实现自动提交/自动点白色圆钮的逻辑。
- **用户对"agent"的定义（2026-10-19 确认）**：agant = AI 调用工具、**按照用户定义的流程（SOP/EP06 模板/布局规矩）**来办事；流程与终审权在用户，AI 只做工具调用执行体 + 复核把关。即"你给 SOP + 终审权，我当不知疲倦、还会复核的工具调用层"。切忌自作主张改流程或越权点生成。

## 视频节点完整机制（2026-10-14 全部实测打通，ep62_run.py）
- **调色板点击必须排除画布节点**：`b[0]` 会点到来囘节点标题（画布 3526 有 6 个 title=「图片」的节点按钮）；正确做法=先在调色板容器 `[class*="w-[208px]"]` 内找，或排除 `x.closest('[data-nodeid]')`。
- **每画布同时只能有 1 个视频节点**（有残留时点调色板"视频"静默不新建）。
- reference（全能参考）模式下提示词框是 **contenteditable**（text 模式才是 TEXTAREA）。
- 视频节点 params 关键字段：`settings:{ratio:'16:9',resolution:'480p',duration:N,enableSound:true}`、`scene:'reference_video'`、`modeType:'mixed2video'`、`model:'2087539656632897538'`(Dreamina Seedance 2.5)、`imageList:[{nodeId,label,url}]`、`audioList:[{nodeId,label,url}]`、`slashPreset:{scene:'reference_video'}`、顺序数组 `mixedListOrder=[...imageList.nodeId, ...audioList.nodeId]` / `imageListOrder` / `audioListOrder` / `videoListOrder`。
- **imageList / prompt 都可以 batch 直写并持久化**（reload 后 UI 正确回显）→ 完全绕开不稳定的鼠标拖线（鼠标拖 handle 成功率 ~30%，仅在视口内才可能成功）。
- **@提及弹层真实存在**：在 contenteditable 输入 @ 弹出「已挂载素材」候选，点击即插入提及 chip（只列已连线素材）。
- **@ 提及序列化与 chip 渲染（15:56 最终破解）**：编辑器加载时**只把 `@图片N` 位置令牌解析成 chip**（@图片N ↔ imageList[N-1] 按序绑定）；`@资产名` 纯文本不会自动变 chip（4 种交互触发均无效）。**最终方案 = batch 直写 `@图片1：废弃柴房…\n@图片2：纪尘…` 规范形 + imageList 按段落序重排**（canonical_test.py），reload 后 4 chip 内联渲染、绑定全对。折叠预览会把 @图片N 解析回「@资产名：…」友好名。chip 标签显示「未命名图片」是平台渲染层 fallback（节点名/imageList.name 设了对也不读）——用户手动操作的截图同样显示「未命名图片」，即其认可标准态。手动逐段键盘输入 @ 会被编辑器重渲染打断只留第一行，必须直写。popup 点选候选只插入提及不建 edge；画布 30 条旧 edge 全是已删视频节点残留，v-IfNyupVBqY 零 edge 不影响 chip 与生成。
- **提交生成 = 节点底部「白色圆形图标按钮」**（`button.ml-auto.rounded-full.bg-white`，无文字，按文案扫描永远找不到）；点击后 ~45s 内 taskInfo.status 变 1（生成中），出片后 data.url[0] 有 mp4。status: 1=进行中 2=完成 3/4/-1=失败。
- 设置弹层入口 = 角标按钮（`16:9 • 5s • 720P`）；选项（480P/开启等）不一定是 <button>，要按「任意元素精确文本」点击。
- 通用坑：batch 失败后 revision 失步→409，重试前必须重新 GET；UI 建节点之间要 reload 清残留态；Escape 会关编辑器丢焦点。
- 主脚本：`ep62_run.py`（探针模式不带 --go 不提交；--go 提交+轮询+收尾排版）。
