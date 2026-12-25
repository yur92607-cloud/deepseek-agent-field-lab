"""Build the web study. The original local study is available with --local."""
import sys,json
from cases import cases,score
from web_eval import ROOT,IN,OUT,results,prompts

def build():
    raw=json.loads(IN.read_text('utf8'))
    scores=results()
    assert scores==json.loads(OUT.read_text('utf8')), 'Re-run web_eval.py'
    assert prompts(raw['normal'])==json.loads((ROOT/'web_prompts.json').read_text('utf8'))
    data=dict(models=[dict(**scores[k],name=name,raw=raw[k]) for k,name in
              [('normal','普通模式'),('deep','深度思考')]],cases=cases(),
              baseline=json.loads((ROOT/'results/baseline.json').read_text('utf8')),report=True)
    for c in data['cases'][:6]:
        c['rows']=score(c,c['gold'])[1]
    html=(ROOT/'template.html').read_text('utf8')
    html=html.replace('/*DATA*/null',json.dumps(data,ensure_ascii=False).replace('</','<\\/'))
    (ROOT/'docs').mkdir(exist_ok=True)
    (ROOT/'docs/pilot.html').write_text(html,encoding='utf8')
if __name__=='__main__':
    if '--local' in sys.argv:
        from build_local import build as local
        local()
    else:build()
