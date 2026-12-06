"""results/*.csv 로 보고서 그래프(report/figures/*.png)를 그린다.

    python tools/plot.py
"""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"
FIG = ROOT / "report" / "figures"

# 한글 글꼴: 있으면 Noto Sans CJK KR, 없으면 맑은 고딕/애플고딕/나눔고딕
for fam in ("Noto Sans CJK KR", "Malgun Gothic", "AppleGothic", "NanumGothic"):
    if any(fam == f.name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = fam
        break
plt.rcParams.update({
    "axes.unicode_minus": False, "font.size": 10, "axes.titlesize": 11,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#8a8a8a", "axes.labelcolor": "#333333",
    "xtick.color": "#555555", "ytick.color": "#555555",
    "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.8,
    "legend.frameon": False, "savefig.dpi": 200, "figure.dpi": 100,
})

ALGOS = ["naive", "kmp", "boyer_moore", "rabin_karp"]
LABEL = {"naive": "단순 비교", "kmp": "KMP", "boyer_moore": "보이어-무어",
         "rabin_karp": "라빈-카프", "str_find": "str.find (참고, C 구현)"}
# 고정 순서 범주 색 (색만으로 구분하지 않도록 표식 모양도 다르게)
COLOR = {"naive": "#257de0", "kmp": "#f47230", "boyer_moore": "#00b894",
         "rabin_karp": "#f2a600", "str_find": "#8a8a8a"}
MARK = {"naive": "o", "kmp": "s", "boyer_moore": "^", "rabin_karp": "D",
        "str_find": "x"}
STYLE = {a: "-" for a in ALGOS} | {"str_find": "--"}


def load(name: str) -> list[dict]:
    with (RES / f"{name}.csv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def num(x):
    return float(x) if x not in ("", None) else None


def line(ax, xs, ys, algo, **kw):
    ax.plot(xs, ys, STYLE[algo], color=COLOR[algo], marker=MARK[algo],
            markersize=5, linewidth=2, label=LABEL[algo], **kw)


def save(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"{name}.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("그림:", FIG / f"{name}.png")


# ---------------------------------------------------------------------------

def fig_growth():
    rows = load("growth")
    fig, axes = plt.subplots(2, 2, figsize=(9, 6.6), sharex=True, sharey=True)
    for ax, sigma in zip(axes.flat, (2, 4, 26, 256)):
        for algo in ALGOS + ["str_find"]:
            r = [x for x in rows if x["algo"] == algo and int(x["sigma"]) == sigma]
            line(ax, [int(x["n"]) for x in r],
                 [num(x["time_med_s"]) * 1e3 for x in r], algo)
        ax.set_xscale("log"); ax.set_yscale("log")
        ax.set_title(f"σ = {sigma}")
    for ax in axes[1]:
        ax.set_xlabel("텍스트 길이 n")
    for ax in axes[:, 0]:
        ax.set_ylabel("시간 (ms, 7회 중앙값)")
    h, l = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=5, bbox_to_anchor=(0.5, 1.02))
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    save(fig, "growth_time")


def fig_comps_by_sigma():
    rows = [x for x in load("growth") if int(x["n"]) == 10**6]
    fig, ax = plt.subplots(figsize=(8, 3.6))
    sigmas = (2, 4, 26, 256)
    w = 0.2
    for k, algo in enumerate(ALGOS):
        vals = []
        for s in sigmas:
            r = next(x for x in rows if x["algo"] == algo and int(x["sigma"]) == s)
            vals.append(int(r["comparisons"]) / int(r["n"]))
        xs = [i + (k - 1.5) * w for i in range(len(sigmas))]
        bars = ax.bar(xs, vals, width=w - 0.02, color=COLOR[algo], label=LABEL[algo])
        for b, v in zip(bars, vals):
            ax.annotate(f"{v:.2f}", (b.get_x() + b.get_width() / 2, v),
                        ha="center", va="bottom", fontsize=7.5, color="#333333",
                        xytext=(0, 2), textcoords="offset points")
    ax.set_xticks(range(len(sigmas)), [f"σ = {s}" for s in sigmas])
    ax.set_ylabel("글자당 비교 횟수")
    ax.set_title("무작위 텍스트, n = $10^6$, m = 16 (패턴 있음)", pad=28)
    ax.legend(ncol=4, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    ax.grid(axis="x", visible=False)
    save(fig, "comps_by_sigma")


def fig_pattern():
    rows = load("pattern")
    for metric, ylabel, name in (
            ("comparisons", "글자당 비교 횟수", "pattern_comps"),
            ("time_med_s", "시간 (ms, 7회 중앙값)", "pattern_time")):
        fig, axes = plt.subplots(1, 4, figsize=(11, 3.4), sharey=True)
        for ax, sigma in zip(axes, (2, 4, 26, 256)):
            algos = ALGOS if metric == "comparisons" else ALGOS + ["str_find"]
            for algo in algos:
                r = [x for x in rows if x["algo"] == algo and int(x["sigma"]) == sigma
                     and x["case"] == "present"]
                if not r:
                    continue
                if metric == "comparisons":
                    ys = [int(x["comparisons"]) / int(x["n"]) for x in r]
                else:
                    ys = [num(x["time_med_s"]) * 1e3 for x in r]
                line(ax, [int(x["m"]) for x in r], ys, algo)
            ax.set_xscale("log", base=2)
            ax.set_xticks([4, 8, 16, 64, 256], ["4", "8", "16", "64", "256"])
            ax.set_title(f"σ = {sigma}")
            ax.set_xlabel("패턴 길이 m")
        if metric == "time_med_s":
            axes[0].set_yscale("log")
        else:
            axes[0].set_yscale("symlog", linthresh=0.01)
            axes[0].set_ylim(bottom=0)
        axes[0].set_ylabel(ylabel)
        h, l = axes[-1].get_legend_handles_labels()
        fig.legend(h, l, loc="upper center", ncol=5, bbox_to_anchor=(0.5, 1.06))
        fig.suptitle("무작위 텍스트 n = $10^6$, 텍스트에서 뽑은 패턴 (있음)", y=-0.02, fontsize=10)
        fig.tight_layout()
        save(fig, name)


def fig_worst():
    rows = load("worst")
    cases = ("a^n / a^(m-1)b", "a^n / a^m")
    title = {"a^n / a^(m-1)b": "$a^n$에서 $a^{m-1}b$ 찾기 (단순 비교의 최악)",
             "a^n / a^m": "$a^n$에서 $a^m$ 찾기 (모든 위치가 매치)"}
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
    for ax, case in zip(axes, cases):
        for algo in ALGOS:
            r = [x for x in rows if x["algo"] == algo and x["case"] == case
                 and x["sweep"] == "m"]
            line(ax, [int(x["m"]) for x in r],
                 [int(x["comparisons"]) / int(x["n"]) for x in r], algo)
        ax.set_xscale("log", base=2); ax.set_yscale("log")
        ax.set_xticks([4, 8, 16, 64, 256], ["4", "8", "16", "64", "256"])
        ax.set_title(title[case]); ax.set_xlabel("패턴 길이 m (n = $10^5$)")
        if case == "a^n / a^m":
            ax.annotate("단순 비교 · 보이어-무어 · 라빈-카프\n세 선이 겹침 (모두 약 m번)", (16, 16),
                        xytext=(5, 60), textcoords="data", fontsize=9, color="#333333",
                        arrowprops=dict(arrowstyle="->", color="#8a8a8a"))
    axes[0].set_ylabel("글자당 비교 횟수")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 1.06))
    fig.tight_layout()
    save(fig, "worst_comps")

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
    for ax, case in zip(axes, cases):
        for algo in ALGOS + ["str_find"]:
            r = [x for x in rows if x["algo"] == algo and x["case"] == case
                 and x["sweep"] == "n"]
            line(ax, [int(x["n"]) for x in r],
                 [num(x["time_med_s"]) * 1e3 for x in r], algo)
        ax.set_xscale("log"); ax.set_yscale("log")
        ax.set_title(title[case]); ax.set_xlabel("텍스트 길이 n (m = 16)")
    axes[0].set_ylabel("시간 (ms, 7회 중앙값)")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=5, bbox_to_anchor=(0.5, 1.06))
    fig.tight_layout()
    save(fig, "worst_time")


def fig_cost_per_comparison():
    """글자당 비교 횟수(x)와 글자당 시간(y): 기울기 = 비교 한 번의 값."""
    rows = [x for x in load("growth") + load("pattern")
            if int(x["n"]) >= 10**5 and x["algo"] in ("naive", "kmp", "boyer_moore")]
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    for algo in ("naive", "kmp", "boyer_moore"):
        r = [x for x in rows if x["algo"] == algo]
        ax.scatter([int(x["comparisons"]) / int(x["n"]) for x in r],
                   [num(x["time_med_s"]) / int(x["n"]) * 1e9 for x in r],
                   s=36, color=COLOR[algo], marker=MARK[algo], label=LABEL[algo],
                   edgecolors="white", linewidths=1, alpha=0.9)
    ax.set_xlabel("글자당 비교 횟수")
    ax.set_ylabel("글자당 시간 (ns)")
    ax.set_title("같은 비교 횟수에서 걸리는 시간 (무작위 텍스트, n ≥ $10^5$)")
    ax.legend()
    save(fig, "cost_per_comparison")


def fig_rk_modulus():
    rows = load("rk_modulus")
    labels = ["97", "10,007", "$2^{31}-1$", "$2^{61}-1$"]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.4))
    hits = [int(x["false_hits"]) for x in rows]
    times = [num(x["time_med_s"]) * 1e3 for x in rows]
    for ax, vals, yl, fmt in ((axes[0], hits, "가짜 일치(충돌) 횟수", "{:,.0f}"),
                              (axes[1], times, "시간 (ms, 7회 중앙값)", "{:.0f}")):
        bars = ax.bar(labels, vals, color=COLOR["rabin_karp"], width=0.6)
        for b, v in zip(bars, vals):
            ax.annotate(fmt.format(v), (b.get_x() + b.get_width() / 2, v),
                        ha="center", va="bottom", fontsize=8, xytext=(0, 2),
                        textcoords="offset points")
        ax.set_xlabel("법 q"); ax.set_ylabel(yl)
        ax.grid(axis="x", visible=False)
    axes[0].set_yscale("symlog", linthresh=1); axes[0].set_ylim(bottom=0)
    fig.suptitle("라빈-카프: 법 q에 따른 충돌과 시간 (σ = 4, n = $10^6$, m = 16)",
                 fontsize=11)
    fig.tight_layout()
    save(fig, "rk_modulus")


def fig_novel():
    rows = [x for x in load("novel") if x["case"] in ("present", "absent")]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
    for algo in ALGOS + ["str_find"]:
        r = [x for x in rows if x["algo"] == algo and x["case"] == "absent"]
        line(axes[0], [int(x["m"]) for x in r],
             [num(x["time_med_s"]) * 1e3 for x in r], algo)
        if algo != "str_find":
            line(axes[1], [int(x["m"]) for x in r],
                 [int(x["comparisons"]) / int(x["n"]) for x in r], algo)
    for ax in axes:
        ax.set_xscale("log", base=2)
        ax.set_xticks([4, 8, 16, 64, 256], ["4", "8", "16", "64", "256"])
        ax.set_xlabel("패턴 길이 m")
    axes[0].set_yscale("log"); axes[0].set_ylabel("시간 (ms, 7회 중앙값)")
    axes[1].set_yscale("symlog", linthresh=0.01); axes[1].set_ylim(bottom=0)
    axes[1].set_ylabel("글자당 비교 횟수")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=5, bbox_to_anchor=(0.5, 1.07))
    fig.suptitle("실제 소설 Emma (887,071 글자), 텍스트에 없는 패턴", y=-0.03, fontsize=10)
    fig.tight_layout()
    save(fig, "novel")


def fig_memory():
    rows = load("memory")
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.4))
    for algo in ALGOS:
        r = [x for x in rows if x["algo"] == algo]
        ms = [int(x["m"]) for x in r]
        line(axes[0], ms, [int(x["table_size"]) for x in r], algo)
        line(axes[1], ms, [num(x["prep_time_med_s"]) * 1e6 for x in r], algo)
    for ax in axes:
        ax.set_xscale("log", base=2); ax.set_xlabel("패턴 길이 m (σ = 256)")
        ax.set_xticks([4, 16, 64, 256, 1024], ["4", "16", "64", "256", "1024"])
    axes[0].set_yscale("symlog", linthresh=1); axes[0].set_ylim(bottom=0)
    axes[0].set_ylabel("전처리 표 원소 수")
    axes[1].set_yscale("log")
    axes[1].set_ylabel("전처리 시간 (µs)")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 1.07))
    fig.tight_layout()
    save(fig, "memory")


if __name__ == "__main__":
    for f in (fig_growth, fig_comps_by_sigma, fig_pattern, fig_worst,
              fig_cost_per_comparison, fig_rk_modulus, fig_novel, fig_memory):
        try:
            f()
        except FileNotFoundError as e:
            print("건너뜀:", f.__name__, e)
