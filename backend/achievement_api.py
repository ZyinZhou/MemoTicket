# -*- coding: utf-8 -*-
"""成就查询接口（A：成就功能后端 / #57）。"""

from flask import Blueprint, jsonify

from auth_api import get_db_connection, token_required
from achievement_service import get_achievement_progress

achievement_bp = Blueprint('achievement_api', __name__)


@achievement_bp.route('/achievements', methods=['GET'])
@token_required
def get_achievements(user_id):
    # 返回系统设置的全部成就及当前用户的解锁状态与进度；不在此处补写解锁记录，
    # 解锁只由业务动作成功后的即时判定完成。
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
        for row in cursor.fetchall():
            unlocked = row.UnlockedAt is not None
            progress = get_achievement_progress(cursor, user_id, row.Code)
            data.append({
                "code": row.Code,
                "name": row.Name,
                "description": row.Description,
                "unlocked": unlocked,
                "unlockedAt": (
                    row.UnlockedAt.strftime("%Y-%m-%d %H:%M:%S")
                    if unlocked else None
                ),
                "progress": progress,
            })
        return jsonify({"code": 200, "msg": "查询成功", "data": data}), 200
    except Exception as e:
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn:
            conn.close()