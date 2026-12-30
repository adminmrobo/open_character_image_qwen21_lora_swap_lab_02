# 저장소의 맨 위 폴더에서 실행한다. measure.py가 만든 m 폴더가 필요하다.
"""가설 1(세기)과 가설 2(시드). 결과가 나오기 전에 썼다. 판단 기준은 01_strength, 02_seed 의 README 그대로."""
import csv,os,sys,numpy as np
from scipy import stats
M=sys.argv[1] if len(sys.argv)>1 else 'm';OUT=sys.argv[2] if len(sys.argv)>2 else '.';rng=np.random.default_rng(1231)
K=[l.strip() for l in open('data/scenes_50.txt',encoding='utf-8') if l.strip()]
def head(k,n):
    """가장 크게 잡힌 사람의 코에서 어깨 중심까지 길이 / 그림 높이의 로그. 실험 0과 같은 정의."""
    f=f'{M}/{k}__{n}.npz'
    if not os.path.exists(f):sys.exit('측정값 없음: '+f)
    z=np.load(f);W,H=z['wh'];b=z['box']
    if not len(b):return np.nan
    p=z['kp'][np.argmax((b[:,2]-b[:,0])*(b[:,3]-b[:,1]))];ok=(p[:,2]>.5)&(p[:,1]<.99)&(p[:,1]>0)
    if not(ok[0] and ok[5] and ok[6]):return np.nan
    xy=p[:,:2]*[W,H];return np.log(np.hypot(*(xy[0]-(xy[5]+xy[6])/2))/H)
def ci(v,f=np.mean):v=np.asarray(v,float);return (f(v),*np.percentile([f(v[rng.integers(0,len(v),len(v))]) for _ in range(10000)],[2.5,97.5]))
def save(p,head_,rows):
    p=os.path.join(OUT,p);os.makedirs(os.path.dirname(p),exist_ok=True)
    with open(p,'w',encoding='utf-8-sig',newline='') as f:w=csv.writer(f);w.writerow(head_);w.writerows(rows)
verdict=lambda lo,ok=True:'지지함' if lo>0 and ok else '지지하지 않음'
S=np.array([0,.25,.5,.75,1.]);H=np.array([[head(k,n) for n in('qwen','s025','s050','s075','lora')] for k in K]);ok=~np.isnan(H).any(1);X=H[ok]-H[ok][:,:1]
b=np.array([np.polyfit(S,x,1)[0] for x in X]);c=ci(b,np.median)
print('[가설 1] 다섯 그림 모두 잰 장면',ok.sum(),'뺀 장면',[k for k,o in zip(K,ok) if not o]);print('  기울기의 중앙값 %.4f [%.4f, %.4f]'%c,'->',verdict(c[1]))
e=ci([np.polyfit(S[1:4],x[1:4],1)[0] for x in X],np.median);print('  엄격한 기준: 새 그림 0.25, 0.5, 0.75만의 기울기 %.4f [%.4f, %.4f]'%e,'->',verdict(e[1]))
m=np.median(X,0)
for i,s in enumerate(S[1:],1):print('  세기 %.2f 머리 크기 비 %.3f [%.3f, %.3f]'%(s,*np.exp(ci(X[:,i],np.median))),'커진 장면 %d/%d'%((X[:,i]>0).sum(),len(X)))
print('  중앙값이 세기 순서대로 커짐:',bool((np.diff(m)>0).all()))
save('01_strength/size_by_strength.csv',['scene']+[f'세기 {s}' for s in S]+['기울기'],[[k,*np.round(np.exp(x),4),round(t,4)] for k,x,t in zip(np.array(K)[ok],X,b)])
Q=np.array([[head(k,n) for n in('qwen','q1','q2')] for k in K]);L=np.array([[head(k,n) for n in('lora','l1','l2')] for k in K]);ok=~np.isnan(Q).any(1)&~np.isnan(L).any(1);Q,L=Q[ok],L[ok]
a=np.abs(L-Q).mean(1);s=np.mean([np.abs(Q[:,i]-Q[:,j]) for i,j in((0,1),(0,2),(1,2))],0);c=ci(a-s)
print('[가설 2] 여섯 그림 모두 잰 장면',ok.sum(),'뺀 장면',[k for k,o in zip(K,ok) if not o]);print('  LoRA의 변화 평균 %.4f, 시드의 변화 평균 %.4f'%(a.mean(),s.mean()));print('  차이의 평균 %.4f [%.4f, %.4f]'%c,'->',verdict(c[1]))
e=ci(np.abs(L-Q)[:,1:].mean(1)-np.abs(Q[:,1]-Q[:,2]));print('  엄격한 기준: 새 시드 두 개만 %.4f [%.4f, %.4f]'%e,'->',verdict(e[1]))
print('  함께 볼 것(가설 2와 따로): 같은 시드 안에서 LoRA / qwen21')
for i,t in enumerate(('실험 0의 시드','새 시드 1','새 시드 2')):d=(L-Q)[:,i];print('   ',t,'%.3f [%.3f, %.3f]'%tuple(np.exp(ci(d,np.median))),'커짐 %d 작아짐 %d'%((d>0).sum(),(d<0).sum()),'부호 검정 p=%.2g'%stats.binomtest(int((d>0).sum()),int((d!=0).sum())).pvalue)
save('02_seed/size_by_seed.csv',['scene','시드0 비','시드1 비','시드2 비','LoRA의 변화','시드의 변화'],[[k,*np.round(np.exp(x),4),round(u,4),round(v,4)] for k,x,u,v in zip(np.array(K)[ok],L-Q,a,s)])
