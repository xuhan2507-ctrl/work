# 项目常驻笔记 · 吸血鬼 / Swift AI 工作流

## 铁律与启动
- 平台操作一律走「带登录态浏览器工作流」：从运行中 Edge `Profile 1` 复制新鲜登录态到 `_edgeprofile_live`（robocopy 跳过锁文件），playwright `launch_persistent_context` 打开。绝不在脚本 `add_init_script` 注入过期 token（会覆盖真登录态）。标准启动器 `_swift_browser.py`（`headless=True` + `wait_until='domcontentloaded'`，networkidle 会因画布轮询超时）。
- 工作场所＝**徐翰宇画布**（canvas-v3，ID `1792741545373168`），建「视频生成」节点干活。
- **视频模型（2026-10-27 定版）**：本项目用 **Seedance 2.5**（model id `2087537549234212866`），用户原话「用2.5」。**其他项目再做时他会让我去换**，到时再改 model 字段。
- **分辨率（2026-10-27 定版）**：本项目统一 **720p**（9:16 竖屏）。曾有一段是 480p、其余 720p 不一致，已统一为 720p。

## 视频节点 SOP（对照《长生》项目，最高优先级）
- 粒度：一段＝一个节点，放整段完整提示词（含全部镜头），非一镜头一节点。
- 模式＝全能参考：`modeType:"mixed2video"` + `scene:"reference_video"` + `slashPreset:{scene:"reference_video"}`。
- 提示词真实字段＝`textList`（字符串数组 `['...']`），`params.prompt` 也回读有值但 UI 渲染读 textList，**两者都写**。`page.evaluate(js, arg)` 传大字符串会被静默丢空——改为浏览器只取 token + Python httpx 直连 GET/PUT。
- 绑定结构：imageList/audioList 每项 `{nodeId:'__upload__',label,url,category}`；四个顺序数组 `imageListOrder/audioListOrder/mixedListOrder/videoListOrder` 必须同序；`settings={ratio:'9:16',resolution:'720p',duration,enableSound:true}`。
- 提示词 @格式：顶部「素材与母资产锁定」逐段块 `@图片1~N` + `@音频1~M` 与列表顺序对齐；各 `## Pn` 标题行留 `｜@图片…｜@音频…` 汇总。提取分段提示词**绝不能只从 `## Pn` 标题行截**（会丢素材块）。

## 存读接口（RuoYi）
- GET `/film/canvas/{id}` → `data.canvasJson`(字符串) → JSON.parse → `nodes[]`。
- PUT `/film/canvas` body=`{id,projectId,canvasName,layoutVersion:3,revision,canvasJson(字符串),nodeCount,lastSavedAt}`；**revision 传当前值不 +1**（否则报「数据已被他人修改」）；header 带 `clientid: e5cd7e4891bf95d1d19206ce24a7b32e`。

## 资产库 API
- `GET /prod-api/film/asset/list?projectId=2084833405637513217&assetType=character|prop&pageNum=&pageSize=12&orderByColumn=createTime&isAsc=desc`，响应**顶层** `{total,rows}`（非 data.rows）；`pageSize=50` 返回空，`12` 才正常，要翻全分页。每条含 `id/assetName/coverUrl`（参考图直链）。角色 27 条 / 道具 40 条。
- 音频资产 API 无 url 字段（全 None），音频 url 只能走 UI 绑。
- 选型必须 ViewImage 视觉核验（文件夹含局部/变体图，勿按文件名机械选）。

## 角色参考图（已核验）
- Scarlett `8c365b3`（金白发·精灵尖耳·纯金瞳·深V无袖裙·白底·无戒指无咒印）
- Lucian 常态 `84db457f`（黑丝绒敞襟袍+红内衬斗篷+白褶高领衬衫+宝石胸针·暗红瞳·无翼·白底四视图）；魔化变体 `54b6737c` 带蝙蝠翼，**绝不用**（会替代「用后背迎箭」毁掉贯穿）
- Elowen `f79230d4`（金发高马尾·翼形银冠·尖耳·蓝眼·银白重甲·空手）
- Aldric「大公」 `2114907690261798913` / `82360d71`（银白发灰白胡黑金刺绣高领袍·单人四视图·无权杖）
- 议事大厅 `a1039a2b`（昏暗近夜+壁炉烛台暖光，与「日间冷白光」冲突→提示词处理为冷白主光+保留暖火点缀+禁变夜戏）

## 道具参考图（已核验，已批量绑定）
- 红宝石权杖 `d94f1d23`、侍卫剑(禁卫长刀) `ec9a3672`(有「剑」中文标注)、精灵精钢长剑 `e9739989`(有人手)、黑血倒刺箭 `4ab0e383`、精灵银簪 `3c23ecaa`(金血·有人手·有标注)、血王妃戒 `be065d84`、纯金王血光剑 `b0db7402`(已绑 EP18 P1 作圣光光质·禁出实体剑·特效强化)
- 幽绿咒印 `2084887573` 实为新月藤蔓符印，与剧本狼头冲突→**不绑图、用提示词文字生成**（反向禁令「非新月/藤蔓符印」）
- 「站位」资产 `2114918136263991298` 是他人上传干扰项→**不绑定不参考**
- 道具图通用净化条款：丢弃人手/中文标注/拼图分格/纯灰白底，否则出第三只手或画面文字

## 音频身份（最高优先级）
- 全库 8 条：女主/男主/反派/大公/kael/Bella/Halen/11。
- 「反派」(id `2089650551668412418`)＝**狼王**声，非 Aldric/Lucian；EP17/18 狼王未出场，勿绑 Aldric 段。Aldric＝「大公」(id `2089648148634210305`)。
- 音频 label 是「参考音频 <数字id>」格式（如 `参考音频 2090274275455209473`），**不含中文名**，识别须匹配 url 尾段/数字 id。
- 绑定判据＝本段真实有引号台词的说话人；无音频角色（Elowen）用「音色提示词」文字驱动（##〇 块五维 + **声音**行 + 负面禁令）。

## 提示词撰写铁律（血泪教训）
- 站位/距离必须写死数值（半步≈40cm/一臂≈60cm/贴身=0），物理轨迹定义成固定直线+禁令兜底；禁「数步/不远处/飞扑数米」。
- EP17 P1 挡箭几何：箭射 Scarlett 后心→Lucian 左后半步偏箭道外→推她前移半步+横跨半步入箭道正中背对穹顶→箭自他后背左肩胛入、贯穿左胸透出→中箭者 Lucian，Scarlett 任一部位不触箭、始终他一臂内。
- 时长按真实物理时长（台词词数÷3.2~3.5 词/秒+动作耗时）；无台词纯动作段最易注水；改时长三处同步（标题行/总时长行/settings.duration）。重排时间码 `_apply_duration.py` 线性映射镜头内所有 X.Y 秒时点。
- 提示词尾部残留标题（## Pn 下一段）构建时 rstrip 清理。
- 失效引用禁写：「≤25s」「通用同上」「同前光源」等模型单读失效→展开写全。
