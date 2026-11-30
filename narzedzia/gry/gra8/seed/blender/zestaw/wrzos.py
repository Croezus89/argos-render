# -*- coding: utf-8 -*-
"""„Zestaw Seed”, pilot nr 5 (11.11.2026): wrzos na wspólnym studiu i generator rodziny „kłos” (`GRAFIKA-PLAN.md` §3.2, §4).

Wzór: wzór + prompt projektantki (`2026-11-09-prompty-projektantki.md`: Calluna vulgaris w pełni kwitnienia, kępa szersza
niż wysoka, z jednej nasady łodygi w wachlarz, gęste kłosy dzwoneczków). Z obrazu biorę tylko liczby (obrys kępy w ułamkach ramki, końce kłosów
wystających z obrysu, barwy w Lab); w plikach gry nie ma z niego ani piksela. Kora i ściółka: Poly Haven CC0 (`bark_willow`, `forest_leaves_04`).

Budowa:
  1. cele: końce kłosów (wystające z obrysu wzoru: KLOSY_OBRYS; na brzegu bryły, na jej przedniej i tylnej powierzchni i nisko po bokach: losowo
     w obrysie BRYLA_TOP/BRYLA_BOKI), dolne gałązki z listkami (pod bryłą) i gałązki w głębi kępy (ciemne listowie między kłosami);
  2. łodygi: z nasady kilkanaście pni w wachlarz (dolne gałązki osobno, nisko w bok), każdy rozwidla się rekurencyjnie (grupy celów według kierunku), grubość z liczby kłosów nad rozwidleniem;
  3. listki w czterech rzędach na młodszych łodygach i gałązki boczne z samymi listkami (zielone „pióra” u dołu kępy, jak na wzorze);
  4. kłos (`klos()`, wspólny dla wrzosu, lawendy i innych roślin z kłosem): dzwonki po spirali na ostatnim odcinku łodygi, pąki i zielony czubek;
     etapy wzrostu z jednego parametru `wiek` (0–1): rozmiar krzewu, liczba kłosów, pąki → kwiaty od nasady kłosa ku czubkowi;
  5. kopczyk ściółki z korzonkami.
Materiały z koloru w atrybucie ściany (`kol`), wnętrze dzwonka (strona tylna ścian) lekko rozjaśnione jak jasny środek kwiatu na wzorze, okluzja (AO)
przyciemnia wnętrze kępy na ciepły brąz.

Umowa jak w studio.py: 1 j. Blendera = 1 j. gry, kępa stoi na ziemi z = 0, kotwica (0, 0, 0) u nasady; w grze `r_wrzos` (las, px 3) i `r_wrzos_z`
(zbliżenie na karcie nowej rośliny, render z --cel); gra rysuje własny cień, więc płaszczyzna cienia tylko przy --tlo (podgląd jak wzór).
Bramka: `python3 -I gry/gra8/seed/blender/porownaj.py wzór <out>/r_wrzos.png` (bez --odbij: roślina nie ma
kierunku, a światło studia i wzoru pada z lewej).

Światło: studio.py bez zmian kierunków i barw, siła świateł ×1,3 (`sw`), niebo 0,55 jak w studiu: kępa zasłania sama siebie (lekcja v14: ciemność to był
cień własny, nie kolor), więc bez tego kwiaty wychodziły o ok. 15 L* za ciemne wobec wzoru.

Użycie (gra: --cel 900 --samples 48, ok. 4–6 min na 2 wątkach):
  $BLENDER -b -t 2 -P gry/gra8/seed/blender/zestaw/wrzos.py -- --out <katalog> --cel 900 --samples 48 [--szybko] [--tlo]
  [--wariant wiek=0.6]          etap wzrostu (podgląd; gra używa dziś tylko wiek = 1, plik r_wrzos_wiekNN, eksport go nie weźmie, gdy jest w osobnym katalogu)
  [--wariant kadr=x0:x1:y0:y1]  fragment w pełnej rozdzielczości do oceny szczegółu;  [--wariant sw=…,nieb=…,eks=…]  próby światła;  [--wariant emisja]  sam kolor
Potem: python3 gry/gra8/seed/blender/eksport.py <katalog> gry/gra8/seed/index.html
"""
import bpy, math, os, sys, random
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import studio as ST

A = ST.argumenty()
# 20.11 etap A (wzór 18.11, wariant w13 z 13 prób; bramka runo2: 8 → 4 czerwonych, S3/F1 w lesie telefonu, K2 w lesie, AK3 na progu): domyślne pokrętła gry
DOMYSLNE = dict(nb='30', dzw='0.56', gest='4.2', odl='0.3', jasne='0.05', lil='0.04', nwn='20', npod='16', pior='0.15', aok='0.12', lj='-0.25',
                kora0='3e2014', prz='0.28', npow='135',
                # 21.11 runda 2 (r3 r1-02 ze strojenia na Actions, 76 wariantów w 4 rundach; tor gry z gamma alfy małej wersji w eksport.py: bramka A 4 → 0 czerwonych)
                gr='0.12', skup='0.33', wyst='0.761', wyst_h='0.104', kwmix='0.54', kwsat='1.161', kwaos='0.575', aol='0.001844', wnj='-0.5244', nieb='0.4487', eks='0.07123')
import json as _json
# 21.11: --wariant k=v,k=v albo JSON (maszyny Actions: {"k": v, "_klucz": …}; klucze od „_” pomijane)
_W = ({k: str(v) for k, v in _json.loads(A.wariant).items() if not k.startswith('_')} if A.wariant.strip().startswith('{')
      else dict((p.split('=') + [''])[:2] for p in A.wariant.split(',') if p))
WAR = {**DOMYSLNE, **_W}
WIEK = float(WAR.get('wiek', 1.0))
TEKSTURY = os.environ.get('TEKSTURY', '/tmp/seed-tekstury')   # Poly Haven CC0 poza repo (curl z dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/<nazwa>/)

# ---------- liczby ze wzoru 18.11 (obraz 2 z 4, dorosły kwitnący; 20.11: maska bramki runo2 bez podłoża, 661 × 483 px, zamknięcie r 6 i otwarcie r 13;
#            x 0..1 od lewej, z 0..1 od dołu = ziemia u nasady; pomiar: scratchpad runo/narz/profil.py, ta sama maska co bramka runo2) ----------
W_F = 42.0                 # szerokość ramki kępy w j. gry (jak v14: r_wrzos 44 j. z marginesem)
H_F = 0.731 * W_F          # proporcja wzoru 18.11 wys./szer. (karta: 0,73)
Z0 = -0.15                 # dół ramki = nasada pędów (wzór 18.11 bez kopczyka: podłożem jest ziemia warstwy, karta L3)
# górny obrys bryły (maska po otwarciu: bez kłosów wystających), 41 kolumn co 1/40 szerokości
BRYLA_TOP = [0.0, 0.455, 0.453, 0.383, 0.563, 0.584, 0.687, 0.687, 0.656, 0.7, 0.698, 0.667, 0.834, 0.826, 0.758, 0.758, 0.783, 0.787, 0.787, 0.774, 0.814, 0.89, 0.878, 0.812, 0.747, 0.743, 0.774, 0.785, 0.749, 0.667, 0.685, 0.673, 0.679, 0.677, 0.563, 0.563, 0.576, 0.555, 0.46, 0.393, 0.0]
# boki bryły (lewy, prawy) w 21 wierszach z = 0, 0,05 … 1
BRYLA_BOKI = [(0.421, 0.602), (0.389, 0.678), (0.362, 0.726), (0.212, 0.826), (0.145, 0.826), (0.083, 0.926), (0.077, 0.938), (0.039, 0.971), (0.029, 0.965), (0.021, 0.95), (0.107, 0.914), (0.097, 0.924), (0.156, 0.826), (0.147, 0.832), (0.224, 0.705), (0.292, 0.699), (0.287, 0.582), (0.505, 0.564), (0.5, 0.5), (0.5, 0.5), (0.5, 0.5)]
# kłosy i gałązki wystające z bryły: (x końca, z końca, x nasady, z nasady); przy z < 0,06 (przy ziemi) pomijam
KLOSY_OBRYS = [(0.005, 0.526, 0.023, 0.457), (0.021, 0.271, 0.085, 0.232), (0.032, 0.358, 0.045, 0.391), (0.079, 0.487, 0.089, 0.436), (0.086, 0.571, 0.104, 0.573), (0.124, 0.772, 0.145, 0.675), (0.177, 0.085, 0.223, 0.122), (0.206, 0.708, 0.234, 0.706), (0.254, 0.093, 0.287, 0.122), (0.278, 0.915, 0.301, 0.836), (0.321, 0.079, 0.325, 0.111), (0.36, 0.793, 0.362, 0.764), (0.413, 0.824, 0.41, 0.79), (0.534, 1.0, 0.53, 0.891), (0.637, 0.052, 0.614, 0.064), (0.638, 0.002, 0.621, 0.02), (0.679, 0.828, 0.673, 0.787), (0.713, 0.054, 0.691, 0.058), (0.75, 0.085, 0.723, 0.098), (0.779, 0.735, 0.762, 0.687), (0.862, 0.774, 0.819, 0.683), (0.865, 0.147, 0.825, 0.144), (0.926, 0.648, 0.905, 0.577), (0.964, 0.507, 0.947, 0.465), (0.998, 0.429, 0.976, 0.389)]

# ---------- paleta (hex: prompt projektantki + skupienia Lab wzoru: #c56293 róż, #88344a ciemna róża, #dcacbb blady, #432714 i #836035 brązy) ----------
KWIATY = [('#e04a94', 0.32), ('#c83a7e', 0.22), ('#b02a62', 0.16), ('#ec8cc0', 0.10), ('#d860a8', 0.14), ('#a03058', 0.06), ('#f4b4dc', float(WAR.get('jasne', 0.0))), ('#dcb0ec', float(WAR.get('lil', 0.0)))]
if WAR.get('pal') == '2':   # 20.11: głębsza magenta (wzór 18.11: kwiaty purpurowomagentowe, nie łososiowe; ciepłe światło studia ociepla róż)
    KWIATY = [('#d8389a', 0.30), ('#b82a7a', 0.22), ('#a02068', 0.14), ('#ec8cc0', 0.10), ('#cc50a8', 0.14), ('#8a1e55', float(WAR.get('ciemne', 0.06))), ('#f0a0d0', float(WAR.get('jasne', 0.0))), ('#d0a0e0', float(WAR.get('lil', 0.0)))]   # 20.11 (wzór 18.11): różowomagentowe, bez liliowych (kwiaty wzoru Lab 47/+46/−2, render gasi nasycenie ok. ×0,6)
def _mix_hex(a, b, t):
    a, b = a.lstrip('#'), b.lstrip('#'); return '#' + ''.join('%02x' % round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t) for i in (0, 2, 4))
# 21.11 (karta wrzosu §4.1): kwiaty ku paletcie wzoru 18.11 (środek #b64c78, cień #963943, światło #d57ca3, akcent #e866b8); kwmix 0 = paleta 20.11
KW_WZOR = ['#c04a88', '#9a3058', '#d57ca3', '#e866b8', '#b64c78', '#8a2a56', '#f0b0d8', '#dcb0ec']
if float(WAR.get('kwmix', 0)): KWIATY = [(_mix_hex(c, KW_WZOR[i], float(WAR['kwmix'])), w) for i, (c, w) in enumerate(KWIATY)]
def _nasyc(h, f):   # nasycenie HSV × f (kwiaty w świetle studia i na tle gry wychodziły pudroworóżowe, wzór: żywa magenta)
    import colorsys; h = h.lstrip('#'); r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)); H, S, V = colorsys.rgb_to_hsv(r, g, b)
    return '#' + ''.join('%02x' % round(x * 255) for x in colorsys.hsv_to_rgb(H, min(1.0, S * f), V))
def _hsv(h, dh=0.0, fs=1.0):   # odcień HSV + dh stopni, nasycenie × fs
    import colorsys; h = h.lstrip('#'); r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)); H, S, V = colorsys.rgb_to_hsv(r, g, b)
    return '#' + ''.join('%02x' % round(x * 255) for x in colorsys.hsv_to_rgb((H + dh / 360) % 1, min(1.0, S * fs), V))
if float(WAR.get('kwsat', 1)) != 1: KWIATY = [(_nasyc(c, float(WAR['kwsat'])), w) for c, w in KWIATY]
# 21.11 (pomiar w torze gry, r3: kwiaty h* +8…+13° wobec −2…+2° wzoru, reszta kępy b* +15…+18 wobec +23…+26): kwh obraca odcień kwiatów ku magencie
# (ujemny = ku fioletowi w HSV), lsat nasyca listki i korę (cieplejsza, bardziej rdzawa reszta kępy trzyma b* całości, K2)
if float(WAR.get('kwh', 0)): KWIATY = [(_hsv(c, float(WAR['kwh'])), w) for c, w in KWIATY]
BLADY = '#f2d6e8'          # jasne końce płatków (blady liliowy z promptu #D6BCE0, jaśniej, bo w cieniu ciemnieje)
PACZEK = ['#9a4a6a', '#a86080', '#8a6a52']
LISC = ['#7a6a26', '#86702c', '#6a5a22', '#8e7a34', '#76602a', '#6a6424', '#7e7a30']   # 20.11: cieplej (wzór 18.11: rudobrązowe pędy, oliwkowe listki; mediana całości b* +12)   # oliwkowa, szałwiowa, leśna, brązowozielona (prompt); wzór: odcień h ok. 90
CZUBEK = '#9aa54a'         # zielony czubek kłosa (młode listki)
KORA0, KORA1 = '#8a5030', '#b07040'
if 'kora0' in WAR: KORA0 = '#' + WAR['kora0']   # kora: brąz u nasady → płowordzawy w górze (wzór: łodygi i ściółka płowobrązowe, h 55–80)
if float(WAR.get('lsat', 1)) != 1:
    LISC = [_hsv(c, float(WAR.get('lh', 0)), float(WAR['lsat'])) for c in LISC]; KORA0, KORA1 = (_hsv(c, 0, float(WAR['lsat'])) for c in (KORA0, KORA1))
OS_KLOSA = '#8a3a4a'   # szypułki: czerwonawe
CIEPLO = tuple(float(x) for x in WAR.get('cieplo', '1.3:0.9:0.6').split(':'))   # 20.11: barwa okluzji (mnożnik R, G, B ciemnej strony)
# 21.11: okluzja kwiatów osobno (ciepła okluzja całości zabierała kwiatom błękit: w grze łososioworóżowe zamiast magentowych, karta luka 1)
KW_AO = tuple(float(x) for x in WAR['kwao'].split(':')) if 'kwao' in WAR else CIEPLO


def lin(h, j=0.0):
    return np.array(ST.srgb(h, j)[:3])


def los_kolor(rng, pal):
    r = rng.random() * sum(w for _, w in pal)
    for c, w in pal:
        r -= w
        if r <= 0: return c
    return pal[-1][0]


# ---------- zbiór drobnych elementów w jednej siatce (kolor w atrybucie ściany „kol”) ----------
class Zbior:
    def __init__(s): s.V = []; s.F = []; s.K = []; s.n = 0

    def dodaj(s, V, F, R, t, kol):
        """V: wierzchołki wzorca (n, 3), F: ściany (listy indeksów), R: obrót i skala 3×3, t: przesunięcie, kol: (len(F), 3) albo (3,)."""
        s.V.append(V @ R.T + t); s.F += [[i + s.n for i in f] for f in F]; s.n += len(V)
        k = np.asarray(kol, float); s.K.append(np.broadcast_to(k, (len(F), 3)) if k.ndim == 1 else k)

    def obiekt(s, nazwa, m, gladkie=True):
        V = np.concatenate(s.V) if s.V else np.zeros((0, 3)); K = np.concatenate(s.K) if s.K else np.zeros((0, 3))
        me = bpy.data.meshes.new(nazwa); me.from_pydata(V.tolist(), [], s.F); me.update()
        at = me.attributes.new('kol', 'FLOAT_COLOR', 'FACE'); at.data.foreach_set('color', np.hstack([K, np.ones((len(K), 1))]).ravel())
        if gladkie: me.shade_smooth()
        o = bpy.data.objects.new(nazwa, me); bpy.context.scene.collection.objects.link(o); o.data.materials.append(m); return o


def baza(os_z, skala=1.0, obrot=0.0):
    """Macierz 3×3: oś Z wzorca w kierunku os_z, obrót wokół niej o `obrot` rad, skala."""
    z = os_z / np.linalg.norm(os_z); a = np.array([0, 0, 1.0]) if abs(z[2]) < 0.9 else np.array([1.0, 0, 0])
    x = np.cross(a, z); x /= np.linalg.norm(x); y = np.cross(z, x)
    c, s_ = math.cos(obrot), math.sin(obrot); x, y = x * c + y * s_, -x * s_ + y * c
    return np.stack([x, y, z], 1) * skala


# ---------- wzorce: dzwonek, pąk, listek ----------
def dzwonek_vf(platki=4, glebokosc=1.0, rozchyl=0.30, ostrosc=0.30, wciecie=0.24, seg=20, pakowy=False):
    """Dzwonek wzdłuż −Z (otwór w −Z), nasada w (0, 0, 0). Zwraca V, F i położenie ściany od nasady (0) do brzegu (1) do koloru.
    platki: liczba płatków (wrzos 4, lawenda 5); rozchyl: o ile końce płatków odchylają się na zewnątrz; ostrosc: wysunięcie czubka płatka;
    wciecie: głębokość wcięcia między płatkami; pakowy: zamknięty pąk (bez otworu)."""
    if pakowy: prof = [(0.0, 0.16), (-0.22, 0.40), (-0.55, 0.46), (-0.82, 0.30), (-0.98, 0.06)]
    else: prof = [(0.0, 0.12), (-0.14, 0.29), (-0.36, 0.41), (-0.6, 0.45), (-0.8, 0.46), (-0.92, 0.5), (-1.0, 0.58)]   # dzwonek: pękata rurka, płatki lekko wywinięte (wzór)
    prof = [(z * glebokosc, r) for z, r in prof]
    V, F, T = [(0, 0, 0.04)], [], []
    for zi, (z, r) in enumerate(prof):
        for k in range(seg):
            a = k / seg * math.tau; lob = math.cos(platki * a)
            if zi == len(prof) - 1 and not pakowy:
                rr = r + rozchyl * max(0.0, lob) - 0.05 * max(0.0, -lob); zz = z - ostrosc * max(0.0, lob) ** 1.5 + wciecie * max(0.0, -lob)
            elif zi == len(prof) - 2 and not pakowy: rr = r + 0.03 * lob; zz = z
            else: rr, zz = r, z
            V.append((math.cos(a) * rr, math.sin(a) * rr, zz))
    n = len(prof)
    for k in range(seg): F.append((0, 1 + k, 1 + (k + 1) % seg)); T.append(0.0)
    for zi in range(n - 1):
        for k in range(seg):
            a0 = 1 + zi * seg + k; a1 = 1 + zi * seg + (k + 1) % seg; F.append((a0, a0 + seg, a1 + seg, a1)); T.append((zi + 1) / (n - 1))   # normalne na zewnątrz (strona tylna = wnętrze dzwonka)
    return np.array(V, float), F, np.array(T)


def listek_vf():
    """Łuskowaty listek wrzosu wzdłuż +Z: wąski, trójkątny, z zaokrąglonym czubkiem, lekko wypukły (grzbiet w −Y)."""
    V = [(-0.30, 0, 0), (0.30, 0, 0), (0, -0.16, 0.05), (-0.17, -0.04, 0.95), (0.17, -0.04, 0.95), (0, -0.08, 1.0), (0, 0, 1.45)]
    F = [(0, 2, 5, 3), (2, 1, 4, 5), (3, 5, 6), (5, 4, 6)]
    return np.array(V, float), F


def szypulka_vf(n=4):   # cienki graniastosłup wzdłuż +Z (0 → 1), promień 1 (skala w macierzy)
    V = [(math.cos(k / n * math.tau), math.sin(k / n * math.tau), z) for z in (0.0, 1.0) for k in range(n)]
    return np.array(V, float), [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]


DZW = dzwonek_vf(); PAK = dzwonek_vf(pakowy=True); LST = listek_vf(); SZYP = szypulka_vf()


def kol_dzwonka(kol, T, rng, jasn=0.0):
    """Kolor ścian dzwonka: nasada ciemniejsza, brzeg płatków jaśniejszy (ku bladej barwie), każdy dzwonek trochę inny."""
    c = kol * (1 + jasn); b = lin(BLADY)
    w = (0.12 * T ** 3)[:, None]; m = (0.78 + 0.27 * T)[:, None]   # mieszanie liniowe z bladym szybko gasi nasycenie: tylko czubki płatków
    return np.clip((c * (1 - w) + b * w) * m, 0, 1)


# ---------- generator kłosa (rodzina „kłos”: wrzos, lawenda, …) ----------
KLOS_WRZOS = dict(
    gest=float(WAR.get('gest', 5.2)),
    zwez=float(WAR.get('zwez', 0.4)),   # 20.11: kłos zwęża się ku czubkowi (dzwonki mniejsze), na wzorze 18.11 kłosy kończą się ostro          # dzwonków na jednostkę długości kłosa
    kat=137.5,         # kąt spirali (filotaksja) w stopniach
    odl=float(WAR.get('odl', 0.24)),          # odsunięcie nasady dzwonka od osi (szypułka)
    zwis=112.0,        # kąt otworu dzwonka od kierunku osi kłosa (0 = w stronę czubka, 90 = prostopadle, 180 = w stronę nasady); wrzos: zwisają
    skala=float(WAR.get('dzw', 0.46)),        # długość dzwonka (j. gry)
    pak_cz=0.10,       # część kłosa przy czubku z pąkami
    ciezar=0.35,       # domieszka kierunku „w dół świata” w osi dzwonka (zwisanie niezależnie od pochylenia kłosa)
    listki=1.0,        # szansa na listek przy osi obok każdego kwiatu (wzór: między dzwonkami zielone listki)
    mieszanie=0.25,    # szansa, że dzwonek weźmie barwę sąsiednią z palety (odcienie w obrębie kłosa)
    czubek=0.5,        # długość zielonego czubka (młode listki) w j. gry
    dzwonek=DZW, pak=PAK,   # wzorce kwiatu i pąka (lawenda: dzwonek_vf(platki=5, …))
    paleta=KWIATY, lisc=LISC, paczek=PACZEK, czubek_kol=CZUBEK, szypulka_kol=OS_KLOSA,   # barwy: mieszanie w kłosie, listki przy osi, pąki, czubek, szypułki
)


def klos(kw, li, P, dl, kolor, wiek, rng, par=KLOS_WRZOS):
    """Kłos wzdłuż łamanej P (punkty od nasady do czubka kłosa, długość dl). kolor: hex kłosa; wiek 0–1: < 0,35 tylko zielony pęd z listkami,
    0,35–0,6 pąki (od zielonych do barwnych), > 0,6 kwiaty otwierają się od nasady kłosa ku czubkowi (pełnia przy 1). Dzwonki do zbioru kw, listki do li."""
    P = np.asarray(P, float); seg = np.linalg.norm(np.diff(P, axis=0), axis=1); s = np.concatenate([[0], np.cumsum(seg)]); L = s[-1]
    def w(t):   # punkt i styczna na łamanej w ułamku t długości
        x = t * L; i = min(len(seg) - 1, int(np.searchsorted(s, x, 'right') - 1)); f = (x - s[i]) / max(seg[i], 1e-6)
        return P[i] * (1 - f) + P[i + 1] * f, (P[i + 1] - P[i]) / max(seg[i], 1e-6)
    n = max(3, int(dl * par['gest'] * (0.55 + 0.45 * min(1.0, wiek / 0.8))))
    otw = max(0.0, min(1.0, (wiek - 0.6) / 0.4)); barwa = max(0.0, min(1.0, (wiek - 0.35) / 0.25))
    c0 = lin(kolor); fi = rng.uniform(0, math.tau)
    tk = 1.0 - par['czubek'] / max(L, 1e-3)   # czubek kłosa bez kwiatów: zielone listki
    for j in range(n):
        t = (j + rng.uniform(-0.25, 0.25)) / n * tk; t = max(0.0, min(tk, t)); p, d = w(t)
        fi += math.radians(par['kat'] + rng.uniform(-14, 14))
        e = np.cross(d, [0, 0, 1.0] if abs(d[2]) < 0.95 else [1.0, 0, 0]); e /= np.linalg.norm(e); f2 = np.cross(d, e)
        rad = e * math.cos(fi) + f2 * math.sin(fi)                                   # kierunek od osi
        wzgl = t / tk                                                                 # 0 nasada kłosa, 1 koniec części z kwiatami
        if wiek < 0.35: continue
        pak = wzgl > otw * (1 - par['pak_cz']) + 1e-6 if otw < 1 else wzgl > 1 - par['pak_cz'] * rng.uniform(0.6, 1.3)
        zw = math.radians(par['zwis'] + rng.uniform(-15, 15) - (par['zwis'] - 40) * (0.4 + 0.6 * wzgl) * pak)   # pąki przy czubku przytulone do osi
        kier = d * math.cos(zw) + rad * math.sin(zw)                                  # oś otworu dzwonka (−Z wzorca): od osi na zewnątrz i w dół
        if not pak: kier = norm(kier + np.array([0, 0, -par['ciezar']]))               # szypułka ugina się pod ciężarem kwiatu (pochyły kłos: dzwonki dalej w dół)
        sk = par['skala'] * (rng.uniform(0.62, 0.8) if pak else rng.uniform(0.88, 1.1)) * (0.7 + 0.3 * min(1.0, wiek / 0.8)) * (1 - par.get('zwez', 0.0) * wzgl)
        odl = par['odl'] * (0.55 if pak else 1.0) * sk / par['skala']; ks = norm(rad * 0.9 + d * 0.35); pos = p + ks * odl   # szypułka od osi do nasady dzwonka
        kw.dodaj(*SZYP, np.stack([np.cross(ks, d) / max(np.linalg.norm(np.cross(ks, d)), 1e-6) * 0.035, norm(np.cross(ks, np.cross(ks, d))) * 0.035, ks * odl], 1), p, lin(par['szypulka_kol']) * rng.uniform(0.85, 1.1))
        if rng.random() < par['listki']:   # listek przy osi
            a2 = fi + math.pi * rng.uniform(0.6, 1.4); r2 = e * math.cos(a2) + f2 * math.sin(a2)
            li.dodaj(*LST, baza(norm(d * 0.75 + r2 * 0.6), 0.2 * rng.uniform(0.8, 1.2), a2), p + r2 * 0.03, lin(rng.choice(par['lisc']), rng.uniform(-0.1, 0.2)))
        V, F, T = par['pak'] if pak else par['dzwonek']
        R = baza(-kier, sk, rng.uniform(0, math.tau))
        if pak:
            kp = lin(rng.choice(par['paczek'])) if barwa < 1 or wzgl > 0.97 else c0 * 0.92
            kol = (lin(par['czubek_kol']) * (1 - barwa) + kp * barwa) * rng.uniform(0.9, 1.08); kw.dodaj(V, F, R, pos, np.clip(kol * (0.82 + 0.25 * T[:, None]), 0, 1))
        else:
            cb = lin(los_kolor(rng, par['paleta'])) * 0.5 + c0 * 0.5 if rng.random() < par['mieszanie'] else c0
            kw.dodaj(V, F, R, pos, kol_dzwonka(cb, T, rng, rng.uniform(-0.14, 0.12)))
    # zielony czubek: drobne młode listki ściśnięte przy osi
    for j in range(7):
        t = tk + (1 - tk) * (j / 6.0) * 0.96; p, d = w(t)
        for k in range(2):
            a = j * 1.57 + k * math.pi; e = np.cross(d, [0, 0, 1.0] if abs(d[2]) < 0.95 else [1.0, 0, 0]); e /= np.linalg.norm(e); f2 = np.cross(d, e)
            rad = e * math.cos(a) + f2 * math.sin(a); kk = d * 0.8 + rad * 0.45
            li.dodaj(*LST, baza(kk, 0.17 * (1 - 0.4 * j / 6), a), p + rad * 0.03, lin(par['czubek_kol'], rng.uniform(-0.15, 0.12)))


# ---------- łodygi ----------
class Lodygi:
    """Krzywe z promieniem w każdym punkcie (jedna krzywa Blendera, wiele odcinków) + rejestr odcinków do listków."""
    def __init__(s, nazwa): s.c = bpy.data.curves.new(nazwa, 'CURVE'); s.c.dimensions = '3D'; s.c.bevel_depth = 1.0; s.c.bevel_resolution = 2; s.c.use_fill_caps = True; s.odc = []

    def linia(s, pkt, r, rodzaj='lodyga'):
        sp = s.c.splines.new('POLY'); sp.points.add(len(pkt) - 1)
        for i, (q, rr) in enumerate(zip(pkt, r)): sp.points[i].co = (q[0], q[1], q[2], 1); sp.points[i].radius = rr
        s.odc.append((np.array(pkt), np.array(r), rodzaj))

    def obiekt(s, m):
        o = bpy.data.objects.new(s.c.name, s.c); bpy.context.scene.collection.objects.link(o); o.data.materials.append(m); return o


def bezier(p0, t0, p1, t1, rng, krzyw=0.35, drgania=0.0):
    L = np.linalg.norm(p1 - p0); n = max(3, int(L / 0.3)); a = p0 + t0 * L * krzyw; b = p1 - t1 * L * krzyw
    out = []
    for i in range(n + 1):
        u = i / n; q = (1 - u) ** 3 * p0 + 3 * (1 - u) ** 2 * u * a + 3 * (1 - u) * u * u * b + u ** 3 * p1
        if 0 < i < n and drgania: q = q + rng.normal(0, drgania, 3) * math.sin(u * math.pi)
        out.append(q)
    return out


def norm(v): return v / max(np.linalg.norm(v), 1e-9)


def grubosc(n, wiek):   # promień łodygi nad rozwidleniem z liczby kłosów (model rur: przekrój ~ liczba końców)
    return (0.055 + 0.052 * n ** 0.55) * (0.55 + 0.45 * wiek)


def galezie(LG, S, dS, cele, rng, wiek, gl=0):
    """Rozgałęzienie od punktu S (kierunek dS) do celów (słowniki z 'B' nasada kłosa, 'd' kierunek kłosa): grupy celów według kierunku od S,
    dla każdej grupy odcinek do punktu rozwidlenia i dalej rekurencyjnie; pojedynczy cel: odcinek wprost do nasady kłosa."""
    if len(cele) == 1 or gl >= 5:
        for c in cele:
            p = bezier(S, dS, c['B'], c['d'], rng, 0.38, 0.06); r0 = grubosc(1, wiek); LG.linia(p, np.linspace(r0 * 1.15, r0 * 0.8, len(p)))
        return
    k = 2 if len(cele) < 6 else 3 if gl > 0 else min(20, max(12, len(cele) // 20))   # z nasady kilkanaście pni w wachlarz (wzór)
    X = np.array([norm(c['B'] - S) for c in cele]); C = X[rng.choice(len(X), k, replace=False)]
    for _ in range(12):
        lab_ = ((X[:, None] - C[None]) ** 2).sum(-1).argmin(1)
        C = np.array([norm(X[lab_ == j].mean(0)) if (lab_ == j).any() else C[j] for j in range(k)])
    for j in range(k):
        g = [c for c, l in zip(cele, lab_) if l == j]
        if not g: continue
        if len(g) == 1 and gl > 0: galezie(LG, S, dS, g, rng, wiek, gl + 1); continue
        B = np.mean([c['B'] for c in g], 0); dist = np.linalg.norm(B - S)
        fr = 0.4 if gl == 0 else rng.uniform(0.35, 0.55)
        F = S + (B - S) * fr + (rng.normal(0, 0.25, 3) if gl else 0)
        if gl == 0: F[2] = max(F[2], 1.2)
        dF = norm(norm(B - S) * 0.7 + dS * 0.3 + np.array([0, 0, 0.25]))
        S2 = S + (np.array([rng.uniform(-1.4, 1.4), rng.uniform(-0.9, 0.9), 0]) if gl == 0 else 0)   # pnie wychodzą z kilku miejsc nasady
        p = bezier(S2, dS if gl else norm(dF + np.array([0, 0, 0.3])), F, dF, rng, 0.35, 0.10 if gl else 0.05)
        LG.linia(p, np.linspace(grubosc(len(g), wiek) * (0.85 if gl == 0 else 1.0), grubosc(len(g), wiek) * (0.75 if gl == 0 else 0.92), len(p)), 'pien' if gl == 0 else 'lodyga')
        galezie(LG, F, dF, g, rng, wiek, gl + 1)


def listki_na(li, odc, rng, gest=8.0, od=0.15, dl=0.30, kat=(40, 62), kolory=LISC, jasn=0.0):
    """Listki w czterech rzędach (pary naprzeciwległe, kolejne obrócone o 90°) wzdłuż łamanej P od ułamka `od` długości."""
    P, R, _ = odc; seg = np.linalg.norm(np.diff(P, axis=0), axis=1); s = np.concatenate([[0], np.cumsum(seg)]); L = s[-1]
    if L < 0.2: return
    n = int(L * gest); faza = rng.uniform(0, math.pi)
    for j in range(n):
        x = (od + (1 - od) * (j + rng.uniform(0, 0.6)) / max(1, n)) * L; i = min(len(seg) - 1, int(np.searchsorted(s, x, 'right') - 1))
        f = (x - s[i]) / max(seg[i], 1e-6); p = P[i] * (1 - f) + P[i + 1] * f; d = (P[i + 1] - P[i]) / max(seg[i], 1e-6); r = R[i] * (1 - f) + R[i + 1] * f
        e = np.cross(d, [0, 0, 1.0] if abs(d[2]) < 0.95 else [1.0, 0, 0]); e /= np.linalg.norm(e); f2 = np.cross(d, e)
        kk = rng.choice(kolory)
        for k in range(2):
            a = faza + j * math.pi / 2 + k * math.pi + rng.uniform(-0.25, 0.25); rad = e * math.cos(a) + f2 * math.sin(a)
            ka = math.radians(rng.uniform(*kat)); kier = d * math.cos(ka) + rad * math.sin(ka)
            li.dodaj(*LST, baza(kier, dl * rng.uniform(0.8, 1.15), a + math.pi / 2), p + rad * r * 0.8, lin(kk, rng.uniform(-0.18, 0.15) + jasn + float(WAR.get('lj', 0.0))))


# ---------- materiały ----------
def mat_atr(nazwa, rough=0.55, przeswit=0.0, ao=(1.6, 0.3), tyl=1.0, bump=0.0, spec=0.5, wnetrze=None, cieplo=None):
    """Materiał z koloru ściany (atrybut „kol”): przyciemnienie okluzją (wnętrze kępy), strona tylna ciemniejsza (wnętrze dzwonka), opcjonalnie
    domieszka przeświecania (cienkie płatki pod światło)."""
    m = bpy.data.materials.new(nazwa); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; out = nt.nodes['Material Output']
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_type = 'GEOMETRY'; at.attribute_name = 'kol'; src = at.outputs['Color']
    if tyl < 1.0:
        g = nt.nodes.new('ShaderNodeNewGeometry'); mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
        nt.links.new(g.outputs['Backfacing'], mx.inputs['Factor']); nt.links.new(src, mx.inputs[6]); mx.inputs[7].default_value = (tyl, tyl * 0.9, tyl * 0.9, 1)
        src = mx.outputs[2]
    if wnetrze:   # wnętrze dzwonka (strona tylna ścian) rozjaśnione ku bladej barwie: na wzorze jasny środek kwiatu
        g = nt.nodes.new('ShaderNodeNewGeometry'); mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MIX'
        mf = nt.nodes.new('ShaderNodeMath'); mf.operation = 'MULTIPLY'; mf.inputs[1].default_value = wnetrze[1]; nt.links.new(g.outputs['Backfacing'], mf.inputs[0])
        nt.links.new(mf.outputs[0], mx.inputs['Factor']); nt.links.new(src, mx.inputs[6]); mx.inputs[7].default_value = ST.srgb(wnetrze[0]); src = mx.outputs[2]
    if ao:
        aon = nt.nodes.new('ShaderNodeAmbientOcclusion'); aon.inputs['Distance'].default_value = ao[0]; aon.samples = 4
        mr = nt.nodes.new('ShaderNodeMix'); mr.data_type = 'RGBA'; nt.links.new(aon.outputs['AO'], mr.inputs['Factor'])   # 20.11: okluzja ciepła (wnętrze kępy rudobrązowe, nie szare)
        C = cieplo or CIEPLO; mr.inputs[6].default_value = (ao[1] * C[0], ao[1] * C[1], ao[1] * C[2], 1); mr.inputs[7].default_value = (1, 1, 1, 1)
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
        nt.links.new(src, mx.inputs[6]); nt.links.new(mr.outputs[2], mx.inputs[7]); src = mx.outputs[2]
    nt.links.new(src, b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    if 'emisja' in WAR:   # diagnostyka: sam kolor z atrybutu jako emisja (bez cieniowania)
        e = nt.nodes.new('ShaderNodeEmission'); nt.links.new(at.outputs['Color'], e.inputs['Color']); nt.links.new(e.outputs[0], out.inputs['Surface']); return m
    if bump:
        t = nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 60; bn = nt.nodes.new('ShaderNodeBump'); bn.inputs['Strength'].default_value = bump
        nt.links.new(t.outputs['Fac'], bn.inputs['Height']); nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Specular IOR Level'].default_value = spec
    if przeswit:
        tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); nt.links.new(src, tr.inputs['Color']); ms = nt.nodes.new('ShaderNodeMixShader'); ms.inputs['Fac'].default_value = przeswit
        nt.links.new(b.outputs['BSDF'], ms.inputs[1]); nt.links.new(tr.outputs['BSDF'], ms.inputs[2]); nt.links.new(ms.outputs['Shader'], out.inputs['Surface'])
    return m


def tekstura(nt, b, kolor_wej, nazwa, skala, mnoz, wspl='Object'):
    """Tekstura Poly Haven (rzut BOX) mnożona z kolorem, mapa normalnych; bez pliku: szum (render nie staje)."""
    pd, pn = os.path.join(TEKSTURY, nazwa + '_diff_1k.jpg'), os.path.join(TEKSTURY, nazwa + '_nor_gl_1k.jpg')
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (skala, skala, skala); nt.links.new(tc.outputs[wspl], mp.inputs['Vector'])
    if not os.path.exists(pd):
        print('UWAGA: brak tekstury', pd); nt.links.new(kolor_wej, b.inputs['Base Color']); return
    td = nt.nodes.new('ShaderNodeTexImage'); td.image = bpy.data.images.load(pd); td.projection = 'BOX'; td.projection_blend = 0.3; nt.links.new(mp.outputs['Vector'], td.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = mnoz
    nt.links.new(kolor_wej, mx.inputs[6]); nt.links.new(td.outputs['Color'], mx.inputs[7]); src = mx.outputs[2]
    nt.links.new(src, b.inputs['Base Color'])
    if os.path.exists(pn):
        tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(pn); tn.image.colorspace_settings.name = 'Non-Color'; tn.projection = 'BOX'; tn.projection_blend = 0.3
        nt.links.new(mp.outputs['Vector'], tn.inputs['Vector']); nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.7
        nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    return src


def mat_kora():
    m = bpy.data.materials.new('kora_wrzos'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.8
    tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.5; mr.inputs['From Max'].default_value = H_F * 0.55
    rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = ST.srgb(KORA0); rp.color_ramp.elements[1].color = ST.srgb(KORA1)
    nt.links.new(tc.outputs['Object'], sx.inputs[0]); nt.links.new(sx.outputs['Z'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], rp.inputs['Fac'])
    src = tekstura(nt, b, rp.outputs['Color'], 'bark_willow', 0.9, 0.3) or rp.outputs['Color']
    aon = nt.nodes.new('ShaderNodeAmbientOcclusion'); aon.inputs['Distance'].default_value = 1.6; aon.samples = 4; mr2 = nt.nodes.new('ShaderNodeMapRange'); mr2.inputs['To Min'].default_value = float(WAR.get('aok', 0.22))
    nt.links.new(aon.outputs['AO'], mr2.inputs['Value']); mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
    nt.links.new(src, mx.inputs[6]); nt.links.new(mr2.outputs['Result'], mx.inputs[7]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    return m


def mat_gleba():
    m = bpy.data.materials.new('gleba_wrzos'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.92
    k = nt.nodes.new('ShaderNodeRGB'); k.outputs[0].default_value = ST.srgb('#9a7a48'); tekstura(nt, b, k.outputs[0], 'forest_leaves_04', 0.22, 1.0); return m


# ---------- krzew ----------
def wrzos(wiek=1.0, ziarno=4207):
    rng = np.random.default_rng(ziarno); random.seed(ziarno)
    sk = 0.42 + 0.58 * wiek                      # rozmiar kępy rośnie z wiekiem
    ue = math.radians(8.0); cu, su = math.cos(ue), math.sin(ue)

    def X(xf): return (xf - 0.5) * W_F * sk
    def Zimg(zf): return (Z0 + zf * H_F) * sk
    def Zw(zi, y): return (zi - y * su) / cu      # wysokość w świecie, żeby punkt na głębokości y trafił w obraz na wysokość zi (kamera 8° z góry)
    def bryla_top(xf): return float(np.interp(xf, np.linspace(0, 1, 41), BRYLA_TOP))
    def bryla_boki(zf):
        zz = np.linspace(0, 1, 21); return float(np.interp(zf, zz, [b[0] for b in BRYLA_BOKI])), float(np.interp(zf, zz, [b[1] for b in BRYLA_BOKI]))
    def glebia(xf, zf):   # pół głębokości kępy w punkcie obrazu: przekrój poziomy jak elipsa 0,75 szerokości bryły na tej wysokości
        l, r = bryla_boki(zf); a = max(1e-3, (r - l) / 2); c = (l + r) / 2; u = (xf - c) / a
        return 0.75 * a * W_F * sk * math.sqrt(max(0.0, 1 - min(1.0, u * u)))

    cele = []
    def kierunek(T, lean=1.0):   # kłos prosto w górę w środku, na bokach odchylony na zewnątrz
        return norm(np.array([T[0] / (W_F * sk / 2) * 0.85 * lean, T[1] / (W_F * sk / 2) * 0.6 * lean, 1.0]))

    def dodaj_klos(T, d, dl, typ='klos'):
        B = T - d * dl; cele.append(dict(T=T, B=B, d=d, dl=dl, typ=typ))

    # 1) kłosy wystające z obrysu wzoru: koniec i kierunek z pomiaru
    for xt, zt, xb, zb in KLOSY_OBRYS:
        if zt < 0.06: continue
        y = rng.uniform(-0.25, 0.25) * W_F * sk * 0.2
        T = np.array([X(xt), y, Zw(Zimg(zt), y)]); B0 = np.array([X(xb), y, Zw(Zimg(zb), y)])
        d = norm(T - B0) if np.linalg.norm(T - B0) > 0.3 else kierunek(T)
        if zt < 0.36:   # pod bryłą: dolne gałązki (z listkami), część z krótkim kłosem jak na wzorze (lewa dolna gałąź kwitnie)
            d = norm(np.array([d[0], d[1], 0]) + np.array([0, 0, 0.45])); dodaj_klos(T, d, max(1.4, np.linalg.norm(T - B0) * 1.1) * sk, 'nisko' if zt > 0.27 else 'galazka')
        else:
            dodaj_klos(T, norm(d * 0.8 + kierunek(T) * 0.2), min(4.6, max(2.4, np.linalg.norm(T - B0) * 1.25 + 1.0)) * sk)
    # 2) brzeg bryły: kłosy z końcem na górnym obrysie i na bokach (sylwetka kopuły)
    n_brzeg = int(float(WAR.get('nb', 50)) * (0.4 + 0.6 * wiek))
    # 21.11 (karta luka 2, reguła stopu 20.11: sama gęstość nie ruszyła S3): brzeg nierówny inną metodą: kłosy w skupiskach z przerwami (skup),
    # część sterczy ponad bryłę (wyst: udział, wyst_h: najwyżej ułamek H) i boczne grona (gr: udział kłosów brzegu z gronem odchylonym na zewnątrz)
    SKUP, WYST, WYST_H, GR = float(WAR.get('skup', 0)), float(WAR.get('wyst', 0)), float(WAR.get('wyst_h', 0.08)), float(WAR.get('gr', 0))
    srodki = np.sort(rng.uniform(0.1, 0.92, max(3, n_brzeg // 4))) if SKUP else None   # bez nowych losowań przy 0: domyślny render jak 20.11
    for i in range(n_brzeg):
        xf = 0.1 + 0.82 * (i + rng.uniform(0.2, 0.8)) / n_brzeg
        if SKUP: c = srodki[np.argmin(abs(srodki - xf))]; xf = xf + (c - xf) * SKUP * rng.uniform(0.5, 1.0)
        zt = bryla_top(xf)
        if zt < 0.4: continue   # kolumny bez bryły (interpolacja do 0 na brzegach dawała kłos przy ziemi)
        y = rng.uniform(-0.3, 0.3) * glebia(xf, zt * 0.85); zt *= rng.uniform(0.94, 1.0)
        if WYST and rng.random() < WYST: zt += WYST_H * rng.uniform(0.3, 1.0) ** 0.7; y *= 0.5
        T = np.array([X(xf), y, Zw(Zimg(zt), y)]); d = kierunek(T); dl = rng.uniform(3.0, 4.6) * sk; dodaj_klos(T, d, dl)
        if GR and rng.random() < GR:   # boczne grono: od 0,35–0,6 długości kłosa w bok, krótsze, odchylone na zewnątrz kępy
            bok = np.array([np.sign(T[0] + 1e-6) * rng.uniform(0.5, 1.0) if rng.random() < 0.7 else -np.sign(T[0] + 1e-6) * rng.uniform(0.4, 0.8), rng.normal(0, 0.2), 0])
            P = T - d * dl * rng.uniform(0.35, 0.6); d2 = norm(d * 0.7 + bok); dl2 = dl * rng.uniform(0.45, 0.7); dodaj_klos(P + d2 * dl2, d2, dl2)
    for zf in np.linspace(0.3, 0.72, 9):   # boki bryły
        for strona in (0, 1):
            l, r = bryla_boki(zf); xf = (l if strona == 0 else r) + rng.uniform(-0.005, 0.01) * (1 if strona == 0 else -1)
            y = rng.uniform(-0.3, 0.3) * 4 * sk; T = np.array([X(xf), y, Zw(Zimg(zf), y)])
            d = norm(np.array([(-1 if strona == 0 else 1) * 0.9, 0, 1.0])); dodaj_klos(T, d, rng.uniform(2.4, 3.6) * sk)
    # 3) powierzchnia bryły: przód i tył (głębia), gęściej u góry
    n_pow = int(float(WAR.get('npow', 200)) * (0.3 + 0.7 * wiek)); k = 0; prob = 0
    while k < n_pow and prob < 20000:
        prob += 1; xf = rng.uniform(0.05, 0.95); zf = rng.uniform(0.25, 0.95)
        l, r = bryla_boki(zf)
        if not (l + 0.02 < xf < r - 0.02) or zf > bryla_top(xf) - 0.03: continue
        if rng.random() > 0.35 + 0.65 * (zf - 0.25) / 0.7: continue
        g = glebia(xf, zf); przod = rng.random() < 0.62; y = (-1 if przod else 1) * g * rng.uniform(0.55, 1.0)
        if przod and abs(xf - 0.5) < 0.22 and zf < float(WAR.get('prz', 0.42)): continue   # z przodu nad nasadą kwiaty wyżej: widać pnie (wzór)
        T = np.array([X(xf), y, Zw(Zimg(zf), y)]); dodaj_klos(T, kierunek(T, 1.2), rng.uniform(2.8, 4.4) * sk); k += 1
    # 3b) kwitnące kłosy nisko na bokach kępy (wzór: kwiaty schodzą po bokach do ok. 15% wysokości)
    for i in range(int(float(WAR.get('n3b', 44)) * (0.3 + 0.7 * wiek))):
        zf = rng.uniform(0.14, 0.42); l, r = bryla_boki(zf); strona = rng.random() < 0.5; xf = l + rng.uniform(0.0, 0.16) if strona else r - rng.uniform(0.0, 0.16)
        g = glebia(xf, zf); y = -g * rng.uniform(0.3, 1.0) if rng.random() < 0.65 else g * rng.uniform(0.3, 1.0); T = np.array([X(xf), y, Zw(Zimg(zf), y)])
        dodaj_klos(T, norm(kierunek(T, 1.4) + np.array([0, 0, 0.2])), rng.uniform(2.2, 3.4) * sk)
    # 4) podszycie: gałązki z listkami w dolnej części bryły, z przodu i po bokach (wzór: dół kępy zielony i rdzawy, bez prześwitów między pniami)
    for i in range(int(float(WAR.get('npod', 40)) * (0.3 + 0.7 * wiek))):
        zf = rng.uniform(0.08, 0.4); l, r = bryla_boki(zf); xf = rng.uniform(l, r); g = glebia(xf, zf); y = -g * rng.uniform(0.3, 1.0) if rng.random() < 0.6 else g * rng.uniform(0.3, 1.0)
        if abs(xf - 0.5) < 0.2 and zf < 0.3 and y < 0: continue   # przód nad nasadą bez gałązek: widać drzewiaste pnie w wachlarz (wzór, prompt: „visible woody stems”)
        T = np.array([X(xf), y, Zw(Zimg(zf), y)]); d = norm(np.array([T[0], T[1], 0]) / (W_F * sk / 2) + np.array([0, 0, rng.uniform(0.1, 0.6)]))
        dodaj_klos(T, d, rng.uniform(1.4, 2.6) * sk, 'galazka' if rng.random() < 0.7 else 'nisko')
    # 5) wnętrze: gałązki z listkami w głębi bryły (między kłosami widać ciemne listowie, nie tło)
    for i in range(int(float(WAR.get('nwn', 90)) * (0.3 + 0.7 * wiek))):
        zf = rng.uniform(0.3, 0.75); l, r = bryla_boki(zf); xf = rng.uniform(l + 0.05, r - 0.05)
        if zf > bryla_top(xf) - 0.08: continue
        g = glebia(xf, zf); y = rng.uniform(-0.45, 0.45) * g; T = np.array([X(xf), y, Zw(Zimg(zf), y)])
        dodaj_klos(T, norm(kierunek(T) + rng.normal(0, 0.3, 3)), rng.uniform(1.6, 2.8) * sk, 'wnetrze')
    # podzbiór dla młodszej rośliny (mniej kłosów); kolejność losowa, obrys wzoru zostaje najdłużej
    if wiek < 1:
        cele = [c for i, c in enumerate(cele) if rng.random() < 0.35 + 0.65 * wiek or (i < len(KLOSY_OBRYS) and rng.random() < 0.6)]
    print('WRZOS cele', len(cele), 'wiek', wiek)

    # łodygi: pnie z nasady → rozwidlenia → nasady kłosów; potem osie kłosów
    LG = Lodygi('lodygi'); OS = Lodygi('osie'); kw = Zbior(); li = Zbior()
    nis = [c for c in cele if c['typ'] in ('galazka', 'nisko')]   # dolne gałązki: własne rozgałęzienie od nasady (wzór: wychodzą nisko w bok, nie zwisają z góry)
    galezie(LG, np.array([0, 0, 0.2]), np.array([0, 0, 1.0]), [c for c in cele if c['typ'] not in ('galazka', 'nisko')], rng, wiek)
    if nis: galezie(LG, np.array([0, 0, 0.6 * sk]), np.array([0, 0, 1.0]), nis, rng, wiek, 1)
    for c in cele:
        dl = c['dl']; T = c['T']; B = c['B']; d = c['d']
        dT = norm(d + np.array([0, 0, 0.25 if c['typ'] == 'klos' else 0.1]))
        p = bezier(B, d, T, dT, rng, 0.3, 0.04); r0 = grubosc(1, wiek) * 0.75
        OS.linia(p, np.linspace(r0, r0 * 0.45, len(p)), 'os')
        if c['typ'] == 'wnetrze':   # w głębi kępy: ciemniejsze, starsze listki (wzór: ciemnobrązowe wnętrze między kłosami)
            listki_na(li, OS.odc[-1], rng, gest=8.0, od=0.0, dl=0.34, kat=(50, 75), jasn=float(WAR.get('wnj', -0.35))); continue   # 21.11 wnj: ciemniejsze wnętrze (T1 przybliżenia p10)
        if c['typ'] == 'galazka':
            listki_na(li, OS.odc[-1], rng, gest=9.0, od=0.0, dl=0.34, kat=(55, 80)); continue
        dk = dl * (0.55 if c['typ'] == 'nisko' else 0.9)
        n0 = int(len(p) * (1 - dk / max(dl, 1e-3)))
        klos(kw, li, p[n0:], dk, los_kolor(rng, KWIATY), wiek, rng)
        listki_na(li, (OS.odc[-1][0][:max(2, n0 + 1)], OS.odc[-1][1][:max(2, n0 + 1)], 'os'), rng, gest=4.0, od=0.0, dl=0.28)   # wzór: między kłosami u góry ciemne wnętrze i łodygi, mało zieleni
    # listki na łodygach (młodsze części) i gałązki boczne z samymi listkami (zielone pióra u dołu kępy)
    for P, R, rodz in list(LG.odc):
        if rodz == 'pien': listki_na(li, (P, R, rodz), rng, gest=2.0, od=0.5, dl=0.26, kolory=LISC[-3:]); continue
        zs = P[:, 2].mean(); listki_na(li, (P, R, rodz), rng, gest=7.0 if zs < 0.45 * H_F * sk else 3.0, od=0.1, dl=0.36)
        if zs < 0.45 * H_F * sk and rng.random() < float(WAR.get('pior', 0.5)):
            for _ in range(rng.integers(1, 4)):
                i = int(rng.integers(1, len(P) - 1)); q = P[i]; d = norm(P[i] - P[i - 1]); bok = norm(np.array([q[0], q[1] * 1.3, 0]) + rng.normal(0, 0.4, 3))
                if abs(q[0]) < 5 * sk and q[2] < 6 * sk and q[1] < 0.5: continue   # bez piórek przed pniami
                kier = norm(d * 0.5 + bok * 0.8 + np.array([0, 0, rng.uniform(-0.25, 0.25)])); L = rng.uniform(1.2, 2.6) * sk
                pp = bezier(q, kier, q + kier * L + np.array([0, 0, 0.3 * L]), norm(kier + np.array([0, 0, 0.5])), rng, 0.35, 0.05)
                rr = np.linspace(R[i] * 0.45, 0.03, len(pp)); OS.linia(pp, rr, 'piorko'); listki_na(li, OS.odc[-1], rng, gest=10.0, od=0.05, dl=0.32, kat=(55, 82))
    print('WRZOS dzwonki+pąki', len(kw.V), 'listki', len(li.V), 'odcinki', len(LG.odc) + len(OS.odc))

    kora = mat_kora(); LG.obiekt(kora); OS.obiekt(kora)
    kw.obiekt('kwiaty', mat_atr('platki', 0.5, przeswit=0.06, ao=(0.8, float(WAR.get('kwaos', 0.6))), spec=0.2, wnetrze=('#f6e2ea', 0.18), cieplo=KW_AO))
    li.obiekt('liscie', mat_atr('liscie_wrzos', 0.62, przeswit=0.1, ao=(1.6, float(WAR.get('aol', 0.26))), bump=0.15), gladkie=False)
    # 20.11: bez kopczyka ściółki (karta L3: ciemny krążek u podstawy; podłożem jest ziemia warstwy); tylko krótkie nasady korzeni przy pniach
    KR = Lodygi('korzenie')
    for k in range(9):   # grube korzenie z nasady, wchodzą w ściółkę
        a = k / 9 * math.tau + rng.uniform(-0.3, 0.3); d2 = np.array([math.cos(a), math.sin(a) * 0.75, 0])
        pts = [d2 * rr * rng.uniform(0.9, 1.1) * sk + np.array([0, 0, z * sk]) for rr, z in [(0.3, 0.6), (1.0, 0.35), (1.6, 0.0)]]
        KR.linia(pts, [0.28 * sk, 0.2 * sk, 0.1 * sk])
    KR.obiekt(kora)
    return sk


# ---------- scena ----------
ST.scena(A); bpy.context.scene.cycles.max_bounces = 4   # 6 → 4: czas renderu (≤ 6 min na 2 wątkach), różnica w obrazie niewidoczna przy tylu drobnych elementach
sk = wrzos(WIEK, int(WAR.get('ziarno', 4207)))
SG = 1.062   # skala w grze: kępa tej samej szerokości co v14 (sprite r_wrzos 44 j.); cała scena skalowana od nasady, więc kwiaty i listki zachowują proporcje
for o in bpy.context.scene.objects:
    if o.type in ('MESH', 'CURVE'): o.scale = tuple(x * SG for x in o.scale); o.location = tuple(x * SG for x in o.location)
sk *= SG
bpy.context.scene.cycles_curves.shape = 'THICK'
SW, NIEB, EKS = float(WAR.get('sw', 1.3)), float(WAR.get('nieb', 0.55)), float(WAR.get('eks', 0.0))
ST.swiatla(SW); bpy.context.scene.world.node_tree.nodes['Background'].inputs[1].default_value = NIEB; bpy.context.scene.view_settings.exposure = EKS
if A.tlo: ST.cien_pod(70 * sk, 50 * sk, z=0.0)   # cień tylko w podglądzie jak wzór; gra rysuje własny
w, h = W_F * sk * 1.02, H_F * sk * 1.04
ST.kamera_34((0, 0, (Z0 + H_F / 2) * sk), w, h, 3, A, obrot=0.0, uniesienie=8.0)
if 'kadr' in WAR:   # podgląd fragmentu w pełnej rozdzielczości (kadr=x0:x1:y0:y1 w ułamkach, y od dołu); tylko do oceny szczegółu, nie do gry
    r = bpy.context.scene.render; r.use_border = True; r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = map(float, WAR['kadr'].split(':'))
if A.wariant: open(os.path.join(A.out, 'wariant.txt'), 'w').write(A.wariant + '\n')   # 21.11: Actions (render.yml, strojenie.py) szuka wariant.txt z kluczem
ST.render(A, 'r_wrzos' if WIEK >= 1 else 'r_wrzos_wiek%02d' % round(WIEK * 100), kotwica=(0, 0, 0), px=float(WAR.get('px', 4.3)))   # 20.11: mała wersja ay ok. 140 (karta P1), _z: --cel 700 → ay ok. 500 (P4 ≤ 160 KB)
