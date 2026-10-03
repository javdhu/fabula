import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .reader import Reading

PANELS = [("suspense_rate", "suspense / s", "trace"), ("surprise", "surprise", "stem"),
          ("curiosity", "curiosity", "step"), ("irony", "dramatic irony", "step"), ("secret", "secrets kept", "step"),
          ("dread", "dread", "step"), ("fortune", "liked characters' fortune", "step")]


def plot(readings: list[Reading], path: str) -> None:
    fig, axes = plt.subplots(len(PANELS), 1, figsize=(9, 1.6 * len(PANELS)), sharex=True)
    for ax, (key, label, kind) in zip(axes, PANELS):
        for r in readings:
            t0 = [x.t0 for x in r.rows]
            v = r.series(key)
            if kind == "trace":
                end = r.rows[-1].t1
                ts = [i * 0.5 for i in range(int(end / 0.5) + 1)]
                ax.plot(ts, [r.suspense_at(t) for t in ts], lw=1.6, label=r.cut.name)
            elif kind == "stem":
                ax.vlines(t0, 0, v, lw=2, label=r.cut.name, color=ax._get_lines.get_next_color())
            else:
                ax.step(t0 + [r.rows[-1].t1], v + [v[-1]], where="post", lw=1.6, label=r.cut.name)
        ax.set_ylabel(label, rotation=0, ha="right", va="center", fontsize=8)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(labelsize=7)
    axes[0].legend(fontsize=7, frameon=False, loc="upper left")
    axes[0].set_title(readings[0].cut.story.title, fontsize=10, loc="left")
    axes[-1].set_xlabel("screen time (s)", fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
