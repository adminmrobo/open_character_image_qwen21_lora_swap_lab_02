# 저장소의 맨 위 폴더에서 실행한다. measure.py가 만든 m 폴더가 필요하다.
"""가설 4: 원본이 전신인 장면에서 인물이 더 많이 커지는가. 새로 그린 그림 없이 작업 0의 측정값으로 계산한다."""
import csv,numpy as np
from scipy import stats
R=[r for r in csv.DictReader(open('00_lora_vs_none/measure_pairs.csv',encoding='utf-8-sig')) if len(r['scene'].split('_'))==(3 if r['scene'][0]=='n' else 2)];rng=np.random.default_rng(3)
def shot(k,n):
    z=np.load(f'm/{k}__{n}.npz');b=z['box'];p=z['kp'][np.argmax((b[:,2]-b[:,0])*(b[:,3]-b[:,1]))];ok=(p[:,2]>.5)&(p[:,1]<.99)&(p[:,1]>0)
    return 3 if ok[15] or ok[16] else 2 if ok[13] or ok[14] else 1 if ok[11] or ok[12] else 0
N=('가슴','허리','무릎','전신');h=np.array([float(r['qwen-lora:head_ratio']) for r in R]);s=np.array([shot(r['scene'],'gpt') for r in R])
with open('04_shot_size/size_by_shot.csv','w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['scene','원본의 화면 범위','머리 크기 비(LoRA/qwen21)']);w.writerows([r['scene'],N[a],round(b,4)] for r,a,b in zip(R,s,h))
for i,t in enumerate(N):
    v=h[s==i];x=[np.median(v[rng.integers(0,len(v),len(v))]) for _ in range(3000)];print(t,len(v),'%.3f [%.3f, %.3f]'%(np.median(v),*np.percentile(x,[2.5,97.5])),'10%% 넘게 커짐 %d%%'%(100*(v>1.1).mean()))
print('순위상관 %.3f p=%.2g'%tuple(stats.spearmanr(s,h)),'전신 대 나머지 p=%.2g'%stats.mannwhitneyu(h[s==3],h[s<3]).pvalue)
