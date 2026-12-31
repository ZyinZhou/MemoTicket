# -*- coding: utf-8 -*-
"""关注、私信与互动记录接口（A 成员系统集成）。

提供：
- GET  /api/community/shares/interactions?type=liked|favorited
- GET  /api/users/<int:user_id>/follow-stats
- POST /api/users/<int:user_id>/follow
- DELETE /api/users/<int:user_id>/follow
- GET  /api/users/<int:user_id>/followers
- GET  /api/users/<int:user_id>/following
- GET  /api/messages/conversations
- GET  /api/messages/conversations/<int:partner_id>
- POST /api/messages
- GET  /api/messages/unread-count
- POST /api/messages/read
"""

from flask import Blueprint, current_app, jsonify, request
from itsdangerous import BadSignature, SignatureExpired

from community_share_api import SHARE_SELECT, share_dict

social_bp = Blueprint("social", __name__)


def get_db_connection():
    return current_app.extensions["memoticket_db_connection"]()


def current_user_id():
    auth = request.headers.get("Authorization", "")
    scheme, _, token = auth.partition(" ")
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


def require_user():
    user_id = current_user_id()
    if user_id is None:
        return None, (jsonify({"code": 401, "msg": "请登录后再操作"}), 401)
    return user_id, None


def _unauthorized():
    return jsonify({"code": 401, "msg": "请登录后再操作"}), 401


def _fmt(value):
    if value is None:
        return ""
    if hasattr(value, "strftime"):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    return str(value)


def _page_values():
    try:
        page = int(request.args.get("page", 1))
        page_size = int(request.args.get("pageSize", request.args.get("page_size", 20)))
    except (TypeError, ValueError):
        return None, None
    if page < 1 or page_size < 1 or page_size > 100:
        return None, None
    return page, page_size


def _follow_counts(cursor, user_id):
    cursor.execute("SELECT COUNT(*) FROM dbo.Follows WHERE FolloweeId = ?", (user_id,))
    followers = int(cursor.fetchone()[0] or 0)
    cursor.execute("SELECT COUNT(*) FROM dbo.Follows WHERE FollowerId = ?", (user_id,))
    following = int(cursor.fetchone()[0] or 0)
    return followers, following


def _users_by_ids(cursor, ids):
    ids = [int(i) for i in ids if i is not None]
    if not ids:
        return {}
    placeholders = ", ".join("?" for _ in ids)
    cursor.execute(
        f"""SELECT u.UserId, u.Username, u.Nickname, u.AvatarUrl, u.Bio
            FROM dbo.Users u WHERE u.UserId IN ({placeholders})""",
        ids,
    )
    return {
        row.UserId: {
            "id": row.UserId,
            "username": row.Username or "",
            "nickname": row.Nickname or row.Username or "",
            "avatar": row.AvatarUrl or "",
            "avatar_url": row.AvatarUrl or "",
            "bio": row.Bio or "",
        }
        for row in cursor.fetchall()
    }


def _user_exists(cursor, user_id):
    cursor.execute("SELECT 1 FROM dbo.Users WHERE UserId = ?", (user_id,))
    return cursor.fetchone() is not None


@social_bp.get("/api/community/shares/interactions")
def share_interactions():
    """我点赞过 / 我收藏的分享（过滤已删除内容，支持分页）。"""
    user_id, error = require_user()
    if error:
        return error

    kind = str(request.args.get("type", "liked")).strip().lower()
    if kind not in ("liked", "favorited"):
        return jsonify({"code": 400, "msg": "type 只能是 liked 或 favorited"}), 400
    page, page_size = _page_values()
    if page is None:
        return jsonify({"code": 400, "msg": "分页参数必须是正整数"}), 400

    table = "dbo.ShareLikes" if kind == "liked" else "dbo.ShareFavorites"
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            f"""SELECT COUNT(*) FROM {table} il
                INNER JOIN dbo.Shares s ON s.ShareId = il.ShareId
                WHERE il.UserId = ? AND s.IsDeleted = 0""",
            (user_id,),
        )
        total = int(cursor.fetchone()[0] or 0)
        cursor.execute(
            SHARE_SELECT
            + f""" INNER JOIN {table} il ON il.ShareId = s.ShareId
                  WHERE il.UserId = ? AND s.IsDeleted = 0
                  ORDER BY il.CreatedAt DESC, s.ShareId DESC
                  OFFSET ? ROWS FETCH NEXT ? ROWS ONLY""",
            (user_id, user_id, user_id, (page - 1) * page_size, page_size),
        )
        rows = [share_dict(row) for row in cursor.fetchall()]
        cursor.execute(
            f"SELECT ShareId, CreatedAt FROM {table} WHERE UserId = ?",
            (user_id,),
        )
        interacted_at = {row.ShareId: _fmt(row.CreatedAt) for row in cursor.fetchall()}
        for item in rows:
            item["interactedAt"] = interacted_at.get(item.get("id"), "")
        return jsonify({
            "code": 200,
            "msg": "查询成功",
            "data": {"list": rows, "total": total, "page": page, "pageSize": page_size},
        }), 200
    except Exception:
        current_app.logger.exception("查询互动记录失败")
        return jsonify({"code": 500, "msg": "查询互动记录失败，请检查数据库结构"}), 500
    finally:
        if conn is not None:
            conn.close()


@social_bp.get("/api/users/<int:user_id>/follow-stats")
def follow_stats(user_id):
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        if not _user_exists(cursor, user_id):
            return jsonify({"code": 404, "msg": "用户不存在"}), 404
        followers, following = _follow_counts(cursor, user_id)
        viewer = current_user_id()
        is_following = False
        if viewer is not None:
            cursor.execute(
                "SELECT 1 FROM dbo.Follows WHERE FollowerId = ? AND FolloweeId = ?",
                (viewer, user_id),
            )
            is_following = cursor.fetchone() is not None
        return jsonify({
            "code": 200,
            "msg": "查询成功",
            "data": {
                "userId": user_id,
                "followers": followers,
                "following": following,
                "isFollowing": is_following,
            },
        }), 200
    except Exception:
        current_app.logger.exception("查询关注统计失败")
        return jsonify({"code": 500, "msg": "查询关注统计失败，请检查数据库结构"}), 500
    finally:
        if conn is not None:
            conn.close()


@social_bp.post("/api/users/<int:user_id>/follow")
def follow_user(user_id):
    user_id_auth, error = require_user()
    if error:
        return error
    if user_id_auth == user_id:
        return jsonify({"code": 400, "msg": "不能关注自己"}), 400
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        if not _user_exists(cursor, user_id):
            return jsonify({"code": 404, "msg": "用户不存在"}), 404
        cursor.execute(
            """IF NOT EXISTS (SELECT 1 FROM dbo.Follows WHERE FollowerId = ? AND FolloweeId = ?)
                 INSERT INTO dbo.Follows (FollowerId, FolloweeId) VALUES (?, ?)""",
            (user_id_auth, user_id, user_id_auth, user_id),
        )
        conn.commit()
        followers, following = _follow_counts(cursor, user_id)
        return jsonify({
            "code": 200,
            "msg": "关注成功",
            "data": {"isFollowing": True, "followers": followers, "following": following},
        }), 200
    except Exception:
        if conn is not None:
            conn.rollback()
        current_app.logger.exception("关注失败")
        return jsonify({"code": 500, "msg": "关注失败"}), 500
    finally:
        if conn is not None:
            conn.close()


@social_bp.delete("/api/users/<int:user_id>/follow")
def unfollow_user(user_id):
    user_id_auth, error = require_user()
    if error:
        return error
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        if not _user_exists(cursor, user_id):
            return jsonify({"code": 404, "msg": "用户不存在"}), 404
        cursor.execute(
            "DELETE FROM dbo.Follows WHERE FollowerId = ? AND FolloweeId = ?",
            (user_id_auth, user_id),
        )
        conn.commit()
        followers, following = _follow_counts(cursor, user_id)
        return jsonify({
            "code": 200,
            "msg": "已取消关注",
            "data": {"isFollowing": False, "followers": followers, "following": following},
        }), 200
    except Exception:
        if conn is not None:
            conn.rollback()
        current_app.logger.exception("取消关注失败")
        return jsonify({"code": 500, "msg": "取消关注失败"}), 500
    finally:
        if conn is not None:
            conn.close()


@social_bp.get("/api/users/<int:user_id>/followers")
def followers_list(user_id):
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        if not _user_exists(cursor, user_id):
            return jsonify({"code": 404, "msg": "用户不存在"}), 404
        cursor.execute(
            "SELECT FollowerId FROM dbo.Follows WHERE FolloweeId = ? ORDER BY CreatedAt DESC",
            (user_id,),
        )
        users = _users_by_ids(cursor, [row[0] for row in cursor.fetchall()])
        return jsonify({"code": 200, "msg": "查询成功", "data": list(users.values())}), 200
    except Exception:
        current_app.logger.exception("查询粉丝列表失败")
        return jsonify({"code": 500, "msg": "查询粉丝列表失败"}), 500
    finally:
        if conn is not None:
            conn.close()


@social_bp.get("/api/users/<int:user_id>/following")
def following_list(user_id):
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        if not _user_exists(cursor, user_id):
            return jsonify({"code": 404, "msg": "用户不存在"}), 404
        cursor.execute(
            "SELECT FolloweeId FROM dbo.Follows WHERE FollowerId = ? ORDER BY CreatedAt DESC",
            (user_id,),
        )
        users = _users_by_ids(cursor, [row[0] for row in cursor.fetchall()])
        return jsonify({"code": 200, "msg": "查询成功", "data": list(users.values())}), 200
    except Exception:
        current_app.logger.exception("查询关注列表失败")
        return jsonify({"code": 500, "msg": "查询关注列表失败"}), 500
    finally:
        if conn is not None:
            conn.close()


def _unread_count(cursor, user_id):
    cursor.execute(
        "SELECT COUNT(*) FROM dbo.Messages WHERE ReceiverId = ? AND IsRead = 0",
        (user_id,),
    )
    direct = int(cursor.fetchone()[0] or 0)
    return direct + _group_unread_count(cursor, user_id)


def _group_unread_count(cursor, user_id, group_id=None):
    cursor.execute(
        """SELECT COUNT(*) FROM dbo.GroupMessages gm
           INNER JOIN dbo.ConversationGroupMembers m ON m.GroupId = gm.GroupId AND m.UserId = ?
           WHERE gm.SenderId <> ? AND gm.CreatedAt > COALESCE(m.LastReadAt, m.JoinedAt)
             AND (? IS NULL OR gm.GroupId = ?)""",
        (user_id, user_id, group_id, group_id),
    )
    return int(cursor.fetchone()[0] or 0)


def _group_conversations(cursor, user_id):
    cursor.execute(
        """SELECT g.GroupId, g.ActivityId, g.Name, m.JoinedAt, m.LastReadAt,
                  (SELECT COUNT(*) FROM dbo.ConversationGroupMembers x WHERE x.GroupId = g.GroupId) AS MemberCount
           FROM dbo.ConversationGroupMembers m
           INNER JOIN dbo.ConversationGroups g ON g.GroupId = m.GroupId
           WHERE m.UserId = ?""",
        (user_id,),
    )
    groups = cursor.fetchall()
    result = []
    for g in groups:
        cursor.execute(
            """SELECT TOP 1 gm.Content, gm.CreatedAt, u.Nickname, u.Username
               FROM dbo.GroupMessages gm
               INNER JOIN dbo.Users u ON u.UserId = gm.SenderId
               WHERE gm.GroupId = ?
               ORDER BY gm.CreatedAt DESC, gm.MessageId DESC""",
            (g.GroupId,),
        )
        last = cursor.fetchone()
        last_content = (f"{last.Nickname or last.Username or '成员'}：{last.Content or ''}") if last else "群聊已创建，打个招呼吧"
        result.append({
            "kind": "group",
            "groupId": g.GroupId,
            "activityId": g.ActivityId,
            "name": g.Name,
            "partnerId": None,
            "avatar": "",
            "nickname": g.Name,
            "username": "",
            "memberCount": int(g.MemberCount or 0),
            "lastMessage": last_content,
            "lastMessageAt": _fmt(last.CreatedAt) if last else _fmt(g.JoinedAt),
            "unreadCount": _group_unread_count(cursor, user_id, g.GroupId),
        })
    return result


@social_bp.get("/api/messages/unread-count")
def unread_count():
    user_id, error = require_user()
    if error:
        return error
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        return jsonify({"code": 200, "msg": "查询成功", "data": {"unreadCount": _unread_count(cursor, user_id)}}), 200
    except Exception:
        current_app.logger.exception("查询未读消息数失败")
        return jsonify({"code": 500, "msg": "查询未读消息数失败，请检查数据库结构"}), 500
    finally:
        if conn is not None:
            conn.close()


@social_bp.get("/api/messages/conversations")
def conversations():
    """按最近一条消息聚合私信会话，并返回每个会话的未读数。"""
    user_id, error = require_user()
    if error:
        return error
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """SELECT MessageId, SenderId, ReceiverId, Content, IsRead, CreatedAt
               FROM dbo.Messages WHERE SenderId = ? OR ReceiverId = ?
               ORDER BY CreatedAt DESC, MessageId DESC""",
            (user_id, user_id),
        )
        rows = cursor.fetchall()
        partners = []
        seen = set()
        for row in rows:
            pid = row.ReceiverId if row.SenderId == user_id else row.SenderId
            if pid not in seen:
                seen.add(pid)
                partners.append((pid, row))
        partner_info = _users_by_ids(cursor, [p[0] for p in partners])
        result = []
        for pid, last in partners:
            info = partner_info.get(pid, {
                "id": pid, "username": "", "nickname": f"用户{pid}", "avatar": "", "bio": ""
            })
            unread = sum(
                1 for row in rows
                if row.SenderId == pid and row.ReceiverId == user_id and int(row.IsRead or 0) == 0
            )
            result.append({
                **info,
                "kind": "direct",
                "partnerId": pid,
                "groupId": None,
                "lastMessage": last.Content or "",
                "lastMessageAt": _fmt(last.CreatedAt),
                "unreadCount": unread,
            })
        result.extend(_group_conversations(cursor, user_id))
        result.sort(key=lambda item: item.get("lastMessageAt") or "", reverse=True)
        return jsonify({"code": 200, "msg": "查询成功", "data": result}), 200
    except Exception:
        current_app.logger.exception("查询私信会话失败")
        return jsonify({"code": 500, "msg": "查询私信会话失败，请检查数据库结构"}), 500
    finally:
        if conn is not None:
            conn.close()


@social_bp.get("/api/messages/conversations/<int:partner_id>")
def conversation_messages(partner_id):
    user_id, error = require_user()
    if error:
        return error
    if partner_id == user_id:
        return jsonify({"code": 400, "msg": "不能与自己私信"}), 400
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        if not _user_exists(cursor, partner_id):
            return jsonify({"code": 404, "msg": "用户不存在"}), 404
        cursor.execute(
            """UPDATE dbo.Messages SET IsRead = 1
               WHERE SenderId = ? AND ReceiverId = ? AND IsRead = 0""",
            (partner_id, user_id),
        )
        conn.commit()
        cursor.execute(
            """SELECT MessageId, SenderId, ReceiverId, Content, IsRead, CreatedAt
               FROM dbo.Messages
               WHERE (SenderId = ? AND ReceiverId = ?) OR (SenderId = ? AND ReceiverId = ?)
               ORDER BY CreatedAt ASC, MessageId ASC""",
            (user_id, partner_id, partner_id, user_id),
        )
        messages = [{
            "id": row.MessageId,
            "senderId": row.SenderId,
            "receiverId": row.ReceiverId,
            "content": row.Content or "",
            "isRead": bool(row.IsRead),
            "createdAt": _fmt(row.CreatedAt),
        } for row in cursor.fetchall()]
        partner = _users_by_ids(cursor, [partner_id]).get(partner_id, {
            "id": partner_id, "username": "", "nickname": f"用户{partner_id}", "avatar": ""
        })
        return jsonify({
            "code": 200,
            "msg": "查询成功",
            "data": {"partner": partner, "list": messages, "unreadCount": _unread_count(cursor, user_id)},
        }), 200
    except Exception:
        current_app.logger.exception("查询私信详情失败")
        return jsonify({"code": 500, "msg": "查询私信详情失败"}), 500
    finally:
        if conn is not None:
            conn.close()


@social_bp.get("/api/messages/conversations/groups/<int:group_id>")
def group_conversation_messages(group_id):
    user_id, error = require_user()
    if error:
        return error
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT GroupId, ActivityId, Name, CreatedBy FROM dbo.ConversationGroups WHERE GroupId = ?",
            (group_id,),
        )
        group = cursor.fetchone()
        if not group:
            return jsonify({"code": 404, "msg": "群聊不存在"}), 404
        cursor.execute(
            "SELECT 1 FROM dbo.ConversationGroupMembers WHERE GroupId = ? AND UserId = ?",
            (group_id, user_id),
        )
        if cursor.fetchone() is None:
            return jsonify({"code": 403, "msg": "你不是该群聊成员"}), 403
        cursor.execute(
            "UPDATE dbo.ConversationGroupMembers SET LastReadAt = GETDATE() WHERE GroupId = ? AND UserId = ?",
            (group_id, user_id),
        )
        conn.commit()
        cursor.execute(
            """SELECT gm.MessageId, gm.SenderId, gm.Content, gm.CreatedAt,
                      u.Username, u.Nickname, u.AvatarUrl
               FROM dbo.GroupMessages gm
               INNER JOIN dbo.Users u ON u.UserId = gm.SenderId
               WHERE gm.GroupId = ?
               ORDER BY gm.CreatedAt ASC, gm.MessageId ASC""",
            (group_id,),
        )
        messages = [{
            "id": row.MessageId,
            "senderId": row.SenderId,
            "senderName": row.Nickname or row.Username or f"用户{row.SenderId}",
            "senderAvatar": row.AvatarUrl or "",
            "content": row.Content or "",
            "createdAt": _fmt(row.CreatedAt),
        } for row in cursor.fetchall()]
        cursor.execute(
            """SELECT u.UserId, u.Username, u.Nickname, u.AvatarUrl
               FROM dbo.ConversationGroupMembers m
               INNER JOIN dbo.Users u ON u.UserId = m.UserId
               WHERE m.GroupId = ?
               ORDER BY m.JoinedAt ASC""",
            (group_id,),
        )
        members = [{
            "id": r.UserId,
            "username": r.Username or "",
            "nickname": r.Nickname or r.Username or "",
            "avatar": r.AvatarUrl or "",
        } for r in cursor.fetchall()]
        return jsonify({
            "code": 200,
            "msg": "查询成功",
            "data": {
                "group": {
                    "id": group.GroupId,
                    "kind": "group",
                    "groupId": group.GroupId,
                    "activityId": group.ActivityId,
                    "name": group.Name,
                    "memberCount": len(members),
                },
                "members": members,
                "list": messages,
                "unreadCount": _unread_count(cursor, user_id),
            },
        }), 200
    except Exception:
        current_app.logger.exception("查询群聊消息失败")
        return jsonify({"code": 500, "msg": "查询群聊消息失败，请检查数据库结构"}), 500
    finally:
        if conn is not None:
            conn.close()


@social_bp.post("/api/messages")
def send_message():
    user_id, error = require_user()
    if error:
        return error
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"code": 400, "msg": "请求内容必须是 JSON 对象"}), 400

    content = str(data.get("content") or "").strip()
    if not content:
        return jsonify({"code": 400, "msg": "消息内容不能为空"}), 400
    if len(content) > 1000:
        return jsonify({"code": 400, "msg": "消息内容不能超过 1000 个字符"}), 400

    group_id_raw = data.get("groupId", data.get("group_id"))
    conn = None
    try:
        if group_id_raw not in (None, ""):
            group_id = int(group_id_raw)
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT 1 FROM dbo.ConversationGroupMembers WHERE GroupId = ? AND UserId = ?",
                (group_id, user_id),
            )
            if cursor.fetchone() is None:
                return jsonify({"code": 403, "msg": "你不是该群聊成员"}), 403
            cursor.execute(
                """INSERT INTO dbo.GroupMessages (GroupId, SenderId, Content)
                   OUTPUT INSERTED.MessageId, INSERTED.CreatedAt VALUES (?, ?, ?)""",
                (group_id, user_id, content),
            )
            row = cursor.fetchone()
            cursor.execute(
                "UPDATE dbo.ConversationGroupMembers SET LastReadAt = GETDATE() WHERE GroupId = ? AND UserId = ?",
                (group_id, user_id),
            )
            conn.commit()
            return jsonify({
                "code": 200,
                "msg": "发送成功",
                "data": {
                    "id": row.MessageId,
                    "groupId": group_id,
                    "senderId": user_id,
                    "content": content,
                    "createdAt": _fmt(row.CreatedAt),
                },
            }), 200

        try:
            receiver_id = int(data.get("receiverId", data.get("receiver_id")))
        except (TypeError, ValueError):
            return jsonify({"code": 400, "msg": "收件人必须是有效的用户ID"}), 400
        if receiver_id == user_id:
            return jsonify({"code": 400, "msg": "不能给自己发私信"}), 400
        conn = get_db_connection()
        cursor = conn.cursor()
        if not _user_exists(cursor, receiver_id):
            return jsonify({"code": 404, "msg": "收件人不存在"}), 404
        cursor.execute(
            """INSERT INTO dbo.Messages (SenderId, ReceiverId, Content)
               OUTPUT INSERTED.MessageId, INSERTED.CreatedAt VALUES (?, ?, ?)""",
            (user_id, receiver_id, content),
        )
        row = cursor.fetchone()
        conn.commit()
        return jsonify({
            "code": 200,
            "msg": "发送成功",
            "data": {
                "id": row.MessageId,
                "senderId": user_id,
                "receiverId": receiver_id,
                "content": content,
                "isRead": False,
                "createdAt": _fmt(row.CreatedAt),
            },
        }), 200
    except Exception:
        if conn is not None:
            conn.rollback()
        current_app.logger.exception("发送私信失败")
        return jsonify({"code": 500, "msg": "发送私信失败"}), 500
    finally:
        if conn is not None:
            conn.close()


@social_bp.post("/api/messages/read")
def mark_messages_read():
    user_id, error = require_user()
    if error:
        return error
    data = request.get_json(silent=True) or {}
    partner_id = data.get("partnerId", data.get("partner_id"))
    group_id = data.get("groupId", data.get("group_id"))
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        if group_id not in (None, ""):
            cursor.execute(
                "SELECT 1 FROM dbo.ConversationGroupMembers WHERE GroupId = ? AND UserId = ?",
                (int(group_id), user_id),
            )
            if cursor.fetchone() is None:
                return jsonify({"code": 403, "msg": "你不是该群聊成员"}), 403
            cursor.execute(
                "UPDATE dbo.ConversationGroupMembers SET LastReadAt = GETDATE() WHERE GroupId = ? AND UserId = ?",
                (int(group_id), user_id),
            )
        elif partner_id not in (None, ""):
            cursor.execute(
                """UPDATE dbo.Messages SET IsRead = 1
                   WHERE SenderId = ? AND ReceiverId = ? AND IsRead = 0""",
                (int(partner_id), user_id),
            )
        else:
            cursor.execute(
                "UPDATE dbo.Messages SET IsRead = 1 WHERE ReceiverId = ? AND IsRead = 0",
                (user_id,),
            )
        conn.commit()
        return jsonify({"code": 200, "msg": "已标记为已读", "data": {"unreadCount": _unread_count(cursor, user_id)}}), 200
    except (TypeError, ValueError):
        return jsonify({"code": 400, "msg": "会话用户ID无效"}), 400
    except Exception:
        if conn is not None:
            conn.rollback()
        current_app.logger.exception("标记消息已读失败")
        return jsonify({"code": 500, "msg": "标记消息已读失败"}), 500
    finally:
        if conn is not None:
            conn.close()
