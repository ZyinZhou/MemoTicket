from flask import Blueprint, request, jsonify
import os
import pyodbc
from passlib.hash import pbkdf2_sha256
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from functools import wraps

from achievement_service import INTEREST_STARTER, unlock_achievements

auth_bp = Blueprint('auth_api', __name__)
SECRET_KEY = 'memo_ticket_secret_key_123'
serializer = URLSafeTimedSerializer(SECRET_KEY)

DB_CONFIG = (
    'DRIVER={ODBC Driver 17 for SQL Server};'
    'SERVER=localhost;'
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

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT TokenNonce FROM Users WHERE UserId = ?", (user_id,))
        row = cursor.fetchone()
        conn.close()
        if not row:
            return jsonify({"code": 401, "msg": "登录已失效，请重新登录"}), 401
        db_nonce = row[0]
        # 兼容历史空 nonce：仅当库中也为空时放行；logout 会写入新 nonce 从而使旧 token 失效
        if db_nonce != token_nonce:
            return jsonify({"code": 401, "msg": "登录已失效，请重新登录"}), 401

        return f(user_id, *args, **kwargs)
    return decorated

@auth_bp.route('/register', methods=['POST'])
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
        cursor.execute("INSERT INTO Users (Username, PasswordHash) OUTPUT INSERTED.UserId VALUES (?, ?)", (username, pw_hash))
        new_user_id = cursor.fetchone()[0]

        for i_id in interest_ids:
            cursor.execute("INSERT INTO UserInterests (UserId, InterestId) VALUES (?, ?)", (new_user_id, i_id))

        if interest_ids:
            unlock_achievements(cursor, new_user_id, [INTEREST_STARTER])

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

@auth_bp.route('/login', methods=['POST'])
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
            return jsonify({"code": 200, "msg": "登录成功", "user_id": user_id, "token": token}), 200
        else:
            return jsonify({"code": 400, "msg": "用户名或密码错误"}), 400
    except Exception as e:
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn: conn.close()

@auth_bp.route('/logout', methods=['POST'])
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

@auth_bp.route('/user/profile', methods=['GET'])
@token_required
def get_profile(user_id):
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT Username, Nickname, AvatarUrl, Bio FROM Users WHERE UserId = ?", (user_id,))
        row = cursor.fetchone()
        if not row:
            return jsonify({"code": 404, "msg": "用户不存在"}), 404
        cursor.execute(
            """SELECT i.InterestId, i.Name
               FROM UserInterests ui
               INNER JOIN Interests i ON i.InterestId = ui.InterestId
               WHERE ui.UserId = ?
               ORDER BY i.Name""",
            (user_id,),
        )
        interests = [{"id": r[0], "name": r[1]} for r in cursor.fetchall()]
        avatar = row[2] or ""
        return jsonify({"code": 200, "data": {
            "id": user_id,
            "username": row[0],
            "nickname": row[1] or "",
            "avatar": avatar,
            "avatar_url": avatar,
            "bio": row[3] or "",
            "interests": interests,
        }}), 200
    except Exception as e:
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn: conn.close()

@auth_bp.route('/user/profile', methods=['PUT'])
@token_required
def update_profile(user_id):
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify({"code": 400, "msg": "请求内容必须是 JSON 对象"}), 400

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT Nickname, AvatarUrl, Bio FROM Users WHERE UserId = ?", (user_id,))
        row = cursor.fetchone()
        if not row:
            return jsonify({"code": 404, "msg": "用户不存在"}), 404
        cur_nickname, cur_avatar, cur_bio = row[0] or "", row[1] or "", row[2] or ""

        nickname = data.get('nickname', cur_nickname)
        bio = data.get('bio', cur_bio)
        avatar = data.get('avatar', data.get('avatar_url', cur_avatar))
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
        if 'interests' in data or 'interestIds' in data:
            raw = data.get('interests', data.get('interestIds'))
            if not isinstance(raw, list) or any(
                isinstance(i, bool) or not isinstance(i, int) or i <= 0 for i in raw
            ):
                return jsonify({"code": 400, "msg": "兴趣必须是有效的兴趣ID数组"}), 400
            interest_ids = list(dict.fromkeys(raw))
            if interest_ids:
                placeholders = ", ".join("?" for _ in interest_ids)
                cursor.execute(
                    f"SELECT InterestId FROM Interests WHERE InterestId IN ({placeholders})",
                    interest_ids,
                )
                if {r[0] for r in cursor.fetchall()} != set(interest_ids):
                    return jsonify({"code": 400, "msg": "所选兴趣中包含无效项目"}), 400

        cursor.execute(
            "UPDATE Users SET Nickname = ?, Bio = ?, AvatarUrl = ?, UpdatedAt = GETDATE() WHERE UserId = ?",
            (nickname or None, bio or None, avatar or None, user_id),
        )
        if interest_ids is not None:
            cursor.execute("DELETE FROM UserInterests WHERE UserId = ?", (user_id,))
            for i_id in interest_ids:
                cursor.execute("INSERT INTO UserInterests (UserId, InterestId) VALUES (?, ?)", (user_id, i_id))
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
        interests = [{"id": r[0], "name": r[1]} for r in cursor.fetchall()]
        return jsonify({"code": 200, "msg": "个人信息更新成功", "data": {
            "id": user_id,
            "username": username_row[0] if username_row else "",
            "nickname": nickname, "bio": bio, "avatar": avatar, "avatar_url": avatar,
            "interests": interests,
        }}), 200
    except Exception as e:
        if conn: conn.rollback()
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn: conn.close()
