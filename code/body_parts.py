# 저장소의 맨 위 폴더에서 실행한다: python code/body_parts.py <실험 0 측정값 폴더> <실험 5 측정값 폴더>
"""실험 0과 5의 결과를 본 뒤, 몸의 어느 부위가 커졌는지 다시 잰 탐색용 계산(2027-01-01). 길이는 모두 그림 높이로 나눈 값의 비."""
import sys
import numpy as np,os,csv,collections
from scipy import stats
rng=np.random.default_rng(7)
def L(f):
    z=np.load(f);b=z['box']
    if not len(b):return None
    a=(b[:,2]-b[:,0])*(b[:,3]-b[:,1]);i=int(np.argmax(a));p=z['kp'][i].astype(float);W,H=z['wh'];xy=p[:,:2]*[W,H]/H;c=p[:,2].copy();c[(p[:,1]>=.99)|(p[:,1]<=0)]=0
    d=lambda i,j:np.hypot(*(xy[i]-xy[j])) if c[i]>.5 and c[j]>.5 else np.nan
    m=lambda i,j:(xy[i]+xy[j])/2 if min(c[i],c[j])>.5 else np.full(2,np.nan)
    t=np.hypot(*(m(5,6)-m(11,12)));n=np.hypot(*(xy[0]-m(5,6))) if c[0]>.5 else np.nan
    return dict(nose_sh=n,eyes=d(1,2),ears=d(3,4),shoulder=d(5,6),torso=t,arm=np.nanmean([d(5,7),d(6,8)]) if max(min(c[5],c[7]),min(c[6],c[8]))>.5 else np.nan,thigh=np.nanmean([d(11,13),d(12,14)]) if max(min(c[11],c[13]),min(c[12],c[14]))>.5 else np.nan,
      boxh=b[i,3]-b[i,1],mask=np.sqrt(z['mask'].mean()) if z['mask'].any() else np.nan,nbox=(a>.05).sum(),ybox=b[i,1],full=c[15]>.5 or c[16]>.5)
def boot(v,c):
    v=np.array(v);g=[v[np.array(i)] for i in c.values()];s=np.array([np.nanmean(x) if np.isfinite(x).any() else np.nan for x in g]);s=s[np.isfinite(s)]
    return np.exp([np.median(s),*np.percentile([np.median(s[rng.integers(0,len(s),len(s))]) for _ in range(2000)],[2.5,97.5])]),len(s),(s>0).mean()

for nm,d,A,B in(('실험 0',sys.argv[1],'qwen','lora'),('실험 5',sys.argv[2],'q5','l5')):
    K=sorted(f.split('__')[0] for f in os.listdir(d) if f.endswith(f'__{A}.npz'));K=[k for k in K if len([x for x in k.split('_') if x in('haru','sia','moa','teacher')])==1]
    a=[L(f'{d}/{k}__{A}.npz') for k in K];b=[L(f'{d}/{k}__{B}.npz') for k in K];C=collections.defaultdict(list)
    for i,k in enumerate(K):C[k.split('_')[0] if nm=='실험 5' else k].append(i)
    print(nm,len(K),'쌍')
    for m,t in(('eyes','두 눈 사이'),('nose_sh','코~어깨'),('shoulder','어깨너비'),('torso','몸통 길이'),('thigh','허벅지 길이')):
        r,n,s=boot([np.log(y[m]/x[m]) for x,y in zip(a,b)],C);print('  %s %.3f [%.3f, %.3f] 장면 %d, 커진 비율 %.0f%%'%(t,*r,n,100*s))
