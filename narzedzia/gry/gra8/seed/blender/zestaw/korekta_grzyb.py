#!/usr/bin/env python3
"""Korekta tonu i barwy grzybów na gotowym renderze (20.11.2026, karty grzybów etap A: T1, K2 bramki rodziny).

Dlaczego po renderze (jak `korekta_barwy.py` dębu): rozpiętość jasności wzorów (L* p10 ok. 20, p90 ok. 80) i nasycenie
są większe niż to, co daje Cycles ze światłem biblii przy kolorach wierzchołków; zmiana w CIELAB na pikselach renderu jest
przewidywalna i sprawdzana tanio (PIL) przed wpisaniem do presetu (`grzyb.py`, klucz `korekta`).
L*: poniżej osi `l0` × kd, powyżej × kj, potem + dl; C* × k (h bez zmian); alfa bez zmian.
Użycie: python3 korekta_grzyb.py <plik.png> k l0 kd kj dl   (nadpisuje plik)
"""
import sys
import numpy as np
from PIL import Image

M = np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]]); WT = np.array([.95047, 1, 1.08883])
def lin(c): return np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92)
def gam(c): c = np.clip(c, 0, 1); return np.where(c > .0031308, 1.055 * c ** (1 / 2.4) - .055, 12.92 * c)
def f(t): return np.where(t > .008856, np.cbrt(t), 7.787 * t + 16 / 116)
def fi(t): return np.where(t > .206893, t ** 3, (t - 16 / 116) / 7.787)


def koryguj(rgba, k, l0, kd, kj, dl):
    X = lin(rgba[..., :3]) @ M.T / WT; fx, fy, fz = f(X[..., 0]), f(X[..., 1]), f(X[..., 2])
    L, a, b = 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)
    L2 = np.clip(np.where(L < l0, l0 + (L - l0) * kd, l0 + (L - l0) * kj) + dl, 0, 100)
    a2, b2 = a * k, b * k; fy2 = (L2 + 16) / 116
    Xn = np.stack([fi(fy2 + a2 / 500), fi(fy2), fi(fy2 - b2 / 200)], -1) * WT
    return np.concatenate([gam(Xn @ np.linalg.inv(M).T), rgba[..., 3:]], -1)


if __name__ == '__main__':
    p = sys.argv[1]; par = list(map(float, sys.argv[2:7]))
    im = np.asarray(Image.open(p).convert('RGBA')).astype(np.float64) / 255
    Image.fromarray((np.clip(koryguj(im, *par), 0, 1) * 255 + .5).astype(np.uint8), 'RGBA').save(p)
    print(f'korekta grzyba: {p} (C×{par[0]}, L: oś {par[1]}, ×{par[2]} / ×{par[3]}, {par[4]:+})')
