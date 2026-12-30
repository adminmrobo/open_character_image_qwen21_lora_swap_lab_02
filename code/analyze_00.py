# 저장소의 맨 위 폴더에서 실행한다. measure.py가 만든 m 폴더가 필요하다.
import os,json,csv,numpy as np
from PIL import Image
from scipy import stats
from skimage.metrics import structural_similarity as ssim
from skimage.color import rgb2lab,rgb2hsv
D={'gpt':'originals_gpt','qwen':'00_lora_vs_none/qwen21','lora':'00_lora_vs_none/qwen21_lora'}
K=sorted(f[:-5] for f in os.listdir('00_lora_vs_none/qwen21'));who=lambda k:k.split('_')[2 if k.startswith('new') else 1:]
LIMB=[(5,7),(7,9),(6,8),(8,10),(11,13),(13,15),(12,14),(14,16)]
def feat(k,n):
    z=np.load(f'm/{k}__{n}.npz');W,H=z['wh'];im=np.asarray(Image.open(f'{D[n]}/{k}.webp').convert('RGB').resize((512,768) if H>W else (768,512) if W>H else (640,640)),float)/255
    f={'mask':z['mask'],'im':(im*255).astype(np.uint8)};hs=rgb2hsv(im);f['V']=hs[...,2].mean();f['S']=hs[...,1].mean()
    if len(z['box']):
        b=z['box'];i=np.argmax((b[:,2]-b[:,0])*(b[:,3]-b[:,1]));p=z['kp'][i];ok=(p[:,2]>.5)&(p[:,1]<.99)&(p[:,1]>0);xy=p[:,:2]*[W,H]
        f['shot']=3 if ok[15] or ok[16] else 2 if ok[13] or ok[14] else 1 if ok[11] or ok[12] else 0
        f['ang']=[np.arctan2(*(xy[b_]-xy[a])[::-1]) if ok[a] and ok[b_] else np.nan for a,b_ in LIMB]
        if ok[5] and ok[6]:
            m=(xy[5]+xy[6])/2
            if ok[0]:f['head']=np.hypot(*(xy[0]-m))/H
            f['cx']=m[0]/W
            if ok[11] and ok[12]:
                h,w=im.shape[:2];q=p[[5,6,11,12],:2]*[w,h];x0,x1=np.sort(q[:,0])[[0,3]];y0,y1=q[:2,1].mean(),q[2:,1].mean();cx,cy=(x0+x1)/2,(y0+y1)/2;dx,dy=(x1-x0)*.3,(y1-y0)*.3
                r=im[int(max(cy-dy,0)):int(cy+dy)+1,int(max(cx-dx,0)):int(cx+dx)+1]
                if r.size>30:f['top']=np.median(rgb2lab(r).reshape(-1,3),0)
    return f
F={(k,n):feat(k,n) for k in K for n in D}
def cmp(a,b):
    r={}
    if 'shot' in a and 'shot' in b:
        r['shot_same']=float(a['shot']==b['shot']);r['shot_diff']=b['shot']-a['shot']
        d=[np.degrees(abs((x-y+np.pi)%(2*np.pi)-np.pi)) for x,y in zip(a['ang'],b['ang']) if x==x and y==y]
        if len(d)>=2:r['limb']=np.median(d)
    if 'head' in a and 'head' in b:r['head_ratio']=b['head']/a['head']
    if 'cx' in a and 'cx' in b:r['cx']=abs(a['cx']-b['cx'])
    if 'top' in a and 'top' in b:r['top_color']=float(np.linalg.norm(a['top']-b['top']))
    if a['mask'].any() and b['mask'].any():r['iou']=(a['mask']&b['mask']).sum()/(a['mask']|b['mask']).sum()
    r['ssim']=ssim(a['im'],b['im'],channel_axis=2,data_range=255) if a['im'].shape==b['im'].shape else np.nan
    r['dV']=b['V']-a['V'];r['dS']=b['S']-a['S'];return r
one=[k for k in K if len(who(k))==1];R={k:{p:cmp(F[k,p[0]],F[k,p[1]]) for p in(('gpt','qwen'),('gpt','lora'),('qwen','lora'))} for k in K}
rng=np.random.default_rng(1);per=np.roll(rng.permutation(one),1);o=list(rng.permutation(one));sh=dict(zip(o,o[1:]+o[:1]))
B={k:{p:cmp(F[k,'gpt'],F[sh[k],p]) for p in('qwen','lora')} for k in one}
def ci(v,f=np.mean):
    v=np.asarray(v,float);v=v[~np.isnan(v)];x=[f(v[rng.integers(0,len(v),len(v))]) for _ in range(3000)];return f(v),*np.percentile(x,[2.5,97.5]),len(v)
g=lambda k,p,m:R[k][p].get(m,np.nan);out={}
print('한 사람',len(one));print('== GPT 원본과의 일치 (qwen | lora | 짝 차이 lora-qwen | p | 다른 장면끼리)')
for m,f in(('shot_same',np.mean),('limb',np.median),('iou',np.mean),('cx',np.median),('top_color',np.median),('ssim',np.mean)):
    a=np.array([g(k,('gpt','qwen'),m) for k in one]);b=np.array([g(k,('gpt','lora'),m) for k in one]);ok=~np.isnan(a)&~np.isnan(b);d=b[ok]-a[ok]
    p=stats.binomtest(int((d>0).sum()),int((d!=0).sum())).pvalue if m=='shot_same' else stats.wilcoxon(d).pvalue
    bl=[f([x for x in(B[k][q].get(m,np.nan) for k in one) if x==x]) for q in('qwen','lora')]
    print(m,'n',ok.sum(),*['%.3f [%.3f, %.3f]'%ci(v,f)[:3] for v in(a[ok],b[ok])],'차이평균 %.3f [%.3f, %.3f]'%ci(d)[:3],'p=%.2g'%p,'lora나음 %d 나쁨 %d'%(((d>0) if m in('shot_same','iou','ssim') else (d<0)).sum(),((d<0) if m in('shot_same','iou','ssim') else (d>0)).sum()),'기준',np.round(bl,3))
print('== 화면 범위 분포(가슴,허리,무릎,전신)');
for n in D:print(n,np.bincount([F[k,n]['shot'] for k in one if 'shot' in F[k,n]],minlength=4),'인물없음',sum('shot' not in F[k,n] for k in one))
print('== 크기·색');
for p in R[K[0]]:
    h=np.array([g(k,p,'head_ratio') for k in one]);h=h[~np.isnan(h)];s=np.array([g(k,p,'shot_diff') for k in one]);s=s[~np.isnan(s)]
    print(p,'머리크기비 %.3f [%.3f, %.3f] n%d'%ci(h,np.median),'10%%이상 커짐 %d 작아짐 %d'%((h>1.1).sum(),(h<1/1.1).sum()),'p=%.2g'%stats.wilcoxon(np.log(h)).pvalue,'가까워짐 %d 같음 %d 멀어짐 %d'%((s<0).sum(),(s==0).sum(),(s>0).sum()),*['%s %.3f [%.3f, %.3f]'%(m,*ci([g(k,p,m) for k in one])[:3]) for m in('dV','dS')])
p=('qwen','lora');print('== qwen과 lora');
for m,f in(('shot_same',np.mean),('limb',np.median),('iou',np.mean),('cx',np.median),('top_color',np.median),('ssim',np.mean)):print(m,'%.3f [%.3f, %.3f] n%d'%ci([g(k,p,m) for k in one],f))
print('== 인물별');
for c in('haru','sia','moa','teacher'):
    kk=[k for k in one if who(k)==[c]];print(c,len(kk),'샷 q %.2f l %.2f'%tuple(np.nanmean([g(k,('gpt',n),'shot_same') for k in kk]) for n in('qwen','lora')),'팔다리 q %.1f l %.1f'%tuple(np.nanmedian([g(k,('gpt',n),'limb') for k in kk]) for n in('qwen','lora')),'머리비 l/q %.2f'%np.nanmedian([g(k,p,'head_ratio') for k in kk]))
print('== 310장면/새 장면');
for nm,kk in(('310',[k for k in one if k[0]=='o']),('새',[k for k in one if k[0]=='n'])):print(nm,len(kk),'샷 q %.3f l %.3f'%tuple(np.nanmean([g(k,('gpt',n),'shot_same') for k in kk]) for n in('qwen','lora')),'팔다리 q %.1f l %.1f'%tuple(np.nanmedian([g(k,('gpt',n),'limb') for k in kk]) for n in('qwen','lora')),'머리비 l/q %.3f'%np.nanmedian([g(k,p,'head_ratio') for k in kk]))
print('== 여러 사람');
for k in K:
    if len(who(k))>1:print(k,*[f"{n}:{len(np.load(f'm/{k}__{n}.npz')['box'])}명" for n in D])
M=['shot_same','limb','iou','cx','top_color','ssim','head_ratio','dV','dS']
with open('00_lora_vs_none/measure_pairs.csv','w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['scene']+[f'{a}-{b}:{m}' for a,b in R[K[0]] for m in M]);[w.writerow([k]+[round(float(g(k,q,m)),4) if g(k,q,m)==g(k,q,m) else '' for q in R[k] for m in M]) for k in K]
