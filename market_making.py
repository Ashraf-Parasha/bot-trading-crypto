"""Backtest d'un teneur de marché (market maker) sur les transactions BTCUSDT spot de Binance.

Le teneur affiche en permanence un ordre d'achat sous le prix milieu et un ordre de vente au-dessus.
On décompose son résultat : écart encaissé + sélection adverse + risque de stock - frais.
Données publiques uniquement, aucun ordre réel : c'est une simulation.

Hypothèses d'exécution (toutes explicites, voir le rapport) :
  * prix milieu m = moyenne du dernier prix payé par un acheteur agressif (~ meilleur vendeur)
    et du dernier prix obtenu par un vendeur agressif (~ meilleur acheteur) ;
  * cotations recalculées toutes les `pas` microsecondes (latence de réaction), arrondies au
    centime (pas de cotation de BTCUSDT), achat arrondi vers le bas, vente vers le haut ;
  * règle prudente : notre achat n'est servi que si un vendeur agressif traite STRICTEMENT sous
    notre prix (la file d'attente à notre niveau est alors forcément épuisée) ; la règle
    optimiste accepte aussi les transactions À notre prix, comme si nous étions premiers de la file ;
  * quantité servie = min(reste de notre ordre, quantité de la transaction) ; aucun impact de marché.
"""
import glob, sys, numpy as np, pandas as pd
from numba import njit

TAILLE, QMAX = 0.01, 0.10            # 0,01 BTC par ordre, stock limité à ±0,1 BTC
SECONDE = 1_000_000                  # horodatages Binance spot en microsecondes
TAU = 10                             # horizon (s) de mesure de la sélection adverse
FRAIS = {"aucun": 0.0, "VIP 1 pb": 1e-4, "BNB 7,5 pb": 7.5e-4, "standard 10 pb": 1e-3}

def charger(dossier):
    d = [np.load(x) for x in sorted(glob.glob(f"{dossier}/BTCUSDT-aggTrades-*.npz"))]
    return [np.concatenate([x[k] for x in d]) for k in "tpqs"]

@njit(cache=True)
def simuler(t, p, q, s, demi_ecart, decalage, pas=SECONDE, optimiste=False):
    n = len(t); k_max = (t[-1] - t[0]) // SECONDE + 2
    G = np.empty((k_max, 3))                         # chaque seconde : milieu, stock, trésorerie
    F = np.empty((n // 4 + 1000, 5))                 # remplissages : t, signe, prix, qté, milieu coté
    a_px = b_px = mq = p[0]; stock = cash = 0.0; nf = k = 0
    cote = t[0]; enreg = t[0]; bid = ask = 0.0; reste_b = reste_a = 0.0
    for i in range(n):
        while enreg <= t[i]:                         # photographie du portefeuille chaque seconde
            G[k, 0], G[k, 1], G[k, 2] = 0.5 * (a_px + b_px), stock, cash; k += 1; enreg += SECONDE
        if cote <= t[i]:                             # nouvelle cotation (latence = pas)
            mq = 0.5 * (a_px + b_px)
            r = mq * (1.0 - decalage * demi_ecart * stock / QMAX)   # prix de réservation décalé
            bid, ask = np.floor(r * (1 - demi_ecart) * 100) / 100, np.ceil(r * (1 + demi_ecart) * 100) / 100
            reste_b = TAILLE if stock + TAILLE <= QMAX + 1e-9 else 0.0
            reste_a = TAILLE if stock - TAILLE >= -QMAX - 1e-9 else 0.0
            cote = t[i] + pas
        achat = s[i] < 0 and reste_b > 0 and (p[i] < bid or (optimiste and p[i] <= bid))
        vente = s[i] > 0 and reste_a > 0 and (p[i] > ask or (optimiste and p[i] >= ask))
        if achat or vente:
            sg = 1.0 if achat else -1.0; px = bid if achat else ask
            x = min(reste_b if achat else reste_a, q[i])
            if achat: reste_b -= x
            else: reste_a -= x
            stock += sg * x; cash -= sg * x * px
            F[nf, 0], F[nf, 1], F[nf, 2], F[nf, 3], F[nf, 4] = t[i], sg, px, x, mq; nf += 1
        if s[i] > 0: a_px = p[i]
        else: b_px = p[i]
    G[k, 0], G[k, 1], G[k, 2] = 0.5 * (a_px + b_px), stock, cash
    return G[:k + 1], F[:nf]

def decomposer(t0, G, F):
    """Identité exacte : PnL brut = écart encaissé + sélection adverse + risque de stock."""
    mid, stock, cash = G.T
    pnl_brut = cash[-1] + stock[-1] * mid[-1]
    sg, px, qt, mq = F[:, 1], F[:, 2], F[:, 3], F[:, 4]
    ecart = np.sum(sg * (mq - px) * qt)                          # écart affiché, au milieu coté
    idx = np.minimum((F[:, 0] - t0) // SECONDE + 1 + TAU, len(mid) - 1).astype(int)
    adverse = np.sum(sg * qt * (mid[idx] - mq))                  # mouvement du milieu, cotation -> +TAU s
    volume = np.sum(px * qt)
    return dict(remplissages=len(F), volume=volume, ecart=ecart, adverse=adverse,
                stock_risque=pnl_brut - ecart - adverse, brut=pnl_brut,
                stock_moyen=float(np.mean(np.abs(stock))),
                **{f"net {k}": pnl_brut - f * volume for k, f in FRAIS.items()})

if __name__ == "__main__":
    t, p, q, s = charger(sys.argv[1] if len(sys.argv) > 1 else "donnees_brutes")
    print(f"{len(t):,} transactions, {pd.to_datetime(t[0], unit='us')} -> {pd.to_datetime(t[-1], unit='us')}")
    lignes = []
    for decalage in [0.0, 1.0]:                                   # sans / avec gestion d'inventaire
        for bp in [0.5, 1, 2, 3, 5, 10]:
            G, F = simuler(t, p, q, s, bp * 1e-4, decalage)
            lignes.append(dict(demi_ecart_pb=bp, decalage=decalage, **decomposer(t[0], G, F)))
            np.savez_compressed(f"tables/run_{bp}_{decalage:.0f}.npz", t0=t[0], G=G, F=F)
    for pas, opt in [(100_000, False), (5 * SECONDE, False), (SECONDE, True), (100_000, True)]:
        G, F = simuler(t, p, q, s, 2e-4, 0.0, pas, opt)              # sensibilité aux hypothèses
        lignes.append(dict(demi_ecart_pb=2, decalage=0.0, latence_s=pas / SECONDE, optimiste=opt,
                           **decomposer(t[0], G, F)))
    res = pd.DataFrame(lignes).fillna({"latence_s": 1.0, "optimiste": False})
    res.to_csv("tables/grille.csv", index=False)
    print(res.round(1).to_string())
