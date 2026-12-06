"""Figure d'en-tête du README : décomposition du gain du teneur de marché en novembre 2026.

Lit video/cumuls.npz (écrit par video/preparer.py) et rapport/donnees/markout.dat (écrit par analyse.py).
"""
import numpy as np
import matplotlib.pyplot as plt

FOND, TEXTE, GRILLE = "#0b1a33", "#e6ecf5", "#2a3b5c"
VERT, ROSE, ORANGE, BLANC = "#3cc49a", "#e0559b", "#f0a33c", "#ffffff"

c = np.load("video/cumuls.npz")
m = np.genfromtxt("rapport/donnees/markout.dat", names=True)

plt.rcParams.update({"font.size": 11, "text.color": TEXTE, "axes.labelcolor": TEXTE,
                     "xtick.color": TEXTE, "ytick.color": TEXTE, "axes.edgecolor": GRILLE})
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.6), gridspec_kw={"width_ratios": [1.6, 1]})
fig.patch.set_facecolor(FOND)
for a in (a1, a2):
    a.set_facecolor(FOND)
    a.grid(color=GRILLE, lw=0.6)
    for s in ("top", "right"):
        a.spines[s].set_visible(False)

a1.plot(c["jour"], c["E"], color=VERT, lw=2.2, label="écart encaissé")
a1.plot(c["jour"], c["A"], color=ROSE, lw=2.2, label="sélection adverse (10 s)")
a1.plot(c["jour"], c["S"], color=ORANGE, lw=1.6, label="risque de stock")
a1.plot(c["jour"], c["brut"], color=BLANC, lw=2.6, label="gain brut")
a1.axhline(0, color=TEXTE, lw=0.8)
a1.set_xlabel("jour de novembre 2026")
a1.set_ylabel("gain cumulé ($)")
a1.set_title("Décomposition du gain, BTC/USDT, demi-écart 2 pb", color=TEXTE, loc="left")
a1.legend(frameon=False, loc="lower left")

x = np.arange(len(m["h"]))
for col, lab, coul in (("d1", "demi-écart 1 pb", VERT), ("d2", "2 pb", BLANC), ("d5", "5 pb", ROSE)):
    a2.plot(x, m[col], "o-", color=coul, lw=1.8, ms=4, label=lab)
a2.set_xticks(x, [f"{h:g}" for h in m["h"]])
a2.axhline(0, color=TEXTE, lw=0.8, ls="--")
a2.set_xlabel("secondes après l'exécution")
a2.set_ylabel("gain moyen par exécution (pb)")
a2.set_title("Ce que vaut une exécution ensuite", color=TEXTE, loc="left")
a2.legend(frameon=False, loc="upper left", bbox_to_anchor=(0.06, 0.97))

fig.tight_layout()
fig.savefig("figures/decomposition_gain.png", dpi=150, facecolor=FOND)
