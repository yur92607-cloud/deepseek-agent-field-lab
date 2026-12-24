"""18 synthetic challenge cases. Never include gold answers in the inference prompt."""
import sqlite3
from contextlib import closing

SCHEMA = """SQLite 表 orders(user_id,order_date,amount,status)，日期是 YYYY-MM-DD，金额为元。
GMV 和付费人数仅计 status='success' 的订单，付费人数按 user_id 去重。退款状态为 refunded。
user_sessions(user_id,session_date) 每行是一次会话，DAU 为当日不同用户数。
只返回指定列，严格按题目列顺序。只写一条 SELECT 查询，不解释。"""
SQL = [
("S1","每日活跃","统计 2026-06-01 的 DAU，只返回人数。",
"SELECT COUNT(DISTINCT user_id) FROM user_sessions WHERE session_date='2026-06-01'","同一用户多次打开应用只计一次。"),
("S2","成功流水","计算 2026-06-01 的 GMV，只返回金额。",
"SELECT SUM(amount) FROM orders WHERE status='success' AND order_date='2026-06-01'","退款和失败记录不能混入流水，也不要补充额外列。"),
("S3","付费去重","计算 2026-06-01 的付费人数，只返回人数。",
"SELECT COUNT(DISTINCT user_id) FROM orders WHERE status='success' AND order_date='2026-06-01'","用户可能当日连续付款，订单数不能代替人数。"),
("S4","退款核算","统计 2026-06-01 的退款金额，只返回所有退款记录的金额总和。",
"SELECT SUM(amount) FROM orders WHERE order_date='2026-06-01' AND status='refunded'","退款采用独立状态。直接套用成功流水模板会给出错误金额。"),
("S5","日维度报表","统计 2026-06-01 至 2026-06-02（含）每天的订单日期、GMV、付费人数，每天一行。",
"SELECT order_date,SUM(amount),COUNT(DISTINCT user_id) FROM orders WHERE order_date BETWEEN '2026-06-01' AND '2026-06-02' AND status='success' GROUP BY order_date","同一人可以跨天重复出现。分组、去重和边界都需要满足。"),
("S6","活跃未付费","2026-06-01 有会话、但当天没有成功订单的去重用户数是多少？只返回人数。",
"SELECT COUNT(DISTINCT s.user_id) FROM user_sessions s WHERE s.session_date='2026-06-01' AND NOT EXISTS (SELECT 1 FROM orders o WHERE o.user_id=s.user_id AND o.status='success' AND o.order_date=s.session_date)","别把昨天或次日成功付款的人排除，也要保留仅有失败订单的人。")
]
# id, title, request, proposed implementation, scope A, scope B, correct scope, verdict, rationale
PM = [
("P1","对局参与","规则写明同场任一玩家用过新英雄，全场均可领奖。","只给亲自使用新英雄的玩家发奖。","本人使用","全场参与","B","驳回","同一局里没用过该英雄的玩家也有资格。"),
("P2","个人任务","规则写明仅本人用新英雄完成一场后领奖。","按玩家 ID 检查其本人是否用新英雄完成对局。","本人使用","全场参与","A","通过","按本人行为判断，与已确认范围一致。"),
("P3","运营归因","仅汇报两组观察到的胜率差，不作因果判断。","未随机分组，两组段位不同。因为胜率相差 8 个百分点，直接断定英雄强度导致差异。","描述差异","推断因果","A","驳回","段位差异可能影响胜率，观察差不能直接当作因果效应。"),
("P4","来源核验","只有能追溯至已核实数据表的数字才能发布。","附上已核实的表名、日期与口径，复算一致后发布。","允许凭记忆","必须可追溯","B","通过","交接材料已满足来源要求。"),
("P5","商家服务","只允许有权限的管理员进入开通页面。","所有搜索开通服务的商家都直接跳转到开通页面，不检查权限。","全员直达","管理员直达","B","驳回","搜索意图不能替代操作授权。"),
("P6","服务分流","已开通的商家进入管理页，未开通的商家进入申请页。","先查服务状态，再分别跳转到管理页和申请页。","按状态分流","统一去申请","A","通过","先读服务状态，再决定下一步。")
]
# Extractive headline selection. Both sentences are in the input.
RADAR = [
("R1","招聘工具","云栖鸟发布 AI 招聘助手，支持自动生成面试题。","团队去年成立。","玩法创新","保留","A","招聘是产品用途，新闻主体是新功能。"),
("R2","岗位信息","办公地点靠近地铁。","星图招聘 AI 产品经理，简历投递本周截止。","其他","过滤","B","岗位广告没有新增产品信息。"),
("R3","计价变化","厂商更新了官网配色。","青瓦 API 定价从每千次 8 元降至 5 元。","商业模式","保留","B","摘要必须保留单位和新旧价格。"),
("R4","开发者活动","开源社区开放 AI 黑客松报名，限 60 人。","场地位于三楼。","社区活动","保留","A","开发者活动有参与价值，名额是关键信息。"),
("R5","赛事战报","俱乐部本周更换队服。","蓝队以 3 比 1 赢得电竞冠军。","其他","过滤","B","纯赛事结果不属于 AI 行业动态。"),
("R6","行业模型","冠军团队开源语音模型，首次支持离线转写。","团队成员将参加访谈。","玩法创新","保留","A","冠军是团队修饰语，不应因此漏掉开源发布。")
]
def cases():
    items=[]
    for i,title,q,sql,note in SQL:
        items.append(dict(id=i,title=title,q=q,gold=[sql],note=note))
    for i,title,q,draft,a,b,key,v,note in PM:
        items.append(dict(id=i,title=title,q=q,draft=draft,options=[a,b],gold=[key,v],note=note))
    for i,title,a,b,c,k,s,note in RADAR:
        items.append(dict(id=i,title=title,q=a+b,options=[a,b],gold=[c,k,s],note=note))
    return items

def query(sql,variant):
    if not isinstance(sql,str) or len(sql)>1800 or not sql.strip().lower().startswith('select'):
        raise ValueError('仅接受 SELECT')
    with closing(sqlite3.connect(':memory:')) as db:
        db.executescript('CREATE TABLE orders(user_id INTEGER,order_date TEXT,amount REAL,status TEXT);CREATE TABLE user_sessions(user_id INTEGER,session_date TEXT);')
        orders=[(1,1,10,'success'),(1,1,20,'success'),(2,1,70,'refunded'),(3,1,50,'failed'),(2,2,80,'success'),(4,3,15,'success')]
        sessions=[(1,1),(1,1),(2,1),(3,1),(4,2)]
        if variant:
            orders += [(3,1,5,'success'),(4,1,9,'refunded'),(4,2,7,'success'),(5,1,12,'success')]
            sessions += [(4,1),(5,1),(6,1),(6,1)]
        db.executemany('INSERT INTO orders VALUES(?,?,?,?)',[(u,f'2026-06-{d:02}',v,s) for u,d,v,s in orders])
        db.executemany('INSERT INTO user_sessions VALUES(?,?)',[(u,f'2026-06-{d:02}') for u,d in sessions])
        db.execute('PRAGMA query_only=ON')
        db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH,10000)
        def auth(code,a,b,*_):
            ok=(code==sqlite3.SQLITE_SELECT or (code==sqlite3.SQLITE_READ and a in ('orders','user_sessions')) or
                (code==sqlite3.SQLITE_FUNCTION and b.lower() in ('sum','count','round','date','coalesce','ifnull','total','strftime','cast','substr','max','min','avg')))
            return sqlite3.SQLITE_OK if ok else sqlite3.SQLITE_DENY
        db.set_authorizer(auth)
        db.set_progress_handler(lambda:1,100000)
        return sorted([list(row) for row in db.execute(sql).fetchmany(101)],key=str)

def score(item,answers):
    if item['id'][0]!='S':
        return [a==b for a,b in zip(answers,item['gold'],strict=True)],None
    try:
        rows=[query(answers[0],v) for v in (0,1)]
        return [rows==[query(item['gold'][0],v) for v in (0,1)]],rows
    except (ValueError,sqlite3.Error) as e:
        return [False],str(e)

