from flask import Flask
from flask_cors import CORS

app = Flask(__name__)
CORS(app, supports_credentials=True)

# ================= 导入各个业务模块 =================
from auth_api import auth_bp
from interest_api import interest_bp
from share_api import share_bp
from community_api import community_bp  # 团队原有的社区模块
from team_api import team_bp            # 团队原有的组队模块
from ticket_api import ticket_bp        # 团队原有的票根模块

# ================= 注册蓝图，统一加上 /api 前缀 =================
app.register_blueprint(auth_bp, url_prefix='/api')
app.register_blueprint(interest_bp, url_prefix='/api')
app.register_blueprint(share_bp, url_prefix='/api')
app.register_blueprint(community_bp, url_prefix='/api')
app.register_blueprint(team_bp, url_prefix='/api')
app.register_blueprint(ticket_bp, url_prefix='/api')

if __name__ == '__main__':
    app.run(debug=True, port=5000)