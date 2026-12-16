from flask import Flask, request, jsonify
from flask_cors import CORS
import pyodbc
from passlib.hash import pbkdf2_sha256
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from functools import wraps

app = Flask(__name__)
CORS(app, supports_credentials=True)

# 秘钥
app.config['SECRET_KEY'] = 'memo_ticket_secret_key_123'
serializer = URLSafeTimedSerializer(app.config['SECRET_KEY'])

# ================= 常量 =================
SHARE_TYPE_MAP = {0: "体验", 1: "推荐", 2: "避雷"}


def validate_rating(share_type, rating):
    """校验推荐/避雷的扩展数据，返回 (ok, msg)"""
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


# ================= 数据库连接配置 =================
DB_CONFIG = (
    'DRIVER={ODBC Driver 17 for SQL Server};'
    'SERVER=localhost\\SQLEXPRESS;'
    'DATABASE=InterestDB;'
    'UID=sa;'
    'PWD=JohnTitor488;'
)


def get_db_connection():
    return pyodbc.connect(DB_CONFIG)


# ================= 身份认证装饰器 =================
def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return jsonify({"code": 401, "msg": "未登录或缺少 Token"}), 401

        token = auth_header.split(" ")[1]

        try:
            data = serializer.loads(token, max_age=86400)  # 24小时过期
            user_id = data['user_id']
            token_nonce = data.get('nonce')
        except SignatureExpired:
            return jsonify({"code": 401, "msg": "登录已过期，请重新登录"}), 401
        except BadSignature:
            return jsonify({"code": 401, "msg": "无效的 Token"}), 401
        except Exception:
            return jsonify({"code": 401, "msg": "Token 验证失败"}), 401

        # 校验 nonce（防止退出后旧 token 还能用）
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


# ================= 1. 预设兴趣查询接口 =================
@app.route('/api/interests', methods=['GET'])
def get_interests():
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT InterestId, Name FROM Interests WHERE IsPreset = 1")
        rows = cursor.fetchall()
        return jsonify({"code": 200, "data": [{"id": r.InterestId, "name": r.Name} for r in rows]}), 200
    except Exception as e:
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn: conn.close()


# ================= 2. 用户注册接口 =================
@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json() or {}
    username = data.get('username')
    password = data.get('password')
    interest_ids = data.get('interests', [])

    if not username or not password:
        return jsonify({"code": 400, "msg": "用户名和密码不能为空"}), 400

    pw_hash = pbkdf2_sha256.hash(password)

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO Users (Username, PasswordHash) OUTPUT INSERTED.UserId VALUES (?, ?)",
            (username, pw_hash)
        )
        new_user_id = cursor.fetchone()[0]

        for i_id in interest_ids:
            cursor.execute("INSERT INTO UserInterests (UserId, InterestId) VALUES (?, ?)", (new_user_id, i_id))

        conn.commit()
        return jsonify({"code": 200, "msg": "注册成功"}), 200

    except pyodbc.IntegrityError:
        if conn: conn.rollback()
        return jsonify({"code": 400, "msg": "用户名已存在"}), 400
    except Exception as e:
        if conn: conn.rollback()
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn: conn.close()


# ================= 3. 用户登录接口 =================
@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    username = data.get('username')
    password = data.get('password')

    if not username or not password:
        return jsonify({"code": 400, "msg": "用户名和密码不能为空"}), 400

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT UserId, PasswordHash, TokenNonce FROM Users WHERE Username = ?", (username,))
        row = cursor.fetchone()

        if not row:
            return jsonify({"code": 400, "msg": "用户名或密码错误"}), 400

        user_id, pw_hash, token_nonce = row
        if pbkdf2_sha256.verify(password, pw_hash):
            token = serializer.dumps({"user_id": user_id, "nonce": token_nonce})
            return jsonify({
                "code": 200,
                "msg": "登录成功",
                "user_id": user_id,
                "token": token
            }), 200
        else:
            return jsonify({"code": 400, "msg": "用户名或密码错误"}), 400

    except Exception as e:
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn: conn.close()


# ================= 4. 退出登录接口 =================
@app.route('/api/logout', methods=['POST'])
@token_required
def logout(user_id):
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE Users SET TokenNonce = CONVERT(NVARCHAR(64), NEWID()) WHERE UserId = ?", (user_id,))
        conn.commit()
        return jsonify({"code": 200, "msg": "已退出登录"}), 200
    except Exception as e:
        if conn: conn.rollback()
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn: conn.close()


# ================= 5. 获取个人信息 =================
@app.route('/api/user/profile', methods=['GET'])
@token_required
def get_profile(user_id):
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT Username, Nickname, AvatarUrl, Bio FROM Users WHERE UserId = ?", (user_id,))
        row = cursor.fetchone()
        if row:
            return jsonify({
                "code": 200,
                "data": {
                    "username": row[0],
                    "nickname": row[1],
                    "avatar_url": row[2],
                    "bio": row[3]
                }
            }), 200
        return jsonify({"code": 404, "msg": "用户不存在"}), 404
    except Exception as e:
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn: conn.close()


# ================= 6. 修改个人信息 =================
@app.route('/api/user/profile', methods=['PUT'])
@token_required
def update_profile(user_id):
    data = request.get_json() or {}
    nickname = data.get('nickname')
    avatar_url = data.get('avatar_url')
    bio = data.get('bio')

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE Users SET Nickname = ?, AvatarUrl = ?, Bio = ?, UpdatedAt = GETDATE() WHERE UserId = ?",
            (nickname, avatar_url, bio, user_id)
        )
        conn.commit()
        return jsonify({"code": 200, "msg": "个人信息更新成功"}), 200
    except Exception as e:
        if conn: conn.rollback()
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn: conn.close()


# ================= 7. 搜索兴趣 =================
@app.route('/api/interests/search', methods=['GET'])
def search_interests():
    q = request.args.get('q', '')
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT InterestId, Name FROM Interests WHERE Name LIKE ?", (f'%{q}%',))
        rows = cursor.fetchall()
        return jsonify({"code": 200, "data": [{"id": r.InterestId, "name": r.Name} for r in rows]}), 200
    except Exception as e:
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn: conn.close()


# ================= 8. 创建自定义兴趣 =================
@app.route('/api/interests', methods=['POST'])
@token_required
def create_interest(user_id):
    data = request.get_json() or {}
    name = data.get('name')
    if not name:
        return jsonify({"code": 400, "msg": "兴趣名称不能为空"}), 400

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO Interests (Name, IsPreset, CreatedBy) OUTPUT INSERTED.InterestId VALUES (?, 0, ?)",
            (name, user_id)
        )
        new_id = cursor.fetchone()[0]
        conn.commit()
        return jsonify({"code": 200, "msg": "创建成功", "interest_id": new_id}), 200
    except pyodbc.IntegrityError:
        if conn: conn.rollback()
        return jsonify({"code": 400, "msg": "该兴趣已存在"}), 400
    except Exception as e:
        if conn: conn.rollback()
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn: conn.close()


# ================= 9. 加入兴趣 =================
@app.route('/api/interests/<int:interest_id>/join', methods=['POST'])
@token_required
def join_interest(user_id, interest_id):
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO UserInterests (UserId, InterestId) VALUES (?, ?)", (user_id, interest_id))
        conn.commit()
        return jsonify({"code": 200, "msg": "加入成功"}), 200
    except pyodbc.IntegrityError:
        if conn: conn.rollback()
        return jsonify({"code": 400, "msg": "你已加入过该兴趣"}), 400
    except Exception as e:
        if conn: conn.rollback()
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn: conn.close()


# ================= 10. 退出兴趣 =================
@app.route('/api/interests/<int:interest_id>/quit', methods=['DELETE'])
@token_required
def quit_interest(user_id, interest_id):
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM UserInterests WHERE UserId = ? AND InterestId = ?", (user_id, interest_id))
        conn.commit()
        return jsonify({"code": 200, "msg": "已退出该兴趣"}), 200
    except Exception as e:
        if conn: conn.rollback()
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn: conn.close()


# ================= 11. 分享类别元信息 =================
@app.route('/api/shares/types', methods=['GET'])
def get_share_types():
    return jsonify({
        "code": 200,
        "data": [{"value": k, "label": v} for k, v in SHARE_TYPE_MAP.items()]
    }), 200


# ================= 12. 发布分享接口（含推荐/避雷） =================
@app.route('/api/shares', methods=['POST'])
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

        conn.commit()
        return jsonify({"code": 200, "msg": "发布成功", "share_id": share_id}), 200

    except Exception as e:
        if conn: conn.rollback()
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn: conn.close()


# ================= 13. 分享列表查询接口（类别切换+分页） =================
@app.route('/api/shares', methods=['GET'])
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
                "author": {
                    "user_id": r.UserId,
                    "username": r.Username,
                    "nickname": r.Nickname,
                    "avatar_url": r.AvatarUrl
                },
                "rating": {"target_name": r.TargetName, "score": r.Score} if r.TargetName else None
            })

        return jsonify({
            "code": 200,
            "data": {
                "list": data_list,
                "pagination": {
                    "page": page,
                    "page_size": page_size,
                    "total": total,
                    "total_pages": (total + page_size - 1) // page_size
                }
            }
        }), 200

    except Exception as e:
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn: conn.close()


# ================= 14. 分享详情接口 =================
@app.route('/api/shares/<int:share_id>', methods=['GET'])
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
                "share_id": r.ShareId,
                "title": r.Title,
                "content": r.Content,
                "share_type": r.ShareType,
                "share_type_label": SHARE_TYPE_MAP.get(r.ShareType, "未知"),
                "created_at": r.CreatedAt.strftime("%Y-%m-%d %H:%M:%S"),
                "interest": {"id": r.InterestId, "name": r.InterestName} if r.InterestId else None,
                "author": {
                    "user_id": r.UserId,
                    "username": r.Username,
                    "nickname": r.Nickname,
                    "avatar_url": r.AvatarUrl,
                    "bio": r.Bio
                },
                "rating": {"target_name": r.TargetName, "score": r.Score} if r.TargetName else None
            }
        }), 200

    except Exception as e:
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn: conn.close()


# ================= 15. 删除自己的分享 =================
@app.route('/api/shares/<int:share_id>', methods=['DELETE'])
@token_required
def delete_share(user_id, share_id):
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE Shares SET IsDeleted = 1 WHERE ShareId = ? AND UserId = ?",
            (share_id, user_id)
        )
        if cursor.rowcount == 0:
            return jsonify({"code": 403, "msg": "无权删除或分享不存在"}), 403
        conn.commit()
        return jsonify({"code": 200, "msg": "删除成功"}), 200
    except Exception as e:
        if conn: conn.rollback()
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn: conn.close()


if __name__ == '__main__':
    app.run(debug=True, port=5000)