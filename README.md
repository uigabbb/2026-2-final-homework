# 부분 문자열 검색 비교 — 단순 비교 · KMP · 보이어-무어 · 라빈-카프

2026-2 고급알고리즘 개인프로젝트 (정의건)

텍스트에서 패턴이 나타나는 **모든 위치**를 찾는 네 가지 기존 방식을
**같은 언어(Python 3)·같은 프로세스·같은 입력**으로 돌려, 비교 횟수 · 실행 시간 ·
추가 메모리 · 입력에 따른 변화 · 코드 길이를 잰다.

- 보고서: [`report/REPORT.pdf`](report/REPORT.pdf) (원본 [`report/REPORT.md`](report/REPORT.md))
- 구현: [`strsearch/algorithms.py`](strsearch/algorithms.py)
- 실험 결과 원자료: [`results/*.csv`](results/)

## 준비물

- Python **3.10 이상** (보고서의 숫자는 3.13에서 잼)
- 그래프를 다시 그릴 때만: `matplotlib`, 실행 화면 PNG를 다시 만들 때만: `Pillow`

```sh
python3 --version
pip install -r requirements.txt     # matplotlib, Pillow (그래프·캡처용, 선택)
```

알고리즘·테스트·실험 자체는 **표준 라이브러리만** 쓴다.

## 돌려 보기

모든 명령은 저장소 맨 위 폴더에서 친다. `make`가 없으면 오른쪽 명령을 그대로 친다.

| 하는 일 | make | 같은 명령 |
| --- | --- | --- |
| 비교표 한 장 (소설에서 단어 찾기) | `make run` | `python3 -m strsearch.demo` |
| 정확성 검사 | `make test` | `python3 -m unittest -v` |
| 실험 빠르게 (1분 안쪽) | `make quick` | `python3 -m strsearch.bench --quick` |
| 보고서의 실험 전체 (약 6분) | `make bench` | `python3 -m strsearch.bench` |
| 그래프 다시 그리기 | `make plot` | `python3 tools/plot.py` |

다른 단어로 찾아 보기:

```sh
python3 -m strsearch.demo "Harriet"
```

실행 예:

```console
$ python3 -m strsearch.demo
=== 부분 문자열 검색 비교: 소설 Emma (887,071 글자) ===
패턴 'Mr. Knightley' (m = 13) · 정답 303곳 · 처음 위치 [8894, 9488, 9730] …

방식              시간(ms)   비교 횟수  글자당 찾은 수  정답
------------------------------------------------------------
단순 비교            45.74     896,441   1.011     303   yes
KMP                  24.24     889,564   1.003     303   yes
보이어-무어          12.18     104,794   0.118     303   yes
라빈-카프           151.47       3,939   0.004     303   yes
str.find (참고)       0.36           -       -     303     -
```

시간은 컴퓨터마다 다르다. **비교 횟수는 어느 컴퓨터에서나 똑같이 나온다.**

### 실험만 골라 돌리기

```sh
python3 -m strsearch.bench --only growth,worst      # 쉼표로 여러 개
python3 -m strsearch.bench --reps 3                 # 반복 횟수 바꾸기 (기본 7)
```

| 이름 | 무엇을 바꾸나 | 결과 파일 |
| --- | --- | --- |
| `growth` | 텍스트 길이 n = 10³ … 10⁷ (σ = 2, 4, 26, 256, m = 16) | `results/growth.csv` |
| `pattern` | 패턴 길이 m = 4 … 256, 패턴 있음/없음 (n = 10⁶) | `results/pattern.csv` |
| `worst` | aⁿ / aᵐ⁻¹b, aⁿ / aᵐ (n과 m을 따로 키움) | `results/worst.csv` |
| `novel` | 실제 소설 Emma, m = 4 … 256, 실제 단어 4개 | `results/novel.csv` |
| `rk_modulus` | 라빈-카프의 법 q = 97 … 2⁶¹−1 | `results/rk_modulus.csv` |
| `memory` | 추가 메모리와 전처리 시간 (m = 4 … 1024) | `results/memory.csv` |
| `loc` | 코드 줄 수 | `results/loc.csv` |

`--quick`의 결과는 `results/quick/`에 따로 저장되어 본 결과를 덮어쓰지 않는다.

## 폴더 구성

```
strsearch/
  algorithms.py   네 방식 (시간용 판 + 횟수용 판), 정답 함수 reference()
  datagen.py      입력 생성 (무작위 텍스트, 있음/없음 패턴, 최악 입력, 소설)
  bench.py        실험 7가지 -> results/*.csv
  demo.py         비교표 한 장
tests/
  test_algorithms.py   str.find 정답과 대조하는 정확성 검사
tools/
  plot.py         results/*.csv -> report/figures/*.png
  term2png.py     명령을 실행하고 출력을 PNG로 (보고서의 실행 화면)
  get_novel.py    소설 텍스트를 다시 받는 스크립트
data/
  austen-emma.txt 실험에 쓴 실제 텍스트 (공개 도메인)
results/          실험 원자료 CSV와 실행 로그
report/           보고서(md, pdf)와 그림
```

## 입력 데이터

- **무작위 텍스트**: 실행할 때마다 `seed = 42`로 만든다. 저장하지 않아도 같은 입력이 나온다.
- **실제 텍스트**: Jane Austen, *Emma* (1816), 887,071 글자. 공개 도메인.
  Project Gutenberg 텍스트를 NLTK가 정리한 판(`nltk_data`의 `corpora/gutenberg.zip`)에서
  가져왔다. 파일이 저장소에 들어 있으며, 다시 받으려면 `python3 tools/get_novel.py`.

## 코드의 출처

- 네 방식과 실험 코드는 라이브러리 없이 이 저장소에서 작성했다.
  작성에 AI(Claude)의 도움을 받았으며, 무엇을 묻고 받았는지는 보고서 8장에 적었다.
- 보이어-무어의 좋은 접미사 표 계산은 C. Charras & T. Lecroq,
  *Handbook of Exact String Matching Algorithms* (2004)의 BM 의사코드를 Python으로 옮겼다
  (C 배열 → Python 리스트, 함수 분리 외에 논리는 같음).
- 정답 대조에는 Python 내장 `str.find`를 쓴다. 비교 대상(순위)에는 넣지 않고 참고선으로만 그린다.
