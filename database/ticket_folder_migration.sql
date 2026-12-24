USE InterestDB;
GO

-- 支持上传头像图片（base64 数据）
IF COL_LENGTH(N'dbo.Users', N'AvatarUrl') IS NOT NULL
    AND EXISTS (
        SELECT 1 FROM sys.columns c
        WHERE c.object_id = OBJECT_ID(N'dbo.Users')
          AND c.name = N'AvatarUrl'
          AND c.max_length <> -1
    )
    ALTER TABLE dbo.Users ALTER COLUMN AvatarUrl NVARCHAR(MAX) NULL;
GO

USE InterestDB;
GO

IF COL_LENGTH('dbo.Tickets', 'FolderName') IS NULL
    ALTER TABLE dbo.Tickets ADD FolderName NVARCHAR(100) NULL;
GO

IF COL_LENGTH('dbo.Tickets', 'IsPublic') IS NULL
    ALTER TABLE dbo.Tickets ADD IsPublic BIT NOT NULL CONSTRAINT DF_Tickets_IsPublic DEFAULT(0);
GO

UPDATE dbo.Tickets SET FolderName = N'默认票夹' WHERE FolderName IS NULL OR LTRIM(RTRIM(FolderName)) = N'';
GO

-- 票根样式（票展/自定义票根）
IF COL_LENGTH('dbo.Tickets', 'Template') IS NULL
    ALTER TABLE dbo.Tickets ADD Template NVARCHAR(30) NULL;
GO
IF COL_LENGTH('dbo.Tickets', 'BgImage') IS NULL
    ALTER TABLE dbo.Tickets ADD BgImage NVARCHAR(MAX) NULL;
GO
IF COL_LENGTH('dbo.Tickets', 'FontFamily') IS NULL
    ALTER TABLE dbo.Tickets ADD FontFamily NVARCHAR(60) NULL;
GO
IF COL_LENGTH('dbo.Tickets', 'TitleColor') IS NULL
    ALTER TABLE dbo.Tickets ADD TitleColor NVARCHAR(20) NULL;
GO
IF COL_LENGTH('dbo.Tickets', 'BodyColor') IS NULL
    ALTER TABLE dbo.Tickets ADD BodyColor NVARCHAR(20) NULL;
GO
IF COL_LENGTH('dbo.Tickets', 'TextAlign') IS NULL
    ALTER TABLE dbo.Tickets ADD TextAlign NVARCHAR(20) NULL;
GO

-- 票根样式 JSON（模板/背景/字体/位置/颜色）
IF COL_LENGTH('dbo.Tickets', 'StyleJson') IS NULL
    ALTER TABLE dbo.Tickets ADD StyleJson NVARCHAR(MAX) NULL;
GO

-- 票根点赞
IF OBJECT_ID('dbo.TicketLikes', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.TicketLikes (
        TicketId  INT NOT NULL,
        UserId    INT NOT NULL,
        CreatedAt DATETIME NOT NULL DEFAULT GETDATE(),
        CONSTRAINT PK_TicketLikes PRIMARY KEY (TicketId, UserId),
        CONSTRAINT FK_TicketLikes_Tickets FOREIGN KEY (TicketId) REFERENCES dbo.Tickets(TicketId),
        CONSTRAINT FK_TicketLikes_Users FOREIGN KEY (UserId) REFERENCES dbo.Users(UserId)
    );
END
GO


-- 票夹实体（支持空票夹）
IF OBJECT_ID('dbo.TicketFolders', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.TicketFolders (
        UserId     INT NOT NULL,
        FolderName NVARCHAR(100) NOT NULL,
        IsPublic   BIT NOT NULL DEFAULT(0),
        CreatedAt  DATETIME NOT NULL DEFAULT GETDATE(),
        CONSTRAINT PK_TicketFolders PRIMARY KEY (UserId, FolderName),
        CONSTRAINT FK_TicketFolders_Users FOREIGN KEY (UserId) REFERENCES dbo.Users(UserId)
    );
END
GO

-- 将已有票夹补入票夹表
INSERT INTO dbo.TicketFolders (UserId, FolderName, IsPublic)
SELECT t.UserId, ISNULL(t.FolderName, N'默认票夹'), MAX(CAST(ISNULL(t.IsPublic,0) AS INT))
FROM dbo.Tickets t
WHERE NOT EXISTS (
    SELECT 1 FROM dbo.TicketFolders f
    WHERE f.UserId = t.UserId AND f.FolderName = ISNULL(t.FolderName, N'默认票夹')
)
GROUP BY t.UserId, ISNULL(t.FolderName, N'默认票夹');
GO

-- 票夹点赞（按用户+票夹名）
IF OBJECT_ID('dbo.TicketFolderLikes', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.TicketFolderLikes (
        OwnerUserId INT NOT NULL,
        FolderName  NVARCHAR(100) NOT NULL,
        UserId      INT NOT NULL,
        CreatedAt   DATETIME NOT NULL DEFAULT GETDATE(),
        CONSTRAINT PK_TicketFolderLikes PRIMARY KEY (OwnerUserId, FolderName, UserId),
        CONSTRAINT FK_TicketFolderLikes_Owner FOREIGN KEY (OwnerUserId) REFERENCES dbo.Users(UserId),
        CONSTRAINT FK_TicketFolderLikes_User FOREIGN KEY (UserId) REFERENCES dbo.Users(UserId)
    );
END
GO


IF COL_LENGTH('dbo.TicketFolders', 'InterestId') IS NULL
BEGIN
    ALTER TABLE dbo.TicketFolders
    ADD InterestId INT NULL;
END
GO
