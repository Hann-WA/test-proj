# charts.py
# All the report charts. Uses matplotlib (+ seaborn) to save PNG files.
# If matplotlib cannot be imported (blocked on the work laptop) or
# CHART_ENGINE = "svg" in config.py, every chart is drawn by svg_charts.py instead.
# Tables and findings.md never depend on charts.

import numpy as np
import pandas as pd

import config as C
import svg_charts as S
from load_data import PLACEHOLDER

MPL = False
if C.CHART_ENGINE != "svg":
    try:
        import matplotlib
        matplotlib.use("Agg")                    # draw to files, no window
        import matplotlib.pyplot as plt
        import matplotlib.dates as mdates
        from matplotlib.colors import LinearSegmentedColormap
        MPL = True
    except Exception as e:                       # blocked or not installed
        print(f"matplotlib not available ({type(e).__name__}): charts will be SVG (svg_charts.py)")
try:
    import seaborn as sns                        # optional, only for style + heatmap
except Exception:
    sns = None

EXT = "png" if MPL else "svg"
WATERMARK = "PLACEHOLDER DATA - not real INTC prices" if PLACEHOLDER else ""
S.WATERMARK = WATERMARK

if MPL:
    if sns is not None:
        sns.set_theme(style="whitegrid", font_scale=0.95)
    plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 150, "axes.spines.top": False,
                         "axes.spines.right": False, "grid.color": S.GRID, "axes.edgecolor": S.INK2,
                         "axes.labelcolor": S.INK2, "xtick.color": S.INK2, "ytick.color": S.INK2,
                         "axes.titleweight": "bold", "axes.titlesize": 12, "axes.titlelocation": "left"})


def _path(name):
    return C.CHART_DIR / f"{name}.{EXT}"


def _save(fig, name):
    if WATERMARK:
        fig.text(0.99, 0.005, WATERMARK, ha="right", va="bottom", color=S.RED, fontsize=10, fontweight="bold")
    fig.savefig(_path(name), bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return _path(name)


def _pct_axis(ax):
    ax.axhline(0, color=S.INK2, lw=0.8)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:g}%")


# ---------- (1) stock price + P&L bar per trade date ----------
def chart1_price_pnl(px, robust, strike, tenors):
    name = "chart1_price_and_pnl_by_sale_date"
    d = robust[(robust["StrikePct"] == strike) & robust["TenorM"].isin(tenors)]
    if not MPL:
        S.sliding_chart(_path(name), px, d, strike); return _path(name)
    fig, axes = plt.subplots(len(tenors) + 1, 1, figsize=(11, 2.1 * (len(tenors) + 1)), sharex=True)
    axes[0].plot(px.index, px["Close"], color=S.INK, lw=1.4)
    axes[0].set_title(f"Stock price ({C.PRICE_COL}) and hedged P&L of each note by its sale date, strike {strike:.0%}")
    axes[0].set_ylabel("Price")
    for ax, t in zip(axes[1:], tenors):
        g = d[d["TenorM"] == t]
        cols = np.where(g["PnLPct"] > 0, S.GREEN, S.RED)
        ax.bar(g["Start"], g["PnLPct"], width=1.0, color=cols, linewidth=0)   # no white edge on thin bars
        _pct_axis(ax)
        win = (g["PnLPct"] > 0).mean()
        ax.set_ylabel(f"{t}-month\nnotes", rotation=0, ha="right", va="center")
        ax.text(0.01, 0.92, f"made money on {win:.0%} of {len(g)} notes", transform=ax.transAxes,
                va="top", color=S.INK2, fontsize=9)
    from matplotlib.patches import Patch
    axes[1].legend(handles=[Patch(color=S.GREEN, label="Maybank made money"), Patch(color=S.RED, label="Maybank lost")],
                   loc="upper right", fontsize=8, frameon=False)
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%b %y"))
    axes[-1].set_xlim(px.index[0], px.index[-1])
    fig.tight_layout()
    return _save(fig, name)


# ---------- (2) waterfall for one example note ----------
def waterfall_steps(r):
    """Exact steps from issue price to profit for one note (all THB, valued today)."""
    f = np.exp(C.RATE * r["CarryDaysToToday"] / C.DAYS_YEAR)              # maturity -> today
    G = np.exp(C.RATE * r["TenorDays"] / C.DAYS_YEAR) * f                 # day 0 -> today
    other = r["VolRemark"] + r["LotRounding"] + r["Residual"]
    steps = [("Issue price\nreceived", r["IssuePrice"]),
             ("Interest\non cash", r["IssuePrice"] * (G - 1)),
             ("Put Maybank\nowns (value)", -r["PremiumGiven"] + r["MarkupEdge"]),
             ("Hedge gains\n(gamma)", r["Gamma"]),
             ("Time decay\n(theta)", r["Theta"]),
             ("Vol re-mark\n& other", other),
             ("Trading\ncosts", r["Costs"]),
             ("Payout to client\n(100% notional)", -C.NOTIONAL * f),
             ("Profit\ntoday", r["HedgedPnL"])]
    assert abs(sum(v for _, v in steps[:-1]) - r["HedgedPnL"]) < 1e-4, "waterfall does not add up"
    return steps


def chart2_waterfall(r):
    name = "chart2_waterfall_example_note"
    steps = waterfall_steps(r)
    title = (f"Where the money goes: {int(r['TenorM'])}-month window, strike {r['StrikePct']:.0%} "
             f"(sold {pd.Timestamp(r['Start']):%d/%m/%Y}, matures {pd.Timestamp(r['Maturity']):%d/%m/%Y})")
    if not MPL:
        S.waterfall(_path(name), steps, title.replace("&", "&amp;")); return _path(name)
    run, bars = 0.0, []
    for lab, v in steps[:-1]:
        bars.append((lab, run, run + v)); run += v
    bars.append((steps[-1][0], 0.0, steps[-1][1]))
    n = len(bars)
    fig, (top, bot) = plt.subplots(2, 1, figsize=(11, 6), sharex=True, gridspec_kw={"height_ratios": [2.6, 1]})
    for i, (lab, a, b) in enumerate(bars):
        col = S.INK2 if i == 0 else (S.GREEN if b >= a else S.RED)
        if i == n - 1:
            col = S.GREEN if b >= 0 else S.RED
        for ax in (top, bot):
            ax.bar(i, b - a, bottom=a, color=col, width=0.6)
    big = max(max(a, b) for _, a, b in bars)
    top_lo = min(min(a, b) for _, a, b in bars[1:-2]) - 0.02 * big
    top.set_ylim(top_lo, big * 1.012)
    small = max(abs(bars[-1][2]), 1.0) * 1.7
    bot.set_ylim(-small, small)
    for i, (lab, a, b) in enumerate(bars):
        ax = top if max(a, b) > top_lo else bot
        ax.annotate(f"{b - a:+,.0f}", (i, max(a, b)), xytext=(0, 3), textcoords="offset points",
                    ha="center", fontsize=9, fontweight="bold", color=S.INK)
    top.spines["bottom"].set_visible(False); top.tick_params(bottom=False)
    for ax in (top, bot):
        ax.yaxis.set_major_formatter(lambda v, _: f"{v:,.0f}")
    bot.axhline(0, color=S.INK2, lw=0.8)
    kw = dict(marker=[(-1, -0.5), (1, 0.5)], markersize=10, linestyle="none", color=S.INK2, clip_on=False)
    top.plot([0], [0], transform=top.transAxes, **kw); bot.plot([0], [1], transform=bot.transAxes, **kw)
    bot.set_xticks(range(n)); bot.set_xticklabels([b[0] for b in bars], fontsize=9)
    top.set_title(title)
    top.set_ylabel("THB (around 1 million)"); bot.set_ylabel("THB (near 0)")
    fig.text(0.01, 0.01, "The y-axis is broken: top panel = big amounts, bottom panel = the profit near zero.",
             color=S.INK2, fontsize=8)
    fig.tight_layout(h_pad=0.6)
    return _save(fig, name)


# ---------- (3) histogram hedged vs no hedge ----------
def chart3_histogram(robust, strike):
    name = "chart3_hedged_vs_no_hedge"
    d = robust[robust["StrikePct"] == strike]
    title = f"P&L per note, all tenors, strike {strike:.0%} ({len(d):,} notes): hedged vs no hedge"
    if not MPL:
        S.histogram(_path(name), d["PnLPct"], d["NoHedgePct"], title=title.replace("&", "&amp;")); return _path(name)
    fig, ax = plt.subplots(figsize=(10, 4.5))
    lo, hi = np.floor(min(d["PnLPct"].min(), d["NoHedgePct"].min())), np.ceil(max(d["PnLPct"].max(), d["NoHedgePct"].max()))
    bins = np.arange(lo, hi + 0.5, 0.5)
    ax.hist(d["NoHedgePct"], bins=bins, color=S.ORANGE, alpha=0.75, label=f"No hedge (SD {d['NoHedgePct'].std():.2f}%)")
    ax.hist(d["PnLPct"], bins=bins, color=S.BLUE, alpha=0.8, label=f"Delta hedged (SD {d['PnLPct'].std():.2f}%)")
    ax.axvline(0, color=S.INK2, lw=0.8)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:g}%")
    ax.set_xlabel("P&L per note, % of notional"); ax.set_ylabel("Number of notes")
    ax.set_title(title); ax.legend(frameon=False)
    fig.tight_layout()
    return _save(fig, name)


# ---------- (4) scatter P&L vs vol gap ----------
def chart4_vol_gap(robust, strike):
    name = "chart4_pnl_vs_vol_gap"
    d = robust[robust["StrikePct"] == strike]
    if not MPL:
        S.scatter(_path(name), d); return _path(name)
    tenors = sorted(d["TenorM"].unique())
    cmap = LinearSegmentedColormap.from_list("tenor", S.TENOR_RAMP)
    fig, ax = plt.subplots(figsize=(9, 5.5))
    for i, t in enumerate(tenors):
        g = d[d["TenorM"] == t]
        ax.scatter(100 * (g["VolRealised"] - g["VolPriced"]), g["PnLPct"], s=9, alpha=0.55,
                   color=cmap(i / max(len(tenors) - 1, 1)), label=f"{t}m", linewidths=0)
    ax.axhline(0, color=S.INK2, lw=0.8); ax.axvline(0, color=S.INK2, lw=0.8)
    corr = (d["VolRealised"] - d["VolPriced"]).corr(d["PnLPct"])
    ax.set_xlabel("Realised vol minus priced vol, vol points (right = stock moved MORE than priced)")
    ax.set_ylabel("Hedged P&L, % notional"); ax.yaxis.set_major_formatter(lambda v, _: f"{v:g}%")
    ax.set_title(f"Why Maybank wins or loses: the vol gap (strike {strike:.0%}, correlation {corr:.2f})")
    ax.legend(title="Tenor", frameon=False, ncol=1, fontsize=8, markerscale=2, bbox_to_anchor=(1.01, 1), loc="upper left")
    fig.tight_layout()
    return _save(fig, name)


# ---------- (5) daily-start curve ----------
def chart5_daily_curve(curve, windows):
    name = "chart5_pnl_today_vs_sale_date"
    strikes = list(C.STRIKES)
    if not MPL:
        S.daily_curve(_path(name), curve, windows, strikes); return _path(name)
    fig, ax = plt.subplots(figsize=(11, 5))
    for j, k in enumerate(strikes):
        col = S.STRIKE_COLORS[j % 3]
        d = curve[curve["StrikePct"] == k].sort_values("Start")
        ax.plot(d["Start"], d["PnLPct"], color=col, lw=1.8, label=f"Strike {k:.0%}")
        w = windows[windows["StrikePct"] == k]
        ax.scatter(w["Start"], w["PnLPct"], s=45, color=col, edgecolor="white", linewidth=1.5, zorder=3)
    w0 = windows[windows["StrikePct"] == strikes[0]]
    for _, r in w0.iterrows():
        ax.axvline(r["Start"], color=S.GRID, lw=0.8, zorder=0)
        ax.text(r["Start"], 1.01, f"{int(r['TenorM'])}m", transform=ax.get_xaxis_transform(),
                ha="center", va="bottom", fontsize=8, color=S.INK2)
    _pct_axis(ax)
    ax.set_xlabel("Day Maybank sold the note (all notes mature today)")
    ax.set_ylabel("Hedged P&L today, % notional")
    ax.set_title("Do we make money today? P&L of a note sold on each day, matured today", pad=18)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %y"))
    ax.legend(frameon=False, loc="best", title="dots = monthly windows", title_fontsize=8)
    fig.tight_layout()
    return _save(fig, name)


# ---------- (6) win-rate grid ----------
def chart6_winrate(A_main, A_rob):
    name = "chart6_win_rate_grid"
    if not MPL:
        S.winrate_table(_path(name), A_rob, "Share of notes where Maybank made money (all start dates)")
        return _path(name)
    cmap = LinearSegmentedColormap.from_list("div", ["#ec4647", "#efefef", "#257de0"])
    fig, axes = plt.subplots(1, 2, figsize=(10, 5.5))
    for ax, A, title in ((axes[0], A_main, "Main view: sold X months ago,\nmatures today (daily starts)"),
                         (axes[1], A_rob, "Robustness: every start date\nin the data")):
        t = A["WinRate"].unstack()
        t.columns = [f"{k:.0%}" for k in t.columns]
        t.index = [f"{i}m" for i in t.index]
        if sns is not None:
            sns.heatmap(t, ax=ax, cmap=cmap, vmin=0, vmax=1, annot=True, fmt=".0%", cbar=False,
                        linewidths=2, linecolor="white", annot_kws={"fontsize": 9})
        else:
            ax.imshow(t.values, cmap=cmap, vmin=0, vmax=1, aspect="auto")
            for (i, j), v in np.ndenumerate(t.values):
                ax.text(j, i, f"{v:.0%}", ha="center", va="center", fontsize=9)
            ax.set_xticks(range(len(t.columns)), t.columns); ax.set_yticks(range(len(t.index)), t.index)
        ax.set_title(title, fontsize=11); ax.set_xlabel("Strike"); ax.set_ylabel("Tenor")
    fig.suptitle("Share of notes where Maybank made money (blue > 50%, red < 50%)", x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    return _save(fig, name)


# ---------- (7) tenor answer ----------
def chart7_tenor(E):
    name = "chart7_tenor_answer"
    strikes = list(C.STRIKES)
    if not MPL:
        S.tenor_chart(_path(name), E, strikes); return _path(name)
    fig, axes = plt.subplots(1, 4, figsize=(15, 4.2))
    for j, k in enumerate(strikes):
        col = S.STRIKE_COLORS[j % 3]
        d = E[E["StrikePct"] == k].sort_values("TenorM")
        axes[0].plot(d["TenorM"], d["SDHedgedPct"], color=col, lw=2, marker="o", ms=4, label=f"{k:.0%} hedged")
        axes[0].plot(d["TenorM"], d["SDNoHedgePct"], color=col, lw=1.5, ls="--", label=f"{k:.0%} no hedge")
        axes[1].plot(d["TenorM"], d["RiskCut"], color=col, lw=2, marker="o", ms=4, label=f"Strike {k:.0%}")
        axes[2].plot(d["TenorM"], 100 * d["WinRate"], color=col, lw=2, marker="o", ms=4)
        axes[3].plot(d["TenorM"], d["AvgPnLPct"], color=col, lw=2, marker="o", ms=4)
    axes[0].set_title("SD of P&L (% notional)"); axes[0].legend(fontsize=7, frameon=False, ncol=1)
    axes[1].set_title("Risk cut = SD no hedge / SD hedged"); axes[1].legend(fontsize=8, frameon=False)
    axes[2].set_title("Win rate, hedged (%)"); axes[2].axhline(50, color=S.INK2, lw=0.8, ls=":"); axes[2].set_ylim(0, 100)
    axes[3].set_title("Average hedged P&L (% notional)"); axes[3].axhline(0, color=S.INK2, lw=0.8)
    for ax in axes:
        ax.set_xlabel("Tenor (months)"); ax.set_xticks(sorted(E["TenorM"].unique()))
    fig.suptitle("Does delta hedging still work for longer notes? (robustness view, every start date)",
                 x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    return _save(fig, name)


# ---------- (8) one note day by day ----------
def chart8_one_note(daily, K, title):
    name = "chart8_one_note_day_by_day"
    if not MPL:
        S.one_note_chart(_path(name), daily, K); return _path(name)
    fig, axes = plt.subplots(3, 1, figsize=(10, 8), sharex=True)
    axes[0].plot(daily.index, daily["Close"], color=S.INK, lw=1.6, label="Stock price")
    axes[0].axhline(K, color=S.RED, ls="--", lw=1.2, label=f"Strike K = {K:.2f}")
    axes[0].legend(frameon=False, fontsize=8); axes[0].set_title(title)
    axes[1].step(daily.index, daily["Shares"], where="post", color=S.BLUE, lw=1.8)
    axes[1].set_ylabel("Hedge shares held")
    axes[1].yaxis.set_major_formatter(lambda v, _: f"{v:,.0f}")
    axes[2].plot(daily.index, daily["MTM_Hedged"], color=S.BLUE, lw=2, label="Delta hedged")
    axes[2].plot(daily.index, daily["MTM_NoHedge"], color=S.ORANGE, lw=1.6, ls="--", label="No hedge")
    axes[2].axhline(0, color=S.INK2, lw=0.8); axes[2].set_ylabel("Maybank P&L, THB")
    axes[2].yaxis.set_major_formatter(lambda v, _: f"{v:,.0f}")
    axes[2].legend(frameon=False, fontsize=8)
    axes[2].xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    fig.tight_layout()
    return _save(fig, name)


if __name__ == "__main__":
    # Quick check: draw the waterfall of the example window from table D.
    from load_data import warn
    warn()
    D = pd.read_csv(C.TABLE_DIR / "D_every_note.csv", parse_dates=["Start", "Maturity"])
    r = D[(D["Kind"] == "Window") & (D["TenorM"] == C.EXAMPLE_WINDOW) & (D["StrikePct"] == C.CHART_STRIKE)].iloc[0]
    print(f"Chart engine: {'matplotlib PNG' if MPL else 'pure-Python SVG'}")
    print("Waterfall steps (THB):")
    for lab, v in waterfall_steps(r):
        print(f"  {lab.replace(chr(10), ' '):<34} {v:>+14,.0f}")
    print("Saved", chart2_waterfall(r))
    print("Check OK: waterfall steps add up to the profit.")
