# -*- coding: utf-8 -*-
# 票根管理接口（E：后端开发2 票根管理）
# 采用 Blueprint 独立成模块，避免与其他成员在 app.py 中的接口相互冲突
#
# 接入方式：app.py 底部已通过 app.register_blueprint(ticket_bp) 注册
#
# 对接说明：
#   - 鉴权：请求头携带 Authorization: Bearer <token>，token 来自登录接口
#   - 返回格式：{ "code": 200, "msg": "...", "data": {...} }，与现有接口一致
#   - 字段口径：返回字段名与前端页面一致（id、title、type、rating、content、eventDate、venue、createTime、interests）
#   - 入参兼容：正文可用 content 或 memo，日期可用 event_date 或 eventDate
#   - 权限：票根仅创建者可查看、修改、删除，其他用户访问返回 403
#   - 表依赖：Users(UserId)、Interests(InterestId)、Tickets、TicketInterests
#   - 关联表 TicketInterests 的写入与清理在本模块内完成，表结构变更需同步修改本模块

import os

from flask import Blueprint, request, jsonify, current_app
from itsdangerous import URLSafeTimedSerializer
from datetime import datetime
import pyodbc

from ticket_model import Ticket
from achievement_service import FIRST_TICKET, TICKET_MASTER, unlock_achievements

ticket_bp = Blueprint('ticket', __name__)

# 票根类型允许取值，与前端编辑页下拉选项一致
TICKET_TYPES = ("电影", "书籍", "剧本杀", "密室", "旅游")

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

def get_db_connection():
    return pyodbc.connect(DB_CONFIG)

def get_current_user_id():
    # 从请求头 Authorization 解析当前用户ID，token 有效期 24 小时，与登录接口一致
    # 解析失败返回 None，由调用方返回 401
    auth = request.headers.get('Authorization', '')
    if not auth.startswith('Bearer '):
        return None
    token = auth[7:]
    serializer = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
    try:
        data = serializer.loads(token, max_age=86400)
        return data.get('user_id')
    except Exception:
        return None

def get_json_body():
    # 获取请求体 JSON，非对象类型统一返回空字典，避免后续取值报错
    body = request.get_json(silent=True)
    return body if isinstance(body, dict) else {}

def parse_interest_name(data):
    name = str(data.get('name') or '').strip()
    if not name:
        return "兴趣名称不能为空", None
    if len(name) > 100:
        return "兴趣名称不能超过100个字符", None
    return "", name

def interest_error(status, message):
    return jsonify({"code": status, "msg": message}), status

def column_exists(cursor, table_name, column_name):
    # 兼容尚未执行 Beta 迁移的旧库：表或列不存在时跳过对应一致性检查
    cursor.execute(
        "SELECT 1 FROM INFORMATION_SCHEMA.COLUMNS "
        "WHERE TABLE_NAME = ? AND COLUMN_NAME = ?",
        (table_name, column_name)
    )
    return cursor.fetchone() is not None


def ticket_folder_columns(cursor):
    return (
        column_exists(cursor, 'Tickets', 'FolderName'),
        column_exists(cursor, 'Tickets', 'IsPublic'),
    )


def ticket_style_columns(cursor):
    return (
        column_exists(cursor, 'Tickets', 'Template'),
        column_exists(cursor, 'Tickets', 'BgImage'),
        column_exists(cursor, 'Tickets', 'FontFamily'),
        column_exists(cursor, 'Tickets', 'TitleColor'),
        column_exists(cursor, 'Tickets', 'BodyColor'),
        column_exists(cursor, 'Tickets', 'TextAlign'),
    )


def ticket_like_columns(cursor):
    return (
        column_exists(cursor, 'Tickets', 'TicketId') and table_exists(cursor, 'TicketLikes'),
        table_exists(cursor, 'TicketFolderLikes'),
        table_exists(cursor, 'TicketFolders'),
    )


def table_exists(cursor, table_name):
    cursor.execute("SELECT 1 FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = ?", (table_name,))
    return cursor.fetchone() is not None


def ticket_select_sql(cursor, where_clause, viewer_id=0, alias='Tickets'):
    has_folder, has_public = ticket_folder_columns(cursor)
    has_template, has_bg, has_font, has_title_color, has_body_color, has_align = ticket_style_columns(cursor)
    has_style = column_exists(cursor, 'Tickets', 'StyleJson')
    has_likes, _, _ = ticket_like_columns(cursor)
    prefix = f"{alias}." if alias else ""
    folder_expr = f"{prefix}FolderName" if has_folder else "N'默认票夹'"
    public_expr = f"CAST({prefix}IsPublic AS INT)" if has_public else "0"
    template_expr = f"{prefix}Template" if has_template else "N'classic'"
    bg_expr = f"{prefix}BgImage" if has_bg else "N''"
    font_expr = f"{prefix}FontFamily" if has_font else "N'default'"
    title_color_expr = f"{prefix}TitleColor" if has_title_color else "N'#303133'"
    body_color_expr = f"{prefix}BodyColor" if has_body_color else "N'#606266'"
    align_expr = f"{prefix}TextAlign" if has_align else "N'left'"
    style_expr = f"{prefix}StyleJson" if has_style else "N''"
    like_count_expr = f"(SELECT COUNT(*) FROM TicketLikes tl WHERE tl.TicketId={prefix}TicketId)" if has_likes else "0"
    liked_expr = f"CASE WHEN EXISTS (SELECT 1 FROM TicketLikes tl2 WHERE tl2.TicketId={prefix}TicketId AND tl2.UserId=?) THEN 1 ELSE 0 END" if has_likes else "0"
    return (
        f"SELECT {prefix}TicketId AS TicketId, {prefix}UserId AS UserId, {prefix}Title AS Title, {prefix}Type AS Type, "
        f"{prefix}Rating AS Rating, {prefix}Memo AS Memo, {prefix}EventDate AS EventDate, {prefix}Venue AS Venue, {prefix}CreateTime AS CreateTime, "
        f"{folder_expr} AS FolderName, {public_expr} AS IsPublic, "
        f"{template_expr} AS Template, {bg_expr} AS BgImage, {font_expr} AS FontFamily, "
        f"{title_color_expr} AS TitleColor, {body_color_expr} AS BodyColor, {align_expr} AS TextAlign, "
        f"{style_expr} AS StyleJson, "
        f"{like_count_expr} AS LikeCount, {liked_expr} AS Liked, "
        f"COALESCE(NULLIF(u.Nickname,''), u.Username, N'用户') AS AuthorName "
        f"FROM Tickets {alias if alias else ''} "
        f"LEFT JOIN Users u ON u.UserId = {prefix}UserId "
        f"WHERE {where_clause}"
    ), (viewer_id,)

@ticket_bp.route('/api/interests', methods=['POST'])
def create_interest():
    user_id = get_current_user_id()
    if user_id is None:
        return interest_error(401, "未登录或登录已过期")
    error, name = parse_interest_name(get_json_body())
    if error:
        return interest_error(400, error)
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT InterestId FROM Interests WHERE Name = ?", (name,))
        if cursor.fetchone():
            return interest_error(409, "兴趣名称已存在")
        cursor.execute(
            """INSERT INTO Interests (Name, IsCustom, CreatedBy, CreatedAt)
               OUTPUT INSERTED.InterestId, INSERTED.CreatedAt
               VALUES (?, 1, ?, SYSDATETIME())""",
            (name, user_id)
        )
        row = cursor.fetchone()
        conn.commit()
        return jsonify({"code": 200, "msg": "创建成功", "data": {
            "id": row.InterestId, "name": name, "is_custom": True,
            "created_by": user_id,
            "created_at": row.CreatedAt.isoformat() if row.CreatedAt else None
        }}), 200
    except Exception as e:
        if conn:
            conn.rollback()
        return interest_error(500, str(e))
    finally:
        if conn:
            conn.close()

@ticket_bp.route('/api/interests/<int:interest_id>', methods=['PUT'])
def update_interest(interest_id):
    user_id = get_current_user_id()
    if user_id is None:
        return interest_error(401, "未登录或登录已过期")
    error, name = parse_interest_name(get_json_body())
    if error:
        return interest_error(400, error)
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT IsCustom, CreatedBy FROM Interests WHERE InterestId = ?",
            (interest_id,)
        )
        row = cursor.fetchone()
        if not row:
            return interest_error(404, "兴趣不存在")
        if not row.IsCustom:
            return interest_error(403, "预设兴趣不可修改")
        if row.CreatedBy != user_id:
            return interest_error(403, "只有创建者可以修改该兴趣")
        cursor.execute(
            "SELECT InterestId FROM Interests WHERE Name = ? AND InterestId <> ?",
            (name, interest_id)
        )
        if cursor.fetchone():
            return interest_error(409, "兴趣名称已存在")
        cursor.execute("UPDATE Interests SET Name = ? WHERE InterestId = ?", (name, interest_id))
        conn.commit()
        return jsonify({"code": 200, "msg": "修改成功"}), 200
    except Exception as e:
        if conn:
            conn.rollback()
        return interest_error(500, str(e))
    finally:
        if conn:
            conn.close()

@ticket_bp.route('/api/interests/<int:interest_id>', methods=['DELETE'])
def delete_interest(interest_id):
    user_id = get_current_user_id()
    if user_id is None:
        return interest_error(401, "未登录或登录已过期")
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT IsCustom, CreatedBy FROM Interests WHERE InterestId = ?",
            (interest_id,)
        )
        row = cursor.fetchone()
        if not row:
            return interest_error(404, "兴趣不存在")
        if not row.IsCustom:
            return interest_error(403, "预设兴趣不可删除")
        if row.CreatedBy != user_id:
            return interest_error(403, "只有创建者可以删除该兴趣")
        cursor.execute("SELECT TOP 1 1 FROM TicketInterests WHERE InterestId = ?", (interest_id,))
        if cursor.fetchone():
            return interest_error(409, "该兴趣已被票根引用，不能删除")
        # 体验分享与社区动态也引用兴趣；外键会阻止删除，这里提前返回 409，避免数据库异常变成 500
        if column_exists(cursor, 'Shares', 'InterestId'):
            cursor.execute("SELECT TOP 1 1 FROM Shares WHERE InterestId = ?", (interest_id,))
            if cursor.fetchone():
                return interest_error(409, "该兴趣已被体验分享引用，不能删除")
        if column_exists(cursor, 'CommunityPosts', 'InterestId'):
            cursor.execute("SELECT TOP 1 1 FROM CommunityPosts WHERE InterestId = ?", (interest_id,))
            if cursor.fetchone():
                return interest_error(409, "该兴趣已被社区动态引用，不能删除")
        cursor.execute("DELETE FROM Interests WHERE InterestId = ?", (interest_id,))
        conn.commit()
        return jsonify({"code": 200, "msg": "删除成功"}), 200
    except Exception as e:
        if conn:
            conn.rollback()
        return interest_error(500, str(e))
    finally:
        if conn:
            conn.close()


def parse_ticket_fields(data, existing=None):
    # 校验票根字段，返回 (错误提示, 规范化字段字典)
    # existing 不为空时，请求未提交的字段沿用原票根的值，用于修改接口
    # 规则：title 必填且不超过100字符；type 仅限 TICKET_TYPES；
    #       rating 为1-5整数；content 不超过500字符；
    #       event_date 格式 YYYY-MM-DD；venue 不超过100字符
    if 'title' in data:
        title = str(data.get('title') or '').strip()
    else:
        title = existing.title if existing else ''
    if not title:
        return "票根标题不能为空", None
    if len(title) > 100:
        return "票根标题不能超过100个字符", None

    if 'type' in data:
        ticket_type = str(data.get('type') or '').strip() or None
        if ticket_type and ticket_type not in TICKET_TYPES:
            return "票根类型只能为：电影、书籍、剧本杀、密室、旅游", None
    else:
        ticket_type = existing.ticket_type if existing else None

    if 'rating' in data:
        raw_rating = data.get('rating')
        rating = None
        if raw_rating not in (None, ''):
            if isinstance(raw_rating, bool) or (isinstance(raw_rating, float) and not raw_rating.is_integer()):
                return "评分必须为1-5的整数", None
            try:
                rating = int(raw_rating)
            except (TypeError, ValueError):
                return "评分必须为1-5的整数", None
            if rating < 1 or rating > 5:
                return "评分必须为1-5的整数", None
    else:
        rating = existing.rating if existing else None

    if 'content' in data:
        content = str(data.get('content') or '').strip()
    elif 'memo' in data:
        content = str(data.get('memo') or '').strip()
    else:
        content = existing.content if existing else ''
    if content and len(content) > 500:
        return "体验笔记不能超过500个字符", None
    content = content or None

    if 'event_date' in data or 'eventDate' in data:
        raw_value = data.get('event_date') if 'event_date' in data else data.get('eventDate')
        raw_date = str(raw_value or '').strip()
        event_date = None
        if raw_date:
            try:
                event_date = datetime.strptime(raw_date, '%Y-%m-%d').date()
            except ValueError:
                return "日期格式应为 YYYY-MM-DD", None
    else:
        event_date = existing.event_date if existing else None

    if 'venue' in data:
        venue = str(data.get('venue') or '').strip() or None
    else:
        venue = existing.venue if existing else None
    if venue and len(venue) > 100:
        return "活动地点不能超过100个字符", None

    if 'folderName' in data or 'folder_name' in data or 'folder' in data:
        raw_folder = data.get('folderName', data.get('folder_name', data.get('folder')))
        folder_name = str(raw_folder or '').strip() or '默认票夹'
    else:
        folder_name = existing.folder_name if existing else '默认票夹'
    if len(folder_name) > 100:
        return "票夹名称不能超过100个字符", None

    is_public_provided = ('isPublic' in data or 'is_public' in data)
    if is_public_provided:
        raw_public = data.get('isPublic', data.get('is_public'))
        if isinstance(raw_public, str):
            raw_public = raw_public.strip().lower() in ('1', 'true', 'yes', 'on', '公开')
        is_public = bool(raw_public)
    else:
        # 编辑时保持原值；新建时后续按票夹可见性继承
        is_public = existing.is_public if existing else None

    def pick(name, default=''):
        if name in data:
            return str(data.get(name) or '').strip() or default
        return getattr(existing, name, default) if existing else default

    template = pick('template', 'classic')
    if template not in ('classic', 'film', 'stub', 'postcard'):
        template = 'classic'
    bg_image = str(data.get('bgImage', data.get('bg_image', getattr(existing, 'bg_image', '') if existing else '')) or '').strip()
    if bg_image and len(bg_image) > 2_000_000:
        return "票根背景图片过大，请压缩后上传", None
    font_family = pick('fontFamily', 'default')
    title_color = pick('titleColor', '#303133')
    body_color = pick('bodyColor', '#606266')
    text_align = pick('textAlign', 'left')
    if text_align not in ('left', 'center', 'right'):
        text_align = 'left'
    style = data.get('style') if isinstance(data.get('style'), dict) else None
    if style is None and existing and getattr(existing, 'style_json', ''):
        try:
            import json as _json
            style = _json.loads(existing.style_json)
        except Exception:
            style = {}
    style = style or {}

    return "", {
        "title": title,
        "type": ticket_type,
        "rating": rating,
        "content": content,
        "event_date": event_date,
        "venue": venue,
        "folder_name": folder_name,
        "is_public": is_public,
        "is_public_provided": is_public_provided,
        "template": template,
        "bg_image": bg_image,
        "font_family": font_family,
        "title_color": title_color,
        "body_color": body_color,
        "text_align": text_align,
        "style_json": __import__('json').dumps(style, ensure_ascii=False),
    }

def parse_interest_ids(data):
    # 校验 interests 字段，返回去重后的兴趣ID列表
    # 字段缺失返回空列表；类型非法返回 None
    raw = data.get('interests')
    if raw is None:
        return []
    if not isinstance(raw, list):
        return None
    result = []
    for item in raw:
        if isinstance(item, bool) or not isinstance(item, int):
            return None
        if item not in result:
            result.append(item)
    return result

def find_missing_interest_ids(cursor, interest_ids):
    # 查询兴趣表，返回不存在的兴趣ID列表
    if not interest_ids:
        return []
    placeholders = ",".join("?" for _ in interest_ids)
    cursor.execute(
        "SELECT InterestId FROM Interests WHERE InterestId IN (%s)" % placeholders,
        interest_ids
    )
    existing = {row[0] for row in cursor.fetchall()}
    return [i for i in interest_ids if i not in existing]

def load_ticket_interests(cursor, ticket_ids):
    # 批量查询票根关联的兴趣ID，返回 {票根ID: [兴趣ID]}
    result = {tid: [] for tid in ticket_ids}
    if not ticket_ids:
        return result
    placeholders = ",".join("?" for _ in ticket_ids)
    cursor.execute(
        "SELECT TicketId, InterestId FROM TicketInterests WHERE TicketId IN (%s)" % placeholders,
        ticket_ids
    )
    for row in cursor.fetchall():
        result[row.TicketId].append(row.InterestId)
    return result

def load_owned_ticket(cursor, ticket_id, user_id):
    # 查询票根并校验归属，返回 (票根对象, 错误响应)
    # 票根不存在返回 404，非本人所有返回 403
    sql, extra = ticket_select_sql(cursor, "t.TicketId = ?", viewer_id=user_id, alias='t')
    cursor.execute(sql, (*extra, ticket_id))
    row = cursor.fetchone()
    if not row:
        return None, (jsonify({"code": 404, "msg": "票根不存在"}), 404)
    if row.UserId != user_id:
        return None, (jsonify({"code": 403, "msg": "无权操作该票根"}), 403)
    return Ticket.from_row(row), None

# ================= 4. 创建票根接口 =================
# 请求方式：POST /api/tickets
# 请求体：
#   {
#     "title": "电影《奥本海默》",     // 必填，票根名称
#     "type": "电影",                 // 可选，限：电影/书籍/剧本杀/密室/旅游
#     "rating": 5,                    // 可选，1-5 整数
#     "content": "音效震撼，值得二刷",  // 可选，体验笔记，不超过500字
#     "event_date": "2026-09-15",     // 可选，活动日期 YYYY-MM-DD
#     "venue": "万达影城",             // 可选，活动地点
#     "interests": [1, 2]             // 可选，关联兴趣ID数组
#   }
# 返回：创建成功的票根ID与创建时间
@ticket_bp.route('/api/tickets', methods=['POST'])
def create_ticket():
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify({"code": 401, "msg": "未登录或登录已过期"}), 401

    data = get_json_body()
    error, fields = parse_ticket_fields(data)
    if error:
        return jsonify({"code": 400, "msg": error}), 400

    interest_ids = parse_interest_ids(data)
    if interest_ids is None:
        return jsonify({"code": 400, "msg": "兴趣ID必须为整数数组"}), 400

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        missing = find_missing_interest_ids(cursor, interest_ids)
        if missing:
            msg = "存在无效的兴趣ID：" + ",".join(str(i) for i in missing)
            return jsonify({"code": 400, "msg": msg}), 400

        has_folder, has_public = ticket_folder_columns(cursor)
        has_template, has_bg, has_font, has_title_color, has_body_color, has_align = ticket_style_columns(cursor)
        has_style = column_exists(cursor, 'Tickets', 'StyleJson')
        # 票夹可见性由票夹设置决定；新建票根不单独设置票夹公开/私密
        folder_public = False
        if has_folder and has_public:
            _, _, has_folders_table = ticket_like_columns(cursor)
            if has_folders_table:
                cursor.execute("SELECT IsPublic FROM dbo.TicketFolders WHERE UserId=? AND FolderName=?", (user_id, fields['folder_name']))
                fr = cursor.fetchone()
                if fr is not None:
                    folder_public = bool(fr.IsPublic)
                else:
                    cursor.execute("SELECT MAX(CAST(IsPublic AS INT)) FROM Tickets WHERE UserId=? AND ISNULL(FolderName,N'默认票夹')=?", (user_id, fields['folder_name']))
                    rr = cursor.fetchone()
                    folder_public = bool(rr and rr[0])
            else:
                cursor.execute("SELECT MAX(CAST(IsPublic AS INT)) FROM Tickets WHERE UserId=? AND ISNULL(FolderName,N'默认票夹')=?", (user_id, fields['folder_name']))
                rr = cursor.fetchone()
                folder_public = bool(rr and rr[0])
        effective_public = folder_public if not fields.get('is_public_provided') else bool(fields['is_public'])
        # if folder exists and user didn't explicitly choose, inherit folder setting
        if not fields.get('is_public_provided'):
            effective_public = folder_public
        columns = ['UserId', 'Title', 'Type', 'Rating', 'Memo', 'EventDate', 'Venue']
        values = [user_id, fields['title'], fields['type'], fields['rating'],
                  fields['content'], fields['event_date'], fields['venue']]
        placeholders = ['?'] * len(columns)
        if has_folder:
            columns += ['FolderName']; values.append(fields['folder_name']); placeholders.append('?')
        if has_public:
            columns += ['IsPublic']; values.append(1 if effective_public else 0); placeholders.append('?')
        for col, has, val in [('Template', has_template, fields['template']), ('BgImage', has_bg, fields['bg_image']), ('FontFamily', has_font, fields['font_family']), ('TitleColor', has_title_color, fields['title_color']), ('BodyColor', has_body_color, fields['body_color']), ('TextAlign', has_align, fields['text_align']), ('StyleJson', has_style, fields['style_json'])]:
            if has:
                columns += [col]; values.append(val); placeholders.append('?')
        cursor.execute(
            f"INSERT INTO Tickets ({', '.join(columns)}) "
            f"OUTPUT INSERTED.TicketId, INSERTED.CreateTime VALUES ({', '.join(placeholders)})",
            values
        )
        row = cursor.fetchone()

        for interest_id in interest_ids:
            cursor.execute(
                "INSERT INTO TicketInterests (TicketId, InterestId) VALUES (?, ?)",
                (row.TicketId, interest_id)
            )

        unlock_achievements(cursor, user_id, [FIRST_TICKET, TICKET_MASTER])
        conn.commit()
        return jsonify({
            "code": 200,
            "msg": "创建成功",
            "data": {"id": row.TicketId, "createTime": str(row.CreateTime)}
        }), 200
    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn:
            conn.close()

# ================= 5. 查询个人票根列表接口 =================
# 请求方式：GET /api/tickets
# 请求头：Authorization: Bearer <token>
# 返回当前用户创建的全部票根，按创建时间倒序，附带关联兴趣ID
@ticket_bp.route('/api/tickets', methods=['GET'])
def list_tickets():
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify({"code": 401, "msg": "未登录或登录已过期"}), 401

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        sql, extra = ticket_select_sql(cursor, "t.UserId = ?", viewer_id=user_id, alias='t')
        cursor.execute(sql + " ORDER BY t.CreateTime DESC, t.TicketId DESC", (*extra, user_id))
        tickets = [Ticket.from_row(row) for row in cursor.fetchall()]
        interest_map = load_ticket_interests(cursor, [t.ticket_id for t in tickets])

        data = []
        for ticket in tickets:
            item = ticket.to_dict()
            item['interests'] = interest_map.get(ticket.ticket_id, [])
            data.append(item)

        return jsonify({"code": 200, "msg": "查询成功", "data": data}), 200
    except Exception as e:
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn:
            conn.close()

# ================= 6. 查询票根详情接口 =================
# 请求方式：GET /api/tickets/<ticket_id>
# 返回票根完整信息与关联兴趣ID，仅创建者可查看
@ticket_bp.route('/api/tickets/<int:ticket_id>', methods=['GET'])
def get_ticket_detail(ticket_id):
    user_id = get_current_user_id() or 0

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        sql, extra = ticket_select_sql(cursor, "t.TicketId = ?", viewer_id=user_id, alias='t')
        cursor.execute(sql, (*extra, ticket_id))
        row = cursor.fetchone()
        if not row:
            return jsonify({"code": 404, "msg": "票根不存在"}), 404
        ticket = Ticket.from_row(row)
        if ticket.user_id != user_id and not ticket.is_public:
            return jsonify({"code": 403, "msg": "无权查看该票根"}), 403

        interest_map = load_ticket_interests(cursor, [ticket.ticket_id])
        item = ticket.to_dict()
        item['interests'] = interest_map.get(ticket.ticket_id, [])
        return jsonify({"code": 200, "msg": "查询成功", "data": item}), 200
    except Exception as e:
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn:
            conn.close()

# ================= 7. 修改票根接口 =================
# 请求方式：PUT /api/tickets/<ticket_id>
# 请求体与创建接口一致；未提交的字段沿用原票根的值
# interests 传入时整体替换原有兴趣关联，不传则保持不变
@ticket_bp.route('/api/tickets/<int:ticket_id>', methods=['PUT'])
def update_ticket(ticket_id):
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify({"code": 401, "msg": "未登录或登录已过期"}), 401

    data = get_json_body()

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        ticket, error_response = load_owned_ticket(cursor, ticket_id, user_id)
        if error_response:
            return error_response

        # 先取出原票根，未提交字段按原值回填，避免误清空
        error, fields = parse_ticket_fields(data, ticket)
        if error:
            return jsonify({"code": 400, "msg": error}), 400

        # 仅在请求包含 interests 字段时校验并替换关联
        if 'interests' in data:
            interest_ids = parse_interest_ids(data)
            if interest_ids is None:
                return jsonify({"code": 400, "msg": "兴趣ID必须为整数数组"}), 400
            missing = find_missing_interest_ids(cursor, interest_ids)
            if missing:
                msg = "存在无效的兴趣ID：" + ",".join(str(i) for i in missing)
                return jsonify({"code": 400, "msg": msg}), 400
        has_folder, has_public = ticket_folder_columns(cursor)
        has_template, has_bg, has_font, has_title_color, has_body_color, has_align = ticket_style_columns(cursor)
        has_style = column_exists(cursor, 'Tickets', 'StyleJson')
        assignments = ['Title = ?', 'Type = ?', 'Rating = ?', 'Memo = ?', 'EventDate = ?', 'Venue = ?']
        values = [fields['title'], fields['type'], fields['rating'], fields['content'],
                  fields['event_date'], fields['venue']]
        if has_folder:
            assignments.append('FolderName = ?'); values.append(fields['folder_name'])
        if has_public:
            # 票夹可见性以票夹设置为准；仅在明确传入时更新
            if fields.get('is_public_provided'):
                assignments.append('IsPublic = ?'); values.append(1 if fields['is_public'] else 0)
            else:
                # 同步为当前票夹可见性（避免旧数据不一致）
                _, _, has_folders_table = ticket_like_columns(cursor)
                folder_public = ticket.is_public
                if has_folder:
                    if has_folders_table:
                        cursor.execute("SELECT IsPublic FROM dbo.TicketFolders WHERE UserId=? AND FolderName=?", (user_id, fields['folder_name']))
                        fr = cursor.fetchone()
                        if fr is not None:
                            folder_public = bool(fr.IsPublic)
                        else:
                            cursor.execute("SELECT MAX(CAST(IsPublic AS INT)) FROM Tickets WHERE UserId=? AND ISNULL(FolderName,N'默认票夹')=?", (user_id, fields['folder_name']))
                            rr = cursor.fetchone()
                            if rr and rr[0] is not None:
                                folder_public = bool(rr[0])
                assignments.append('IsPublic = ?'); values.append(1 if folder_public else 0)
        for col, has, val in [('Template', has_template, fields['template']), ('BgImage', has_bg, fields['bg_image']), ('FontFamily', has_font, fields['font_family']), ('TitleColor', has_title_color, fields['title_color']), ('BodyColor', has_body_color, fields['body_color']), ('TextAlign', has_align, fields['text_align']), ('StyleJson', has_style, fields['style_json'])]:
            if has:
                assignments.append(f'{col} = ?'); values.append(val)
        values.append(ticket_id)
        cursor.execute(
            f"UPDATE Tickets SET {', '.join(assignments)} WHERE TicketId = ?",
            values
        )



        if 'interests' in data:
            cursor.execute("DELETE FROM TicketInterests WHERE TicketId = ?", (ticket_id,))
            for interest_id in interest_ids:
                cursor.execute(
                    "INSERT INTO TicketInterests (TicketId, InterestId) VALUES (?, ?)",
                    (ticket_id, interest_id)
                )

        conn.commit()
        return jsonify({"code": 200, "msg": "修改成功"}), 200
    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn:
            conn.close()

# ================= 8. 删除票根接口 =================
# 请求方式：DELETE /api/tickets/<ticket_id>
# 删除前先清理该票根的兴趣关联记录，两步在同一事务内完成
@ticket_bp.route('/api/tickets/<int:ticket_id>', methods=['DELETE'])
def delete_ticket(ticket_id):
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify({"code": 401, "msg": "未登录或登录已过期"}), 401

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        ticket, error_response = load_owned_ticket(cursor, ticket_id, user_id)
        if error_response:
            return error_response

        cursor.execute("DELETE FROM TicketInterests WHERE TicketId = ?", (ticket_id,))
        cursor.execute("DELETE FROM Tickets WHERE TicketId = ?", (ticket_id,))
        conn.commit()
        return jsonify({"code": 200, "msg": "删除成功"}), 200
    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn:
            conn.close()


# ================= 9. 票夹分组与公开/私密设置 =================

def normalize_folder_name(value):
    name = str(value or '').strip()
    if not name:
        return "票夹名称不能为空", None
    if len(name) > 100:
        return "票夹名称不能超过100个字符", None
    return "", name


@ticket_bp.route('/api/ticket-folders', methods=['POST'])
def create_ticket_folder():
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify({"code": 401, "msg": "未登录或登录已过期"}), 401
    data = get_json_body()
    error, folder_name = normalize_folder_name(data.get('folderName') or data.get('name'))
    if error:
        return jsonify({"code": 400, "msg": error}), 400
    raw_public = data.get('isPublic', False)
    if isinstance(raw_public, str):
        raw_public = raw_public.strip().lower() in ('1', 'true', 'yes', 'on', '公开')
    is_public = bool(raw_public)
    interest_id = data.get('interestId')
    if interest_id in ('', None):
        interest_id = None
    else:
        try:
            interest_id = int(interest_id)
        except Exception:
            return jsonify({"code": 400, "msg": "兴趣ID无效"}), 400
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        _, _, has_folders_table = ticket_like_columns(cursor)
        if not has_folders_table:
            return jsonify({"code": 400, "msg": "票夹功能尚未迁移"}), 400
        cursor.execute("SELECT 1 FROM dbo.TicketFolders WHERE UserId=? AND FolderName=?", (user_id, folder_name))
        if not cursor.fetchone():
            if interest_id is not None:
                cursor.execute("SELECT 1 FROM dbo.Interests WHERE InterestId=?", (interest_id,))
                if not cursor.fetchone():
                    return jsonify({"code": 400, "msg": "存在无效的兴趣ID：" + str(interest_id)}), 400
            has_interest = column_exists(cursor, 'TicketFolders', 'InterestId')
            if has_interest:
                cursor.execute(
                    "INSERT INTO dbo.TicketFolders (UserId, FolderName, IsPublic, InterestId) VALUES (?, ?, ?, ?)",
                    (user_id, folder_name, 1 if is_public else 0, interest_id)
                )
            else:
                cursor.execute(
                    "INSERT INTO dbo.TicketFolders (UserId, FolderName, IsPublic) VALUES (?, ?, ?)",
                    (user_id, folder_name, 1 if is_public else 0)
                )
        conn.commit()
        return jsonify({"code": 200, "msg": "创建成功", "data": {"name": folder_name, "isPublic": is_public, "ticketCount": 0, "interestId": interest_id}}), 200
    except Exception as e:
        if conn: conn.rollback()
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn: conn.close()


@ticket_bp.route('/api/ticket-folders', methods=['DELETE'])
def delete_ticket_folder():
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify({"code": 401, "msg": "未登录或登录已过期"}), 401
    data = get_json_body()
    error, folder_name = normalize_folder_name(data.get('folderName') or data.get('name'))
    if error:
        return jsonify({"code": 400, "msg": error}), 400
    if folder_name == '默认票夹':
        return jsonify({"code": 400, "msg": "默认票夹不能删除"}), 400
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        has_folder, _ = ticket_folder_columns(cursor)
        _, has_folder_likes, has_folders_table = ticket_like_columns(cursor)
        # 将该票夹下的票根迁移到默认票夹
        if has_folder:
            cursor.execute(
                "UPDATE Tickets SET FolderName=N'默认票夹' WHERE UserId=? AND FolderName=?",
                (user_id, folder_name)
            )
        if has_folders_table:
            cursor.execute("DELETE FROM dbo.TicketFolders WHERE UserId=? AND FolderName=?", (user_id, folder_name))
        if has_folder_likes:
            cursor.execute("DELETE FROM dbo.TicketFolderLikes WHERE OwnerUserId=? AND FolderName=?", (user_id, folder_name))
        conn.commit()
        return jsonify({"code": 200, "msg": "删除成功"}), 200
    except Exception as e:
        if conn: conn.rollback()
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn: conn.close()


@ticket_bp.route('/api/ticket-folders', methods=['GET'])
def list_ticket_folders():
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify({"code": 401, "msg": "未登录或登录已过期"}), 401
    target_id = request.args.get('userId', type=int) or user_id
    viewer_id = user_id
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        has_folder, has_public = ticket_folder_columns(cursor)
        _, has_folder_likes, has_folders_table = ticket_like_columns(cursor)
        names = {}
        if has_folders_table:
            cursor.execute("SELECT FolderName, IsPublic FROM dbo.TicketFolders WHERE UserId=?", (target_id,))
            for r in cursor.fetchall():
                names[r.FolderName] = {"name": r.FolderName, "isPublic": bool(r.IsPublic), "ticketCount": 0, "likeCount": 0, "liked": False, "ownerId": target_id}
        if has_folder:
            folder_expr = "FolderName"
            public_expr = "IsPublic" if has_public else "CAST(0 AS BIT)"
            cursor.execute(
                "SELECT ISNULL(" + folder_expr + ", N'默认票夹') AS FolderName, MAX(CAST(" + public_expr + " AS INT)) AS IsPublic, COUNT(*) AS TicketCount FROM Tickets WHERE UserId = ? GROUP BY ISNULL(" + folder_expr + ", N'默认票夹')",
                (target_id,)
            )
            for row in cursor.fetchall():
                item = names.get(row.FolderName, {"name": row.FolderName, "isPublic": False, "ticketCount": 0, "likeCount": 0, "liked": False, "ownerId": target_id})
                item["isPublic"] = bool(row.IsPublic)
                item["ticketCount"] = int(row.TicketCount)
                names[row.FolderName] = item
        data = list(names.values())
        if target_id != viewer_id:
            data = [d for d in data if d.get('isPublic')]
        if has_folders_table:
            cursor.execute("SELECT FolderName, InterestId FROM dbo.TicketFolders WHERE UserId=?", (target_id,))
            for r in cursor.fetchall():
                for d in data:
                    if d['name'] == r.FolderName:
                        d['interestId'] = r.InterestId
        if has_folder_likes:
            for d in data:
                cursor.execute("SELECT COUNT(*) FROM dbo.TicketFolderLikes WHERE OwnerUserId=? AND FolderName=?", (target_id, d['name']))
                d['likeCount'] = int(cursor.fetchone()[0])
                cursor.execute("SELECT 1 FROM dbo.TicketFolderLikes WHERE OwnerUserId=? AND FolderName=? AND UserId=?", (target_id, d['name'], viewer_id))
                d['liked'] = cursor.fetchone() is not None
        data.sort(key=lambda x: (0 if x['name']=='默认票夹' else 1, x['name']))
        return jsonify({"code": 200, "msg": "查询成功", "data": data}), 200
    except Exception as e:
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn:
            conn.close()


@ticket_bp.route('/api/ticket-folders/visibility', methods=['PUT'])
def update_ticket_folder_visibility():
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify({"code": 401, "msg": "未登录或登录已过期"}), 401
    data = get_json_body()
    error, folder_name = normalize_folder_name(data.get('folderName'))
    if error:
        return jsonify({"code": 400, "msg": error}), 400
    raw_public = data.get('isPublic')
    if isinstance(raw_public, str):
        raw_public = raw_public.strip().lower() in ('1', 'true', 'yes', 'on', '公开')
    is_public = bool(raw_public)

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        has_folder, has_public = ticket_folder_columns(cursor)
        if not has_public:
            return jsonify({"code": 400, "msg": "票夹公开设置尚未迁移"}), 400
        cursor.execute(
            "UPDATE Tickets SET IsPublic = ? WHERE UserId = ? AND ISNULL(FolderName, N'默认票夹') = ?",
            (1 if is_public else 0, user_id, folder_name),
        )
        _, _, has_folders_table = ticket_like_columns(cursor)
        if has_folders_table:
            cursor.execute("SELECT 1 FROM dbo.TicketFolders WHERE UserId=? AND FolderName=?", (user_id, folder_name))
            if cursor.fetchone():
                cursor.execute("UPDATE dbo.TicketFolders SET IsPublic=? WHERE UserId=? AND FolderName=?", (1 if is_public else 0, user_id, folder_name))
            else:
                cursor.execute("INSERT INTO dbo.TicketFolders (UserId, FolderName, IsPublic) VALUES (?,?,?)", (user_id, folder_name, 1 if is_public else 0))
        conn.commit()
        return jsonify({"code": 200, "msg": "设置成功", "data": {"name": folder_name, "isPublic": is_public}}), 200
    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn:
            conn.close()


@ticket_bp.route('/api/ticket-folders/<path:folder_name>/tickets', methods=['GET'])
def list_tickets_in_folder(folder_name):
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify({"code": 401, "msg": "未登录或登录已过期"}), 401
    error, folder_name = normalize_folder_name(folder_name)
    if error:
        return jsonify({"code": 400, "msg": error}), 400
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        has_folder, has_public = ticket_folder_columns(cursor)
        if not has_folder:
            return jsonify({"code": 200, "msg": "查询成功", "data": []}), 200
        sql, extra = ticket_select_sql(cursor, "t.UserId = ? AND ISNULL(t.FolderName, N'默认票夹') = ?", viewer_id=user_id, alias='t')
        cursor.execute(sql + " ORDER BY t.CreateTime DESC, t.TicketId DESC", (*extra, user_id, folder_name))
        tickets = [Ticket.from_row(row) for row in cursor.fetchall()]
        interest_map = load_ticket_interests(cursor, [t.ticket_id for t in tickets])
        data = []
        for ticket in tickets:
            item = ticket.to_dict()
            item['interests'] = interest_map.get(ticket.ticket_id, [])
            data.append(item)
        return jsonify({"code": 200, "msg": "查询成功", "data": data}), 200
    except Exception as e:
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn:
            conn.close()



@ticket_bp.route('/api/users/<int:target_user_id>/public-tickets', methods=['GET'])
def list_public_tickets(target_user_id):
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        has_folder, has_public = ticket_folder_columns(cursor)
        if not (has_folder and has_public):
            return jsonify({"code": 200, "msg": "\u67e5\u8be2\u6210\u529f", "data": []}), 200
        viewer = get_current_user_id() or 0
        sql, extra = ticket_select_sql(cursor, "t.UserId = ? AND t.IsPublic = 1", viewer_id=viewer, alias='t')
        cursor.execute(sql + " ORDER BY t.FolderName, t.CreateTime DESC, t.TicketId DESC", (*extra, target_user_id))
        data = [Ticket.from_row(row).to_dict() for row in cursor.fetchall()]
        out = []
        for item in data:
            out.append({
                "id": item["id"], "title": item["title"], "type": item["type"],
                "rating": item["rating"], "eventDate": item["eventDate"],
                "venue": item.get("venue"), "content": item.get("content"),
                "folderName": item["folderName"], "isPublic": True,
                "template": item.get("template"), "bgImage": item.get("bgImage"),
                "fontFamily": item.get("fontFamily"), "titleColor": item.get("titleColor"),
                "bodyColor": item.get("bodyColor"), "textAlign": item.get("textAlign"),
                "style": item.get("style", {}), "likeCount": item.get("likeCount", 0),
                "liked": item.get("liked", False), "authorName": item.get("authorName", "")
            })
        return jsonify({"code": 200, "msg": "\u67e5\u8be2\u6210\u529f", "data": out}), 200
    except Exception as e:
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn:
            conn.close()


@ticket_bp.route('/api/tickets/<int:ticket_id>/like', methods=['POST'])
def toggle_ticket_like(ticket_id):
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify({"code": 401, "msg": "\u672a\u767b\u5f55\u6216\u767b\u5f55\u5df2\u8fc7\u671f"}), 401
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        has_likes, _, _ = ticket_like_columns(cursor)
        if not has_likes:
            return jsonify({"code": 400, "msg": "\u7968\u6839\u70b9\u8d5e\u529f\u80fd\u5c1a\u672a\u8fc1\u79fb"}), 400
        cursor.execute("SELECT UserId, IsPublic FROM Tickets WHERE TicketId=?", (ticket_id,))
        row = cursor.fetchone()
        if not row:
            return jsonify({"code": 404, "msg": "\u7968\u6839\u4e0d\u5b58\u5728"}), 404
        if row.UserId != user_id and not bool(getattr(row, 'IsPublic', 0)):
            return jsonify({"code": 403, "msg": "\u65e0\u6743\u64cd\u4f5c\u8be5\u7968\u6839"}), 403
        cursor.execute("SELECT 1 FROM dbo.TicketLikes WHERE TicketId=? AND UserId=?", (ticket_id, user_id))
        if cursor.fetchone():
            cursor.execute("DELETE FROM dbo.TicketLikes WHERE TicketId=? AND UserId=?", (ticket_id, user_id))
            liked = False
        else:
            cursor.execute("INSERT INTO dbo.TicketLikes (TicketId, UserId) VALUES (?, ?)", (ticket_id, user_id))
            liked = True
        cursor.execute("SELECT COUNT(*) FROM dbo.TicketLikes WHERE TicketId=?", (ticket_id,))
        count = int(cursor.fetchone()[0])
        conn.commit()
        return jsonify({"code": 200, "msg": "ok", "data": {"liked": liked, "likeCount": count}}), 200
    except Exception as e:
        if conn: conn.rollback()
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn: conn.close()


@ticket_bp.route('/api/ticket-folders/like', methods=['POST'])
def toggle_ticket_folder_like():
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify({"code": 401, "msg": "\u672a\u767b\u5f55\u6216\u767b\u5f55\u5df2\u8fc7\u671f"}), 401
    data = get_json_body()
    owner_id = int(data.get('ownerId') or data.get('userId') or 0)
    error, folder_name = normalize_folder_name(data.get('folderName') or data.get('name'))
    if not owner_id:
        return jsonify({"code": 400, "msg": "ownerId \u4e0d\u80fd\u4e3a\u7a7a"}), 400
    if error:
        return jsonify({"code": 400, "msg": error}), 400
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        _, has_folder_likes, _ = ticket_like_columns(cursor)
        if not has_folder_likes:
            return jsonify({"code": 400, "msg": "\u7968\u5939\u70b9\u8d5e\u529f\u80fd\u5c1a\u672a\u8fc1\u79fb"}), 400
        has_folder, has_public = ticket_folder_columns(cursor)
        is_public = False
        if has_folder and has_public:
            cursor.execute("SELECT MAX(CAST(IsPublic AS INT)) FROM Tickets WHERE UserId=? AND ISNULL(FolderName,N'\u9ed8\u8ba4\u7968\u5939')=?", (owner_id, folder_name))
            r = cursor.fetchone()
            is_public = bool(r and r[0])
        if (not is_public) and owner_id != user_id:
            return jsonify({"code": 403, "msg": "\u8be5\u7968\u5939\u672a\u516c\u5f00"}), 403
        cursor.execute("SELECT 1 FROM dbo.TicketFolderLikes WHERE OwnerUserId=? AND FolderName=? AND UserId=?", (owner_id, folder_name, user_id))
        if cursor.fetchone():
            cursor.execute("DELETE FROM dbo.TicketFolderLikes WHERE OwnerUserId=? AND FolderName=? AND UserId=?", (owner_id, folder_name, user_id))
            liked = False
        else:
            cursor.execute("INSERT INTO dbo.TicketFolderLikes (OwnerUserId, FolderName, UserId) VALUES (?, ?, ?)", (owner_id, folder_name, user_id))
            liked = True
        cursor.execute("SELECT COUNT(*) FROM dbo.TicketFolderLikes WHERE OwnerUserId=? AND FolderName=?", (owner_id, folder_name))
        count = int(cursor.fetchone()[0])
        conn.commit()
        return jsonify({"code": 200, "msg": "ok", "data": {"liked": liked, "likeCount": count}}), 200
    except Exception as e:
        if conn: conn.rollback()
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn: conn.close()


@ticket_bp.route('/api/ticket-show/feed', methods=['GET'])
def ticket_show_feed():
    viewer = get_current_user_id() or 0
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        has_folder, has_public = ticket_folder_columns(cursor)
        if not (has_folder and has_public):
            return jsonify({"code": 200, "msg": "\u67e5\u8be2\u6210\u529f", "data": {"tickets": [], "topTicketsTotal": [], "topTicketsWeek": [], "topFoldersTotal": [], "topFoldersWeek": []}}), 200
        sql, extra = ticket_select_sql(cursor, "t.IsPublic = 1", viewer_id=viewer, alias='t')
        cursor.execute(sql + " ORDER BY t.CreateTime DESC, t.TicketId DESC", extra)
        tickets = [Ticket.from_row(row).to_dict() for row in cursor.fetchall()]
        top_tickets = sorted(tickets, key=lambda x: (-int(x.get('likeCount', 0)), x.get('id', 0)))[:10]
        ticket_week = {}
        has_likes, has_folder_likes, _ = ticket_like_columns(cursor)
        if has_likes:
            cursor.execute("SELECT TicketId, COUNT(*) AS C FROM dbo.TicketLikes WHERE CreatedAt >= DATEADD(day,-7,GETDATE()) GROUP BY TicketId")
            for r in cursor.fetchall():
                ticket_week[int(r.TicketId)] = int(r.C or 0)
        top_tickets_week = sorted(tickets, key=lambda x: (-ticket_week.get(int(x.get('id',0)), 0), -int(x.get('likeCount',0)), x.get('id',0)))[:10]
        for t in top_tickets_week:
            t['weekLikeCount'] = ticket_week.get(int(t.get('id',0)), 0)
        for t in top_tickets:
            t.setdefault('weekLikeCount', ticket_week.get(int(t.get('id',0)), 0))

        top_folders = []
        if has_folder_likes:
            cursor.execute("""
                SELECT t.UserId AS OwnerUserId, ISNULL(t.FolderName, N'默认票夹') AS FolderName,
                       MAX(CAST(ISNULL(t.IsPublic,0) AS INT)) AS IsPublic,
                       COALESCE(NULLIF(MAX(u.Nickname),''), MAX(u.Username), N'用户') AS OwnerName,
                       COUNT(DISTINCT fl.UserId) AS LikeCount,
                       COUNT(DISTINCT flw.UserId) AS WeekLikeCount
                FROM Tickets t
                LEFT JOIN Users u ON u.UserId=t.UserId
                LEFT JOIN TicketFolderLikes fl ON fl.OwnerUserId=t.UserId AND fl.FolderName=ISNULL(t.FolderName, N'默认票夹')
                LEFT JOIN TicketFolderLikes flw ON flw.OwnerUserId=t.UserId AND flw.FolderName=ISNULL(t.FolderName, N'默认票夹') AND flw.CreatedAt >= DATEADD(day,-7,GETDATE())
                WHERE t.IsPublic = 1
                GROUP BY t.UserId, ISNULL(t.FolderName, N'默认票夹')
                ORDER BY LikeCount DESC
            """)
            for r in cursor.fetchall():
                top_folders.append({
                    "ownerId": r.OwnerUserId, "ownerName": r.OwnerName, "name": r.FolderName,
                    "isPublic": bool(r.IsPublic), "likeCount": int(r.LikeCount or 0), "weekLikeCount": int(r.WeekLikeCount or 0),
                    "liked": False
                })
            for f in top_folders:
                cursor.execute("SELECT 1 FROM dbo.TicketFolderLikes WHERE OwnerUserId=? AND FolderName=? AND UserId=?", (f['ownerId'], f['name'], viewer))
                f['liked'] = cursor.fetchone() is not None
        top_folders_total = sorted(top_folders, key=lambda x: (-x['likeCount'], x['name']))[:10]
        top_folders_week = sorted(top_folders, key=lambda x: (-x['weekLikeCount'], -x['likeCount'], x['name']))[:10]
        return jsonify({"code": 200, "msg": "\u67e5\u8be2\u6210\u529f", "data": {
            "tickets": tickets[:60],
            "topTicketsTotal": top_tickets,
            "topTicketsWeek": top_tickets_week,
            "topFoldersTotal": top_folders_total,
            "topFoldersWeek": top_folders_week,
        }}), 200
    except Exception as e:
        return jsonify({"code": 500, "msg": str(e)}), 500
    finally:
        if conn: conn.close()
