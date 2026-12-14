# -*- coding: utf-8 -*-
"""„Zestaw Seed” (11.11.2026): 5 kroków wzrostu z nasionka według finalnych wzorów, dwie serie:
liściasta (wzór) i iglasta (`…-wzor-nasiona-iglaste.jpg`).

Wzory (obrazy z AI) to tylko wzór: biorę z nich liczby (ramki klatek, wysokości, kąty, barwy w Lab); w plikach gry nie ma z nich ani piksela.
Każda klatka: kremowe nasionko z bruzdą (od kroku 1 pęknięte) wpuszczone na 1/3 wysokości w płaską ziemię grządki (24.11, karta
`studio/krytyk/seed-pilot/etapy-KARTA.md`: bez kopczyka i mchu; pod ziemią nic, więc widać grządkę gry), miękki cień kontaktowy (alfa ≤ 0,4).
  krok 0 nasionko · 1 haczyk kiełka · 2 pęd (liściasta: jeden liść; iglasta: pęk igieł) · 3 mała sadzonka (3 liście / 3 gałązki igieł)
  · 4 większa sadzonka (5 liści / 5 gałązek igieł).

Generator (jeden dla obu serii, parametry zamiast rzeźby):
  nasionko(otwarcie)            skorupa jak u pistacji: elipsoida z bruzdą (rowek wzdłuż płaszczyzny szwu), od kroku 1 dwie połówki z grubością,
                                górna uchyla się na zawiasie przy lewym końcu;
  lodyga(punkty, promienie)     łodyga/haczyk: krzywa z profilem koła, barwa z wysokości (iglasta: brązowa u dołu);
  lisc(…, wiek)                 liść jajowaty z ostrym czubkiem, zagłębiony nerw główny, wklęsły, ogonek; nerwy i połysk w materiale (UV);
  igla(…, wiek), galazka_igiel  igła: sześciokątny stożek z jaśniejszym grzbietem; gałązka: igły po obu stronach pod kątem do przodu;
Parametr `wiek` (0–1) skaluje liść i igłę (młode mniejsze i jaśniejsze), więc te same funkcje dadzą później etapy innych roślin.

Kotwica (24.11): ax = środek nasiona, ay = dół nasiona − 10,4 px (gra rysuje w (g.x, szczytY − 3) × KROK_SC 1,15, więc dół nasiona wypada na ziemi).
Nasionko jest w obu seriach i we wszystkich krokach to samo (w grze nie „skacze” przy zmianie kroku); wysokość rośliny dopasowana do karty (H_CEL).
Sprite'y: etap_l0…etap_l4 (liściasta), etap_i0…etap_i4 (iglasta), px 4.

Użycie: $BLENDER -b -t 2 -P gry/gra8/seed/blender/zestaw/nasiona.py -- --out <katalog> [--wariant seria=l,krok=0] [--cel 700] [--samples 48]
Bramka (każda klatka z wyciętym kadrem wzoru): python3 -I gry/gra8/seed/blender/porownaj.py KADR.png <out>/etap_l2.png --szer-gra <px CSS>
"""
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import studio as ST

A = ST.argumenty()
import json
# 24.11: --wariant także jako JSON (render.yml w publicznym repo renderu podaje warianty jako JSON z kluczem _klucz); wariant.txt dla strojenie.py
WAR = ({str(k): str(v) for k, v in json.loads(A.wariant).items() if k != '_klucz'} if A.wariant.strip().startswith('{')
       else dict((p.split('=') + [''])[:2] for p in A.wariant.split(',') if p))
if A.wariant.strip(): open(os.path.join(A.out, 'wariant.txt'), 'w').write(A.wariant + '\n')
TEKSTURY = os.environ.get('TEKSTURY', '/tmp/seed-tekstury')
SERIE = WAR.get('seria', 'l,i').split(',') if 'seria' in WAR else ['l', 'i']
KROKI = [int(k) for k in WAR.get('krok', '0:1:2:3:4').split(':')]
EL = math.radians(float(WAR.get('el', 16)))
PX = int(WAR.get('px', 4))   # px na j.: 4, bo na 1280×720 przy DPR 2 gra rysuje 1,6 px CSS/j. × 2 = 3,2 px ekranu na j. (skala ≤ 1)

# ---------- paleta (Lab wzorów → hex): nasionko L* 91 / 75 (cień złoty), ziemia L* 20 / 47, zieleń L* 58–80 (a* −30, b* 65), iglasta L* 42–74 ----------
SKORUPA = '#f2e2bc'; SKORUPA_CIEN = '#d2a85a'; SKORUPA_WN = '#9a6e30'
ZIELEN_L = ('#1e4804', '#74a414', '#b8d82a')   # r2 (24.11): cień głębszy, światło nasycone (wzór: L p10 37–42, p90 C 73–81); dawniej ('#3c7210', '#78a41a', '#a8c02a')
#    # wzór l3: liść L* 66–84, a* −24…−28, b* 58–74 (żółta zieleń jabłkowa)    # liść: brzeg/cień, środek, światło (wzór: zieleń jabłkowa, połysk)
ZIELEN_I = ('#062202', '#4a8c18', '#e2ff5a')   # r2: igły od ciemnej nasady do jasnego końca (cel z PIL: L p10 26, p90 C 72)    # igły: ciemniejsza i chłodniejsza
LODYGA_L = ('#3e7612', '#94c832')
HAK = {'l': ('#5c7a14', '#d4dc44'), 'i': ('#22400a', '#c0d43e')}   # r2: haczyk (krok 1) żółtozielony z ciemnym spodem łuku (cel z PIL na r1: l1 L 82 / a* −17, i1 L 71 / a* −22); TINT kroku 1 = 1
LODYGA_I = ('#5e3814', '#8a5626', '#6f9e26')    # pęd iglasty: brąz u dołu → zieleń u góry
# 24.11 (karta etapy, pkt 4.4–4.6): mnożnik zieleni na krok w liniowym RGB, z median CIELAB rundy 1 w grze do celów karty
# (l1 69/−23/57, l2 70/−29/63, l3 68/−27/63, l4 60/−30/53; i1–i2 62/−27/51, i3 63/−28/51, i4 60/−28/49); nasiono b* 38 → ok. 31.
TINT_TAB = {('l', 1): (1.0, 1.0, 1.0), ('l', 2): (0.74, 0.79, 0.35), ('l', 3): (0.862, 0.842, 0.35), ('l', 4): (0.54, 0.66, 0.401),
            ('i', 1): (1.0, 1.0, 1.0), ('i', 2): (0.88, 1.07, 0.48), ('i', 3): (0.80, 1.03, 0.43), ('i', 4): (0.72, 0.945, 0.404)}   # r2: i2–i4 × (1,02…1,05; 1,12…1,15; 0,9) z PIL na podglądzie (B1 i K2)
TINT = [np.ones(3)]
NAS_TINT = np.ones(3) + (np.array([0.976, 1.002, 1.187]) - 1) * float(WAR.get('nas_b', 1.0))
# r2 (24.11, B2 r1: nasiono w grze L 91–93, a* −1…−3; wzór L 78–88, a* +2…+4): albedo × 0,74 (podgląd przy 0,79: L 88–89) i cieplej (R × 1,04, B × 0,99)
NAS_TINT = NAS_TINT * float(WAR.get('nas_v', 0.74)) * (np.ones(3) + (np.array([1.04, 1.0, 0.99]) - 1) * float(WAR.get('nas_cieply', 1.0)))
def mieszaj(h1, h2, t):   # r3: barwa hex między h1 (t = 0) a h2 (t = 1) w sRGB
    if t == 0: return h1   # bez zmiany: dokładnie r2
    a, b = np.array(ST.srgb(h1)[:3]), np.array(ST.srgb(h2)[:3]); c = np.clip(a + (b - a) * t, 0, 1) ** (1 / 2.2) * 255
    return '#%02x%02x%02x' % tuple(int(round(v)) for v in c)
def TS(h): return tuple(np.array(ST.srgb(h)[:3]) * TINT[0]) + (1.0,)
def SN(h): return tuple(np.minimum(1.0, np.array(ST.srgb(h)[:3]) * NAS_TINT)) + (1.0,)


def lin(h, j=0.0):
    return np.array(ST.srgb(h, j)[:3])


# ---------- zbiór siatek z barwą w atrybucie punktu „kol” ----------
class Zbior:
    def __init__(s): s.V = []; s.F = []; s.K = []; s.UV = []; s.n = 0

    def dodaj(s, V, F, kol, uv=None):
        V = np.asarray(V, float); s.V.append(V); s.F += [[i + s.n for i in f] for f in F]; s.n += len(V)
        k = np.asarray(kol, float); s.K.append(np.broadcast_to(k, (len(V), 3)) if k.ndim == 1 else k)
        s.UV.append(np.zeros((len(V), 2)) if uv is None else np.asarray(uv, float))

    def obiekt(s, nazwa, m, gladkie=True):
        if not s.V: return None
        V = np.concatenate(s.V); K = np.concatenate(s.K); UV = np.concatenate(s.UV)
        if nazwa in ('liscie', 'igly'): K = K * TINT[0]
        elif nazwa == 'lodyga': K = np.where((K[:, 1] > K[:, 0])[:, None], K * TINT[0], K)   # brąz pędu iglastego bez zmian
        me = bpy.data.meshes.new(nazwa); me.from_pydata(V.tolist(), [], s.F); me.update()
        at = me.attributes.new('kol', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.hstack([K, np.ones((len(K), 1))]).ravel())
        uv = me.uv_layers.new(name='UVMap'); lo = np.array([l.vertex_index for l in me.loops]); uv.data.foreach_set('uv', UV[lo].ravel())
        if gladkie: me.shade_smooth()
        o = bpy.data.objects.new(nazwa, me); bpy.context.scene.collection.objects.link(o); o.data.materials.append(m); return o


def rama(t):
    """Dwa wektory prostopadłe do t."""
    t = t / np.linalg.norm(t); a = np.array([0, 1.0, 0]) if abs(t[1]) < 0.9 else np.array([1.0, 0, 0])
    u = np.cross(t, a); u /= np.linalg.norm(u); v = np.cross(t, u); return u, v


def rurka(Z, pkt, rad, kol, n=10, czubek=True):
    """Rurka po łamanej (gładkie zakończenie): pkt (m, 3), rad (m,), kol (m, 3) albo (3,)."""
    pkt = np.asarray(pkt, float); m = len(pkt); kol = np.asarray(kol, float); kol = np.broadcast_to(kol, (m, 3)) if kol.ndim == 1 else kol
    V, F, K = [], [], []
    for i in range(m):
        t = pkt[min(i + 1, m - 1)] - pkt[max(i - 1, 0)]; u, v = rama(t)
        for k in range(n): a = k / n * math.tau; V.append(pkt[i] + rad[i] * (math.cos(a) * u + math.sin(a) * v)); K.append(kol[i])
    for i in range(m - 1):
        for k in range(n): a0 = i * n + k; a1 = i * n + (k + 1) % n; F.append((a0, a1, a1 + n, a0 + n))
    c = len(V); V.append(pkt[-1] + (pkt[-1] - pkt[-2]) / np.linalg.norm(pkt[-1] - pkt[-2]) * rad[-1] * 0.6); K.append(kol[-1])
    F += [((m - 1) * n + k, (m - 1) * n + (k + 1) % n, c) for k in range(n)]
    c0 = len(V); V.append(pkt[0]); K.append(kol[0]); F += [(k, c0, (k + 1) % n) for k in range(n)]
    Z.dodaj(V, F, np.array(K))


def krzywa(kontrolne, n=40):
    """Gładka krzywa Catmulla-Roma przez punkty kontrolne → n punktów."""
    P = np.asarray(kontrolne, float); P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in np.linspace(0, 1, max(2, n // (len(P) - 3)), endpoint=(i == len(P) - 3)):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    return np.array(out)


# ---------- nasionko ----------
SEED_C = np.array([float(WAR.get('sx', -0.6)), 0.0, float(WAR.get('sz', 9.8))])
SEED_R = np.array([8.5, 5.7, 5.5]) * float(WAR.get('sk_n', 1.29))   # r2: 1,29 (podgląd przy 1,26: i 17,9) (R1 r1 17,0–17,9 px CSS przy ≥ 18); wzór: skorupa to ok. 47% obrazka klatki 0 (kopczyk niski, nasionko duże)       # półosie: długość, głębokość, wysokość (wzór: 157 × 98 px przy S = 0,11 j./px)
SEED_ROT = math.radians(float(WAR.get('rot', 20)))   # prawy koniec wyżej (wzór: bruzda biegnie ukośnie od lewego dolnego końca do prawego górnego)
SZEW = math.radians(float(WAR.get('szew', 8)))   # płaszczyzna szwu prawie pozioma, uniesiona ku widzowi: bruzda biegnie przez środek przodu skorupy (wzór)


def nasionko(m_skor, otwarcie=0.0, rng=None):
    """Skorupa jak u pistacji: elipsoida (lekko jajowata) z bruzdą; otwarcie > 0: dwie połówki z grubością, górna obrócona na zawiasie przy lewym końcu (st.)."""
    nu, nv = 72, 40; V0 = []
    for i in range(nv + 1):
        th = math.pi * i / nv
        for k in range(nu):
            ph = k / nu * math.tau; x = math.cos(th); r = math.sin(th)
            V0.append((x, r * math.cos(ph), r * math.sin(ph)))
    V0 = np.array(V0); x = V0[:, 0]
    jaj = 1 + 0.10 * x - 0.06 * x ** 2   # prawy koniec pełniejszy, lewy węższy
    V = V0 * SEED_R * np.array([1, 1, 1])[None]; V[:, 1:] *= jaj[:, None]
    # bruzda: rowek wzdłuż płaszczyzny szwu (normalna obrócona wokół osi X o SZEW od pionu)
    ns = np.array([0, math.sin(SZEW), math.cos(SZEW)])
    d = V @ ns
    rd = np.linalg.norm(V[:, 1:], axis=1) + 1e-6
    glebia = float(WAR.get('bruzda', 1.0)) * (0.45 if otwarcie > 0 else 1.0) * np.exp(-(d / 0.5) ** 2) * (np.abs(x) < 0.97)
    V[:, 1:] *= (1 - glebia / rd)[:, None]
    # drobne podłużne żeberka (rysa skorupy)
    ph = np.arctan2(V0[:, 2], V0[:, 1]); V[:, 1:] *= (1 + 0.006 * np.sin(ph * 7))[:, None]
    F = []
    for i in range(nv):
        for k in range(nu): a0 = i * nu + k; a1 = i * nu + (k + 1) % nu; F.append((a0, a1, a1 + nu, a0 + nu))
    R = np.array([[math.cos(SEED_ROT), 0, -math.sin(SEED_ROT)], [0, 1, 0], [math.sin(SEED_ROT), 0, math.cos(SEED_ROT)]])
    gora = d > 0
    obiekty = []
    for nazwa, maska in (('skorupa_dol', ~gora), ('skorupa_gora', gora)) if otwarcie > 0 else (('skorupa', np.ones(len(V), bool)),):
        Fm = [f for f in F if all(maska[j] for j in f)]
        idx = np.unique(np.array(Fm).ravel()); mapa = -np.ones(len(V), int); mapa[idx] = np.arange(len(idx))
        Vm = V[idx].copy()
        if nazwa == 'skorupa_gora':   # zawias ukośny od lewego końca ku tyłowi: górna połówka uchyla się przodem i prawym końcem (szczelina widoczna z przodu, jak na wzorze)
            zaw = np.array([-SEED_R[0] * 0.88, -2.2, 1.2]); osz = np.array([0.8, 0.6, 0.0]); osz /= np.linalg.norm(osz)
            a = -otwarcie; c, s_ = math.cos(a), math.sin(a); K = np.array([[0, -osz[2], osz[1]], [osz[2], 0, -osz[0]], [-osz[1], osz[0], 0]])
            Rr = np.eye(3) + s_ * K + (1 - c) * K @ K; Vm = (Vm - zaw) @ Rr.T + zaw
        Vm = Vm @ R.T + SEED_C
        me = bpy.data.meshes.new(nazwa); me.from_pydata(Vm.tolist(), [], [[mapa[j] for j in f] for f in Fm]); me.update()
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.shade_smooth()   # normalne na zewnątrz (okluzja i grubość)
        o = bpy.data.objects.new(nazwa, me); bpy.context.scene.collection.objects.link(o); o.data.materials.append(m_skor)
        if otwarcie > 0:
            so = o.modifiers.new('grub', 'SOLIDIFY'); so.thickness = 0.45; so.offset = -1; so.use_rim = True
        obiekty.append(o)
    return obiekty


def na_nasionku(p):
    """Punkt w układzie nasionka (przed obrotem) → świat."""
    R = np.array([[math.cos(SEED_ROT), 0, -math.sin(SEED_ROT)], [0, 1, 0], [math.sin(SEED_ROT), 0, math.cos(SEED_ROT)]])
    return np.asarray(p, float) @ R.T + SEED_C


# ---------- liść, igła ----------
def lisc(Z, baza, kier, L, W, wiek=1.0, skret=0.0, wklesl=float(WAR.get('wkl', 0.34)), zgiecie=0.12, n_u=26, n_v=11):
    """Liść jajowaty z ostrym czubkiem: baza, kierunek osi (3), długość L, szerokość W (połowa: W/2). Normalna liścia: z kierunku i osi Y (do widza),
    skręt w radianach wokół osi liścia. Zagłębiony nerw, brzegi lekko w górę (wklęsłość), czubek opada (zgięcie). UV: u wzdłuż, v w poprzek (−1…1)."""
    L *= 0.6 + 0.4 * wiek; W *= 0.6 + 0.4 * wiek
    t = np.asarray(kier, float); t /= np.linalg.norm(t)
    bok = np.cross(t, np.array([0, -1.0, 0])); bok /= np.linalg.norm(bok); nor = np.cross(bok, t)
    c, s_ = math.cos(skret), math.sin(skret); bok, nor = bok * c + nor * s_, -bok * s_ + nor * c
    V, F, UV, K = [], [], [], []
    for i in range(n_u + 1):
        u = i / n_u; w = W / 2 * (math.sin(math.pi * u ** 0.8) ** 0.85) * (1 - 0.15 * u)
        for j in range(n_v + 1):
            v = -1 + 2 * j / n_v; x = v * w
            h = wklesl * W * 0.5 * v * v - 0.05 * W * math.exp(-(v / 0.12) ** 2) - zgiecie * L * u * u
            V.append(baza + t * u * L + bok * x + nor * h); UV.append((u, v))
            K.append(lin(ZIELEN_L[1]))
    for i in range(n_u):
        for j in range(n_v): a0 = i * (n_v + 1) + j; F.append((a0, a0 + 1, a0 + n_v + 2, a0 + n_v + 1))
    Z.dodaj(V, F, np.array(K), UV)


def igla(Z, baza, kier, L, r=0.8, wiek=1.0, ugiecie=0.08, kol=None):
    """Igła: sześciokątny stożek z zaokrąglonym czubkiem, lekko wygięta; barwa od nasady (ciemniej) do końca (jaśniej), jaśniejszy grzbiet (UV v)."""
    L *= 0.55 + 0.45 * wiek; t = np.asarray(kier, float); t /= np.linalg.norm(t); u_, v_ = rama(t)
    k0, k1 = (lin(ZIELEN_I[0]), lin(ZIELEN_I[2])) if kol is None else kol
    k0 = k0 * float(WAR.get('ig_d', 1.0))   # r3: ciemniejsza nasada igły (T3/K2 iglastych r2)
    n = 6; m = 7; V, F, UV, K = [], [], [], []
    for i in range(m):
        f = i / (m - 1); p = baza + t * L * f + v_ * ugiecie * L * f * f; rr = r * (1 - f ** 1.6 * 0.85)
        for k in range(n):
            a = k / n * math.tau; V.append(p + rr * (math.cos(a) * u_ + math.sin(a) * v_)); UV.append((f, math.cos(a)))
            K.append(k0 + (k1 - k0) * (0.04 + 0.96 * f ** float(WAR.get('igla_f', 0.9))) * (0.7 + 0.3 * math.cos(a)))
    for i in range(m - 1):
        for k in range(n): a0 = i * n + k; a1 = i * n + (k + 1) % n; F.append((a0, a1, a1 + n, a0 + n))
    c = len(V); V.append(baza + t * L * 1.03 + v_ * ugiecie * L); UV.append((1, 0)); K.append(k1); F += [((m - 1) * n + k, (m - 1) * n + (k + 1) % n, c) for k in range(n)]
    Z.dodaj(V, F, np.array(K), UV)


PEK_I = ('#24480e', '#4a8c18', '#d8f454')   # r4 (25.11): pęczek igieł: nasada L ok. 30, środek L 52, koniec żółtozielony L ok. 92 (albedo; render ciemniej)
PEK_SR = '#2f7a2a'; PEK_KZ = '#a8dc4c'   # r4 runda 2 (25.11): cel mieszania środka (zieleń mniej żółta, wzór a* -27) i końca (żółtozielony bez limonki); przy pek_h = pek_kz = 0 bez zmian
KAM = np.array([0.0, -math.cos(EL), math.sin(EL)])   # kierunek ku kamerze (kamera patrzy wzdłuż (0, cos EL, −sin EL))
PEK = WAR.get('pek', '1') != '0'   # r4: igły iglastych 2–4 jako karty pęczków (pek=0: stożki r3)


def pek(Zi, baza, kier, L, n=None, rozw=None, rng=None):
    """r4 (25.11, zmiana metody po PLATEAU r3 na K2/T3): pęczek igieł jako płaska karta zwrócona do kamery: wachlarz n płaskich igieł
    (wstążki szerokości pek_w z grzbietem ku kamerze), środkowe najdłuższe; barwa wzdłuż igły: ciemna nasada → zielony środek → jasny żółtozielony koniec."""
    rng = rng or np.random.default_rng(3)
    n = int(round(float(WAR.get('pek_n', 9)))) if n is None else n
    rozw = math.radians(float(WAR.get('pek_rozw', 56))) if rozw is None else rozw
    w = float(WAR.get('pek_w', 1.15)); fk = float(WAR.get('pek_f', 0.45)); L = L * float(WAR.get('pek_l', 1.0))
    k0 = lin(PEK_I[0]) * float(WAR.get('pek_d', 1.0)); k1 = lin(mieszaj(PEK_I[1], PEK_SR, float(WAR.get('pek_h', 0.0)))) * float(WAR.get('pek_s', 1.0))
    k2 = lin(mieszaj(mieszaj(PEK_I[1], PEK_I[2], float(WAR.get('pek_k', 1.0))), PEK_KZ, float(WAR.get('pek_kz', 0.0)))); jb = float(WAR.get('pek_j', 0.86))   # r4 runda 2: pek_s jasność środka, pek_h środek ku chłodniejszej zieleni, pek_kz koniec mniej limonkowy, pek_j jasność brzegu igły (rozpiętość L, T3)
    t = np.asarray(kier, float); t /= np.linalg.norm(t); s = np.cross(t, KAM)
    s = s / np.linalg.norm(s) if np.linalg.norm(s) > 1e-3 else rama(t)[0]
    m = 6; V, F, UV, K = [], [], [], []
    for j in range(n):
        q = (j / (n - 1) - 0.5) * 2 if n > 1 else 0.0; a = q * rozw / 2 + rng.normal(0, 0.05)
        d = t * math.cos(a) + s * math.sin(a) + KAM * rng.normal(0, 0.1); d /= np.linalg.norm(d)
        sj = np.cross(d, KAM); sj = sj / np.linalg.norm(sj) if np.linalg.norm(sj) > 1e-3 else s
        nj = np.cross(sj, d); nj = nj if nj @ KAM > 0 else -nj
        Lj = L * (1 - 0.3 * q * q) * rng.uniform(0.9, 1.06); p0 = baza + nj * 0.04 * j; v0 = len(V)
        for i in range(m + 1):
            f = i / m; p = p0 + d * Lj * f - np.array([0, 0, 1.0]) * 0.06 * Lj * f * f * abs(math.sin(a)); hw = w / 2 * (1 - 0.7 * f ** 1.5) * (0.5 + 0.5 * min(1, f * 6))
            kf = k0 + (k1 - k0) * (f / fk) if f < fk else k1 + (k2 - k1) * ((f - fk) / (1 - fk))
            for x, h, jas in ((-1, 0, jb), (0, 0.4, 1.1), (1, 0, jb)):
                V.append(p + sj * hw * x + nj * hw * h); UV.append((f, x)); K.append(kf * jas)
        for i in range(m):
            for c in range(2): a0 = v0 + i * 3 + c; F.append((a0, a0 + 1, a0 + 4, a0 + 3))
        V.append(p0 + d * Lj * 1.04); UV.append((1, 0)); K.append(k2); c = len(V) - 1; e = v0 + m * 3; F += [(e, e + 1, c), (e + 1, e + 2, c)]
    Zi.dodaj(V, F, np.array(K), UV)


def galazka_igiel(Zi, Zl, pkt, kier_igiel_y=0.0, gest=1.35, dl=(5.6, 3.0), kat=42, r_lod=0.42, wiek=1.0, rng=None, kol_lod=None):
    """Gałązka: łodyżka po łamanej pkt, igły po obu stronach (i lekko do widza i od widza) pod kątem `kat` do przodu, krótsze ku czubkowi."""
    pkt = np.asarray(pkt, float); dlug = np.cumsum([0] + [np.linalg.norm(b - a) for a, b in zip(pkt[:-1], pkt[1:])]); Lc = dlug[-1]
    rurka(Zl, pkt, np.linspace(r_lod, r_lod * 0.5, len(pkt)), kol_lod if kol_lod is not None else lin(LODYGA_I[2]), n=8)
    n = int(Lc * gest); rng = rng or np.random.default_rng(1)
    for i in range(n):
        s = (i + 0.5) / n * Lc; j = min(np.searchsorted(dlug, s), len(pkt) - 1); j = max(j, 1)
        f = (s - dlug[j - 1]) / max(dlug[j] - dlug[j - 1], 1e-6); p = pkt[j - 1] + (pkt[j] - pkt[j - 1]) * f
        t = pkt[j] - pkt[j - 1]; t /= np.linalg.norm(t); b = np.cross(t, np.array([0, -1.0, 0])); b /= np.linalg.norm(b)
        L = dl[0] + (dl[1] - dl[0]) * (s / Lc)
        for strona in (-1, 1):
            for gl in (-0.18, 0.12):   # igły prawie w płaszczyźnie gałązki (wzór: wachlarz igieł widać z boku), lekko do przodu i do tyłu
                a = math.radians(kat + rng.normal(0, 6)); d = t * math.cos(a) + strona * b * math.sin(a) + np.array([0, gl + kier_igiel_y, 0]) * math.sin(a)
                igla(Zi, p, d, L * rng.uniform(0.85, 1.1), wiek=wiek)
    igla(Zi, pkt[-1] - (pkt[-1] - pkt[-2]) * 0.2, pkt[-1] - pkt[-2], dl[1] * 1.1, wiek=wiek)   # igła na czubku


# ---------- materiały ----------
def wezly(m):
    m.use_nodes = True; nt = m.node_tree; return nt, nt.nodes['Principled BSDF'], nt.links


def mat_atr(nazwa, rough=0.5, sss=0.0, przeswit=0.0, ao=(1.2, 0.35), bump=0.0, bump_skala=40.0, spec=0.5):
    m = bpy.data.materials.new(nazwa); nt, b, L = wezly(m)
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_type = 'GEOMETRY'; at.attribute_name = 'kol'; src = at.outputs['Color']
    if ao:
        aon = nt.nodes.new('ShaderNodeAmbientOcclusion'); aon.inputs['Distance'].default_value = ao[0]; aon.samples = 4
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = ao[1]; L.new(aon.outputs['AO'], mr.inputs['Value'])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
        L.new(src, mx.inputs[6]); L.new(mr.outputs['Result'], mx.inputs[7]); src = mx.outputs[2]
    L.new(src, b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = spec
    if sss: b.inputs['Subsurface Weight'].default_value = sss; L.new(src, b.inputs['Base Color'])
    if bump:
        t = nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = bump_skala; bn = nt.nodes.new('ShaderNodeBump'); bn.inputs['Strength'].default_value = bump
        L.new(t.outputs['Fac'], bn.inputs['Height']); L.new(bn.outputs['Normal'], b.inputs['Normal'])
    if przeswit:
        out = nt.nodes['Material Output']; tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); L.new(src, tr.inputs['Color']); ms = nt.nodes.new('ShaderNodeMixShader'); ms.inputs['Fac'].default_value = przeswit
        L.new(b.outputs['BSDF'], ms.inputs[1]); L.new(tr.outputs['BSDF'], ms.inputs[2]); L.new(ms.outputs['Shader'], out.inputs['Surface'])
    return m


def mat_lisc():
    """Liść: zieleń z UV (jaśniej przy nerwie i ku światłu, ciemniej przy brzegu), nerw główny i boczne jaśniejsze i wgłębione, połysk (wzór: liść „lakierowany”)."""
    m = bpy.data.materials.new('lisc'); nt, b, L = wezly(m)
    uv = nt.nodes.new('ShaderNodeUVMap'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); L.new(uv.outputs['UV'], sp.inputs[0])
    u, v = sp.outputs['X'], sp.outputs['Y']
    def M(op, a, bb=None, cl=False):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = cl
        for i, x in enumerate((a, bb)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: L.new(x, n.inputs[i])
        return n.outputs[0]
    av = M('ABSOLUTE', v)
    nerw = M('SUBTRACT', 1.0, M('MULTIPLY', av, 14.0), True)                              # nerw główny
    boczne = M('SUBTRACT', M('MULTIPLY', u, 9.0), M('MULTIPLY', av, 3.2))                  # nerwy boczne: skośne linie
    boczne = M('SUBTRACT', 1.0, M('MULTIPLY', M('ABSOLUTE', M('SUBTRACT', M('FRACT', boczne), 0.5)), 9.0), True)
    boczne = M('MULTIPLY', boczne, M('SUBTRACT', 1.0, M('MULTIPLY', av, 1.15), True))
    jasn = M('SUBTRACT', 1.0, M('POWER', av, 1.6))                                          # środek jaśniejszy, brzeg ciemniejszy
    rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = TS(ZIELEN_L[0]); rp.color_ramp.elements[1].color = TS(ZIELEN_L[2])
    e = rp.color_ramp.elements.new(0.6); e.color = TS(ZIELEN_L[1])
    L.new(jasn, rp.inputs['Fac'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MIX'; L.new(M('MULTIPLY', nerw, 0.4), mx.inputs['Factor'])
    L.new(rp.outputs['Color'], mx.inputs[6]); mx.inputs[7].default_value = TS('#d8ec8a')
    mn = nt.nodes.new('ShaderNodeMix'); mn.data_type = 'RGBA'; mn.blend_type = 'MIX'; L.new(M('MULTIPLY', M('SUBTRACT', boczne, nerw, True), float(WAR.get('nerw_ciemny', 0.55))), mn.inputs['Factor'])   # r2: nerwy boczne ciemne (wzór: ciemne żyłki)
    L.new(mx.outputs[2], mn.inputs[6]); mn.inputs[7].default_value = TS('#1c4404'); mx = mn
    brz = nt.nodes.new('ShaderNodeMapRange'); brz.inputs['From Min'].default_value = 0.8; brz.inputs['From Max'].default_value = 0.97; L.new(av, brz.inputs['Value'])
    mb = nt.nodes.new('ShaderNodeMix'); mb.data_type = 'RGBA'; mb.blend_type = 'MIX'; L.new(M('MULTIPLY', brz.outputs['Result'], float(WAR.get('brzeg_l', 0.55))), mb.inputs['Factor'])
    L.new(mx.outputs[2], mb.inputs[6]); mb.inputs[7].default_value = TS('#1e4404')   # ciemny brzeg liścia (wzór: obrys)
    aol = nt.nodes.new('ShaderNodeAmbientOcclusion'); aol.inputs['Distance'].default_value = float(WAR.get('ao_lisc_d', 2.5)); aol.samples = 8   # r2: cień pod liściem i przy łodydze (wzór)
    mra = nt.nodes.new('ShaderNodeMapRange'); mra.inputs['To Min'].default_value = float(WAR.get('ao_lisc', 0.35)); L.new(aol.outputs['AO'], mra.inputs['Value'])
    ma = nt.nodes.new('ShaderNodeMix'); ma.data_type = 'RGBA'; ma.blend_type = 'MULTIPLY'; ma.inputs['Factor'].default_value = 1.0; L.new(mb.outputs[2], ma.inputs[6]); L.new(mra.outputs['Result'], ma.inputs[7]); mb = ma
    mx = mb   # przeświecanie (niżej) z tą samą barwą, z brzegiem
    L.new(mb.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.32; b.inputs['Specular IOR Level'].default_value = 0.6
    bn = nt.nodes.new('ShaderNodeBump'); bn.inputs['Strength'].default_value = 0.35; bn.inputs['Distance'].default_value = 0.15
    L.new(M('MULTIPLY', M('MAXIMUM', nerw, boczne), -1.0), bn.inputs['Height']); L.new(bn.outputs['Normal'], b.inputs['Normal'])
    out = nt.nodes['Material Output']; tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); L.new(mx.outputs[2], tr.inputs['Color'])
    ms = nt.nodes.new('ShaderNodeMixShader'); ms.inputs['Fac'].default_value = 0.12; L.new(b.outputs['BSDF'], ms.inputs[1]); L.new(tr.outputs['BSDF'], ms.inputs[2]); L.new(ms.outputs['Shader'], out.inputs['Surface'])
    return m


def mat_skorupa():
    """Skorupa: kremowa, jaśniejsza na wierzchu, złotawy cień w zagłębieniach (okluzja), drobne podłużne rysy (fala wzdłuż osi), lekki połysk."""
    m = bpy.data.materials.new('skorupa'); nt, b, L = wezly(m)
    tc = nt.nodes.new('ShaderNodeTexCoord'); w = nt.nodes.new('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = 'Y'
    w.inputs['Scale'].default_value = 0.55; w.inputs['Distortion'].default_value = 2.0; w.inputs['Detail'].default_value = 2; L.new(tc.outputs['Object'], w.inputs['Vector'])
    aon = nt.nodes.new('ShaderNodeAmbientOcclusion'); aon.inputs['Distance'].default_value = 1.4; aon.samples = 4
    gn = nt.nodes.new('ShaderNodeNewGeometry'); sn = nt.nodes.new('ShaderNodeSeparateXYZ'); L.new(gn.outputs['Normal'], sn.inputs[0])
    fz = nt.nodes.new('ShaderNodeMapRange'); fz.inputs['From Min'].default_value = float(WAR.get('fz0', -0.3)); fz.inputs['From Max'].default_value = 1.0; L.new(sn.outputs['Z'], fz.inputs['Value'])
    fm = nt.nodes.new('ShaderNodeMath'); fm.operation = 'MULTIPLY'; L.new(fz.outputs['Result'], fm.inputs[0]); L.new(aon.outputs['AO'], fm.inputs[1])   # wierzch jasny, boki i spód złote (wzór: L* 91 → 75, b* 24 → 46)
    rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = SN(mieszaj(SKORUPA_WN, SKORUPA_CIEN, float(WAR.get('wn_v', 0.0))));   # r3 (25.11): wn_v jaśniejszy spód (T1/E1 r2: spód L 47 < 58 liczył się jako ziemia; wzór: spód złoty L ok. 75)
    rp.color_ramp.elements[1].color = SN(SKORUPA)
    e = rp.color_ramp.elements.new(0.4); e.color = SN(SKORUPA_CIEN); L.new(fm.outputs[0], rp.inputs['Fac'])
    g = nt.nodes.new('ShaderNodeNewGeometry'); mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MIX'
    mx.inputs['Factor'].default_value = 0.0; L.new(g.outputs['Backfacing'], mx.inputs['Factor']); L.new(rp.outputs['Color'], mx.inputs[6]); mx.inputs[7].default_value = SN(SKORUPA_WN)
    L.new(mx.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.42; b.inputs['Subsurface Weight'].default_value = 0.08
    bn = nt.nodes.new('ShaderNodeBump'); bn.inputs['Strength'].default_value = 0.05; L.new(w.outputs['Fac'], bn.inputs['Height']); L.new(bn.outputs['Normal'], b.inputs['Normal'])
    return m


def mat_lodyga(serie):
    """Łodyga: barwa z wysokości (obiekt): liściasta jasnozielona; iglasta brązowa u dołu → zielona u góry; połysk, okluzja w nasadzie."""
    m = bpy.data.materials.new('lodyga_' + serie); nt, b, L = wezly(m)
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_type = 'GEOMETRY'; at.attribute_name = 'kol'
    aon = nt.nodes.new('ShaderNodeAmbientOcclusion'); aon.inputs['Distance'].default_value = 2.0; aon.samples = 8
    gn = nt.nodes.new('ShaderNodeNewGeometry'); sn = nt.nodes.new('ShaderNodeSeparateXYZ'); L.new(gn.outputs['Normal'], sn.inputs[0])
    fz = nt.nodes.new('ShaderNodeMapRange'); fz.inputs['From Min'].default_value = -0.6; fz.inputs['From Max'].default_value = 0.8; fz.inputs['To Min'].default_value = float(WAR.get('lod_spod', 0.4 if serie == 'l' else 0.2)); L.new(sn.outputs['Z'], fz.inputs['Value'])   # r2: spód łodygi i łuku ciemny
    fm = nt.nodes.new('ShaderNodeMath'); fm.operation = 'MULTIPLY'; L.new(fz.outputs['Result'], fm.inputs[0]); L.new(aon.outputs['AO'], fm.inputs[1])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0; L.new(at.outputs['Color'], mx.inputs[6]); L.new(fm.outputs[0], mx.inputs[7])
    L.new(mx.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.38; b.inputs['Subsurface Weight'].default_value = 0.1
    return m


# ---------- rośliny kroków ----------
def kolory_lodygi(pkt, serie):
    z = np.asarray(pkt)[:, 2]; f = np.clip((z - z.min()) / max(np.ptp(z), 1e-6), 0, 1)[:, None]
    if serie == 'l': return lin(LODYGA_L[0]) * (1 - f) + lin(LODYGA_L[1]) * f
    a, b_, c = lin(LODYGA_I[0]), lin(LODYGA_I[1]), lin(LODYGA_I[2])
    return np.where(f < 0.6, a * (1 - f / 0.6) + b_ * (f / 0.6), b_ * (1 - (f - 0.6) / 0.4) + c * ((f - 0.6) / 0.4))


def ramka_kamery(kier):
    """Ramka wszystkich widocznych obiektów w osiach kamery (prawo, góra) → środek, szerokość, wysokość."""
    f = np.asarray(kier, float); f /= np.linalg.norm(f); prawo = np.cross(f, np.array([0, 0, 1.0])); prawo /= np.linalg.norm(prawo); gora = np.cross(prawo, f)
    pts = []
    dg = bpy.context.evaluated_depsgraph_get()
    for o in bpy.context.scene.objects:
        if o.type != 'MESH' or o.hide_render or o.is_shadow_catcher: continue
        e = o.evaluated_get(dg); me = e.to_mesh(); V = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', V); e.to_mesh_clear()
        V = V.reshape(-1, 3); M = np.array(o.matrix_world); V = V @ M[:3, :3].T + M[:3, 3]; pts.append(V)
    P = np.concatenate(pts); x, y = P @ prawo, P @ gora
    c = (x.min() + x.max()) / 2 * prawo + (y.min() + y.max()) / 2 * gora; d = P @ f; c = c + f * ((d.min() + d.max()) / 2)
    return c, np.ptp(x), np.ptp(y)


ZG = [0.0]   # wysokość płaskiej ziemi grządki (z świata): nasiono wpuszczone na 1/3 wysokości (karta pkt 4.2)


def V(X, Z, Y=-1.2):
    """Punkt w układzie wzoru (24.11): X od środka nasiona w poziomie, Z od widocznego dołu nasiona (ziemia), w j. Blendera (px wzoru × 0,103)."""
    return np.array([SEED_C[0] + X, Y, ZG[0] + Z])


def szczotka(Zi, Zt, a, b, dl, rng, r_lod=0.55, n_okol=5, n_ig=7, kat=52, od=0.3, kol_lod=None, czub=9):
    """Gałązka sosny jak na wzorze i3–i4 (24.11, zamiast płaskiego wachlarza, który czytał się jak palma): drewniany pęd a → b,
    okółki igieł dookoła pędu (w 3D, także do widza i od widza) od ułamka `od` długości do końca, igły dłuższe ku końcowi, pęczek na czubku."""
    a = np.asarray(a, float); b = np.asarray(b, float); t = b - a; Lg = np.linalg.norm(t); t /= Lg; u_, v_ = rama(t)
    pts = [a + (b - a) * f + np.array([0, 0, 1.0]) * 0.05 * Lg * f * (1 - f) for f in np.linspace(0, 1, 8)]
    rurka(Zt, pts, np.linspace(r_lod, r_lod * 0.55, len(pts)), kol_lod if kol_lod is not None else lin(LODYGA_I[1]), n=8)
    if PEK:   # r4: okółek = pęczki-karty: w lewo i w prawo w płaszczyźnie ekranu i jeden ku kamerze (gęstsze okółki: pek_o)
        sc = np.cross(t, KAM); sc /= np.linalg.norm(sc); n_o = max(2, int(round(n_okol * float(WAR.get('pek_o', 1.4)))))
        for i in range(n_o):
            f = od + (1 - od) * i / max(1, n_o - 1) * 0.92; p = a + (b - a) * f
            for bok in ((sc, 1.0), (-sc, 1.0), (KAM, float(WAR.get('pek_3', 1)))):
                if bok[1] < 0.5: continue
                k = math.radians(kat + rng.normal(0, 6)); d = t * math.cos(k) + bok[0] * math.sin(k)
                pek(Zi, p, d, dl * (0.75 + 0.35 * f) * rng.uniform(0.9, 1.06), rng=rng)
        pek(Zi, b - t * 0.4, t, dl * 1.05, n=max(5, int(round(czub * 0.8))), rozw=math.radians(44), rng=rng)   # pęczek na czubku
        return
    for i in range(n_okol):
        f = od + (1 - od) * i / max(1, n_okol - 1) * 0.92; p = a + (b - a) * f; fi0 = rng.uniform(0, math.tau)
        for j in range(n_ig):
            fi = fi0 + math.tau * j / n_ig + rng.normal(0, 0.15); k = math.radians(kat + rng.normal(0, 6))
            d = t * math.cos(k) + (u_ * math.cos(fi) + v_ * math.sin(fi)) * math.sin(k)
            igla(Zi, p, d, dl * (0.75 + 0.35 * f) * rng.uniform(0.88, 1.08), r=0.5, ugiecie=0.05)
    for j in range(czub):   # pęczek na czubku: stożek wokół osi pędu
        fi = math.tau * j / czub + rng.normal(0, 0.2); k = math.radians(8 + 26 * (j % 3) / 2 + rng.normal(0, 4))
        d = t * math.cos(k) + (u_ * math.cos(fi) + v_ * math.sin(fi)) * math.sin(k)
        igla(Zi, b - t * 0.4, d, dl * 1.05 * rng.uniform(0.9, 1.05), r=0.5, ugiecie=0.04)


def roslina(serie, krok, m_lisc, m_igla, m_lod):
    """Roślina kroku w układzie wzoru (V: X od środka nasiona, Z od ziemi); punkty z masek wzoru v2 (liściaste) i iglastego (24.11),
    wysokość dopasowuje potem `dopasuj_wysokosc` do karty. Zwraca obiekty i punkt nasady (oś skalowania)."""
    rng = np.random.default_rng(11 + krok)
    Zl, Zi, Zt = Zbior(), Zbior(), Zbior()
    baza = V(2.2, 6.0)
    if krok == 1:   # haczyk (wzór: gruby zielony „?” nad prawą połową nasiona, czubek w dół)
        pk = [V(2.2, 4.5), V(3.2, 10.0), V(5.0, 14.8), V(8.0, 17.6), V(11.2, 16.6), V(13.0, 13.6), V(13.1, 10.0)]
        P = krzywa(pk, 44); r = np.full(len(P), float(WAR.get('hak_r', 1.75))); r[-7:] *= np.linspace(1, 0.82, 7)
        z_ = P[:, 2]; f_ = np.clip((z_ - z_.min()) / max(np.ptp(z_), 1e-6), 0, 1)[:, None]; h0 = lin(mieszaj(HAK[serie][0], HAK[serie][1], float(WAR.get('hak_%sc' % serie, 0.0))))   # r3: hak_lc / hak_ic jaśniejszy spód haczyka (K2 r2)
        rurka(Zt, P, r, h0 * (1 - f_) + lin(HAK[serie][1]) * f_, n=14)
    elif serie == 'l':
        def lisc_z(w, tip, W_, sk, og=0.0, wiek=1.0):   # liść od nasady w do czubka tip (z ogonkiem og)
            d = tip - w; Lc = np.linalg.norm(d); d = d / Lc
            if og > 0: rurka(Zt, krzywa([w, w + d * og + np.array([0, 0, og * 0.2])], 6), np.linspace(0.7, 0.5, 6), lin(LODYGA_L[1]), n=8)
            lisc(Zl, w + d * og * 0.9, d, (Lc - og) / (0.6 + 0.4 * wiek), W_ * float(WAR.get('szer_l', 1.3)) / (0.6 + 0.4 * wiek), wiek=wiek, skret=sk * 0.3, zgiecie=0.12)
        if krok == 2:   # wzór v2 l2: wysoka łodyga w S (w lewo, potem w prawo) i jeden duży, ostry liść w górę w prawo
            pk = [V(2.2, 4.5), V(2.8, 10.0), V(1.0, 17.0), V(0.2, 23.0), V(1.6, 28.0)]
            P = krzywa(pk, 40); rurka(Zt, P, np.linspace(1.05, 0.72, len(P)), kolory_lodygi(P, 'l'), n=12)
            lisc_z(P[-1], V(13.2, 38.6), 6.8, 0.35)
        elif krok == 3:   # wzór v2 l3: łodyga prosto, na górze trzy liście (w lewo, w prawo, w górę)
            w = V(4.4, 26.5); pk = [V(2.2, 4.5), V(3.4, 12.0), V(4.0, 20.0), w]   # r2 (S4t 0,51): łodyga i liście o 2 j. w prawo, boczne liście wyżej (sylwetka wzoru na zrzucie)
            P = krzywa(pk, 36); rurka(Zt, P, np.linspace(1.2, 0.85, len(P)), kolory_lodygi(P, 'l'), n=12)
            lisc_z(w, V(-11.0, 32.4), 6.6, 0.55, og=2.0); lisc_z(w, V(26.4, 30.6), 7.0, -0.5, og=2.0); lisc_z(w + np.array([0, 0, 0.5]), V(9.6, 45.6), 6.4, 0.2)
        else:   # wzór v2 l4: dolna para (w lewo w dół, w prawo), górna para (w lewo w górę, w prawo), szczytowy w prawo w górę
            pk = [V(2.2, 4.5), V(4.6, 14.0), V(6.6, 25.0), V(7.6, 34.0), V(8.4, 40.0)]   # r2 (S4t 0,52): o 2 j. w prawo, liście wyżej i szersze
            P = krzywa(pk, 44); rurka(Zt, P, np.linspace(1.4, 0.8, len(P)), kolory_lodygi(P, 'l'), n=12)
            lisc_z(V(6.6, 25.0), V(-12.4, 26.0), 8.4, 0.5, og=2.6); lisc_z(V(6.7, 25.0), V(28.0, 24.0), 8.2, -0.45, og=2.6)
            lisc_z(V(7.6, 34.0), V(-10.5, 43.5), 7.8, 0.5, og=2.2); lisc_z(V(7.7, 34.0), V(32.4, 39.0), 8.2, -0.45, og=2.2)
            lisc_z(V(8.4, 40.0), V(20.0, 56.6), 7.6, 0.2)
    else:
        if krok == 2:   # wzór i2: łodyżka i wąski pędzelek igieł w górę (igły dookoła osi, nie wachlarz w płaszczyźnie)
            pk = [V(2.2, 4.5), V(2.8, 12.0), V(4.0, 22.0)]
            P = krzywa(pk, 20); rurka(Zt, P, np.linspace(1.0, 0.85, len(P)), lin(LODYGA_I[2]), n=12)
            w = P[-1]; os_ = np.array([math.sin(math.radians(8)), 0, math.cos(math.radians(8))]); u_, v_ = rama(os_)
            for j in (range(0) if PEK else range(22)):
                fi = math.tau * j / 7.3 + rng.normal(0, 0.2); k = math.radians(4 + 26 * (j % 4) / 3 + rng.normal(0, 3))
                d = os_ * math.cos(k) + (u_ * math.cos(fi) + v_ * math.sin(fi)) * math.sin(k)
                igla(Zi, w - os_ * 1.0, d, rng.uniform(14.5, 18.5) * (1 - 0.25 * math.sin(k)), r=0.7, ugiecie=0.05)
            if PEK:   # r4: pędzelek z pęczków-kart: trzy wachlarze w płaszczyźnie ekranu (−18°, 0°, +18°) i jeden ku kamerze
                sc = np.cross(os_, KAM); sc /= np.linalg.norm(sc)
                for kk, bok in ((-18, sc), (0, sc), (18, sc), (14, KAM)):
                    d = os_ * math.cos(math.radians(kk)) + bok * math.sin(math.radians(kk))
                    pek(Zi, w - os_ * 1.0, d, rng.uniform(15.5, 18.0) * (1 - 0.15 * abs(kk) / 18), rozw=math.radians(float(WAR.get('pek_rozw2', 34))), rng=rng)
        else:   # wzór i3–i4: drewniany pęd i gałązki z okółkami igieł (szczotki)
            kb = (lin(LODYGA_I[0]), lin(LODYGA_I[1]))
            if krok == 3:
                wierz = V(3.0, 26.0); gal = [(V(3.0, 26.0), V(-8.6, 32.0)), (V(3.0, 26.0), V(17.0, 32.4)), (V(3.0, 26.4), V(5.4, 39.4))]; dl = 7.6
            else:
                wierz = V(7.6, 49.0); gal = [(V(4.6, 24.0), V(-12.4, 27.6)), (V(4.8, 24.0), V(23.4, 26.6)), (V(6.4, 37.0), V(-9.6, 44.4)), (V(6.6, 37.0), V(21.0, 43.0)), (V(7.6, 49.0), V(9.8, 53.6))]; dl = 8.0
            pk = [V(2.2, 4.5), V(2.8, 12.0), (V(2.2, 4.5) + wierz) / 2 + np.array([0.8, 0, 0]), wierz]
            P = krzywa(pk, 40); z = P[:, 2]; f = ((z - z.min()) / max(np.ptp(z), 1e-6))[:, None]
            rurka(Zt, P, np.linspace(1.7 if krok == 3 else 2.3, 0.8, len(P)), kb[0] * (1 - f) + kb[1] * f, n=12)
            for a, b in gal: szczotka(Zi, Zt, a, b, dl, rng, kol_lod=lin(LODYGA_I[1]))
    return [o for o in (Zt.obiekt('lodyga', m_lod), Zl.obiekt('liscie', m_lisc), Zi.obiekt('igly', m_igla)) if o], baza


def wierzcholki(obiekty):
    dg = bpy.context.evaluated_depsgraph_get(); pts = []
    for o in obiekty:
        e = o.evaluated_get(dg); me = e.to_mesh(); X = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', X); e.to_mesh_clear()
        M = np.array(o.matrix_world); pts.append(X.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
    return np.concatenate(pts)


def zakop(obiekty, zg):
    """Nasiono wpuszczone w płaską ziemię: część pod z = zg wycięta (to samo, co ziemia Holdout: tam widać grządkę gry)."""
    for o in obiekty:
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, zg), plane_no=(0, 0, 1), clear_inner=True)
        bm.to_mesh(o.data); bm.free(); o.data.update()


H_CEL = {'l': [0, 21.9, 45.6, 53.1, 65.8], 'i': [0, 24.8, 46.4, 52.5, 68.7]}   # j. gry od dołu nasiona do czubka (karta pkt 4.4–4.5)


def osie(kier):
    f = np.asarray(kier, float); f /= np.linalg.norm(f); prawo = np.cross(f, np.array([0, 0, 1.0])); prawo /= np.linalg.norm(prawo); return prawo, np.cross(prawo, f)


def dopasuj_wysokosc(roslina_ob, baza, nasiono, serie, krok, gora):
    """Skala rośliny wokół nasady tak, żeby wysokość na ekranie (oś „góra” kamery) od widocznego dołu nasiona do czubka = karta / 1,15 (1 j. Blendera = 1,15 j. gry)."""
    bpy.context.view_layer.update(); Hb = H_CEL[serie][krok] / 1.15 * float(WAR.get('hk', 1.0))
    dol = (wierzcholki(nasiono) @ gora).min(); top = (wierzcholki(roslina_ob) @ gora).max(); pg = baza @ gora
    k = float(np.clip((Hb - (pg - dol)) / max(top - pg, 1e-6), 0.6, 1.8))
    for o in roslina_ob: o.scale = (k, k, k); o.location = tuple(baza * (1 - k))
    bpy.context.view_layer.update(); print('WYSOKOSC', serie, krok, 'skala', round(k, 3))


def cien_kontaktowy(png, ax, ay_dol, pol_szer, wys_el, alfa=0.4):
    """Miękki cień kontaktowy pod nasionem (alfa ≤ 0,45, karta pkt 4.2), dorysowany pod sprite: elipsa z gaussowskim spadkiem, barwa ciemnej ziemi."""
    im = bpy.data.images.load(png); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)[::-1].copy()
    Y, X = np.mgrid[0:h, 0:w]; cy = ay_dol - 0.45 * wys_el; hh = 0.65 * wys_el + 2.0
    sh = alfa * np.exp(-1.6 * (((X + 0.5 - ax) / max(pol_szer, 1)) ** 2 + ((Y + 0.5 - cy) / max(hh, 1)) ** 2))
    As = a[..., 3]; Ao = As + sh * (1 - As); kol = np.array([0.10, 0.07, 0.04], np.float32)
    a[..., :3] = np.where(Ao[..., None] > 1e-6, (a[..., :3] * As[..., None] + kol * (sh * (1 - As))[..., None]) / np.maximum(Ao, 1e-6)[..., None], 0)
    a[..., 3] = Ao; im.pixels.foreach_set(a[::-1].ravel()); im.filepath_raw = png; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)


def klatka(serie, krok):
    TINT[0] = np.ones(3) + (np.array(TINT_TAB.get((serie, krok), (1.0, 1.0, 1.0))) - 1) * float(WAR.get('tint', 1.0))
    if krok >= 2: TINT[0] = TINT[0] * float(WAR.get('t_%s%d' % (serie, krok), WAR.get('t_' + serie, 1.0))) * np.array([1, 1, float(WAR.get('t_%s%db' % (serie, krok), 1.0))])   # r3: jasność (t_l2, t_l4, t_i…) i kanał B (t_l2b: b* liścia l2, B1 r2)
    ST.scena(A); s = bpy.context.scene; s.cycles.max_bounces = 4
    m_skor = mat_skorupa(); m_lisc = mat_lisc(); m_igla = mat_atr('igla', rough=0.28, ao=(float(WAR.get('ao_igla_d', 2.0)), float(WAR.get('ao_igla', 0.18))), przeswit=0.1, spec=0.7); m_lod = mat_lodyga(serie)
    nas = nasionko(m_skor, otwarcie=[0, 0.08, 0.14, 0.17, 0.18][krok]); bpy.context.view_layer.update()
    Vs = wierzcholki(nas); zmin, zmax = Vs[:, 2].min(), Vs[:, 2].max(); ZG[0] = zg = zmin + (zmax - zmin) * float(WAR.get('zakop', 1 / 3))
    zakop(nas, zg); bpy.context.view_layer.update()
    kier = (0, math.cos(EL), -math.sin(EL)); prawo, gora = osie(kier)
    if krok > 0:
        ob, baza = roslina(serie, krok, m_lisc, m_igla, m_lod); dopasuj_wysokosc(ob, baza, nas, serie, krok, gora)
    ST.swiatla(float(WAR.get('sw', 0.85))); s.world.node_tree.nodes['Background'].inputs[1].default_value = float(WAR.get('nieb', 0.9))
    s.view_settings.exposure = float(WAR.get('eks', -0.3))
    Vs = wierzcholki(nas); g = Vs @ gora; i = int(np.argmin(g)); xr = Vs @ prawo; cx = (xr.min() + xr.max()) / 2
    kot = Vs[i] + prawo * (cx - xr[i])   # dół nasiona na ekranie, w poziomie środek nasiona
    brzeg = Vs[np.abs(Vs[:, 2] - zg) < 0.08]; wys_el = float(np.ptp(brzeg @ gora)) if len(brzeg) > 2 else 3.0
    c, w, h = ramka_kamery(kier)
    ST._kamera(tuple(c), kier, w + 8, h + 6, PX, A, ogniskowa=float(WAR.get('ogn', 120)))   # zapas na cień kontaktowy
    nazwa = 'etap_%s%d' % (serie, krok); ST.render(A, nazwa, kotwica=tuple(kot), px=PX)
    jp = os.path.join(A.out, nazwa + '.json'); meta = json.load(open(jp)); pxe = meta['px']
    cien_kontaktowy(os.path.join(A.out, nazwa + '.png'), meta['ax'], meta['ay'], float(np.ptp(xr)) * pxe * 0.55, wys_el * pxe, alfa=float(WAR.get('cien', 0.4)))
    meta['ay_dol'] = meta['ay']; meta['ay'] = round(meta['ay'] - 10.4 * pxe / 4, 2)   # kotwica: dół nasiona − 10,4 px (3 j. gry / 1,15 × 4 px; kod gry bez zmian)
    json.dump(meta, open(jp, 'w')); print('KOTWICA', nazwa, meta)


def samo_nasiono():
    """Sprite `nasiono` (lot ziarenka w intro, nasiono od wilka, medalion karty): to samo zamknięte nasionko bez kopczyka, 15,5 j. szerokości
    jak dotychczasowe, kotwica przy spodzie (jak dotąd: ay ok. 85% wysokości), px 8 (gra rysuje je do 2,4 ×)."""
    ST.scena(A); s = bpy.context.scene
    for o in nasionko(mat_skorupa(), 0.0):
        o.location = (-SEED_C[0], 0, -SEED_C[2]); o.scale = (1, 1, 1)
    k = 15.5 / (2 * SEED_R[0])   # szerokość jak dotychczasowe nasiono (15,5 j.)
    for o in s.objects: o.location = Vector(o.location) * k; o.scale = (k, k, k)
    ST.swiatla(float(WAR.get('sw', 0.85))); s.world.node_tree.nodes['Background'].inputs[1].default_value = float(WAR.get('nieb', 0.9)); s.view_settings.exposure = float(WAR.get('eks', -0.3))
    kier = (0, math.cos(EL), -math.sin(EL)); c, w, h = ramka_kamery(kier)
    ST._kamera(tuple(c), kier, w, h, 8, A, ogniskowa=120)
    ST.render(A, 'nasiono', kotwica=(0, 0, -SEED_R[2] * k * 0.7), px=8)


if 'nasiono' in WAR: samo_nasiono()
else:
    for se in SERIE:
        for kr in KROKI: klatka(se, kr)
