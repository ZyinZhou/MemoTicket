# 成就展示页面 · 联调说明（提交给 A）

## 1. 页面与入口

| 项目 | 说明 |
| --- | --- |
| 页面路由 | `/achievements`（路由名 `Achievements`，需登录） |
| 入口 | 顶部导航「我的成就」、个人中心左侧菜单「我的成就」、首页（已登录时）「我的成就」卡片与导航 |
| 页面文件 | `src/views/Achievements.vue` |
| 接口封装 | `src/api/achievement.js` |
| 演示数据 | `src/mock/achievement.js` |
| 页面能力 | 成就进度概览（已解锁 / 总数 / 完成度 / 已获积分）、全部 / 已解锁 / 待解锁筛选、成就卡片（图标、名称、分类、等级、描述、解锁时间或当前进度条）、刷新、加载骨架、空状态、错误重试 |

## 2. 接口约定

按 A 确认的接口约定接入（当前仓库未找到 A 的书面文档，以下按现有项目统一约定落地，并做了字段兼容）：

### 请求

```
GET /api/achievements
Authorization: Bearer <token>
```

- 需要登录；未登录或 token 失效时由 `src/utils/request.js` 统一处理（401 清理 token 并跳转登录）。
- 路径集中在 `src/api/achievement.js` 的 `ACHIEVEMENTS_ENDPOINT`，如 A 提供的挂载路径不同，只改这一处即可。

### 响应

统一信封：`{ code: 200, msg, data }`。

```json
{
  "code": 200,
  "msg": "ok",
  "data": {
    "list": [
      {
        "id": 1,
        "code": "first_share",
        "name": "初次分享",
        "description": "发布第一篇体验分享，迈出记录体验的第一步",
        "icon": "✍️",
        "category": "分享",
        "tier": "bronze",
        "unlocked": true,
        "unlocked_at": "2026-11-22 21:40:00",
        "progress_current": 1,
        "progress_target": 1,
        "points": 10
      }
    ],
    "stats": {
      "total_count": 8,
      "unlocked_count": 3,
      "locked_count": 5,
      "total_points": 40,
      "completion_rate": 38
    }
  }
}
```

`data` 也可以直接返回数组：`{ "code": 200, "data": [ ... ] }`，前端会自动计算统计数据。

### 字段兼容说明

读取接口同时兼容下划线与驼峰命名，页面内部统一使用归一化后的结构：

| 含义 | 兼容字段 |
| --- | --- |
| 成就 ID | `id` / `achievement_id` |
| 成就编码 | `code` / `key` / `achievement_code` |
| 名称 | `name` / `title` / `achievement_name` |
| 描述 | `description` / `desc` / `condition` / `requirement` |
| 图标 | `icon` / `icon_url` / `badge` / `emoji` |
| 分类 | `category` / `type` / `group` |
| 等级 | `tier` / `level` / `rank`（`bronze` / `silver` / `gold` / `platinum` / `diamond`） |
| 是否解锁 | `unlocked` / `is_unlocked` / `achieved` / `earned` / `unlock_status` / `status`；支持 `true/false`、`1/0`、`"unlocked"/"locked"` 等 |
| 解锁时间 | `unlocked_at` / `unlock_time` / `achieved_at` / `unlock_date` |
| 当前进度 | `progress_current` / `current` / `progress.current` / `progress.value` |
| 目标进度 | `progress_target` / `target` / `goal` / `progress.target` / `progress.total` |
| 积分奖励 | `points` / `reward_points` / `score` |

- `stats` 可选；不传时前端会根据列表计算已解锁数、待解锁数、完成度和已获积分。
- 列表包装同时兼容 `list` / `items` / `achievements` / `records` / `rows`。
- 时间字段兼容 `YYYY-MM-DD HH:mm:ss` 与 ISO 字符串。

### 错误约定

- 业务错误：返回 `{ "code": 非 200, "msg": "..." }`，由请求拦截器统一提示并 reject；页面显示「成就加载失败，请检查网络后重试」与「重新加载」按钮。
- 401：清理本地 token 并跳转登录页。
- 空数据：`data.list` 为空数组时显示空状态引导；筛选结果为空时显示对应筛选的空状态（并允许回到「全部」）。

## 3. 联调步骤

1. 后端（A）实现 `GET /api/achievements`（或告知实际路径，前端修改 `ACHIEVEMENTS_ENDPOINT`）。
2. 在 `src/api/achievement.js` 把 `ACHIEVEMENT_DEMO_MODE` 改为 `false`。
3. 在 `src/utils/request.js` 把 `USE_MOCK` 改为 `false`（登录、票根等接口也需要走真实后端时）。
4. 启动后端（默认 `http://127.0.0.1:5000`）与前端 `npm run dev`，登录后访问 `/achievements`。
5. 自测场景：
   - 正常数据：列表、进度概览、筛选、解锁时间、进度条正确；
   - `list: []`：空状态；
   - 去掉 `stats` 或返回数组：统计自动计算；
   - 接口返回非 200 / 网络断开：错误提示 + 重试；
   - 401：清理 token 并跳登录；
   - 未登录直接访问 `/achievements`：跳转登录并在登录后回跳。

## 4. 需要 A 确认/补充的点

1. 接口最终路径是否为 `GET /api/achievements`（若为 `/api/user/achievements` 等，前端只需改 `ACHIEVEMENTS_ENDPOINT`）。
2. 成就列表是否需要分页（当前按一次性列表展示，未做分页；如数据量较大可再补充）。
3. `unlocked`、`unlocked_at`、`progress_current/progress_target`、`points` 等字段命名是否与后端一致（不一致时在 `normalizeAchievement` 增加别名即可）。
4. 等级 `tier` 取值是否固定为 `bronze/silver/gold/platinum/diamond`。
5. 是否需要成就详情弹窗（当前卡片直接展示全部字段，点击暂不跳转）。
