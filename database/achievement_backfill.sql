USE InterestDB;
GO
-- ============================================================
-- 成就解锁记录回填（E：数据库 / Gamma 收尾）
-- 数据库：InterestDB（SQL Server）
-- 使用方式：在 InterestDB 中执行本文件，可重复执行
-- 前置条件：已执行 achievement_schema.sql（Achievements / UserAchievements 已存在）
-- 作用：接口只在业务动作成功后写入解锁记录（见 backend/achievement_service.py），
--       因此成就功能上线前就已存在的用户数据不会自动解锁。
--       本脚本按与 achievement_service.py 完全一致的阈值，为历史数据补写解锁记录。
-- 安全性：只插入缺少的记录，不修改、不删除任何既有数据；重复执行不会产生重复行。
-- ============================================================

-- 0. 前置检查：表和 8 个成就定义必须已在位，否则直接报错，避免空跑
IF OBJECT_ID(N'dbo.UserAchievements', N'U') IS NULL OR OBJECT_ID(N'dbo.Achievements', N'U') IS NULL
BEGIN
    RAISERROR(N'缺少成就表，请先执行 database/achievement_schema.sql', 16, 1);
    RETURN;
END
GO

IF (SELECT COUNT(*) FROM dbo.Achievements
    WHERE Code IN (N'INTEREST_STARTER', N'FIRST_TICKET', N'TICKET_MASTER', N'FIRST_SHARE',
                   N'SHARE_MASTER', N'FIRST_INTERACTION', N'TEAM_FOUNDER', N'TEAM_JOINER')) < 8
BEGIN
    RAISERROR(N'成就定义不足 8 条（或 Code 被改动），请先重跑 database/achievement_schema.sql', 16, 1);
    RETURN;
END
GO

-- 1. INTEREST_STARTER：加入至少 1 个兴趣（UserInterests 无时间列，UnlockedAt 取默认值）
INSERT INTO dbo.UserAchievements (UserId, AchievementId)
SELECT s.UserId, a.AchievementId
FROM (SELECT UserId, COUNT(*) AS Cnt FROM dbo.UserInterests GROUP BY UserId) s
JOIN dbo.Achievements a ON a.Code = N'INTEREST_STARTER'
WHERE s.Cnt >= 1
  AND NOT EXISTS (SELECT 1 FROM dbo.UserAchievements ua
                  WHERE ua.UserId = s.UserId AND ua.AchievementId = a.AchievementId);
GO

-- 2. FIRST_TICKET：第 1 张票根创建时间
INSERT INTO dbo.UserAchievements (UserId, AchievementId, UnlockedAt)
SELECT s.UserId, a.AchievementId, s.FirstTime
FROM (SELECT UserId, COUNT(*) AS Cnt, MIN(CreateTime) AS FirstTime
      FROM dbo.Tickets GROUP BY UserId) s
JOIN dbo.Achievements a ON a.Code = N'FIRST_TICKET'
WHERE s.Cnt >= 1
  AND NOT EXISTS (SELECT 1 FROM dbo.UserAchievements ua
                  WHERE ua.UserId = s.UserId AND ua.AchievementId = a.AchievementId);
GO

-- 3. TICKET_MASTER：累计 5 张票根，时间取第 5 张的创建时间
INSERT INTO dbo.UserAchievements (UserId, AchievementId, UnlockedAt)
SELECT s.UserId, a.AchievementId,
       (SELECT MAX(y.CreateTime)
        FROM (SELECT TOP 5 t2.CreateTime FROM dbo.Tickets t2
              WHERE t2.UserId = s.UserId ORDER BY t2.CreateTime) y)
FROM (SELECT UserId, COUNT(*) AS Cnt FROM dbo.Tickets GROUP BY UserId) s
JOIN dbo.Achievements a ON a.Code = N'TICKET_MASTER'
WHERE s.Cnt >= 5
  AND NOT EXISTS (SELECT 1 FROM dbo.UserAchievements ua
                  WHERE ua.UserId = s.UserId AND ua.AchievementId = a.AchievementId);
GO

-- 4. FIRST_SHARE：第 1 条未删除的体验分享
INSERT INTO dbo.UserAchievements (UserId, AchievementId, UnlockedAt)
SELECT s.UserId, a.AchievementId, s.FirstTime
FROM (SELECT UserId, COUNT(*) AS Cnt, MIN(CreatedAt) AS FirstTime
      FROM dbo.Shares WHERE IsDeleted = 0 GROUP BY UserId) s
JOIN dbo.Achievements a ON a.Code = N'FIRST_SHARE'
WHERE s.Cnt >= 1
  AND NOT EXISTS (SELECT 1 FROM dbo.UserAchievements ua
                  WHERE ua.UserId = s.UserId AND ua.AchievementId = a.AchievementId);
GO

-- 5. SHARE_MASTER：累计 5 条未删除分享，时间取第 5 条
INSERT INTO dbo.UserAchievements (UserId, AchievementId, UnlockedAt)
SELECT s.UserId, a.AchievementId,
       (SELECT MAX(y.CreatedAt)
        FROM (SELECT TOP 5 s2.CreatedAt FROM dbo.Shares s2
              WHERE s2.UserId = s.UserId AND s2.IsDeleted = 0
              ORDER BY s2.CreatedAt) y)
FROM (SELECT UserId, COUNT(*) AS Cnt FROM dbo.Shares WHERE IsDeleted = 0 GROUP BY UserId) s
JOIN dbo.Achievements a ON a.Code = N'SHARE_MASTER'
WHERE s.Cnt >= 5
  AND NOT EXISTS (SELECT 1 FROM dbo.UserAchievements ua
                  WHERE ua.UserId = s.UserId AND ua.AchievementId = a.AchievementId);
GO

-- 6. FIRST_INTERACTION：点赞 + 收藏 + 评论合计至少 1 次，时间取三者最早
INSERT INTO dbo.UserAchievements (UserId, AchievementId, UnlockedAt)
SELECT s.UserId, a.AchievementId, s.FirstTime
FROM (
    SELECT UserId, SUM(Cnt) AS Cnt, MIN(FirstTime) AS FirstTime
    FROM (
        SELECT UserId, COUNT(*) AS Cnt, MIN(CreatedAt) AS FirstTime FROM dbo.ShareLikes GROUP BY UserId
        UNION ALL
        SELECT UserId, COUNT(*) AS Cnt, MIN(CreatedAt) AS FirstTime FROM dbo.ShareFavorites GROUP BY UserId
        UNION ALL
        SELECT UserId, COUNT(*) AS Cnt, MIN(CreatedAt) AS FirstTime FROM dbo.ShareComments GROUP BY UserId
    ) t
    GROUP BY UserId
) s
JOIN dbo.Achievements a ON a.Code = N'FIRST_INTERACTION'
WHERE s.Cnt >= 1
  AND NOT EXISTS (SELECT 1 FROM dbo.UserAchievements ua
                  WHERE ua.UserId = s.UserId AND ua.AchievementId = a.AchievementId);
GO

-- 7. TEAM_FOUNDER：发起至少 1 场组队活动
INSERT INTO dbo.UserAchievements (UserId, AchievementId, UnlockedAt)
SELECT s.UserId, a.AchievementId, s.FirstTime
FROM (SELECT UserId, COUNT(*) AS Cnt, MIN(CreateTime) AS FirstTime
      FROM dbo.TeamActivities GROUP BY UserId) s
JOIN dbo.Achievements a ON a.Code = N'TEAM_FOUNDER'
WHERE s.Cnt >= 1
  AND NOT EXISTS (SELECT 1 FROM dbo.UserAchievements ua
                  WHERE ua.UserId = s.UserId AND ua.AchievementId = a.AchievementId);
GO

-- 8. TEAM_JOINER：至少 1 条状态为“已通过”的报名
INSERT INTO dbo.UserAchievements (UserId, AchievementId, UnlockedAt)
SELECT s.UserId, a.AchievementId, s.FirstTime
FROM (SELECT UserId, COUNT(*) AS Cnt, MIN(CreateTime) AS FirstTime
      FROM dbo.TeamActivityApplications WHERE Status = N'已通过' GROUP BY UserId) s
JOIN dbo.Achievements a ON a.Code = N'TEAM_JOINER'
WHERE s.Cnt >= 1
  AND NOT EXISTS (SELECT 1 FROM dbo.UserAchievements ua
                  WHERE ua.UserId = s.UserId AND ua.AchievementId = a.AchievementId);
GO

-- 9. 结果输出：每个用户解锁了几项
SELECT u.UserId, u.Username, COUNT(ua.UserAchievementId) AS UnlockedCount
FROM dbo.Users u
LEFT JOIN dbo.UserAchievements ua ON ua.UserId = u.UserId
GROUP BY u.UserId, u.Username
ORDER BY u.UserId;
GO
