"""명령을 실제로 실행하고, 그 출력을 터미널 모양의 PNG로 저장한다 (보고서의 실행 화면).

    python tools/term2png.py report/figures/run_demo.png python -m strsearch.demo

글꼴은 Noto Sans Mono CJK(한글 포함 고정폭)를 찾아 쓴다. Pillow가 필요하다.
"""

import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent


def find_font(size: int):
    for path in Path("/usr/share/fonts").rglob("NotoSansCJK-Regular.ttc"):
        for idx in range(12):
            try:
                f = ImageFont.truetype(str(path), size, index=idx)
            except OSError:
                break
            if "Mono" in f.getname()[0] and "KR" in f.getname()[0]:
                return f
    return ImageFont.load_default()


def main() -> int:
    out, cmd = Path(sys.argv[1]), sys.argv[2:]
    res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    text = res.stdout + res.stderr
    lines = [f"$ {' '.join(cmd)}"] + text.rstrip("\n").splitlines()
    font = find_font(26)
    cw = font.getlength("a")
    lh = 38
    width = max(sum(2 if ord(c) >= 0x1100 else 1 for c in ln) for ln in lines)
    W, H = int(width * cw) + 80, len(lines) * lh + 90
    img = Image.new("RGB", (W, H), "#1e2430")
    d = ImageDraw.Draw(img)
    for i, color in enumerate(("#ec6a5e", "#f4bf4f", "#61c554")):
        d.ellipse((24 + i * 30, 18, 42 + i * 30, 36), fill=color)
    y = 60
    for k, ln in enumerate(lines):
        x = 40
        for ch in ln:  # 한 글자씩 놓아 한글 2칸 폭을 맞춘다
            d.text((x, y), ch, font=font, fill="#8fd18f" if k == 0 else "#e6e6e6")
            x += cw * (2 if ord(ch) >= 0x1100 else 1)
        y += lh
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    print("저장:", out)
    return res.returncode


if __name__ == "__main__":
    sys.exit(main())
