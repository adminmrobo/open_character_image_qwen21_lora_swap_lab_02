# 저장소의 맨 위 폴더에서 실행한다. measure.py가 만든 m 폴더가 필요하다.
"""가설 3(글과 그림). 본 실험 전에 썼다. 주 지표와 판단 기준은 03_text_vs_picture/README.md 그대로. 보조 지표는 다섯 장면 시험을 본 뒤 더했다."""
import csv,os,sys,numpy as np
from PIL import Image
from scipy import stats
from skimage.metrics import structural_similarity as ssim
M=sys.argv[1] if len(sys.argv)>1 else 'm';OUT=sys.argv[2] if len(sys.argv)>2 else '.';IMG=len(sys.argv)<2;rng=np.random.default_rng(1231)
D={'gpt':'originals_gpt','qwen':'00_lora_vs_none/qwen21','lora':'00_lora_vs_none/qwen21_lora','pq':'03_text_vs_picture/picture_qwen21','pl':'03_text_vs_picture/picture_lora'};N=('qwen','lora','pq','pl')
K=[k for k in sorted(f[:-5] for f in os.listdir('00_lora_vs_none/qwen21')) if len(k.split('_'))==(3 if k[0]=='n' else 2)]
LIMB=[(5,7),(7,9),(6,8),(8,10),(11,13),(13,15),(12,14),(14,16)]
def feat(k,n):
    f=f'{M}/{k}__{n}.npz'
    if not os.path.exists(f):sys.exit('측정값 없음: '+f)
    z=np.load(f);b=z['box']
    if not len(b):return None
    p=z['kp'][np.argmax((b[:,2]-b[:,0])*(b[:,3]-b[:,1]))];ok=(p[:,2]>.5)&(p[:,1]<.99)&(p[:,1]>0);return p[:,:2]*z['wh'],ok,z['wh']
def limb(a,b):
    d=[]
    for i,j in LIMB:
        if a[1][i] and a[1][j] and b[1][i] and b[1][j]:t=[np.arctan2(*(q[0][j]-q[0][i])[::-1]) for q in(a,b)];d.append(np.degrees(abs((t[0]-t[1]+np.pi)%(2*np.pi)-np.pi)))
    return np.median(d) if len(d)>=2 else np.nan
def face(q):
    """고개 기울기(두 눈을 이은 선의 각도)와 좌우로 돌린 정도(코가 두 눈의 가운데에서 벗어난 거리 / 눈 사이 거리)"""
    if q is None or not q[1][:3].all():return np.nan,np.nan
    e=q[0][1]-q[0][2];w=np.hypot(*e);u=e/w;return np.degrees(np.arctan2(e[1],e[0])),float((q[0][0]-(q[0][1]+q[0][2])/2)@u/w)
def part(k,n,G):
    """원본의 머리 자리와 몸통 자리를 같은 위치에서 잘라 SSIM. 그림을 넣은 두 조건 사이에서만 견준다."""
    xy,ok,(W,H)=G;a,b=[Image.open(f'{D[i]}/{k}.webp').convert('RGB').resize((int(W),int(H))) for i in('gpt',n)];o=[]
    if ok[[0,5,6]].all():
        m=(xy[5]+xy[6])/2;r=np.hypot(*(xy[0]-m));o.append((xy[0][0]-r,xy[0][1]-r,xy[0][0]+r,xy[0][1]+r*.8))
    else:o.append(None)
    if ok[[5,6,11,12]].all():t=xy[[5,6,11,12]];o.append((*t.min(0),*t.max(0)))
    else:o.append(None)
    R=[]
    for c in o:
        if c is None:R.append(np.nan);continue
        c=[int(max(0,c[0])),int(max(0,c[1])),int(min(W,c[2])),int(min(H,c[3]))]
        R.append(ssim(*[np.asarray(i.crop(c).resize((256,256))) for i in(a,b)],channel_axis=2,data_range=255) if min(c[2]-c[0],c[3]-c[1])>20 else np.nan)
    return R
def ci(v,f=np.mean):v=np.asarray(v,float);return (f(v),*np.percentile([f(v[rng.integers(0,len(v),len(v))]) for _ in range(10000)],[2.5,97.5]))
T={};bad=0
for k in K:
    g=feat(k,'gpt');A=[feat(k,n) for n in N];r={'limb':[limb(g,q) if g is not None and q is not None else np.nan for q in A]};fg=face(g);fq=[face(q) for q in A]
    r['roll']=[abs((q[0]-fg[0]+180)%360-180) for q in fq];r['turn']=[abs(q[1]-fg[1]) for q in fq]
    if IMG and g is not None:x=[part(k,n,g) for n in('pq','pl')];r['face_ssim']=[np.nan]*2+[q[0] for q in x];r['body_ssim']=[np.nan]*2+[q[1] for q in x]
    T[k]=r
X=np.array([T[k]['limb'] for k in K]);ok=~np.isnan(X).any(1);X=X[ok]
way=(X[:,0]+X[:,1]-X[:,2]-X[:,3])/2;lo=(X[:,1]+X[:,3]-X[:,0]-X[:,2])/2;d=ci(np.abs(way)-np.abs(lo));w=ci(way)
print('[가설 3] 네 조건 모두 잰 장면',ok.sum(),'/',len(K));print('  원본과의 팔다리 방향 차이 중앙값(도)',dict(zip(('글','글+LoRA','그림','그림+LoRA'),(float(v) for v in np.round(np.median(X,0),1)))))
print('  |넣는 방식의 효과| - |LoRA의 효과| 평균 %.2f [%.2f, %.2f]'%d);print('  그림을 넣은 쪽이 가까운 정도 평균 %.2f [%.2f, %.2f]'%w);print('  ->','지지함' if d[1]>0 and w[1]>0 else '지지하지 않음')
print('[보조] 탐색용. 가설 3의 판단에는 쓰지 않는다')
for m,t in(('limb','팔다리 방향(도)'),('roll','고개 기울기(도)'),('turn','고개 돌림'),('face_ssim','머리 자리 SSIM'),('body_ssim','몸통 자리 SSIM')):
    if m not in T[K[0]]:continue
    Y=np.array([T[k].get(m,[np.nan]*4) for k in K])
    for i,j,nm in((0,1,'글'),(2,3,'그림으')):
        y=Y[:,[i,j]];y=y[~np.isnan(y).any(1)]
        if len(y)<10:continue
        e=y[:,1]-y[:,0];print('  %s, %s로 줄 때: LoRA 없음 %.3f, 있음 %.3f, 차이 평균 %.3f [%.3f, %.3f] n%d'%(t,nm,*np.median(y,0),*ci(e),len(y)),'p=%.2g'%(stats.wilcoxon(e).pvalue if (e!=0).any() else 1))
p=os.path.join(OUT,'03_text_vs_picture/measure_four.csv');os.makedirs(os.path.dirname(p),exist_ok=True);C=[m for m in T[K[0]]]
with open(p,'w',encoding='utf-8-sig',newline='') as f:
    q=csv.writer(f);q.writerow(['scene']+[f'{m}:{n}' for m in C for n in N]);[q.writerow([k]+['' if v!=v else round(float(v),4) for m in C for v in T[k].get(m,[np.nan]*4)]) for k in K]
