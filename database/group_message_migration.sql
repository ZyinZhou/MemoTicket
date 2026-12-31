USE InterestDB;
GO

-- 组队活动群聊：通过组队申请后自动拉入同一群聊
IF OBJECT_ID(N'dbo.ConversationGroups', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.ConversationGroups (
        GroupId INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        ActivityId INT NULL,
        Name NVARCHAR(100) NOT NULL,
        CreatedBy INT NOT NULL,
        CreatedAt DATETIME NOT NULL CONSTRAINT DF_ConversationGroups_CreatedAt DEFAULT GETDATE(),
        CONSTRAINT UQ_ConversationGroups_Activity UNIQUE (ActivityId),
        CONSTRAINT FK_ConversationGroups_Activity FOREIGN KEY (ActivityId) REFERENCES dbo.TeamActivities(ActivityId) ON DELETE CASCADE,
        CONSTRAINT FK_ConversationGroups_Creator FOREIGN KEY (CreatedBy) REFERENCES dbo.Users(UserId)
    );
END;
GO

IF OBJECT_ID(N'dbo.ConversationGroupMembers', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.ConversationGroupMembers (
        Id INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        GroupId INT NOT NULL,
        UserId INT NOT NULL,
        JoinedAt DATETIME NOT NULL CONSTRAINT DF_ConversationGroupMembers_JoinedAt DEFAULT GETDATE(),
        LastReadAt DATETIME NULL,
        CONSTRAINT UQ_ConversationGroupMembers UNIQUE (GroupId, UserId),
        CONSTRAINT FK_CGM_Group FOREIGN KEY (GroupId) REFERENCES dbo.ConversationGroups(GroupId) ON DELETE CASCADE,
        CONSTRAINT FK_CGM_User FOREIGN KEY (UserId) REFERENCES dbo.Users(UserId)
    );
END;
GO

IF OBJECT_ID(N'dbo.GroupMessages', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.GroupMessages (
        MessageId INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        GroupId INT NOT NULL,
        SenderId INT NOT NULL,
        Content NVARCHAR(1000) NOT NULL,
        CreatedAt DATETIME NOT NULL CONSTRAINT DF_GroupMessages_CreatedAt DEFAULT GETDATE(),
        CONSTRAINT FK_GM_Group FOREIGN KEY (GroupId) REFERENCES dbo.ConversationGroups(GroupId) ON DELETE CASCADE,
        CONSTRAINT FK_GM_Sender FOREIGN KEY (SenderId) REFERENCES dbo.Users(UserId)
    );
END;
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_GroupMessages_Group' AND object_id = OBJECT_ID(N'dbo.GroupMessages'))
    CREATE INDEX IX_GroupMessages_Group ON dbo.GroupMessages (GroupId, CreatedAt);
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_CGM_User' AND object_id = OBJECT_ID(N'dbo.ConversationGroupMembers'))
    CREATE INDEX IX_CGM_User ON dbo.ConversationGroupMembers (UserId, GroupId);
GO
