from flask import Blueprint, request, jsonify
import pyodbc
from auth_api import token_required, get_db_connection
from achievement_service import INTEREST_STARTER, unlock_achievements

interest_bp = Blueprint('interest_api', __name__)

@interest_bp.route('/interests', methods=['GET'])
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

@interest_bp.route('/interests/search', methods=['GET'])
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

@interest_bp.route('/interests', methods=['POST'])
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
        cursor.execute("INSERT INTO Interests (Name, IsPreset, CreatedBy) OUTPUT INSERTED.InterestId VALUES (?, 0, ?)", (name, user_id))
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

@interest_bp.route('/interests/<int:interest_id>/join', methods=['POST'])
@token_required
def join_interest(user_id, interest_id):
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO UserInterests (UserId, InterestId) VALUES (?, ?)", (user_id, interest_id))
        unlock_achievements(cursor, user_id, [INTEREST_STARTER])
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

@interest_bp.route('/interests/<int:interest_id>/quit', methods=['DELETE'])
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
