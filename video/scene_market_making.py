"""
Vidéo explicative (~5 min 30) qui suit le rapport en six parties : problématique, définitions,
méthodes, calculs, résultats, conclusion et limites. Fond bleu nuit, sous-titres incrustés,
couleurs reprises des figures du rapport. Deux langues, même animation.

Prérequis (depuis ce dossier) : python preparer.py ../tables/run_2_0.npz
Rendu :
    LANGUE=fr manim -r 1920,1080 --fps 30 -o market_making_fr scene_market_making.py Video
    LANGUE=en manim -r 1920,1080 --fps 30 -o market_making_en scene_market_making.py Video
puis la nappe sonore : python musique.py <durée> et assemblage ffmpeg (voir README).
"""
import os, re, textwrap
import numpy as np
import pandas as pd
from manim import *

L = os.environ.get("LANGUE", "fr")
NUIT, OR, BLANC, CORAIL = "#0B1A33", "#FFD23F", "#FFFFFF", "#FF6B6B"
# Mêmes teintes que le rapport (bleu, orange, vert, prune, gris), éclaircies pour le fond sombre
BLEU, ORANGE, VERT, PRUNE, GRIS = "#4FA3E0", "#F0A04B", "#3CC497", "#E0559B", "#A8AEB8"
FONT = "DejaVu Sans"
D = "../rapport/donnees/"
EX = np.load("extrait.npz"); CU = np.load("cumuls.npz")
MO = pd.read_csv(D + "markout.dat", sep=" ")
TE = pd.read_csv(D + "tendance_0.dat", sep=" ")
SH = pd.read_csv(D + "stock_hist.dat", sep=" ")


def tr(fr, en):
    return fr if L == "fr" else en


def n(x, d=0):
    """Nombre formaté : espace fine et virgule en français, virgule et point en anglais."""
    s = f"{x:,.{d}f}"
    return s.replace(",", " ").replace(".", ",").replace("-", "−") if L == "fr" else s.replace("-", "−")


def m(x, d=0, signe=False):
    """Montant : « −8 390 $ » en français, « −$8,390 » en anglais."""
    v = n(abs(x), d)
    sg = "−" if x < 0 else ("+" if signe else "")
    return f"{sg}{v} $" if L == "fr" else f"{sg}${v}"


def T_(txt, size=26, color=BLANC, **kw):
    return Text(txt, font=FONT, font_size=size, color=color, **kw)


def M_(tex, size=40, color=BLANC):
    return MathTex(tex, font_size=size, color=color)


def carte_texte(lignes, size=24, color=BLANC, stroke=GRIS, larg=None):
    g = VGroup(*[T_(l, size, c) for l, c in lignes]).arrange(DOWN, aligned_edge=LEFT, buff=0.16)
    box = RoundedRectangle(corner_radius=0.12, width=(larg or g.width) + 0.6, height=g.height + 0.45,
                           fill_color="#000000", fill_opacity=0.4, stroke_color=stroke, stroke_width=1.5)
    return VGroup(box, g)


class Video(Scene):
    # ------------------------------------------------------------ outils
    def say(self, fr, en, *anims, rt=None, extra=0.0):
        """Affiche un sous-titre, joue les animations pendant la lecture, puis attend la fin."""
        txt = tr(fr, en)
        duree = max(3.2, len(txt) / 15.5) + extra
        if getattr(self, "_sub", None) is not None:
            self.remove(self._sub)
        txt = re.sub(r"(\d) (\d{3})", "\\1\u00a0\\2", txt)
        lignes = textwrap.wrap(txt, 66)
        text = VGroup(*[T_(l, 25) for l in lignes]).arrange(DOWN, buff=0.1)
        box = RoundedRectangle(corner_radius=0.12, width=text.width + 0.6, height=text.height + 0.32,
                               fill_color="#000000", fill_opacity=0.62, stroke_width=0)
        self._sub = VGroup(box, text).to_edge(DOWN, buff=0.25)
        self.add(self._sub)
        if anims:
            r = rt or min(duree * 0.7, 3.0)
            self.play(*anims, run_time=r)
            duree -= r
        if duree > 0:
            self.wait(duree)

    def chapitre(self, k, fr, en):
        self.vider()
        c = T_(f"{k} · {tr(fr, en)}", 24, OR).to_corner(UL, buff=0.35)
        anims = [FadeIn(c)]
        if getattr(self, "_chap", None) is not None:
            anims.append(FadeOut(self._chap))
        self.play(*anims, run_time=0.6)
        self._chap = c

    def vider(self):
        garde = {getattr(self, "_chap", None), getattr(self, "_sub", None)}
        objets = [m for m in self.mobjects if m not in garde]
        if objets:
            self.play(*[FadeOut(m) for m in objets], run_time=0.6)

    def construct(self):
        self.camera.background_color = NUIT
        self.p1(); self.p2(); self.p3(); self.p4(); self.p5(); self.p6()

    # 1) Problématique ---------------------------------------------------
    def p1(self):
        titre = T_(tr("Combien rapporte la tenue\nd'un carnet d'ordres ?",
                      "How much does it pay\nto make a market?"), 50).shift(UP * 0.4)
        sous = T_(tr("Un teneur de marché simulé sur les vraies transactions BTC/USDT de Binance",
                     "A simulated market maker on real Binance BTC/USDT trades"), 24, GRIS).next_to(titre, DOWN, 0.5)
        self.play(Write(titre), run_time=2.2)
        self.say("Sur une plateforme d'échange, chaque transaction réunit quelqu'un de pressé et quelqu'un qui attendait.",
                 "On an exchange, every trade brings together someone in a hurry and someone who was waiting.",
                 FadeIn(sous))
        self.say("Celui qui attend des deux côtés à la fois, en permanence, s'appelle le teneur de marché.",
                 "The one who waits on both sides at once, all the time, is called the market maker.")
        self.play(FadeOut(titre), FadeOut(sous))
        self.chapitre(1, "Problématique", "The question")

        mid, stock = EX["mid"], EX["stock"]
        lo, hi = mid.min() * (1 - 3.5e-4), mid.max() * (1 + 3.5e-4)
        ax = Axes(x_range=[0, 600, 60], y_range=[lo, hi, (hi - lo) / 4], x_length=8.8, y_length=4.6,
                  axis_config={"color": GRIS, "include_ticks": False}, tips=False).shift(LEFT * 0.9 + UP * 0.35)
        lx = T_(tr("10 minutes réelles, 10 novembre 2026", "10 real minutes, 10 November 2026"), 20, GRIS).next_to(ax, DOWN, 0.15)
        ly = VGroup(*[T_(f"{m(v)}", 17, GRIS).next_to(ax.c2p(0, v), LEFT, 0.12)
                      for v in np.linspace(mid.min(), mid.max(), 3)])
        t = ValueTracker(1)

        def trace(serie, couleur, w):
            def f():
                i = int(t.get_value())
                pts = [ax.c2p(k, serie[k]) for k in range(0, i + 1)]
                m = VMobject(stroke_color=couleur, stroke_width=w)
                m.set_points_as_corners(pts if len(pts) > 1 else pts * 2)
                return m
            return always_redraw(f)

        prix = trace(mid, BLANC, 3)
        achat = trace(mid * (1 - 2e-4), PRUNE, 2)
        vente = trace(mid * (1 + 2e-4), PRUNE, 2)
        leg = VGroup(VGroup(Line(ORIGIN, RIGHT * 0.4, color=BLANC), T_(tr("prix milieu", "mid price"), 18)).arrange(RIGHT, buff=0.12),
                     VGroup(Line(ORIGIN, RIGHT * 0.4, color=PRUNE), T_(tr("nos deux ordres", "our two quotes"), 18)).arrange(RIGHT, buff=0.12),
                     VGroup(Dot(color=BLEU), T_(tr("achat servi", "buy filled"), 18)).arrange(RIGHT, buff=0.12),
                     VGroup(Dot(color=ORANGE), T_(tr("vente servie", "sell filled"), 18)).arrange(RIGHT, buff=0.12)
                     ).arrange(DOWN, aligned_edge=LEFT, buff=0.1).next_to(ax, UP, 0.1).align_to(ax, LEFT).shift(RIGHT * 0.3)
        leg.arrange_in_grid(1, 4, buff=0.35).next_to(ax, UP, 0.12)
        # jauge de stock
        jx = ax.get_right()[0] + 1.6
        cadre = Rectangle(width=0.6, height=4.0, stroke_color=GRIS).move_to([jx, ax.get_center()[1], 0])
        zero = DashedLine(cadre.get_left(), cadre.get_right(), color=GRIS)
        jtitre = T_(tr("stock", "inventory"), 20, GRIS).next_to(cadre, UP, 0.15)
        jlab = VGroup(T_("+0,1 BTC" if L == "fr" else "+0.1 BTC", 16, GRIS).next_to(cadre, RIGHT, 0.1).align_to(cadre, UP),
                      T_("−0,1 BTC" if L == "fr" else "−0.1 BTC", 16, GRIS).next_to(cadre, RIGHT, 0.1).align_to(cadre, DOWN))

        def jauge():
            s = stock[int(t.get_value())] / 0.1
            h = max(abs(s) * 2.0, 0.01)
            r = Rectangle(width=0.5, height=h, fill_color=BLEU if s > 0 else ORANGE, fill_opacity=0.9, stroke_width=0)
            return r.move_to(cadre.get_center() + UP * (h / 2 if s > 0 else -h / 2))
        barre = always_redraw(jauge)

        def points():
            i = t.get_value()
            g = VGroup()
            for tt, sg, px in zip(EX["t"], EX["signe"], EX["prix"]):
                if tt <= i:
                    g.add(Dot(ax.c2p(tt, px), radius=0.06, color=BLEU if sg > 0 else ORANGE))
            return g
        execs = always_redraw(points)
        self.play(Create(ax), FadeIn(ly), FadeIn(lx), FadeIn(leg), FadeIn(cadre), FadeIn(zero),
                  FadeIn(jtitre), FadeIn(jlab), run_time=1.2)
        self.add(prix, achat, vente, execs, barre)
        self.say("Voici dix vraies minutes du bitcoin. Le teneur place un achat juste sous le prix et une vente juste au-dessus.",
                 "Here are ten real minutes of bitcoin. The market maker places a buy just below the price and a sell just above.",
                 t.animate.set_value(150), rt=6, extra=0.5)
        self.say("S'il achète puis revend, il empoche la différence. Sur le papier, c'est un revenu presque mécanique.",
                 "If he buys and then sells, he pockets the difference. On paper, it is an almost mechanical income.",
                 t.animate.set_value(320), rt=6)
        self.say("Mais quand le prix baisse, ce sont les vendeurs qui viennent à lui. Il achète, encore et encore.",
                 "But when the price falls, sellers come to him. He buys, again and again.",
                 t.animate.set_value(470), rt=5.5)
        self.say("Il se retrouve chargé de bitcoins qui valent de moins en moins. C'est tout le dilemme du métier.",
                 "He ends up loaded with bitcoins that are worth less and less. That is the whole dilemma of the job.",
                 t.animate.set_value(600), rt=5)
        self.vider()
        q = carte_texte([(tr("La question", "The question"), OR),
                         (tr("Combien rapporte l'écart encaissé,", "How much does the captured spread earn,"), BLANC),
                         (tr("et combien coûtent le stock et la sélection adverse ?", "and how much do inventory and adverse selection cost?"), BLANC),
                         (tr("Un backtest honnête : vraies données, frais comptés.", "An honest backtest: real data, fees included."), GRIS)], 28, stroke=OR)
        self.play(FadeIn(q, shift=UP * 0.2))
        self.say("On va décomposer son gain en morceaux exacts, puis retirer les frais. Un résultat négatif est permis, s'il est bien compris.",
                 "We will split his profit into exact pieces, then subtract fees. A negative result is fine, as long as we understand it.", extra=0.5)

    # 2) Définitions -----------------------------------------------------
    def livre(self, base_y=-0.6):
        rng = np.random.default_rng(3)
        barres = VGroup()
        for k in range(1, 11):
            for cote, coul in ((-1, BLEU), (1, ORANGE)):
                h = 0.6 + 1.6 * rng.random() + 0.08 * k
                r = Rectangle(width=0.42, height=h, fill_color=coul, fill_opacity=0.85, stroke_width=0)
                r.move_to([cote * (0.6 * k - 0.3), base_y + h / 2, 0])
                r.cote, r.k = cote, k
                barres.add(r)
        return barres

    def p2(self):
        self.chapitre(2, "Définitions", "Definitions")
        base = -0.6
        axe = Arrow([-6.6, base, 0], [6.2, base, 0], buff=0, color=GRIS, stroke_width=2, tip_length=0.2)
        lp = T_(tr("prix", "price"), 20, GRIS).next_to(axe, RIGHT, 0.1)
        barres = self.livre(base)
        la = T_(tr("acheteurs en attente", "buyers waiting"), 22, BLEU).move_to([-4.2, 2.6, 0])
        lv = T_(tr("vendeurs en attente", "sellers waiting"), 22, ORANGE).move_to([4.2, 2.6, 0])
        self.play(GrowArrow(axe), FadeIn(lp), LaggedStart(*[GrowFromEdge(b, DOWN) for b in barres], lag_ratio=0.03), run_time=2)
        self.play(FadeIn(la), FadeIn(lv))
        self.say("Le carnet d'ordres est la liste de tous les ordres en attente : les acheteurs à gauche, les vendeurs à droite.",
                 "The order book is the list of all waiting orders: buyers on the left, sellers on the right.")
        milieu = DashedLine([0, base - 0.3, 0], [0, 2.4, 0], color=BLANC)
        lm = T_(tr("prix milieu", "mid price"), 20).next_to(milieu, UP, 0.08)
        acc = BraceBetweenPoints([-0.3, base - 0.1, 0], [0.3, base - 0.1, 0], DOWN, color=OR)
        lacc = T_(tr("écart", "spread"), 20, OR).next_to(acc, DOWN, 0.05)
        self.say("Entre le meilleur acheteur et le meilleur vendeur, il y a l'écart. Le prix milieu est au centre.",
                 "Between the best buyer and the best seller lies the spread. The mid price sits in the middle.",
                 Create(milieu), FadeIn(lm), GrowFromCenter(acc), FadeIn(lacc))
        pb = carte_texte([(tr("Point de base", "Basis point"), OR),
                          ("1 pb = 0,01 %" if L == "fr" else "1 bp = 0.01%", BLANC),
                          (tr("≈ 6 $ pour un bitcoin à 60 000 $", "≈ $6 for a bitcoin at $60,000"), GRIS)], 20, stroke=OR).to_corner(UR, buff=0.4).shift(DOWN * 0.5)
        self.say("Sur BTC/USDT, l'écart vaut presque toujours un centime. On mesure les distances en points de base : un pb, c'est 0,01 %.",
                 "On BTC/USDT the spread is almost always one cent. We measure distances in basis points: one bp is 0.01%.",
                 FadeOut(la), FadeOut(lv), FadeIn(pb))
        self.play(FadeOut(pb))
        d = 3.3
        nos = VGroup(*[Rectangle(width=0.24, height=3.0, fill_color=PRUNE, fill_opacity=1, stroke_width=0)
                       .move_to([s * d, base + 1.5, 0]) for s in (-1, 1)])
        lnos = VGroup(T_(tr("notre achat", "our buy"), 20, PRUNE).next_to(nos[0], UP, 0.1),
                      T_(tr("notre vente", "our sell"), 20, PRUNE).next_to(nos[1], UP, 0.1))
        fl = VGroup(DoubleArrow([-d, base - 0.75, 0], [0, base - 0.75, 0], buff=0, color=GRIS, stroke_width=2, tip_length=0.15),
                    DoubleArrow([0, base - 0.75, 0], [d, base - 0.75, 0], buff=0, color=GRIS, stroke_width=2, tip_length=0.15))
        ld = VGroup(M_(r"\delta", 30).next_to(fl[0], DOWN, 0.05), M_(r"\delta", 30).next_to(fl[1], DOWN, 0.05))
        self.play(FadeOut(acc), FadeOut(lacc))
        self.say("Le teneur de marché ajoute un ordre de chaque côté, à la distance delta du prix milieu : c'est son demi-écart.",
                 "The market maker adds one order on each side, at distance delta from the mid: his half-spread.",
                 FadeIn(nos), FadeIn(lnos), GrowFromCenter(fl[0]), GrowFromCenter(fl[1]), FadeIn(ld))
        self.say("Chaque fois qu'il est servi, il gagne delta, à condition que le prix n'ait pas bougé entre-temps.",
                 "Each time he is filled he earns delta, provided the price has not moved in the meantime.")
        # sélection adverse : un vendeur pressé traverse le carnet
        fleche = Arrow([0.4, base - 1.25, 0], [-4.4, base - 1.25, 0], buff=0, color=BLANC, stroke_width=6)
        lf = T_(tr("vendeur pressé", "aggressive seller"), 20).next_to(fleche, RIGHT, 0.15)
        manges = [b for b in barres if b.cote < 0 and b.k <= 7]
        self.say("Mais il n'est servi que si quelqu'un vient jusqu'à lui. Ici, un gros vendeur pressé traverse tout le carnet.",
                 "But he is only filled if someone comes all the way to him. Here a large hurried seller sweeps through the book.",
                 GrowArrow(fleche), FadeIn(lf), *[b.animate.set_opacity(0.12) for b in manges], nos[0].animate.set_color(BLEU), rt=2.5)
        self.play(*[m.animate.shift(LEFT * 1.9) for m in (milieu, lm, nos[1], lnos[1])], run_time=1.5)
        sa = carte_texte([(tr("Sélection adverse", "Adverse selection"), PRUNE),
                          (tr("être servi surtout au mauvais moment :", "being filled mostly at the wrong time:"), BLANC),
                          (tr("juste avant que le prix continue contre nous", "just before the price keeps moving against us"), BLANC)], 20, stroke=PRUNE).to_corner(UR, buff=0.4).shift(DOWN * 0.4)
        self.say("Notre achat est servi... et le prix continue de baisser. C'est la sélection adverse : on traite surtout au mauvais moment.",
                 "Our buy gets filled... and the price keeps falling. That is adverse selection: we trade mostly at the wrong moment.",
                 FadeOut(lm), FadeOut(lnos), FadeIn(sa))
        inv = carte_texte([(tr("Inventaire (stock)", "Inventory"), GRIS),
                           (tr("les bitcoins détenus après les achats", "the bitcoins held after buying"), BLANC),
                           (tr("limité ici à 0,1 BTC de chaque côté", "capped here at 0.1 BTC either way") if True else "", BLANC)], 20).to_corner(UL, buff=0.4).shift(DOWN * 0.6)
        self.say("Et il garde ce bitcoin en stock. Tant que son inventaire n'est pas nul, chaque mouvement du prix change sa richesse : c'est le risque de stock.",
                 "And he keeps that bitcoin in inventory. As long as his inventory is not zero, every price move changes his wealth: that is inventory risk.",
                 FadeIn(inv))

    # 3) Méthodes --------------------------------------------------------
    def p3(self):
        self.chapitre(3, "Méthodes", "Method")
        src = carte_texte([("Binance · BTC/USDT", OR),
                           (tr("1er au 30 novembre 2026", "1 to 30 November 2026"), BLANC),
                           (tr(f"{n(33784026)} transactions", f"{n(33784026)} trades"), BLANC),
                           (tr("archive publique officielle", "official public archive"), GRIS),
                           (tr("aucun compte, aucun ordre réel", "no account, no real order"), GRIS)], 24, stroke=OR).to_edge(LEFT, buff=0.5).shift(UP * 0.6)
        self.play(FadeIn(src, shift=RIGHT * 0.2))
        self.say("Les données : toutes les transactions BTC/USDT de Binance en novembre 2026, publiées gratuitement. Près de 34 millions de lignes.",
                 "The data: every BTC/USDT trade on Binance in November 2026, published for free. Almost 34 million rows.")
        j, p = CU["jour"], CU["prix"]
        ax = Axes(x_range=[0, 30, 5], y_range=[54000, 82000, 7000], x_length=6.2, y_length=3.6,
                  axis_config={"color": GRIS, "include_ticks": False}, tips=False).to_edge(RIGHT, buff=0.6).shift(UP * 0.6)
        courbe = VMobject(stroke_color=BLANC, stroke_width=3).set_points_as_corners([ax.c2p(a, b) for a, b in zip(j, p)])
        l1 = T_(f"{m(77582)}", 20).next_to(ax.c2p(0, 77582), UP, 0.1).shift(RIGHT * 0.5)
        l2 = T_(f"{m(59613)}", 20).next_to(ax.c2p(30, 59613), DOWN, 0.1).shift(LEFT * 0.4)
        l3 = T_("−23 %", 34, CORAIL).move_to(ax.c2p(19, 76000))
        lx = T_(tr("jours de novembre", "days of November"), 18, GRIS).next_to(ax, DOWN, 0.1)
        self.say("Ce mois-là, le bitcoin passe de 77 582 à 59 613 dollars. Une forte baisse, idéale pour mettre le teneur à l'épreuve.",
                 "That month bitcoin fell from $77,582 to $59,613. A steep drop, ideal for stress-testing the market maker.",
                 Create(ax), Create(courbe), FadeIn(l1), FadeIn(lx), rt=3)
        self.play(FadeIn(l2), FadeIn(l3))
        self.wait(0.8)
        self.vider()
        regles = [(tr("0,01 BTC par ordre, stock limité à 0,1 BTC", "0.01 BTC per order, inventory capped at 0.1 BTC"), BLANC),
                  (tr("prix recalculés une fois par seconde", "quotes updated once per second"), BLANC),
                  (tr("servi seulement si le prix passe à travers l'ordre", "filled only if the price trades through the order"), BLANC),
                  (tr("demi-écart testé de 0,5 à 10 pb", "half-spread tested from 0.5 to 10 bp"), BLANC),
                  (tr("frais de Binance retirés à la fin", "Binance fees subtracted at the end"), BLANC)]
        rg = VGroup(*[VGroup(T_(f"{k + 1}", 26, OR), T_(t_, 26, c)).arrange(RIGHT, buff=0.35) for k, (t_, c) in enumerate(regles)]
                    ).arrange(DOWN, aligned_edge=LEFT, buff=0.32).shift(UP * 0.5)
        self.play(LaggedStart(*[FadeIn(r, shift=RIGHT * 0.2) for r in rg[:2]], lag_ratio=0.4), run_time=1.4)
        self.say("Le teneur simulé affiche un achat et une vente de 0,01 bitcoin, sans jamais détenir plus de 0,1 bitcoin. Il met ses prix à jour chaque seconde.",
                 "The simulated maker quotes a buy and a sell of 0.01 bitcoin, never holding more than 0.1 bitcoin. He updates his prices every second.")
        self.play(FadeIn(rg[2], shift=RIGHT * 0.2))
        self.say("Règle prudente : son ordre n'est servi que si une transaction passe strictement à travers son prix. Sa place dans la file d'attente n'importe alors plus.",
                 "A cautious rule: his order is filled only if a trade goes strictly through his price. His place in the queue then no longer matters.")
        self.play(LaggedStart(*[FadeIn(r, shift=RIGHT * 0.2) for r in rg[3:]], lag_ratio=0.4), run_time=1.2)
        self.say("On fait varier l'écart affiché, et on compare un teneur naïf à un teneur qui décale ses prix selon son stock.",
                 "We vary the quoted spread, and compare a naive maker with one who shifts his prices according to his inventory.")

    # 4) Calculs ---------------------------------------------------------
    def p4(self):
        self.chapitre(4, "Calculs", "The maths")
        f1 = M_(r"\Pi \;=\; \sum_i s_i\,x_i\,(m_T - p_i)", 48).shift(UP * 2.0)
        leg = T_(tr("s = +1 achat, −1 vente · x quantité · p prix · m prix milieu",
                    "s = +1 buy, −1 sell · x size · p price · m mid price"), 20, GRIS).next_to(f1, DOWN, 0.3)
        self.play(Write(f1), FadeIn(leg), run_time=2)
        self.say("Le gain total est la somme, sur toutes les exécutions, de l'écart entre le prix final et le prix payé.",
                 "The total profit is the sum, over all fills, of the gap between the final price and the price paid.")
        f2 = MathTex(r"m_T - p_i \;=\;", r"(m^c_i - p_i)", r"\;+\;", r"(m_{t_i+\tau} - m^c_i)", r"\;+\;",
                     r"(m_T - m_{t_i+\tau})", font_size=40).shift(UP * 0.3)
        f2[1].set_color(VERT); f2[3].set_color(PRUNE); f2[5].set_color(GRIS)
        b1 = Brace(f2[1], DOWN, color=VERT); t1 = T_(tr("écart encaissé", "captured spread"), 20, VERT).next_to(b1, DOWN, 0.08)
        b2 = Brace(f2[3], DOWN, color=PRUNE); t2 = T_(tr("sélection adverse", "adverse selection"), 20, PRUNE).next_to(b2, DOWN, 0.08)
        b3 = Brace(f2[5], DOWN, color=GRIS); t3 = T_(tr("risque de stock", "inventory risk"), 20, GRIS).next_to(b3, DOWN, 0.08)
        self.say("On coupe cet écart en trois morceaux qui s'emboîtent exactement, sans aucun reste.",
                 "We split that gap into three pieces that fit together exactly, with nothing left over.", Write(f2), rt=2.5)
        self.say("D'abord l'écart encaissé : la distance entre le prix milieu au moment de coter et notre prix.",
                 "First the captured spread: the distance between the mid when we quoted and our price.", GrowFromCenter(b1), FadeIn(t1))
        self.say("Ensuite la sélection adverse : de combien le prix a bougé contre nous dans les dix secondes qui suivent.",
                 "Then adverse selection: how far the price moved against us in the following ten seconds.", GrowFromCenter(b2), FadeIn(t2))
        self.say("Enfin le risque de stock : ce que gagne ou perd le bitcoin gardé ensuite, jusqu'à la fin.",
                 "Finally inventory risk: what the bitcoin we kept gains or loses afterwards, until the end.", GrowFromCenter(b3), FadeIn(t3))
        self.vider()
        # ordre de grandeur : écart contre frais sur une exécution
        titre = T_(tr("Une exécution de 0,01 BTC à 60 000 $, demi-écart 2 pb", "One 0.01 BTC fill at $60,000, half-spread 2 bp"), 28).shift(UP * 2.3)
        base = DOWN * 1.9
        e = Rectangle(width=1.6, height=0.12 / 0.45 * 2.9, fill_color=VERT, fill_opacity=0.95, stroke_width=0)
        f = Rectangle(width=1.6, height=2.9, fill_color=CORAIL, fill_opacity=0.95, stroke_width=0)
        e.move_to(base + LEFT * 2 + UP * e.height / 2); f.move_to(base + RIGHT * 2 + UP * f.height / 2)
        le = VGroup(T_(tr("écart encaissé", "spread earned"), 22, VERT), T_("0,12 $" if L == "fr" else "$0.12", 30)).arrange(DOWN, buff=0.1).next_to(e, UP, 0.15)
        lf = VGroup(T_(tr("frais (7,5 pb)", "fees (7.5 bp)"), 22, CORAIL), T_("0,45 $" if L == "fr" else "$0.45", 30)).arrange(DOWN, buff=0.1).next_to(f, UP, 0.15)
        sol = Line(base + LEFT * 3.5, base + RIGHT * 3.5, color=GRIS)
        self.play(FadeIn(titre), Create(sol))
        self.say("Un ordre de grandeur. Placé à 12 dollars du prix milieu, le teneur gagne 12 centimes par exécution de 0,01 bitcoin.",
                 "An order of magnitude. Placed $12 from the mid, the maker earns 12 cents per 0.01 bitcoin fill.", GrowFromEdge(e, DOWN), FadeIn(le))
        self.say("Les frais d'un compte qui paie en BNB, 7,5 pb, coûtent 45 centimes sur la même exécution : près de quatre fois plus.",
                 "The fees of an account paying in BNB, 7.5 bp, cost 45 cents on the same fill: almost four times more.", GrowFromEdge(f, DOWN), FadeIn(lf))

    # 5) Résultats -------------------------------------------------------
    def p5(self):
        self.chapitre(5, "Résultats", "Results")
        j = CU["jour"]
        ax = Axes(x_range=[0, 30, 5], y_range=[-24000, 16000, 8000], x_length=9.0, y_length=4.9,
                  axis_config={"color": GRIS, "include_ticks": False}, tips=False).shift(UP * 0.35 + LEFT * 1.3)
        ly = VGroup(*[T_(f"{m(v)}", 16, GRIS).next_to(ax.c2p(0, v), LEFT, 0.1) for v in (-16000, -8000, 0, 8000, 16000)])
        zero = DashedLine(ax.c2p(0, 0), ax.c2p(30, 0), color=GRIS, stroke_width=1.5)
        lx = T_(tr("jours de novembre · demi-écart 2 pb", "days of November · half-spread 2 bp"), 18, GRIS).next_to(ax, DOWN, 0.12)
        tE, tA, tB = ValueTracker(0.01), ValueTracker(0.01), ValueTracker(0.01)

        def courbe(y, coul, t, w=4):
            def f():
                k = max(2, int(np.searchsorted(j, t.get_value())) + 1)
                m = VMobject(stroke_color=coul, stroke_width=w)
                m.set_points_as_corners([ax.c2p(a, b) for a, b in zip(j[:k], y[:k])])
                return m
            return always_redraw(f)

        def etiquette(y, coul, texte, t):
            return always_redraw(lambda: T_(texte, 20, coul).next_to(
                ax.c2p(t.get_value(), y[min(len(y) - 1, int(np.searchsorted(j, t.get_value())))]), RIGHT, 0.12))

        cE, cA, cB = courbe(CU["E"], VERT, tE), courbe(CU["A"], PRUNE, tA), courbe(CU["brut"], BLEU, tB, 5)
        self.play(Create(ax), FadeIn(ly), Create(zero), FadeIn(lx))
        self.add(cE, etiquette(CU["E"], VERT, tr("écart encaissé", "spread earned"), tE))
        self.say("Voici le résultat sur tout le mois. L'écart encaissé monte régulièrement, jour après jour.",
                 "Here is the result over the whole month. The captured spread climbs steadily, day after day.",
                 tE.animate.set_value(30), rt=5.5)
        self.add(cA, etiquette(CU["A"], PRUNE, tr("sélection adverse", "adverse selection"), tA))
        self.say("Mais la sélection adverse descend encore plus vite. Chaque exécution arrive au mauvais moment.",
                 "But adverse selection falls even faster. Every fill arrives at the wrong moment.",
                 tA.animate.set_value(30), rt=5.5)
        self.add(cB, etiquette(CU["brut"], BLEU, tr("gain total", "total profit"), tB))
        self.say("La somme, avant tout frais, glisse sous zéro et n'en remonte jamais.",
                 "The sum, before any fees, slips below zero and never comes back.",
                 tB.animate.set_value(30), rt=5)
        bilan = carte_texte([(tr("Novembre 2026, avant frais", "November 2026, before fees"), OR),
                             (f"{tr('écart', 'spread')}            {m(13791, signe=True)}", VERT),
                             (f"{tr('sél. adverse', 'adverse sel.')}   {m(-22400)}", PRUNE),
                             (f"{tr('stock', 'inventory')}             {m(220, signe=True)}", GRIS),
                             (f"{tr('total', 'total')}             {m(-8390)}", BLEU),
                             (f"{tr('après frais BNB', 'after BNB fees')}  {m(-60084)}", CORAIL)], 21, stroke=OR).to_edge(RIGHT, buff=0.3).shift(UP * 0.4)
        self.say("Bilan : 13 791 dollars d'écart, 22 400 de sélection adverse, un stock presque neutre. Moins 8 390 dollars avant frais, moins 60 084 après.",
                 "Bottom line: $13,791 of spread, $22,400 of adverse selection, a near-neutral inventory. Minus $8,390 before fees, minus $60,084 after.",
                 FadeIn(bilan, shift=LEFT * 0.2), extra=1)
        self.vider()

        # Élargir l'écart : moins d'exécutions, même perte par dollar
        deltas = ["0,5", "1", "2", "3", "5"] if L == "fr" else ["0.5", "1", "2", "3", "5"]
        execs = [2720314, 1971938, 775625, 317484, 72011]
        brut = [-1.37, -1.31, -1.22, -1.17, -1.29]
        tg = T_(tr("exécutions sur le mois", "fills over the month"), 22, BLEU).move_to([-3.4, 2.5, 0])
        td = T_(tr("gain par dollar échangé (pb)", "profit per dollar traded (bp)"), 22, PRUNE).move_to([3.4, 2.5, 0])
        bars_g, bars_d, labs = VGroup(), VGroup(), VGroup()
        for k, (dl, ex, b) in enumerate(zip(deltas, execs, brut)):
            x1, x2 = -5.4 + k * 1.0, 1.4 + k * 1.0
            h1 = 3.4 * ex / execs[0]; h2 = 3.4 * abs(b) / 1.5
            r1 = Rectangle(width=0.62, height=max(h1, 0.03), fill_color=BLEU, fill_opacity=0.9, stroke_width=0).move_to([x1, -1.2 + h1 / 2, 0])
            r2 = Rectangle(width=0.62, height=h2, fill_color=PRUNE, fill_opacity=0.9, stroke_width=0).move_to([x2, 1.6 - h2 / 2, 0])
            bars_g.add(r1); bars_d.add(r2)
            labs.add(T_(dl, 18, GRIS).move_to([x1, -1.5, 0]), T_(dl, 18, GRIS).move_to([x2, 1.85, 0]),
                     T_(n(b, 2), 17).next_to(r2, DOWN, 0.08))
        lx1 = T_(tr("demi-écart (pb)", "half-spread (bp)"), 18, GRIS).move_to([-3.4, -1.9, 0])
        sol1 = Line([-5.9, -1.2, 0], [-0.9, -1.2, 0], color=GRIS); sol2 = Line([0.9, 1.6, 0], [5.9, 1.6, 0], color=GRIS)
        self.play(FadeIn(tg), FadeIn(td), Create(sol1), Create(sol2), FadeIn(lx1), FadeIn(VGroup(*labs[0::3], *labs[1::3])))
        self.say("Et si le teneur affichait un écart plus large ? Il traite beaucoup moins : de 2,7 millions d'exécutions à 72 000.",
                 "What if the maker quoted a wider spread? He trades far less: from 2.7 million fills down to 72,000.",
                 LaggedStart(*[GrowFromEdge(r, DOWN) for r in bars_g], lag_ratio=0.2), rt=3)
        self.say("Mais par dollar échangé, la perte ne bouge presque pas : autour de 1,2 à 1,4 point de base, quel que soit l'écart.",
                 "But per dollar traded the loss barely moves: around 1.2 to 1.4 basis points, whatever the spread.",
                 LaggedStart(*[GrowFromEdge(r, UP) for r in bars_d], lag_ratio=0.2), FadeIn(VGroup(*labs[2::3])), rt=3)
        self.say("Avec un écart large, les seules exécutions qui restent sont celles où le prix a fait un grand saut : les pires.",
                 "With a wide spread, the only fills left are those where the price made a big jump: the worst ones.")
        self.vider()

        # Après une exécution : le prix continue contre nous
        ax2 = Axes(x_range=[0, 9, 1], y_range=[-1.6, 0.2, 0.4], x_length=8.5, y_length=4.2,
                   axis_config={"color": GRIS, "include_ticks": False}, tips=False).shift(UP * 0.4)
        hs = ["0", "1", "2", "5", "10", "20", "30", "60", "120", "300"]
        lxs = VGroup(*[T_(h, 16, GRIS).next_to(ax2.c2p(k, -1.6), DOWN, 0.1) for k, h in enumerate(hs)])
        lys = VGroup(*[T_(n(v, 1), 16, GRIS).next_to(ax2.c2p(0, v), LEFT, 0.1) for v in (-1.5, -1.0, -0.5, 0.0)])
        tx = T_(tr("secondes après l'exécution", "seconds after the fill"), 18, GRIS).next_to(lxs, DOWN, 0.1)
        ty = T_(tr("gain moyen par exécution (pb)", "average profit per fill (bp)"), 18, GRIS).next_to(ax2, UP, 0.1)
        z0 = DashedLine(ax2.c2p(0, 0), ax2.c2p(9, 0), color=GRIS)
        mo = VMobject(stroke_color=PRUNE, stroke_width=5).set_points_as_corners([ax2.c2p(k, v) for k, v in enumerate(MO["d2"])])
        pts = VGroup(*[Dot(ax2.c2p(k, v), radius=0.06, color=PRUNE) for k, v in enumerate(MO["d2"])])
        self.play(Create(ax2), FadeIn(lxs), FadeIn(lys), FadeIn(tx), FadeIn(ty), Create(z0))
        self.say("Regardons ce qui se passe juste après une exécution. Dès la seconde suivante, le prix est déjà passé de l'autre côté de notre ordre.",
                 "Let us look at what happens right after a fill. By the next second, the price has already moved past our order.",
                 Create(mo), FadeIn(pts), rt=4)
        self.say("Dix secondes plus tard, chaque exécution perd en moyenne 1,3 point de base. L'écart encaissé est perdu, et au-delà.",
                 "Ten seconds later, each fill loses 1.3 basis points on average. The captured spread is gone, and more.")
        self.vider()

        # Quand le prix tend fortement
        tt = T_(tr("Heures classées selon l'amplitude du mouvement du prix", "Hours ranked by how much the price moved"), 24).shift(UP * 2.6)
        base = UP * 1.3
        grp = VGroup()
        for k, row in TE.iterrows():
            x = -4.6 + k * 2.3
            h = 2.7 * abs(row.brut) / 36
            r = Rectangle(width=1.0, height=h, fill_color=BLEU, fill_opacity=0.9, stroke_width=0).move_to([x, base[1] - h / 2, 0])
            lab = T_(f"{n(row.rdt_abs_pb, 0 if row.rdt_abs_pb > 10 else 1)} pb" if L == "fr" else f"{n(row.rdt_abs_pb, 0 if row.rdt_abs_pb > 10 else 1)} bp", 18, GRIS).move_to([x, base[1] + 0.3, 0])
            val = T_(f"{m(row.brut, 1)}", 18).next_to(r, DOWN, 0.08)
            grp.add(VGroup(r, lab, val))
        sol = Line([-5.6, base[1], 0], [5.6, base[1], 0], color=GRIS)
        cap = T_(tr("gain moyen par heure", "average profit per hour"), 18, GRIS).next_to(sol, LEFT, 0.1).shift(UP * 0.3 + RIGHT * 1.3)
        self.play(FadeIn(tt), Create(sol))
        self.say("Et quand le prix tend fortement ? Dans les heures calmes, le teneur perd à peine un dollar par heure.",
                 "And when the price trends hard? In calm hours, the maker loses barely one dollar per hour.",
                 FadeIn(grp[0][1]), GrowFromEdge(grp[0][0], UP), FadeIn(grp[0][2]))
        self.say("Plus le prix bouge, plus il traite, et plus la sélection adverse l'emporte. Dans les heures les plus agitées, il perd 36 dollars par heure.",
                 "The more the price moves, the more he trades, and the more adverse selection wins. In the wildest hours he loses $36 per hour.",
                 LaggedStart(*[AnimationGroup(FadeIn(g[1]), GrowFromEdge(g[0], UP), FadeIn(g[2])) for g in grp[1:]], lag_ratio=0.35), rt=4)
        self.vider()

        # Gestion d'inventaire
        tt = T_(tr("Décaler ses prix selon son stock", "Shifting quotes with inventory"), 26).shift(UP * 2.6)
        base_y, bw = -1.3, 0.22
        hist = VGroup()
        for _, row in SH.iterrows():
            x = row.centre * 55
            for col, coul, dx in (("part0", BLEU, -bw / 2), ("part1", ORANGE, bw / 2)):
                h = max(row[col] * 0.11, 0.005)
                hist.add(Rectangle(width=bw, height=h, fill_color=coul, fill_opacity=0.9, stroke_width=0).move_to([x + dx, base_y + h / 2, 0]))
        sol = Line([-6.2, base_y, 0], [6.2, base_y, 0], color=GRIS)
        lab = VGroup(*[T_(s, 18, GRIS).move_to([v * 55, base_y - 0.3, 0]) for v, s in
                       ((-0.1, "−0,1" if L == "fr" else "−0.1"), (0, "0"), (0.1, "+0,1" if L == "fr" else "+0.1"))])
        ls = T_(tr("stock (BTC) · part du temps", "inventory (BTC) · share of time"), 18, GRIS).next_to(lab, DOWN, 0.1)
        leg = VGroup(VGroup(Square(0.2, fill_color=BLEU, fill_opacity=1, stroke_width=0), T_(tr("naïf", "naive"), 20)).arrange(RIGHT, buff=0.12),
                     VGroup(Square(0.2, fill_color=ORANGE, fill_opacity=1, stroke_width=0), T_(tr("avec gestion d'inventaire", "with inventory control"), 20)).arrange(RIGHT, buff=0.12)
                     ).arrange(RIGHT, buff=0.6).next_to(tt, DOWN, 0.15)
        self.play(FadeIn(tt), Create(sol), FadeIn(lab), FadeIn(ls), FadeIn(leg))
        self.say("Dernier essai : le teneur décale ses deux prix quand il est chargé, pour attirer les ordres qui le ramènent vers zéro.",
                 "One last try: the maker shifts both prices when he is loaded, to attract orders that bring him back to zero.",
                 LaggedStart(*[GrowFromEdge(r, DOWN) for r in hist], lag_ratio=0.01), rt=3)
        res = carte_texte([(tr("risque horaire : −30 %", "hourly risk: −30%"), VERT),
                           (tr(f"perte : {m(-10225)} au lieu de {m(-8390)}", f"loss: {m(-10225)} instead of {m(-8390)}"), CORAIL)], 19, stroke=GRIS).to_edge(RIGHT, buff=0.2).shift(UP * 0.7)
        self.say("Son stock reste bien plus petit, et son résultat varie 30 % de moins. Mais la perte ne diminue pas : il traite plus, et paie plus de sélection adverse.",
                 "His inventory stays much smaller, and his result swings 30% less. But the loss does not shrink: he trades more, and pays more adverse selection.",
                 FadeIn(res))

    # 6) Conclusion et limites -------------------------------------------
    def p6(self):
        self.chapitre(6, "Conclusion et limites", "Conclusion and limits")
        c = carte_texte([(tr("À retenir", "Key takeaway"), OR),
                         (tr("L'écart encaissé est réel, mais la sélection adverse le reprend.", "The captured spread is real, but adverse selection takes it back."), BLANC),
                         (tr("Le risque de stock reste petit grâce à la limite d'inventaire.", "Inventory risk stays small thanks to the position cap."), BLANC),
                         (tr("Avec les frais, le teneur simple perd de l'argent.", "After fees, the simple market maker loses money."), BLANC)], 26, stroke=OR).shift(UP * 1.2)
        self.play(FadeIn(c, shift=UP * 0.2))
        self.say("Tenir un carnet d'ordres ne rapporte rien à un acteur lent : l'écart est réel, mais la sélection adverse le reprend avec intérêts.",
                 "Making a market pays nothing to a slow player: the spread is real, but adverse selection takes it back with interest.", extra=0.5)
        self.say("Les vrais teneurs de marché gagnent ailleurs : une latence de quelques microsecondes, une place en tête de file, des remises sur frais.",
                 "Real market makers earn elsewhere: microsecond latency, a place at the front of the queue, fee rebates.")
        self.vider()
        lim = carte_texte([(tr("Limites", "Limits"), OR),
                           (tr("· pas de carnet complet : le prix milieu est reconstruit", "· no full order book: the mid price is rebuilt"), BLANC),
                           (tr("· règle d'exécution prudente, latence d'une seconde", "· cautious fill rule, one-second latency"), BLANC),
                           (tr("· un seul mois, en forte baisse, une seule paire", "· a single month, falling hard, one pair"), BLANC),
                           (tr("· frais VIP traités comme des ordres de grandeur", "· VIP fees treated as orders of magnitude"), BLANC)], 26, stroke=GRIS).shift(UP * 0.9)
        self.play(FadeIn(lim, shift=UP * 0.2))
        self.say("Les limites sont dites franchement : on ne voit que les transactions, pas le carnet complet, et la latence d'une seconde est celle d'un particulier.",
                 "The limits, stated plainly: we only see trades, not the full book, and a one-second latency is that of an individual.")
        self.say("Une variante plus rapide et une règle plus optimiste ne changent pas la conclusion. Un mois calme pourrait nuancer les chiffres.",
                 "A faster variant and a more optimistic rule do not change the conclusion. A calm month might shade the numbers.")
        self.vider()
        fin = VGroup(T_(tr("Combien rapporte la tenue d'un carnet d'ordres ?", "How much does it pay to make a market?"), 34),
                     T_(tr("Données publiques Binance · simulation, aucun ordre réel", "Public Binance data · simulation, no real order"), 22, GRIS)).arrange(DOWN, buff=0.4)
        self.remove(self._sub); self._sub = None
        self.play(FadeIn(fin), run_time=1.2)
        self.wait(3.5)
        self.play(FadeOut(fin), FadeOut(self._chap), run_time=1.5)
