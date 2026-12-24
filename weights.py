"""Optional. Download the pinned Ollama model blobs (approximately 2.1 GB total)."""
from urllib.request import Request, urlopen
import argparse,hashlib,shutil,time
from pathlib import Path
from run import DIGESTS

def fetch(model,folder):
    target=folder/(model+'.gguf')
    expected=DIGESTS[model]
    if target.exists():
        with target.open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest()==expected:
                return
        raise FileExistsError(f'Existing file differs: {target}')
    temp=target.with_suffix('.gguf.part')
    url=f'https://registry.ollama.ai/v2/library/{model}/blobs/sha256:{expected}'
    for i in range(5):
        start=temp.stat().st_size if temp.exists() else 0
        try:
            with urlopen(Request(url,headers={'Range':f'bytes={start}-'}),timeout=90) as r:
                with temp.open('ab' if r.status==206 else 'wb') as f:
                    shutil.copyfileobj(r,f,256*1024)
            with temp.open('rb') as f:
                if hashlib.file_digest(f,'sha256').hexdigest()==expected:
                    temp.rename(target)
                    print('Verified',target)
                    return
        except OSError:
            if i==4:raise
            time.sleep(2**i)
    raise ValueError('Incomplete or incorrect model file')

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('folder',type=Path)
    args=ap.parse_args()
    args.folder.mkdir(exist_ok=True,parents=True)
    for model in DIGESTS:fetch(model,args.folder)

