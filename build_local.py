"""Generate a self-contained replay page from the experiment files."""
from pathlib import Path
import json
from cases import cases,score
from replay import evaluate
from run import DIGESTS,verify

root=Path(__file__).parent
def read(n):
    return json.loads((root/'results'/(n+'.json')).read_text(encoding='utf8'))

def build():
    models=[read(m) for m in DIGESTS if (root/'results'/(m+'.json')).is_file()]
    if len(models)==2:verify()
    data=dict(replay=evaluate() if len(models)==2 else {},cases=cases(),baseline=read('baseline'),models=models,report=(root/'docs/local.pdf').exists())
    for c in data['cases'][:6]:
        c['rows']=score(c,c['gold'])[1]
    html=(root/'local_template.html').read_text(encoding='utf8')
    html=html.replace('report.pdf','local.pdf').replace('/*DATA*/null',json.dumps(data,ensure_ascii=False).replace('</','<\\/'))
    (root/'docs').mkdir(exist_ok=True)
    (root/'docs/local.html').write_text(html,encoding='utf8')

if __name__=='__main__':build()

