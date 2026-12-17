from flask import Blueprint, request, jsonify
import pyodbc
from functools import wraps
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
import os

from achievement_service import FIRST_SHARE, SHARE_MASTER, unlock_achievements

share_bp = Blueprint('share_api', __name__)
SECRET_KEY = 'memo_ticket_secret_key_123'
serializer = URLSafeTimedSerializer(SECRET_KEY)
SHARE_TYPE_MAP = {0: "体验", 1: "推荐", 2: "避雷"}

# 注意：这里保留了你的 SQLEXPRESS 配置，方便你本地测试
DB_CONFIG = (
    'DRIVER={ODBC Driver 17 for SQL Server};'
    f'SERVER={os.environ.get("MEMOTICKET_DB_SERVER", "localhost")};'
    'DATABASE=InterestDB;'
    'UID=sa;'
    f'PWD={os.environ["MEMOTICKET_DB_PASSWORD"]};'
    'TrustServerCertificate=yes;'
)

def get_db_connection():
    return pyodbc.connect(DB_CONFIG)

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return jsonify({"code": 401, "msg": "未登录或缺少 Token"}), 401
        
        token = auth_header.split(" ")[1]
        try:
            data = serializer.loads(token, max_age=86400)
            user_id = data['user_id']
            token_nonce = data.get('nonce')
        except SignatureExpired:
            return jsonify({"code": 401, "msg": "登录已过期，请重新登录"}), 401
        except BadSignature:
            return jsonify({"code": 401, "msg": "无效的 Token"}), 401
        except Exception:
            return jsonify({"code": 401, "msg": "Token 验证失败"}), 401

        if token_nonce:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT TokenNonce FROM Users WHERE UserId = ?", (user_id,))
            row = cursor.fetchone()
            conn.close()
            if not row or row[0] != token_nonce:
                return jsonify({"code": 401, "msg": "登录已失效，请重新登录"}), 401
        return f(user_id, *args, **kwargs)
    return decorated

def validate_rating(share_type, rating):
    if share_type not in (1, 2):
        return True, None
    if not rating or not rating.get('target_name'):
        return False, "推荐/避雷必须填写目标名称(target_name)"
    score = rating.get('score')
    if score is not None:
        try:
            score = int(score)
        except (TypeError, ValueError):
            return False, "评分必须为整数"
        if not (1 <= score <= 5):
            return False, "评分必须在 1~5 之间"
    return True, None

@share_bp.route('/shares/types', methods=['GET'])
def get_share_types():
    return jsonify({"code": 200, "data": [{"value": k, "label": v} for k, v in SHARE_TYPE_MAP.items()]}), 200

@share_bp.route('/shares', methods=['POST'])
@token_required
def create_share(user_id):
    data = request.get_json() or {}
    title = (data.get('title') or '').strip()
    content = (data.get('content') or '').strip()
    interest_id = data.get('interest_id')
    share_type = data.get('share_type', 0)
    rating = data.get('rating')

    if not title or not content:
        return jsonify({"code": 400, "msg": "标题和内容不能为空"}), 400
    if len(title) > 100:
        return jsonify({"code": 400, "msg": "标题不能超过100字"}), 400
    if share_type not in (0, 1, 2):
        return jsonify({"code": 400, "msg": "share_type 只能是 0/1/2"}), 400

    ok, msg = validate_rating(share_type, rating)
    if not ok:
        return jsonify({"code": 400, "msg": msg}), 400

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        if interest_id:
            cursor.execute("SELECT 1 FROM Interests WHERE InterestId = ?", (interest_id,))
            if not cursor.fetchone():
                return jsonify({"code": 400, "msg": "兴趣不存在"}), 400

        cursor.execute(
            """INSERT INTO Shares (UserId, Title, Content, InterestId, ShareType)
               OUTPUT INSERTED.ShareId VALUES (?, ?, ?, ?, ?)""",
            (user_id, title, content, interest_id, share_type)
        )
        share_id = cursor.fetchone()[0]

        if share_type in (1, 2):
            cursor.execute(
                "INSERT INTO ShareRatings (ShareId, TargetName, Score) VALUES (?, ?, ?)",
                (share_id, rating['target_name'], rating.get('score'))
            )
        unlock_achievements(cursor, user_id, [FIRST_SHARE, SHARE_MASTER])
        conn.commit()
        return jsonify({"code": 200, "msg": "发布成功", "share_id": share_id}), 200
    except Exception as e:
        if conn: conn.rollback()
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn: conn.close()

@share_bp.route('/shares', methods=['GET'])
def get_shares():
    try:
        page = max(1, int(request.args.get('page', 1)))
        page_size = min(50, max(1, int(request.args.get('page_size', 10))))
        share_type = request.args.get('share_type')
        interest_id = request.args.get('interest_id')
    except ValueError:
        return jsonify({"code": 400, "msg": "分页参数必须为整数"}), 400

    offset = (page - 1) * page_size
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        where = ["s.IsDeleted = 0"]
        params = []
        if share_type is not None and share_type != '':
            where.append("s.ShareType = ?")
            params.append(int(share_type))
        if interest_id:
            where.append("s.InterestId = ?")
            params.append(int(interest_id))

        where_sql = " AND ".join(where)
        cursor.execute(f"SELECT COUNT(*) FROM Shares s WHERE {where_sql}", params)
        total = cursor.fetchone()[0]

        sql = f"""
            SELECT s.ShareId, s.Title, s.Content, s.ShareType, s.CreatedAt,
                   s.InterestId, i.Name AS InterestName,
                   u.UserId, u.Username, u.Nickname, u.AvatarUrl,
                   r.TargetName, r.Score
            FROM Shares s
            JOIN Users u ON s.UserId = u.UserId
            LEFT JOIN Interests i ON s.InterestId = i.InterestId
            LEFT JOIN ShareRatings r ON s.ShareId = r.ShareId
            WHERE {where_sql}
            ORDER BY s.CreatedAt DESC
            OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
        """
        cursor.execute(sql, params + [offset, page_size])
        rows = cursor.fetchall()

        data_list = []
        for r in rows:
            data_list.append({
                "share_id": r.ShareId,
                "title": r.Title,
                "content": r.Content,
                "share_type": r.ShareType,
                "share_type_label": SHARE_TYPE_MAP.get(r.ShareType, "未知"),
                "created_at": r.CreatedAt.strftime("%Y-%m-%d %H:%M:%S"),
                "interest": {"id": r.InterestId, "name": r.InterestName} if r.InterestId else None,
                "author": {"user_id": r.UserId, "username": r.Username, "nickname": r.Nickname, "avatar_url": r.AvatarUrl},
                "rating": {"target_name": r.TargetName, "score": r.Score} if r.TargetName else None
            })

        return jsonify({
            "code": 200,
            "data": {
                "list": data_list,
                "pagination": {"page": page, "page_size": page_size, "total": total, "total_pages": (total + page_size - 1) // page_size}
            }
        }), 200
    except Exception as e:
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn: conn.close()

@share_bp.route('/shares/<int:share_id>', methods=['GET'])
def get_share_detail(share_id):
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT s.ShareId, s.Title, s.Content, s.ShareType, s.CreatedAt,
                   s.InterestId, i.Name AS InterestName,
                   u.UserId, u.Username, u.Nickname, u.AvatarUrl, u.Bio,
                   r.TargetName, r.Score
            FROM Shares s
            JOIN Users u ON s.UserId = u.UserId
            LEFT JOIN Interests i ON s.InterestId = i.InterestId
            LEFT JOIN ShareRatings r ON s.ShareId = r.ShareId
            WHERE s.ShareId = ? AND s.IsDeleted = 0
        """, (share_id,))
        r = cursor.fetchone()
        if not r:
            return jsonify({"code": 404, "msg": "分享不存在或已删除"}), 404

        return jsonify({
            "code": 200,
            "data": {
                "share_id": r.ShareId, "title": r.Title, "content": r.Content,
                "share_type": r.ShareType, "share_type_label": SHARE_TYPE_MAP.get(r.ShareType, "未知"),
                "created_at": r.CreatedAt.strftime("%Y-%m-%d %H:%M:%S"),
                "interest": {"id": r.InterestId, "name": r.InterestName} if r.InterestId else None,
                "author": {"user_id": r.UserId, "username": r.Username, "nickname": r.Nickname, "avatar_url": r.AvatarUrl, "bio": r.Bio},
                "rating": {"target_name": r.TargetName, "score": r.Score} if r.TargetName else None
            }
        }), 200
    except Exception as e:
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn: conn.close()

@share_bp.route('/shares/<int:share_id>', methods=['PUT'])
@token_required
def update_share(user_id, share_id):
    data = request.get_json() or {}
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT UserId, Title, Content, InterestId, ShareType FROM Shares WHERE ShareId = ? AND IsDeleted = 0",
            (share_id,)
        )
        row = cursor.fetchone()
        if not row:
            return jsonify({"code": 404, "msg": "分享不存在或已删除"}), 404
        if row.UserId != user_id:
            return jsonify({"code": 403, "msg": "无权修改该分享"}), 403

        title = data['title'] if 'title' in data else row.Title
        content = data['content'] if 'content' in data else row.Content
        share_type = data['share_type'] if 'share_type' in data else row.ShareType
        interest_id = data['interest_id'] if 'interest_id' in data else row.InterestId
        rating = data.get('rating')

        title = (title or '').strip() if isinstance(title, str) else ''
        content = (content or '').strip() if isinstance(content, str) else ''
        if not title or not content:
            return jsonify({"code": 400, "msg": "标题和内容不能为空"}), 400
        if len(title) > 100:
            return jsonify({"code": 400, "msg": "标题不能超过100字"}), 400
        if share_type not in (0, 1, 2):
            return jsonify({"code": 400, "msg": "share_type 只能是 0/1/2"}), 400

        if interest_id:
            cursor.execute("SELECT 1 FROM Interests WHERE InterestId = ?", (interest_id,))
            if not cursor.fetchone():
                return jsonify({"code": 400, "msg": "兴趣不存在"}), 400

        if share_type in (1, 2):
            if rating is not None:
                ok, msg = validate_rating(share_type, rating)
                if not ok:
                    return jsonify({"code": 400, "msg": msg}), 400
            else:
                cursor.execute("SELECT 1 FROM ShareRatings WHERE ShareId = ?", (share_id,))
                has_rating = cursor.fetchone() is not None
                if not has_rating or 'share_type' in data:
                    return jsonify({"code": 400, "msg": "推荐/避雷必须填写目标名称(target_name)"}), 400

        cursor.execute(
            "UPDATE Shares SET Title = ?, Content = ?, InterestId = ?, ShareType = ? WHERE ShareId = ?",
            (title, content, interest_id, share_type, share_id)
        )
        if share_type == 0:
            cursor.execute("DELETE FROM ShareRatings WHERE ShareId = ?", (share_id,))
        elif rating is not None:
            cursor.execute("SELECT 1 FROM ShareRatings WHERE ShareId = ?", (share_id,))
            if cursor.fetchone():
                cursor.execute(
                    "UPDATE ShareRatings SET TargetName = ?, Score = ? WHERE ShareId = ?",
                    (rating['target_name'], rating.get('score'), share_id)
                )
            else:
                cursor.execute(
                    "INSERT INTO ShareRatings (ShareId, TargetName, Score) VALUES (?, ?, ?)",
                    (share_id, rating['target_name'], rating.get('score'))
                )
        conn.commit()
        return jsonify({"code": 200, "msg": "修改成功", "share_id": share_id}), 200
    except Exception as e:
        if conn: conn.rollback()
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn: conn.close()

@share_bp.route('/shares/<int:share_id>', methods=['DELETE'])
@token_required
def delete_share(user_id, share_id):
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT UserId FROM Shares WHERE ShareId = ? AND IsDeleted = 0", (share_id,))
        row = cursor.fetchone()
        if not row:
            return jsonify({"code": 404, "msg": "分享不存在或已删除"}), 404
        if row.UserId != user_id:
            return jsonify({"code": 403, "msg": "无权删除该分享"}), 403
        cursor.execute("UPDATE Shares SET IsDeleted = 1 WHERE ShareId = ?", (share_id,))
        conn.commit()
        return jsonify({"code": 200, "msg": "删除成功"}), 200
    except Exception as e:
        if conn: conn.rollback()
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn: conn.close()
