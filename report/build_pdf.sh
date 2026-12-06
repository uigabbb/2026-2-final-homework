#!/bin/sh
# REPORT.md -> REPORT.pdf (pandoc + xelatex, Noto Sans CJK KR 글꼴 필요)
cd "$(dirname "$0")"
pandoc REPORT.md -o REPORT.pdf --pdf-engine=xelatex \
  -V mainfont="Noto Sans CJK KR" -V monofont="Noto Sans Mono CJK KR" \
  -V geometry:a4paper,margin=2cm -V fontsize=10pt -V linestretch=1.25 \
  -V colorlinks=true --highlight-style=tango -H pdf-header.tex
