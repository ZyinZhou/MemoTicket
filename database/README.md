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
| 8 | `achievement_backfill.sql` | 为**已有业务数据**补写成就解锁记录（历史用户不会自动解锁），按与后端一致的门槛判定，只补不改不删 | 7（成就表已建） |
| 9 | `ticket_folder_migration.sql` | 票夹与公开设置：`Tickets` 补 `FolderName`、`IsPublic`、`Template`、`BgImage`、`FontFamily`、`TitleColor`、`BodyColor`、`TextAlign`、`StyleJson` 共 9 列，新建 `TicketFolders`、`TicketLikes`、`TicketFolderLikes` 三表，并把 `Users.AvatarUrl` 放宽为 `NVARCHAR(MAX)` | 3（`Tickets`）、1（`Users`） |
| 10 | `social_migration.sql` | 关注与私信：新建 `Follows`（关注关系，含用户对唯一约束）和 `Messages`（私信消息，含未读与会话索引）两表 | 1（`Users`） |
| 11 | `group_message_migration.sql` | 组队群聊：新建 `ConversationGroups`（每活动一群）、`ConversationGroupMembers`（成员与已读时间）、`GroupMessages`（群消息）三表 | 4（`TeamActivities`）、1（`Users`） |

`team_test_data.sql`、`ticket_test_data.sql` 是手工联调用的示例数据，**不要放进初始化流程**，重复执行会产生重复记录，详见第 7 节。

执行完 11 个脚本后，本清单覆盖 23 张表：
`Users`、`Interests`、`UserInterests`、`Tickets`、`TicketInterests`、`Shares`、`ShareRatings`、`ShareLikes`、`ShareFavorites`、`ShareComments`、`CommunityPosts`、`TeamActivities`、`TeamActivityApplications`、`Achievements`、`UserAchievements`、`TicketFolders`、`TicketLikes`、`TicketFolderLikes`、`Follows`、`Messages`、`ConversationGroups`、`ConversationGroupMembers`、`GroupMessages`。
若还执行过社区动态模块的 `CommunityPostLikes` / `CommunityPostFavorites` / `CommunityPostComments`，库内共 26 张表。

第 8 个 `achievement_backfill.sql` 不建表，只补数据：新库没有用户时执行它没有任何影响，可以安全跑。第 9 个 `ticket_folder_migration.sql` 既补列又建表，空库和旧库都能执行。第 10、11 个 `social_migration.sql` / `group_message_migration.sql` 只建表与索引，空库和旧库都能执行。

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
sqlcmd -S localhost -U sa -P %DB_PWD% -C -f 65001 -i database\achievement_backfill.sql
sqlcmd -S localhost -U sa -P %DB_PWD% -C -f 65001 -i database\ticket_folder_migration.sql
sqlcmd -S localhost -U sa -P %DB_PWD% -C -f 65001 -i database\social_migration.sql
sqlcmd -S localhost -U sa -P %DB_PWD% -C -f 65001 -i database\group_message_migration.sql
```

`-f 65001` 不能省。脚本里有中文注释，sqlcmd 默认按本地代码页读取 UTF-8 文件，会把注释末尾和下一行拼在一起，导致语句被当成注释、报出“数据库已存在”之类的假错误。

## 3. 重复执行

- 11 个脚本都可在同一个库上反复执行：库、表、列、索引、外键、默认值都先判断是否存在。
- `init.sql` 的 8 个内置兴趣、`achievement_schema.sql` 的 8 个成就定义均按唯一键去重，重复执行不会产生重复行。
- `achievement_backfill.sql` 只插入缺少的解锁记录（`NOT EXISTS` + 唯一约束兜底），重复执行不会重复解锁。
- `ticket_folder_migration.sql` 的加列、建表都用 `IF COL_LENGTH` / `IF OBJECT_ID` 判断，`Users.AvatarUrl` 放宽只在当前仍是 1000 字时才执行，重复执行无副作用。
- 重复执行不会删除或覆盖业务数据；`update_shares.sql` 里唯一的 `UPDATE` 只回填 `TokenNonce IS NULL` 的用户和 `IsPreset` 缺失的历史兴趣。

## 4. 验证是否执行成功

```sql
SELECT COUNT(*) FROM dbo.Interests WHERE IsPreset = 1;   -- 应为 8
SELECT COUNT(*) FROM sys.tables WHERE name IN
  ('Users','Interests','UserInterests','Tickets','TicketInterests','Shares',
   'ShareRatings','ShareLikes','ShareFavorites','ShareComments',
   'CommunityPosts','TeamActivities','TeamActivityApplications',
   'Achievements','UserAchievements','TicketFolders','TicketLikes','TicketFolderLikes',
   'Follows','Messages','ConversationGroups','ConversationGroupMembers','GroupMessages');  -- 应为 23
SELECT COUNT(*) FROM dbo.Achievements;                   -- 应为 8
SELECT COUNT(*) FROM dbo.UserAchievements;               -- 回填后 = 满足门槛的用户数×门槛数
-- 票根 9 个新列是否齐全
SELECT COUNT(*) FROM sys.columns WHERE object_id = OBJECT_ID('dbo.Tickets')
  AND name IN ('FolderName','IsPublic','Template','BgImage','FontFamily',
               'TitleColor','BodyColor','TextAlign','StyleJson');  -- 应为 9
```

回填是否漏人，直接按规则对账（以票根达人为例，两边数量应一致）：

```sql
-- 应解锁票根达人（≥5 张）的用户数
SELECT COUNT(*) FROM (SELECT UserId FROM dbo.Tickets GROUP BY UserId HAVING COUNT(*) >= 5) t;
-- 实际已解锁票根达人的用户数
SELECT COUNT(*) FROM dbo.UserAchievements ua
JOIN dbo.Achievements a ON a.AchievementId = ua.AchievementId
WHERE a.Code = N'TICKET_MASTER';
```

两条结果不相等，说明 `achievement_backfill.sql` 还没执行过或中途失败，重跑一次即可。

## 5. 旧库升级（已有数据的库）

如果有票夹、公开设置、票根展示相关接口报“列名无效”或查不到票夹，说明库还没执行 `ticket_folder_migration.sql`（清单第 9 项）。先跑它，再处理成就；两个都可重复执行，顺序不冲突。
若关注/粉丝统计或私信接口报“无效的对象名”，执行 `social_migration.sql`（清单第 10 项），它只建表与索引，不影响已有数据。
若组队审批后群聊或群消息接口报“无效的对象名”，执行 `group_message_migration.sql`（清单第 11 项），它只建表与索引，不影响已有数据。

成就功能是后加的，接口只在业务动作成功时写解锁记录（`backend/achievement_service.py`），所以**功能上线前就存在的票根、分享、组队不会自动解锁**，成就页会显示“未解锁”。已有数据的库按下面顺序补：

1. 先备份（见第 6 节）。
2. 执行 `achievement_schema.sql`：建两张表、补齐早期残缺表的结构、写入 8 个成就定义。
3. 执行 `achievement_backfill.sql`：按与后端一致的门槛为历史数据补写解锁记录。
4. 用第 4 节的 SQL 对账。

### 5.1 `achievement_schema.sql` 对早期残缺表的处理

如果某个库以前手工建过成就表（字段不全、没有约束），脚本不会重建表，而是逐项补齐：

| 情况 | 处理 |
|---|---|
| 缺 `Achievements.SortOrder` / `CreatedAt`、缺 `UserAchievements.UnlockedAt` | 先按可空加列，`NULL` 回填成 0 / 当前时间，再收紧为 `NOT NULL` |
| 缺默认值 `DF_Achievements_SortOrder` 等 | 按名字判断后补上 |
| 缺唯一约束 `UQ_UserAchievements_User_Achievement` | **先删重复记录**（同一用户同一成就只保留 `UserAchievementId` 最小的一条），再补约束 |
| 缺外键 `FK_UserAchievements_Users` / `_Achievements` | **先删孤儿记录**（指向不存在用户或成就的行），再补外键 |

有两处会删数据，执行前务必确认：删的只是“重复的解锁记录”和“父记录已经不存在的孤儿记录”，正常的解锁记录不受影响。表已经完整时这些分支不会触发。

回填的门槛与后端完全一致：

| 成就 Code | 判定依据 | 门槛 |
|---|---|---|
| `INTEREST_STARTER` | `UserInterests` | ≥1 |
| `FIRST_TICKET` | `Tickets` | ≥1 |
| `TICKET_MASTER` | `Tickets` | ≥5 |
| `FIRST_SHARE` | `Shares`（`IsDeleted = 0`） | ≥1 |
| `SHARE_MASTER` | `Shares`（`IsDeleted = 0`） | ≥5 |
| `FIRST_INTERACTION` | `ShareLikes` + `ShareFavorites` + `ShareComments` | ≥1 |
| `TEAM_FOUNDER` | `TeamActivities` | ≥1 |
| `TEAM_JOINER` | `TeamActivityApplications`（`Status = '已通过'`） | ≥1 |

`UnlockedAt` 取达标那一刻的业务时间（如第 5 张票根的 `CreateTime`），不取执行脚本的时间；`UserInterests` 没有时间列，该成就取默认值。

## 6. 备份与恢复

改库结构前一律先备份。备份文件默认落在 SQL Server 服务目录，普通 Windows 账号没有读权限，恢复时用 SSMS 指定路径即可。

备份（库名、日期自行替换）：

```sql
BACKUP DATABASE InterestDB
TO DISK = N'C:\Program Files\Microsoft SQL Server\MSSQL16.MSSQLSERVER\MSSQL\Backup\InterestDB_before_change_20261221.bak'
WITH INIT, COMPRESSION;
RESTORE VERIFYONLY FROM DISK = N'...\InterestDB_before_change_20261221.bak';  -- 验证备份可读
```

恢复：

```sql
ALTER DATABASE InterestDB SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
RESTORE DATABASE InterestDB
FROM DISK = N'...\InterestDB_before_change_20261221.bak'
WITH REPLACE;
ALTER DATABASE InterestDB SET MULTI_USER;
```

注意：`RESTORE` 会覆盖整个库，执行前确认没有别人正在用（后端要先停）。只想回滚某一张表时不要恢复整库，改成手工删表后重跑对应脚本。

## 7. 测试数据说明

`ticket_test_data.sql`、`team_test_data.sql` 是给接口联调、页面演示用的样例数据，**不属于初始化流程**：

- 两个脚本都是直接 `INSERT`，**重复执行会产生重复记录**，跑之前先看库里有没有同名数据。
- 只在本机开发库使用，不要在生产库或验收库里跑。
- 演示完要清干净，按 `Title` 或创建时间删除，不要 `TRUNCATE`（会连真实数据一起删）。
- 如果只是要验证成就，不需要这两个脚本：`achievement_backfill.sql` 在空库上执行不产生任何数据。

## 8. 注意事项

- 脚本只建表结构，不建数据库登录账号；连接串由后端读取环境变量 `MEMOTICKET_DB_PASSWORD`。
- 这些脚本只增不删，但**不要**在已有业务数据的库上手工改列类型，先备份再操作。
- `ticket_folder_migration.sql` 会把 `Users.AvatarUrl` 从 `NVARCHAR(1000)` 放宽到 `NVARCHAR(MAX)`，已放宽的库会自动跳过，不会重复执行。
- 成就记录与用户的联动：`UserAchievements` 对 `Users` 是 `ON DELETE CASCADE`，对 `Achievements` 是普通外键（删除被引用的成就定义会被阻断）。当前结构下删除用户会先被 `Tickets` 等外键挡住，级联只在用户本身可删时生效。
- 详细核查与可重复执行验证结论见 `docs/数据库脚本核查与可重复执行验证记录.md`、`docs/成就库脚本与旧数据回填验证记录.md`。
