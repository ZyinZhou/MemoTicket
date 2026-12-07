USE InterestDB;
GO

-- 1. 用户资料字段：兼容已执行过的 user_profile_migration.sql。
IF COL_LENGTH(N'dbo.Users', N'Nickname') IS NULL
    ALTER TABLE dbo.Users ADD Nickname NVARCHAR(50) NULL;
GO
IF COL_LENGTH(N'dbo.Users', N'AvatarUrl') IS NULL
    ALTER TABLE dbo.Users ADD AvatarUrl NVARCHAR(500) NULL;
GO
IF COL_LENGTH(N'dbo.Users', N'Bio') IS NULL
    ALTER TABLE dbo.Users ADD Bio NVARCHAR(500) NULL;
GO
IF COL_LENGTH(N'dbo.Users', N'UpdatedAt') IS NULL
    ALTER TABLE dbo.Users ADD UpdatedAt DATETIME NULL CONSTRAINT DF_Users_UpdatedAt DEFAULT GETDATE();
GO
IF COL_LENGTH(N'dbo.Users', N'TokenNonce') IS NULL
    ALTER TABLE dbo.Users ADD TokenNonce NVARCHAR(64) NULL;
GO

-- 为已有用户生成默认的 TokenNonce
UPDATE dbo.Users
SET TokenNonce = CONVERT(NVARCHAR(64), NEWID())
WHERE TokenNonce IS NULL;
GO

-- 2. 兴趣表字段：保留旧字段兼容，不覆盖 IsCustom / CreatedAt。
IF COL_LENGTH(N'dbo.Interests', N'IsPreset') IS NULL
    ALTER TABLE dbo.Interests ADD IsPreset BIT NOT NULL CONSTRAINT DF_Interests_IsPreset DEFAULT (1);
GO
IF COL_LENGTH(N'dbo.Interests', N'CreatedBy') IS NULL
    ALTER TABLE dbo.Interests ADD CreatedBy INT NULL;
GO

-- 3. 分享表：若已存在则保留数据，仅补齐缺失列。
IF OBJECT_ID(N'dbo.Shares', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Shares (
        ShareId INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        UserId INT NOT NULL,
        Title NVARCHAR(100) NOT NULL,
        Content NVARCHAR(MAX) NOT NULL,
        InterestId INT NULL,
        ShareType TINYINT NOT NULL CONSTRAINT DF_Shares_ShareType DEFAULT (0),
        CreatedAt DATETIME NOT NULL CONSTRAINT DF_Shares_CreatedAt DEFAULT GETDATE(),
        IsDeleted BIT NOT NULL CONSTRAINT DF_Shares_IsDeleted DEFAULT (0),
        CONSTRAINT FK_Shares_Users FOREIGN KEY (UserId) REFERENCES dbo.Users(UserId),
        CONSTRAINT FK_Shares_Interests FOREIGN KEY (InterestId) REFERENCES dbo.Interests(InterestId)
    );
END;
GO

IF COL_LENGTH(N'dbo.Shares', N'Title') IS NULL
    ALTER TABLE dbo.Shares ADD Title NVARCHAR(100) NULL;
GO
IF COL_LENGTH(N'dbo.Shares', N'Content') IS NULL
    ALTER TABLE dbo.Shares ADD Content NVARCHAR(MAX) NULL;
GO
IF COL_LENGTH(N'dbo.Shares', N'InterestId') IS NULL
    ALTER TABLE dbo.Shares ADD InterestId INT NULL;
GO
IF COL_LENGTH(N'dbo.Shares', N'ShareType') IS NULL
    ALTER TABLE dbo.Shares ADD ShareType TINYINT NOT NULL CONSTRAINT DF_Shares_ShareType DEFAULT (0);
GO
IF COL_LENGTH(N'dbo.Shares', N'CreatedAt') IS NULL
    ALTER TABLE dbo.Shares ADD CreatedAt DATETIME NOT NULL CONSTRAINT DF_Shares_CreatedAt DEFAULT GETDATE();
GO
IF COL_LENGTH(N'dbo.Shares', N'IsDeleted') IS NULL
    ALTER TABLE dbo.Shares ADD IsDeleted BIT NOT NULL CONSTRAINT DF_Shares_IsDeleted DEFAULT (0);
GO

-- 4. 推荐/避雷扩展表：仅缺失时创建。
IF OBJECT_ID(N'dbo.ShareRatings', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.ShareRatings (
        RatingId INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        ShareId INT NOT NULL UNIQUE,
        TargetName NVARCHAR(100) NOT NULL,
        Score TINYINT NULL,
        CONSTRAINT FK_ShareRatings_Shares FOREIGN KEY (ShareId)
            REFERENCES dbo.Shares(ShareId) ON DELETE CASCADE
    );
END;
GO

-- 5. 社区分享扩展字段：与 memoticket-frontend 的分享编辑页对应。
IF COL_LENGTH(N'dbo.Shares', N'TicketId') IS NULL
    ALTER TABLE dbo.Shares ADD TicketId INT NULL;
GO
IF COL_LENGTH(N'dbo.Shares', N'Rating') IS NULL
    ALTER TABLE dbo.Shares ADD Rating TINYINT NULL;
GO
IF COL_LENGTH(N'dbo.Shares', N'TagsJson') IS NULL
    ALTER TABLE dbo.Shares ADD TagsJson NVARCHAR(MAX) NULL;
GO
IF COL_LENGTH(N'dbo.Shares', N'ImagesJson') IS NULL
    ALTER TABLE dbo.Shares ADD ImagesJson NVARCHAR(MAX) NULL;
GO

IF OBJECT_ID(N'dbo.Tickets', N'U') IS NOT NULL
   AND NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE name = N'FK_Shares_Tickets')
BEGIN
    ALTER TABLE dbo.Shares ADD CONSTRAINT FK_Shares_Tickets
        FOREIGN KEY (TicketId) REFERENCES dbo.Tickets(TicketId) ON DELETE SET NULL;
END;
GO

-- 6. 点赞关系：每个用户对同一分享最多点赞一次。
IF OBJECT_ID(N'dbo.ShareLikes', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.ShareLikes (
        LikeId INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        ShareId INT NOT NULL,
        UserId INT NOT NULL,
        CreatedAt DATETIME NOT NULL CONSTRAINT DF_ShareLikes_CreatedAt DEFAULT GETDATE(),
        CONSTRAINT UQ_ShareLikes_Share_User UNIQUE (ShareId, UserId),
        CONSTRAINT FK_ShareLikes_Shares FOREIGN KEY (ShareId)
            REFERENCES dbo.Shares(ShareId) ON DELETE CASCADE,
        CONSTRAINT FK_ShareLikes_Users FOREIGN KEY (UserId)
            REFERENCES dbo.Users(UserId)
    );
END;
GO

-- 7. 收藏关系：每个用户对同一分享最多收藏一次。
IF OBJECT_ID(N'dbo.ShareFavorites', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.ShareFavorites (
        FavoriteId INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        ShareId INT NOT NULL,
        UserId INT NOT NULL,
        CreatedAt DATETIME NOT NULL CONSTRAINT DF_ShareFavorites_CreatedAt DEFAULT GETDATE(),
        CONSTRAINT UQ_ShareFavorites_Share_User UNIQUE (ShareId, UserId),
        CONSTRAINT FK_ShareFavorites_Shares FOREIGN KEY (ShareId)
            REFERENCES dbo.Shares(ShareId) ON DELETE CASCADE,
        CONSTRAINT FK_ShareFavorites_Users FOREIGN KEY (UserId)
            REFERENCES dbo.Users(UserId)
    );
END;
GO

-- 8. 评论内容。
IF OBJECT_ID(N'dbo.ShareComments', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.ShareComments (
        CommentId INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        ShareId INT NOT NULL,
        UserId INT NOT NULL,
        Content NVARCHAR(1000) NOT NULL,
        CreatedAt DATETIME NOT NULL CONSTRAINT DF_ShareComments_CreatedAt DEFAULT GETDATE(),
        CONSTRAINT FK_ShareComments_Shares FOREIGN KEY (ShareId)
            REFERENCES dbo.Shares(ShareId) ON DELETE CASCADE,
        CONSTRAINT FK_ShareComments_Users FOREIGN KEY (UserId)
            REFERENCES dbo.Users(UserId),
        CONSTRAINT CK_ShareComments_Content_NotEmpty
            CHECK (LEN(LTRIM(RTRIM(Content))) > 0)
    );
END;
GO

IF NOT EXISTS (
    SELECT 1 FROM sys.indexes
    WHERE name = N'IX_ShareComments_Share_CreatedAt'
      AND object_id = OBJECT_ID(N'dbo.ShareComments')
)
BEGIN
    CREATE INDEX IX_ShareComments_Share_CreatedAt
        ON dbo.ShareComments (ShareId, CreatedAt, CommentId);
END;
GO
