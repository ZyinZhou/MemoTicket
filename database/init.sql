-- ============================================================
-- 初始化脚本：创建 InterestDB 与 Alpha 阶段基础表
-- 数据库：SQL Server
-- 使用方式：可重复执行；库、表已存在时跳过创建，不删除既有数据
-- 说明：本脚本只建基础表（Users、Interests、UserInterests）与 8 个内置兴趣；
--       其余表与新增字段由后续迁移脚本补齐，执行顺序见 database/README.md
-- ============================================================

-- 创建数据库（已存在则跳过）
IF DB_ID(N'InterestDB') IS NULL
BEGIN
    CREATE DATABASE InterestDB;
END
GO

USE InterestDB;
GO

-- 1. 用户表 (Users)
IF OBJECT_ID(N'dbo.Users', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Users (
        UserId       INT IDENTITY(1,1) PRIMARY KEY,
        Username     NVARCHAR(50) NOT NULL UNIQUE,   -- 用户名唯一，防重复注册
        PasswordHash NVARCHAR(255) NOT NULL,         -- 只存密码哈希，不存明文
        CreatedAt    DATETIME DEFAULT GETDATE()      -- 自动记录注册时间
    );
END
GO

-- 2. 兴趣表 (Interests)
IF OBJECT_ID(N'dbo.Interests', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Interests (
        InterestId INT IDENTITY(1,1) PRIMARY KEY,
        Name       NVARCHAR(50) NOT NULL UNIQUE      -- 兴趣名称唯一
    );
END
GO

-- 3. 用户-兴趣 关联表 (多对多关系)
IF OBJECT_ID(N'dbo.UserInterests', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.UserInterests (
        UserId     INT NOT NULL,
        InterestId INT NOT NULL,
        PRIMARY KEY (UserId, InterestId),
        FOREIGN KEY (UserId) REFERENCES dbo.Users(UserId) ON DELETE CASCADE,
        FOREIGN KEY (InterestId) REFERENCES dbo.Interests(InterestId) ON DELETE CASCADE
    );
END
GO

-- 4. 插入预设的 8 个兴趣：按名称去重，重复执行不会产生重复行
INSERT INTO dbo.Interests (Name)
SELECT v.Name
FROM (VALUES (N'阅读'), (N'音乐'), (N'运动'), (N'电影'),
             (N'旅游'), (N'游戏'), (N'编程'), (N'美食')) AS v(Name)
WHERE NOT EXISTS (SELECT 1 FROM dbo.Interests i WHERE i.Name = v.Name);
GO
