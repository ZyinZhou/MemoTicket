# Beta 第 4 周接口联调与验收记录

> 日期：2026-12-12（2026-12-13 补充正式入口回归）
> 负责人：A（项目负责人／全栈）
> 范围：分享、推荐／避雷、组队三条主链路的接口路径与字段统一、前后端联调、Beta 全流程回归
> 环境：前端 `http://127.0.0.1:5173`（`memoticket-frontend`），后端 `http://127.0.0.1:5000`，数据库 SQL Server `InterestDB`

## 1. 本轮结论

| 项 | 状态 | 说明 |
|---|---|---|
| 推荐／避雷后端接入实际运行入口 | 已完成 | `backend/app.py` 注册 `share_bp`，统一挂载到 `/api` 前缀；`/api/shares/types` 由 404 变为 200；`share_api.py` 数据库连接改为读取环境变量，不再绑定 `SQLEXPRESS` |
| 推荐／避雷前端入口与页面 | 已完成 | 新增 `/recommendation` 路由、社区导航与首页入口；页面由 mock 改为真实调用 `/api/shares` |
| 分享模块联调 | 已完成 | `/api/community/*` 保持原路径，本轮回归通过 |
| 组队模块联调 | 已完成 | `/api/activities/*` 保持原路径，本轮回归通过 |
| 接口路径与字段约定 | 已完成（见第 2 节） | 以 `backend/app.py` 实际注册的蓝图为基线冻结 |
| Beta 全流程回归 | 已完成（1 项已知不一致，见第 6 节） | 接口检查 51 项：50 通过、1 项与文档约定不一致；浏览器检查 8 项通过 |
| 正式入口回归 | 已完成 | 用户本机设置 `MEMOTICKET_DB_PASSWORD` 后用 `python backend/app.py` 回归，合并前后各跑一次，均为 51 项中 50 通过，与集成认证结果一致 |
| 同步远程 beta | 已完成 | 合并 `origin/beta` 4 个新提交（#38／#47 组队修复、后端路由重构）；`backend/app.py` 冲突采用上游结构，并补回被遗漏的统一扩展 |
| 前端构建 | 已通过 | `vite build` 输出到临时目录，未改动仓库 `dist` |

## 2. 统一后的接口约定

### 2.1 通用约定

- 后端入口以 `backend/app.py` 为准，前端请求基地址 `http://127.0.0.1:5000`。
- 成功响应统一为 `{ "code": 200, "msg": "...", "data": ... }`；失败时 `code` 与 HTTP 状态码一致。
- 需登录接口使用请求头 `Authorization: Bearer <token>`。
- 新增 Beta 接口字段使用 camelCase；Alpha 已存在接口的字段命名保持不变。
- 例外：推荐／避雷接口沿用 D 在 `backend/api.md` 中约定的 snake_case（`share_type`、`interest_id`、`page_size`、`rating.target_name`），前端封装层按此传参，不做字段改名，避免与后端文档和数据表列名不一致。
- 前端请求统一走 `src/utils/request.js`，由拦截器附加 token、统一提示错误，并在 401 时清理登录态。

### 2.2 推荐／避雷（`backend/share_api.py`）

| 方法 | 路径 | 鉴权 | 关键字段 | 说明 |
|---|---|---|---|---|
| GET | `/api/shares/types` | 否 | `value`、`label` | 返回 `0 体验 / 1 推荐 / 2 避雷` |
| GET | `/api/shares` | 否 | `share_type`、`interest_id`、`page`、`page_size` | 返回 `data.list` 与 `data.pagination` |
| GET | `/api/shares/{id}` | 否 | `share_id`、`share_type`、`rating`、`author` | 详情；作者信息含 `bio` |
| POST | `/api/shares` | 是 | `title`、`content`、`interest_id`、`share_type`、`rating.target_name`、`rating.score` | `share_type` 为 1／2 时 `rating.target_name` 必填；`score` 可选，取值 1–5 |
| DELETE | `/api/shares/{id}` | 是 | — | 仅作者可删，软删除 |

注册方式：`app.register_blueprint(share_bp, url_prefix='/api')`。`share_api.py` 内部路由保持 `/shares*`，由注册前缀补齐 `/api`，避免修改 D 的模块内部路径。

### 2.3 体验分享（`backend/community_share_api.py`）

| 方法 | 路径 | 鉴权 | 说明 |
|---|---|---|---|
| GET | `/api/community/overview` | 否 | 社区首页聚合数据 |
| GET | `/api/community/feed` | 否 | 动态列表，参数 `interestId`、`sort`、`keyword`、`page`、`pageSize` |
| GET | `/api/community/shares/mine` | 是 | 我的分享 |
| GET | `/api/community/shares/{id}` | 否 | 分享详情 |
| POST | `/api/community/shares` | 是 | 发布分享，字段 `title`、`content`、`interestId`、`ticketId`、`rating`、`tags`、`images` |
| PUT | `/api/community/shares/{id}` | 是 | 修改分享，仅作者 |
| DELETE | `/api/community/shares/{id}` | 是 | 删除分享，仅作者 |
| POST | `/api/community/shares/{id}/like` | 是 | 点赞／取消点赞 |
| POST | `/api/community/shares/{id}/favorite` | 是 | 收藏／取消收藏 |
| GET / POST | `/api/community/shares/{id}/comments` | 否／是 | 评论列表／发表评论 |

### 2.4 组队活动（`backend/team_api.py`）

| 方法 | 路径 | 鉴权 | 说明 |
|---|---|---|---|
| GET | `/api/activities` | 否 | 列表，支持 `interestId` 筛选 |
| POST | `/api/activities` | 是 | 创建，字段 `title`、`description`、`eventDate`、`venue`、`capacity`、`interestId` |
| GET | `/api/activities/{id}` | 可选 | 详情，携带 token 时返回 `myApplicationStatus` |
| PUT | `/api/activities/{id}` | 是 | 修改，仅发布者；关闭后返回 409 |
| DELETE | `/api/activities/{id}` | 是 | 删除，仅发布者，同时清理报名记录 |
| POST / DELETE | `/api/activities/{id}/applications` | 是 | 申请加入／撤回或退出 |
| GET | `/api/activities/{id}/applications` | 是 | 申请列表，仅发布者 |
| PUT | `/api/activities/{id}/applications/{applicationId}` | 是 | 审批，仅发布者 |

## 3. 本轮改动文件

| 文件 | 改动 |
|---|---|
| `backend/app.py` | `share_bp` 与 `/api` 前缀由上游 `c10b155` 统一注册；本轮合并后补回 `memoticket_db_connection` / `memoticket_token_serializer` 统一扩展（社区分享、用户模块依赖） |
| `backend/share_api.py` | 数据库连接改为读取 `MEMOTICKET_DB_PASSWORD` / `MEMOTICKET_DB_SERVER`，与其他模块保持一致（配置改动由 D 提出，经确认由 A 单独提交，未改动业务逻辑） |
| `memoticket-frontend/src/api/recommendation.js` | 新增推荐／避雷接口封装 |
| `memoticket-frontend/src/views/Recommendation.vue` | mock 页面改为真实接口：列表、推荐／避雷切换、发布、详情、删除、分页、登录校验 |
| `memoticket-frontend/src/router/index.js` | 新增 `/recommendation` 路由 |
| `memoticket-frontend/src/components/CommunityPage.vue` | 社区导航新增“推荐避雷”入口 |
| `memoticket-frontend/src/views/Home.vue` | 首页导航与入口卡片新增“推荐避雷” |

未改动：旧 `frontend/` 目录、`docs/阶段任务记录.md`（仅本地更新）、其他成员未提交的工作区改动。

说明：`backend/share_api.py` 的数据库连接配置改动来自 D 的工作区，经确认由 A 单独提交，使 `beta` 分支上的 `/api/shares` 不再依赖 `localhost\SQLEXPRESS` 与硬编码密码。

合并说明（2026-12-13）：`origin/beta` 已前进 4 个提交，其中 `c10b155`、`35880d6` 重写了 `backend/app.py`（改为 `auth_api`／`interest_api`／`share_api` 蓝图 + 统一 `/api` 前缀）。冲突按上游结构解决，原“注册 `share_bp`”提交被吸收；合并后发现上游遗漏 `app.extensions['memoticket_db_connection']` 与 `app.extensions['memoticket_token_serializer']`，导致 `/api/community/*`、`/api/user/profile` 直接 500，本轮已补回并复测。

## 4. 运行时接口回归

### 4.1 方法

- 使用临时账号 `beta3_team_app_1207`（user_id 3008）作为活动发布者与内容作者。
- 运行脚本额外注册一个临时账号用于非作者权限与报名流程，测试结束后已删除该账号及其关联数据。
- 回归分两次执行：第一次本机 `sa` 密码未在环境中提供，使用仓库外启动器 + Windows 集成认证连接同一个 `InterestDB`；第二次由用户在本机设置 `MEMOTICKET_DB_PASSWORD` 后，用 `python backend/app.py` 正式入口重跑，两次结果一致。
- 正式入口进程确认为 `python backend/app.py`，`/api/login` 返回 200 并取得登录 token。
- 合并 `origin/beta` 后（2026-12-13）用正式入口再执行一次：先发现 `/api/community/overview`、`/api/user/profile` 因缺少扩展 500，补回扩展注册后恢复 200；正式入口结果为 51 项中 50 通过，不一致项仍为 R-14。
- 临时分享、活动、申请、账号均已清理；回归脚本与启动器位于仓库外的临时目录，未提交。

### 4.2 结果汇总

| 模块 | 检查项 | 通过 | 不一致 |
|---|---:|---:|---:|
| 登录与临时账号 | 3 | 3 | 0 |
| 推荐／避雷 | 14 | 13 | 1 |
| 体验分享 | 11 | 11 | 0 |
| 组队活动 | 23 | 23 | 0 |
| 合计 | 51 | 50 | 1 |

两次执行（集成认证启动器、正式入口 `backend/app.py`）结果相同，唯一不一致均为 R-14：重复删除 `/api/shares/{id}` 返回 200。

关键通过项：

- 推荐／避雷：类型字典、未登录发布 401、缺少目标名称 400、评分越界 400、推荐与避雷发布、列表按 `share_type` 过滤、详情、缺失 404、非法分页 400、作者删除、删除后 404。
- 体验分享：首页聚合、动态列表、发布、详情、点赞、收藏、评论、修改、删除、删除后 404。
- 组队活动：列表、未登录创建 401、创建、详情、非作者修改／删除 403、申请自己的活动 400、首次申请、重复申请 409、非作者查看申请 403、作者查看申请、审批通过、人数统计、重复审批 409、退出、人数回退、人数上限 0 返回 400、修改、关闭、关闭后修改 409、关闭后申请 409、删除、删除后 404。

## 5. 浏览器回归

使用 `memoticket-frontend` 开发服务器，页面请求真实后端。

| 编号 | 操作 | 结果 |
|---|---|---|
| B-01 | 打开 `/recommendation` | 页面正常渲染，导航含“推荐避雷”，列表请求 200，无控制台错误 |
| B-02 | 登录后发布推荐（标题／正文／推荐对象／兴趣“电影”） | 发布成功，列表由 0 条变为 1 条，卡片显示目标、兴趣、作者、时间 |
| B-03 | 切换到“避雷” | 列表切换为避雷数据（当前 0 条），再切回推荐恢复 1 条 |
| B-04 | 点击推荐卡片打开详情 | 显示推荐对象、关联兴趣、发布人、发布时间与删除按钮 |
| B-05 | 在详情中删除 | 删除成功，列表恢复 0 条，无控制台错误 |
| B-06 | 打开 `/` | 首页导航与入口卡片均出现“推荐避雷” |
| B-07 | 打开 `/teams` | 组队活动页面正常加载，无控制台错误 |
| B-08 | 打开 `/community/feed` | 社区动态正常加载，无控制台错误 |

前端构建：`vite build` 通过，`Recommendation` 页面产物正常生成；输出目录为临时目录，仓库 `dist` 未改动。

## 6. 已知不一致与待确认

| 事项 | 状态 | 说明 |
|---|---|---|
| 重复删除推荐／避雷仍返回 200 | 待统一 | `DELETE /api/shares/{id}` 的 UPDATE 未限定 `IsDeleted = 0`，重复删除返回 200；D 的文档约定为 404。本轮不修改 D 的业务逻辑，记录后统一 |
| 删除不存在／非本人内容均返回 403 | 待统一 | 当前返回“无权删除或分享不存在”403，文档对“不存在”约定为 404 |
| `PUT /api/shares/{id}` | 未实现 | `backend/api.md` 描述了修改接口，但 `share_api.py` 当前只有发布、列表、详情、删除；推荐／避雷页面暂未使用修改功能 |
| 两套分享数据模型 | 待确认 | `Shares` 与 `CommunityPosts` 并存，本轮未改表结构；分享主链路使用 `Shares` |
| 环境变量依赖 | 运行前置 | `backend/app.py` 与各蓝图要求 `MEMOTICKET_DB_PASSWORD`；未设置时后端无法连接数据库 |
| 登录接口归属 | 已统一 | 合并后 `/api/login`、`/api/register` 由 `auth_api` 提供（`conn = None` 保护，已无旧 `UnboundLocalError` 问题），前端路径与返回字段不变 |
| 组队多人达到上限分支 | 待补跑 | 本轮覆盖单申请人完整流程与修改／删除边界；多账号同时申请达到容量上限的分支仍由 E 在 #38 补跑 |
| F 的测试报告 | 待更新 | #44 报告基于旧 `v0.2.0` 构建，尚未覆盖本轮推荐／避雷真实接口页面 |
| 未提交的他人改动 | 保持原样 | 根目录 `app.py`、`backend/auth_api.py`、`backend/community_api.py`、旧 `frontend/*`、`memoticket-frontend/dist` 等未纳入本轮提交 |

## 7. 后续建议

1. 统一 `DELETE /api/shares/{id}` 的错误码：不存在返回 404，非作者返回 403，并补充重复删除用例。
2. 由 D 确认是否补齐 `PUT /api/shares/{id}`，或明确推荐／避雷不支持修改。
3. 正式入口回归已于 2026-12-13 完成（用户设置 `MEMOTICKET_DB_PASSWORD` 后运行 `python backend/app.py`），结果见 4.1。
4. E 在 #38 补跑多账号容量上限与真实库边界用例；F 基于本轮构建更新 #44 测试报告。
5. 确认 `Shares` 与 `CommunityPosts` 的长期关系，避免后续继续出现两套分享接口。
