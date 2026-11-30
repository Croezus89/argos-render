# -*- coding: utf-8 -*-
"""dzięcioł duży (23.11.2026, karta `studio/krytyk/seed-pilot/dzieciol-KARTA.md`; zastępuje stare `dzieciol` i `dzieciol_skrzydlo`).

Wzory projektantki (tylko wzór, ani piksela w grze): wzór (na pniu, lot z boku) i
`…-wzor-ptak-dzieciol.jpg`: czarny grzbiet z dużą białą owalną plamą na barku, białe prążki (rzędy plamek) na lotkach, kremowa pierś,
biały policzek obwiedziony czarnym wąsem, czarne ciemię, czerwony kark, czerwone podogonie, mocny ciemny dziób, sztywny czarny ogon.
Bryła: metakule (tułów, pierś, grzbiet, szyja, głowa, kark, podogonie, złożone skrzydło) zamienione na siatkę; wzór upierzenia malowany w 2D
(numpy, kształty z listy niżej, nasz rysunek) i rzucany z boku we współrzędnych spoczynkowych (atrybut 'rest'), więc idzie za głową w klatkach.
Ogon, dziób, oko i palce osobno; skrzydła w locie: płaskie, wygięte płaty z obrysem lotek (mapa grzbietowa i spodnia).

Klatki (sprite'y; nazwy bez 'zw_', bo spr() dokłada zwierzętom cień na ziemi):
  dz_pien0 spoczynek / zamach (głowa w górze jak na wzorze), dz_pien1 uderzenie (dziób w korze), dz_pien2 odbicie (pół drogi),
  dz_lot_g skrzydła w górze, dz_lot_s w połowie, dz_lot_d w dole, dz_lot_z złożone (lot falisty, ślizg).
Układ: 1 j. Blendera = 1 j. gry (przed DZIEC.sc); kamera patrzy w +Y, Z w górę, dziób w +X (pień po prawej). Kotwica wszystkich klatek =
punkt chwytu palców na korze (0, 0, 0) w układzie ptaka; klatki lotu są obrócone o LOT_KAT wokół tej kotwicy (gra obraca je z powrotem przy
lądowaniu, więc tułów schodzi się z klatką na pniu bez skoku). Punkty dla gry (dziób, koniec ogona, kąt lotu): dzieciol_geo.json.

Użycie: $BLENDER -b -t 2 -P gry/gra8/seed/blender/zestaw/dzieciol.py -- --out <katalog> [--only pien0,lot_g,…] [--cel 24] [--samples 32]
        [--warianty <plik „nazwa<TAB>k=v,…”>] [--wariant k=v,…]      (--cel tu = px renderu na j.; eksport: LANCZOS do PX)
Podgląd 2D bez Blendera (sylwetka y = 0 z pola metakul + malunek): python3 -I dzieciol.py --podglad <plik.png> [--wariant k=v,…] [--poza pien0]
"""
import math, os, sys, json
import numpy as np
try:
    import bpy, bmesh
    from mathutils import Vector, Matrix, Quaternion
    from bpy_extras.object_utils import world_to_camera_view
except ImportError:
    bpy = None

PX = 6              # px na j. w grze (eksport); render --cel px na j.
NAZWY = ['dz_pien0', 'dz_pien1', 'dz_pien2', 'dz_lad', 'dz_lot_g', 'dz_lot_s', 'dz_lot_d', 'dz_lot_z']

# ---------- pokrętła (strojenie): barwy sRGB albedo, kąty w stopniach, reszta mnożniki ----------
P0 = {
    'czern': '#1c1816', 'czern2': '#2e2824', 'biel': '#f4ede2', 'krem': '#dcc6a6', 'plowy': '#caa57c', 'czerw': '#a92612', 'czerw2': '#a82312',
    'dziob': '#3a3836', 'noga': '#5f5a55', 'oko': '#1a0f0a',
    'jas': 1.0, 'nas': 1.0, 'rough': 0.62, 'sheen': 0.6, 'bump': 0.25, 'pol': 0.25, 'oko_r': 0.55, 'skala': 0.92,
    'glowa_s': 1.0, 'tulow_s': 1.0, 'piers_s': 1.0, 'ogon_dl': 1.0, 'dziob_dl': 1.0,
    'lot_cz_j': 1.0, 'plama_a': 1.3, 'plama_b': 3.2, 'policzek': 1.0, 'prazki': 1.0, 'plamki_r': 0.30,
    # ruch: zamach (pien0) = 0; uderzenie: tułów pochylony o b1 wokół palców, głowa o g1; odbicie (pien2) ułamek
    'b1': -7.0, 'g1': -38.0, 'odb': 0.45, 'lot_kat': -78.0, 'lot_glowa': 48.0,
    'sk_g': 72.0, 'sk_s': 8.0, 'sk_d': -48.0, 'sk_dl': 1.2, 'sk_ci': 1.15, 'lot_pas': 1.2, 'lot_przechyl': 25.0, 'sk_lad': 60.0, 'sk_zgiecie': 18.0,
}
NAJ = {"cz_j": 0.76, "cz_n": 1.358, "bi_j": 0.9651, "kr_j": 0.9602, "pl_j": 0.9748, "pl_n": 1.047, "rough": 0.6722, "sheen": 0.03411, "bump": 0.2128, "plama_a": 1.315, "plamki_r": 0.281, "policzek": 0.8614, "lot_przechyl": 22.32, "lot_pas": 0.7336, "sk_g": 68.19, "lot_cz_j": 0.856, "pol": 0.1475}   # wynik strojenia s2 (23.11, do celu: bramka A zielona 0/41, 31 wariantów); cz_j 0,898 → 0,76 i lot_cz_j 0,724 → 0,856 po renderze 64 próbek (K3p 12,4 → 4,5, C4 9,9 → 10,8)
P = dict(P0)


def war(w):
    """Wariant: „k=v,k=v” (lokalnie, --warianty) albo JSON jednego wariantu (maszyny Actions, strojenie.py: --wariant '<json>' z kluczem _klucz).
    23.11: bez JSON-u runda s1 (43 warianty na Actions) liczyła sam preset; niepusty wariant, z którego nic nie wyszło, kończy render błędem."""
    t = (w or '').strip()
    if t.startswith('{'):
        return {k: v for k, v in json.loads(t).items() if not k.startswith('_')}
    d = {}
    for kv in t.split(','):
        if '=' not in kv: continue
        k, v = kv.split('=', 1); k = k.strip()
        if v.startswith('#'): d[k] = v
        else:
            try: d[k] = float(v)
            except ValueError: d[k] = v
    if t and not d: raise SystemExit('BŁĄD wariant bez parametrów (ani k=v, ani JSON): ' + t[:80])
    return d


# ---------- bryła (spoczynek na pniu; X do pnia, Z w górę; (0, 0) = chwyt palców) ----------
def elementy():
    """Metakule: (nazwa, środek X, Z, półosie a (wzdłuż X po obrocie), b (Y), c (Z), obrót wokół Y w stopniach: + = góra ku +X)."""
    t, g, p = P['tulow_s'], P['glowa_s'], P['piers_s']
    return [
        ('tulow', -6.11, -1.77, 3.10 * t, 3.2 * t, 6.70 * t, -15),   # dopasowanie 2D do maski wzoru (dopasuj2d.py, IoU 0,93)
        ('grzbiet', -8.09, 1.09, 1.70 * t, 2.8 * t, 3.71 * t, -11),
        ('piers', -4.70, 0.70, 2.30 * p, 2.8 * p, 2.60 * p, 0),
        ('brzuch', -4.10, -3.60, 1.90 * p, 2.5 * p, 3.81 * p, 10),
        ('podogonie', -3.70, -8.73, 1.70, 1.6, 2.81, 8),
        ('skrzydlo', -5.99, -7.69, 0.90, 2.2, 2.90, -19),
        ('szyja', -8.21, 4.28, 2.10 * g, 2.2 * g, 1.40 * g, 0),
        ('glowa', -7.27, 5.90, 2.28 * g, 2.15 * g, 2.22 * g, 25),
        ('kark', -9.30, 5.27, 1.50 * g, 1.75 * g, 1.63 * g, 0),
    ]


SZTYW, PROG = 2.0, 0.6
SZYJA = (-8.1, 3.6)      # punkt obrotu głowy (spoczynek)
OGON = [(-3.12, -9.21), (-2.03, -16.31)]   # nasada i koniec ogona (spoczynek)
DZIOB = [(-5.25, 6.85), (-2.22, 8.25)]  # nasada i czubek dzioba
OKO = (-7.1, 6.6)


def pole(X, Z, els=None):
    """Pole metakul w płaszczyźnie y = 0 (jak Blender: Σ s·(1 − d²)³, d w promieniach elementu; próg PROG). Sylwetka z boku = f ≥ PROG."""
    f = np.zeros_like(X)
    for (_, cx, cz, a, b, c, rot) in (els or elementy()):
        r = math.radians(rot); dx, dz = X - cx, Z - cz
        u = dx * math.cos(r) - dz * math.sin(r); w = dx * math.sin(r) + dz * math.cos(r)   # do układu elementu
        R = 1 / 0.574
        d2 = (u / (a * R)) ** 2 + (w / (c * R)) ** 2
        f += np.where(d2 < 1, SZTYW * (1 - d2) ** 3, 0)
    return f


# ---------- malunek upierzenia (2D, sRGB 0..1) ----------
MAPA_X, MAPA_Z, MAPA_R = (-15.0, 2.0), (-17.0, 10.5), 40   # zasięg i px na j.


def _hex(h):
    h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


KOL_POKR = {'czerw': ('cz_j', 'cz_n'), 'czerw2': ('cz_j', 'cz_n'), 'biel': ('bi_j', None), 'krem': ('kr_j', 'kr_n'), 'plowy': ('pl_j', 'pl_n')}


def _kolor(h):
    """hex → sRGB 0..1 z pokrętłami: wspólne nas/jas i własne jasność/nasycenie barw z KOL_POKR (strojenie liczbowe zamiast hex)."""
    c = _hex(h); j, n = 1.0, 1.0
    for k, (kj, kn) in KOL_POKR.items():
        if P.get(k) == h: j, n = P.get(kj, 1.0), (P.get(kn, 1.0) if kn else 1.0); break
    L = (c * np.array([.299, .587, .114])).sum(); c = L + (c - L) * P['nas'] * n; return np.clip(c * P['jas'] * j, 0, 1)


def _w_wielokacie(X, Z, pts):
    pts = np.asarray(pts, float); ins = np.zeros(X.shape, bool); n = len(pts)
    for i in range(n):
        x1, z1 = pts[i]; x2, z2 = pts[(i + 1) % n]
        c = ((z1 > Z) != (z2 > Z)) & (X < (x2 - x1) * (Z - z1) / (z2 - z1 + 1e-12) + x1)
        ins ^= c
    return ins


def _elipsa(X, Z, cx, cz, a, b, rot=0.0):
    r = math.radians(rot); dx, dz = X - cx, Z - cz
    u = dx * math.cos(r) - dz * math.sin(r); w = dx * math.sin(r) + dz * math.cos(r)
    return (u / a) ** 2 + (w / b) ** 2 <= 1


def _rozmyj(m, s_px):
    if s_px <= 0: return m.astype(float)
    k = np.exp(-0.5 * (np.arange(-3 * int(s_px + 1), 3 * int(s_px + 1) + 1) / s_px) ** 2); k /= k.sum()
    m = m.astype(float)
    m = np.apply_along_axis(lambda r: np.convolve(r, k, 'same'), 1, m)
    return np.apply_along_axis(lambda r: np.convolve(r, k, 'same'), 0, m)


def _szum(X, Z, s, z=0):
    return (np.sin(X * 7.1 * s + Z * 2.3 * s + 1.3 + z) + np.sin(X * 3.7 * s - Z * 6.1 * s + 0.7 + z) + np.sin(Z * 11.3 * s + X * 1.9 * s + z * 2)) / 3


def malunek(zlozone=True):
    """Mapa barw ciała (sRGB 0..1), wiersz 0 = góra (Z max). zlozone=False: bez złożonego skrzydła na boku (klatki lotu)."""
    xs = np.arange(MAPA_X[0], MAPA_X[1], 1 / MAPA_R) + 0.5 / MAPA_R; zs = np.arange(MAPA_Z[1], MAPA_Z[0], -1 / MAPA_R) - 0.5 / MAPA_R
    X, Z = np.meshgrid(xs, zs); s = MAPA_R
    # postrzępienie brzegów jak pióra: przesunięcie próbkowania szumem
    Xr, Zr = X + 0.07 * _szum(X, Z, 1.6), Z + 0.07 * _szum(Z, X, 1.6, 2)
    im = np.ones(X.shape + (3,)) * _kolor(P['krem'])

    def daj(m, kol, rozm=0.05):
        mm = _rozmyj(m, rozm * s)[..., None]; im[:] = im * (1 - mm) + _kolor(kol) * mm

    # pierś i brzuch płowe (wzór), gardło i twarz kremowo-białe; ku dołowi lekko ciemniej
    t = np.clip((4.0 - Zr) / 2.5, 0, 1)[..., None]; im[:] = im * (1 - t) + _kolor(P['plowy']) * t
    t = np.clip((-Z - 2.0) / 8.0, 0, 1)[..., None]; im[:] = im * (1 - 0.25 * t) + _kolor(P['plowy']) * 0.85 * 0.25 * t
    daj(_elipsa(Xr, Zr, -8.8, 5.25, 1.2 * P['policzek'], 0.78 * P['policzek'], 8), P['biel'], 0.08)   # biały policzek za okiem
    # czerwone podogonie (wzór: cały przód od Z −3,4 do −9,8)
    daj(_w_wielokacie(Xr, Zr, [(-4.7, -4.9), (-3.4, -4.3), (-1.6, -3.85), (-1.6, -5.6), (-2.9, -5.9), (-2.9, -8.7), (-3.2, -9.5), (-3.8, -9.4), (-4.4, -8.3), (-4.75, -7.0)]), P['czerw'], 0.12)
    daj(_w_wielokacie(Xr, Zr, [(-2.9, -5.75), (-1.2, -5.55), (-1.2, -10.8), (-2.7, -10.2)]), P['biel'], 0.1)   # jasne pióra podogonia przy pniu
    daj(_w_wielokacie(Xr, Zr, [(-4.7, -9.4), (-2.6, -9.9), (-1.2, -11.0), (-1.2, -13.0), (-4.9, -13.0)]), P['czern'], 0.06)   # pręgowane pokrywy podogonia
    for k in range(3): daj(_w_wielokacie(X, Z, [(-4.2 + 0.2 * k, -10.0 - 0.8 * k), (-1.5, -10.6 - 0.8 * k), (-1.5, -10.85 - 0.8 * k), (-4.2 + 0.2 * k, -10.25 - 0.8 * k)]), P['krem'], 0.04)
    # grzbiet i złożone skrzydło: czerń (na pniu); w locie tylko pas grzbietu (skrzydło osobno)
    if zlozone:
        cz = [(-12, 4.6), (-10.0, 4.4), (-8.0, 3.4), (-6.5, 3.1), (-4.6, 2.7), (-4.55, 0.0), (-4.6, -3.0), (-4.7, -5.0), (-4.6, -8.0), (-4.4, -10.4), (-5.6, -13.2), (-12, -13.5)]
    else:
        d = P['lot_pas']   # w locie grzbiet i górny bok czarne (wzór lotu), d przesuwa granicę ku brzuchowi
        cz = [(-12, 2.5), (-9.0 + d * 0.6, 2.45), (-8.6 + d, 1.0), (-8.3 + d, -3.0), (-7.4 + d, -7.0), (-5.8 + d * 0.5, -10.6), (-12, -13.5)]
    daj(_w_wielokacie(Xr, Zr, cz), P['czern'])
    if zlozone:
        # duża biała plama na barku (owal) i rzędy białych plamek na lotkach
        daj(_elipsa(Xr, Zr, -7.95, -0.95, 0.52 * P['plama_a'] / 0.95, 3.2 * P['plama_b'] / 3.2, -6), P['biel'], 0.06)
        r = P['plamki_r']
        for i in range(6):
            zc = -3.3 - i * 1.12 * P['prazki']
            for j in range(4):
                x = -5.45 - 0.62 * j - 0.12 * i; z = zc - 0.34 * j
                if x < -7.55 + 0.3 * i: continue
                daj(_elipsa(X, Z, x, z, r * 1.1, r * 0.75, -28), P['biel'], 0.03)
        # linie lotek: ciemniejsze pasma między piórami, białe brzegi przy końcu skrzydła
        for k in range(4):
            daj(_w_wielokacie(X, Z, [(-5.6 - k * 0.55, -2.5), (-5.45 - k * 0.55, -2.5), (-4.9 - k * 0.45, -12.0), (-5.05 - k * 0.45, -12.0)]), P['czern2'], 0.03)
    # głowa: czarne ciemię, czerwony kark, czarny wąs przechodzący w pas na boku szyi i piersi, biały policzek i biała łata na karku
    daj(_w_wielokacie(Xr, Zr, [(-9.9, 3.85), (-8.4, 3.75), (-7.5, 3.25), (-7.8, 2.6), (-9.0, 2.4), (-9.9, 2.7)]), P['biel'], 0.06)   # biała łata na boku szyi
    daj(_w_wielokacie(Xr, Zr, [(-5.7, 7.35), (-6.2, 8.6), (-8.0, 8.9), (-9.8, 8.2), (-10.4, 6.4), (-10.2, 4.6), (-9.5, 4.9), (-9.0, 6.0), (-8.0, 6.9), (-7.2, 7.2), (-6.2, 7.15)]), P['czern'])   # czarne ciemię
    daj(_w_wielokacie(Xr, Zr, [(-7.2, 8.9), (-9.0, 8.9), (-10.7, 8.0), (-11.6, 6.4), (-11.7, 4.2), (-9.9, 4.2), (-9.75, 5.2), (-9.35, 6.4), (-8.5, 7.3), (-7.0, 7.65)]), P['czerw'], 0.04)
    daj(_w_wielokacie(Xr, Zr, [(-5.5, 7.1), (-6.3, 5.9), (-7.2, 4.95), (-8.8, 4.55), (-10.7, 4.35), (-10.7, 3.8), (-8.8, 3.95), (-7.4, 4.2),
                               (-6.6, 4.95), (-5.6, 6.55)]), P['czern'])   # wąs
    daj(_w_wielokacie(Xr, Zr, [(-7.6, 4.3), (-6.0, 3.75), (-4.4, 3.15), (-4.4, 2.65), (-6.2, 3.1), (-7.6, 3.6)]), P['czern'])   # ostroga wąsa ku piersi
    # faktura piór: drobne łuski jasności (niewidoczne z daleka, z bliska jak pióra)
    lu = 0.5 + 0.5 * np.sin(X * 9.0 + np.sin(Z * 4.0) * 1.5) * np.sin(Z * 8.0 + X * 2.0)
    im[:] = np.clip(im * (1 - 0.07 * lu[..., None]), 0, 1)
    return im


# ---------- skrzydło rozpostarte (płat 2D: s rozpiętość od barku, c do tyłu od krawędzi natarcia) ----------
def obrys_skrzydla():
    """Obrys w jednostkach wzorca (mapa skrzydła); geometria skaluje rozpiętość sk_dl i cięciwę sk_ci w _skrzydlo."""
    L = 1.0
    natarcie = [(0, 0), (2.5, -0.35), (5.5, -0.25), (8.5, 0.55), (11.4, 1.9), (13.2, 3.5)]
    lotki = []
    for i, (s, c) in enumerate([(13.2, 3.5), (12.5, 4.5), (11.6, 5.3), (10.5, 6.0), (9.3, 6.5)]):   # pierwszorzędowe: palce
        lotki += [(s, c), (s - 0.9, c + 0.35)] if i < 4 else [(s, c)]
    tyl = [(8.0, 6.7), (6.6, 6.5), (5.2, 6.7), (3.8, 6.4), (2.4, 6.5), (1.0, 6.0), (0.2, 5.2), (0, 4.2)]
    return [(s * L, c) for s, c in natarcie + lotki[1:] + tyl]


SK_ZAS = (-0.5, 14.5, -1.0, 7.5)


def malunek_skrzydla(spod):
    """Mapa skrzydła (sRGB, wiersz 0 = c min); spod=True: spód (jasne pokrywy), False: wierzch (czarne pokrywy z białą plamą)."""
    s0, s1, c0, c1 = SK_ZAS; r = MAPA_R
    S, C = np.meshgrid(np.arange(s0, s1, 1 / r), np.arange(c0, c1, 1 / r))
    im = np.ones(S.shape + (3,)) * _kolor('#3a3330' if spod else P['czern'])
    def daj(m, kol, rozm=0.04):
        mm = _rozmyj(m, rozm * r)[..., None]; im[:] = im * (1 - mm) + _kolor(kol) * mm
    L = 1.0   # mapa w jednostkach wzorca (atrybut 'sc' = obrys bez skali)
    if spod: daj(_w_wielokacie(S, C, [(0, -1), (6.0 * L, -1), (8.0 * L, 1.2), (5.0, 2.6), (0, 3.0)]), '#cdbfa8', 0.25)
    else:
        daj(_w_wielokacie(S, C, [(0, -1), (5.6 * L, -1), (7.4 * L, 1.0), (4.0, 2.5), (0, 2.8)]), P['czern'], 0.1)
        daj(_elipsa(S, C, 2.2, 1.3, 2.1, 0.9, 8), P['biel'], 0.08)
    # lotki: pióra jako pasma od nasady do brzegu, białe plamki rzędami na każdym
    pk = P['plamki_r'] * 0.9
    for i in range(5):   # pierwszorzędowe (od nadgarstka 5,5 j. w stronę palców)
        a = math.radians(55 - i * 11); bx, bc = 5.6 * L + i * 0.3, 1.0 + i * 0.4
        for j in range(5):
            d = 1.5 + j * 1.3; x, c = bx + d * math.cos(a), bc + d * math.sin(a)
            daj(_elipsa(S, C, x, c, pk, pk * 0.7, -(55 - i * 11)), P['biel'], 0.03)
        daj(_w_wielokacie(S, C, [(bx, bc), (bx + 0.12, bc - 0.08), (bx + 9 * math.cos(a) + 0.12, bc + 9 * math.sin(a) - 0.08), (bx + 9 * math.cos(a), bc + 9 * math.sin(a))]), '#121010', 0.02)
    for i in range(7):   # drugorzędowe
        x0 = 0.8 + i * 0.95 * L
        for j in range(3):
            daj(_elipsa(S, C, x0 + 0.25, 3.4 + j * 1.05, pk, pk * 0.7, 80), P['biel'], 0.03)
        daj(_w_wielokacie(S, C, [(x0 - 0.05, 2.6), (x0 + 0.05, 2.6), (x0 + 0.25, 7.0), (x0 + 0.15, 7.0)]), '#121010', 0.02)
    return im


# ---------- pozy ----------
def _rot(x, z, a, px=0.0, pz=0.0):
    c, s = math.cos(a), math.sin(a); x, z = x - px, z - pz
    return x * c - z * s + px, x * s + z * c + pz


def _ss(v, a, b):
    t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def poza(nazwa):
    """(b, g, lot): pochylenie górnej części tułowia wokół palców, obrót głowy wokół szyi (stopnie, + = przeciwnie do wskazówek, dziób w górę),
    obrót całego ptaka (lot) wokół kotwicy."""
    if nazwa in ('dz_pien0', 'dz_lad'): return 0.0, 0.0, 0.0
    if nazwa == 'dz_pien1': return P['b1'], P['g1'], 0.0
    if nazwa == 'dz_pien2': return P['b1'] * P['odb'], P['g1'] * P['odb'], 0.0
    return 0.0, P['lot_glowa'], P['lot_kat']   # lot: głowa uniesiona względem tułowia, dziób do przodu


def przeksztalc(X, Z, nazwa, sztywno=None):
    """Spoczynek → poza (skinning liniowy: wagi z wysokości). sztywno: 'glowa' (dziób, oko) albo 'cialo' (dół) dla części sztywnych."""
    b, g, lot = [math.radians(v) for v in poza(nazwa)]
    X = np.asarray(X, float); Z = np.asarray(Z, float)
    wb = np.ones_like(X) if sztywno == 'glowa' else (np.zeros_like(X) if sztywno == 'cialo' else _ss(Z, -1.5, 3.0))
    wh = np.ones_like(X) if sztywno == 'glowa' else (np.zeros_like(X) if sztywno == 'cialo' else _ss(Z, SZYJA[1] - 0.6, SZYJA[1] + 1.2))
    x1, z1 = _rot(X, Z, b); X1, Z1 = X + (x1 - X) * wb, Z + (z1 - Z) * wb
    npx, npz = _rot(SZYJA[0], SZYJA[1], b)
    x2, z2 = _rot(X1, Z1, g, npx, npz); X2, Z2 = X1 + (x2 - X1) * wh, Z1 + (z2 - Z1) * wh
    return _rot(X2, Z2, lot)


# ---------- podgląd 2D (bez Blendera) ----------
def podglad(plik, nazwa='dz_pien0', skala=15.3):
    from PIL import Image
    x0, x1, z0, z1 = -16, 4, -18, 11; r = skala
    X, Z = np.meshgrid(np.arange(x0, x1, 1 / r), np.arange(z1, z0, -1 / r))
    # odwrotnie: dla podglądu tylko poza spoczynkowa (bez obrotów)
    f = pole(X, Z); m = f >= PROG
    ogon = _w_wielokacie(X, Z, _ogon_obrys()); dz = _w_wielokacie(X, Z, _dziob_obrys())
    mapa = malunek(True); mx = ((X - MAPA_X[0]) * MAPA_R).astype(int).clip(0, mapa.shape[1] - 1); mz = ((MAPA_Z[1] - Z) * MAPA_R).astype(int).clip(0, mapa.shape[0] - 1)
    im = np.ones(X.shape + (4,)); im[..., 3] = 0
    im[m, :3] = mapa[mz[m], mx[m]]; im[m, 3] = 1
    im[ogon & ~m, :3] = _kolor(P['czern']); im[ogon, 3] = 1
    im[dz, :3] = _kolor(P['dziob']); im[dz, 3] = 1
    Image.fromarray((im * 255).astype(np.uint8), 'RGBA').save(plik)
    return im


def _ogon_obrys():
    (bx, bz), (tx, tz) = OGON; d = np.array([tx - bx, tz - bz]) * P['ogon_dl']; n = np.array([-d[1], d[0]]) / np.linalg.norm(d)
    b = np.array([bx, bz]); t = b + d
    return [tuple(b + n * 0.85), tuple(b + d * 0.6 + n * 0.55), tuple(t), tuple(b + d * 0.6 - n * 0.5), tuple(b - n * 0.75)]


def _dziob_obrys():
    (bx, bz), (tx, tz) = DZIOB; d = np.array([tx - bx, tz - bz]) * P['dziob_dl']; n = np.array([-d[1], d[0]]) / np.linalg.norm(d)
    b = np.array([bx, bz]); return [tuple(b + n * 0.62), tuple(b + d), tuple(b - n * 0.55)]


# ---------- Blender: budowa i render ----------
def _obraz(nazwa, arr, kolor=True):
    """Obraz Blendera z tablicy (H×W×3, 0–1, wiersz 0 = góra) wprost do pikseli (bez pliku)."""
    H, W = arr.shape[:2]; im = bpy.data.images.new(nazwa, W, H, alpha=False, float_buffer=False)
    a = np.dstack([arr, np.ones((H, W))])[::-1].astype(np.float32)   # Blender: wiersz 0 = dół
    im.colorspace_settings.name = 'sRGB' if kolor else 'Non-Color'; im.pixels.foreach_set(a.ravel()); im.pack(); return im


def _mat(nazwa, kolor, rough=0.5, spec=0.3, sheen=0.0, coat=0.0):
    m = bpy.data.materials.new(nazwa); m.use_nodes = True; bs = m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = ST.srgb(kolor) if isinstance(kolor, str) else kolor
    bs.inputs['Roughness'].default_value = rough
    if 'Specular IOR Level' in bs.inputs: bs.inputs['Specular IOR Level'].default_value = spec
    if sheen: bs.inputs['Sheen Weight'].default_value = sheen; bs.inputs['Sheen Roughness'].default_value = 0.35
    if coat: bs.inputs['Coat Weight'].default_value = coat; bs.inputs['Coat Roughness'].default_value = 0.08
    return m


def _mat_mapa(nazwa, im_kol, im_wys, zakres, atr='rest', im_kol2=None):
    """Materiał upierzenia: barwa i wysokość (bump) z map 2D rzucanych z boku we współrzędnych z atrybutu (x, z) → (u, v).
    im_kol2: druga mapa dla tylnej strony płata (skrzydło: spód)."""
    m = _mat(nazwa, '#808080', P['rough'], P['pol'], P['sheen']); nt = m.node_tree; N, L = nt.nodes, nt.links; bs = N['Principled BSDF']
    at = N.new('ShaderNodeAttribute'); at.attribute_type = 'GEOMETRY'; at.attribute_name = atr
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(at.outputs['Vector'], sep.inputs[0])
    x0, x1, z0, z1 = zakres
    def lin(wej, a, b):
        n = N.new('ShaderNodeMapRange'); n.inputs['From Min'].default_value = a; n.inputs['From Max'].default_value = b; L.new(wej, n.inputs['Value']); n.clamp = False; return n.outputs[0]
    cmb = N.new('ShaderNodeCombineXYZ'); L.new(lin(sep.outputs['X'], x0, x1), cmb.inputs['X']); L.new(lin(sep.outputs['Z'], z0, z1), cmb.inputs['Y'])
    def tex(im):
        t = N.new('ShaderNodeTexImage'); t.image = im; t.interpolation = 'Cubic'; t.extension = 'EXTEND'; L.new(cmb.outputs[0], t.inputs['Vector']); return t
    tk = tex(im_kol)
    if im_kol2 is not None:
        g = N.new('ShaderNodeNewGeometry'); mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; t2 = tex(im_kol2)
        L.new(g.outputs['Backfacing'], mx.inputs['Factor']); L.new(tk.outputs['Color'], mx.inputs[6]); L.new(t2.outputs['Color'], mx.inputs[7]); L.new(mx.outputs[2], bs.inputs['Base Color'])
    else: L.new(tk.outputs['Color'], bs.inputs['Base Color'])
    if im_wys is not None and P['bump'] > 0:
        tw = tex(im_wys); b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = P['bump']; b.inputs['Distance'].default_value = 0.08
        L.new(tw.outputs['Color'], b.inputs['Height']); L.new(b.outputs['Normal'], bs.inputs['Normal'])
    return m


def _wysokosc(X, Z):
    """Mapa wysokości piór (łuski rzędami, wzdłuż ciała w dół), 0–1."""
    u = X * 3.2; v = Z * 2.6 + 0.5 * np.sin(X * 1.7)
    r = np.floor(v); fu = (u + 0.5 * (r % 2)) % 1.0; fv = v - r
    h = np.clip(1 - ((fu - 0.5) ** 2 * 2.2 + (1 - fv) ** 2 * 0.9), 0, 1)
    return np.clip(0.6 * h + 0.4 * (0.5 + 0.5 * _szum(X, Z, 2.4, 3)), 0, 1)


def _mapy_ciala(zlozone):
    xs = np.arange(MAPA_X[0], MAPA_X[1], 1 / MAPA_R) + 0.5 / MAPA_R; zs = np.arange(MAPA_Z[1], MAPA_Z[0], -1 / MAPA_R) - 0.5 / MAPA_R
    X, Z = np.meshgrid(xs, zs)
    return _obraz('kol_' + str(zlozone), malunek(zlozone)), _obraz('wys', np.dstack([_wysokosc(X, Z)] * 3), False)


def _metakule(els, rozdz=0.12):
    mb = bpy.data.metaballs.new('mb'); mb.resolution = rozdz; mb.render_resolution = rozdz; mb.threshold = PROG
    for (_, cx, cz, a, b, c, rot) in els:
        e = mb.elements.new(); e.type = 'ELLIPSOID'; e.co = (cx, 0, cz); e.radius = 1 / 0.574; e.stiffness = SZTYW
        e.size_x, e.size_y, e.size_z = a, b, c; e.rotation = Quaternion((0, 1, 0), math.radians(rot))
    o = bpy.data.objects.new('mb', mb); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bpy.data.objects.remove(o); return me


def _oblec(nazwa, me, mat, nazwa_pozy, sztywno=None, gladko=True):
    """Obiekt z siatki w spoczynku: atrybut 'rest' (x, y, z spoczynku) i wierzchołki przeniesione do pozy."""
    n = len(me.vertices); co = np.zeros(n * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    at = me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', co.ravel())
    x, z = przeksztalc(co[:, 0], co[:, 2], nazwa_pozy, sztywno); co2 = co.copy(); co2[:, 0], co2[:, 2] = x, z
    me.vertices.foreach_set('co', co2.ravel()); me.update()
    if gladko: me.shade_smooth()
    o = bpy.data.objects.new(nazwa, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat); return o


def _siatka(pkt, sciany):
    me = bpy.data.meshes.new('s'); me.from_pydata([tuple(map(float, p)) for p in pkt], [], sciany); me.update(); return me


def _bryla_obrys(obrys, grub, y0=0.0, zaokr=0.6, n_rz=5):
    """Płaska bryła z obrysu 2D (x, z): przekroje eliptyczne w Y (grubość grub w środku, cieńsza ku brzegom) — ogon, dziób."""
    P2 = np.array(obrys, float); c = P2.mean(0); pkt, sc = [], []
    m = len(P2)
    for k in range(n_rz + 1):   # pierścienie od brzegu (k = 0) do środka
        f = k / n_rz; ring = c + (P2 - c) * (1 - f) ** zaokr if k < n_rz else np.repeat(c[None], m, 0)
        yy = grub * math.sin(f * math.pi / 2)
        pkt.append([(x, y0 - yy, z) for x, z in ring]); pkt.append([(x, y0 + yy, z) for x, z in ring])
    V = []; idx = {}
    for k in range(n_rz + 1):
        for s_ in (0, 1):
            for i in range(m):
                idx[(k, s_, i)] = len(V); V.append(pkt[2 * k + s_][i])
    F = []
    for s_ in (0, 1):
        for k in range(n_rz):
            for i in range(m):
                j = (i + 1) % m; a, b, c2, d = idx[(k, s_, i)], idx[(k, s_, j)], idx[(k + 1, s_, j)], idx[(k + 1, s_, i)]
                F.append((a, b, c2, d) if s_ == 0 else (d, c2, b, a))
    me = _siatka(V, F); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); return me


def _rzut_y(o, x, z):
    """Punkt powierzchni bryły o po stronie kamery (−Y) nad (x, z) albo None."""
    hit, loc, nor, _ = o.ray_cast(Vector((x, -30, z)), Vector((0, 1, 0)))
    return (loc, nor) if hit else (None, None)


def _rurka(nazwa, pkt, r0, r1, mat, seg=10):
    """Rurka po łamanej (palce): promień r0 → r1, zaokrąglone końce."""
    pkt = [Vector(p) for p in pkt]; V, F = [], []; n = len(pkt)
    for i, p in enumerate(pkt):
        t = (pkt[min(i + 1, n - 1)] - pkt[max(i - 1, 0)]).normalized(); a = t.orthogonal().normalized(); b = t.cross(a)
        r = r0 + (r1 - r0) * i / (n - 1)
        for k in range(seg):
            f = 2 * math.pi * k / seg; V.append(p + (a * math.cos(f) + b * math.sin(f)) * r)
    for i in range(n - 1):
        for k in range(seg):
            k2 = (k + 1) % seg; F.append((i * seg + k, i * seg + k2, (i + 1) * seg + k2, (i + 1) * seg + k))
    V.append(pkt[0]); V.append(pkt[-1] + (pkt[-1] - pkt[-2]).normalized() * r1)
    for k in range(seg):
        F.append((len(V) - 2, (k + 1) % seg, k)); F.append(((n - 1) * seg + k, (n - 1) * seg + (k + 1) % seg, len(V) - 1))
    me = _siatka([tuple(v) for v in V], F); me.shade_smooth(); o = bpy.data.objects.new(nazwa, me); bpy.context.scene.collection.objects.link(o)
    me.materials.append(mat); return o


def _do_pozy(o, nazwa_pozy, sztywno):
    me = o.data; n = len(me.vertices); co = np.zeros(n * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    x, z = przeksztalc(co[:, 0], co[:, 2], nazwa_pozy, sztywno); co[:, 0], co[:, 2] = x, z; me.vertices.foreach_set('co', co.ravel()); me.update()


def _skrzydlo(nazwa, kat, strona, nazwa_pozy, mat):
    """Płat skrzydła (obrys lotek) z barku: rozpiętość w kierunku d = (−sin θ, ∓cos θ, 0) w układzie spoczynku (grzbiet = −X), cięciwa w dół (−Z);
    końcówka lekko odgięta (zginanie w nadgarstku). Normalna płata = strona grzbietowa; tył (spód) z drugiej mapy."""
    th = math.radians(kat); bark = np.array(SK_BARK)
    obr = obrys_skrzydla(); SL, CI = P['sk_dl'], P['sk_ci']; s_max = max(p[0] for p in obr) * SL
    def pkt(s, c):
        t = max(0.0, (s - 6.0 * SL) / max(1e-6, s_max - 6.0 * SL)); th2 = th - math.radians(P['sk_zgiecie']) * t * np.sign(kat or 1)
        d = np.array([-math.sin(th2), -strona * math.cos(th2), 0.0]); ch = np.array([0.18, 0.0, -1.0]); ch /= np.linalg.norm(ch)
        nrm = np.cross(d, ch); nrm /= np.linalg.norm(nrm)
        wyg = 0.35 * math.sin(math.pi * min(1, c / (6.5 * CI))) * (1 - 0.5 * t)   # wypukłość profilu
        return bark + d * s + ch * c - nrm * wyg * np.sign(-strona)
    # siatka: obrys → ściana → triangulacja z dodatkowymi punktami w środku (gładkie zgięcie)
    bm = bmesh.new(); vs = [bm.verts.new((s, c, 0)) for s, c in obr]; bm.faces.new(vs)
    bmesh.ops.triangulate(bm, faces=bm.faces[:]); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=2, use_grid_fill=True)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    uv = np.array([v.co[:2] for v in bm.verts]); me = bpy.data.meshes.new(nazwa); bm.to_mesh(me); bm.free()
    co = np.array([pkt(s * SL, c * CI) for s, c in uv]); at = me.attributes.new('sc', 'FLOAT_VECTOR', 'POINT')
    at.data.foreach_set('vector', np.column_stack([uv[:, 0], np.zeros(len(uv)), uv[:, 1]]).ravel())
    x, z = przeksztalc(co[:, 0], co[:, 2], nazwa_pozy, 'cialo'); co[:, 0], co[:, 2] = x, z
    me.vertices.foreach_set('co', co.ravel()); me.update()
    # normalna ma wskazywać grzbiet (−X przy θ = 0 przed obrotem lotu): sprawdzenie na pierwszej ścianie
    f0 = me.polygons[0]; grzbiet = np.array([-math.cos(th), strona * math.sin(th), 0.0]); g2 = przeksztalc(np.array([grzbiet[0]]), np.array([grzbiet[2]]), nazwa_pozy, 'cialo')
    g_sw = np.array([g2[0][0] - przeksztalc(np.array([0.0]), np.array([0.0]), nazwa_pozy, 'cialo')[0][0], grzbiet[1], g2[1][0] - przeksztalc(np.array([0.0]), np.array([0.0]), nazwa_pozy, 'cialo')[1][0]])
    if np.dot(np.array(f0.normal), g_sw) < 0: me.flip_normals()
    me.shade_smooth(); o = bpy.data.objects.new(nazwa, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat); return o


SK_BARK = (-7.2, 0.0, 1.6)   # bark (nasada skrzydła) w spoczynku
KAT_SK = {'dz_lot_g': 'sk_g', 'dz_lot_s': 'sk_s', 'dz_lot_d': 'sk_d', 'dz_lad': 'sk_lad'}


def zbuduj(nazwa):
    """Wszystkie obiekty jednej klatki (już w pozie). Zwraca listę obiektów."""
    lot = nazwa.startswith('dz_lot') or nazwa == 'dz_lad'; zloz = nazwa in ('dz_lot_z',) or not lot
    ims = _mapy_ciala(zloz); zak = (MAPA_X[0], MAPA_X[1], MAPA_Z[0], MAPA_Z[1])
    m_c = _mat_mapa('cialo', ims[0], ims[1], zak)
    me = _metakule(elementy()); cialo = _oblec('cialo', me, m_c, nazwa); obs = [cialo]
    # ogon: sztywne pióra, czarne z jaśniejszą stosiną; idzie za tułowiem (bez obrotu górnej części)
    m_o = _mat('ogon', P['czern'], 0.55, 0.35, 0.3)
    og = _bryla_obrys(_ogon_obrys(), 0.32); o = bpy.data.objects.new('ogon', og); bpy.context.scene.collection.objects.link(o); og.materials.append(m_o); og.shade_smooth()
    _do_pozy(o, nazwa, 'cialo'); obs.append(o)
    # dziób: stożek o przekroju soczewki, ciemny, połyskliwy; idzie za głową
    m_d = _mat('dziob', P['dziob'], 0.32, 0.6)
    (bx, bz), (tx, tz) = DZIOB; d = np.array([tx - bx, tz - bz]) * P['dziob_dl']; L = np.linalg.norm(d); d /= L; nn = np.array([-d[1], d[0]])
    V, F = [], []; ring = 12; nk = 7
    for i in range(nk):
        f = i / (nk - 1); r = (1 - f) ** 0.85; cx, cz = np.array([bx, bz]) + d * L * f
        for k in range(ring):
            a = 2 * math.pi * k / ring; V.append((cx + nn[0] * math.sin(a) * 0.6 * r, -math.cos(a) * 0.42 * r, cz + nn[1] * math.sin(a) * 0.6 * r))
    for i in range(nk - 1):
        for k in range(ring): k2 = (k + 1) % ring; F.append((i * ring + k, i * ring + k2, (i + 1) * ring + k2, (i + 1) * ring + k))
    V.append((bx - d[0] * 0.3, 0, bz - d[1] * 0.3)); F += [(len(V) - 1, (k + 1) % ring, k) for k in range(ring)]
    md = _siatka(V, F); md.shade_smooth(); o = bpy.data.objects.new('dziob', md); bpy.context.scene.collection.objects.link(o); md.materials.append(m_d)
    _do_pozy(o, nazwa, 'glowa'); obs.append(o)
    # oko: na powierzchni głowy po stronie kamery (w spoczynku), ciemne z jasną obwódką i połyskiem
    pom = _oblec('pom', _metakule(elementy()), m_c, 'dz_pien0'); bpy.context.view_layer.update(); loc, nor = _rzut_y(pom, OKO[0], OKO[1]); bpy.data.objects.remove(pom)
    if loc is not None:
        R = P['oko_r']; m_ok = _mat('oko', P['oko'], 0.08, 0.9, coat=1.0); m_ob = _mat('obw', '#d9cbb3', 0.6, 0.2)
        for nm, r, mt, wys in (('obwodka', R * 1.32, m_ob, 0.02), ('oko', R, m_ok, 0.12)):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=r, location=loc + nor * (wys - r * 0.55))
            e = bpy.context.object; e.name = nm; e.scale = (1, 0.55, 1); bpy.ops.object.transform_apply(scale=True); bpy.ops.object.shade_smooth()
            e.data.materials.append(mt); _do_pozy(e, nazwa, 'glowa'); obs.append(e)
    # palce (zygodaktyle: dwa w górę, dwa w dół), szare; w locie schowane
    if not lot:
        m_n = _mat('noga', P['noga'], 0.6, 0.3)
        for y in (-0.55, 0.6):
            obs.append(_rurka('skok', [(-2.8, y * 0.8, 0.9), (-1.6, y * 0.9, 0.45), (-0.8, y, 0.1)], 0.34, 0.24, m_n, 10))
            for pts in (((-0.9, 0.2), (0.0, 0.7), (0.65, 1.25)), ((-0.9, 0.0), (0.1, 0.25), (0.75, 0.2)), ((-0.9, -0.2), (0.0, -0.6), (0.55, -1.2))):
                obs.append(_rurka('palec', [(x, y, z) for x, z in pts], 0.2, 0.11, m_n, 8))
    else:
        ws, wd = malunek_skrzydla(False), malunek_skrzydla(True)
        m_s = _mat_mapa('skrz', _obraz('sk_w', ws), None, (SK_ZAS[0], SK_ZAS[1], SK_ZAS[3], SK_ZAS[2]), 'sc', _obraz('sk_s', wd))
        if nazwa in KAT_SK:
            k = P[KAT_SK[nazwa]]
            obs.append(_skrzydlo('skrz_d', k, 1, nazwa, m_s)); obs.append(_skrzydlo('skrz_b', k, -1, nazwa, m_s))
    # skala całości (j. gry): obrót wokół kotwicy (0, 0, 0)
    for o in obs:
        if o.type == 'MESH':
            me = o.data; n = len(me.vertices); co = np.zeros(n * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3) * P['skala']
            if nazwa.startswith('dz_lot') and P['lot_przechyl']:
                # lot: przechył grzbietem ku kamerze (widok lekko z góry jak we wzorze lotu: czarny grzbiet i wierzch skrzydeł)
                f = math.radians(P['lot_przechyl']); y, z = co[:, 1].copy(), co[:, 2].copy(); co[:, 1] = y * math.cos(f) - z * math.sin(f); co[:, 2] = y * math.sin(f) + z * math.cos(f)
            me.vertices.foreach_set('co', co.ravel()); me.update()
    return obs


def _kadr(obs):
    bpy.context.view_layer.update(); xs, zs = [], []
    for o in obs:
        for v in o.data.vertices: c = o.matrix_world @ v.co; xs.append(c.x); zs.append(c.z)
    return min(xs), max(xs), min(zs), max(zs)


def do_gry(p, px):
    s = bpy.context.scene; a = world_to_camera_view(s, s.camera, Vector((0, 0, 0))); b = world_to_camera_view(s, s.camera, Vector(p))
    return [round((b.x - a.x) * s.render.resolution_x / px, 3), round(-(b.y - a.y) * s.render.resolution_y / px, 3)]


def jeden(w, A):
    import types
    P.clear(); P.update(P0); P.update(NAJ); P.update(war(w)); geo = {}
    tylko = [x for x in A.only.split(',') if x]; cel = A.cel or 24; cz_j0 = P.get('cz_j', 1.0)
    for nazwa in NAZWY:
        if tylko and nazwa.replace('dz_', '') not in tylko: continue
        # w locie podogonie i kark stoją do światła (render 23.11: czerwień w locie o 18% jaśniejsza niż na pniu, wzór o 6% ciemniejsza): osobna jasność
        P['cz_j'] = cz_j0 * (P['lot_cz_j'] if nazwa.startswith('dz_lot') else 1.0)
        ST.scena(A); s = bpy.context.scene; s.cycles.use_denoising = True
        obs = zbuduj(nazwa); ST.swiatla()
        x0, x1, z0, z1 = _kadr(obs); W, H = x1 - x0 + 0.6, z1 - z0 + 0.6
        A2 = types.SimpleNamespace(**vars(A)); A2.cel = cel * max(W, H)   # k = cel / PX: cel px renderu na j.
        ST.kamera_bok(((x0 + x1) / 2, 0, (z0 + z1) / 2), W, H, PX, A2)
        bpy.context.view_layer.update(); px = PX * ST.SKALA[0]; sk = P['skala']
        dz = przeksztalc(np.array([DZIOB[0][0] + (DZIOB[1][0] - DZIOB[0][0]) * P['dziob_dl']]), np.array([DZIOB[0][1] + (DZIOB[1][1] - DZIOB[0][1]) * P['dziob_dl']]), nazwa, 'glowa')
        og = _ogon_obrys()[2]; og = przeksztalc(np.array([og[0]]), np.array([og[1]]), nazwa, 'cialo')
        geo[nazwa] = {'dziob': do_gry((dz[0][0] * sk, 0, dz[1][0] * sk), px), 'ogon': do_gry((og[0][0] * sk, 0, og[1][0] * sk), px)}
        ST.render(A, nazwa, (0, 0, 0), PX)
    geo['lot_kat'] = P['lot_kat']; geo['skala'] = P['skala']
    f = os.path.join(A.out, 'dzieciol_geo.json'); stare = json.load(open(f)) if os.path.exists(f) else {}; stare.update(geo)
    json.dump(stare, open(f, 'w'), indent=1)


if bpy is not None:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import studio as ST
    WARIANTY = ''
    if '--warianty' in sys.argv:
        i = sys.argv.index('--warianty'); WARIANTY = sys.argv[i + 1]; del sys.argv[i:i + 2]
    A = ST.argumenty()
    if WARIANTY:
        b0 = A.out
        for wiersz in open(WARIANTY).read().splitlines():
            if not wiersz.strip(): continue
            nazwa, w = (wiersz.split('\t') + [''])[:2]; A.out = os.path.join(b0, nazwa); os.makedirs(A.out, exist_ok=True)
            open(os.path.join(A.out, 'wariant.txt'), 'w').write(w + '\n'); jeden(w, A)
    else:
        if A.wariant.strip(): open(os.path.join(A.out, 'wariant.txt'), 'w').write(A.wariant + '\n')
        jeden(A.wariant, A)


if bpy is None:
    if '--podglad' in sys.argv:
        i = sys.argv.index('--podglad'); w = sys.argv[sys.argv.index('--wariant') + 1] if '--wariant' in sys.argv else ''
        P.update(NAJ); P.update(war(w)); podglad(sys.argv[i + 1])
    if __name__ == '__main__': raise SystemExit(0)
