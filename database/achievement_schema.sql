USE InterestDB;
GO
-- ============================================================
-- 成就系统数据表（A：成就功能后端 / #57）
-- 数据库：InterestDB（SQL Server）
-- 使用方式：在 InterestDB 中直接执行本文件，可重复执行
-- 前置条件：Users 表须已存在（成就解锁记录外键引用 Users.UserId）
-- 说明：表已存在时不重建，不删除既有数据；成就定义按 Code 去重写入
-- ============================================================

-- 1. 成就定义表：一条记录对应一个系统成就
IF OBJECT_ID(N'dbo.Achievements', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Achievements (
        AchievementId INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        Code          NVARCHAR(50) NOT NULL UNIQUE,      -- 成就编码，接口与代码判定使用
        Name          NVARCHAR(50) NOT NULL,             -- 成就名称
        Description   NVARCHAR(200) NOT NULL,            -- 成就展示说明
        SortOrder     INT NOT NULL CONSTRAINT DF_Achievements_SortOrder DEFAULT (0), -- 展示顺序
        CreatedAt     DATETIME NOT NULL CONSTRAINT DF_Achievements_CreatedAt DEFAULT GETDATE()
    );
END
GO

-- 2. 用户成就解锁记录表：同一用户同一成就仅保留一条记录
IF OBJECT_ID(N'dbo.UserAchievements', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.UserAchievements (
        UserAchievementId INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        UserId            INT NOT NULL,
        AchievementId     INT NOT NULL,
        UnlockedAt        DATETIME NOT NULL CONSTRAINT DF_UserAchievements_UnlockedAt DEFAULT GETDATE(),
        CONSTRAINT UQ_UserAchievements_User_Achievement UNIQUE (UserId, AchievementId),
        CONSTRAINT FK_UserAchievements_Users
            FOREIGN KEY (UserId) REFERENCES dbo.Users(UserId) ON DELETE CASCADE,
        CONSTRAINT FK_UserAchievements_Achievements
            FOREIGN KEY (AchievementId) REFERENCES dbo.Achievements(AchievementId)
    );
END
GO

-- 3. 旧库兼容：早期手工建过的成就表可能缺列、缺约束，逐项补齐（只加不删）
--    3.1 缺列：先按可空加列，回填后再收紧为 NOT NULL（同一批次里加列后立刻引用会报 207）
IF COL_LENGTH(N'dbo.Achievements', N'SortOrder') IS NULL
    ALTER TABLE dbo.Achievements ADD SortOrder INT NULL;
IF COL_LENGTH(N'dbo.Achievements', N'CreatedAt') IS NULL
    ALTER TABLE dbo.Achievements ADD CreatedAt DATETIME NULL;
IF COL_LENGTH(N'dbo.UserAchievements', N'UnlockedAt') IS NULL
    ALTER TABLE dbo.UserAchievements ADD UnlockedAt DATETIME NULL;
GO

UPDATE dbo.Achievements SET SortOrder = 0 WHERE SortOrder IS NULL;
UPDATE dbo.Achievements SET CreatedAt = GETDATE() WHERE CreatedAt IS NULL;
UPDATE dbo.UserAchievements SET UnlockedAt = GETDATE() WHERE UnlockedAt IS NULL;
GO

IF EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID(N'dbo.Achievements')
           AND name = N'SortOrder' AND is_nullable = 1)
    ALTER TABLE dbo.Achievements ALTER COLUMN SortOrder INT NOT NULL;
IF EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID(N'dbo.Achievements')
           AND name = N'CreatedAt' AND is_nullable = 1)
    ALTER TABLE dbo.Achievements ALTER COLUMN CreatedAt DATETIME NOT NULL;
IF EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID(N'dbo.UserAchievements')
           AND name = N'UnlockedAt' AND is_nullable = 1)
    ALTER TABLE dbo.UserAchievements ALTER COLUMN UnlockedAt DATETIME NOT NULL;
GO

--    3.2 缺默认值
IF NOT EXISTS (SELECT 1 FROM sys.default_constraints WHERE name = N'DF_Achievements_SortOrder')
    ALTER TABLE dbo.Achievements ADD CONSTRAINT DF_Achievements_SortOrder DEFAULT (0) FOR SortOrder;
IF NOT EXISTS (SELECT 1 FROM sys.default_constraints WHERE name = N'DF_Achievements_CreatedAt')
    ALTER TABLE dbo.Achievements ADD CONSTRAINT DF_Achievements_CreatedAt DEFAULT GETDATE() FOR CreatedAt;
IF NOT EXISTS (SELECT 1 FROM sys.default_constraints WHERE name = N'DF_UserAchievements_UnlockedAt')
    ALTER TABLE dbo.UserAchievements ADD CONSTRAINT DF_UserAchievements_UnlockedAt DEFAULT GETDATE() FOR UnlockedAt;
GO

--    3.3 缺唯一约束：同一用户同一成就的重复记录只保留最早一条，再补约束
IF NOT EXISTS (SELECT 1 FROM sys.key_constraints
               WHERE name = N'UQ_UserAchievements_User_Achievement'
                 AND parent_object_id = OBJECT_ID(N'dbo.UserAchievements'))
BEGIN
    DELETE FROM dbo.UserAchievements
    WHERE UserAchievementId IN (
        SELECT UserAchievementId FROM (
            SELECT UserAchievementId,
                   ROW_NUMBER() OVER (PARTITION BY UserId, AchievementId
                                      ORDER BY UserAchievementId) AS rn
            FROM dbo.UserAchievements
        ) d WHERE d.rn > 1
    );
    ALTER TABLE dbo.UserAchievements
        ADD CONSTRAINT UQ_UserAchievements_User_Achievement UNIQUE (UserId, AchievementId);
END
GO

--    3.4 缺外键：先清掉指向不存在用户/成就的孤儿记录，再补外键
IF NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE name = N'FK_UserAchievements_Users')
BEGIN
    DELETE ua FROM dbo.UserAchievements ua
    WHERE NOT EXISTS (SELECT 1 FROM dbo.Users u WHERE u.UserId = ua.UserId);
    ALTER TABLE dbo.UserAchievements
        ADD CONSTRAINT FK_UserAchievements_Users
        FOREIGN KEY (UserId) REFERENCES dbo.Users(UserId) ON DELETE CASCADE;
END
GO

IF NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE name = N'FK_UserAchievements_Achievements')
BEGIN
    DELETE ua FROM dbo.UserAchievements ua
    WHERE NOT EXISTS (SELECT 1 FROM dbo.Achievements a WHERE a.AchievementId = ua.AchievementId);
    ALTER TABLE dbo.UserAchievements
        ADD CONSTRAINT FK_UserAchievements_Achievements
        FOREIGN KEY (AchievementId) REFERENCES dbo.Achievements(AchievementId);
END
GO

-- 4. 写入 8 个成就定义：按 Code 去重，重复执行不会产生重复行
INSERT INTO dbo.Achievements (Code, Name, Description, SortOrder)
SELECT v.Code, v.Name, v.Description, v.SortOrder
FROM (VALUES
    (N'INTEREST_STARTER', N'兴趣初探', N'加入第一个兴趣', 1),
    (N'FIRST_TICKET', N'首张票根', N'创建第一张票根', 2),
    (N'TICKET_MASTER', N'票根达人', N'累计创建 5 张票根', 3),
    (N'FIRST_SHARE', N'分享新声', N'发布第一条体验分享', 4),
    (N'SHARE_MASTER', N'分享达人', N'累计发布 5 条有效分享', 5),
    (N'FIRST_INTERACTION', N'互动新星', N'首次点赞、收藏或评论分享', 6),
    (N'TEAM_FOUNDER', N'组队发起人', N'创建第一场组队活动', 7),
    (N'TEAM_JOINER', N'组队新星', N'首次报名并被通过加入组队', 8)
) AS v(Code, Name, Description, SortOrder)
WHERE NOT EXISTS (SELECT 1 FROM dbo.Achievements a WHERE a.Code = v.Code);
GO
