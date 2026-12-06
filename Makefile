PY ?= python3

.PHONY: run test bench quick plot all clean

run:            ## 소설에서 단어 하나 찾기, 네 방식 비교표
	$(PY) -m strsearch.demo

test:           ## 정확성 검사 (str.find 정답과 대조)
	$(PY) -m unittest -v

quick:          ## 실험 전체를 작은 크기로 (1분 안쪽, 결과는 results/quick/)
	$(PY) -m strsearch.bench --quick

bench:          ## 보고서의 실험 전체 (약 10~20분)
	$(PY) -m strsearch.bench

plot:           ## results/*.csv -> report/figures/*.png
	$(PY) tools/plot.py

all: test bench plot
