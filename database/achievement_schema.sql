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

-- 3. 写入 8 个成就定义：按 Code 去重，重复执行不会产生重复行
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
