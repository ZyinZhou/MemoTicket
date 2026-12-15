请直接**全选并覆盖**你 `api.md` 里面的所有内容。下面是更新了完整 CRUD 和权限校验的最终版接口文档：

```markdown
# 兴趣分享平台 API 接口文档

## 通用说明
- 基础地址: `http://127.0.0.1:5000`
- 需要登录的接口，必须在请求头（Headers）中携带：`Authorization: Bearer <token>`
- 返回格式均为 JSON，包含 `code` (200为成功), `msg` (提示), `data` (数据)
- **错误处理**：
  - 若返回 `code: 401`，代表 Token 过期或未登录，前端应清除本地 Token 并跳转至登录页。
  - 若返回 `code: 403`，代表越权操作（例如尝试删除别人的分享），前端应提示“无权操作”。

## 1. 用户认证

- **注册**：`POST /api/register`
  - 参数：`{"username": "xxx", "password": "xxx", "interests": [1, 2]}` (interests选填)

- **登录**：`POST /api/login`
  - 参数：`{"username": "xxx", "password": "xxx"}`
  - 返回：包含 `token` 和 `user_id`

- **退出**：`POST /api/logout` (需认证)

## 2. 用户信息

- **获取个人信息**：`GET /api/user/profile` (需认证)

- **修改个人信息**：`PUT /api/user/profile` (需认证)
  - 参数：`{"nickname": "昵称", "avatar_url": "头像链接", "bio": "签名"}`

## 3. 兴趣模块

- **获取预设兴趣**：`GET /api/interests`

- **搜索兴趣**：`GET /api/interests/search?q=关键字`

- **创建自定义兴趣**：`POST /api/interests` (需认证)
  - 参数：`{"name": "新兴趣"}`

- **加入兴趣**：`POST /api/interests/{id}/join` (需认证)

- **退出兴趣**：`DELETE /api/interests/{id}/quit` (需认证)

## 4. 分享模块（体验 / 推荐 / 避雷 CRUD）

### 4.1 获取分享类型字典 (用于渲染前端 Tab)
- **接口**：`GET /api/shares/types`
- **说明**：无需认证。
- **返回示例**：
```json
{
  "code": 200,
  "data": [
    { "value": 0, "label": "体验" },
    { "value": 1, "label": "推荐" },
    { "value": 2, "label": "避雷" }
  ]
}
```

### 4.2 发布分享 (Create)
- **接口**：`POST /api/shares` (需认证)
- **参数**：
```json
{
  "title": "标题",
  "content": "内容",
  "interest_id": 1, 
  "share_type": 1, 
  "rating": { 
    "target_name": "推荐或避雷的对象名称", 
    "score": 5 
  }
}
```
- **规则说明**：
  - `share_type`：`0`=体验，`1`=推荐，`2`=避雷。
  - 当 `share_type` 为 `1` 或 `2` 时，**必须**携带 `rating` 对象，且 `target_name` 必填，`score` 为 1~5 的整数（选填）。
  - 当 `share_type` 为 `0` 时，无需携带 `rating`。

### 4.3 分享列表查询 (Read 列表)
- **接口**：`GET /api/shares?page=1&page_size=10&share_type=1&interest_id=8` (无需认证)
- **参数说明**：
  - `page` (选填)：页码，默认 1。
  - `page_size` (选填)：每页数量，默认 10，最大 50。
  - `share_type` (选填)：不传代表全部；传 1 代表只看推荐；传 2 代表只看避雷。
  - `interest_id` (选填)：按特定兴趣筛选。
- **⚠️ 重要返回结构变动（前端必看）**：
```json
{
  "code": 200,
  "data": {
    "list": [
      {
        "share_id": 12,
        "title": "这家火锅店绝了",
        "content": "内容...",
        "share_type": 1,
        "share_type_label": "推荐",
        "created_at": "2026-06-01 12:00:00",
        "interest": { "id": 8, "name": "美食" },
        "author": {
          "user_id": 3,
          "username": "alice",
          "nickname": "小明",
          "avatar_url": "https://..."
        },
        "rating": { "target_name": "蜀大侠火锅", "score": 5 }
      }
    ],
    "pagination": {
      "page": 1, "page_size": 10, "total": 23, "total_pages": 3
    }
  }
}
```
*(注：前端取列表数据请从 `res.data.data.list` 取值，分页信息从 `res.data.data.pagination` 取值)*

### 4.4 分享详情查询 (Read 详情)
- **接口**：`GET /api/shares/{share_id}` (无需认证)
- **说明**：用于详情页展示。返回结构基本与列表的单个对象相同，但作者信息中会多出一个 `author.bio`（签名）字段。若分享不存在或被删除，返回 `code: 404`。

### 4.5 修改分享 (Update，新增)
- **接口**：`PUT /api/shares/{share_id}` (需认证)
- **权限限制**：只能修改自己发布的分享，否则返回 `code: 403`。
- **参数**（支持部分更新，传什么改什么，不传的不变）：
```json
{
  "title": "修改后的标题",
  "content": "修改后的内容",
  "interest_id": 2,
  "share_type": 0
}
```
- **规则说明**：
  - 如果修改 `share_type` 为 `0` (体验)，原本的评分数据会被自动清空。
  - 如果修改 `share_type` 为 `1` 或 `2`，**必须**携带 `rating` 对象进行同步更新或新增。

### 4.6 删除分享 (Delete)
- **接口**：`DELETE /api/shares/{share_id}` (需认证)
- **权限限制**：只能删除自己发布的内容，否则返回 `code: 403`。
- **说明**：执行软删除（数据库 `IsDeleted=1`），成功返回 `code: 200`。
```