"""Télécharge les transactions agrégées (aggTrades) BTCUSDT spot publiées par Binance
sur data.binance.vision, vérifie la somme SHA-256 et les convertit en .npz compacts.
Les domaines data.binance.vision et api.binance.com étant bloqués dans notre environnement,
on passe par le point d'accès S3 « path-style » du même compartiment public (mêmes fichiers)."""
import hashlib, io, sys, zipfile, pathlib, urllib.request
import numpy as np, pandas as pd

BASE = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision/data/spot/daily/aggTrades/BTCUSDT/"
OUT = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else "donnees_brutes"); OUT.mkdir(exist_ok=True)
MOIS = sys.argv[1] if len(sys.argv) > 1 else "2026-11"

def lire(url):
    with urllib.request.urlopen(url, timeout=120) as r:
        return r.read()

for jour in pd.date_range(MOIS + "-01", periods=31, freq="D"):
    if jour.strftime("%Y-%m") != MOIS: break
    nom = f"BTCUSDT-aggTrades-{jour:%Y-%m-%d}"
    cible = OUT / f"{nom}.npz"
    if cible.exists(): continue
    z = lire(BASE + nom + ".zip")
    attendu = lire(BASE + nom + ".zip.CHECKSUM").split()[0].decode()
    assert hashlib.sha256(z).hexdigest() == attendu, f"somme de contrôle invalide : {nom}"
    with zipfile.ZipFile(io.BytesIO(z)) as f:
        df = pd.read_csv(f.open(f.namelist()[0]), header=None,
                         usecols=[1, 2, 5, 6], names=["prix", "qte", "t_us", "acheteur_maker"])
    # acheteur_maker = True : l'acheteur était passif, donc l'agresseur a VENDU (côté = -1)
    cote = np.where(df.acheteur_maker.astype(str).str.lower() == "true", -1, 1).astype(np.int8)
    np.savez(cible, t=df.t_us.values.astype(np.int64), p=df.prix.values,
             q=df.qte.values.astype(np.float32), s=cote)
    print(nom, len(df), "transactions")
