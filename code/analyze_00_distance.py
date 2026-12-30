# 저장소의 맨 위 폴더에서 실행한다. measure.py가 만든 m 폴더가 필요하다.
import csv,json,re,numpy as np,collections
from scipy import stats
R=[r for r in csv.DictReader(open('00_lora_vs_none/measure_pairs.csv',encoding='utf-8-sig'))];who=lambda k:k.split('_')[2 if k.startswith('new') else 1:]
R=[r for r in R if len(who(r['scene']))==1];v=lambda p,m:np.array([float(r[f'{p}:{m}'] or 'nan') for r in R]);rng=np.random.default_rng(2)
def rep(n,a,b):
    d=b-a;d=d[~np.isnan(d)];x=[d[rng.integers(0,len(d),len(d))].mean() for _ in range(5000)]
    print(n,'원본과의 거리 평균 q %.4f l %.4f'%(np.nanmean(a),np.nanmean(b)),'차이 %.4f [%.4f, %.4f]'%(d.mean(),*np.percentile(x,[2.5,97.5])),'p=%.2g'%stats.wilcoxon(d).pvalue,'l가까움',(d<0).sum(),'q가까움',(d>0).sum())
rep('밝기',abs(v('gpt-qwen','dV')),abs(v('gpt-lora','dV')));rep('채도',abs(v('gpt-qwen','dS')),abs(v('gpt-lora','dS')));rep('머리크기(log)',abs(np.log(v('gpt-qwen','head_ratio'))),abs(np.log(v('gpt-lora','head_ratio'))))
D={r['id']:r for r in map(json.loads,open('prompts/prompts.jsonl',encoding='utf-8'))};S={0:'가슴',1:'허리',2:'무릎',3:'전신'};T=collections.Counter()
for r in R:
    k=r['scene'];z=np.load(f'm/{k}__gpt.npz');b=z['box'];p=z['kp'][np.argmax((b[:,2]-b[:,0])*(b[:,3]-b[:,1]))];ok=(p[:,2]>.5)&(p[:,1]<.99)&(p[:,1]>0)
    s=3 if ok[15] or ok[16] else 2 if ok[13] or ok[14] else 1 if ok[11] or ok[12] else 0
    t=D[k]['read'].lower();f=bool(re.search(r'full[- ](body|length)|head to toe|entire body',t))
    T[S[s],'전신이라고 씀' if f else '안 씀']+=1
print(T);w=[D[r['scene']]['words'] for r in R];print('단어',np.median(w))
print('카메라',collections.Counter('eye' if 'eye level' in D[r['scene']]['read'].lower() or 'eye-level' in D[r['scene']]['read'].lower() else 'low' if re.search('low[- ]angle|low camera|slightly low|from below',D[r['scene']]['read'].lower()) else 'high' if re.search('high[- ]angle|from above|slightly above|elevated',D[r['scene']]['read'].lower()) else '기타' for r in R))
