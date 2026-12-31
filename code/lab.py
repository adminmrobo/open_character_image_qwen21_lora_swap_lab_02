# -*- coding: utf-8 -*-
"""작업 1: GPT 원본 347장을 읽어 프롬프트를 만들고, 같은 프롬프트로 qwen21과 qwen21+LoRA를 그린다. (347쌍)
작업 2: lab_01 그림 1,213장의 그리기 기록을 그대로 꺼내 LoRA만 붙여 모두 새로 그린다. (1,213장)
    python lab.py test   작업 1을 2장면만 시험 -> log/test.html
    python lab.py job1   작업 1 전체 (347쌍). 끊기면 같은 명령을 다시 실행하면 이어서 한다.
    python lab.py job2   작업 2 전체 (1,213장). 작업 1과 따로 돈다.
    python lab.py pack   지금까지 나온 그림을 모두 대조하고 log/result_1.zip, result_2.zip 으로 묶는다.
그림마다 PNG에 남은 기록을 대조한다. LoRA 말고 다른 것이 하나라도 있으면 그 자리에서 멈춘다."""
import argparse, base64, csv, glob, hashlib, html, io, json, os, random, sys, time, urllib.error, urllib.parse, urllib.request, uuid, zipfile
try: from PIL import Image
except ImportError: sys.exit("Pillow가 없습니다. conda activate D:\\users\\mrobo\\comfyui21 을 먼저 실행해 주세요.")
HERE = os.path.dirname(os.path.abspath(__file__)); P = lambda *a: os.path.join(HERE, *a)
LORA, STRENGTH = "anime-swap.safetensors", 1.0
A1, B1, B2, LOG = P("1_qwen21"), P("1_qwen21_lora"), P("2_qwen21_lora"), P("log")
LOOK = {"haru": "a 20-year-old adult woman with long straight pink hair with navy streaks, a navy streak in the center of her bangs, two round hair buns and blue eyes",
        "sia": "a 20-year-old adult woman with long straight black hair, side-swept bangs, gray eyes and small silver drop earrings",
        "moa": "a 20-year-old adult woman with long wavy ash-beige hair, amber eyes and a white ribbon over her left ear",
        "teacher": "a 20-year-old adult woman with a navy-black chin-length bob and narrow gray eyes"}
READ = ("Look at this picture carefully. Write one English paragraph of about 200 words (180 to 220 words) that an image generator can use to draw this same picture again as closely as possible. "
        "Describe what is really visible: how much of the body is in the frame, camera height and angle, body direction, pose, what each hand is doing, where she looks, her expression, "
        "every piece of clothing with its color, headwear, the place, objects and their positions, light, main colors, and the drawing style. "
        "Call {who}. Do not guess at things you cannot see. Output only the paragraph.")
say = lambda s: print(time.strftime("[%m-%d %H:%M] ") + s, flush=True)
load = lambda p, d=None: json.load(open(p, encoding="utf-8")) if os.path.exists(p) else d
def save(p, o):
    with open(p + ".tmp", "w", encoding="utf-8") as f: json.dump(o, f, ensure_ascii=False, indent=1)
    os.replace(p + ".tmp", p)
sha = lambda b: hashlib.sha256(b).hexdigest()
OPEN = urllib.request.build_opener(urllib.request.ProxyHandler({}))
def req(url, obj=None, data=None, head=None, timeout=60):
    if obj is not None: data, head = json.dumps(obj).encode(), {"Content-Type": "application/json"}
    try:
        with OPEN.open(urllib.request.Request(url, data=data, headers=head or {}), timeout=timeout) as r: return r.read()
    except urllib.error.HTTPError as e: raise RuntimeError(f"HTTP {e.code} {url}: {e.read().decode('utf-8', 'replace')[:1500]}")
    except (urllib.error.URLError, ConnectionError, TimeoutError) as e: raise ConnectionError(f"{url}: {getattr(e, 'reason', e)}")
J = lambda *a, **k: json.loads(req(*a, **k))

# ------------------------------------------------------------ 준비 확인
def originals():
    M = load(P("data", "gpt_original_sha256.json")); bad = []
    for f, h in M["files"].items():
        p = P("gpt_original", f)
        if not os.path.exists(p) or sha(open(p, "rb").read()) != h: bad.append(f)
    if bad or len(M["files"]) != 347: sys.exit(f"[멈춤] GPT 원본이 GitHub의 파일과 다릅니다: {len(bad)}개 {bad[:5]}")
    say(f"GPT 원본 347장 확인: GitHub img_maker_lab ({M['commit'][:7]})의 파일과 모두 같음")
    out = []
    for f in M["files"]:
        k = f[:-5]; p = k.split("_"); out.append((k, p[2:] if p[0] == "new" else p[1:]))
    random.Random(20261229).shuffle(out); return out          # 무작위 순서. 중간에 멈춰도 한쪽 장면으로 치우치지 않음
def options(a, node, field):
    i = J(a.server + "/object_info/" + node).get(node)
    if not i: return None
    s = i["input"].get("required", {}).get(field) or i["input"].get("optional", {}).get(field) or [[]]
    return s[0] if isinstance(s[0], list) else (s[1].get("options", []) if len(s) > 1 else [])
def ready(a, read=True):
    try: J(a.server + "/system_stats")
    except ConnectionError: sys.exit("[멈춤] ComfyUI(8189)에 연결할 수 없습니다. 창 1에서 먼저 켜 주세요.")
    hit = [h for h in (options(a, "LoraLoaderModelOnly", "lora_name") or []) if h.replace("\\", "/").split("/")[-1] == LORA]
    if not hit: sys.exit(f"[멈춤] ComfyUI에서 {LORA} 를 찾지 못했습니다.")
    a.lora = hit[0]; a.cache = options(a, "QwenImage21Cache", "device") is not None
    if read:
        try: T = [m["name"] for m in J(a.ollama + "/api/tags")["models"]]
        except ConnectionError: sys.exit("[멈춤] Ollama에 연결할 수 없습니다. 켠 뒤 다시 실행해 주세요.")
        if a.model not in T: sys.exit(f"[멈춤] Ollama에 {a.model} 이 없습니다. 있는 것: {T}")

# ------------------------------------------------------------ 읽기 (작업 1, 공통으로 한 번)
RULE = sha(READ.encode())[:12]
def read_all(a, items):
    f = P("log", "prompts_1.json"); D = load(f, {}); old = [k for k, v in D.items() if v.get("rule") != RULE]
    if old:                                                   # 다른 지시문으로 만든 것은 섞이지 않게 옮겨 둔다
        o = P("old_" + time.strftime("%m%d_%H%M%S")); os.makedirs(o); save(os.path.join(o, "prompts.json"), {k: D.pop(k) for k in old})
        for d in (A1, B1):
            for k in old:
                if os.path.exists(os.path.join(d, k + ".png")): os.makedirs(os.path.join(o, os.path.basename(d)), exist_ok=True); os.replace(os.path.join(d, k + ".png"), os.path.join(o, os.path.basename(d), k + ".png"))
        save(f, D); say(f"예전 지시문으로 만든 {len(old)}장면은 {os.path.basename(o)} 폴더로 옮김 (지우지 않음)")
    todo = [x for x in items if x[0] not in D]
    if not todo: return D
    say(f"[작업 1 · 읽기] GPT 원본 {len(items)}장 가운데 읽을 것 {len(todo)}장. 원본 한 장에 프롬프트 하나")
    try: req(a.server + "/free", {"unload_models": True, "free_memory": True})
    except Exception: pass
    for i, (k, who) in enumerate(todo, 1):
        t0 = time.time(); m = Image.open(P("gpt_original", k + ".webp")).convert("RGB"); b = io.BytesIO(); m.save(b, "PNG")
        one = len(who) == 1; q = READ.format(who='the person "the woman from Picture 1"' if one else f'the {len(who)} people "the women from Picture 1"')
        best = ""
        for n in range(4):
            r = J(a.ollama + "/api/chat", {"model": a.model, "stream": False, "keep_alive": "10m", "messages": [{"role": "user", "content": q, "images": [base64.b64encode(b.getvalue()).decode()]}],
                                           "options": {"temperature": 0.2 * n, "seed": 1 + n, "num_ctx": 8192, "num_predict": 1000}}, timeout=600)
            text = " ".join(r["message"]["content"].split()).strip()
            if len(text.split()) > len(best.split()): best = text
            if len(text.split()) >= 150: break               # 너무 짧으면 다시 쓰게 하고, 네 번 안에 안 되면 가장 긴 것을 그대로 씀
        text = best
        if len(text.split()) < 50: say(f"  읽기 실패 {k}"); continue
        lead = f"The woman from Picture 1 is {LOOK[who[0]]}. " if one else "The women from Picture 1, from left to right, are " + "; ".join(LOOK[c] for c in who) + ". "
        D[k] = {"rule": RULE, "words": len(text.split()), "tries": n + 1, "read": text, "prompt": lead + text, "seed": int(sha(k.encode())[:8], 16) % 2**31, "wh": size(m.size)}; save(f, D)
        print(f"  읽음 {i}/{len(todo)} {k} {len(text.split())}단어 ({time.time() - t0:.0f}초)", flush=True)
    try: req(a.ollama + "/api/generate", {"model": a.model, "keep_alive": 0})
    except Exception: pass
    return D
def size(wh):
    s = (1024 * 1024 / (wh[0] * wh[1])) ** 0.5; return [max(256, round(x * s / 32) * 32) for x in wh]

# ------------------------------------------------------------ 그리기
def graph(a, prompt, ref, wh, seed):
    g = {"1": {"class_type": "UNETLoader", "inputs": {"unet_name": "qwen_image_2.1_int8_convrot.safetensors", "weight_dtype": "default"}},
         "3": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl_8b_int8_convrot.safetensors", "type": "qwen_image", "device": "default"}},
         "4": {"class_type": "VAELoader", "inputs": {"vae_name": "qwen_image_2.1_vae_bf16.safetensors"}},
         "5": {"class_type": "TextEncodeQwenImage21", "inputs": {"clip": ["3", 0], "prompt": prompt, "negative_prompt": "", "resolution": 1024, "vae": ["4", 0], "images.image_1": ["21", 0]}},
         "6": {"class_type": "EmptyLatentImage", "inputs": {"width": wh[0], "height": wh[1], "batch_size": 1}},
         "9": {"class_type": "KSampler", "inputs": {"model": ["1", 0], "positive": ["5", 0], "negative": ["5", 1], "latent_image": ["6", 0], "seed": seed, "steps": 25, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple", "denoise": 1.0}},
         "10": {"class_type": "VAEDecode", "inputs": {"samples": ["9", 0], "vae": ["4", 0]}},
         "11": {"class_type": "SaveImage", "inputs": {"images": ["10", 0], "filename_prefix": "lab"}},
         "21": {"class_type": "LoadImage", "inputs": {"image": ref}}}
    if a.cache: g["2"] = {"class_type": "QwenImage21Cache", "inputs": {"model": ["1", 0], "device": "auto", "dtype": "default"}}; g["9"]["inputs"]["model"] = ["2", 0]
    return g
def with_lora(a, g):
    """그리기 기록에 LoRA 하나만 끼운다. 다른 값은 건드리지 않는다."""
    g = json.loads(json.dumps(g)); g["30"] = {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["1", 0], "lora_name": a.lora, "strength_model": STRENGTH}}
    n = 0
    for k, v in g.items():
        if k != "30":
            for i, x in v["inputs"].items():
                if x == ["1", 0]: v["inputs"][i] = ["30", 0]; n += 1
    assert n == 1, "모델 연결이 하나가 아님"; return g
def clean(g, keep_sha=False):
    """대조용: 저장 이름과 LoRA만 빼고 나머지를 그대로 비교한다. 캐릭터 그림은 이름 대신 파일 지문으로 본다."""
    g = json.loads(json.dumps(g)); g.pop("30", None)
    for v in g.values():
        if v["class_type"] == "SaveImage": v["inputs"].pop("filename_prefix", None)
        if v["class_type"] == "LoadImage" and v.get("is_changed"): v["inputs"]["image"] = v["is_changed"][0]
        v.pop("is_changed", None); v.pop("_meta", None)
        for i, x in v["inputs"].items():
            if x == ["30", 0]: v["inputs"][i] = ["1", 0]
    return g
def record(p):
    try: return json.loads(Image.open(p).info["prompt"])
    except Exception: return None
def differ(plain, lora):
    """두 그림의 기록을 견줘 다른 점을 돌려준다. 빈 목록이면 LoRA만 다르다."""
    if plain is None or lora is None: return ["그림에 그리기 기록이 없음"]
    out = []; L = [v["inputs"] for v in lora.values() if v["class_type"] == "LoraLoaderModelOnly"]
    if any("Lora" in v["class_type"] for v in plain.values()): out.append("LoRA 없는 쪽에 LoRA가 있음")
    if len(L) != 1 or L[0]["lora_name"].replace("\\", "/").split("/")[-1] != LORA or L[0]["strength_model"] != STRENGTH or not any(["30", 0] in list(v["inputs"].values()) for v in lora.values()): out.append("LoRA 쪽에 LoRA가 제대로 붙지 않음")
    x, y = clean(plain), clean(lora)
    for k in sorted(set(x) | set(y)):
        if x.get(k) != y.get(k): out.append(f"{(x.get(k) or y.get(k))['class_type']}: " + ", ".join(i for i in set((x.get(k) or {}).get("inputs", {})) | set((y.get(k) or {}).get("inputs", {})) if (x.get(k) or {"inputs": {}})["inputs"].get(i) != (y.get(k) or {"inputs": {}})["inputs"].get(i)))
    return out
UP = {}
def upload(a, path):
    b = open(path, "rb").read(); h = sha(b)
    if h not in UP:
        bd = "----lab" + uuid.uuid4().hex; name = f"lab02_{h[:16]}{os.path.splitext(path)[1]}"
        body = "".join(f'--{bd}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n' for k, v in (("overwrite", "true"), ("type", "input"))).encode()
        body += f'--{bd}\r\nContent-Disposition: form-data; name="image"; filename="{name}"\r\nContent-Type: image/png\r\n\r\n'.encode() + b + f"\r\n--{bd}--\r\n".encode()
        UP[h] = J(a.server + "/upload/image", data=body, head={"Content-Type": "multipart/form-data; boundary=" + bd})["name"]
    return UP[h]
def draw(a, g, path):
    g = json.loads(json.dumps(g)); g["11"]["inputs"]["filename_prefix"] = "img_maker_2026_12_29/" + os.path.basename(os.path.dirname(path)) + "/" + os.path.basename(path)[:-4]
    r = J(a.server + "/prompt", {"prompt": g, "client_id": "lab02"})
    if r.get("node_errors"): raise RuntimeError(json.dumps(r["node_errors"], ensure_ascii=False)[:1200])
    t0 = time.time()
    while True:
        time.sleep(a.poll); h = J(a.server + "/history/" + r["prompt_id"]).get(r["prompt_id"])
        if h:
            if h.get("status", {}).get("status_str") == "error": raise RuntimeError(json.dumps(h["status"].get("messages", []), ensure_ascii=False)[-1200:])
            im = h.get("outputs", {}).get("11", {}).get("images", [])
            if im:
                b = req(a.server + "/view?" + urllib.parse.urlencode({"filename": im[0]["filename"], "subfolder": im[0].get("subfolder", ""), "type": im[0].get("type", "output")}), timeout=180)
                with open(path + ".tmp", "wb") as f: f.write(b)
                os.replace(path + ".tmp", path); return
            if h.get("status", {}).get("completed"): raise RuntimeError("끝났지만 그림이 없음")
        if time.time() - t0 > 1200: raise RuntimeError("20분이 지나도 끝나지 않음")
def safe(a, g, path):
    """실패하면 다시 해 본다. ComfyUI가 꺼졌으면 켜질 때까지 30분 기다린다."""
    lost = time.time()
    for n in range(1000):
        try: draw(a, g, path); return True
        except ConnectionError as e:
            if time.time() - lost > 1800: sys.exit("[멈춤] ComfyUI 연결이 30분 동안 돌아오지 않았습니다. 켠 뒤 같은 명령을 다시 실행하면 이어집니다.")
            say("  ComfyUI 연결 끊김. 1분 뒤 다시"); time.sleep(a.wait)
        except RuntimeError as e:
            print("  실패", os.path.basename(path), str(e)[:400], flush=True)
            if n >= 2: return False
            lost = time.time(); time.sleep(3)
def stop_if(d, name):
    if d: sys.exit(f"[멈춤] {name}: LoRA 말고 다른 것이 있습니다 -> {d}\n더 그리지 않았습니다. 이 화면을 그대로 보내 주세요.")
PACE = []
def eta(t0, i, n):
    """최근 20번의 중앙값으로 어림한다. 중간에 멈춰 있던 시간에 흔들리지 않는다."""
    if not PACE or i <= PACE[-1][1]: PACE[:] = [(t0, 0)]
    PACE.append((time.time(), i)); L = PACE[-21:]; r = sorted((b[0] - c[0]) / (b[1] - c[1]) for c, b in zip(L, L[1:])); s = r[len(r) // 2] * (n - i); return f"남은 시간 약 {s // 3600:.0f}시간 {s % 3600 // 60:.0f}분"

def job1(a, items):
    D = read_all(a, items); todo = [x for x in items if x[0] in D and not (os.path.exists(os.path.join(A1, x[0] + ".png")) and os.path.exists(os.path.join(B1, x[0] + ".png")))]
    say(f"[작업 1 · 그리기] {len(items)}쌍 가운데 그릴 것 {len(todo)}쌍. 저장 폴더 1_qwen21 (LoRA 없음), 1_qwen21_lora (LoRA {STRENGTH})"); t0 = time.time()
    for i, (k, who) in enumerate(todo, 1):
        ref = P("refs", who[0] + "_shorts_body.png") if len(who) == 1 else P("refs", "_".join(who) + "_group_shorts.webp"); d = D[k]
        g = graph(a, d["prompt"], upload(a, ref), d["wh"], d["seed"]); x, y = os.path.join(A1, k + ".png"), os.path.join(B1, k + ".png")
        if (os.path.exists(x) or safe(a, g, x)) and (os.path.exists(y) or safe(a, with_lora(a, g), y)):
            stop_if(differ(record(x), record(y)), k); print(f"  작업1 {i}/{len(todo)}쌍 {k} 대조 통과, {eta(t0, i, len(todo))}", flush=True)
def items2(a):
    """lab_01의 프롬프트·시드와, 그 그림을 그린 기록을 짝짓는다."""
    L = load(P("data", "lab_01.json")); R = load(P("data", "redraw16_records.json")); old = {os.path.basename(f)[:-4].split("_", 1)[1]: f for f in glob.glob(os.path.join(a.old, "*.png"))}
    out, bad = [], []
    for k, v in L.items():
        g = R.get(k) or (record(old[k]) if k in old else None)
        if not g: bad.append((k, "그리기 기록이 없음")); continue
        t = [n["inputs"]["prompt"] for n in g.values() if n["class_type"] == "TextEncodeQwenImage21"]; s = [n["inputs"]["seed"] for n in g.values() if n["class_type"] == "KSampler"]
        if t != [v["prompt"]] or s != [v["seed"]]: bad.append((k, "프롬프트나 시드가 lab_01과 다름")); continue
        if any("Lora" in n["class_type"] for n in g.values()) or sum(n["class_type"] == "LoadImage" for n in g.values()) != 1: bad.append((k, "LoRA나 다른 그림이 들어 있음")); continue
        out.append((k, g))
    say(f"[작업 2 · 확인] lab_01 {len(L)}장: 그리기 기록이 lab_01의 프롬프트·시드와 맞음 {len(out)}장, 맞지 않음 {len(bad)}장")
    if bad:
        with open(P("log", "job2_not_matched.csv"), "w", encoding="utf-8-sig", newline="") as f: csv.writer(f).writerows([["파일", "까닭"]] + bad)
        print("  목록: log\\job2_not_matched.csv. 이 장들은 그리지 않고 남겨 둡니다.", bad[:3])
    random.Random(20261230).shuffle(out); return out
def job2(a, items):
    os.makedirs(B2, exist_ok=True); H = {sha(open(f, "rb").read()): f for f in glob.glob(P("refs", "*"))}; todo = [x for x in items if not os.path.exists(os.path.join(B2, x[0] + ".png"))]; miss = []
    say(f"[작업 2 · 그리기] {len(items)}장 가운데 그릴 것 {len(todo)}장. lab_01의 프롬프트, LoRA {STRENGTH}, 저장 폴더 2_qwen21_lora"); t0 = time.time()
    for i, (k, rec) in enumerate(todo, 1):
        g = json.loads(json.dumps(rec)); n = [v for v in g.values() if v["class_type"] == "LoadImage"][0]; h = (n.get("is_changed") or [None])[0]
        for v in g.values(): v.pop("is_changed", None); v.pop("_meta", None)
        if h in H: n["inputs"]["image"] = upload(a, H[h])
        else:
            try: req(a.server + "/view?" + urllib.parse.urlencode({"filename": n["inputs"]["image"], "type": "input"}))
            except RuntimeError: miss.append(k); print("  캐릭터 그림을 찾지 못해 남겨 둠", k, flush=True); continue
        y = os.path.join(B2, k + ".png")
        if safe(a, with_lora(a, g), y): stop_if(differ(rec, record(y)), k); print(f"  작업2 {i}/{len(todo)} {k} 대조 통과, {eta(t0, i, len(todo))}", flush=True)
    if miss: save(P("log", "job2_no_ref.json"), miss)

# ------------------------------------------------------------ 확인과 묶기
def facts(g):
    if not g: return ["기록 없음"] * 7
    f = lambda t: [n for n in g.values() if n["class_type"] == t]; s = f("KSampler")[0]["inputs"]; w = f("EmptyLatentImage"); l = f("LoraLoaderModelOnly"); r = f("LoadImage")
    return [f("TextEncodeQwenImage21")[0]["inputs"]["prompt"], s["seed"], f'{s["steps"]}단계, cfg {s["cfg"]}', "x".join(str(w[0]["inputs"][z]) for z in ("width", "height")) if w else "기록 확인 필요", f"{len(r)}장, 지문 " + ", ".join((x.get("is_changed") or ["?"])[0][:12] for x in r), f("UNETLoader")[0]["inputs"]["unet_name"], f'{l[0]["inputs"]["lora_name"]} 세기 {l[0]["inputs"]["strength_model"]}' if l else "없음"]
def test_page(a, one, two):
    os.makedirs(P("log", "test"), exist_ok=True); H = []
    def small(src, name): m = Image.open(src).convert("RGB"); m.thumbnail((900, 900)); m.save(P("log", "test", name), quality=90); return "test/" + name
    N = ["프롬프트", "시드", "단계", "크기", "캐릭터 그림", "그리는 모델", "LoRA"]
    def block(title, pics, x, y):
        d = differ(record(x), record(y)); X, Y = facts(record(x)), facts(record(y)); H.append(f"<h2>{html.escape(title)}</h2><p class='{'ok' if not d else 'no'}'>{'LoRA만 다름' if not d else '다른 것이 있음: ' + html.escape(str(d))}</p><div class=p>" + "".join(f"<figure><img src='{s}'><figcaption>{c}</figcaption></figure>" for c, s in pics) + "</div><table><tr><th></th><th>LoRA 없음</th><th>LoRA 있음</th><th></th></tr>" + "".join(f"<tr><th>{n}</th><td>{html.escape(str(u))}</td><td>{html.escape(str(v))}</td><td>{'같음' if u == v else '<b>다름</b>'}</td></tr>" for n, u, v in zip(N, X, Y)) + "</table>")
    for k, _ in one:
        x, y = os.path.join(A1, k + ".png"), os.path.join(B1, k + ".png")
        if os.path.exists(x) and os.path.exists(y): block("작업 1 · " + k, [("GPT 원본 (읽기에만 씀)", small(P("gpt_original", k + ".webp"), k + "_0.jpg")), ("qwen21", small(x, k + "_1.jpg")), ("qwen21 + LoRA", small(y, k + "_2.jpg"))], x, y)
    old = {os.path.basename(f)[:-4].split("_", 1)[1]: f for f in glob.glob(os.path.join(a.old, "*.png"))}
    for k, _ in two:
        y = os.path.join(B2, k + ".png")
        if k in old and os.path.exists(y): block("작업 2 · " + k, [("lab_01의 qwen21", small(old[k], k + "_3.jpg")), ("qwen21 + LoRA (새로 그림)", small(y, k + "_4.jpg"))], old[k], y)
    open(P("log", "test.html"), "w", encoding="utf-8").write("<!doctype html><meta charset=utf-8><title>2장면 시험</title><style>body{font:16px/1.6 sans-serif;max-width:1100px;margin:24px auto;padding:0 16px}.p{display:flex;gap:12px}figure{margin:0;flex:1}img{width:100%}table{border-collapse:collapse;margin:12px 0 40px}td,th{border:1px solid #ccc;padding:6px 10px;vertical-align:top;text-align:left;font-size:14px}.ok{color:#060;font-weight:700}.no{color:#b00;font-weight:700}</style><h1>2장면 시험: LoRA 말고 다른 것이 있나</h1><p>아래 값은 그림 파일(PNG)에 남은 기록에서 읽었습니다.</p>" + "".join(H))
    say("시험 결과: log\\test.html"); return len(H)
def pack(a):
    rows = [["작업", "파일", "대조", "다른 점"]]; D = load(P("log", "prompts_1.json"), {}); L = load(P("data", "lab_01.json")); R = load(P("data", "redraw16_records.json")); old = {os.path.basename(f)[:-4].split("_", 1)[1]: f for f in glob.glob(os.path.join(a.old, "*.png"))}; S = {1: [], 2: []}
    for k in sorted(D):
        x, y = os.path.join(A1, k + ".png"), os.path.join(B1, k + ".png")
        if os.path.exists(x) and os.path.exists(y): d = differ(record(x), record(y)); rows.append([1, k, "LoRA만 다름" if not d else "다름", " / ".join(d)]); S[1] += [("1_qwen21/" + k, x), ("1_qwen21_lora/" + k, y)]
    for k in sorted(L):
        y = os.path.join(B2, k + ".png")
        if os.path.exists(y): d = differ(R.get(k) or (record(old[k]) if k in old else None), record(y)); rows.append([2, k, "LoRA만 다름" if not d else "다름", " / ".join(d)]); S[2].append(("2_qwen21_lora/" + k, y))
    with open(P("log", "check.csv"), "w", encoding="utf-8-sig", newline="") as f: csv.writer(f).writerows(rows)
    for j, F in S.items():
        if not F: continue
        with zipfile.ZipFile(P("log", f"result_{j}.zip"), "w") as z:
            for n, p in F: b = io.BytesIO(); Image.open(p).convert("RGB").save(b, "WEBP", quality=82); z.writestr(n + ".webp", b.getvalue())
            for n in ("prompts_1.json", "check.csv", "job2_not_matched.csv"):
                if os.path.exists(P("log", n)): z.write(P("log", n), n)
        say(f"log\\result_{j}.zip  그림 {len(F)}장, {os.path.getsize(P('log', f'result_{j}.zip')) / 1048576:.0f}MB")
    ok = {j: sum(r[0] == j and r[2] == "LoRA만 다름" for r in rows[1:]) for j in (1, 2)}; [say(f"[대조] 작업 {j}: {ok[j]}/{t}이 LoRA만 다름, 어긋난 것 {sum(r[0] == j for r in rows[1:]) - ok[j]}개. 목록 log\\check.csv") for j, t in ((1, "347쌍"), (2, "1213장")) if S[j]]

if __name__ == "__main__":
    q = argparse.ArgumentParser(); q.add_argument("step", choices=["test", "job1", "job2", "pack"]); q.add_argument("--server", default="http://127.0.0.1:8189"); q.add_argument("--ollama", default="http://127.0.0.1:11434"); q.add_argument("--model", default="qwen3-vl:8b-instruct")
    q.add_argument("--old", default=os.path.join(os.path.dirname(HERE), "img_maker_2026_12_28", "1_qwen_original")); q.add_argument("--poll", type=float, default=1.5); q.add_argument("--wait", type=float, default=60); a = q.parse_args()
    for d in (A1, B1, B2, LOG): os.makedirs(d, exist_ok=True)
    if a.step == "pack": pack(a); sys.exit()
    if a.step in ("test", "job1"):
        I1 = originals(); ready(a)
        if a.step == "test":
            job1(a, I1[:2]); n = test_page(a, I1[:2], []); say(f"[시험 끝] {n}/2쌍 대조함. 화면과 log\\test.html 을 확인해 주세요."); sys.exit()
        job1(a, I1); pack(a); say("[작업 1 끝]"); sys.exit()
    if not os.path.isdir(a.old): sys.exit(f"[멈춤] lab_01 그림의 원래 PNG 폴더가 없습니다: {a.old}")
    ready(a, False); job2(a, items2(a)); pack(a); say("[작업 2 끝]")
