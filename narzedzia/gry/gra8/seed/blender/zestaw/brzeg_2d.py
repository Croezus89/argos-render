#!/usr/bin/env python3
"""Jasny brzeg korony w 2D na gotowym renderze (21.11.2026, kasztanowiec etap A, bramka E1: „brzeg − tło ΔL*”).

Dlaczego w 2D: jakaranda 21.11 (ta sama rodzina) pokazała, że ton brzegu nie daje się dostroić parametrami Blendera (sw_brzeg, jaśniejsze
grona przy brzegu: E1 bez zmiany), a wzór ma jasno oświetlone liście na obrysie. Tu: piksele zieleni (h 70–170°, C* > 6) w pasie
`pas` (ułamek wysokości obrazu) od brzegu maski alfy dostają L* + `dl` · (1 − d / pas)^0,7 (d = odległość od brzegu w px, liczona erozją
4-sąsiedztwa); C* i h bez zmian; świece (L* ≥ 62 i C* < 30), pień i alfa bez zmian.
Użycie: python3 brzeg_2d.py <plik.png> pas dl   (nadpisuje plik)
"""
import sys
import numpy as np
from PIL import Image
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from korekta_barwy import M, WT, lin, gam, f, fi


def eroduj(m):
    e = m.copy(); e[1:] &= m[:-1]; e[:-1] &= m[1:]; e[:, 1:] &= m[:, :-1]; e[:, :-1] &= m[:, 1:]; return e


def brzeg(rgba, pas, dl):
    a = rgba[..., 3] > 0.5; n = max(1, int(round(pas * rgba.shape[0]))); d = np.full(a.shape, n, float); m = a.copy()
    for k in range(n):
        e = eroduj(m); d[m & ~e] = k; m = e
    X = lin(rgba[..., :3]) @ M.T / WT; fx, fy, fz = f(X[..., 0]), f(X[..., 1]), f(X[..., 2])
    L, A, B = 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz); C = np.hypot(A, B); h = np.degrees(np.arctan2(B, A)) % 360
    z = a & (h > 70) & (h < 170) & (C > 6) & ~((L >= 62) & (C < 30)) & (d < n)
    L2 = np.where(z, np.minimum(L + dl * (1 - d / n) ** 0.7, 95), L); fy2 = (L2 + 16) / 116
    Xn = np.stack([fi(fy2 + A / 500), fi(fy2), fi(fy2 - B / 200)], -1) * WT
    return np.concatenate([gam(Xn @ np.linalg.inv(M).T), rgba[..., 3:]], -1)


if __name__ == '__main__':
    p, pas, dl = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
    im = np.asarray(Image.open(p).convert('RGBA')).astype(np.float64) / 255
    Image.fromarray((np.clip(brzeg(im, pas, dl), 0, 1) * 255 + .5).astype(np.uint8), 'RGBA').save(p)
    print(f'brzeg 2D: {p} (pas {pas}, L+{dl})')
