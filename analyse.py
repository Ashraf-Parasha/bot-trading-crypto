"""Analyse des simulations : sélection adverse selon l'horizon, effet de la tendance, effet de la
gestion d'inventaire. Écrit les tables pour pgfplots (rapport/donnees) et results.json."""
import json, numpy as np, pandas as pd
from market_making import SECONDE, TAU

OUT = "rapport/donnees"
def run(bp, dec):
    z = np.load(f"tables/run_{bp}_{dec}.npz"); return int(z["t0"]), z["G"], z["F"]

grille = pd.read_csv("tables/grille.csv")
res = {"grille": grille.round(2).to_dict(orient="records")}

# 1) Mesure à différents horizons : de combien le milieu a-t-il bougé contre nous après un remplissage ?
H = [0, 1, 2, 5, 10, 20, 30, 60, 120, 300]
lignes = []
for bp in [1, 2, 5]:
    t0, G, F = run(bp, 0); mid = G[:, 0]
    i0 = ((F[:, 0] - t0) // SECONDE + 1).astype(int)
    for h in H:
        m_h = mid[np.minimum(i0 + h, len(mid) - 1)]
        lignes.append(dict(bp=bp, h=h, gain_pb=1e4 * np.mean(F[:, 1] * (m_h - F[:, 2]) / F[:, 4])))
mo = pd.DataFrame(lignes).pivot(index="h", columns="bp", values="gain_pb")
mo.columns = [f"d{c}" for c in mo.columns]; mo.to_csv(f"{OUT}/markout.dat", sep=" ")
res["gain_moyen_par_remplissage_pb"] = mo.round(3).to_dict()

# 2) Heures classées par tendance (|rendement horaire|) : décomposition du gain brut
def horaire(bp, dec):
    t0, G, F = run(bp, dec); mid, stock, cash = G.T
    h_idx = np.arange(0, len(mid), 3600)
    equite = cash[h_idx] + stock[h_idx] * mid[h_idx]
    d = pd.DataFrame(dict(rdt=np.diff(np.log(mid[h_idx])), brut=np.diff(equite)))
    hf = ((F[:, 0] - t0) // SECONDE // 3600).astype(int)
    idx = np.minimum(((F[:, 0] - t0) // SECONDE + 1 + TAU).astype(int), len(mid) - 1)
    e = pd.Series(F[:, 1] * (F[:, 4] - F[:, 2]) * F[:, 3]).groupby(hf).sum()
    a = pd.Series(F[:, 1] * F[:, 3] * (mid[idx] - F[:, 4])).groupby(hf).sum()
    d["ecart"], d["adverse"] = e.reindex(d.index, fill_value=0), a.reindex(d.index, fill_value=0)
    d["stock"] = d.brut - d.ecart - d.adverse
    return d

tend = {}
for dec in [0, 1]:
    d = horaire(2, dec)
    d["classe"] = pd.qcut(d.rdt.abs(), 5, labels=[1, 2, 3, 4, 5])
    g = d.groupby("classe", observed=True).agg(rdt_abs_pb=("rdt", lambda x: 1e4 * x.abs().mean()),
        ecart=("ecart", "mean"), adverse=("adverse", "mean"), stock=("stock", "mean"),
        brut=("brut", "mean"), ecart_type=("brut", "std"))
    g.to_csv(f"{OUT}/tendance_{dec}.dat", sep=" ")
    tend[dec] = g; res[f"tendance_decalage_{dec}"] = g.round(3).reset_index().to_dict(orient="records")
    res[f"risque_horaire_decalage_{dec}"] = dict(ecart_type_horaire=float(d.brut.std()),
        pire_heure=float(d.brut.min()), corr_brut_rdt_abs=float(np.corrcoef(d.brut, d.rdt.abs())[0, 1]))
    if dec == 0:                                # nuage heure par heure : rendement signé vs gain brut
        d[["rdt", "brut"]].assign(rdt=lambda x: 1e4 * x.rdt).to_csv(f"{OUT}/nuage_horaire.dat", sep=" ", index=False)

# 3) Trajectoires journalières : prix du BTC et gain brut cumulé (2 pb, avec et sans décalage)
traj = {}
for dec in [0, 1]:
    t0, G, F = run(2, dec); mid, stock, cash = G.T
    j = np.arange(0, len(mid), 6 * 3600)
    traj[f"brut{dec}"] = cash[j] + stock[j] * mid[j]
    traj[f"stock{dec}"] = stock[j]
traj["jour"] = j / 86400; traj["prix"] = mid[j]
pd.DataFrame(traj).to_csv(f"{OUT}/trajectoire.dat", sep=" ", index=False)
res["prix_btc"] = dict(debut=float(mid[0]), fin=float(mid[-1]), min=float(mid.min()), max=float(mid.max()))

# 4) Distribution du stock (en BTC) avec et sans gestion d'inventaire
bins = np.linspace(-0.105, 0.105, 22)
hist = {"centre": 0.5 * (bins[1:] + bins[:-1])}
for dec in [0, 1]:
    st = run(2, dec)[1][:, 1]
    hist[f"part{dec}"] = np.histogram(st, bins)[0] / len(st) * 100
    res[f"stock_decalage_{dec}"] = dict(abs_moyen=float(np.mean(np.abs(st))), part_en_butee=float(np.mean(np.abs(st) > 0.095)))
pd.DataFrame(hist).to_csv(f"{OUT}/stock_hist.dat", sep=" ", index=False)

# 5) Tableau principal pour le rapport (par million de dollars échangés)
g0 = grille[(grille.latence_s == 1) & (~grille.optimiste)].copy()
for c in ["ecart", "adverse", "stock_risque", "brut"]:
    g0[c + "_pb"] = 1e4 * g0[c] / g0.volume
g0.to_csv(f"{OUT}/grille_pb.dat", sep=" ", index=False)
json.dump(res, open("results.json", "w"), ensure_ascii=False, indent=1, default=float)
print(mo.round(2)); print(tend[0].round(2)); print(tend[1].round(2))
print(g0[["demi_ecart_pb", "decalage", "remplissages", "ecart_pb", "adverse_pb", "stock_risque_pb", "brut_pb"]].round(2))
print({k: v for k, v in res.items() if k.startswith(("risque", "stock", "prix"))})
