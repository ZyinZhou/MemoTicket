# -*- coding: utf-8 -*-
# 组队模块真库回归脚本（E）
# 前置：后端已在 127.0.0.1:5000 运行，InterestDB 可连接
# 用法：仓库根目录下执行 .venv\Scripts\python.exe scripts\team_regression.py
# 环境变量 MEMOTICKET_DB_PASSWORD 为 sa 密码；结果写入 scripts\regression_result.json
# 说明：auth 注册/登录接口当前连库失败（见缺陷清单），脚本改为直接在库内建测试账号，
#      并用与登录模块相同的常量密钥本地签发 token；结束后清理本脚本产生的数据。

import json
import os
import time
import urllib.request
import urllib.error
import pyodbc
from itsdangerous import URLSafeTimedSerializer

BASE = "http://127.0.0.1:5000"
SECRET_KEY = "memo_ticket_secret_key_123"
TS = str(int(time.time()))
SERIALIZER = URLSafeTimedSerializer(SECRET_KEY)

results = []
test_usernames = []


def http(method, path, token=None, body=None):
    url = BASE + path
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8"))
        except Exception:
            return e.code, {}
    except Exception as e:
        return -1, {"msg": str(e)}


def record(case_id, scenario, expected, actual_status, actual_body):
    passed = actual_status == expected
    results.append({
        "case": case_id,
        "scenario": scenario,
        "expected": expected,
        "actual": actual_status,
        "msg": actual_body.get("msg", ""),
        "pass": passed,
    })
    flag = "PASS" if passed else "FAIL"
    print(f"[{flag}] {case_id} {scenario} | 预期 {expected} 实际 {actual_status} | {actual_body.get('msg', '')}")


def db_conn():
    return pyodbc.connect(
        "DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost;DATABASE=InterestDB;"
        "UID=sa;PWD=" + os.environ["MEMOTICKET_DB_PASSWORD"] + ";TrustServerCertificate=yes;"
    )


def make_test_user(username, conn, cur):
    cur.execute("INSERT INTO Users (Username, PasswordHash) OUTPUT INSERTED.UserId VALUES (?, ?)",
                (username, "regression-placeholder"))
    user_id = cur.fetchone()[0]
    test_usernames.append(username)
    token = SERIALIZER.dumps({"user_id": user_id, "nonce": None})
    return user_id, token


def main():
    conn = db_conn()
    cur = conn.cursor()
    creator = "e_creator_" + TS
    other = "e_other_" + TS
    third = "e_third_" + TS
    creator_id, creator_token = make_test_user(creator, conn, cur)
    other_id, other_token = make_test_user(other, conn, cur)
    third_id, third_token = make_test_user(third, conn, cur)
    conn.commit()
    conn.close()
    print(f"账号: creator={creator_id} other={other_id} third={third_id}")

    # ---------- 创建校验 ----------
    record("R01", "创建活动未登录", 401, *http("POST", "/api/activities"))
    record("R02", "标题为空", 400, *http("POST", "/api/activities", creator_token, {"title": "", "capacity": 3}))
    record("R03", "人数上限为 0", 400, *http("POST", "/api/activities", creator_token, {"title": "t", "capacity": 0}))
    record("R04", "人数上限为小数", 400, *http("POST", "/api/activities", creator_token, {"title": "t", "capacity": 1.5}))
    record("R05", "人数上限为文本", 400, *http("POST", "/api/activities", creator_token, {"title": "t", "capacity": "abc"}))
    record("R06", "人数上限为布尔值", 400, *http("POST", "/api/activities", creator_token, {"title": "t", "capacity": True}))
    record("R07", "活动时间格式错误", 400, *http("POST", "/api/activities", creator_token, {"title": "t", "capacity": 2, "event_date": "2026-13-99"}))

    status, body = http("POST", "/api/activities", creator_token, {
        "title": "回归活动A1", "description": "回归用例主活动", "event_date": "2026-12-20",
        "venue": "测试地点", "capacity": 3, "interestId": 1,
    })
    record("R08", "创建合法活动", 200, status, body)
    activity_id = body.get("data", {}).get("id")
    print(f"活动编号: {activity_id}")
    if activity_id is None:
        print("活动未创建，终止后续用例")
        cleanup()
        return

    # ---------- 修改权限链 ----------
    record("R09", "修改活动未登录", 401, *http("PUT", f"/api/activities/{activity_id}", body={"title": "x"}))
    record("R10", "非创建者修改", 403, *http("PUT", f"/api/activities/{activity_id}", other_token, {"title": "x"}))
    record("R11", "活动不存在", 404, *http("PUT", "/api/activities/999999", creator_token, {"title": "x"}))
    record("R12", "修改时上限为 0", 400, *http("PUT", f"/api/activities/{activity_id}", creator_token, {"capacity": 0}))
    record("R13", "状态取值非法", 400, *http("PUT", f"/api/activities/{activity_id}", creator_token, {"status": "满员"}))

    # 部分提交：只改标题，其余字段沿用原值
    record("R14", "部分提交仅改标题", 200, *http("PUT", f"/api/activities/{activity_id}", creator_token, {"title": "回归活动A1-改"}))
    status, body = http("GET", f"/api/activities/{activity_id}")
    preserved = body.get("data", {})
    record("R15", "其余字段沿用原值", 200, status, body)
    if preserved.get("venue") != "测试地点" or preserved.get("eventDate") != "2026-12-20":
        results[-1]["pass"] = False
        results[-1]["msg"] = "字段未保留: " + json.dumps(preserved, ensure_ascii=False)

    record("R16", "上限下调至 2（报名 0）", 200, *http("PUT", f"/api/activities/{activity_id}", creator_token, {"capacity": 2}))

    # ---------- 报名人数统计 ----------
    record("R17", "他人提交申请", 200, *http("POST", f"/api/activities/{activity_id}/applications", other_token))
    record("R18", "重复提交待处理申请", 409, *http("POST", f"/api/activities/{activity_id}/applications", other_token))
    status, body = http("GET", f"/api/activities/{activity_id}")
    record("R19", "待处理不计入报名人数", 200, status, body)
    if body.get("data", {}).get("signupCount") != 0:
        results[-1]["pass"] = False
        results[-1]["msg"] = "signupCount 应为 0"

    status, body = http("GET", f"/api/activities/{activity_id}/applications", creator_token)
    record("R20", "创建者查看申请列表", 200, status, body)
    app_list = body.get("data", [])
    app_id = app_list[0]["id"] if app_list else None

    record("R21", "审批通过申请", 200, *http("PUT", f"/api/activities/{activity_id}/applications/{app_id}", creator_token, {"status": "已通过"}))
    status, body = http("GET", f"/api/activities/{activity_id}")
    record("R22", "已通过计入报名人数", 200, status, body)
    if body.get("data", {}).get("signupCount") != 1:
        results[-1]["pass"] = False
        results[-1]["msg"] = "signupCount 应为 1"

    record("R23", "上限等于报名人数", 200, *http("PUT", f"/api/activities/{activity_id}", creator_token, {"capacity": 2}))
    record("R24", "第三人提交申请（未满员）", 200, *http("POST", f"/api/activities/{activity_id}/applications", third_token))
    record("R25", "重复审批已通过申请", 409, *http("PUT", f"/api/activities/{activity_id}/applications/{app_id}", creator_token, {"status": "已通过"}))
    status, body = http("GET", f"/api/activities/{activity_id}/applications", creator_token)
    third_app = [a for a in body.get("data", []) if a["userId"] == third_id]
    record("R23b", "上限下调至等于已通过人数", 200, *http("PUT", f"/api/activities/{activity_id}", creator_token, {"capacity": 1}))
    if third_app:
        record("R26", "满员拒绝通过第三人", 400, *http("PUT", f"/api/activities/{activity_id}/applications/{third_app[0]['id']}", creator_token, {"status": "已通过"}))
    record("R27", "第三人撤回申请", 200, *http("DELETE", f"/api/activities/{activity_id}/applications", third_token))
    record("R27b", "满员拒绝新申请", 400, *http("POST", f"/api/activities/{activity_id}/applications", third_token))

    # ---------- 状态流转 ----------
    record("R28", "关闭活动", 200, *http("PUT", f"/api/activities/{activity_id}", creator_token, {"status": "已关闭"}))
    record("R29", "已关闭活动再修改", 409, *http("PUT", f"/api/activities/{activity_id}", creator_token, {"title": "x"}))
    record("R30", "已关闭活动拒绝申请", 409, *http("POST", f"/api/activities/{activity_id}/applications", third_token))

    # ---------- 删除 ----------
    record("R31", "删除活动未登录", 401, *http("DELETE", f"/api/activities/{activity_id}"))
    record("R32", "非创建者删除", 403, *http("DELETE", f"/api/activities/{activity_id}", other_token))
    record("R33", "创建者删除活动", 200, *http("DELETE", f"/api/activities/{activity_id}", creator_token))
    status, body = http("GET", f"/api/activities/{activity_id}")
    record("R34", "删除后详情 404", 404, status, body)

    # 库内核对：报名记录随活动一并清除
    conn = db_conn()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM TeamActivityApplications WHERE ActivityId = ?", (activity_id,))
    app_left = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM TeamActivities WHERE ActivityId = ?", (activity_id,))
    act_left = cur.fetchone()[0]
    print(f"删除后库内残留: 报名记录 {app_left} 条, 活动 {act_left} 条")
    results.append({"case": "R35", "scenario": "删除后报名记录同步清除", "expected": "0/0",
                    "actual": f"{app_left}/{act_left}", "msg": "", "pass": app_left == 0 and act_left == 0})
    conn.close()

    # ---------- 公共浏览 ----------
    record("R36", "匿名浏览活动列表", 200, *http("GET", "/api/activities"))
    record("R37", "不存在活动详情 404", 404, *http("GET", "/api/activities/999999"))

    cleanup()

    passed = sum(1 for r in results if r["pass"])
    print(f"\n合计 {len(results)} 条，通过 {passed}，失败 {len(results) - passed}")

    out = os.path.join(os.path.dirname(__file__), "regression_result.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print("结果已写入:", out)


def cleanup():
    if not test_usernames:
        return
    conn = db_conn()
    cur = conn.cursor()
    names = ",".join("'" + n.replace("'", "''") + "'" for n in test_usernames)
    cur.execute(f"DELETE FROM TeamActivityApplications WHERE UserId IN (SELECT UserId FROM Users WHERE Username IN ({names}))")
    cur.execute(f"DELETE FROM TeamActivities WHERE UserId IN (SELECT UserId FROM Users WHERE Username IN ({names}))")
    cur.execute(f"DELETE FROM UserInterests WHERE UserId IN (SELECT UserId FROM Users WHERE Username IN ({names}))")
    cur.execute(f"DELETE FROM Users WHERE Username IN ({names})")
    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
