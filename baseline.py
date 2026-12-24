"""Run only selected public components, with pre-parsed intent and empty learned memory."""
import argparse, json, subprocess, importlib.util
from pathlib import Path
from cases import cases, query
PIN={'Text-To-SQL':'82c58525974191ba3f4804fa89a23ce842905de9',
     'pm-agent-system-public':'9a20cfa01a5dcfed486121b73add94e5d24953cf',
     'ai-radar-agent':'5c8e5747db45cadf3e0cacbfa0d846cd0f1a48ff'}

def baseline(root):
    for name,sha in PIN.items():
        folder=root/name
        if subprocess.check_output(['git','-C',str(folder),'rev-parse','HEAD'],text=True).strip()!=sha:
            raise ValueError(name+' 版本不匹配')
    path=root/'Text-To-SQL/core/sql_generator.py'
    spec=importlib.util.spec_from_file_location('original',path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    generator=mod.SQLGenerator()
    sql=[]
    for cid,metrics,level in [('S1',['DAU'],'L1'),('S2',['GMV'],'L1'),('S3',['paying_users'],'L1'),
                              ('权限对照',['DAU'],'L3'),('组合权限',['GMV'],'L2')]:
        intent=dict(metrics=[dict(id=i,name=i) for i in metrics],dimensions=[],time_expr={'type':'yesterday'})
        r=generator.generate(intent,{},level)
        if r['blocked']:
            sql.append(dict(id=cid,level=level,metrics=metrics,reason=r['block_info']['reason']))
        else:
            s=r['sql'].split(chr(10),1)[1].replace("date('now', '-1 day')","'2026-06-01'")
            sql.append(dict(id=cid,level=level,metrics=metrics,sql=s,rows=[query(s,v) for v in [0,1]]))
    radar=[c for c in cases() if c['id'][0]=='R']
    js="""const {ReflectionAgent} = require('./src/agents/reflector.js');
const agent = new ReflectionAgent({longTermMemory:{getLearnedRules:()=>[]},llm:{}});
const rows=JSON.parse(require('fs').readFileSync(0,'utf8'));
console.log(JSON.stringify(rows.map(c=>({id:c.id,...agent._staticReview({title:c.q})}))));"""
    result=subprocess.run(['node','-e',js],cwd=root/'ai-radar-agent',input=json.dumps(radar),
                          text=True,encoding='utf8',capture_output=True,check=True)
    review=(root/'pm-agent-system-public/agents/03-review-agent.md').read_text(encoding='utf8')
    assert '口径来源验证' in review
    return dict(pins=PIN,sql=sql,radar=json.loads(result.stdout))
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('root',type=Path,help='包含三个已固定版本的公开仓库的目录')
    ap.add_argument('--save',type=Path)
    args=ap.parse_args()
    s=json.dumps(baseline(args.root.resolve()),ensure_ascii=False,indent=2)
    if args.save:args.save.write_text(s,encoding='utf8')
    else:print(s)

