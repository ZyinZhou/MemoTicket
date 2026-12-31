# -*- coding: utf-8 -*-
# 组队活动接口（E：后端开发2 组队活动管理）
# 采用 Blueprint 独立成模块，避免与其他成员在 app.py 中的接口相互冲突
#
# 接入方式：app.py 底部已通过 app.register_blueprint(team_bp) 注册
#
# 对接说明：
#   - 鉴权：创建/修改/删除活动、报名、撤回、查看与审批申请需 Authorization: Bearer <token>；列表与详情可匿名浏览
#   - 返回格式：{ "code": 200, "msg": "...", "data": {...} }，与现有接口一致
#   - 字段口径：返回字段名与前端页面一致（id、userId、title、description、eventDate、venue、capacity、status、signupCount、createTime）
#   - 表依赖：Users(UserId)、TeamActivities、TeamActivityApplications
#   - 本模块提供活动 CRUD、报名/退出、申请列表与审批接口

import os

from flask import Blueprint, request, jsonify, current_app
from itsdangerous import URLSafeTimedSerializer
from datetime import datetime
import pyodbc

from team_model import TeamActivity
from achievement_service import TEAM_FOUNDER, TEAM_JOINER, unlock_achievements

team_bp = Blueprint('team', __name__)

# 签名密钥，与 auth_api 登录模块保持一致；app.py 未配置 SECRET_KEY 时回退到本常量
SECRET_KEY = 'memo_ticket_secret_key_123'

# 数据库连接配置，与 app.py 保持一致
# 说明：暂复制一份，避免模块间循环导入
DB_CONFIG = (
    'DRIVER={ODBC Driver 17 for SQL Server};'
    'SERVER=localhost;'
    'DATABASE=InterestDB;'
    'UID=sa;'
    f'PWD={os.environ["MEMOTICKET_DB_PASSWORD"]};'
    'TrustServerCertificate=yes;'
)

# 活动状态取值：招募中、已关闭；创建时默认招募中，修改接口可置为已关闭，关闭后不可再改
ACTIVITY_STATUS_OPEN = "招募中"
ACTIVITY_STATUS_CLOSED = "已关闭"
ACTIVITY_STATUSES = (ACTIVITY_STATUS_OPEN, ACTIVITY_STATUS_CLOSED)

# 申请状态取值：待处理、已通过、已拒绝；仅“已通过”计入活动参与人数
APPLICATION_STATUS_PENDING = "待处理"
APPLICATION_STATUS_APPROVED = "已通过"
APPLICATION_STATUS_REJECTED = "已拒绝"
APPLICATION_STATUSES = (
    APPLICATION_STATUS_PENDING,
    APPLICATION_STATUS_APPROVED,
    APPLICATION_STATUS_REJECTED,
)

def get_db_connection():
    return pyodbc.connect(DB_CONFIG)

def get_current_user_id():
    # 从请求头 Authorization 解析当前用户ID，token 有效期 24 小时，与登录接口一致
    # 解析失败返回 None，由调用方返回 401
    auth = request.headers.get('Authorization', '')
    if not auth.startswith('Bearer '):
        return None
    token = auth[7:]
    secret = current_app.config.get('SECRET_KEY') or SECRET_KEY
    serializer = URLSafeTimedSerializer(secret)
    try:
        data = serializer.loads(token, max_age=86400)
        return data.get('user_id')
    except Exception:
        return None

def get_json_body():
    # 获取请求体 JSON，非对象类型统一返回空字典，避免后续取值报错
    body = request.get_json(silent=True)
    return body if isinstance(body, dict) else {}

def parse_activity_fields(data, existing=None):
    # 校验组队活动字段，返回 (错误提示, 规范化字段字典)
    # existing 不为空时，请求未提交的字段沿用原活动值，用于修改接口
    # 规则：title 必填且不超过100字符；description 不超过500字符；
    #       event_date 格式 YYYY-MM-DD；venue 不超过100字符；capacity 为正整数
    if 'title' in data:
        title = str(data.get('title') or '').strip()
    else:
        title = existing.title if existing else ''
    if not title:
        return "活动标题不能为空", None
    if len(title) > 100:
        return "活动标题不能超过100个字符", None

    if 'description' in data:
        description = str(data.get('description') or '').strip() or None
    else:
        description = existing.description if existing else None
    if description and len(description) > 500:
        return "活动描述不能超过500个字符", None

    if 'event_date' in data or 'eventDate' in data:
        raw_value = data.get('event_date') if 'event_date' in data else data.get('eventDate')
        raw_date = str(raw_value or '').strip()
        event_date = None
        if raw_date:
            try:
                event_date = datetime.strptime(raw_date, '%Y-%m-%d').date()
            except ValueError:
                return "活动时间格式应为 YYYY-MM-DD", None
    else:
        event_date = existing.event_date if existing else None

    if 'venue' in data:
        venue = str(data.get('venue') or '').strip() or None
    else:
        venue = existing.venue if existing else None
    if venue and len(venue) > 100:
        return "活动地点不能超过100个字符", None

    if 'capacity' in data:
        raw_capacity = data.get('capacity')
        if raw_capacity is None:
            return "人数上限必须为正整数", None
        if isinstance(raw_capacity, bool) or (isinstance(raw_capacity, float) and not raw_capacity.is_integer()):
            return "人数上限必须为正整数", None
        try:
            capacity = int(raw_capacity)
        except (TypeError, ValueError):
            return "人数上限必须为正整数", None
        if capacity < 1:
            return "人数上限必须为正整数", None
    else:
        capacity = existing.capacity if existing else None
    if capacity is None:
        return "人数上限必须为正整数", None

    if 'interestId' in data or 'interest_id' in data:
        raw_interest_id = data.get('interestId') if 'interestId' in data else data.get('interest_id')
        if raw_interest_id in (None, ''):
            interest_id = None
        else:
            if isinstance(raw_interest_id, bool):
                return "兴趣编号必须为正整数", None
            try:
                interest_id = int(raw_interest_id)
            except (TypeError, ValueError):
                return "兴趣编号必须为正整数", None
            if interest_id <= 0:
                return "兴趣编号必须为正整数", None
    else:
        interest_id = existing.interest_id if existing else None

    return "", {
        "title": title,
        "description": description,
        "event_date": event_date,
        "venue": venue,
        "capacity": capacity,
        "interest_id": interest_id
    }

def count_approved_applications(cursor, activity_id):
    # 统计活动当前已通过的参与人数，用于人数上限校验
    cursor.execute(
        "SELECT COUNT(ApplicationId) FROM TeamActivityApplications WHERE ActivityId = ? AND Status = ?",
        (activity_id, APPLICATION_STATUS_APPROVED)
    )
    return int(cursor.fetchone()[0] or 0)


def ensure_activity_group(cursor, activity_id, creator_id, title):
    """为组队活动建立群聊，并把发起人与所有已通过申请的成员拉入同一群。"""
    cursor.execute(
        "SELECT GroupId FROM dbo.ConversationGroups WHERE ActivityId = ?",
        (activity_id,)
    )
    row = cursor.fetchone()
    if row:
        group_id = row[0]
    else:
        name = f"组队群 · {title or ('活动' + str(activity_id))}"[:100]
        cursor.execute(
            """INSERT INTO dbo.ConversationGroups (ActivityId, Name, CreatedBy)
               OUTPUT INSERTED.GroupId VALUES (?, ?, ?)""",
            (activity_id, name, creator_id)
        )
        group_id = cursor.fetchone()[0]

    member_ids = {int(creator_id)}
    cursor.execute(
        """SELECT UserId FROM dbo.TeamActivityApplications
           WHERE ActivityId = ? AND Status = ?""",
        (activity_id, APPLICATION_STATUS_APPROVED)
    )
    member_ids.update(int(r[0]) for r in cursor.fetchall())
    for uid in sorted(member_ids):
        cursor.execute(
            """IF NOT EXISTS (SELECT 1 FROM dbo.ConversationGroupMembers WHERE GroupId = ? AND UserId = ?)
                 INSERT INTO dbo.ConversationGroupMembers (GroupId, UserId) VALUES (?, ?)""",
            (group_id, uid, group_id, uid)
        )
    return group_id

def load_activity_list(cursor, interest_id=None):
    # 查询全部活动并统计参与人数；有活动时间的按时间升序，同日创建时间倒序，无时间的排最后
    # 参与人数口径：状态为“已通过”的申请记录
    cursor.execute(
        """SELECT a.ActivityId, a.UserId, a.Title, a.Description, a.EventDate,
                  a.Venue, a.Capacity, a.Status, a.CreateTime,
                  a.InterestId, i.Name AS InterestName,
                  SUM(CASE WHEN ap.Status = N'已通过' THEN 1 ELSE 0 END) AS SignupCount
           FROM TeamActivities a
           LEFT JOIN Interests i ON i.InterestId = a.InterestId
           LEFT JOIN TeamActivityApplications ap ON ap.ActivityId = a.ActivityId
           WHERE (? IS NULL OR a.InterestId = ?)
           GROUP BY a.ActivityId, a.UserId, a.Title, a.Description, a.EventDate,
                    a.Venue, a.Capacity, a.Status, a.CreateTime, a.InterestId, i.Name
           ORDER BY CASE WHEN a.EventDate IS NULL THEN 1 ELSE 0 END,
                    a.EventDate ASC, a.CreateTime DESC, a.ActivityId DESC"""
        , (interest_id, interest_id)
    )
    return [TeamActivity.from_row(row) for row in cursor.fetchall()]

def load_activity(cursor, activity_id):
    # 查询单个活动并统计参与人数，不存在返回 None
    cursor.execute(
        """SELECT a.ActivityId, a.UserId, a.Title, a.Description, a.EventDate,
                  a.Venue, a.Capacity, a.Status, a.CreateTime,
                  a.InterestId, i.Name AS InterestName,
                  SUM(CASE WHEN ap.Status = N'已通过' THEN 1 ELSE 0 END) AS SignupCount
           FROM TeamActivities a
           LEFT JOIN Interests i ON i.InterestId = a.InterestId
           LEFT JOIN TeamActivityApplications ap ON ap.ActivityId = a.ActivityId
           WHERE a.ActivityId = ?
           GROUP BY a.ActivityId, a.UserId, a.Title, a.Description, a.EventDate,
                    a.Venue, a.Capacity, a.Status, a.CreateTime, a.InterestId, i.Name""",
        (activity_id,)
    )
    row = cursor.fetchone()
    return TeamActivity.from_row(row) if row else None

def load_owned_activity(cursor, activity_id, user_id):
    # 查询活动并校验归属，返回 (活动对象, 错误响应)
    # 活动不存在返回 404，非创建者返回 403；同时带出当前参与人数
    cursor.execute(
        """SELECT a.ActivityId, a.UserId, a.Title, a.Description, a.EventDate,
                  a.Venue, a.Capacity, a.Status, a.CreateTime,
                  a.InterestId, i.Name AS InterestName
           FROM TeamActivities a
           LEFT JOIN Interests i ON i.InterestId = a.InterestId
           WHERE a.ActivityId = ?""",
        (activity_id,)
    )
    row = cursor.fetchone()
    if not row:
        return None, (jsonify({"code": 404, "msg": "活动不存在"}), 404)
    if row.UserId != user_id:
        return None, (jsonify({"code": 403, "msg": "无权操作该活动"}), 403)

    cursor.execute(
        "SELECT COUNT(ApplicationId) FROM TeamActivityApplications WHERE ActivityId = ? AND Status = ?",
        (activity_id, APPLICATION_STATUS_APPROVED)
    )
    signup_count = int(cursor.fetchone()[0] or 0)

    activity = TeamActivity(
        row.ActivityId, row.UserId, row.Title, row.Description, row.EventDate,
        row.Venue, row.Capacity, row.Status, signup_count, row.CreateTime,
        row.InterestId, row.InterestName
    )
    return activity, None

# ================= 9. 创建组队活动接口 =================
# 请求方式：POST /api/activities
# 请求头：Authorization: Bearer <token>
# 请求体：
#   {
#     "title": "周末剧本杀组队",          // 必填，活动名称
#     "description": "缺两位推理爱好者",  // 可选，活动描述，不超过500字
#     "event_date": "2026-11-22",        // 可选，活动时间 YYYY-MM-DD
#     "venue": "迷之屋体验馆",            // 可选，活动地点
#     "capacity": 4,                      // 必填，人数上限，正整数
#     "interestId": 3                     // 可选，所属兴趣
#   }
# 返回：创建成功的活动ID与创建时间
@team_bp.route('/api/activities', methods=['POST'])
def create_activity():
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify({"code": 401, "msg": "未登录或登录已过期"}), 401

    data = get_json_body()
    error, fields = parse_activity_fields(data)
    if error:
        return jsonify({"code": 400, "msg": error}), 400

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        if fields['interest_id'] is not None:
            cursor.execute("SELECT 1 FROM Interests WHERE InterestId = ?", (fields['interest_id'],))
            if not cursor.fetchone():
                return jsonify({"code": 400, "msg": "兴趣不存在"}), 400
        cursor.execute(
            """INSERT INTO TeamActivities
               (UserId, InterestId, Title, Description, EventDate, Venue, Capacity, Status)
               OUTPUT INSERTED.ActivityId, INSERTED.CreateTime
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (user_id, fields['interest_id'], fields['title'], fields['description'],
             fields['event_date'], fields['venue'], fields['capacity'], ACTIVITY_STATUS_OPEN)
        )
        row = cursor.fetchone()
        unlock_achievements(cursor, user_id, [TEAM_FOUNDER])
        conn.commit()
        return jsonify({
            "code": 200,
            "msg": "创建成功",
            "data": {"id": row.ActivityId, "createTime": str(row.CreateTime)}
        }), 200
    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn:
            conn.close()

# ================= 10. 组队活动列表接口 =================
# 请求方式：GET /api/activities
# 说明：可匿名浏览；可通过 interestId 筛选；不传时返回全部活动。
#      有活动时间的按时间升序，同日创建时间倒序，无时间的排最后。
@team_bp.route('/api/activities', methods=['GET'])
def list_activities():
    raw_interest_id = request.args.get('interestId', '').strip()
    interest_id = None
    if raw_interest_id:
        try:
            interest_id = int(raw_interest_id)
        except ValueError:
            return jsonify({"code": 400, "msg": "兴趣编号必须为正整数"}), 400
        if interest_id <= 0:
            return jsonify({"code": 400, "msg": "兴趣编号必须为正整数"}), 400

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        if interest_id is not None:
            cursor.execute("SELECT 1 FROM Interests WHERE InterestId = ?", (interest_id,))
            if not cursor.fetchone():
                return jsonify({"code": 404, "msg": "兴趣不存在"}), 404
        activities = load_activity_list(cursor, interest_id)
        return jsonify({
            "code": 200,
            "msg": "查询成功",
            "data": [a.to_dict() for a in activities]
        }), 200
    except Exception as e:
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn:
            conn.close()

# ================= 11. 组队活动详情接口 =================
# 请求方式：GET /api/activities/<activity_id>
# 说明：可匿名浏览，返回活动完整信息与当前参与人数；登录时额外返回 myApplicationStatus
@team_bp.route('/api/activities/<int:activity_id>', methods=['GET'])
def get_activity_detail(activity_id):
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        activity = load_activity(cursor, activity_id)
        if activity is None:
            return jsonify({"code": 404, "msg": "活动不存在"}), 404
        data = activity.to_dict()
        viewer_id = get_current_user_id()
        if viewer_id is not None:
            cursor.execute(
                "SELECT Status FROM TeamActivityApplications WHERE ActivityId = ? AND UserId = ?",
                (activity_id, viewer_id)
            )
            application = cursor.fetchone()
            data['myApplicationStatus'] = application.Status if application else None
        return jsonify({"code": 200, "msg": "查询成功", "data": data}), 200
    except Exception as e:
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn:
            conn.close()

# ================= 12. 修改组队活动接口 =================
# 请求方式：PUT /api/activities/<activity_id>
# 请求头：Authorization: Bearer <token>，仅活动创建者可修改
# 请求体：字段同创建接口，支持部分提交，未提交字段沿用原值
#   status 可选，取值 招募中 / 已关闭；已关闭活动拒绝再修改
# 规则：人数上限不得小于当前参与人数；非创建者返回 403
@team_bp.route('/api/activities/<int:activity_id>', methods=['PUT'])
def update_activity(activity_id):
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify({"code": 401, "msg": "未登录或登录已过期"}), 401

    data = get_json_body()

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        activity, error_response = load_owned_activity(cursor, activity_id, user_id)
        if error_response:
            return error_response

        if activity.status == ACTIVITY_STATUS_CLOSED:
            return jsonify({"code": 409, "msg": "活动已关闭，不能修改"}), 409

        error, fields = parse_activity_fields(data, activity)
        if error:
            return jsonify({"code": 400, "msg": error}), 400

        if fields['interest_id'] is not None:
            cursor.execute("SELECT 1 FROM Interests WHERE InterestId = ?", (fields['interest_id'],))
            if not cursor.fetchone():
                return jsonify({"code": 400, "msg": "兴趣不存在"}), 400

        # 人数上限下调时不得低于已通过申请人数，避免出现超员
        if fields['capacity'] < activity.signup_count:
            return jsonify({
                "code": 400,
                "msg": f"人数上限不能小于当前报名人数（{activity.signup_count}）"
            }), 400

        if 'status' in data:
            new_status = str(data.get('status') or '').strip()
            if new_status not in ACTIVITY_STATUSES:
                return jsonify({"code": 400, "msg": "活动状态只能为：招募中、已关闭"}), 400
        else:
            new_status = activity.status

        cursor.execute(
            """UPDATE TeamActivities
               SET InterestId = ?, Title = ?, Description = ?, EventDate = ?, Venue = ?,
                   Capacity = ?, Status = ?
               WHERE ActivityId = ?""",
            (fields['interest_id'], fields['title'], fields['description'], fields['event_date'],
             fields['venue'], fields['capacity'], new_status, activity_id)
        )
        conn.commit()
        return jsonify({
            "code": 200,
            "msg": "修改成功",
            "data": {"id": activity_id, "status": new_status}
        }), 200
    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn:
            conn.close()

# ================= 13. 删除组队活动接口 =================
# 请求方式：DELETE /api/activities/<activity_id>
# 请求头：Authorization: Bearer <token>，仅活动创建者可删除
# 删除前先清理该活动的报名记录，两步在同一事务内完成
@team_bp.route('/api/activities/<int:activity_id>', methods=['DELETE'])
def delete_activity(activity_id):
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify({"code": 401, "msg": "未登录或登录已过期"}), 401

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        activity, error_response = load_owned_activity(cursor, activity_id, user_id)
        if error_response:
            return error_response

        cursor.execute("DELETE FROM TeamActivityApplications WHERE ActivityId = ?", (activity_id,))
        cursor.execute("DELETE FROM TeamActivities WHERE ActivityId = ?", (activity_id,))
        conn.commit()
        return jsonify({"code": 200, "msg": "删除成功"}), 200
    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn:
            conn.close()

# ================= 14. 申请加入组队接口 =================
# 请求方式：POST /api/activities/<activity_id>/applications
# 请求头：Authorization: Bearer <token>
# 规则：不能申请自己发布的活动；活动须为“招募中”；已通过人数达到上限时拒绝新申请；
#      同一用户待处理或已通过时不能重复申请，已拒绝可重新申请
@team_bp.route('/api/activities/<int:activity_id>/applications', methods=['POST'])
def apply_activity(activity_id):
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify({"code": 401, "msg": "未登录或登录已过期"}), 401

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        activity = load_activity(cursor, activity_id)
        if activity is None:
            return jsonify({"code": 404, "msg": "活动不存在"}), 404
        if activity.user_id == user_id:
            return jsonify({"code": 400, "msg": "不能申请自己发布的活动"}), 400
        if activity.status != ACTIVITY_STATUS_OPEN:
            return jsonify({"code": 409, "msg": "活动已关闭，不能申请"}), 409

        cursor.execute(
            "SELECT ApplicationId, Status FROM TeamActivityApplications WHERE ActivityId = ? AND UserId = ?",
            (activity_id, user_id)
        )
        application = cursor.fetchone()
        if application:
            if application.Status == APPLICATION_STATUS_PENDING:
                return jsonify({"code": 409, "msg": "已提交过申请，请等待发布者处理"}), 409
            if application.Status == APPLICATION_STATUS_APPROVED:
                return jsonify({"code": 409, "msg": "你已加入该活动"}), 409

        if count_approved_applications(cursor, activity_id) >= activity.capacity:
            return jsonify({"code": 400, "msg": "活动人数已满"}), 400

        if application:
            # 已拒绝的申请重新提交，复用原记录以符合 (ActivityId, UserId) 唯一约束
            application_id = application.ApplicationId
            cursor.execute(
                "UPDATE TeamActivityApplications SET Status = ?, CreateTime = GETDATE() WHERE ApplicationId = ?",
                (APPLICATION_STATUS_PENDING, application_id)
            )
            message = "重新申请成功"
        else:
            cursor.execute(
                """INSERT INTO TeamActivityApplications (ActivityId, UserId, Status)
                   OUTPUT INSERTED.ApplicationId
                   VALUES (?, ?, ?)""",
                (activity_id, user_id, APPLICATION_STATUS_PENDING)
            )
            application_id = cursor.fetchone()[0]
            message = "申请成功"

        conn.commit()
        return jsonify({
            "code": 200,
            "msg": message,
            "data": {"id": application_id, "status": APPLICATION_STATUS_PENDING}
        }), 200
    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn:
            conn.close()

# ================= 15. 撤回申请 / 退出组队接口 =================
# 请求方式：DELETE /api/activities/<activity_id>/applications
# 请求头：Authorization: Bearer <token>
# 说明：撤回自己的申请或退出已加入的活动；退出后释放名额
@team_bp.route('/api/activities/<int:activity_id>/applications', methods=['DELETE'])
def withdraw_application(activity_id):
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify({"code": 401, "msg": "未登录或登录已过期"}), 401

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        activity = load_activity(cursor, activity_id)
        if activity is None:
            return jsonify({"code": 404, "msg": "活动不存在"}), 404

        cursor.execute(
            "SELECT ApplicationId, Status FROM TeamActivityApplications WHERE ActivityId = ? AND UserId = ?",
            (activity_id, user_id)
        )
        application = cursor.fetchone()
        if not application:
            return jsonify({"code": 404, "msg": "还没有申请记录"}), 404

        cursor.execute(
            "DELETE FROM TeamActivityApplications WHERE ApplicationId = ?",
            (application.ApplicationId,)
        )
        if application.Status == APPLICATION_STATUS_APPROVED:
            cursor.execute(
                """DELETE FROM dbo.ConversationGroupMembers
                   WHERE UserId = ? AND GroupId IN
                     (SELECT GroupId FROM dbo.ConversationGroups WHERE ActivityId = ?)""",
                (user_id, activity_id)
            )
        conn.commit()
        message = "已退出活动" if application.Status == APPLICATION_STATUS_APPROVED else "已撤回申请"
        return jsonify({"code": 200, "msg": message}), 200
    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn:
            conn.close()

# ================= 16. 查看活动申请列表接口 =================
# 请求方式：GET /api/activities/<activity_id>/applications
# 请求头：Authorization: Bearer <token>，仅活动创建者可查看
@team_bp.route('/api/activities/<int:activity_id>/applications', methods=['GET'])
def list_applications(activity_id):
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify({"code": 401, "msg": "未登录或登录已过期"}), 401

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        activity, error_response = load_owned_activity(cursor, activity_id, user_id)
        if error_response:
            return error_response

        cursor.execute(
            """SELECT ap.ApplicationId, ap.UserId,
                      COALESCE(NULLIF(u.Nickname, ''), u.Username) AS ApplicantName,
                      ap.Status, ap.CreateTime
               FROM TeamActivityApplications ap
               LEFT JOIN Users u ON u.UserId = ap.UserId
               WHERE ap.ActivityId = ?
               ORDER BY CASE WHEN ap.Status = N'待处理' THEN 0 ELSE 1 END,
                        ap.CreateTime DESC, ap.ApplicationId DESC""",
            (activity_id,)
        )
        data = [{
            "id": row.ApplicationId,
            "userId": row.UserId,
            "applicantName": row.ApplicantName or "",
            "status": row.Status,
            "createTime": str(row.CreateTime) if row.CreateTime else None
        } for row in cursor.fetchall()]
        return jsonify({"code": 200, "msg": "查询成功", "data": data}), 200
    except Exception as e:
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn:
            conn.close()

# ================= 17. 审批组队申请接口 =================
# 请求方式：PUT /api/activities/<activity_id>/applications/<application_id>
# 请求头：Authorization: Bearer <token>，仅活动创建者可操作
# 请求体：{ "status": "已通过" | "已拒绝" }；仅待处理申请可审批；通过时不得超出人数上限
@team_bp.route('/api/activities/<int:activity_id>/applications/<int:application_id>', methods=['PUT'])
def review_application(activity_id, application_id):
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify({"code": 401, "msg": "未登录或登录已过期"}), 401

    data = get_json_body()
    new_status = str(data.get('status') or '').strip()
    if new_status not in (APPLICATION_STATUS_APPROVED, APPLICATION_STATUS_REJECTED):
        return jsonify({"code": 400, "msg": "申请状态只能为：已通过、已拒绝"}), 400

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        activity, error_response = load_owned_activity(cursor, activity_id, user_id)
        if error_response:
            return error_response

        cursor.execute(
            "SELECT UserId, Status FROM TeamActivityApplications WHERE ApplicationId = ? AND ActivityId = ?",
            (application_id, activity_id)
        )
        application = cursor.fetchone()
        if not application:
            return jsonify({"code": 404, "msg": "申请不存在"}), 404
        if application.Status != APPLICATION_STATUS_PENDING:
            return jsonify({"code": 409, "msg": "该申请已处理，不能重复审批"}), 409

        if new_status == APPLICATION_STATUS_APPROVED:
            if count_approved_applications(cursor, activity_id) >= activity.capacity:
                return jsonify({"code": 400, "msg": "活动人数已满，不能通过更多申请"}), 400

        cursor.execute(
            "UPDATE TeamActivityApplications SET Status = ? WHERE ApplicationId = ?",
            (new_status, application_id)
        )
        group_id = None
        if new_status == APPLICATION_STATUS_APPROVED:
            unlock_achievements(cursor, application.UserId, [TEAM_JOINER])
            group_id = ensure_activity_group(cursor, activity_id, activity.UserId, activity.Title)
        conn.commit()
        return jsonify({
            "code": 200,
            "msg": "审批成功",
            "data": {"id": application_id, "status": new_status, "groupId": group_id}
        }), 200
    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn:
            conn.close()
