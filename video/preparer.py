"""Extrait réel de 10 minutes pour la vidéo : prix milieu seconde par seconde, cotations à 2 pb
et exécutions du teneur naïf. Usage : python preparer.py ../tables/run_2_0.npz"""
import sys, numpy as np
z = np.load(sys.argv[1] if len(sys.argv) > 1 else "../tables/run_2_0.npz")
G, F, t0 = z["G"], z["F"], int(z["t0"])
W, w = 600, 1465                                   # fenêtre de 10 min choisie : prix en baisse nette
mid = G[w * W:(w + 1) * W + 1, 0]; stock = G[w * W:(w + 1) * W + 1, 1]
sec = (F[:, 0] - t0) / 1e6 - w * W
k = (sec >= 0) & (sec < W)
np.savez("extrait.npz", mid=mid, stock=stock, t=sec[k], signe=F[k, 1], prix=F[k, 2], debut=w * W)
print(len(mid), k.sum(), mid[0], mid[-1], stock[0], stock[-1])

# Cumuls sur le mois, toutes les 6 heures : écart encaissé, sélection adverse, stock, gain brut
mid, st, ca = G.T
idx = np.minimum(((F[:, 0] - t0) // 1e6 + 11).astype(int), len(mid) - 1)
e = F[:, 1] * (F[:, 4] - F[:, 2]) * F[:, 3]; a = F[:, 1] * F[:, 3] * (mid[idx] - F[:, 4])
grille = np.arange(0, len(mid), 6 * 3600)
pos = np.searchsorted((F[:, 0] - t0) / 1e6, grille)
E = np.concatenate([[0], np.cumsum(e)])[pos]; A = np.concatenate([[0], np.cumsum(a)])[pos]
brut = ca[grille] + st[grille] * mid[grille]
np.savez("cumuls.npz", jour=grille / 86400, E=E, A=A, S=brut - E - A, brut=brut, prix=mid[grille])
print(E[-1], A[-1], brut[-1])
