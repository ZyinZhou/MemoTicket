# MemoTicket 后端接口文档 (Alpha 阶段)

**后端运行地址**：`http://127.0.0.1:5000`
*(注：已配置跨域 CORS，前端直接发 Axios 请求即可)*

---

## 1. 获取预设兴趣列表

* **请求方式**：GET
* **请求路径**：`/api/interests`
* **请求参数**：无

**返回成功示例：**

<pre><code>{
  "code": 200,
  "data": [
    {"id": 1, "name": "阅读"},
    {"id": 2, "name": "音乐"}
  ]
}</code></pre>

---

## 2. 用户注册

* **请求方式**：POST
* **请求路径**：`/api/register`
* **请求体 (JSON)**：

<pre><code>{
  "username": "zhangsan",
  "password": "123456",
  "interests": [1, 2]
}</code></pre>

*(注：`interests` 为用户勾选的兴趣ID数组，如果没有选传 `[]`)*

**返回成功示例：**

<pre><code>{ "code": 200, "msg": "注册成功" }</code></pre>

**返回失败示例：**

<pre><code>{ "code": 400, "msg": "用户名已存在" }</code></pre>

---

## 3. 用户登录

* **请求方式**：POST
* **请求路径**：`/api/login`
* **请求体 (JSON)**：

<pre><code>{
  "username": "zhangsan",
  "password": "123456"
}</code></pre>

**返回成功示例：**

<pre><code>{
  "code": 200,
  "msg": "登录成功",
  "user_id": 1,
  "token": "eyJ1c2VyX2lkIjoxfQ..."
}</code></pre>

*(注：前端拿到 `token` 后请存入 `localStorage`，供路由守卫使用)*

**返回失败示例：**

<pre><code>{ "code": 400, "msg": "用户名或密码错误" }</code></pre>

---

## 4. 创建票根

* **请求方式**：POST
* **请求路径**：`/api/tickets`
* **请求头**：`Authorization: Bearer <token>`（登录接口返回的 token）
* **请求体 (JSON)**：

<pre><code>{
  "title": "电影《奥本海默》",
  "type": "电影",
  "rating": 5,
  "content": "音效震撼，值得二刷",
  "event_date": "2026-09-15",
  "venue": "万达影城",
  "interests": [1, 2]
}</code></pre>

*(注：`title` 必填，不超过 100 字；`type` 可选，取值限 电影/书籍/剧本杀/密室/旅游；`rating` 可选，1-5 整数；`content` 可选，体验笔记，不超过 500 字，兼容入参 `memo`；`event_date` 可选，格式 `YYYY-MM-DD`；`venue` 可选，不超过 100 字；`interests` 可选，兴趣ID数组)*

**返回成功示例：**

<pre><code>{
  "code": 200,
  "msg": "创建成功",
  "data": {
    "id": 1,
    "createTime": "2026-11-15 10:00:00"
  }
}</code></pre>

**返回失败示例：**

<pre><code>{ "code": 400, "msg": "票根标题不能为空" }</code></pre>

<pre><code>{ "code": 400, "msg": "票根类型只能为：电影、书籍、剧本杀、密室、旅游" }</code></pre>

<pre><code>{ "code": 400, "msg": "评分必须为1-5的整数" }</code></pre>

<pre><code>{ "code": 401, "msg": "未登录或登录已过期" }</code></pre>

---

## 5. 查询个人票根列表

* **请求方式**：GET
* **请求路径**：`/api/tickets`
* **请求头**：`Authorization: Bearer <token>`
* **请求参数**：无
* **说明**：返回当前用户创建的全部票根，按创建时间倒序；字段名与前端列表页一致

**返回成功示例：**

<pre><code>{
  "code": 200,
  "msg": "查询成功",
  "data": [
    {
      "id": 1,
      "userId": 1,
      "title": "电影《奥本海默》",
      "type": "电影",
      "rating": 5,
      "content": "音效震撼，值得二刷",
      "eventDate": "2026-09-15",
      "venue": "万达影城",
      "createTime": "2026-11-15 10:00:00",
      "interests": [1, 2]
    }
  ]
}</code></pre>

**返回失败示例：**

<pre><code>{ "code": 401, "msg": "未登录或登录已过期" }</code></pre>

---

## 6. 查询票根详情

* **请求方式**：GET
* **请求路径**：`/api/tickets/{id}`
* **请求头**：`Authorization: Bearer <token>`
* **说明**：仅票根创建者可查看

**返回成功示例：**

<pre><code>{
  "code": 200,
  "msg": "查询成功",
  "data": {
    "id": 1,
    "userId": 1,
    "title": "电影《奥本海默》",
    "type": "电影",
    "rating": 5,
    "content": "音效震撼，值得二刷",
    "eventDate": "2026-09-15",
    "venue": "万达影城",
    "createTime": "2026-11-15 10:00:00",
    "interests": [1, 2]
  }
}</code></pre>

**返回失败示例：**

<pre><code>{ "code": 401, "msg": "未登录或登录已过期" }</code></pre>

<pre><code>{ "code": 403, "msg": "无权操作该票根" }</code></pre>

<pre><code>{ "code": 404, "msg": "票根不存在" }</code></pre>

---

## 7. 修改票根

* **请求方式**：PUT
* **请求路径**：`/api/tickets/{id}`
* **请求头**：`Authorization: Bearer <token>`
* **请求体 (JSON)**：

<pre><code>{
  "title": "电影《奥本海默》",
  "type": "电影",
  "rating": 4,
  "content": "重看一遍，依然推荐",
  "interests": [2]
}</code></pre>

*(注：未提交的字段沿用原票根的值；`interests` 传入时整体替换原有兴趣关联，不传则保持不变；仅票根创建者可修改)*

**返回成功示例：**

<pre><code>{ "code": 200, "msg": "修改成功" }</code></pre>

**返回失败示例：**

<pre><code>{ "code": 400, "msg": "日期格式应为 YYYY-MM-DD" }</code></pre>

<pre><code>{ "code": 403, "msg": "无权操作该票根" }</code></pre>

<pre><code>{ "code": 404, "msg": "票根不存在" }</code></pre>

---

## 8. 删除票根

* **请求方式**：DELETE
* **请求路径**：`/api/tickets/{id}`
* **请求头**：`Authorization: Bearer <token>`
* **说明**：仅票根创建者可删除，删除时同步清理其兴趣关联记录

**返回成功示例：**

<pre><code>{ "code": 200, "msg": "删除成功" }</code></pre>

**返回失败示例：**

<pre><code>{ "code": 401, "msg": "未登录或登录已过期" }</code></pre>

<pre><code>{ "code": 403, "msg": "无权操作该票根" }</code></pre>

<pre><code>{ "code": 404, "msg": "票根不存在" }</code></pre>

---

## 9. 创建组队活动

* **请求方式**：POST
* **请求路径**：`/api/activities`
* **请求头**：`Authorization: Bearer <token>`（仅登录用户可创建）
* **请求体 (JSON)**：

<pre><code>{
  "title": "周末剧本杀组队",
  "description": "缺两位推理爱好者，新手友好",
  "event_date": "2026-11-22",
  "venue": "迷之屋体验馆",
  "capacity": 4,
  "interestId": 3
}</code></pre>

*(注：`title` 必填，不超过 100 字；`description` 可选，不超过 500 字；`event_date` 可选，格式 `YYYY-MM-DD`，兼容入参 `eventDate`；`venue` 可选，不超过 100 字；`capacity` 必填，正整数；`interestId` 可选，填写时必须引用已存在的兴趣。新前端发布活动时要求选择兴趣。)*

**返回成功示例：**

<pre><code>{
  "code": 200,
  "msg": "创建成功",
  "data": {
    "id": 1,
    "createTime": "2026-11-18 10:00:00"
  }
}</code></pre>

**返回失败示例：**

<pre><code>{ "code": 400, "msg": "活动标题不能为空" }</code></pre>

<pre><code>{ "code": 400, "msg": "人数上限必须为正整数" }</code></pre>

<pre><code>{ "code": 401, "msg": "未登录或登录已过期" }</code></pre>

---

## 10. 组队活动列表

* **请求方式**：GET
* **请求路径**：`/api/activities`
* **请求参数**：`interestId` 可选，按兴趣编号筛选活动
* **说明**：可匿名浏览；不传 `interestId` 返回全部活动，传入时只返回该兴趣下的活动；有活动时间的按时间升序，同日按创建时间倒序，无活动时间的排在最后

**返回字段说明：**

| 字段 | 类型 | 说明 |
|---|---|---|
| id | 整数 | 活动编号 |
| userId | 整数 | 发起人 ID |
| interestId | 整数/null | 所属兴趣编号 |
| interestName | 字符串/null | 所属兴趣名称 |
| title | 字符串 | 活动标题 |
| description | 字符串/null | 活动描述 |
| eventDate | 字符串/null | 活动时间 |
| venue | 字符串/null | 活动地点 |
| capacity | 整数 | 人数上限 |
| status | 字符串 | 活动状态：招募中 / 已关闭 |
| signupCount | 整数 | 当前参与人数（状态为“已通过”的申请数） |
| createTime | 字符串 | 创建时间 |

*(注：`signupCount` 只统计审批状态为“已通过”的申请；待处理与已拒绝的申请不计入人数)*

**返回成功示例：**

<pre><code>{
  "code": 200,
  "msg": "查询成功",
  "data": [
    {
      "id": 1,
      "userId": 1,
      "interestId": 3,
      "interestName": "剧本杀",
      "title": "周末剧本杀组队",
      "description": "缺两位推理爱好者，新手友好",
      "eventDate": "2026-11-22",
      "venue": "迷之屋体验馆",
      "capacity": 4,
      "status": "招募中",
      "signupCount": 1,
      "createTime": "2026-11-18 10:00:00"
    }
  ]
}</code></pre>

---

## 11. 组队活动详情

* **请求方式**：GET
* **请求路径**：`/api/activities/{id}`
* **请求头**：`Authorization: Bearer <token>` 可选
* **说明**：可匿名浏览，返回活动完整信息与当前参与人数；携带有效 token 时额外返回当前用户的申请状态 `myApplicationStatus`（`null`／`待处理`／`已通过`／`已拒绝`）

**返回成功示例：**

<pre><code>{
  "code": 200,
  "msg": "查询成功",
  "data": {
    "id": 1,
    "userId": 1,
    "title": "周末剧本杀组队",
    "description": "缺两位推理爱好者，新手友好",
    "eventDate": "2026-11-22",
    "venue": "迷之屋体验馆",
    "capacity": 4,
    "status": "招募中",
    "signupCount": 1,
    "createTime": "2026-11-18 10:00:00"
  }
}</code></pre>

**返回失败示例：**

<pre><code>{ "code": 404, "msg": "活动不存在" }</code></pre>

---

## 12. 修改组队活动

* **请求方式**：PUT
* **请求路径**：`/api/activities/{id}`
* **请求头**：`Authorization: Bearer <token>`（仅活动发布者可修改）
* **请求体 (JSON)**：字段同创建接口，支持部分提交，未提交的字段沿用原值；另可传 `status`

<pre><code>{
  "title": "周末剧本杀组队（已满员）",
  "capacity": 5,
  "status": "已关闭"
}</code></pre>

*(注：`status` 取值 `招募中`、`已关闭`；活动关闭后不可再修改；`capacity` 修改后不得小于当前报名人数)*

**返回成功示例：**

<pre><code>{
  "code": 200,
  "msg": "修改成功",
  "data": {
    "id": 1,
    "status": "已关闭"
  }
}</code></pre>

**返回失败示例：**

<pre><code>{ "code": 400, "msg": "人数上限不能小于当前报名人数（2）" }</code></pre>

<pre><code>{ "code": 400, "msg": "活动状态只能为：招募中、已关闭" }</code></pre>

<pre><code>{ "code": 401, "msg": "未登录或登录已过期" }</code></pre>

<pre><code>{ "code": 403, "msg": "无权操作该活动" }</code></pre>

<pre><code>{ "code": 404, "msg": "活动不存在" }</code></pre>

<pre><code>{ "code": 409, "msg": "活动已关闭，不能修改" }</code></pre>

---

## 13. 删除组队活动

* **请求方式**：DELETE
* **请求路径**：`/api/activities/{id}`
* **请求头**：`Authorization: Bearer <token>`（仅活动发布者可删除）
* **说明**：删除活动时一并清除该活动的报名记录，两步在同一事务内完成

**返回成功示例：**

<pre><code>{
  "code": 200,
  "msg": "删除成功"
}</code></pre>

**返回失败示例：**

<pre><code>{ "code": 401, "msg": "未登录或登录已过期" }</code></pre>

<pre><code>{ "code": 403, "msg": "无权操作该活动" }</code></pre>

<pre><code>{ "code": 404, "msg": "活动不存在" }</code></pre>

---

## 14. 申请加入组队

* **请求方式**：POST
* **请求路径**：`/api/activities/{id}/applications`
* **请求头**：`Authorization: Bearer <token>`
* **说明**：只能申请状态为“招募中”的活动；不能申请自己发布的活动；已通过人数达到人数上限时拒绝申请。首次申请状态为“待处理”；曾“已拒绝”的申请可重新提交，复用原申请记录

**返回成功示例：**

<pre><code>{
  "code": 200,
  "msg": "申请成功",
  "data": { "id": 12, "status": "待处理" }
}</code></pre>

**返回失败示例：**

<pre><code>{ "code": 400, "msg": "不能申请自己发布的活动" }</code></pre>

<pre><code>{ "code": 400, "msg": "活动人数已满" }</code></pre>

<pre><code>{ "code": 401, "msg": "未登录或登录已过期" }</code></pre>

<pre><code>{ "code": 404, "msg": "活动不存在" }</code></pre>

<pre><code>{ "code": 409, "msg": "活动已关闭，不能申请" }</code></pre>

<pre><code>{ "code": 409, "msg": "已提交过申请，请等待发布者处理" }</code></pre>

<pre><code>{ "code": 409, "msg": "你已加入该活动" }</code></pre>

---

## 15. 撤回申请 / 退出组队

* **请求方式**：DELETE
* **请求路径**：`/api/activities/{id}/applications`
* **请求头**：`Authorization: Bearer <token>`
* **说明**：撤回当前用户的申请或退出已加入的活动；删除申请记录，已通过者退出后释放名额

**返回成功示例：**

<pre><code>{ "code": 200, "msg": "已撤回申请" }</code></pre>

<pre><code>{ "code": 200, "msg": "已退出活动" }</code></pre>

**返回失败示例：**

<pre><code>{ "code": 401, "msg": "未登录或登录已过期" }</code></pre>

<pre><code>{ "code": 404, "msg": "活动不存在" }</code></pre>

<pre><code>{ "code": 404, "msg": "还没有申请记录" }</code></pre>

---

## 16. 查看活动申请列表

* **请求方式**：GET
* **请求路径**：`/api/activities/{id}/applications`
* **请求头**：`Authorization: Bearer <token>`（仅活动发布者可查看）
* **说明**：返回该活动全部申请，待处理申请排在前面，其次按申请时间倒序

**返回成功示例：**

<pre><code>{
  "code": 200,
  "msg": "查询成功",
  "data": [
    {
      "id": 12,
      "userId": 7,
      "applicantName": "阿七",
      "status": "待处理",
      "createTime": "2026-12-07 10:00:00"
    }
  ]
}</code></pre>

**返回失败示例：**

<pre><code>{ "code": 401, "msg": "未登录或登录已过期" }</code></pre>

<pre><code>{ "code": 403, "msg": "无权操作该活动" }</code></pre>

<pre><code>{ "code": 404, "msg": "活动不存在" }</code></pre>

---

## 17. 审批组队申请

* **请求方式**：PUT
* **请求路径**：`/api/activities/{id}/applications/{applicationId}`
* **请求头**：`Authorization: Bearer <token>`（仅活动发布者可操作）
* **请求体 (JSON)**：

<pre><code>{ "status": "已通过" }</code></pre>

*(注：`status` 只能为 `已通过` 或 `已拒绝`；仅“待处理”申请可审批；通过时不得超出人数上限)*

**返回成功示例：**

<pre><code>{
  "code": 200,
  "msg": "审批成功",
  "data": { "id": 12, "status": "已通过" }
}</code></pre>

**返回失败示例：**

<pre><code>{ "code": 400, "msg": "申请状态只能为：已通过、已拒绝" }</code></pre>

<pre><code>{ "code": 400, "msg": "活动人数已满，不能通过更多申请" }</code></pre>

<pre><code>{ "code": 401, "msg": "未登录或登录已过期" }</code></pre>

<pre><code>{ "code": 403, "msg": "无权操作该活动" }</code></pre>

<pre><code>{ "code": 404, "msg": "活动不存在" }</code></pre>

<pre><code>{ "code": 404, "msg": "申请不存在" }</code></pre>

<pre><code>{ "code": 409, "msg": "该申请已处理，不能重复审批" }</code></pre>

---

## 18. 查询成就列表

* **请求方式**：GET
* **请求路径**：`/api/achievements`
* **请求头**：`Authorization: Bearer <token>`
* **说明**：返回系统设置的全部成就（按展示顺序）及当前登录用户的解锁状态与进度；不同用户仅看到自己的解锁记录。未登录或 Token 失效返回 401。
* **解锁触发/兜底**：业务动作成功时即时判定并写入解锁记录；查询本接口时，若按真实业务数据计算的进度已达标但解锁记录缺失（如历史数据/旧版本遗漏），会按同一规则补写解锁记录后返回（仅达标时写入，唯一约束防重复，不提前解锁）。
* **进度字段**：`progress.current` 为当前完成数，`progress.target` 为达标所需数，`progress.percent` 为完成百分比（0-100）。进度按与解锁判定相同的真实业务数据实时计算。

**返回成功示例：**

<pre><code>{
  "code": 200,
  "msg": "查询成功",
  "data": [
    {
      "code": "INTEREST_STARTER",
      "name": "兴趣启程",
      "description": "注册后完成兴趣选择",
      "unlocked": true,
      "unlockedAt": "2026-12-21 20:00:00",
      "progress": { "current": 1, "target": 1, "percent": 100 }
    },
    {
      "code": "FIRST_SHARE",
      "name": "分享新声",
      "description": "发布第一条体验分享",
      "unlocked": false,
      "unlockedAt": null,
      "progress": { "current": 0, "target": 1, "percent": 0 }
    }
  ]
}</code></pre>

**返回失败示例：**

<pre><code>{ "code": 401, "msg": "未登录或登录已过期" }</code></pre>

---
### 18.1 成就项与解锁规则

| 编码 | 名称 | 展示说明 | 解锁条件 | 数据来源 | 触发时机（业务成功后即时判定） |
|---|---|---|---|---|---|
| `INTEREST_STARTER` | 兴趣初探 | 加入第一个兴趣 | 当前用户存在至少 1 条兴趣加入记录 | `UserInterests` | 注册时选择了兴趣、加入兴趣成功 |
| `FIRST_TICKET` | 首张票根 | 创建第一张票根 | 当前用户创建至少 1 条票根 | `Tickets` | 创建票根成功 |
| `TICKET_MASTER` | 票根达人 | 累计创建 5 张票根 | 当前用户创建至少 5 条票根 | `Tickets` | 创建票根成功 |
| `FIRST_SHARE` | 分享新声 | 发布第一条体验分享 | 当前用户发布至少 1 条未删除分享 | `Shares`（`IsDeleted = 0`） | 发布体验分享成功（`POST /api/community/shares`；旧 `/api/shares` 已下线） |
| `SHARE_MASTER` | 分享达人 | 累计发布 5 条有效分享 | 当前用户发布至少 5 条未删除分享 | `Shares`（`IsDeleted = 0`） | 发布体验分享成功（同上） |
| `FIRST_INTERACTION` | 互动新星 | 首次点赞、收藏或评论分享 | 当前用户在点赞、收藏、评论任一表中存在至少 1 条记录 | `ShareLikes` / `ShareFavorites` / `ShareComments` | 点赞、收藏或评论分享成功 |
| `TEAM_FOUNDER` | 组队发起人 | 创建第一场组队活动 | 当前用户创建至少 1 条组队活动 | `TeamActivities` | 创建组队活动成功 |
| `TEAM_JOINER` | 组队新星 | 首次报名并被通过加入组队 | 当前用户存在至少 1 条状态为“已通过”的报名记录 | `TeamActivityApplications`（`Status = N'已通过'`） | 活动创建者审批报名通过时，为报名通过的用户解锁 |

*(注：成就定义与用户解锁记录表由 `database/achievement_schema.sql` 创建，需先执行该迁移脚本)*
