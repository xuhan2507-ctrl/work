# Swift AI 平台接口手册

平台：`https://swiftstorm.cn`（SwiftStorm，后端是 RuoYi 框架）
所有接口前缀：`/prod-api/film/`

---

## 一、鉴权

### token 从哪来

存在浏览器的 `localStorage` 里，键名：

```
ai-video-web:token
```

这个值是一段 **JSON 字符串**（带引号），所以要 `JSON.parse` 两层。

浏览器控制台里最快拿到可复制结果的方法：

```javascript
copy(JSON.parse(localStorage.getItem('ai-video-web:token')))
```

### 每个请求必带的两个头

```http
Authorization: Bearer <token>
clientid: e5cd7e4891bf95d1d19206ce24a7b32e
Content-Type: application/json
```

`clientid` 是固定的应用标识，不是密钥。

### 401 怎么办

token 过期。重新取一个，别去猜。

---

## 二、画布：读

```
GET /prod-api/film/canvas/{canvasId}
```

返回结构：

```json
{
  "code": 200,
  "data": {
    "id": "1792741545373168",
    "projectId": "2084833405637513217",
    "canvasName": "徐翰宇画布",
    "revision": 776,
    "nodeCount": 31,
    "canvasJson": "{\"nodes\":[...],\"edges\":[...]}"   // ← 字符串，需要再 parse 一次
  }
}
```

**关键点**：`canvasJson` 是**字符串**，不是对象。要 `json.loads(data["canvasJson"])` 才能拿到 `nodes` / `edges`。

节点结构：

```json
{
  "id": "v-xxxxx",
  "type": "custom",
  "position": {"x": 100, "y": 200},
  "data": {
    "name": "EP19 第1段",
    "action": "video_generate",
    "params": { ... }
  }
}
```

找视频节点：`data.action == "video_generate"`。

---

## 三、画布：写（整张覆盖）

```
PUT /prod-api/film/canvas
```

请求体：

```json
{
  "id": "1792741545373168",
  "projectId": "2084833405637513217",
  "canvasName": "徐翰宇画布",
  "layoutVersion": 3,
  "revision": 776,
  "canvasJson": "{...完整 JSON 字符串...}",
  "nodeCount": 31,
  "lastSavedAt": 1793750000000
}
```

- `revision` 传**当前值**，不要 +1（见 rules R1）
- `canvasJson` 是字符串，`json.dumps(..., ensure_ascii=False)`
- `nodeCount` 与 `canvasJson.nodes` 的实际长度一致
- `lastSavedAt` 是毫秒时间戳

### 常见报错

| 报错 | 原因 | 处理 |
|---|---|---|
| `数据已被他人修改` | revision 过期 | 重新 GET 拿最新 revision 再写 |
| 400 请求参数格式错误 | 字段类型不对（常见：该传 list 传了 dict） | 检查 body 结构 |
| 200 但内容没变 | 你可能改的是 `params.prompt` 而 UI 读的是 `params.textList` | 两个都写 |

---

## 四、画布：局部改（batch）

```
POST /prod-api/film/canvas/batch
```

适合只改几个节点、不想整张覆盖的场景。带 revision 乐观锁。

```json
{
  "pages": [{
    "canvasId": "1792741545373168",
    "revision": 776,
    "nodes": {
      "create": [ {...完整节点...} ],
      "update": [ {...完整节点...} ],
      "delete": ["v-abc123", "v-def456"]
    },
    "edges": {
      "create": [ {...完整边...} ],
      "delete": ["e-abc123"]
    }
  }]
}
```

**注意**：

- `delete` 用 **list**（`["id1","id2"]`）。用 dict `{id:{}}` 会 400，而且**静默失败**——返回错误但你以为删了
- 删除与新建**不要塞进同一次调用**，容易 400
- 任何 `update` 都要发完整对象（见 rules R2）
- 失败后 revision 会失步，重试前必须重新 GET

---

## 五、视频节点字段（完整）

```json
{
  "params": {
    "model": "2087537549234212866",
    "modeType": "mixed2video",
    "scene": "reference_video",
    "slashPreset": {"scene": "reference_video"},
    "settings": {
      "ratio": "9:16",
      "resolution": "720p",
      "duration": 14,
      "enableSound": true
    },
    "prompt": "完整提示词",
    "textList": ["完整提示词"],
    "imageList": [
      {"nodeId": "__upload__", "url": "https://...png", "label": "参考图片", "category": "character"}
    ],
    "audioList": [
      {"nodeId": "__upload__", "url": "https://...mp3", "label": "参考音频 xxx", "category": "audio"}
    ],
    "imageListOrder": ["__upload__", "__upload__"],
    "audioListOrder": ["__upload__"],
    "mixedListOrder": ["__upload__", "__upload__", "__upload__"],
    "videoList": [],
    "videoListOrder": []
  }
}
```

**要点**：

- `prompt` 和 `textList[0]` **两个都要写**。UI 渲染读 `textList`，但部分逻辑读 `prompt`
- `modeType: "mixed2video"` + `scene: "reference_video"` = 页面上的「**全能参考**」模式
- 四个顺序数组必须与列表**同长同序**；`mixedListOrder` = 先 imageList 后 audioList 的 nodeId 拼接
- `imageList` 的 `category` 要么 `character` 要么 `prop`。婚戒标成 `character` 是错的（已修过一次）
- `nodeId` 统一占位 `"__upload__"`（走 URL 直绑，不依赖画布上的素材节点）

---

## 六、资产库

### 通用资产列表

```
GET /prod-api/film/asset/list?projectId={pid}&assetType={type}&pageNum=1&pageSize=12&orderByColumn=createTime&isAsc=desc
```

- `assetType`：`character` / `prop` / `scene` / `audio`
- **`pageSize` 必须 ≤12**，填 50 会返回空（见 rules R9）
- 响应在**顶层**：`{ "total": 27, "rows": [...] }`，不是 `data.rows`
- 每项关键字段：`id`、`assetName`、`coverUrl`（参考图直链）

要拿全部：按 `total` 翻页，`pageNum` 递增。

### 角色（带定妆图）

```
GET /prod-api/film/character/list
```

比 `asset/list` 多一个 `fileUrl` 字段。

### 音频（唯一能拿到 URL 的地方）

```
GET /prod-api/film/audio/list
```

`asset/list?assetType=audio` 的 `voiceFileUrl` 是 **null**，拿不到 URL。要找可播放地址走这个接口，或者从已跑通的节点里复制。

### 剧本

```
GET /prod-api/film/script/list?projectId={pid}&orderByColumn=sortOrder&isAsc=asc
```

字段：`scriptTitle`、`content`、`sortOrder`。

---

## 七、页面地址规律

```
https://swiftstorm.cn/projects/{projectId}/canvas-v3/{canvasId}
```

画布是 **canvas-v3**。`canvasId` 与 `projectId` 不是一回事，别混。

---

## 八、浏览器登录态（自动取 token）

平台登录态存在 **Edge 的 localStorage** 里，Cookie 文件被运行中的 Edge 锁住复制不了，但 localStorage 足够过鉴权。

做法：

1. 复制 `C:/Users/<用户>/AppData/Local/Microsoft/Edge/User Data` 下的 `Local State` + `Profile 1`（Preferences / Network / Local Storage / Session Storage / IndexedDB）到临时目录
2. 用 playwright `launch_persistent_context(user_data_dir=临时目录)` 打开目标页
3. `page.evaluate` 读 `localStorage.getItem('ai-video-web:token')`
4. 取到后立刻 `ctx.close()` 并删临时目录

**不要**直接指向正在使用的原 profile 目录（文件被锁，会启动失败或被踢下线）。
**不要**用 `add_init_script` 注入 token（会覆盖真实登录态）。

参考实现：`core/scripts/swift_client.py` 里的 `token_from_browser()`。
