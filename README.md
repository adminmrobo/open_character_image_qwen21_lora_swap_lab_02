# 인물 바꾸기 LoRA를 붙이면 그림이 어떻게 달라지나

GPT 원본 347장을 로컬 Qwen이 읽어 프롬프트를 쓰고, **같은 프롬프트로 LoRA 없이 한 번, LoRA를 붙여 한 번** 그린 비교 자료입니다. 비상업 연구용이고, **이미지는 모두 AI로 만들었습니다.** 등장인물은 모두 가상의 20세 이상 성인입니다.

> 상태: v0.3 (2027-01-01). 실험 0부터 5까지 모두 끝났습니다.

## 폴더
| 폴더 | 물음 또는 가설 | 상태 |
|---|---|---|
| [`00_lora_vs_none`](00_lora_vs_none/) | 다른 것은 모두 같고 LoRA만 다르면 무엇이 달라지나 | 끝남, 347쌍 |
| [`01_strength`](01_strength/) | LoRA를 세게 할수록 인물이 더 커진다 | 끝남. 두 기준 모두 지지함 |
| [`02_seed`](02_seed/) | LoRA가 만드는 변화는 시드를 바꿀 때의 변화보다 크다 | 끝남. 처음 기준은 지지, 엄격한 기준은 지지하지 않음 |
| [`03_text_vs_picture`](03_text_vs_picture/) | 원본과의 차이는 LoRA보다 글로 옮기는 방식에서 더 크다 | 끝남. 지지함 |
| [`04_shot_size`](04_shot_size/) | 전신 장면에서 인물이 더 많이 커진다 | 끝남, 지지하지 않음 |
| [`05_open_prompts`](05_open_prompts/) | 다른 프롬프트 1,213개에서도 인물이 커지고, 인물에 따라 다르다 | 끝남. 인물이 커지는 것은 지지함, 인물에 따른 차이는 지지하지 않음 |
| `originals_gpt` | GPT 원본 347장 | |
| `prompts` | 읽기 지시문과 프롬프트 347개 | |
| `refs` | 캐릭터 그림 | |
| `code`, `data` | 그리기와 분석 코드, 대조용 자료 | |

## 지금까지의 결과 (한 사람 338장면)
- LoRA를 붙이면 **인물이 더 크게 잡혔습니다.** 머리 크기의 중앙값이 1.10배 [1.09, 1.13]이고, 10% 넘게 커진 장면이 169, 작아진 장면이 5입니다.
- 조금 밝아지고 채도는 낮아졌습니다.
- GPT 원본과의 일치도는 항목마다 방향이 달랐습니다. 밝기와 채도는 LoRA 쪽이, 팔다리 방향은 LoRA가 없는 쪽이 원본에 조금 더 가까웠습니다. LoRA가 원본을 더 잘 재현한다고 할 근거는 찾지 못했습니다.

![머리 크기가 달라진 정도의 5, 25, 50, 75, 95% 자리 장면](00_lora_vs_none/example_size.jpg)

## 만든 방법
```
GPT 원본 347장 → qwen3-vl 8B가 한 번 읽음 → 프롬프트 347개
                                            ├─ Qwen-Image-2.1        → 347장
                                            └─ Qwen-Image-2.1 + LoRA → 347장
```

| 항목 | 내용 |
|---|---|
| 원본 | [img_maker_lab](https://github.com/adminmrobo/img_maker_lab)의 `originals/2026-12-27` (커밋 9160080)을 그대로 복사 |
| 읽기 | `qwen3-vl:8b-instruct`, 약 200단어, [지시문](prompts/reading_instruction.txt)은 347장 모두 같음 |
| 그리기 | Qwen-Image-2.1 (int8), 25단계, cfg 1.0. 원본 그림은 넣지 않고 프롬프트와 캐릭터 그림만 넣음 |
| LoRA | `anime-swap` (round 1), 세기 1.0 |
| 같은 것 | 프롬프트, 캐릭터 그림, 시드, 크기, 단계 |
| 확인 | 그림 파일(PNG)에 남은 기록을 짝끼리 맞춰 347쌍 모두 LoRA만 다른 것을 확인 |

공개한 그림은 WebP로 바꾼 것이라 그 기록이 남아 있지 않습니다. 맞춘 결과는 `check.csv`에 있습니다.

## 읽을 때 주의할 점
- 장면마다 시드가 하나입니다. 한 장 한 장이 아니라 전체 경향으로 읽습니다.
- 이 LoRA는 원래 그림을 넣고 인물을 바꾸는 용도입니다. 실험 0은 글로만 그린 결과라 본래 성능을 보여 주지 않습니다.
- 실험 0은 미리 세운 가설을 검정한 것이 아니라 탐색한 결과입니다.
- 읽은 글에는 틀린 곳이 있습니다. 고치지 않고 그대로 썼고, 양쪽에 똑같이 들어갔습니다.
- 자세와 인물 영역을 잰 모델은 사진으로 배운 것이라 애니 그림에서 오차가 있을 수 있습니다.
- 밤거리 간판처럼 글자를 닮은 무늬가 나온 그림이 있습니다.

## 이용 조건
| 대상 | 조건 |
|---|---|
| 문서, 프롬프트, 측정값 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.ko) |
| 코드 | [MIT](LICENSE-CODE) |
| 이미지 | [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/deed.ko). 비상업 연구·평가용 라이선스의 모델과 LoRA로 만들었습니다. GPT 이미지는 OpenAI 약관에 따라 OpenAI와 경쟁하는 모델을 개발하는 데 쓸 수 없습니다 |

캐릭터의 이름과 상표 권리는 위 조건으로 허락하지 않습니다.

모델과 LoRA 파일은 싣지 않습니다. LoRA는 [Kohei-Yamashita/swap-illustration-lora](https://huggingface.co/Kohei-Yamashita/swap-illustration-lora)이며 Qwen Research License를 따릅니다. Built with Qwen.

글 · 안상선 ((주)M-Robo 대표) · [저자 소개](https://adminmrobo.github.io/who_am_i/who_am_i.html)
