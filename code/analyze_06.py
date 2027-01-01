# 저장소의 맨 위 폴더에서 실행한다: python code/analyze_06.py <측정값 폴더> <저장할 csv>
"""실험 6. 그림을 그리기 전에 썼다(2027-01-01). 가설과 판단 기준은 06_head_ratio/README.md 그대로. 측정값은 measure.py와 같은 방법으로 잰 것."""
import csv,json,os,sys,numpy as np
M,OUT=sys.argv[1:3];rng=np.random.default_rng(606);S=json.load(open('data/scenes_06.json',encoding='utf-8'))
def body(k,n):
    f=f'{M}/{k}__{n}.npz'
    if not os.path.exists(f):sys.exit('측정값 없음: '+f)
    z=np.load(f);b=z['box']
    if not len(b):return None
    p=z['kp'][np.argmax((b[:,2]-b[:,0])*(b[:,3]-b[:,1]))].astype(float);W,H=z['wh'];ok=(p[:,2]>.5)&(p[:,1]<.99)&(p[:,1]>0);xy=p[:,:2]*[W,H]/H
    if not ok[[0,1,2,5,6,11,12,13,14,15,16]].all():return None
    d=lambda a,b:np.hypot(*(a-b));s,h=(xy[5]+xy[6])/2,(xy[11]+xy[12])/2
    L=d(s,h)+np.mean([d(xy[i],xy[i+2])+d(xy[i+2],xy[i+4]) for i in(11,12)]);return np.log([d(xy[0],s)/L,d(xy[1],xy[2])/L,L,d(xy[5],xy[6])/L])
R=[(s['id'],s['who'],body(s['id'],'q6'),body(s['id'],'l6')) for s in S];G=[r for r in R if r[2] is not None and r[3] is not None];V=np.array([r[3]-r[2] for r in G])
def ci(v,q=(2.5,97.5)):return (np.median(v),*np.percentile([np.median(v[rng.integers(0,len(v),len(v))]) for _ in range(10000)],q))
print('장면',len(R),'두 그림 모두 잰 장면',len(G),'못 잰 장면',[r[0] for r in R if r[2] is None or r[3] is None])
C=[ci(V[:,i]) for i in range(4)]
for n,c,i in zip(('코~어깨/몸 길이','두 눈 사이/몸 길이','몸 길이','어깨너비/몸 길이(탐색용)'),C,range(4)):print(n,'%.3f배 [%.3f, %.3f]'%tuple(np.exp(c)),'커진 장면 %d/%d'%((V[:,i]>0).sum(),len(V)))
e=ci(V[:,2],(5,95));few=len(G)<70;n=int(C[0][1]>0)+int(C[1][1]>0)
print('[6-1]','판정 보류(70장면 미만)' if few else ('지지하지 않음','일부만 지지함','지지함')[n])
print('[6-2] 몸 길이의 90%% 구간 %.3f ~ %.3f ->'%tuple(np.exp(e[1:])),'판정 보류(70장면 미만)' if few else '지지함' if e[1]>np.log(.95) and e[2]<np.log(1.05) else '지지하지 않음')
for c in('haru','sia','moa','teacher'):
    v=V[[r[1]==c for r in G]]
    if len(v):print('  ',c,len(v),'코 %.3f 눈 %.3f 몸 %.3f'%tuple(np.exp(np.median(v[:,:3],0))))
with open(OUT,'w',encoding='utf-8-sig',newline='') as f:w=csv.writer(f);w.writerow(['장면','코~어깨/몸 비의 변화(로그)','눈 사이/몸 비의 변화(로그)','몸 길이 변화(로그)','어깨/몸 비의 변화(로그)']);[w.writerow([r[0],*np.round(v,4)]) for r,v in zip(G,V)]
