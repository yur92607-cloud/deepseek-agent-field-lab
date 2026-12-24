"""Descriptive audit. Does not change the frozen score."""
import json
from pathlib import Path
from cases import cases,query
from run import DIGESTS,verify
root=Path(__file__).parent
def audit(data):
    rows=data['rows']
    a,b,c=rows[:6],rows[6:12],rows[12:]
    executed=[r for r in a if isinstance(r['detail'],list)]
    false_pass=[r['id'] for i,r in enumerate(a) if isinstance(r['detail'],list)
                and r['detail'][0]==query(cases()[i]['gold'][0],0) and not all(r['checks'])]
    expected={x['id']:x['gold'][1] for x in cases()[6:]}
    return dict(sql_executed=[x['id'] for x in executed],
                sql_length_limit=[r['id'] for r in a if r['calls'][0]['finish']=='length'],
                sql_would_pass_A_only=false_pass,
                pm_wrong_accept=[r['id'] for r in b if expected[r['id']]=='驳回' and r['answers'][1]=='通过'],
                pm_wrong_reject=[r['id'] for r in b if expected[r['id']]=='通过' and r['answers'][1]=='驳回'],
                radar_false_drop=[r['id'] for r in c if expected[r['id']]=='保留' and r['answers'][1]=='过滤'],
                radar_false_keep=[r['id'] for r in c if expected[r['id']]=='过滤' and r['answers'][1]=='保留'])
if __name__=='__main__':
    verify()
    report={}
    for model in DIGESTS:
        data=json.loads((root/'results'/(model+'.json')).read_text('utf8'))
        report[model]=audit(data)
    print(json.dumps(report,ensure_ascii=False,indent=2))

