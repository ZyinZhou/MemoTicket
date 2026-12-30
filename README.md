# MemoTicket 前端

记录并分享每一次值得回忆的体验：兴趣社区、体验分享、票根管理。

技术栈：Vue 3（`<script setup>`）+ Vite + Vue Router + Element Plus + Axios。

## 启动

```bash
npm install
npm run dev      # 开发环境，默认 http://localhost:5173
npm run build    # 生产构建
```

后端默认地址为 `http://127.0.0.1:5000`，可在 `src/utils/request.js` 中调整。

## 社区与分享模块

| 路由 | 说明 | 登录 |
| --- | --- | --- |
| `/community` | 兴趣社区首页：数据概览、兴趣分类、热门分享、社区公约 | 否 |
| `/community/feed` | 社区动态列表：关键词搜索、兴趣筛选、最新/最热排序、分页 | 否 |
| `/share/create` | 发布体验分享：表单校验 + 实时预览 | 是 |
| `/share/:id/edit` | 编辑体验分享：仅作者本人，复用发布表单并回填 | 是 |
| `/share/:id` | 分享详情：正文、关联票根、点赞/收藏、评论，作者可见编辑/删除 | 否（互动需登录） |
| `/my/shares` | 我的分享：个人分享列表，支持查看、编辑、删除 | 是 |
| `/achievements` | 我的成就：成就进度概览、筛选、徽章卡片与空/错/加载状态 | 是 |
| `/interests` | 旧入口，重定向到 `/community` | 否 |

相关文件：

```
src/api/community.js               社区接口封装（含演示模式开关）
src/mock/community.js              本地演示数据（localStorage 持久化）
src/components/CommunityPage.vue   社区公共布局与导航
src/components/ShareCard.vue       动态卡片（列表与预览复用）
src/views/CommunityHome.vue        兴趣社区首页
src/views/CommunityFeed.vue        社区动态列表
src/views/ShareCreate.vue          发布 / 编辑体验分享（同一表单）
src/views/ShareDetail.vue          分享详情（作者可见编辑/删除）
src/views/MyShares.vue             我的分享列表
src/views/Achievements.vue         我的成就展示
src/api/achievement.js             成就接口封装（含演示开关与字段归一化）
src/mock/achievement.js            成就演示数据
docs/achievements-api.md           成就页面联调说明（提交给 A）
src/utils/format.js                相对时间与摘要格式化
```

### 演示模式（后端接口未就绪时）

`src/api/community.js` 中的 `COMMUNITY_DEMO_MODE = true` 会使用本地演示数据，
无需后端即可完整浏览、点赞、评论、发布、编辑和删除，操作结果在刷新后仍然保留。

- 演示数据存于 `localStorage` 的 `memoticket_community_demo_v3`，清空该键可重置；
- 演示数据自带一篇“我的分享”，登录后可在「我的分享」里直接体验编辑、删除；
- 后端社区接口就绪后，把开关改为 `false`，即可切换到真实请求，页面代码无需改动。

### 后端接口约定

演示模式封装了以下接口，返回结构统一为 `{ code: 200, msg, data }`。
**写入与查询参数使用下划线命名**，与已有票根接口的 `event_date` 保持一致；
读取响应兼容下划线与驼峰两种命名，均在 `src/api/community.js` 中归一化为页面使用的驼峰结构。

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/community/overview` | 首页聚合：`{ stats, interests, hot }` |
| GET | `/api/community/feed` | 动态列表，参数 `interest_id`、`sort=latest｜hot`、`keyword`、`page`、`page_size`，返回 `{ list, total, page, page_size }` |
| GET | `/api/community/shares/:id` | 分享详情 |
| GET | `/api/community/shares/mine` | 我的分享列表，参数 `page`、`page_size`，返回 `{ list, total, page, page_size }`（按登录用户过滤） |
| POST | `/api/community/shares` | 发布分享：`{ title, content, rating, interest_id, ticket_id, tags, images }` |
| PUT | `/api/community/shares/:id` | 修改分享，请求体同上；服务端需校验作者身份 |
| DELETE | `/api/community/shares/:id` | 删除分享；服务端需校验作者身份 |
| POST | `/api/community/shares/:id/like` | 点赞 / 取消点赞 |
| POST | `/api/community/shares/:id/favorite` | 收藏 / 取消收藏 |
| GET | `/api/community/shares/:id/comments` | 评论列表 |
| POST | `/api/community/shares/:id/comments` | 发表评论：`{ content }` |

动态对象读取兼容字段：`id / share_id`、`title`、`content`、`author{id/nickname/color}`
（也兼容 `user{user_id/username}`）、`interest_id`、`interest_name`、`rating`、`tags`、`images`、
`ticket{ticket_id,title,type,event_date,venue}`、`like_count`、`favorite_count`、`comment_count`、
`is_liked`、`is_favorited`、`create_time`。页面内部统一使用驼峰字段。

### 票夹与票根

- `TicketEdit.vue` 新增兴趣多选：加载 `GET /api/interests`，提交时在票根 payload 中带
  `interests: [兴趣 id...]`；编辑时从 `GET /api/tickets/:id` 回显，兼容
  `interests / interestIds / interest_ids / interest / interest_id / interestId`。
- `TicketList.vue` 新增按兴趣筛选和兴趣列：优先使用列表返回的兴趣字段，若列表未返回任何兴趣字段，
  在筛选时按需补拉票根详情再判断。
- 票夹重命名：点击标题旁「重命名」，保存在 localStorage（键
  `memoticket_ticket_folder_<user_id>`，默认「我的票夹」），支持 1-20 个字符，刷新后保留。
- 旧票根布局兼容：`src/utils/ticket.js` 统一归一化
  `ticket_name / name / title`、`event_date / date`、`place / venue`、`note / content`、
  `score / rating`、`interest_id / interestIds` 等字段；`src/api/ticket.js` 已在读取时自动归一化。
- Mock 数据同时包含新布局票根与旧布局票根各一张，便于本地验证兼容逻辑。

### 分享的发布与管理

- 票夹列表每行提供「分享」按钮，跳转 `/share/create?ticketId=<id>`，发布页会自动选中该票根，
  并带入标题、评分和类型标签，补充正文即可发布。
- 发布页的「关联我的票根」下拉框来自 `GET /api/tickets`（真实模式）或演示票根，
  选中后自动带入评分、类型标签，并保存票根快照（名称、类型、日期、地点）。
- 详情页只在作者本人登录时显示「编辑分享 / 删除」；`/share/:id/edit` 会再次校验作者身份，
  非作者访问会被重定向回详情页。
- 「我的分享」按发布时间倒序分页，支持查看、编辑、删除；删除后同步清除评论与点赞/收藏记录。
- 前端校验只是体验优化，真实模式下后端仍必须按 token 校验作者归属。

### 成就展示

- 页面 `/achievements` 从 `GET /api/achievements`（Bearer token）读取当前用户成就；
- 演示模式由 `src/api/achievement.js` 的 `ACHIEVEMENT_DEMO_MODE` 控制，演示数据见 `src/mock/achievement.js`；
- 响应支持 `{ list, stats }` 或直接数组，字段兼容下划线/驼峰命名，页面内部统一归一化；
- 页面包含加载骨架、空状态、筛选空状态、错误重试与成就进度概览；
- 详细字段和联调步骤见 `docs/achievements-api.md`。

### 登录与回跳

`/share/create`、`/tickets` 等需要登录的页面由路由守卫拦截，跳转登录页时带上 `redirect` 参数，
登录成功后回到原页面；从登录页直接登录则默认回到首页 `/`。
注册成功后会尝试自动登录，成功则直接进入首页，失败时同样回到首页，可在顶部重新登录
（`src/router/index.js`、`src/views/Login.vue`、`src/views/register.vue`）。

### 页面导航

社区页面与票夹、分享管理、成就相关页面（`/tickets`、`/ticket/:id`、`/ticket/edit/:id?`、`/my/shares`、
`/share/create`、`/share/:id/edit`、`/achievements`）共用同一套顶部导航，
「首页」指向 `/`（落地页），「我的票夹 / 我的分享 / 社区动态 / 我的成就」在当前页面会高亮。
