"""실제 텍스트(공개 도메인 소설 Emma, Jane Austen, 1816)를 data/에 받는다.

저장소에 이미 data/austen-emma.txt가 들어 있으므로 보통은 돌릴 필요가 없다.
파일이 지워졌거나 직접 다시 받아 확인하고 싶을 때 쓴다.

출처: Project Gutenberg 텍스트를 NLTK가 정리한 'gutenberg' 말뭉치
(https://github.com/nltk/nltk_data, corpora/gutenberg.zip 안의 austen-emma.txt).
NLTK 판은 Gutenberg 머리말이 제거되어 본문만 있다.
"""

import io
import sys
import urllib.request
import zipfile
from pathlib import Path

URL = ("https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/"
       "packages/corpora/gutenberg.zip")
OUT = Path(__file__).resolve().parent.parent / "data" / "austen-emma.txt"


def main() -> int:
    print(f"받는 중: {URL}")
    with urllib.request.urlopen(URL, timeout=60) as r:
        blob = r.read()
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        raw = z.read("gutenberg/austen-emma.txt")
    text = raw.decode("latin-1").replace("\r\n", "\n")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    print(f"저장: {OUT} ({len(text):,} 글자)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
