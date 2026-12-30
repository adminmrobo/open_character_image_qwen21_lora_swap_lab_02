# -*- coding: utf-8 -*-
"""추가 실험 1, 2, 3. 작업 1을 끝낸 img_maker_2026_12_29 폴더 안에서 실행한다. 작업 1의 그림은 읽기만 한다.
  실험 1 (150장) LoRA 세기: 무작위 50장면을 세기 0.25, 0.5, 0.75로 그림. 0과 1.0은 작업 1의 그림을 씀. 다른 것은 세기뿐
  실험 2 (200장) 시드: 같은 50장면을 새 시드 두 개로 qwen21과 qwen21+LoRA 각각 그림. 짝 안에서 다른 것은 LoRA뿐
  실험 3 (694장) 그림 넣기: 347장면에 GPT 원본 그림을 직접 넣고 LoRA 없이, 있이 그림. 짝 안에서 다른 것은 LoRA뿐
    python more.py test   실험마다 한 장면씩, 모두 9장 -> log/more_test.html (그림이 파일 안에 들어 있음)
    python more.py test3  실험 3만 다섯 장면, 10장 -> log/more_test3.html
    python more.py all    실험 1 -> 2 까지만. 끊기면 같은 명령으로 이어짐
    python more.py pic    실험 3 (694장). test3 을 눈으로 확인한 뒤에만 실행
    python more.py pack   지금까지 나온 것을 묶음"""
import argparse, base64, csv, html, io, json, os, random, sys, time, zipfile
import lab
from PIL import Image
P, say = lab.P, lab.say; OUT = P("more"); LEVELS = [0.25, 0.5, 0.75]; SEEDS = [1, 2]
KEEP = "Keep the pose, facial expression, head pose, composition, camera angle, background, lighting, clothes and art style of <image1>. She wears exactly the same clothes as in <image1>. The character images show only heads and give no clothes. "
def swap_text(who):
    if len(who) == 1: return "Replace the woman in <image1> with the character from <image2>. " + KEEP + "Take the face, hairstyle, hair color, hair accessories and eye color from <image2>: " + lab.LOOK[who[0]] + ". Redraw her in the art style of <image1>, not in the art style of <image2>."
    return "Replace the women in <image1>, from left to right, with these characters: " + "; ".join(f"<image{i}>, {lab.LOOK[c]}" for i, c in enumerate(who, 2)) + ". " + KEEP + "Take only the face, hairstyle, hair color, hair accessories and eye color from the character images. Redraw them in the art style of <image1>."
def scenes():
    M = lab.load(P("data", "gpt_original_sha256.json"))["files"]; out = []
    for f in M: k = f[:-5]; p = k.split("_"); out.append((k, p[2:] if p[0] == "new" else p[1:]))
    random.Random(20261229).shuffle(out); return out
def fifty(S): return random.Random(20261231).sample(sorted(x for x in S if len(x[1]) == 1), 50)
job = lambda k, l: os.path.join(lab.B1 if l else lab.A1, k + ".png")
def strong(a, g, s): g = lab.with_lora(a, g); g["30"]["inputs"]["strength_model"] = s; return g
def check(x, y, s, name):
    lab.STRENGTH = s
    try: d = lab.differ(lab.record(x), lab.record(y))
    finally: lab.STRENGTH = 1.0
    lab.stop_if(d, name)
def base(a, D, k, who, seed=None): return lab.graph(a, D[k]["prompt"], lab.upload(a, P("refs", who[0] + "_shorts_body.png")), D[k]["wh"], D[k]["seed"] if seed is None else seed)
def pic(a, D, k, who):
    """원본 그림을 1번, 캐릭터의 머리 그림(실험 0~2의 전신 그림에서 머리만 자른 것)을 2번부터 넣는다. 크기는 1번 그림을 따른다."""
    g = lab.graph(a, swap_text(who), "x", D[k]["wh"], D[k]["seed"]); del g["6"]; g["9"]["inputs"]["latent_image"] = ["5", 2]
    for i, f in enumerate([P("gpt_original", k + ".webp")] + [P("refs", c + "_head.png") for c in who], 1):
        g[str(20 + i)] = {"class_type": "LoadImage", "inputs": {"image": lab.upload(a, f)}}; g["5"]["inputs"][f"images.image_{i}"] = [str(20 + i), 0]
    return g
def clear_old():
    """실험 3의 그림 가운데 다른 캐릭터 그림으로 그린 것은 섞이지 않게 more_old 폴더로 옮긴다. 지우지 않는다."""
    ok = {lab.sha(open(P("refs", c + "_head.png"), "rb").read()) for c in lab.LOOK}; n = 0
    for d in ("3_picture_qwen21", "3_picture_lora"):
        for f in (os.listdir(os.path.join(OUT, d)) if os.path.isdir(os.path.join(OUT, d)) else []):
            g = lab.record(os.path.join(OUT, d, f)) or {}; h = [(v.get("is_changed") or [""])[0] for k, v in g.items() if v["class_type"] == "LoadImage" and k != "21"]
            if not h or not set(h) <= ok: o = P("more_old", (h or ["none"])[0][:8], d); os.makedirs(o, exist_ok=True); os.replace(os.path.join(OUT, d, f), os.path.join(o, f)); n += 1
    if n: say(f"다른 캐릭터 그림으로 그린 실험 3의 그림 {n}장을 more_old 폴더로 옮김 (지우지 않음)")
def run(a, name, J):
    """J: (표시 이름, [(경로, 그리기)], 대조). 이미 있는 그림은 건너뛴다."""
    todo = [j for j in J if not all(os.path.exists(p) for p, _ in j[1])]; n = sum(not os.path.exists(p) for j in todo for p, _ in j[1])
    say(f"[{name}] 그릴 그림 {n}장"); t0 = time.time(); c = 0
    for label, files, chk in todo:
        good = True
        for p, make in files:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            if not os.path.exists(p): good = lab.safe(a, make(), p) and good; c += 1
        if good: chk(); print(f"  {name} {c}/{n} {label} 대조 통과, {lab.eta(t0, c, n)}", flush=True)
def jobs1(a, D, F):
    q = lambda k, s: os.path.join(OUT, f"1_strength_{int(s * 100):03d}", k + ".png")
    return [(k, [(q(k, s), lambda k=k, w=w, s=s: strong(a, base(a, D, k, w), s)) for s in LEVELS], lambda k=k: [check(job(k, 0), q(k, s), s, f"실험1 {k} 세기 {s}") for s in LEVELS]) for k, w in F]
def jobs2(a, D, F):
    q = lambda k, n, l: os.path.join(OUT, f"2_seed{n}_" + ("lora" if l else "qwen21"), k + ".png"); sd = lambda k, n: (D[k]["seed"] + n * 1000003) % 2**31
    def chk(k, n):
        check(q(k, n, 0), q(k, n, 1), 1.0, f"실험2 {k} 시드 {n}"); x, y = lab.clean(lab.record(job(k, 0))), lab.clean(lab.record(q(k, n, 0)))
        if x["9"]["inputs"].pop("seed") == y["9"]["inputs"].pop("seed") or x != y: sys.exit(f"[멈춤] 실험2 {k}: 작업 1과 시드 말고 다른 것이 있습니다.")
    return [(f"{k} 시드{n}", [(q(k, n, 0), lambda k=k, w=w, n=n: base(a, D, k, w, sd(k, n))), (q(k, n, 1), lambda k=k, w=w, n=n: strong(a, base(a, D, k, w, sd(k, n)), 1.0))], lambda k=k, n=n: chk(k, n)) for k, w in F for n in SEEDS]
def jobs3(a, D, S):
    q = lambda k, l: os.path.join(OUT, "3_picture_" + ("lora" if l else "qwen21"), k + ".png")
    return [(k, [(q(k, 0), lambda k=k, w=w: pic(a, D, k, w)), (q(k, 1), lambda k=k, w=w: strong(a, pic(a, D, k, w), 1.0))], lambda k=k: check(q(k, 0), q(k, 1), 1.0, f"실험3 {k}")) for k, w in S]
def pack(part):
    ds = sorted(d for d in (os.listdir(OUT) if os.path.isdir(OUT) else []) if d[0] in part); F = [(d, f) for d in ds for f in sorted(os.listdir(os.path.join(OUT, d))) if f.endswith(".png")]
    if not F: return
    z_ = P("log", f"result_more_{part}.zip"); rows = [["폴더", "장면", "LoRA", "시드", "넣은 그림 수", "글"]]
    with zipfile.ZipFile(z_, "w") as z:
        for d, f in F:
            p = os.path.join(OUT, d, f); r = lab.facts(lab.record(p)); rows.append([d, f[:-4], r[6], r[1], r[4], r[0]]); b = io.BytesIO(); Image.open(p).convert("RGB").save(b, "WEBP", quality=82); z.writestr(f"{d}/{f[:-4]}.webp", b.getvalue())
        t = io.StringIO(); csv.writer(t).writerows(rows); z.writestr("records.csv", "\ufeff" + t.getvalue())
    say(f"log\\result_more_{part}.zip  그림 {len(F)}장, {os.path.getsize(z_) / 1048576:.0f}MB")
def page(rows, name="more_test.html"):
    def im(p): m = Image.open(p).convert("RGB"); m.thumbnail((420, 640)); b = io.BytesIO(); m.save(b, "JPEG", quality=85); return base64.b64encode(b.getvalue()).decode()
    H = "<!doctype html><meta charset=utf-8><title>추가 실험 시험</title><style>body{font:16px/1.6 sans-serif;max-width:1500px;margin:24px auto;padding:0 16px}.p{display:flex;gap:10px}figure{margin:0;flex:1;font-size:13px}img{width:100%}</style><h1>추가 실험 시험</h1><p>그림 아래 값은 PNG에 남은 기록에서 읽었습니다.</p>"
    for title, L in rows:
        H += f"<h2>{html.escape(title)}</h2><div class=p>"
        for t, p in L:
            r = lab.facts(lab.record(p)) if p.endswith(".png") else None; H += f"<figure><img src='data:image/jpeg;base64,{im(p)}'><figcaption><b>{html.escape(t)}</b>" + (f"<br>LoRA: {html.escape(str(r[6]))}<br>시드: {r[1]}<br>넣은 그림: {html.escape(r[4])}" if r else "") + "</figcaption></figure>"
        H += "</div>"
    open(P("log", name), "w", encoding="utf-8").write(H); say("시험 결과: log\\" + name)
if __name__ == "__main__":
    q = argparse.ArgumentParser(); q.add_argument("step", choices=["test", "test3", "all", "pic", "pack"]); q.add_argument("--server", default="http://127.0.0.1:8189"); q.add_argument("--poll", type=float, default=1.5); q.add_argument("--wait", type=float, default=60); a = q.parse_args()
    if a.step == "pack": pack("12"); pack("3"); sys.exit()
    lab.originals(); D = lab.load(P("log", "prompts_1.json"), {}); S = scenes(); w = lab.load(P("data", "job1_sha256.json"))
    if lab.sha(json.dumps(D, sort_keys=True, ensure_ascii=False).encode()) != w["prompts"]: sys.exit("[멈춤] log\\prompts_1.json 이 분석한 작업 1의 프롬프트와 다릅니다. 작업 1을 돌린 폴더가 맞는지 확인해 주세요.")
    miss = [k for k, _ in S if not (os.path.exists(job(k, 0)) and os.path.exists(job(k, 1)))]
    if miss: sys.exit(f"[멈춤] 작업 1의 그림 {len(miss)}장면이 없습니다: {miss[:5]}")
    say("작업 1의 프롬프트 347개와 그림 347쌍 확인"); lab.ready(a, False); F = fifty(S); clear_old()
    if a.step == "test":
        J = jobs1(a, D, F[:1]), jobs2(a, D, F[:1])[:2], jobs3(a, D, F[:1]); [run(a, f"실험{i}", j) for i, j in enumerate(J, 1)]; k = F[0][0]; f = lambda j: [p for p, _ in j[1]]; g = P("gpt_original", k + ".webp")
        page([("실험 1 세기 · " + k, [("GPT 원본", g), ("세기 0 (작업 1)", job(k, 0))] + [(f"세기 {s}", p) for s, p in zip(LEVELS, f(J[0][0]))] + [("세기 1.0 (작업 1)", job(k, 1))]),
              ("실험 2 시드 · " + k, [(f"새 시드 {n} · {t}", p) for n, j in zip(SEEDS, J[1]) for t, p in zip(("qwen21", "qwen21+LoRA"), f(j))]),
              ("실험 3 그림 넣기 · " + k, [("GPT 원본", g)] + list(zip(("그림 넣음, LoRA 없음", "그림 넣음, LoRA 있음"), f(J[2][0]))))]); say("[시험 끝] 9장. log\\more_test.html 을 올려 주세요."); sys.exit()
    if a.step == "test3":
        T = [next(x for x in S if x[1] == [c]) for c in ("haru", "sia", "moa")] + [F[0], next(x for x in S if len(x[1]) > 1)]; J = jobs3(a, D, T); run(a, "실험3 시험", J)
        page([(j[0], [("GPT 원본", P("gpt_original", j[0] + ".webp"))] + list(zip(("그림 넣음, LoRA 없음", "그림 넣음, LoRA 있음"), [p for p, _ in j[1]]))) for j in J], "more_test3.html"); say("[시험 끝] log\\more_test3.html 을 올려 주세요."); sys.exit()
    if a.step == "pic": run(a, "실험3", jobs3(a, D, S)); pack("3"); say("[실험 3 끝] log\\result_more_3.zip 을 올려 주세요."); sys.exit()
    run(a, "실험1", jobs1(a, D, F)); run(a, "실험2", jobs2(a, D, F)); pack("12"); say("[실험 1, 2 끝] log\\result_more_12.zip 을 올려 주세요.")
