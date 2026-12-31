# 작업 폴더에서 실행한다. qwen21(lab_01의 originals/qwen21), 2_qwen21_lora(LoRA 그림), measure.py와 같은 방법으로 잰 m 폴더가 필요하다.
"""실험 5. 결과를 보기 전에 썼다(2027-01-01). 가설, 판단 기준, 빼는 장면은 05_open_prompts/README.md 그대로."""
import csv,os,sys,numpy as np
from PIL import Image
from scipy import stats
from skimage.color import rgb2hsv,rgb2lab
OUT=sys.argv[1];M=sys.argv[2] if len(sys.argv)>2 else 'm';IMG=len(sys.argv)<3;rng=np.random.default_rng(1231);C=('haru','sia','moa','teacher');CUT={'o114','o166'}
S=sorted({f.split('_')[0] for f in os.listdir('qwen21/') if len(f.split('_'))==2}-CUT);D={'q5':'qwen21','l5':'2_qwen21_lora'}
LIMB=[(5,7),(7,9),(6,8),(8,10),(11,13),(13,15),(12,14),(14,16)]
def feat(k,n):
    f=f'{M}/{k}__{n}.npz'
    if not os.path.exists(f):sys.exit('측정값 없음: '+f)
    z=np.load(f);W,H=z['wh'];r={'mask':z['mask']};b=z['box']
    if IMG:
        im=np.asarray(Image.open(f'{D[n]}/{k}.webp').convert('RGB').resize((512,768) if H>W else (768,512) if W>H else (640,640)),float)/255;h=rgb2hsv(im);r['V'],r['S']=h[...,2].mean(),h[...,1].mean()
    if not len(b):return r
    p=z['kp'][np.argmax((b[:,2]-b[:,0])*(b[:,3]-b[:,1]))];ok=(p[:,2]>.5)&(p[:,1]<.99)&(p[:,1]>0);xy=p[:,:2]*[W,H]
    r['shot']=3 if ok[15] or ok[16] else 2 if ok[13] or ok[14] else 1 if ok[11] or ok[12] else 0
    r['ang']=[np.arctan2(*(xy[j]-xy[i])[::-1]) if ok[i] and ok[j] else np.nan for i,j in LIMB]
    if ok[[0,5,6]].all():r['head']=np.hypot(*(xy[0]-(xy[5]+xy[6])/2))/H
    if IMG and ok[[5,6,11,12]].all():
        h,w=im.shape[:2];q=p[[5,6,11,12],:2]*[w,h];x0,x1=np.sort(q[:,0])[[0,3]];y0,y1=q[:2,1].mean(),q[2:,1].mean();cx,cy=(x0+x1)/2,(y0+y1)/2;dx,dy=(x1-x0)*.3,(y1-y0)*.3
        t=im[int(max(cy-dy,0)):int(cy+dy)+1,int(max(cx-dx,0)):int(cx+dx)+1]
        if t.size>30:r['top']=np.median(rgb2lab(t).reshape(-1,3),0)
    return r
def pair(k):
    a,b=feat(k,'q5'),feat(k,'l5');r={}
    if 'head' in a and 'head' in b:r['head']=np.log(b['head']/a['head'])
    if 'shot' in a and 'shot' in b:
        r['shot']=b['shot']-a['shot'];d=[np.degrees(abs((x-y+np.pi)%(2*np.pi)-np.pi)) for x,y in zip(a['ang'],b['ang']) if x==x and y==y]
        if len(d)>1:r['limb']=np.median(d)
    if a['mask'].any() and b['mask'].any():r['iou']=(a['mask']&b['mask']).sum()/(a['mask']|b['mask']).sum()
    if 'top' in a and 'top' in b:r['top']=float(np.linalg.norm(a['top']-b['top']))
    if IMG:r['V'],r['S']=b['V']-a['V'],b['S']-a['S']
    return r
R={(s,c):pair(f'{s}_{c}') for s in S for c in C};A=lambda m:np.array([[R[s,c].get(m,np.nan) for c in C] for s in S],float)
def ci(X,f):
    """장면을 다시 뽑아 구한 95% 구간. X는 장면 x 인물."""
    return (f(X),*np.percentile([f(X[rng.integers(0,len(X),len(X))]) for _ in range(5000)],[2.5,97.5]))
H=A('head');n=~np.isnan(H);h=H[n];print('장면',len(S),'쌍',H.size,'머리 크기를 잰 쌍',n.sum(),'네 인물 모두 잰 장면',n.all(1).sum())
Z=H[n.any(1)];m=np.nanmean(Z,1)[:,None];c=ci(m,np.median);print('[5-1] 장면 평균의 중앙값 %.4f [%.4f, %.4f] = %.3f배 [%.3f, %.3f]'%(*c,*np.exp(c)),'->','지지함' if c[1]>0 else '지지하지 않음')
print('  장면 평균이 커진 장면',(m>0).sum(),'/',len(m),'  쌍으로 셈: 10%% 넘게 커짐 %d, 작아짐 %d'%((h>np.log(1.1)).sum(),(h<-np.log(1.1)).sum()))
F=H[n.all(1)];q=stats.friedmanchisquare(*F.T);med=np.median(F,0);print('[5-2] 프리드먼 검정 p=%.3g'%q.pvalue,'켄달 W=%.3f'%(q.statistic/(len(F)*3)),'->','지지함' if q.pvalue<.05 else '지지하지 않음')
for i,c_ in enumerate(C):print('  ',c_,'%.3f배 [%.3f, %.3f]'%tuple(np.exp(ci(F[:,[i]],np.median))))
g=ci(F,lambda X:np.ptp(np.median(X,0)));print('   가장 큰 인물과 작은 인물의 비 %.3f [%.3f, %.3f]'%tuple(np.exp(g)))
for i in range(4):
    for j in range(i):print('   ',C[j],C[i],'p=%.2g'%stats.wilcoxon(F[:,i]-F[:,j]).pvalue,end=' ')
print('\n[탐색용]');s=A('shot');s=s[~np.isnan(s)];print('화면 범위 같음 %d 가까워짐 %d 멀어짐 %d'%((s==0).sum(),(s<0).sum(),(s>0).sum()))
for k,f in(('limb',np.nanmedian),('iou',np.nanmean),('top',np.nanmedian),('V',np.nanmean),('S',np.nanmean)):
    X=A(k)
    if not np.isnan(X).all():print(k,'%.3f [%.3f, %.3f]'%ci(X,f),'n',(~np.isnan(X)).sum())
K=('head','shot','limb','iou','top','V','S')
with open(OUT,'w',encoding='utf-8-sig',newline='') as f:w=csv.writer(f);w.writerow(['파일','머리 크기 비의 로그','화면 범위 변화','팔다리 방향 차이','윤곽 겹침','윗옷 색 차이','밝기 변화','채도 변화']);[w.writerow([f'{s}_{c}']+[round(float(R[s,c][k]),4) if k in R[s,c] else '' for k in K]) for s in S for c in C]
