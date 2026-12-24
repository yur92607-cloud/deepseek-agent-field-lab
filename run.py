"""Local CPU inference. No credentials or external requests."""
import argparse, time, hashlib, json, statistics, sys
from pathlib import Path
from cases import cases, score, SCHEMA, query

DIGESTS = {'deepseek-r1':'aabd4debf0c8f08881923f2c25fc0fdeed24435271c2b3e92c4af36704040dbc',
           'qwen2.5':'183715c435899236895da3869489cc30ac241476b4971a20285b1a462818a5b4'}
ROOT=Path(__file__).parent
TYPES={'S':'智能问数','P':'需求评审','R':'AI 情报'}

def prompt(c,prev):
    q=c['q']
    if c['id'].startswith('S'):
        return SCHEMA+'\n需求：'+q+'\nSQL：',r'root ::= "SELECT " [^;\n\r]+ ";"'
    a,b=c['options']
    if c['id'].startswith('P'):
        if not prev:
            return (f'你是需求分析师。根据业务规则选择正确的需求口径，只答 A 或 B。\n规则：{q}\nA：{a}\nB：{b}\n正确选项：',
                    'root ::= "A" | "B"')
        scope=a if prev[0]=='A' else b
        return (f'你是产品评审员。业务规则优先于需求分析师的意见。方案满足规则则通过，否则驳回。只答通过或驳回。\n业务规则：{q}\n分析师选择：{scope}\n待评方案：{c["draft"]}\n结论：',
                'root ::= "通过" | "驳回"')
    return (f'你是 AI 行业情报编辑。给新闻分类、筛选，再选一句原文作摘要。分类仅选玩法创新（新产品或技术）、商业模式（价格等）、社区活动、其他。保留 AI 相关发布、价格变化和开发者活动。过滤招人广告和电竞赛果。无论去留都选择最能概括事件的原句 A 或 B。\nA：{a}\nB：{b}\n请输出 类别|保留或过滤|摘要选项：',
            'root ::= ("玩法创新" | "商业模式" | "社区活动" | "其他") "|" ("保留" | "过滤") "|" ("A" | "B")')

def wrap(model,p):
    if model=='deepseek-r1':
        return '<｜User｜>'+p+'<｜Assistant｜>'
    return '<|im_start|>user\n'+p+'<|im_end|>\n<|im_start|>assistant\n'

def summary(rows):
    result={}
    for k in ('S','P','R','all'):
        sample=[r for r in rows if k=='all' or r['id'].startswith(k)]
        result[k]=dict(n=len(sample),passed=sum(all(r['checks']) for r in sample),
                       ms=round(statistics.median(r['ms'] for r in sample),1),
                       total_ms=round(sum(r['ms'] for r in sample),1),
                       tokens=sum(sum(t['out'] for t in r['calls']) for r in sample))
        if k!='all':result[k]['parts']=[sum(x) for x in zip(*(r['checks'] for r in sample))]
    return result

def run(model,path,dest):
    import llama_cpp
    from llama_cpp import Llama,LlamaGrammar
    with path.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=DIGESTS[model]:
            raise ValueError('模型摘要不符，请核对版本')
    llm=Llama(model_path=str(path),n_ctx=1024,n_threads=4,n_threads_batch=4,n_gpu_layers=0,verbose=False,seed=42)
    def infer(p,g):
        grammar=LlamaGrammar.from_string(g,verbose=False)
        tokens=llm.tokenize(wrap(model,p).encode(),add_bos=True,special=True)
        llm.reset()
        start=time.perf_counter()
        r=llm(tokens,temperature=0,repeat_penalty=1.0,max_tokens=160,grammar=grammar,seed=42)
        ms=round((time.perf_counter()-start)*1000,1)
        return dict(answer=r['choices'][0]['text'].strip(),ms=ms,inp=r['usage']['prompt_tokens'],
                    out=r['usage']['completion_tokens'],finish=r['choices'][0]['finish_reason'])
    infer('选 A 或 B。','root ::= "A" | "B"')
    rows=[]
    for c in cases():
        answers=[];calls=[]
        for _ in range(2 if c['id'][0]=='P' else 1):
            r=infer(*prompt(c,answers))
            answers.extend(r['answer'].split('|') if c['id'][0]=='R' else [r['answer']])
            calls.append(r)
        checks,detail=score(c,answers)
        row=dict(id=c['id'],answers=answers,calls=calls,ms=round(sum(r['ms'] for r in calls),1),checks=checks,detail=detail)
        rows.append(row)
        print(model,c['id'],row['ms'],answers,checks,flush=True)
    out=dict(model=model,sha256=DIGESTS[model],runtime=llama_cpp.__version__,rows=rows,summary=summary(rows))
    dest.mkdir(parents=True,exist_ok=True)
    (dest/(model+'.json')).write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
    print(out['summary'])

def verify():
    for model in DIGESTS:
        data=json.loads((ROOT/'results'/(model+'.json')).read_text(encoding='utf8'))
        assert data['sha256']==DIGESTS[model] and data['model']==model
        for c,r in zip(cases(),data['rows'],strict=True):
            assert c['id']==r['id']
            assert (r['checks'],r['detail'])==score(c,r['answers'])
            assert r['answers']==([a['answer'] for a in r['calls']] if r['id'][0]!='R' else r['calls'][0]['answer'].split('|'))
            assert r['ms']==round(sum(a['ms'] for a in r['calls']),1)
        assert summary(data['rows'])==data['summary']
        print(model,data['summary'])

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--model',choices=DIGESTS)
    ap.add_argument('--gguf',type=Path)
    ap.add_argument('--dest',type=Path,default=ROOT/'rerun')
    args=ap.parse_args()
    if args.model and args.gguf:run(args.model,args.gguf,args.dest)
    elif args.model or args.gguf:ap.error('需同时提供 --model 和 --gguf')
    else:verify()
