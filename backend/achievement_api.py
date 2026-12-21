# -*- coding: utf-8 -*-
"""成就查询接口（A：成就功能后端 / #57）。"""

from flask import Blueprint, jsonify

from auth_api import get_db_connection, token_required
from achievement_service import get_achievement_progress, unlock_achievements

achievement_bp = Blueprint('achievement_api', __name__)


@achievement_bp.route('/achievements', methods=['GET'])
@token_required
def get_achievements(user_id):
    # 返回系统设置的全部成就及当前用户的解锁状态与进度。
    # 兜底：若真实业务进度已达标但解锁记录缺失（如历史数据/旧版本遗漏），查询时补写解锁记录；
    # 补写使用与业务判定相同的规则，且仅在达标时写入，唯一约束防重复。
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """SELECT a.Code, a.Name, a.Description, ua.UnlockedAt
               FROM dbo.Achievements a
               LEFT JOIN dbo.UserAchievements ua
                 ON ua.AchievementId = a.AchievementId AND ua.UserId = ?
               ORDER BY a.SortOrder, a.AchievementId""",
            (user_id,),
        )
        data = []
        changed = False
        for row in cursor.fetchall():
            unlocked = row.UnlockedAt is not None
            unlocked_at = (
                row.UnlockedAt.strftime("%Y-%m-%d %H:%M:%S") if unlocked else None
            )
            progress = get_achievement_progress(cursor, user_id, row.Code)
            if (not unlocked) and progress["current"] >= progress["target"] and progress["target"] > 0:
                unlock_achievements(cursor, user_id, [row.Code])
                cursor.execute(
                    """SELECT ua.UnlockedAt
                       FROM dbo.UserAchievements ua
                       JOIN dbo.Achievements a ON a.AchievementId = ua.AchievementId
                       WHERE ua.UserId = ? AND a.Code = ?""",
                    (user_id, row.Code),
                )
                r2 = cursor.fetchone()
                if r2 and r2.UnlockedAt:
                    unlocked = True
                    unlocked_at = r2.UnlockedAt.strftime("%Y-%m-%d %H:%M:%S")
                    changed = True
            data.append({
                "code": row.Code,
                "name": row.Name,
                "description": row.Description,
                "unlocked": unlocked,
                "unlockedAt": unlocked_at,
                "progress": progress,
            })
        if changed:
            conn.commit()
        return jsonify({"code": 200, "msg": "查询成功", "data": data}), 200
    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn:
            conn.close()