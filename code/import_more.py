# 저장소의 맨 위 폴더에서 실행한다: python code/import_more.py result_more_12.zip
"""추가 실험의 묶음을 풀어 가설별 폴더에 넣는다. 장면 수, 시드, LoRA 기록이 계획과 다르면 넣지 않고 멈춘다."""
import csv,io,json,os,sys,zipfile
TO={'1_strength_025':'01_strength/strength_025','1_strength_050':'01_strength/strength_050','1_strength_075':'01_strength/strength_075',
 '2_seed1_qwen21':'02_seed/seed1_qwen21','2_seed1_lora':'02_seed/seed1_lora','2_seed2_qwen21':'02_seed/seed2_qwen21','2_seed2_lora':'02_seed/seed2_lora',
 '3_picture_qwen21':'03_text_vs_picture/picture_qwen21','3_picture_lora':'03_text_vs_picture/picture_lora'}
z=zipfile.ZipFile(sys.argv[1]);R=list(csv.DictReader(io.StringIO(z.read('records.csv').decode('utf-8-sig'))));bad=[]
F50={l.strip() for l in open('data/scenes_50.txt',encoding='utf-8') if l.strip()};ALL={f[:-5] for f in os.listdir('00_lora_vs_none/qwen21')}
seed={r['id']:r['seed'] for r in map(json.loads,open('prompts/prompts.jsonl',encoding='utf-8'))}
for d in sorted({r['폴더'] for r in R}):
    T=[r for r in R if r['폴더']==d];k=[r['장면'] for r in T];want=ALL if d[0]=='3' else F50
    if set(k)!=want or len(k)!=len(want):bad.append(f'{d}: 장면 {len(k)}개, 계획 {len(want)}개')
    lv={'025':'0.25','050':'0.5','075':'0.75'}.get(d[-3:]);n=int(d[6]) if d[0]=='2' else 0
    for r in T:
        L=r['LoRA'];ok=('없음' in L) if d.endswith('qwen21') else L.endswith('세기 '+(lv or '1.0'))
        if not ok:bad.append(f"{d}/{r['장면']} LoRA {L}")
        if int(r['시드'])!=(seed[r['장면']]+n*1000003)%2**31:bad.append(f"{d}/{r['장면']} 시드 {r['시드']}")
        if f"{d}/{r['장면']}.webp" not in z.namelist():bad.append(f"{d}/{r['장면']} 그림 없음")
if bad:sys.exit('넣지 않음\n'+'\n'.join(bad[:20]))
for r in R:os.makedirs(TO[r['폴더']],exist_ok=True);open(f"{TO[r['폴더']]}/{r['장면']}.webp",'wb').write(z.read(f"{r['폴더']}/{r['장면']}.webp"))
print('넣은 그림',len(R),{TO[d]:sum(r['폴더']==d for r in R) for d in sorted({r['폴더'] for r in R})})
