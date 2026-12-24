"""Post-hoc routing replay on the design set. No new inference or hold-out data."""
from pathlib import Path
import json
from cases import cases
from run import DIGESTS
root=Path(__file__).parent
def read(n):return json.loads((root/'results'/(n+'.json')).read_text(encoding='utf8'))
def evaluate():
    by_model={}
    for model in DIGESTS:
        rows=[]
        for c,b,r in zip(cases()[12:],read('baseline')['radar'],read(model)['rows'][12:],strict=True):
            assert c['id']==b['id']==r['id']
            send=b['reject'] and any(k in c['q'] for k in ('发布','开源'))
            static='过滤' if b['reject'] else '保留'
            predicted=r['answers'][1]
            rows.append(dict(id=c['id'],expected=c['gold'][1],rule=static,model=predicted,
                             send=send,hybrid=predicted if send else static))
        by_model[model]=dict(rows=rows,model_calls=sum(x['send'] for x in rows),
            correct={k:sum(x[k]==x['expected'] for x in rows) for k in ['rule','model','hybrid']})
    return by_model
if __name__=='__main__':print(json.dumps(evaluate(),ensure_ascii=False,indent=2))

