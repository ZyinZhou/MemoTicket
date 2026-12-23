"""User profile endpoints for MemoTicket."""

from flask import Blueprint, current_app, jsonify, request
from itsdangerous import BadSignature, SignatureExpired


user_bp = Blueprint("user", __name__)


def _authenticated_user_id():
    authorization = request.headers.get("Authorization", "")
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        return None

    try:
        payload = current_app.extensions["memoticket_token_serializer"].loads(
            token, max_age=24 * 60 * 60
        )
    except (BadSignature, SignatureExpired):
        return None

    user_id = payload.get("user_id") if isinstance(payload, dict) else None
    return user_id if isinstance(user_id, int) else None


def _unauthorized():
    return jsonify({"code": 401, "msg": "请登录后再操作"}), 401


@user_bp.get("/api/user/profile")
def get_profile():
    user_id = _authenticated_user_id()
    if user_id is None:
        return _unauthorized()

    conn = None
    try:
        conn = current_app.extensions["memoticket_db_connection"]()
        cursor = conn.cursor()
        row = cursor.execute(
            "SELECT UserId, Username, Nickname, Bio, AvatarUrl FROM Users WHERE UserId = ?",
            (user_id,),
        ).fetchone()
        if row is None:
            return jsonify({"code": 404, "msg": "用户不存在"}), 404

        cursor.execute(
            """SELECT i.InterestId, i.Name
               FROM UserInterests ui
               INNER JOIN Interests i ON i.InterestId = ui.InterestId
               WHERE ui.UserId = ?
               ORDER BY i.Name""",
            (user_id,),
        )
        interests = [
            {"id": interest.InterestId, "name": interest.Name}
            for interest in cursor.fetchall()
        ]

        avatar = row.AvatarUrl or ""
        return jsonify({
            "code": 200,
            "msg": "获取成功",
            "data": {
                "id": row.UserId,
                "username": row.Username,
                "nickname": row.Nickname or "",
                "bio": row.Bio or "",
                "avatar": avatar,
                "avatar_url": avatar,
                "interests": interests,
            },
        }), 200
    except Exception:
        current_app.logger.exception("读取用户资料失败")
        return jsonify({"code": 500, "msg": "读取用户资料失败，请检查数据库迁移和连接"}), 500
    finally:
        if conn is not None:
            conn.close()


@user_bp.get("/api/users/<int:user_id>/profile")
def get_public_profile(user_id):
    conn = None
    try:
        conn = current_app.extensions["memoticket_db_connection"]()
        cursor = conn.cursor()
        row = cursor.execute(
            "SELECT UserId, Username, Nickname, Bio, AvatarUrl FROM Users WHERE UserId = ?",
            (user_id,),
        ).fetchone()
        if row is None:
            return jsonify({"code": 404, "msg": "用户不存在"}), 404
        cursor.execute(
            """SELECT i.InterestId, i.Name
               FROM UserInterests ui
               INNER JOIN Interests i ON i.InterestId = ui.InterestId
               WHERE ui.UserId = ?
               ORDER BY i.Name""",
            (user_id,),
        )
        interests = [{"id": it.InterestId, "name": it.Name} for it in cursor.fetchall()]
        avatar = row.AvatarUrl or ""
        return jsonify({
            "code": 200,
            "msg": "获取成功",
            "data": {
                "id": row.UserId,
                "username": row.Username,
                "nickname": row.Nickname or "",
                "bio": row.Bio or "",
                "avatar": avatar,
                "avatar_url": avatar,
                "interests": interests,
            },
        }), 200
    except Exception:
        current_app.logger.exception("读取公开用户资料失败")
        return jsonify({"code": 500, "msg": "读取用户资料失败"}), 500
    finally:
        if conn is not None:
            conn.close()


@user_bp.put("/api/user/profile")
def update_profile():
    user_id = _authenticated_user_id()
    if user_id is None:
        return _unauthorized()

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"code": 400, "msg": "请求内容必须是 JSON 对象"}), 400

    nickname = data.get("nickname", "")
    bio = data.get("bio", "")
    avatar = data.get("avatar", data.get("avatar_url", ""))
    if not isinstance(nickname, str) or not isinstance(bio, str) or not isinstance(avatar, str):
        return jsonify({"code": 400, "msg": "昵称、个人简介和头像必须是文本"}), 400
    nickname, bio, avatar = nickname.strip(), bio.strip(), avatar.strip()
    if len(nickname) > 50:
        return jsonify({"code": 400, "msg": "昵称不能超过 50 个字符"}), 400
    if len(bio) > 500:
        return jsonify({"code": 400, "msg": "个人简介不能超过 500 个字符"}), 400
    if len(avatar) > 2_000_000:
        return jsonify({"code": 400, "msg": "头像图片过大，请选择更小的图片"}), 400

    interest_ids = None
    if "interests" in data:
        submitted_interests = data["interests"]
        if not isinstance(submitted_interests, list) or any(
            isinstance(interest_id, bool)
            or not isinstance(interest_id, int)
            or interest_id <= 0
            for interest_id in submitted_interests
        ):
            return jsonify({"code": 400, "msg": "兴趣必须是有效的兴趣ID数组"}), 400
        interest_ids = list(dict.fromkeys(submitted_interests))

    conn = None
    try:
        conn = current_app.extensions["memoticket_db_connection"]()
        cursor = conn.cursor()

        if interest_ids:
            placeholders = ", ".join("?" for _ in interest_ids)
            cursor.execute(
                f"SELECT InterestId FROM Interests WHERE InterestId IN ({placeholders})",
                interest_ids,
            )
            existing_interest_ids = {row.InterestId for row in cursor.fetchall()}
            if existing_interest_ids != set(interest_ids):
                return jsonify({"code": 400, "msg": "所选兴趣中包含无效项目"}), 400

        cursor.execute(
            "UPDATE Users SET Nickname = ?, Bio = ?, AvatarUrl = ? WHERE UserId = ?",
            (nickname or None, bio or None, avatar or None, user_id),
        )
        if cursor.rowcount == 0:
            conn.rollback()
            return jsonify({"code": 404, "msg": "用户不存在"}), 404

        if interest_ids is not None:
            cursor.execute("DELETE FROM UserInterests WHERE UserId = ?", (user_id,))
            for interest_id in interest_ids:
                cursor.execute(
                    "INSERT INTO UserInterests (UserId, InterestId) VALUES (?, ?)",
                    (user_id, interest_id),
                )

        conn.commit()
        cursor.execute("SELECT Username FROM Users WHERE UserId = ?", (user_id,))
        username_row = cursor.fetchone()
        cursor.execute(
            """SELECT i.InterestId, i.Name
               FROM UserInterests ui
               INNER JOIN Interests i ON i.InterestId = ui.InterestId
               WHERE ui.UserId = ?
               ORDER BY i.Name""",
            (user_id,),
        )
        interests = [
            {"id": row.InterestId, "name": row.Name}
            for row in cursor.fetchall()
        ]
        return jsonify({
            "code": 200,
            "msg": "信息更新成功",
            "data": {
                "id": user_id,
                "username": username_row.Username if username_row else "",
                "nickname": nickname,
                "bio": bio,
                "avatar": avatar,
                "avatar_url": avatar,
                "interests": interests,
            },
        }), 200
    except Exception:
        if conn is not None:
            conn.rollback()
        current_app.logger.exception("更新用户资料失败")
        return jsonify({"code": 500, "msg": "更新用户资料失败，请检查数据库迁移和连接"}), 500
    finally:
        if conn is not None:
            conn.close()
