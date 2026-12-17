from flask import Blueprint, request, jsonify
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
    'SERVER=localhost\\SQLEXPRESS;'
    'DATABASE=InterestDB;'
    'UID=sa;'
    'PWD=JohnTitor488;'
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
        if row:
            return jsonify({"code": 200, "data": {"username": row[0], "nickname": row[1], "avatar_url": row[2], "bio": row[3]}}), 200
        return jsonify({"code": 404, "msg": "用户不存在"}), 404
    except Exception as e:
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn: conn.close()

@auth_bp.route('/user/profile', methods=['PUT'])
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
        cursor.execute("UPDATE Users SET Nickname = ?, AvatarUrl = ?, Bio = ?, UpdatedAt = GETDATE() WHERE UserId = ?", (nickname, avatar_url, bio, user_id))
        conn.commit()
        return jsonify({"code": 200, "msg": "个人信息更新成功"}), 200
    except Exception as e:
        if conn: conn.rollback()
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn: conn.close()