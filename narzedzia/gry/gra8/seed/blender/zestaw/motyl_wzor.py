# -*- coding: utf-8 -*-
"""rysunek skrzydła motyla w nowym stylu (22.11.2026, karta `studio/krytyk/seed-pilot/motyl-KARTA.md`).

Czysty numpy (bez Blendera): działa w Blenderze (`zestaw/motyl.py` kładzie wynik jako teksturę na wygiętą płaszczyznę skrzydła i oświetla)
i w zwykłym Pythonie (tanie sprawdzenie zmian przed renderem). Z wzoru wzór (widok z góry,
kolumna 2, czerwony) biorę tylko punkty obrysu, przebieg żyłek, położenie kropek i paletę; w plikach gry nie ma pikseli wzoru.

Układ: px wycinka wzoru (prawa połowa motyla od osi ciała: arkusz x 662 → 0, y 8 → 0; oś y w dół). Skrzydło monarchy: wypełnienie barwą
z jaśniejszym środkiem komórek i ciemniejszym brzegiem, ciemnobrązowe żyłki, gruby ciemnobrązowy brzeg z dwoma rzędami białych kropek,
białe plamki przy wierzchołku przedniego skrzydła; przednie skrzydło zachodzi na tylne i rzuca na nie lekki cień.
"""
import math
import numpy as np

# ---------- paleta ze wzoru (kolumna 2, mediana komórek: p15 / p50 / p90 jasności wypełnienia; brąz brzegu; biel kropek) ----------
BARWY = {
    'czerw': ('#920802', '#d51907', '#f33813'),
    'zolty': ('#883704', '#db7304', '#f5b003'),
    'nieb': ('#053b91', '#0475dc', '#21b5f3'),
}
BRAZ = '#3b2014'       # brzeg i żyłki (wzór: mediana brzegu #35221a–#401d12)
BIEL = '#f8f5ee'       # kropki

# ---------- obrys (px wycinka) i szerokość brązowego brzegu w każdym punkcie ----------
PRZEDNIE = [  # nasada → przednia krawędź → wierzchołek → zewnętrzny brzeg → dolny róg → wewnętrzny brzeg do nasady
    (12, 107, 3), (22, 96, 4), (38, 80, 5), (58, 62, 7.2), (80, 45, 10.3), (102, 31, 16.2), (124, 20, 23), (146, 12, 29), (163, 10, 31.5),
    (174, 15, 31.5), (178, 26, 31.5), (176, 40, 28.5), (169, 56, 24), (161, 72, 21), (155, 88, 18.8), (149, 101, 16.7), (140, 111, 12.2),
    (124, 118, 6), (100, 120, 3.5), (70, 119, 3.5), (40, 118, 3.5), (18, 116, 3)]
TYLNE = [  # nasada → górny brzeg (pod przednim) → zewnętrzny brzeg → wewnętrzny brzeg do nasady
    (12, 112, 3), (60, 110, 3), (110, 110, 4), (130, 118, 10.8), (141, 128, 14.9), (147, 141, 16.2), (149, 156, 16.9), (146, 171, 16.9),
    (140, 185, 16.9), (130, 197, 16.9), (117, 207, 16.9), (100, 215, 16.9), (84, 219, 16.2), (69, 217, 14.9), (56, 210, 12.8),
    (44, 199, 10.1), (32, 184, 6.9), (23, 166, 5.2), (17, 147, 3.7), (13, 132, 3)]
# rzędy kropek: (skrzydło, indeksy punktów obrysu od–do, głębokość jako część szerokości brzegu, odstęp px, promień px)
RZEDY = [
    ('p', 9, 17, 0.24, 9.5, 1.7), ('p', 10, 16, 0.62, 11.5, 2.6),
    ('t', 3, 16, 0.27, 9.5, 1.7), ('t', 4, 15, 0.64, 11.5, 2.4),
]
# plamki przy wierzchołku przedniego skrzydła: (x, y, promień x, promień y, obrót °, rodzaj: 'b' biała, 'w' barwa wypełnienia)
PLAMKI = [
    (83, 42, 2.4, 1.8, -30, 'b'), (93, 44, 3.2, 2.4, -30, 'b'), (103, 49, 4.0, 2.6, -20, 'b'), (117, 28, 3.6, 3.4, -15, 'b'),
    (120, 35, 3.6, 3.2, 0, 'b'), (138, 43, 5.4, 3.6, -10, 'b'), (151, 13, 3.4, 1.9, 10, 'b'), (157, 16, 2.6, 1.8, 20, 'b'),
    (150, 55, 3.2, 2.8, 0, 'b'),
    (136, 24, 6.5, 2.4, -12, 'w'), (140, 32, 6.0, 2.0, -8, 'w'), (128, 36, 4.0, 2.0, -18, 'w'),
]
# żyłki: łamane (px wycinka); grubość w px przy nasadzie → na końcu
ZYLKI_P = [
    [(16, 109), (50, 87), (80, 68), (100, 57), (124, 46)],
    [(18, 113), (55, 100), (85, 90), (100, 84)],
    [(100, 57), (104, 70), (100, 84)],
    [(103, 62), (132, 58), (166, 52)],
    [(104, 72), (135, 72), (164, 72)],
    [(100, 84), (130, 88), (156, 92)],
    [(58, 99), (100, 100), (150, 105)],
    [(80, 68), (98, 44)],
]
ZYLKI_T = [
    [(16, 123), (60, 126), (86, 134)],
    [(16, 127), (50, 150), (79, 160)],
    [(86, 134), (85, 148), (79, 160)],
    [(86, 134), (116, 128), (144, 130)],
    [(85, 142), (116, 146), (150, 152)],
    [(84, 151), (116, 165), (146, 176)],
    [(80, 158), (106, 181), (133, 199)],
    [(72, 160), (91, 190), (111, 213)],
    [(62, 158), (71, 190), (79, 220)],
    [(16, 130), (34, 170), (52, 207)],
]
# wartości domyślne (pokrętła strojenia; motyl.py nadpisuje je z --warianty)
DOMYSLNE = {
    'zyl_w0': 1.6, 'zyl_w1': 0.9,     # grubość żyłki px przy nasadzie i na końcu
    'kom': 6.5,                        # px od ciemnej linii do najjaśniejszego środka komórki
    'gamma': 0.8,                      # kształt przejścia ciemny brzeg komórki → jasny środek
    'brzeg_k': 1.0,                    # mnożnik szerokości brązowego brzegu
    'kropka_k': 1.0,                   # mnożnik promienia kropek
    'cien': 0.35,                      # cień przedniego skrzydła na tylnym (0–1)
    'smugi': 0.05,                     # delikatne promieniste smugi w komórkach (łuski)
    'jas_t': 0.92,
    'braz': '#3b2014',                 # barwa brązowego brzegu i żyłek (render rozjaśnia ciemne barwy: strojenie)
    'kontrast': 1.0,                   # rozsunięcie trzech stopni palety wokół środkowego (rozrzut jasności wypełnienia)
    'nasada': 0.0,
    'g_czerw': 1.0, 'g_zolty': 1.0, 'g_nieb': 1.0,
    'sr_czerw': 0.0, 'sr_zolty': 0.0, 'sr_nieb': 0.0,   # przesunięcie środkowego stopnia palety ku jasnemu (0–1): odcień i jasność wypełnienia   # wykładnik jasności komórek dla barwy (< 1: więcej jasnego stopnia palety)
    'odstep_k': 1.0,                   # mnożnik odstępu kropek w rzędach                     # przyciemnienie przy nasadzie (przy ciele), jak we wzorze                     # tylne skrzydło odrobinę ciemniejsze od przedniego (jak we wzorze)
}


def hex2(h):
    h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


def catmull(pkt, n=10, zamk=True):
    """Gładka krzywa przez punkty (Catmull-Rom); zwraca tablicę (N, k) z interpolacją wszystkich kolumn."""
    P = np.asarray(pkt, float); m = len(P); out = []
    rng = range(m) if zamk else range(m - 1)
    for i in rng:
        p0 = P[(i - 1) % m] if zamk or i > 0 else P[0]; p1 = P[i]; p2 = P[(i + 1) % m]
        p3 = P[(i + 2) % m] if zamk or i + 2 < m else P[-1]
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    if not zamk: out.append(P[-1])
    return np.array(out)


def odl_odcinki(X, Y, L, w=None, zasieg=40.0):
    """Najmniejsza odległość punktów (X, Y) od łamanej L (N, 2); gdy w (N,) podane: min(d − w) (pas o zmiennej szerokości).
    Liczy tylko w oknie wokół każdego odcinka (zasięg w px wycinka); dalej zostaje 1e9 (siatka X, Y regularna)."""
    best = np.full(X.shape, 1e9)
    xs, ys = X[0], Y[:, 0]; R = 1.0 / (xs[1] - xs[0])
    wmax = 0.0 if w is None else float(np.max(w))
    for i in range(len(L) - 1):
        ax, ay = L[i]; bx, by = L[i + 1]; dx, dy = bx - ax, by - ay; ll = dx * dx + dy * dy + 1e-9
        m = zasieg + wmax
        i0 = max(0, int((min(ax, bx) - m - xs[0]) * R)); i1 = min(len(xs), int((max(ax, bx) + m - xs[0]) * R) + 2)
        j0 = max(0, int((min(ay, by) - m - ys[0]) * R)); j1 = min(len(ys), int((max(ay, by) + m - ys[0]) * R) + 2)
        if i0 >= i1 or j0 >= j1: continue
        x = X[j0:j1, i0:i1]; y = Y[j0:j1, i0:i1]
        t = np.clip(((x - ax) * dx + (y - ay) * dy) / ll, 0, 1)
        d = np.hypot(x - ax - t * dx, y - ay - t * dy)
        if w is not None: d = d - (w[i] + (w[i + 1] - w[i]) * t)
        b = best[j0:j1, i0:i1]; np.minimum(b, d, out=b)
    return best


def wewnatrz(X, Y, L):
    """Parzystość przecięć promienia (punkt w wielokącie)."""
    ins = np.zeros(X.shape, bool); n = len(L)
    for i in range(n):
        x1, y1 = L[i]; x2, y2 = L[(i + 1) % n]
        if y1 == y2: continue
        c = ((y1 > Y) != (y2 > Y)) & (X < (x2 - x1) * (Y - y1) / (y2 - y1) + x1)
        ins ^= c
    return ins


def gladko(d, s):
    """1 wewnątrz (d < 0), 0 na zewnątrz, miękko na szerokości s."""
    return np.clip(0.5 - d / s, 0, 1)


def kropki_rzedu(obrys_g, w_g, idx0, idx1, glab, odst, r, n_seg, srodek):
    """Pozycje kropek wzdłuż odcinka obrysu (od punktu idx0 do idx1), wsunięte do środka o glab × szerokość brzegu."""
    a, b = idx0 * n_seg, idx1 * n_seg
    L = obrys_g[a:b + 1]; W = w_g[a:b + 1]
    seg = np.hypot(*np.diff(L, axis=0).T); s = np.concatenate([[0], np.cumsum(seg)])
    out = []
    for q in np.arange(odst * 0.5, s[-1] - odst * 0.3, odst):
        i = min(np.searchsorted(s, q) - 1, len(L) - 2); i = max(i, 0)
        t = (q - s[i]) / max(seg[i], 1e-9); p = L[i] + (L[i + 1] - L[i]) * t; ww = W[i] + (W[i + 1] - W[i]) * t
        d = L[i + 1] - L[i]; nrm = np.array([-d[1], d[0]]) / (np.hypot(*d) + 1e-9)
        if np.dot(np.asarray(srodek) - p, nrm) < 0: nrm = -nrm
        out.append((p + nrm * ww * glab, r))
    return out


_GEO = {}
GEO_KLUCZE = ('brzeg_k', 'zyl_w0', 'zyl_w1', 'kropka_k', 'kom', 'gamma', 'smugi', 'odstep_k')


def geometria(R, p, x0, y0, x1, y1):
    """Pola niezależne od barwy (obrys, brzeg, żyłki, kropki, jasność komórek) dla obu skrzydeł; pamięć w obrębie procesu."""
    klucz = (R, x0, y0, x1, y1) + tuple(p[k] for k in GEO_KLUCZE)
    if klucz in _GEO: return _GEO[klucz]
    W = int((x1 - x0) * R); H = int((y1 - y0) * R)
    X, Y = np.meshgrid(x0 + (np.arange(W) + 0.5) / R, y0 + (np.arange(H) + 0.5) / R)
    aa = 1.2 / R   # szerokość wygładzenia krawędzi (px wycinka)
    g = {}
    for nazwa, pkt, zyl in (('t', TYLNE, ZYLKI_T), ('p', PRZEDNIE, ZYLKI_P)):
        n_seg = 10
        G = catmull(pkt, n_seg)   # kolumny: x, y, szerokość brzegu
        L = G[:, :2]; w = G[:, 2] * p['brzeg_k']
        Lz = np.vstack([L, L[:1]]); wz = np.concatenate([w, w[:1]])
        d = odl_odcinki(X, Y, Lz, zasieg=8); ins = wewnatrz(X, Y, L)
        sd = np.where(ins, -d, d)                          # odległość ze znakiem od obrysu (ujemna w środku)
        alfa = gladko(sd, aa)
        e = odl_odcinki(X, Y, Lz, wz, zasieg=p['kom'] + 2)  # < 0: w pasie brązowego brzegu (licząc od obrysu do środka)
        brzeg = np.where(ins, gladko(e, aa * 1.2), 1.0)
        dz = np.full(X.shape, 1e9)
        for z in zyl:   # żyłki: grubsze przy nasadzie
            Z = catmull(z, 8, zamk=False)
            wz_ = np.linspace(p['zyl_w0'], p['zyl_w1'], len(Z)) * 0.5
            np.minimum(dz, odl_odcinki(X, Y, Z, wz_, zasieg=p['kom'] + 2), out=dz)
        zy = gladko(dz, aa)
        dl = np.maximum(0, np.minimum(dz, np.maximum(e, 0)))   # jasność komórki: odległość do najbliższej ciemnej linii
        t = np.clip(dl / p['kom'], 0, 1) ** p['gamma']
        if p['smugi']:   # promieniste smugi łusek od nasady
            kat = np.arctan2(Y - 118, X - 10); t = np.clip(t + p['smugi'] * np.sin(kat * 160 + np.sin(kat * 37) * 3), 0, 1)
        biale = np.zeros(X.shape); wyp = np.zeros(X.shape)
        srodek = (60, 90) if nazwa == 'p' else (70, 160)
        for (sk, i0, i1, gl, od, r) in RZEDY:
            if sk != nazwa: continue
            for (c, rr) in kropki_rzedu(L, w, i0, i1, gl, od * p['odstep_k'], r, n_seg, srodek):
                rr = rr * p['kropka_k']; j0 = max(0, int((c[1] - rr - 2 - y0) * R)); j1 = int((c[1] + rr + 2 - y0) * R) + 1
                i0_ = max(0, int((c[0] - rr - 2 - x0) * R)); i1_ = int((c[0] + rr + 2 - x0) * R) + 1
                sl = (slice(j0, j1), slice(i0_, i1_))
                np.maximum(biale[sl], gladko(np.hypot(X[sl] - c[0], Y[sl] - c[1]) - rr, aa), out=biale[sl])
        if nazwa == 'p':
            for (cx, cy, rx, ry, ob, rodz) in PLAMKI:
                a = math.radians(ob); u = (X - cx) * math.cos(a) + (Y - cy) * math.sin(a); v = -(X - cx) * math.sin(a) + (Y - cy) * math.cos(a)
                k = min(1.0, p['kropka_k']) if rodz == 'b' else 1.0
                q = gladko((np.hypot(u / (rx * k), v / (ry * k)) - 1) * min(rx, ry) * k, aa)
                if rodz == 'b': np.maximum(biale, q, out=biale)
                else: np.maximum(wyp, q * 0.85, out=wyp)
        g[nazwa] = dict(alfa=alfa, sd=sd, brzeg=brzeg, zy=zy, t=t, biale=biale, wyp=wyp)
    _GEO[klucz] = g
    return g


def skrzydlo(barwa, R=4, prm=None, x0=6, y0=2, x1=184, y1=226):
    """Tekstura skrzydła (prawa para) w R px na px wycinka: (rgba float H×W×4, wysokość H×W 0–1, ramka (x0, y0, x1, y1) w px wycinka)."""
    p = dict(DOMYSLNE); p.update(prm or {})
    g = geometria(R, p, x0, y0, x1, y1)
    ciemny, sredni, jasny = (hex2(c) for c in BARWY[barwa]); braz = hex2(p['braz'])
    sredni = sredni + (jasny - sredni) * p['sr_' + barwa]
    ciemny = np.clip(sredni + (ciemny - sredni) * p['kontrast'], 0, 1); jasny = np.clip(sredni + (jasny - sredni) * p['kontrast'], 0, 1); biel = hex2(BIEL)
    warstwy = {}
    for nazwa in ('t', 'p'):
        q = g[nazwa]; t = q['t'] ** p['g_' + barwa]
        k1 = np.clip(t / 0.45, 0, 1)[..., None]; k2 = np.clip((t - 0.45) / 0.55, 0, 1)[..., None]
        kol = np.where(t[..., None] < 0.45, ciemny + (sredni - ciemny) * k1, sredni + (jasny - sredni) * k2)
        if nazwa == 't': kol = kol * p['jas_t']
        if p['nasada']:
            H_, W_ = t.shape; yy, xx = np.mgrid[0:H_, 0:W_]; xx = x0 + xx / R; yy = y0 + yy / R
            kol = kol * (1 - p['nasada'] * np.clip(1 - np.hypot(xx - 8, yy - 116) / 55, 0, 1) ** 1.5)[..., None]
        kol = kol * (1 - q['zy'][..., None]) + braz * q['zy'][..., None]
        kol = kol * (1 - q['brzeg'][..., None]) + braz * q['brzeg'][..., None]
        kol = kol * (1 - q['wyp'][..., None]) + (ciemny * 0.85 + sredni * 0.15) * q['wyp'][..., None]
        kol = kol * (1 - q['biale'][..., None]) + biel * q['biale'][..., None]
        h = 0.55 * q['zy'] + 0.25 * q['brzeg'] + 0.15 * t
        warstwy[nazwa] = (kol, q['alfa'], h, q['sd'])
    kt, at, ht, _ = warstwy['t']; kp, ap, hp, sdp = warstwy['p']
    if p['cien']:   # cień przedniego skrzydła na tylnym, tuż pod dolnym brzegiem przedniego
        c = np.clip(1 - np.maximum(sdp, 0) / 6.0, 0, 1) * (sdp > 0)
        kt = kt * (1 - p['cien'] * c[..., None])
    kol = kp * ap[..., None] + kt * (1 - ap[..., None])
    alfa = np.maximum(ap, at)
    h = hp * ap + ht * (1 - ap)
    rgba = np.dstack([np.clip(kol, 0, 1), alfa])
    return rgba, h, (x0, y0, x1, y1)


if __name__ == '__main__':   # tanie sprawdzenie: python3 motyl_wzor.py <katalog> [R] → skrzydlo_<barwa>.png (tekstura) bez Blendera
    import sys, os
    from PIL import Image
    out = sys.argv[1]; R = int(sys.argv[2]) if len(sys.argv) > 2 else 2; os.makedirs(out, exist_ok=True)
    for b in BARWY:
        rgba, h, _ = skrzydlo(b, R)
        Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), 'RGBA').save(os.path.join(out, 'skrzydlo_%s.png' % b))
    print('OK', out)
