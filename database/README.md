# 数据库脚本说明

本目录存放 InterestDB 的建库、建表与迁移脚本。全部脚本按“缺失才创建、不删除既有数据”的方式编写，可重复执行。

## 1. 脚本清单与执行顺序

按下面的顺序执行，后一个脚本依赖前面已建好的表。

| 顺序 | 文件 | 作用 | 前置依赖 |
|---|---|---|---|
| 1 | `init.sql` | 创建数据库 `InterestDB`、`Users` / `Interests` / `UserInterests` 三张基础表，插入 8 个内置兴趣 | 无 |
| 2 | `interest_custom_migration.sql` | `Interests` 增加 `IsCustom`、`CreatedBy`、`CreatedAt` 及创建人外键 | 1 |
| 3 | `ticket_schema.sql` | 票根 `Tickets`、票根兴趣关联 `TicketInterests`，并补 `Type` / `Rating` 列 | 1 |
| 4 | `team_schema.sql` | 组队活动 `TeamActivities`、报名 `TeamActivityApplications`，并补 `InterestId` 列与外键 | 1 |
| 5 | `update_shares.sql` | 用户资料字段、`Shares` / `ShareRatings` / `ShareLikes` / `ShareFavorites` / `ShareComments`，以及分享与票根的关联字段 | 3（引用 `Tickets`）、4（无关但需 `Users`） |
| 6 | `community_post_schema.sql` | 社区动态 `CommunityPosts`，外键引用 `Tickets` | 3（必须先有 `Tickets`） |
| 7 | `achievement_schema.sql` | 成就定义 `Achievements`、用户成就解锁记录 `UserAchievements`，并写入 8 个成就定义 | 1（`Users`） |

`team_test_data.sql`、`ticket_test_data.sql` 是手工联调用的示例数据，**不要放进初始化流程**，重复执行会产生重复记录。

执行完 7 个脚本后，库内应有 15 张表：
`Users`、`Interests`、`UserInterests`、`Tickets`、`TicketInterests`、`Shares`、`ShareRatings`、`ShareLikes`、`ShareFavorites`、`ShareComments`、`CommunityPosts`、`TeamActivities`、`TeamActivityApplications`、`Achievements`、`UserAchievements`。

## 2. 执行方式

### 方式一：SSMS

按顺序打开每个 `.sql` 文件，点“执行”，确认消息窗口没有红色错误后再执行下一个。

### 方式二：sqlcmd

```bat
set DB_PWD=<sa 密码>

sqlcmd -S localhost -U sa -P %DB_PWD% -C -f 65001 -i database\init.sql
sqlcmd -S localhost -U sa -P %DB_PWD% -C -f 65001 -i database\interest_custom_migration.sql
sqlcmd -S localhost -U sa -P %DB_PWD% -C -f 65001 -i database\ticket_schema.sql
sqlcmd -S localhost -U sa -P %DB_PWD% -C -f 65001 -i database\team_schema.sql
sqlcmd -S localhost -U sa -P %DB_PWD% -C -f 65001 -i database\update_shares.sql
sqlcmd -S localhost -U sa -P %DB_PWD% -C -f 65001 -i database\community_post_schema.sql
sqlcmd -S localhost -U sa -P %DB_PWD% -C -f 65001 -i database\achievement_schema.sql
```

`-f 65001` 不能省。脚本里有中文注释，sqlcmd 默认按本地代码页读取 UTF-8 文件，会把注释末尾和下一行拼在一起，导致语句被当成注释、报出“数据库已存在”之类的假错误。

## 3. 重复执行

- 7 个脚本都可在同一个库上反复执行：库、表、列、索引、外键、默认值都先判断是否存在。
- `init.sql` 的 8 个内置兴趣、`achievement_schema.sql` 的 8 个成就定义均按唯一键去重，重复执行不会产生重复行。
- 重复执行不会删除或覆盖业务数据；`update_shares.sql` 里唯一的 `UPDATE` 只回填 `TokenNonce IS NULL` 的用户和 `IsPreset` 缺失的历史兴趣。

## 4. 验证是否执行成功

```sql
SELECT COUNT(*) FROM dbo.Interests WHERE IsPreset = 1;   -- 应为 8
SELECT COUNT(*) FROM sys.tables WHERE name IN
  ('Users','Interests','UserInterests','Tickets','TicketInterests','Shares',
   'ShareRatings','ShareLikes','ShareFavorites','ShareComments',
   'CommunityPosts','TeamActivities','TeamActivityApplications',
   'Achievements','UserAchievements');  -- 应为 15
```

## 5. 注意事项

- 脚本只建表结构，不建数据库登录账号；连接串由后端读取环境变量 `MEMOTICKET_DB_PASSWORD`。
- 这些脚本只增不删，但**不要**在已有业务数据的库上手工改列类型，先备份再操作。
- 详细核查与可重复执行验证结论见 `docs/数据库脚本核查与可重复执行验证记录.md`。
