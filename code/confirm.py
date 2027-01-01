# -*- coding: utf-8 -*-
"""실험 6: 새 장면 100개를 qwen21과 qwen21+LoRA로 한 장씩, 모두 200장 그린다. img_maker_2026_12_29 폴더 안에서 실행한다.
    python confirm.py test  네 장면 8장 -> log/confirm_test.html
    python confirm.py all   전체 200장. 끊기면 같은 명령으로 이어짐. 끝나면 log/result_6.zip"""
import argparse, base64, csv, html, io, json, os, random, sys, time, zipfile
import lab
from PIL import Image
P, say = lab.P, lab.say; A, B = P("6_qwen21"), P("6_qwen21_lora")
DATA = "9b6499b4005e7809662be08ec2fb583d6622bd567d7a13aeab6b3661a750bbe1"
REF = {'haru': 'bf8c04e21428fbe469b42797cecbbaed52b22f75639601a8d39742cad10347fe', 'sia': '88feeb29c84d2630474fb943c598efc8d6b28e66fc8b062aa9a6c1e877c995ff', 'moa': '6fe87ee259cf528cfe0d0897013f95fff1b6afbeca364f311d1715bfeb17ffb4', 'teacher': 'c1a536e475803310f9e2b5d15688bea0191f069c9a92dfb104ff32690afef217'}
q = argparse.ArgumentParser(); q.add_argument("step", choices=["test", "all", "pack"]); q.add_argument("--server", default="http://127.0.0.1:8189"); q.add_argument("--poll", type=float, default=1.5); q.add_argument("--wait", type=float, default=60); a = q.parse_args()
raw = open(P("data", "scenes_06.json"), "rb").read().replace(b"\r\n", b"\n")
if lab.sha(raw) != DATA: sys.exit("[멈춤] data\\scenes_06.json 이 정해 둔 장면과 다릅니다. 꾸러미를 다시 풀어 주세요.")
S = json.loads(raw.decode("utf-8")); [os.makedirs(d, exist_ok=True) for d in (A, B, P("log"))]
f = lambda d, k: os.path.join(d, k + ".png")
def pack():
    rows = [["장면", "대조", "다른 점", "시드"]]; z_ = P("log", "result_6.zip"); n = 0
    with zipfile.ZipFile(z_, "w") as z:
        for s in S:
            x, y = f(A, s["id"]), f(B, s["id"])
            if not (os.path.exists(x) and os.path.exists(y)): continue
            r = lab.record(x); d = lab.differ(r, lab.record(y)); F = lab.facts(r)
            if F[0] != s["prompt"] or F[1] != s["seed"]: d.append("정해 둔 프롬프트나 시드가 아님")
            rows.append([s["id"], "다름" if d else "LoRA만 다름", " / ".join(d), F[1]])
            for p, t in ((x, "qwen21"), (y, "qwen21_lora")): b = io.BytesIO(); Image.open(p).convert("RGB").save(b, "WEBP", quality=82); z.writestr(f"{t}/{s['id']}.webp", b.getvalue()); n += 1
        t = io.StringIO(); csv.writer(t).writerows(rows); z.writestr("check.csv", "\ufeff" + t.getvalue())
    say(f"log\\result_6.zip  그림 {n}장, LoRA만 다른 짝 {sum(r[1] == 'LoRA만 다름' for r in rows)}/100")
if a.step == "pack": pack(); sys.exit()
for w, h in REF.items():
    p = P("refs", w + "_shorts_body.png")
    if not os.path.exists(p) or lab.sha(open(p, "rb").read()) != h: sys.exit(f"[멈춤] refs\\{w}_shorts_body.png 이 작업 1에서 쓴 그림과 다릅니다.")
lab.ready(a, False); T = list(S); random.Random(6).shuffle(T)
if a.step == "test": T = [next(s for s in T if s["who"] == w) for w in REF]
todo = [s for s in T if not (os.path.exists(f(A, s["id"])) and os.path.exists(f(B, s["id"])))]; t0 = time.time(); fail = []
say(f"[실험 6] {len(T)}장면 가운데 그릴 것 {len(todo)}장면 (장면마다 2장)")
for i, s in enumerate(todo, 1):
    g = lab.graph(a, s["prompt"], lab.upload(a, P("refs", s["who"] + "_shorts_body.png")), s["wh"], s["seed"]); x, y = f(A, s["id"]), f(B, s["id"])
    if (os.path.exists(x) or lab.safe(a, g, x)) and (os.path.exists(y) or lab.safe(a, lab.with_lora(a, g), y)):
        lab.stop_if(lab.differ(lab.record(x), lab.record(y)), s["id"]); print(f"  {i}/{len(todo)}장면 {s['id']} 대조 통과, {lab.eta(t0, i, len(todo))}", flush=True)
    else: fail.append(s["id"])
if fail: say(f"그리지 못한 장면 {len(fail)}개: {fail}. 같은 명령을 다시 실행하면 이것만 그립니다.")
if a.step == "test":
    def im(p): m = Image.open(p).convert("RGB"); m.thumbnail((420, 640)); b = io.BytesIO(); m.save(b, "JPEG", quality=85); return base64.b64encode(b.getvalue()).decode()
    H = "<!doctype html><meta charset=utf-8><title>실험 6 시험</title><style>body{font:16px/1.6 sans-serif;max-width:1000px;margin:24px auto}.p{display:flex;gap:12px}figure{margin:0;width:420px}img{width:100%}</style><h1>실험 6 시험: 네 장면</h1>"
    for s in T:
        if s["id"] in fail: continue
        d = lab.differ(lab.record(f(A, s["id"])), lab.record(f(B, s["id"]))); H += f"<h2>{s['id']} · {'LoRA만 다름' if not d else html.escape(str(d))}</h2><div class=p>" + "".join(f"<figure><img src='data:image/jpeg;base64,{im(f(e, s['id']))}'><figcaption>{t}</figcaption></figure>" for e, t in ((A, "LoRA 없음"), (B, "LoRA 있음"))) + f"</div><p>{html.escape(s['prompt'])}</p>"
    open(P("log", "confirm_test.html"), "w", encoding="utf-8").write(H); say("[시험 끝] log\\confirm_test.html 을 올려 주세요.")
else: pack(); say("[실험 6 끝] log\\result_6.zip 을 올려 주세요.")
