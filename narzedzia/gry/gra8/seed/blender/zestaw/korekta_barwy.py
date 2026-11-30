#!/usr/bin/env python3
"""Korekta barwy zieleni na gotowym renderze (20.11.2026, stary dąb etap A, K2 i T1 bramki dębu).

Dlaczego po renderze, a nie w kolorach materiału: kolory liści dębu leżą przy brzegu sRGB (niebieski 0), więc ×1,14 chromy w hex
dawało w Cycles + AgX niższą chromę i wyższą jasność (render 20.11: C 46 → 44, L50 41 → 46, K2 +4,3 → −6,5). Ta sama zmiana
w CIELAB na pikselach renderu daje dokładnie to, co sprawdziła bramka (K2 4,33 → 0,17–0,68, T1 zielone).

Zieleń = piksele o barwie h 70–170° i C* > 6 (pień, gałęzie i tło bez zmian): C* × k, h + dh stopni, L* + kl · max(0, L* − l0).
Użycie: python3 korekta_barwy.py <plik.png> k dh kl l0 [swiece [ok oh ol]]   (nadpisuje plik; alfa bez zmian)
"""
import sys
import numpy as np   # PIL dopiero w __main__ (21.11): drzewo.py importuje koryguj() w Blenderze, gdy python3 maszyny nie ma PIL (GitHub Actions)

M = np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]]); WT = np.array([.95047, 1, 1.08883])
def lin(c): return np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92)
def gam(c): c = np.clip(c, 0, 1); return np.where(c > .0031308, 1.055 * c ** (1 / 2.4) - .055, 12.92 * c)
def f(t): return np.where(t > .008856, np.cbrt(t), 7.787 * t + 16 / 116)
def fi(t): return np.where(t > .206893, t ** 3, (t - 16 / 116) / 7.787)


def koryguj(rgba, k, dh, kl, l0, swiece=0.0, ok=1.0, oh=0.0, ol=0.0):
    """rgba: float 0–1 (H, W, 4) → nowa tablica po korekcie zieleni. swiece > 0 (kasztanowiec 21.11): piksele L* ≥ swiece i C* < 30 (kremowe
    świece kwiatów, h ok. 105°) bez zmian, żeby wzmocnienie chromy zieleni nie wypchnęło ich z barwy świec (bramka: C* < 26).
    ok, oh, ol (jarzębina 22.11, AK2): owoce = h 20–68° i C* ≥ 35 (kora do C* 35, niżej w pniu): C* × ok, h + oh stopni, L* + ol (AgX rozjaśnia i odbarwia
    pomarańcz w słońcu, w materiale nie da się zejść niżej bez wyjścia z gamy sRGB); domyślnie bez zmian."""
    X = lin(rgba[..., :3]) @ M.T / WT; fx, fy, fz = f(X[..., 0]), f(X[..., 1]), f(X[..., 2])
    L, a, b = 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz); C = np.hypot(a, b); h = np.degrees(np.arctan2(b, a)) % 360
    z = (h > 70) & (h < 170) & (C > 6)
    if swiece: z &= ~((L >= swiece) & (C < 30))
    C2, h2 = np.where(z, C * k, C), np.where(z, h + dh, h); L2 = np.where(z, L + kl * np.maximum(0, L - l0), L)
    if ok != 1.0 or oh or ol:
        o = (h >= 20) & (h <= 68) & (C >= 35); C2, h2, L2 = np.where(o, C * ok, C2), np.where(o, h + oh, h2), np.where(o, np.clip(L + ol, 0, 100), L2)
    a2, b2 = C2 * np.cos(np.radians(h2)), C2 * np.sin(np.radians(h2)); fy2 = (L2 + 16) / 116
    Xn = np.stack([fi(fy2 + a2 / 500), fi(fy2), fi(fy2 - b2 / 200)], -1) * WT
    return np.concatenate([gam(Xn @ np.linalg.inv(M).T), rgba[..., 3:]], -1)


if __name__ == '__main__':
    from PIL import Image
    p, k, dh, kl, l0 = sys.argv[1], *map(float, sys.argv[2:6]); sw, ok, oh, ol = [float(sys.argv[i]) if len(sys.argv) > i else d for i, d in ((6, 0.0), (7, 1.0), (8, 0.0), (9, 0.0))]
    im = np.asarray(Image.open(p).convert('RGBA')).astype(np.float64) / 255
    Image.fromarray((np.clip(koryguj(im, k, dh, kl, l0, sw, ok, oh, ol), 0, 1) * 255 + .5).astype(np.uint8), 'RGBA').save(p)
    print(f'korekta barwy: {p} (C×{k}, h{dh:+}°, L+{kl}·(L−{l0}))')
