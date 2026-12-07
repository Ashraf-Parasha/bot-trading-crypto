# Bot de trading crypto

**Market making sur BTC/USDT : combien rapporte vraiment la tenue d'un carnet d'ordres ?**
Finance de marché · microstructure · simulation historique haute fréquence · Python, NumPy, pandas, Numba, Manim

![Décomposition du gain du teneur de marché en novembre 2026](figures/decomposition_gain.png)

📄 [Rapport PDF (7 pages)](rapport/rapport.pdf) · 🎬 Vidéo explicative : [français (6 min 12)](video/market_making_video_fr.mp4) · [anglais (5 min 43)](video/market_making_video_en.mp4) · 🇬🇧 [Version anglaise de ce projet](https://github.com/Ashraf-Parasha/crypto-trading-bot)

## Problématique

Un teneur de marché (market maker) affiche en permanence un prix d'achat et un prix de vente, et encaisse
l'écart entre les deux. Sur le papier, c'est un revenu presque mécanique. **Combien rapporte réellement
l'écart encaissé, et combien coûtent le risque de stock et la sélection adverse ?**

## Réponse en une ligne

Sur tout le mois de novembre 2026, le bot encaisse **13 791 $ d'écart**, mais la **sélection adverse lui en
reprend 22 400 $** : chaque exécution perd environ 1,3 point de base dix secondes plus tard, quel que soit
l'écart affiché. Gain brut **−1,22 pb du volume**, et franchement négatif après frais.

## Données et sources

- **Toutes les transactions BTC/USDT au comptant de Binance en novembre 2026** : 33,8 millions de
  transactions agrégées, archive publique officielle de Binance (`data.binance.vision`), lue par l'adresse
  S3 du même compartiment, somme de contrôle SHA-256 vérifiée pour chacun des 30 fichiers.
- Simulation uniquement : aucun compte, aucune clé API, aucun ordre réel.

## Méthode

1. **Bot simulé** : un achat et une vente de 0,01 BTC autour du prix milieu, recalculés chaque seconde,
   stock limité à ±0,1 BTC, latence d'une seconde ; un ordre n'est servi que si le marché passe à travers son prix.
2. **Décomposition exacte du gain** : `Π = Σ sᵢ xᵢ (m_T − pᵢ)` se découpe en écart encaissé (mᵢ − pᵢ),
   sélection adverse (m_{t+τ} − mᵢ) et risque de stock (m_T − m_{t+τ}).
3. **Balayage** du demi-écart de 0,5 à 10 pb, courbes de « markout » (gain moyen d'une exécution de 0 à 300 s après).
4. **Gestion d'inventaire** : décalage des deux prix selon le stock (version linéaire simplifiée du modèle d'Avellaneda et Stoikov, 2008).
5. **Frais** de Binance retirés à la fin (VIP, BNB, standard).

## Résultats

Demi-écart 2 pb, 0,01 BTC par ordre, stock limité à 0,1 BTC, latence 1 s :

| Composante | Novembre 2026 |
|---|---|
| Écart encaissé | +13 791 $ |
| Sélection adverse (10 s) | −22 400 $ |
| Risque de stock | +220 $ |
| **Gain brut** | **−8 390 $ (−1,22 pb du volume)** |
| Net, frais BNB 7,5 pb | −60 084 $ |

Élargir l'écart ne sauve pas le bot : avec un écart large, les seules exécutions restantes sont celles où
le prix fait un grand saut, les pires. La gestion d'inventaire réduit le risque de stock de 30 % mais pas la perte.

## Limites

- Pas de carnet d'ordres complet : le prix milieu est reconstruit à partir des transactions.
- Règle d'exécution prudente et latence d'une seconde, celle d'un particulier, pas d'un professionnel colocalisé.
- Un seul mois, en forte baisse, et une seule paire.
- Pas de remise sur frais ni de file d'attente au meilleur prix, dont bénéficient les teneurs de marché professionnels.

## Reproduire

```bash
pip install -r requirements.txt
python telecharger.py 2026-11 donnees_brutes   # 30 fichiers officiels (environ 680 Mo une fois convertis), SHA-256 vérifiée
python market_making.py donnees_brutes          # simulations, environ 30 s (écrit tables/)
python analyse.py                               # tables du rapport, results.json
python figure_readme.py                         # figure de ce README
cd rapport && pdflatex rapport.tex && pdflatex rapport.tex
```

Vidéo (facultatif, Manim) :

```bash
cd video
python preparer.py ../tables/run_2_0.npz      # extrait de 10 min et cumuls du mois
LANGUE=fr manim -r 1920,1080 --fps 30 -o market_making_fr scene_market_making.py Video
LANGUE=en manim -r 1920,1080 --fps 30 -o market_making_en scene_market_making.py Video
python musique.py 375                          # nappe sonore synthétisée en NumPy -> musique.wav
```

## Structure du dépôt

| Fichier | Rôle |
|---|---|
| `telecharger.py` | Téléchargement de l'archive Binance et vérification des sommes de contrôle |
| `market_making.py` | Moteur de simulation historique (Numba), grille de demi-écarts, gestion d'inventaire |
| `analyse.py` | Décomposition du gain, courbes de markout, tables du rapport |
| `figure_readme.py` | Figure d'en-tête du README |
| `video/` | Vidéo explicative bilingue, sa scène et sa musique |
| `rapport/` | Rapport de 7 pages et sa source LaTeX |

---

Bilal Ashraf · Master en Ingénierie Mathématique, Université Côte d'Azur
