# -*- coding: utf-8 -*-
"""Database-backed community endpoints for the Shares model."""

import json

import pyodbc
from flask import Blueprint, current_app, jsonify, request
from itsdangerous import BadSignature, SignatureExpired

from achievement_service import (
    FIRST_INTERACTION,
    FIRST_SHARE,
    SHARE_MASTER,
    unlock_achievements,
)

community_share_bp = Blueprint("community_share", __name__)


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
        return None, (jsonify({"code": 401, "msg": "请先登录"}), 401)
    return user_id, None


def parse_json(value, fallback):
    if not value:
        return fallback
    try:
        parsed = json.loads(value)
        return parsed if isinstance(parsed, type(fallback)) else fallback
    except (TypeError, ValueError):
        return fallback


def share_dict(row):
    return {
        "id": row.ShareId,
        "title": row.Title,
        "content": row.Content,
        "author": {
            "id": row.UserId,
            "nickname": row.Nickname or row.Username,
        },
        "interestId": row.InterestId,
        "interestName": row.InterestName or "",
        "rating": row.Rating or 0,
        "tags": parse_json(row.TagsJson, []),
        "images": parse_json(row.ImagesJson, []),
        "ticket": (
            {
                "id": row.TicketId,
                "title": row.TicketTitle,
                "type": row.TicketType,
                "eventDate": str(row.EventDate) if row.EventDate else None,
                "venue": row.Venue,
            }
            if row.TicketId
            else None
        ),
        "likeCount": row.LikeCount or 0,
        "favoriteCount": row.FavoriteCount or 0,
        "commentCount": row.CommentCount or 0,
        "liked": bool(row.Liked),
        "favorited": bool(row.Favorited),
        "createTime": str(row.CreatedAt) if row.CreatedAt else None,
    }


SHARE_SELECT = """
    SELECT s.ShareId, s.Title, s.Content, s.UserId, u.Username, u.Nickname,
           s.InterestId, i.Name AS InterestName, s.Rating, s.TagsJson, s.ImagesJson,
           s.TicketId, t.Title AS TicketTitle, t.Type AS TicketType,
           t.EventDate, t.Venue, s.CreatedAt,
           (SELECT COUNT(*) FROM dbo.ShareLikes l WHERE l.ShareId = s.ShareId) AS LikeCount,
           (SELECT COUNT(*) FROM dbo.ShareFavorites f WHERE f.ShareId = s.ShareId) AS FavoriteCount,
           (SELECT COUNT(*) FROM dbo.ShareComments c WHERE c.ShareId = s.ShareId) AS CommentCount,
           CASE WHEN EXISTS (SELECT 1 FROM dbo.ShareLikes l WHERE l.ShareId = s.ShareId AND l.UserId = ?) THEN 1 ELSE 0 END AS Liked,
           CASE WHEN EXISTS (SELECT 1 FROM dbo.ShareFavorites f WHERE f.ShareId = s.ShareId AND f.UserId = ?) THEN 1 ELSE 0 END AS Favorited
    FROM dbo.Shares s
    INNER JOIN dbo.Users u ON u.UserId = s.UserId
    LEFT JOIN dbo.Interests i ON i.InterestId = s.InterestId
    LEFT JOIN dbo.Tickets t ON t.TicketId = s.TicketId
"""


def fetch_share(cursor, share_id, viewer_id=0):
    cursor.execute(
        SHARE_SELECT + " WHERE s.ShareId = ? AND s.IsDeleted = 0",
        (viewer_id, viewer_id, share_id),
    )
    row = cursor.fetchone()
    return share_dict(row) if row else None


def page_values():
    try:
        page = max(1, int(request.args.get("page", 1)))
        page_size = min(50, max(1, int(request.args.get("pageSize", 6))))
        return page, page_size
    except ValueError:
        return None, None


@community_share_bp.get("/api/community/overview")
def overview():
    viewer_id = current_user_id() or 0
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM dbo.Shares WHERE IsDeleted = 0")
        share_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM dbo.Interests")
        interest_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(DISTINCT UserId) FROM dbo.Shares WHERE IsDeleted = 0")
        author_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM dbo.ShareComments c JOIN dbo.Shares s ON s.ShareId=c.ShareId WHERE s.IsDeleted=0")
        comment_count = cursor.fetchone()[0]
        cursor.execute("SELECT InterestId, Name FROM dbo.Interests ORDER BY Name")
        interests = [{"id": row.InterestId, "name": row.Name} for row in cursor.fetchall()]
        cursor.execute(
            SHARE_SELECT
            + " WHERE s.IsDeleted = 0 ORDER BY (SELECT COUNT(*) FROM dbo.ShareLikes l WHERE l.ShareId=s.ShareId) DESC, s.CreatedAt DESC OFFSET 0 ROWS FETCH NEXT 6 ROWS ONLY",
            (viewer_id, viewer_id),
        )
        hot = [share_dict(row) for row in cursor.fetchall()]
        return jsonify({"code": 200, "data": {
            "stats": {"shareCount": share_count, "interestCount": interest_count,
                      "authorCount": author_count, "commentCount": comment_count},
            "interests": interests, "hot": hot,
        }}), 200
    except Exception:
        current_app.logger.exception("加载社区首页失败")
        return jsonify({"code": 500, "msg": "加载社区首页失败"}), 500
    finally:
        if conn:
            conn.close()


@community_share_bp.get("/api/community/feed")
def feed():
    page, page_size = page_values()
    if page is None:
        return jsonify({"code": 400, "msg": "分页参数必须是整数"}), 400
    viewer_id = current_user_id() or 0
    conditions = ["s.IsDeleted = 0"]
    params = []
    interest_id = request.args.get("interestId", "").strip()
    keyword = request.args.get("keyword", "").strip()
    if interest_id:
        try:
            conditions.append("s.InterestId = ?")
            params.append(int(interest_id))
        except ValueError:
            return jsonify({"code": 400, "msg": "兴趣编号必须是整数"}), 400
    if keyword:
        conditions.append("(s.Title LIKE ? OR s.Content LIKE ?)")
        params.extend([f"%{keyword}%", f"%{keyword}%"])
    where = " AND ".join(conditions)
    sort = request.args.get("sort", "latest")
    order = (
        "(SELECT COUNT(*) FROM dbo.ShareLikes l WHERE l.ShareId=s.ShareId) DESC, s.CreatedAt DESC"
        if sort == "hot" else "s.CreatedAt DESC, s.ShareId DESC"
    )
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(f"SELECT COUNT(*) FROM dbo.Shares s WHERE {where}", params)
        total = cursor.fetchone()[0]
        cursor.execute(
            SHARE_SELECT + f" WHERE {where} ORDER BY {order} OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
            (viewer_id, viewer_id, *params, (page - 1) * page_size, page_size),
        )
        rows = [share_dict(row) for row in cursor.fetchall()]
        return jsonify({"code": 200, "data": {"list": rows, "total": total,
            "page": page, "pageSize": page_size}}), 200
    except Exception:
        current_app.logger.exception("查询社区动态失败")
        return jsonify({"code": 500, "msg": "查询社区动态失败"}), 500
    finally:
        if conn:
            conn.close()


@community_share_bp.get("/api/community/shares/mine")
def my_shares():
    user_id, error = require_user()
    if error:
        return error
    page, page_size = page_values()
    if page is None:
        return jsonify({"code": 400, "msg": "分页参数必须是整数"}), 400
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM dbo.Shares WHERE UserId=? AND IsDeleted=0", (user_id,))
        total = cursor.fetchone()[0]
        cursor.execute(SHARE_SELECT + " WHERE s.UserId=? AND s.IsDeleted=0 ORDER BY s.CreatedAt DESC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
                       (user_id, user_id, user_id, (page - 1) * page_size, page_size))
        return jsonify({"code": 200, "data": {"list": [share_dict(r) for r in cursor.fetchall()], "total": total,
            "page": page, "pageSize": page_size}}), 200
    except Exception:
        current_app.logger.exception("查询我的分享失败")
        return jsonify({"code": 500, "msg": "查询我的分享失败"}), 500
    finally:
        if conn:
            conn.close()


@community_share_bp.get("/api/community/shares/<int:share_id>")
def share_detail(share_id):
    conn = None
    try:
        conn = get_db_connection()
        share = fetch_share(conn.cursor(), share_id, current_user_id() or 0)
        if not share:
            return jsonify({"code": 404, "msg": "分享不存在"}), 404
        return jsonify({"code": 200, "data": share}), 200
    except Exception:
        current_app.logger.exception("查询分享详情失败")
        return jsonify({"code": 500, "msg": "查询分享详情失败"}), 500
    finally:
        if conn:
            conn.close()


def validate_share(data):
    title = str(data.get("title") or "").strip()
    content = str(data.get("content") or "").strip()
    if not title or len(title) > 100:
        return None, "标题不能为空且不能超过100字"
    if not content or len(content) > 4000:
        return None, "正文不能为空且不能超过4000字"
    tags, images = data.get("tags", []), data.get("images", [])
    if not isinstance(tags, list) or len(tags) > 10 or any(not isinstance(x, str) for x in tags):
        return None, "标签格式不正确"
    if not isinstance(images, list) or len(images) > 3 or any(not isinstance(x, str) for x in images):
        return None, "图片格式不正确"
    try:
        interest_id = int(data["interestId"]) if data.get("interestId") else None
        ticket_id = int(data["ticketId"]) if data.get("ticketId") else None
        rating = int(data.get("rating") or 0)
    except (TypeError, ValueError):
        return None, "兴趣、票根或评分格式不正确"
    if rating < 0 or rating > 5:
        return None, "评分须为0到5"
    return {"title": title, "content": content, "tags": tags, "images": images,
            "interest_id": interest_id, "ticket_id": ticket_id, "rating": rating}, None


def save_share(share_id=None):
    user_id, error = require_user()
    if error:
        return error
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"code": 400, "msg": "请求内容必须是JSON对象"}), 400
    values, message = validate_share(data)
    if message:
        return jsonify({"code": 400, "msg": message}), 400
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        if values["interest_id"]:
            cursor.execute("SELECT 1 FROM dbo.Interests WHERE InterestId=?", (values["interest_id"],))
            if not cursor.fetchone():
                return jsonify({"code": 400, "msg": "兴趣不存在"}), 400
        if values["ticket_id"]:
            cursor.execute("SELECT 1 FROM dbo.Tickets WHERE TicketId=? AND UserId=?", (values["ticket_id"], user_id))
            if not cursor.fetchone():
                return jsonify({"code": 400, "msg": "只能关联自己的票根"}), 400
        created = share_id is None
        if created:
            cursor.execute("""INSERT INTO dbo.Shares
                (UserId, Title, Content, InterestId, TicketId, Rating, TagsJson, ImagesJson, ShareType)
                OUTPUT INSERTED.ShareId VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)""",
                (user_id, values["title"], values["content"], values["interest_id"], values["ticket_id"],
                 values["rating"], json.dumps(values["tags"], ensure_ascii=False), json.dumps(values["images"], ensure_ascii=False)))
            share_id = cursor.fetchone()[0]
        else:
            cursor.execute("""UPDATE dbo.Shares SET Title=?, Content=?, InterestId=?, TicketId=?, Rating=?, TagsJson=?, ImagesJson=?
                WHERE ShareId=? AND UserId=? AND IsDeleted=0""",
                (values["title"], values["content"], values["interest_id"], values["ticket_id"], values["rating"],
                 json.dumps(values["tags"], ensure_ascii=False), json.dumps(values["images"], ensure_ascii=False), share_id, user_id))
            if cursor.rowcount == 0:
                return jsonify({"code": 404, "msg": "分享不存在或无权修改"}), 404
        if created:
            unlock_achievements(cursor, user_id, [FIRST_SHARE, SHARE_MASTER])
        conn.commit()
        return jsonify({"code": 200, "msg": "保存成功", "data": fetch_share(cursor, share_id, user_id)}), 200
    except Exception:
        if conn:
            conn.rollback()
        current_app.logger.exception("保存分享失败")
        return jsonify({"code": 500, "msg": "保存分享失败，请检查数据库迁移是否已执行"}), 500
    finally:
        if conn:
            conn.close()


@community_share_bp.post("/api/community/shares")
def create_share():
    return save_share()


@community_share_bp.put("/api/community/shares/<int:share_id>")
def update_share(share_id):
    return save_share(share_id)


@community_share_bp.delete("/api/community/shares/<int:share_id>")
def delete_share(share_id):
    user_id, error = require_user()
    if error:
        return error
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE dbo.Shares SET IsDeleted=1 WHERE ShareId=? AND UserId=? AND IsDeleted=0", (share_id, user_id))
        if cursor.rowcount == 0:
            return jsonify({"code": 404, "msg": "分享不存在或无权删除"}), 404
        conn.commit()
        return jsonify({"code": 200, "msg": "删除成功"}), 200
    except Exception:
        if conn:
            conn.rollback()
        current_app.logger.exception("删除分享失败")
        return jsonify({"code": 500, "msg": "删除分享失败"}), 500
    finally:
        if conn:
            conn.close()


def toggle_reaction(share_id, table, key, response_key):
    user_id, error = require_user()
    if error:
        return error
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM dbo.Shares WHERE ShareId=? AND IsDeleted=0", (share_id,))
        if not cursor.fetchone():
            return jsonify({"code": 404, "msg": "分享不存在"}), 404
        cursor.execute(f"SELECT 1 FROM dbo.{table} WHERE ShareId=? AND UserId=?", (share_id, user_id))
        active = cursor.fetchone() is None
        if active:
            cursor.execute(f"INSERT INTO dbo.{table} (ShareId, UserId) VALUES (?, ?)", (share_id, user_id))
            unlock_achievements(cursor, user_id, [FIRST_INTERACTION])
        else:
            cursor.execute(f"DELETE FROM dbo.{table} WHERE ShareId=? AND UserId=?", (share_id, user_id))
        cursor.execute(f"SELECT COUNT(*) FROM dbo.{table} WHERE ShareId=?", (share_id,))
        count = cursor.fetchone()[0]
        conn.commit()
        return jsonify({"code": 200, "data": {"id": share_id, response_key: active,
            "likeCount" if table == "ShareLikes" else "favoriteCount": count}}), 200
    except Exception:
        if conn:
            conn.rollback()
        current_app.logger.exception("更新分享互动失败")
        return jsonify({"code": 500, "msg": "更新互动状态失败，请确认已执行数据库迁移"}), 500
    finally:
        if conn:
            conn.close()


@community_share_bp.post("/api/community/shares/<int:share_id>/like")
def toggle_like(share_id):
    return toggle_reaction(share_id, "ShareLikes", "liked", "liked")


@community_share_bp.post("/api/community/shares/<int:share_id>/favorite")
def toggle_favorite(share_id):
    return toggle_reaction(share_id, "ShareFavorites", "favorited", "favorited")


@community_share_bp.get("/api/community/shares/<int:share_id>/comments")
def comments(share_id):
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM dbo.Shares WHERE ShareId=? AND IsDeleted=0", (share_id,))
        if not cursor.fetchone():
            return jsonify({"code": 404, "msg": "分享不存在"}), 404
        cursor.execute("""SELECT c.CommentId, c.Content, c.CreatedAt, u.UserId,
            COALESCE(NULLIF(u.Nickname, ''), u.Username) AS AuthorName
            FROM dbo.ShareComments c JOIN dbo.Users u ON u.UserId=c.UserId
            WHERE c.ShareId=? ORDER BY c.CreatedAt, c.CommentId""", (share_id,))
        rows = [{"id": r.CommentId, "content": r.Content, "createTime": str(r.CreatedAt),
                 "author": {"id": r.UserId, "nickname": r.AuthorName}}
                for r in cursor.fetchall()]
        return jsonify({"code": 200, "data": rows}), 200
    except Exception:
        current_app.logger.exception("查询分享评论失败")
        return jsonify({"code": 500, "msg": "查询评论失败"}), 500
    finally:
        if conn:
            conn.close()


@community_share_bp.post("/api/community/shares/<int:share_id>/comments")
def add_comment(share_id):
    user_id, error = require_user()
    if error:
        return error
    data = request.get_json(silent=True)
    content = data.get("content", "").strip() if isinstance(data, dict) else ""
    if not content or len(content) > 1000:
        return jsonify({"code": 400, "msg": "评论不能为空且不能超过1000字"}), 400
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""INSERT INTO dbo.ShareComments (ShareId, UserId, Content)
            OUTPUT INSERTED.CommentId, INSERTED.CreatedAt
            SELECT ?, ?, ? WHERE EXISTS (SELECT 1 FROM dbo.Shares WHERE ShareId=? AND IsDeleted=0)""",
            (share_id, user_id, content, share_id))
        row = cursor.fetchone()
        if not row:
            return jsonify({"code": 404, "msg": "分享不存在"}), 404
        unlock_achievements(cursor, user_id, [FIRST_INTERACTION])
        cursor.execute("SELECT COALESCE(NULLIF(Nickname, ''), Username) FROM dbo.Users WHERE UserId=?", (user_id,))
        name = cursor.fetchone()[0]
        conn.commit()
        return jsonify({"code": 200, "data": {"id": row.CommentId, "content": content,
            "createTime": str(row.CreatedAt), "author": {"id": user_id, "nickname": name}}}), 200
    except Exception:
        if conn:
            conn.rollback()
        current_app.logger.exception("发布分享评论失败")
        return jsonify({"code": 500, "msg": "发布评论失败，请确认已执行数据库迁移"}), 500
    finally:
        if conn:
            conn.close()
