# -*- coding: utf-8 -*-
# 票根数据模型，负责 Tickets 查询行与接口 JSON 之间的转换。
import json

class Ticket:
    def __init__(self, ticket_id, user_id, title, ticket_type, rating,
                 content, event_date, venue, create_time, folder_name=None, is_public=False,
                 template='classic', bg_image=None, font_family='default', title_color='#303133',
                 body_color='#606266', text_align='left', style_json='', like_count=0, liked=False,
                 author_name=None):
        self.ticket_id = ticket_id
        self.user_id = user_id
        self.title = title
        self.ticket_type = ticket_type
        self.rating = rating
        self.content = content
        self.event_date = event_date
        self.venue = venue
        self.create_time = create_time
        self.folder_name = folder_name or '默认票夹'
        self.is_public = bool(is_public)
        self.template = template or 'classic'
        self.bg_image = bg_image or ''
        self.font_family = font_family or 'default'
        self.title_color = title_color or '#303133'
        self.body_color = body_color or '#606266'
        self.text_align = text_align or 'left'
        self.style_json = style_json or ''
        self.like_count = int(like_count or 0)
        self.liked = bool(liked)
        self.author_name = author_name or ''

    @classmethod
    def from_row(cls, row):
        return cls(
            row.TicketId, row.UserId, row.Title, row.Type, row.Rating,
            row.Memo, row.EventDate, row.Venue, row.CreateTime,
            getattr(row, 'FolderName', None), getattr(row, 'IsPublic', 0),
            getattr(row, 'Template', 'classic'), getattr(row, 'BgImage', ''),
            getattr(row, 'FontFamily', 'default'), getattr(row, 'TitleColor', '#303133'),
            getattr(row, 'BodyColor', '#606266'), getattr(row, 'TextAlign', 'left'),
            getattr(row, 'StyleJson', ''),
            getattr(row, 'LikeCount', 0), getattr(row, 'Liked', 0),
            getattr(row, 'AuthorName', '')
        )

    def to_dict(self):
        style = {}
        if self.style_json:
            try:
                style = json.loads(self.style_json) if isinstance(self.style_json, str) else (self.style_json or {})
            except Exception:
                style = {}
        return {
            "id": self.ticket_id,
            "userId": self.user_id,
            "title": self.title,
            "type": self.ticket_type,
            "rating": self.rating,
            "content": self.content,
            "eventDate": str(self.event_date) if self.event_date else None,
            "venue": self.venue,
            "createTime": str(self.create_time) if self.create_time else None,
            "folderName": self.folder_name or '默认票夹',
            "isPublic": bool(self.is_public),
            "template": self.template or 'classic',
            "bgImage": self.bg_image or '',
            "fontFamily": self.font_family or 'default',
            "titleColor": self.title_color or '#303133',
            "bodyColor": self.body_color or '#606266',
            "textAlign": self.text_align or 'left',
            "style": style,
            "likeCount": int(self.like_count or 0),
            "liked": bool(self.liked),
            "authorName": self.author_name or ''
        }
