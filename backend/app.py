import os
from flask import Flask
from flask_cors import CORS
import pyodbc

app = Flask(__name__)
CORS(app, supports_credentials=True)

# ================= 导入各个业务模块 =================
from auth_api import auth_bp
from interest_api import interest_bp
from share_api import share_bp
from community_api import community_bp  
from team_api import team_bp            
from ticket_api import ticket_bp        
from achievement_api import achievement_bp
# 组员新增的模块（如果有的话）
try:
    from user_api import user_bp
    from community_share_api import community_share_bp
    HAS_NEW_MODULES = True
except ImportError:
    HAS_NEW_MODULES = False

# ================= 注册蓝图 =================
# 你自己的模块，统一加 /api 前缀
app.register_blueprint(auth_bp, url_prefix='/api')
app.register_blueprint(interest_bp, url_prefix='/api')
app.register_blueprint(share_bp, url_prefix='/api')
app.register_blueprint(achievement_bp, url_prefix='/api')

# 团队原有的模块（因为里面路由已经写了 /api，这里不要再加前缀）
app.register_blueprint(community_bp)
app.register_blueprint(team_bp)
app.register_blueprint(ticket_bp)

# 注册组员新增的模块
if HAS_NEW_MODULES:
    app.register_blueprint(user_bp)
    app.register_blueprint(community_share_bp)

# ================= 统一扩展：数据库连接与 Token 序列化器 =================
# community_share_api / user_api 通过 app.extensions 复用统一的连接与 Token 序列化器。
# 2026-12-13 联调发现：合并后此处遗漏注册，会导致 /api/community/*、/api/user/* 直接 500。
from auth_api import DB_CONFIG, SECRET_KEY as TOKEN_SECRET_KEY, serializer


def get_db_connection():
    return pyodbc.connect(DB_CONFIG)


app.config['SECRET_KEY'] = TOKEN_SECRET_KEY
app.extensions['memoticket_token_serializer'] = serializer
app.extensions['memoticket_db_connection'] = get_db_connection

if __name__ == '__main__':
    app.run(debug=True, port=5000)