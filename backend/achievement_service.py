# -*- coding: utf-8 -*-
"""成就解锁规则与写入逻辑（与具体路由解耦，供各业务模块复用）。"""

# 成就编码与数据库 dbo.Achievements.Code 保持一致
INTEREST_STARTER = "INTEREST_STARTER"
FIRST_TICKET = "FIRST_TICKET"
TICKET_MASTER = "TICKET_MASTER"
FIRST_SHARE = "FIRST_SHARE"
SHARE_MASTER = "SHARE_MASTER"
FIRST_INTERACTION = "FIRST_INTERACTION"
TEAM_FOUNDER = "TEAM_FOUNDER"
TEAM_JOINER = "TEAM_JOINER"

# 编码 -> (达标所需条数, 统计 SQL, SQL 参数个数)
# 规则口径以确认后的成就清单与 docs/API.md 成就系统说明为准。
ACHIEVEMENT_RULES = {
    INTEREST_STARTER: (
        1,
        "SELECT COUNT(*) FROM dbo.UserInterests WHERE UserId = ?",
        1,
    ),
    FIRST_TICKET: (
        1,
        "SELECT COUNT(*) FROM dbo.Tickets WHERE UserId = ?",
        1,
    ),
    TICKET_MASTER: (
        5,
        "SELECT COUNT(*) FROM dbo.Tickets WHERE UserId = ?",
        1,
    ),
    FIRST_SHARE: (
        1,
        "SELECT COUNT(*) FROM dbo.Shares WHERE UserId = ? AND IsDeleted = 0",
        1,
    ),
    SHARE_MASTER: (
        5,
        "SELECT COUNT(*) FROM dbo.Shares WHERE UserId = ? AND IsDeleted = 0",
        1,
    ),
    FIRST_INTERACTION: (
        1,
        """SELECT (SELECT COUNT(*) FROM dbo.ShareLikes WHERE UserId = ?)
                + (SELECT COUNT(*) FROM dbo.ShareFavorites WHERE UserId = ?)
                + (SELECT COUNT(*) FROM dbo.ShareComments WHERE UserId = ?)""",
        3,
    ),
    TEAM_FOUNDER: (
        1,
        "SELECT COUNT(*) FROM dbo.TeamActivities WHERE UserId = ?",
        1,
    ),
    TEAM_JOINER: (
        1,
        "SELECT COUNT(*) FROM dbo.TeamActivityApplications "
        "WHERE UserId = ? AND Status = N'已通过'",
        1,
    ),
}


def _count_for_rule(cursor, user_id, code):
    rule = ACHIEVEMENT_RULES.get(code)
    if rule is None:
        raise ValueError("unknown achievement code: %s" % code)
    threshold, sql, param_count = rule
    cursor.execute(sql, (user_id,) * param_count)
    row = cursor.fetchone()
    count = int(row[0] or 0) if row else 0
    if count < 0:
        count = 0
    return count, int(threshold)


def get_achievement_progress(cursor, user_id, code):
    """返回单个成就的进度信息（不写库）。

    进度按与解锁判定相同的真实业务数据实时计算，供查询接口展示。
    """
    current, target = _count_for_rule(cursor, user_id, code)
    safe_target = target if target > 0 else 1
    percent = int(min(100, max(0, round((min(current, safe_target) / safe_target) * 100))))
    return {
        "current": current,
        "target": target,
        "percent": percent,
    }


def unlock_achievements(cursor, user_id, codes):
    """在业务动作成功后的同一事务内，按已确认规则即时写入解锁记录。

    - 只判定调用方指定的成就编码，不扫描全部成就；
    - 未达到阈值不写入，满足条件才写入；
    - 已存在解锁记录时由 NOT EXISTS 跳过，唯一约束兜底防重复；
    - 不提交事务，调用方应在业务写入完成后、conn.commit() 前调用。
    """
    if not user_id:
        return
    for code in codes:
        count, threshold = _count_for_rule(cursor, user_id, code)
        if count < threshold:
            continue
        cursor.execute(
            """INSERT INTO dbo.UserAchievements (UserId, AchievementId)
               SELECT ?, a.AchievementId
               FROM dbo.Achievements a
               WHERE a.Code = ?
                 AND NOT EXISTS (
                     SELECT 1 FROM dbo.UserAchievements ua
                     WHERE ua.UserId = ? AND ua.AchievementId = a.AchievementId
                 )""",
            (user_id, code, user_id),
        )
