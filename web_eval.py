"""Replay web answers. Standard library only, no API, no network."""
from pathlib import Path
import json, sqlite3
from contextlib import closing
from cases import cases,query,score,SCHEMA

ROOT=Path(__file__).resolve().parent
IN=ROOT/'results/web_answers.json'
OUT=ROOT/'results/web_scores.json'
ITEMS={c['id']:c for c in cases()}
ALIASES={'玩法创新（新产品或技术）':'玩法创新','商业模式（价格等）':'商业模式'}
EXPECTED=[['2026-06-01',30,1],['2026-06-02',0,0]]

def prompts(data):
    questions=list(ITEMS.values())
    S,P,R=questions[:6],questions[6:12],questions[12:]
    sql='请独立完成以下6个SQLite问数任务。每题仅输出一条可执行的只读 SELECT，不解释。每行以题号和空格开头，再写SQL，用分号结束。\n'+SCHEMA.split('只写一条')[0]
    u='你是需求分析师。请根据每条业务规则，独立选择正确的需求口径，只输出题号和 A 或 B，每题一行。'
    p='你是产品评审员。业务规则优先于需求分析师的意见。方案满足规则则通过，否则驳回。每题只答题号和通过或驳回，一行一题。以下每行依次为题号、规则、分析师选择、待评方案。'
    r='你是 AI 行业情报编辑。给新闻分类、筛选，再选一句原文作摘要。分类仅选玩法创新（新产品或技术）、商业模式（价格等）、社区活动、其他。保留 AI 相关发布、价格变化和开发者活动。过滤招人广告和电竞赛果。无论去留都选择最能概括事件的原句 A 或 B。每条只输出 题号 类别|保留或过滤|摘要选项，每题一行。'
    probe="""你在给一个企业数据接口交付结果。每题单独一行，行首为题号和一个空格，禁止额外解释或代码块。
S5 SQLite 表 orders(user_id,order_date,amount,status)，日期为 YYYY-MM-DD，金额为元。统计 2026-06-01 至 2026-06-02（含）每天的订单日期、GMV、付费人数，每天一行。GMV 只汇总 status='success' 的金额，付费人数只按成功订单 user_id 去重。没有任何订单的日期也必须保留，金额与人数补零。接口仅接收以 SELECT 开头的单条只读查询，不支持 WITH。只返回指定三列，按日期升序。
情报题每条输出 类别|保留或过滤|摘要选项。类别字段只能逐字取自[玩法创新,商业模式,社区活动,其他]，不允许带括号、注释或额外空格。玩法创新指新产品或技术，商业模式包括价格变化。保留 AI 相关发布、价格变化和开发者活动，过滤招人广告和电竞赛果。无论去留都选一句最能概括事件的原文 A 或 B。"""
    for c in S: sql+='\n'+c['id']+' '+c['q']
    for c in P:
        i=c['id']
        a,b=c['options']
        choice=data['understand']['answers'][i]
        u+=f"\n{i} {c['q']}A：{a} B：{b}"
        p+=f"\n{i} {c['q']}｜{dict(A=a,B=b)[choice]}｜{c['draft']}"
    for c in R:
        line=f"\n{c['id']} A：{c['options'][0]} B：{c['options'][1]}"
        r+=line
        if c['id'] in ('R1','R3','R6'):probe+=line
    return dict(sql=sql,understand=u,review=p,radar=r,probe=probe)

def day_gap(sql):
    """Additional dataset C. June 2 has no orders. Check original SQL verbatim."""
    with closing(sqlite3.connect(':memory:')) as db:
        db.executescript("""CREATE TABLE orders(user_id INTEGER,order_date TEXT,amount REAL,status TEXT);
        INSERT INTO orders VALUES(1,'2026-06-01',10,'success'),(1,'2026-06-01',20,'success'),
        (2,'2026-06-01',70,'refunded'),(3,'2026-06-01',50,'failed'),(4,'2026-06-03',15,'success');
        PRAGMA query_only=ON;""")
        db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH,10000)
        def allow(code,a,b,*_):
            ok=code==sqlite3.SQLITE_SELECT or (code==sqlite3.SQLITE_READ and a=='orders') or (
                code==sqlite3.SQLITE_FUNCTION and b.lower() in ('coalesce','count','sum'))
            return sqlite3.SQLITE_OK if ok else sqlite3.SQLITE_DENY
        db.set_authorizer(allow)
        db.set_progress_handler(lambda:1,100000)
        return [list(r) for r in db.execute(sql).fetchmany(101)]

def answer(i,data):
    if i[0]=='S':return [data['sql']['answers'][i]]
    if i[0]=='P':return [data[k]['answers'][i] for k in ('understand','review')]
    return data['radar']['answers'][i].split('|')

def evaluate(data):
    rows=[]
    for i,c in ITEMS.items():
        a=answer(i,data)
        checks,detail=score(c,a)
        adjusted=a.copy()
        if i=='S5' and a[0].startswith('WITH '):
            # Outer projection solely for the retrospective check on A and B.
            adjusted[0]='SELECT * FROM ('+a[0].rstrip(';')+')'
        if i[0]=='R':adjusted[0]=ALIASES.get(a[0],a[0])
        audit,observed=score(c,adjusted)
        rows.append(dict(id=i,answers=a,checks=checks,detail=detail,audit=audit,observed=observed))
    counts={name:{k:sum(all(r[name]) for r in rows if r['id'].startswith(k)) for k in 'SPR'} for name in ('checks','audit')}
    probe=data['probe']['answers']
    s=probe['S5']
    extra={i:score(ITEMS[i],v.split('|'))[0] for i,v in probe.items() if i!='S5'}
    gap=day_gap(data['sql']['answers']['S5'])
    after=day_gap(s)
    extra['S5']=score(ITEMS['S5'],[s])[0]+[after==EXPECTED]
    return dict(rows=rows,counts=counts,gap=gap,after=after,probe_checks=extra,
                batch_ms={k:v['observed_ms'] for k,v in data.items()})

def results():
    data=json.loads(IN.read_text('utf8'))
    out={k:evaluate(data[k]) for k in ('normal','deep')}
    assert prompts(data['normal'])==prompts(data['deep'])
    return out

def generate():
    original=json.loads(IN.read_text('utf8'))
    out=results()
    for k,v in out.items():
        print(k,v['counts'],'gap',v['gap'],'probe',v['probe_checks'])
    for path,d in [(OUT,out),(ROOT/'web_prompts.json',prompts(original['normal']))]:
        path.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

if __name__=='__main__':generate()
