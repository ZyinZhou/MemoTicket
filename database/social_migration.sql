USE InterestDB;
GO

-- 关注关系表：供个人主页粉丝/关注统计与用户主页关注按钮使用。
IF OBJECT_ID(N'dbo.Follows', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Follows (
        FollowId INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        FollowerId INT NOT NULL,
        FolloweeId INT NOT NULL,
        CreatedAt DATETIME NOT NULL CONSTRAINT DF_Follows_CreatedAt DEFAULT GETDATE(),
        CONSTRAINT UQ_Follows_Pair UNIQUE (FollowerId, FolloweeId),
        CONSTRAINT CK_Follows_NotSelf CHECK (FollowerId <> FolloweeId),
        CONSTRAINT FK_Follows_Follower FOREIGN KEY (FollowerId) REFERENCES dbo.Users(UserId),
        CONSTRAINT FK_Follows_Followee FOREIGN KEY (FolloweeId) REFERENCES dbo.Users(UserId)
    );
END;
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_Follows_Followee' AND object_id = OBJECT_ID(N'dbo.Follows'))
    CREATE INDEX IX_Follows_Followee ON dbo.Follows (FolloweeId);
GO

-- 私信表：供私信会话列表、消息收发与未读统计使用。
IF OBJECT_ID(N'dbo.Messages', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Messages (
        MessageId INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        SenderId INT NOT NULL,
        ReceiverId INT NOT NULL,
        Content NVARCHAR(1000) NOT NULL,
        IsRead BIT NOT NULL CONSTRAINT DF_Messages_IsRead DEFAULT (0),
        CreatedAt DATETIME NOT NULL CONSTRAINT DF_Messages_CreatedAt DEFAULT GETDATE(),
        CONSTRAINT CK_Messages_NotSelf CHECK (SenderId <> ReceiverId),
        CONSTRAINT FK_Messages_Sender FOREIGN KEY (SenderId) REFERENCES dbo.Users(UserId),
        CONSTRAINT FK_Messages_Receiver FOREIGN KEY (ReceiverId) REFERENCES dbo.Users(UserId)
    );
END;
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_Messages_Unread' AND object_id = OBJECT_ID(N'dbo.Messages'))
    CREATE INDEX IX_Messages_Unread ON dbo.Messages (ReceiverId, IsRead, CreatedAt);
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_Messages_Pair' AND object_id = OBJECT_ID(N'dbo.Messages'))
    CREATE INDEX IX_Messages_Pair ON dbo.Messages (SenderId, ReceiverId, CreatedAt);
GO
