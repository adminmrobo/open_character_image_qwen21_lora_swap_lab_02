# 저장소의 맨 위 폴더에서 실행한다. measure.py가 만든 m 폴더가 필요하다.
"""세 그림(GPT 원본, qwen21, qwen21+LoRA)에서 관절, 인물 영역, 색을 잰다. 결과를 보기 전에 항목을 정함(2026-12-30)."""
import os,sys,json,numpy as np,time
from PIL import Image
import torch; torch.set_num_threads(2)
from ultralytics import YOLO
P=YOLO('yolo11x-pose.pt');S=YOLO('yolo11m-seg.pt')
D={'gpt':'originals_gpt','qwen':'00_lora_vs_none/qwen21','lora':'00_lora_vs_none/qwen21_lora',
 's025':'01_strength/strength_025','s050':'01_strength/strength_050','s075':'01_strength/strength_075',
 'q1':'02_seed/seed1_qwen21','l1':'02_seed/seed1_lora','q2':'02_seed/seed2_qwen21','l2':'02_seed/seed2_lora',
 'pq':'03_text_vs_picture/picture_qwen21','pl':'03_text_vs_picture/picture_lora'}
os.makedirs('m',exist_ok=True);K=sorted(f[:-5] for f in os.listdir('00_lora_vs_none/qwen21'));t=time.time()
for i,k in enumerate(K):
    for n,d in D.items():
        o=f'm/{k}__{n}.npz'
        if os.path.exists(o) or not os.path.exists(f'{d}/{k}.webp'):continue
        im=Image.open(f'{d}/{k}.webp').convert('RGB');W,H=im.size
        r=P.predict(im,verbose=False,imgsz=640,conf=.25)[0];b=r.boxes.xyxy.numpy()/[W,H,W,H] if len(r.boxes) else np.zeros((0,4))
        kp=r.keypoints.data.numpy().copy() if len(r.boxes) else np.zeros((0,17,3))
        if len(kp):kp[...,0]/=W;kp[...,1]/=H
        s=S.predict(im,verbose=False,imgsz=640,conf=.25,classes=[0],retina_masks=False)[0]
        m=np.zeros((768,512),bool);ms=[]
        if s.masks is not None:
            for q in s.masks.xyn:
                from PIL import ImageDraw
                z=Image.new('L',(512,768));len(q)>2 and ImageDraw.Draw(z).polygon([(x*512,y*768) for x,y in q],fill=1);ms.append(np.array(z)>0)
            for q in ms:m|=q
        np.savez_compressed(o,box=b,kp=kp,mask=m,wh=[W,H],conf=r.boxes.conf.numpy() if len(r.boxes) else [])
    if i%25==0:print(i,round(time.time()-t),flush=True)
print('done',round(time.time()-t))
