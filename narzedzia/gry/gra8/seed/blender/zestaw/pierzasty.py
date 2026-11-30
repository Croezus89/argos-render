# -*- coding: utf-8 -*-
"""„Zestaw Seed”: generator rodziny LIŚĆ PIERZASTY (18.11.2026; `GRAFIKA-PLAN.md` §3.2): paproć, kwitnąca paproć (ten sam krzak),
później parzydło. Karta: `studio/krytyk/seed-pilot/paproc-KARTA.md` (sekcja 5: liczby z wzorów 14.11 i 10.11; obraz z generatora to tylko
wzór, w plikach gry nie ma z niego ani piksela). Bez tekstur z zewnątrz: kontur listka z liczb, kolor w wierzchołkach.

Budowa (1 j. Blendera = 1 j. gry; kępa stoi na z = 0, kotwica (0, 0, 0) pod środkiem nasady liści; kamera z przodu, lekko z góry, patrzy w +Y):
  1. liście (fronds) z jednej rozety: 9 zewnętrznych z końcami w punktach z karty (x/H, y/H w rzucie kamery), 2–3 przednie (łukiem do widza i w dół,
     zasłaniają nasadę), 2–4 wewnętrzne (z tyłu, krótsze); osadka = krzywa Béziera w płaszczyźnie obrazu (kąt startu i zgięcie z klasy liścia,
     zgięcie rośnie ku końcowi) + głębia (y) przez rozchylenie w przód i w tył;
  2. listki naprzemianległe po obu stronach osadki (18 ± 2 na stronę), długość największa w 35–45% liścia, zbieżnie do ostrego końca; kąt do
     osadki maleje od nasady ku końcowi; listek lancetowaty z zaokrąglonymi ząbkami, złożony w łódkę wzdłuż nerwu, koniec zagięty ku końcowi liścia;
  3. kolor w wierzchołkach: ciemna nasada i wnętrze → środek listków → limonkowe końce w świetle; jaśniejszy nerw i koniec listka; liście z tyłu
     i nasada ciemniej (cień własny kępy daje resztę).
Światło i kamera: `studio.py` (biblia światła: słońce z lewej u góry).

PARAMETRY są na zewnątrz (strojenie bez edycji skryptu, `studio/narzedzia/strojenie.py`): DOMYSLNE niżej ← `--ustawienia <plik.json>` (słownik
klucz → wartość, np. wybór strojenia `gry/gra8/seed/blender/render/strojenie/paproc-wybor.json`) ← `--wariant k=v,k=v`.
`--wariant` przyjmuje też JSON parametrów (`--wariant '{"l_max": 0.19}'`, klucze od „_” pomijane: maszyny Actions). Kilka wariantów w jednym procesie Blendera: `--warianty <plik>` (wiersz: `nazwa<TAB>k=v,k=v`) → `<out>/<nazwa>/r_paproc.png + .json`.

Użycie:
  $BLENDER -b -t 2 -P gry/gra8/seed/blender/zestaw/pierzasty.py -- --out <kat> [--ustawienia <json>] [--wariant k=v,…] [--warianty <plik>] [--cel 680]
    bez --cel: render w rozmiarze gry (mały sprite, px = px0: strojenie); --cel 680: pełny render (_z, ay ok. 440) i mały przez eksport (px0)
Bramka: python3 -I studio/krytyk/seed-pilot/rosliny-partia1/bramka.py paproc <kat> --out <wyniki> --etap A
Eksport: python3 gry/gra8/seed/blender/eksport.py <kat> gry/gra8/seed/index.html
"""
import bpy, math, os, sys, json, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import studio as ST

# własne argumenty (studio.argumenty() zna tylko --out --samples --cel --tlo --wariant --szybko --only)
_argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
EXTRA = {}
for k in ('--ustawienia', '--warianty'):
    if k in _argv:
        i = _argv.index(k); EXTRA[k] = _argv[i + 1]; del _argv[i:i + 2]
sys.argv = sys.argv[:sys.argv.index('--') + 1] + _argv if '--' in sys.argv else sys.argv
A = ST.argumenty()
WAR = {}
GORA = np.array([0.0, 0.0, 1.0]); KU_WIDZOWI = np.array([0.0, -1.0, 0.0])

# końce 9 zewnętrznych liści (karta paproci, sekcja 5: x/H w prawo od kotwicy, y/H nad kotwicą; wzór 14.11 „dorosła”)
KONCE = [(-0.67, 0.15), (-0.72, 0.38), (-0.68, 0.74), (-0.36, 0.93), (-0.05, 1.00), (0.41, 0.90), (0.63, 0.79), (0.79, 0.52), (0.79, 0.26)]
# obwiednia sylwetki wzoru 14.11 (18.11, karta paproci 0a, zmiana metody po regule stopu; jak OBW_K/OBW_R w pokrzywa.py): największy promień
# obwiedni (domknięcie 3 px, maska bramki w torze, przybliżenie telefon i PC 1920, średnia) od kotwicy w ułamkach wysokości ramki, kąt od pionu
# co 2° (ujemne = w lewo); „piła”: każdy liść zakreśla łuk ok. 14–18° z promieniem rosnącym ku końcowi
OBW_K = list(range(-90, 91, 2))
OBW_R = [0.0, 0.09, 0.096, 0.688, 0.687, 0.688, 0.688, 0.687, 0.687, 0.679, 0.679, 0.815, 0.817, 0.821, 0.819, 0.821, 0.815, 0.814, 0.806, 0.796,
         0.79, 0.775, 0.764, 1.01, 1.009, 1, 0.982, 0.956, 0.929, 0.915, 0.893, 0.854, 0.817, 0.798, 0.999, 0.991, 0.976, 0.948, 0.931, 0.883, 0.867,
         0.928, 0.97, 1.002, 1.001, 0.972, 0.932, 0.897, 0.855, 0.81, 0.843, 0.865, 0.892, 0.92, 0.944, 0.964, 0.981, 0.99, 0.992, 0.91, 0.932, 0.966,
         0.986, 1.003, 1.015, 1.018, 0.835, 0.863, 0.884, 0.902, 0.918, 0.928, 0.939, 0.946, 0.946, 0.808, 0.815, 0.819, 0.825, 0.827, 0.829, 0.833,
         0.83, 0.829, 0.716, 0.724, 0.728, 0.732, 0.732, 0.218, 0.214]
# parzydło (21.11, karta `studio/krytyk/seed-pilot/parzydlo-KARTA.md`): obwiednia LIŚCI wzoru (maska drogą artysty `runo2-narz/katalogi.py`, bez kremowych wiech
# poszerzonych o 4 px i otwarta 7 px, od kotwicy, w ułamkach wysokości całej rośliny z wiechami); te same kąty co OBW_K
OBW_R_PARZ = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.44, 0.442, 0.445, 0.448, 0.448, 0.445, 0.448, 0.44, 0.435, 0.594, 0.601, 0.602, 0.601, 0.596, 0.599, 0.594, 0.577, 0.666, 0.675, 0.681, 0.68, 0.669, 0.677, 0.669,
         0.658, 0.658, 0.649, 0.631, 0.629, 0.62, 0.616, 0.682, 0.681, 0.677, 0.665, 0.627, 0.675, 0.706, 0.706, 0.682, 0.651, 0.628, 0.62, 0.593, 0.589, 0.557, 0.579, 0.583, 0.741, 0.745,
         0.742, 0.764, 0.758, 0.709, 0.705, 0.723, 0.726, 0.721, 0.8, 0.802, 0.83, 0.843, 0.846, 0.847, 0.854, 0.852, 0.845, 0.715, 0.727, 0.728, 0.735, 0.735, 0.729, 0.693, 0.696,
         0.697, 0.694, 0.692, 0.509, 0.509, 0.42, 0.42, 0.0, 0.0, 0.0]

DOMYSLNE = dict(
    klucz='r_paproc', ziarno=7, H=37.0, el=8.0, px=5.4, probki=64, odszum=0, filtr=0.75, ogn=70,
    # kępa
    konce_sx=1.0, konce_sy=1.0, konce_los=0.03, zgiecie_zew=105, zgiecie_sr=60, zgiecie_cen=15, asym=0.3, uchwyt0=0.45, uchwyt1=0.3,
    glebia=0.35, n_przod=3, przod_x=0.15, przod_y=0.55, przod_kx=0.32, przod_kz=0.12, przod_glab=0.45, przod_dl=0.85,
    n_wew=3, wew_dl=0.75, rozeta=0.04, nasada_grub=2.5, dol_sila=0.0, dol_wys=0.7, n_dod=2, dod_r=0.85, ogonek=0.1, n_dol=0, dol_x=0.55, dol_z=0.06, dol_g=0.4, dol_marg=0.07, dol_0=0.04,
    # liść
    listki=18, l_max=0.17, l_poz=0.4, l_dol=0.7, l_kon=0.18, l_zbieg=0.9, l_szer=0.3, kat_nas=75, kat_sr=60, kat_kon=45, zeby=6, zab_gl=0.22,
    lodka=0.25, wygiecie=0.15, opad=0.2, zageszcz=1.25, od=0.06, osadka_r=0.007, n_gora=0.55, n_widz=0.8, n_los=0.25, przerwa=0.15,
    # barwa (sRGB) i materiał
    kol_nas='244c00', kol_sr='79a70d', kol_kon='cdee63', kol_pot=1.0, kol_t0=0.15, nerw=0.25, kon_listka=0.15, glab_tyl=0.35, glab_nas=0.45,
    glab_wew=0.25, los_kol=0.08, osadka_kol='86a81c', osadka_nas='4a4a1c',
    sw=1.15, nieb=0.35, eks=0.0, szorst=0.5, polysk=0.3, przeswit=0.2, nasyc=1.0,
    # obwiednia wzoru (OBW_R): obw=1 włącza; liść zewnętrzny skalowany od nasady tak, by najdalszy punkt trafił w obw_cel obwiedni (obw_min–obw_max),
    # potem listki wystające poza obw_zapas skracane ku nasadzie listka; obw_h = wysokość obwiedni w H
    obw=0, obw_h=1.0, obw_cel=0.98, obw_min=0.85, obw_max=1.3, obw_zapas=1.0, obw_inne=1,
    # gatunek (21.11): preset z GATUNKI (paproc = domyślne wyżej); konce: „x:y;…” zamiast KONCE (pusty = KONCE); obw_r: nazwa obwiedni (OBW_R / parz)
    gatunek='paproc', konce='', obw_r='',
    # ton cieni (21.11, parzydło T1 p10): piksele rośliny ciemniejsze niż percentyl cien_p jasności (średnia RGB) mnożone przez cien_ton…1 (liniowo od czerni do progu);
    # 1.0 = wyłączone (paproć bez zmian). Sprawdzone najpierw w PIL na renderze r7 r1-14 (0,85 → bramka A 0/17)
    cien_ton=1.0, cien_p=25.0,
    # wiechy (21.11, parzydło; wi_pkt pusty = brak): „xb:zb:xt:zt:szer;…” (x/H od kotwicy, z/H; nasada i szczyt wiechy, połowa szerokości /H);
    # pęd z rozety do nasady wiechy, oś wiechy z wygięciem wi_luk na zewnątrz, wi_gal gałązek bocznych (stożek: długość ∝ (1 − t)^wi_stoz) pod kątem wi_kat
    # do osi, wi_glebia: udział głębi w kierunku gałązek; kwiatki co wi_odst·r, promień wi_r·H, rozrzut wi_los·r; barwy wi_kol (jasna) / wi_cien (u osi, nasada)
    wi_pkt='', wi_gal=26, wi_stoz=0.8, wi_kat=55.0, wi_glebia=0.6, wi_glab=0.12, wi_skala=1.0, wi_gesto=1, wi_jasn=1.0, wi_rdzen=0.0,   # wi_rdzen: stożek w środku wiechy (promień · szer. wiechy), bez prześwitów tła w głębi wiechy
    wi_luk=0.15, wi_wyg=0.25, wi_r=0.007, wi_odst=1.3, wi_los=1.2, wi_os=1.0,
    wi_kol='f2e4a5', wi_cien='c8c47a', wi_t=0.35, wi_los_kol=0.06, wi_szorst=0.6, wi_polysk=0.2, wi_przeswit=0.25, wi_ped_r=0.004, wi_ped_kol='5a6a24',
)
GATUNKI = {
    'paproc': {},
    'parzydlo': dict(   # parzydło leśne (Goat's beard, 21.11, karta `studio/krytyk/seed-pilot/parzydlo-KARTA.md`, etap A): kopuła ciemnych pierzastych liści
        # (końce na obwiedni liści wzoru OBW_R_PARZ) i kremowe wiechy nad nimi (wi_pkt z maski wiech wzoru)
        klucz='r_parzydlo', H=36.0, px=4.45, eks=0.3363, obw=1, obw_r='parz', obw_cel=1.0, obw_zapas=1.04, obw_min=0.6, obw_max=1.0, obw_h=1.0,
        konce='-0.41:0.10;-0.39:0.17;-0.47:0.32;-0.39:0.38;-0.37:0.51;-0.27:0.55;-0.16:0.63;-0.02:0.67;0.10:0.55;0.26:0.65;0.39:0.57;0.58:0.56;0.56:0.38;0.63:0.28;0.64:0.16',
        konce_los=0.02, konce_sx=1.02, konce_sy=1.015, zgiecie_zew=60, zgiecie_sr=40, zgiecie_cen=15, glebia=0.51, n_dod=15, dod_r=0.75, n_wew=4, wew_dl=0.5, n_przod=4,
        przod_y=0.4, przod_kx=0.35, przod_kz=0.1, n_dol=3, dol_x=0.5, dol_z=0.06, dol_g=0.45, dol_marg=0.08,
        listki=5, l_max=0.286, l_poz=0.3, l_dol=0.75, l_kon=0.55, l_zbieg=0.8, l_szer=0.736, kat_nas=70, kat_sr=55, kat_kon=40, zeby=8, zab_gl=0.3417, od=0.3, ogonek=0.3,
        lodka=0.2, wygiecie=0.1, opad=0.1, zageszcz=1.0,
        kol_nas='0e2202', kol_sr='44741a', kol_kon='7aaa30', kol_t0=0.3, nerw=0.15, kon_listka=0.05, glab_tyl=0.8058, glab_nas=0.4248, glab_wew=0.8334, osadka_kol='4a6a18', cien_ton=0.85,
        sw=1.215, przeswit=0.15, wi_gal=53, wi_odst=0.651, wi_r=0.00748, wi_los=0.443, wi_kat=49, wi_stoz=1.232,
        wi_skala=1.1, wi_t=0.24,   # rundy 1–2 (Actions, 18 + 20 wariantów): r1-13, r2 r1-03 (najniższe S3), r3 r1-03 (1/17: T1), r4 r1-08 (1/17: T1 p50 −5,4), r5 r1-10 (1/17: AK3 −0,063 przy progu 0,06); nasady wiech o 0,03 H wyżej (AK3, bramka pełnego renderu); r6–r7 (16 + 20 wariantów): r7 r1-14 zab_gl, glab_*, eks (S3 zielone), cien_ton 0,85 (T1 p10)
        wi_gesto=3, wi_jasn=1.305, wi_cien='d8d08a', wi_przeswit=0.31,
        nieb=0.02353, wi_rdzen=0.194,
        wi_pkt='-0.10:0.61:-0.24:0.98:0.16;-0.22:0.58:-0.42:0.77:0.1;0.12:0.57:0.12:0.99:0.17;0.30:0.63:0.38:0.97:0.13;0.38:0.63:0.56:0.93:0.13;0.48:0.59:0.63:0.79:0.09;0.0:0.58:0.02:0.81:0.09'),
}


def _g(): return GATUNKI.get(str(WAR.get('gatunek', DOMYSLNE['gatunek'])), {})


def w(k, d=None):
    v = WAR.get(k, _g().get(k, DOMYSLNE.get(k)) if d is None else d)
    return float(v)


def s(k): return str(WAR.get(k, _g().get(k, DOMYSLNE.get(k))))


def konce():   # końce liści zewnętrznych: preset („x:y;…”) albo KONCE paproci
    t = s('konce').strip()
    return [tuple(float(v) for v in p.split(':')) for p in t.split(';') if p.strip()] if t else KONCE


def obw_r(): return OBW_R_PARZ if s('obw_r') == 'parz' else OBW_R


def nrm(v):
    v = np.asarray(v, float); n = np.linalg.norm(v, axis=-1, keepdims=True); return v / np.maximum(n, 1e-9)


def lin(h, j=0.0): return np.array(ST.srgb('#' + h.lstrip('#'), j)[:3])


# ---------- listek: szablon (oś X: 0 nasada → 1 koniec; Y w poprzek, dodatnie ku końcowi liścia; Z normalna) ----------
PROF_T = [0.0, 0.05, 0.2, 0.4, 0.6, 0.8, 0.92, 1.0]
PROF_W = [0.78, 0.95, 1.0, 0.92, 0.74, 0.47, 0.22, 0.0]   # lancetowaty: nasada nieco szersza, ostry koniec


def listek_szablon():
    n = max(1, int(round(w('zeby')))); d = w('zab_gl'); t0, t1 = 0.08, 0.86
    T = [0.0, 0.03]
    for z in range(n):
        for f in (0.0, 0.12, 0.3, 0.5, 0.7, 0.88): T.append(t0 + (z + f) * (t1 - t0) / n)
    T += [t1, 0.93, 0.97, 1.0]; T = np.array(T)
    p = np.clip((T - t0) / (t1 - t0) * n, 0, n); ph = p - np.floor(p)
    lob = np.where((T > t0) & (T < t1), np.sin(np.pi * ph) ** 0.5, 1.0)   # zaokrąglone ząbki, ostre wcięcia między nimi
    w0 = np.interp(T, PROF_T, PROF_W) * w('l_szer') / 2; kraw = w0 * (1 - d + d * lob)
    KOL = [0.0, 0.14, 0.55, 1.0]; K = len(T); C = len(KOL); V, B, U = [], [], []
    wyg = w('wygiecie'); lod = w('lodka')
    for sgn in (1, -1):
        for i in range(K):
            for c, f in enumerate(KOL):
                yy = sgn * (f * w0[i] if c < C - 1 else kraw[i])
                y = yy + wyg * T[i] ** 2   # koniec listka zagięty ku końcowi liścia
                z = lod * abs(yy) * 2   # łódka: brzegi w górę (ku widzowi)
                V.append([T[i], y, z]); B.append(f); U.append(T[i])
    V = np.array(V); F = []
    for h, sgn in enumerate((1, -1)):
        b0 = h * K * C
        for i in range(K - 1):
            for c in range(C - 1):
                q = [b0 + i * C + c, b0 + (i + 1) * C + c, b0 + (i + 1) * C + c + 1, b0 + i * C + c + 1]
                F.append(q if sgn > 0 else q[::-1])
    return V, np.array(F), np.array(B), np.array(U)


# ---------- osadka: krzywa w płaszczyźnie obrazu + głębia ----------
def bezier(P, n):
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * P[0] + 3 * (1 - t) ** 2 * t * P[1] + 3 * (1 - t) * t ** 2 * P[2] + t ** 3 * P[3]


def kierunek(fi):   # kąt od pionu w płaszczyźnie obrazu (dodatni w prawo) → wektor (x, z)
    return np.array([math.sin(fi), math.cos(fi)])


def liscie_kepy(rng, H):
    """Zwraca listę liści: (punkty osadki (n, 3), klasa, głębia 0–1 (1 = z tyłu))."""
    out = []; sx, sy = w('konce_sx'), w('konce_sy'); el = math.radians(w('el'))
    KK = sorted(konce(), key=lambda q: math.atan2(q[0], q[1])); dod = []
    for q in range(int(w('n_dod'))):   # dodatkowe liście między zewnętrznymi (wypełnienie kopuły): koniec w połowie łuku między sąsiadami, bliżej środka
        i = int(rng.integers(len(KK) - 1)); f = rng.uniform(0.3, 0.7); a, b = np.array(KK[i]), np.array(KK[i + 1]); m = a + (b - a) * f
        dod.append(tuple(m / max(1e-6, np.linalg.norm(m)) * np.linalg.norm(m) * w('dod_r') * rng.uniform(0.92, 1.05)))
    dol = [((-1 if q % 2 == 0 else 1) * w('dol_x') * rng.uniform(0.9, 1.1), w('dol_z') * rng.uniform(0.7, 1.3), -w('dol_g')) for q in range(int(w('n_dol')))]   # dolne boczne: nisko w bok i do widza (pełne dolne rogi kopuły jak na wzorze)
    for (kx, ky, *gg) in [k + (None,) for k in konce() + dod] + dol:
        kx = kx * sx + rng.normal() * w('konce_los'); ky = ky * sy + rng.normal() * w('konce_los')
        fc = math.atan2(kx, ky); ang = abs(math.degrees(fc))
        beta = math.radians(w('zgiecie_zew') if ang > 68 else w('zgiecie_sr') if ang > 30 else w('zgiecie_cen'))
        beta *= rng.uniform(0.9, 1.1); sg = 1 if kx >= 0 else -1
        f0 = fc - sg * w('asym') * beta; f1 = f0 + sg * beta
        P0 = np.array([rng.uniform(-1, 1) * w('rozeta') * H, 0.012 * H]); P3 = np.array([kx * H, ky * H]); ch = np.linalg.norm(P3 - P0)
        P = [P0, P0 + kierunek(f0) * ch * w('uchwyt0'), P3 - kierunek(f1) * ch * w('uchwyt1'), P3]
        xz = bezier(P, 40)
        g = rng.uniform(-1, 1) * w('glebia') if gg[0] is None else gg[0]   # rozchylenie w głąb (−: do widza, +: w tył)
        r = np.hypot(xz[:, 0] - P0[0], xz[:, 1] - P0[1]) / H
        y = g * r * H; z = xz[:, 1] - y * math.tan(el)   # punkt bliżej widza (y < 0) w rzucie niżej: z poprawką rzut końca trafia w punkt karty
        out.append((np.stack([xz[:, 0], y, z], 1), 'zew', float(np.clip(0.5 + 0.5 * g / max(1e-6, w('glebia')), 0, 1))))
    for q in range(int(w('n_przod'))):   # przednie: z nasady w górę i do widza, łukiem w dół (grzebień listków w rzucie)
        sg = -1 if q % 2 == 0 else 1; f = 1.0 if q < 2 else 0.4
        ax_, az_ = sg * w('przod_x') * f * H, w('przod_y') * H * rng.uniform(0.92, 1.05)
        kx, kz = sg * w('przod_kx') * f * H * rng.uniform(0.85, 1.15), w('przod_kz') * H * rng.uniform(0.8, 1.3)
        P0 = np.array([sg * 0.01 * H, -0.02 * H, 0.03 * H]); gy = -w('przod_glab') * H * w('przod_dl')
        P = [P0, np.array([ax_ * 0.3, gy * 0.25, az_ * 1.05]), np.array([ax_ * 1.6, gy * 0.8, az_ * 1.05]), np.array([kx, gy, kz])]
        xyz = bezier(P, 40); out.append((xyz, 'przod', 0.0))
    for q in range(int(w('n_wew'))):   # wewnętrzne: z tyłu środka, krótsze (wypełniają kopułę)
        fi = math.radians(rng.uniform(-35, 35)); L = w('wew_dl') * H * rng.uniform(0.85, 1.05)
        P0 = np.array([rng.uniform(-1, 1) * w('rozeta') * H, 0.02 * H]); P3 = P0 + kierunek(fi * 1.3) * L * 0.92
        P = [P0, P0 + kierunek(fi * 0.6) * L * 0.4, P3 - kierunek(fi * 1.8) * L * 0.3, P3]
        xz = bezier(P, 40); y = 0.25 * H * np.linspace(0, 1, 40) * rng.uniform(0.6, 1.0)
        out.append((np.stack([xz[:, 0], y, xz[:, 1] - y * math.tan(el)], 1), 'wew', 1.0))
    return out


def obw_q(V):
    """Punkty V (…, 3) → promień w rzucie kamery (z przodu, uniesienie el) jako ułamek promienia obwiedni wzoru w tym kierunku (> 1: poza)."""
    el = math.radians(w('el')); x = V[..., 0]; vv = V[..., 1] * math.sin(el) + V[..., 2] * math.cos(el)
    th = np.degrees(np.arctan2(x, np.maximum(vv, 1e-6))); r = np.hypot(x, vv) / (w('H') * w('obw_h'))
    return r / np.maximum(np.interp(th, OBW_K, obw_r()) * w('obw_zapas'), 0.05)


def dlugosc(p): return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])


def kepa():
    rng = np.random.default_rng(int(w('ziarno'))); H = w('H')
    Vt, Ft, Bt, Ut = listek_szablon(); nvt = len(Vt)
    KN, KS, KK = lin(s('kol_nas')), lin(s('kol_sr')), lin(s('kol_kon'))
    LF = []   # numer liścia każdego listka (dopasowanie do obwiedni)
    LO, LA, LY, LN, LS, LK = [], [], [], [], [], []   # listki: nasada, oś, kierunek „ku końcowi liścia”, normalna, długość, kolor
    ROS = []   # osadki: (punkty, promień nasady, kolory)
    n_l = int(round(w('listki')))
    for (P, kl, gl) in liscie_kepy(rng, H):
        sl = dlugosc(P); L = sl[-1]; u = sl / L
        T = nrm(np.gradient(P, axis=0))
        # blaszka liścia zwrócona do widza i ku górze (wzór pokazuje wierzch)
        n0 = nrm(GORA * w('n_gora') + KU_WIDZOWI * w('n_widz') + rng.normal(size=3) * w('n_los'))
        N = nrm(n0[None] - T * (T @ n0)[:, None]); Bv = np.cross(N, T)
        ROS.append((P, w('osadka_r') * L, u, gl))
        # listki naprzemianległe: pozycje od `od` do 0,96 długości, gęściej ku końcowi
        m = 2 * n_l; v = np.linspace(0, 1, m) ** (1 / w('zageszcz')); od = max(w('od'), w('ogonek')); pos = od + (0.985 - od) * v   # ogonek: naga nasada liścia (bez listków pod ziemią i pod kotwicą)
        for j, t in enumerate(pos):
            sg = 1 if j % 2 == 0 else -1
            i = int(np.clip(np.searchsorted(u, t) - 1, 0, len(P) - 2)); a = (t - u[i]) / max(1e-9, u[i + 1] - u[i])
            p = P[i] + (P[min(i + 1, len(P) - 1)] - P[i]) * a; tt = T[i]; bb = Bv[i]; nn = N[i]
            # długość listka: rośnie do l_poz, potem zbieżnie do końca liścia
            if t < w('l_poz'): f = w('l_dol') + (1 - w('l_dol')) * (max(0.0, t - od) / max(1e-6, w('l_poz') - od)) ** 0.8
            else: f = max(0.05, 1 - (1 - w('l_kon')) * (t - w('l_poz')) / (0.985 - w('l_poz'))) ** w('l_zbieg')   # zbieżnie do drobnych listków na samym końcu (zrośnięte ząbki)
            dl = w('l_max') * L * f * rng.uniform(0.93, 1.07)
            kat = math.radians(np.interp(t, [0, 0.45, 1], [w('kat_nas'), w('kat_sr'), w('kat_kon')]) + rng.normal() * 3)
            ax = nrm(math.cos(kat) * tt + math.sin(kat) * sg * bb - w('opad') * (GORA - tt * tt[2]))
            yd = nrm(tt - ax * (tt @ ax)); zd = nrm(np.cross(ax, yd))
            if zd @ nn < 0: zd = -zd
            LF.append((len(ROS) - 1, kl))
            LO.append(p + sg * bb * w('osadka_r') * L * 0.6); LA.append(ax); LY.append(yd); LN.append(zd); LS.append(dl)
            # kolor: wzdłuż liścia nasada → środek → koniec; z tyłu kępy i u nasady ciemniej
            q = np.clip((t - w('kol_t0')) / (1 - w('kol_t0')), 0, 1) ** w('kol_pot')
            c = KN + (KS - KN) * min(1.0, q * 2) if q < 0.5 else KS + (KK - KS) * (q - 0.5) * 2
            zd_ = float(np.clip((w('dol_wys') - p[2] / H) / max(1e-6, w('dol_wys')), 0, 1)) * w('dol_sila')   # 18.11 po południu: chłodniejsza zieleń w dolnej części kępy (h* jak nasada wzoru 130°; czytelność lisa przed paprocią, podlogi.cjs)
            c = c * np.array([1 - 0.45 * zd_, 1.0, 1 + 0.5 * zd_])
            c = c * (1 - w('glab_tyl') * gl) * (1 - w('glab_wew') * (kl == 'wew')) * (1 - w('glab_nas') * max(0.0, 1 - t / 0.35))
            LK.append(c * rng.uniform(1 - w('los_kol'), 1 + w('los_kol')))
        # listek szczytowy: ostry koniec liścia wzdłuż osadki
        LF.append((len(ROS) - 1, kl))
        yd = nrm(Bv[-1]); LO.append(P[-1] - T[-1] * w('l_max') * L * w('l_kon') * 0.3); LA.append(T[-1]); LY.append(yd); LN.append(N[-1])
        LS.append(w('l_max') * L * w('l_kon') * 1.4); LK.append(c * rng.uniform(1 - w('los_kol'), 1 + w('los_kol')))
    LO, LA, LY, LN, LS, LK = map(np.array, (LO, LA, LY, LN, LS, LK)); nl = len(LO)
    loc = Vt[None] * LS[:, None, None]
    V = LO[:, None, :] + loc[..., 0:1] * LA[:, None, :] + loc[..., 1:2] * LY[:, None, :] + loc[..., 2:3] * LN[:, None, :]
    if w('obw') > 0:   # 18.11: dopasowanie do obwiedni wzoru (karta 0a; S1o w przybliżeniu): liście zewnętrzne wydłużane / skracane od nasady, listki poza obwiednią skracane
        fid = np.array([f for f, _ in LF]); fkl = [k for _, k in LF]
        for f in range(len(ROS)):
            sel = fid == f; kl = fkl[int(np.argmax(sel))]
            if not sel.any() or (kl != 'zew' and w('obw_inne') < 1): continue
            P0 = ROS[f][0][0]; q = obw_q(V[sel]).max()
            sk = float(np.clip(w('obw_cel') / max(q, 1e-6), w('obw_min'), w('obw_max') if kl == 'zew' else 1.0))
            V[sel] = P0 + (V[sel] - P0) * sk; LO[sel] = P0 + (LO[sel] - P0) * sk
            P, r0, u, gl = ROS[f]; ROS[f] = (P0 + (P - P0) * sk, r0 * sk, u, gl)
        for _ in range(3):
            q = obw_q(V).max(1); kk = np.where(q > 1, 1 / q, 1.0); V = LO[:, None, :] + (V - LO[:, None, :]) * kk[:, None, None]
    el = math.radians(w('el')); vv = V[..., 1] * math.sin(el) + V[..., 2] * math.cos(el); dm = w('dol_0') * H + w('dol_marg') * np.abs(V[..., 0])   # P3: nic pod kotwicą w rzucie kamery; listki co najmniej dol_0 H nad ziemią, po bokach linia w górę: najniżej zostaje nasada osadek pod kotwicą (s4: końce dolnych liści 1–2 px nad nasadą przesuwały „środek nasady” o 23–27% szerokości)
    V[..., 2] += np.maximum(0.0, dm - vv) / math.cos(el)
    # kolor wierzchołka: jaśniejszy nerw (kolumna 0) i jaśniejszy koniec listka
    mn = (1 + w('nerw') * (Bt == 0)) * (1 + w('kon_listka') * Ut ** 2)
    C = (LK[:, None, :] * mn[None, :, None]).reshape(-1, 3)
    F = (Ft[None] + (np.arange(nl) * nvt)[:, None, None]).reshape(-1, 4)
    siatka('listki', V.reshape(-1, 3), F, mat('pierz_listek', True), kol=C)
    # osadki: rury sześciokątne, oliwkowobrązowe u nasady, żółtozielone wyżej
    VV, FF, CC = [], [], []; ko, kn = lin(s('osadka_kol')), lin(s('osadka_nas'))
    for P, r0, u, gl in ROS:
        T = nrm(np.gradient(P, axis=0)); base = len(VV); n = len(P)
        for k in range(n):
            a = nrm(np.cross(T[k], np.array([0.3, 0.2, 1.0]))); b = np.cross(T[k], a); rk = r0 * (1 - 0.6 * u[k]) * (1 + w('nasada_grub') * max(0.0, 1 - u[k] / 0.07))   # zgrubiałe nasady ogonków: ciemna, zwarta „korona” pod kotwicą (P3: najniższe kryjące piksele na środku)
            c = (kn + (ko - kn) * min(1.0, u[k] / 0.2)) * (1 - w('glab_tyl') * gl * 0.7)
            for q in range(6):
                fi = q * math.pi / 3; VV.append(P[k] + (a * math.cos(fi) + b * math.sin(fi)) * rk); CC.append(c)
        for k in range(n - 1):
            for q in range(6): FF.append([base + k * 6 + q, base + k * 6 + (q + 1) % 6, base + (k + 1) * 6 + (q + 1) % 6, base + (k + 1) * 6 + q])
    siatka('osadki', np.array(VV), np.array(FF), mat('pierz_osadka', False), kol=np.array(CC))
    print(f'PIERZASTY: liści {len(ROS)}, listków {nl}, wierzchołków {len(V.reshape(-1, 3)) + len(VV)}')
    if s('wi_pkt').strip(): return np.concatenate([V.reshape(-1, 3), np.array(VV), wiechy(H)])   # parzydło: kremowe wiechy nad liśćmi
    return np.concatenate([V.reshape(-1, 3), np.array(VV)])


def rura(P, r0, r1, kol, VV, FF, CC):   # rura sześciokątna wzdłuż punktów P (promień r0 → r1)
    T = nrm(np.gradient(P, axis=0)); base = len(VV); n = len(P)
    for k in range(n):
        a = nrm(np.cross(T[k], np.array([0.3, 0.2, 1.0]))); b = np.cross(T[k], a); rk = r1[k] if np.ndim(r1) else r0 + (r1 - r0) * k / max(1, n - 1)   # r1 tablica: promień w każdym punkcie
        for q in range(6):
            fi = q * math.pi / 3; VV.append(P[k] + (a * math.cos(fi) + b * math.sin(fi)) * rk); CC.append(kol)
    for k in range(n - 1):
        for q in range(6): FF.append([base + k * 6 + q, base + k * 6 + (q + 1) % 6, base + (k + 1) * 6 + (q + 1) % 6, base + (k + 1) * 6 + q])


def wiechy(H):
    """Parzydło (21.11): wiechy z drobnych kremowych kwiatków (ośmiościany) na gałązkach wzdłuż osi wiechy; pęd z rozety do nasady wiechy. Zwraca punkty."""
    rng = np.random.default_rng(int(w('ziarno')) + 101)   # osobne losowanie: liście bez zmian
    el = math.radians(w('el')); KW, KR, KC = [], [], []; VV, FF, CC = [], [], []; RV, RF, RC = [], [], []
    kj, kc = lin(s('wi_kol')), lin(s('wi_cien')); kp = lin(s('wi_ped_kol'))
    for p in s('wi_pkt').split(';'):
        if not p.strip(): continue
        xb, zb, xt, zt, sz = [float(v) for v in p.split(':')]
        y = rng.uniform(-1, 1) * w('wi_glab') * H
        B = np.array([xb * H, y, zb * H - y * math.tan(el)]); T_ = np.array([xt * H, y, zt * H - y * math.tan(el)])
        # pęd: z rozety pionowo w górę, do nasady wiechy w kierunku osi
        P0 = np.array([xb * 0.1 * H, y * 0.3, 0.02 * H]); d = nrm(T_ - B)
        ped = bezier([P0, P0 + np.array([0, 0, 0.45 * (B[2] - P0[2])]), B - d * 0.25 * np.linalg.norm(B - P0), B], 20)
        rura(ped, w('wi_ped_r') * H, w('wi_ped_r') * H * 0.7, kp, VV, FF, CC)
        # oś wiechy: łuk na zewnątrz (koniec przewieszony w stronę x)
        bok = np.array([1.0 if xt >= xb else -1.0, 0, 0]) * w('wi_luk') * np.linalg.norm(T_ - B)
        os_ = bezier([B, B + d * np.linalg.norm(T_ - B) * 0.4, T_ - d * np.linalg.norm(T_ - B) * 0.3 - bok * 0.5, T_ + bok * 0.0], 30)
        rura(os_, w('wi_ped_r') * H * 0.7, w('wi_ped_r') * H * 0.2, kp, VV, FF, CC)
        To = nrm(np.gradient(os_, axis=0)); sl = dlugosc(os_); u = sl / sl[-1]
        if w('wi_rdzen') > 0:   # rdzeń: cienki u nasady wiechy, najszerszy na 0,25 osi, zbieżny ku szczytowi (schowany w kwiatkach)
            rp = w('wi_rdzen') * sz * w('wi_skala') * H * np.minimum(1, u / 0.25) * np.clip((1 - u) / 0.75, 0, 1) ** 0.8
            rura(os_, 0, np.maximum(rp, 0.001 * H), kc * w('wi_jasn'), RV, RF, RC)
        px_ = nrm(np.cross(To, np.array([0.0, -1.0, 0.0])))   # w płaszczyźnie obrazu, prostopadle do osi
        n_g = int(round(w('wi_gal'))); rr = w('wi_r') * H; zl = math.radians(137.5)
        def kwiatki(A, Bk, t_os):   # kwiatki wzdłuż odcinka A → Bk
            L = np.linalg.norm(Bk - A); n = max(2, int(L / (w('wi_odst') * rr)))
            for f in np.linspace(0, 1, n):
                for _ in range(max(1, int(round(w('wi_gesto'))))):   # wi_gesto kwiatków na punkt (pełna, puszysta wiecha)
                    r = rr * rng.uniform(0.7, 1.3)
                    KW.append(A + (Bk - A) * f + rng.normal(size=3) * w('wi_los') * rr * (0.5 + f)); KR.append(r)
                    q = np.clip((t_os * 0.6 + f * 0.4) / max(1e-6, w('wi_t')), 0, 1)
                    KC.append((kc + (kj - kc) * q) * w('wi_jasn') * rng.uniform(1 - w('wi_los_kol'), 1 + w('wi_los_kol')))
        for g in range(n_g):
            t = 0.02 + 0.95 * g / max(1, n_g - 1); i = int(np.clip(np.searchsorted(u, t), 1, len(u) - 1))
            fi = g * zl; kier = math.cos(fi) * px_[i] + math.sin(fi) * w('wi_glebia') * np.array([0.0, -1.0, 0.0])
            kat = math.radians(w('wi_kat') * rng.uniform(0.85, 1.15)); dg = nrm(math.cos(kat) * To[i] + math.sin(kat) * nrm(kier))
            Lg = sz * w('wi_skala') * H * ((1 - t) ** w('wi_stoz') * 0.9 + 0.1) * rng.uniform(0.8, 1.15)
            A = os_[i]; M = A + dg * Lg * 0.55; Kn = A + dg * Lg + np.array([0, 0, w('wi_wyg') * Lg])   # koniec gałązki lekko w górę
            kwiatki(A, M, t); kwiatki(M, Kn, t)
        for k in range(len(os_) - 1):
            if rng.uniform() < w('wi_os'): kwiatki(os_[k], os_[k + 1], u[k])
    KW, KR, KC = np.array(KW), np.array(KR), np.array(KC)
    D = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)
    FO = np.array([[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]])
    V = (KW[:, None, :] + D[None] * KR[:, None, None]).reshape(-1, 3); F = (FO[None] + (np.arange(len(KW)) * 6)[:, None, None]).reshape(-1, 3)
    siatka('wiechy', V, F, mat('pierz_wiecha', True, pref='wi_'), kol=np.repeat(KC, 6, axis=0))
    siatka('wiech_pedy', np.array(VV), np.array(FF), mat('pierz_wiech_ped', False), kol=np.array(CC))
    if RV: siatka('wiech_rdzen', np.array(RV), np.array(RF), mat('pierz_wiech_rdzen', True, pref='wi_'), kol=np.array(RC))
    print(f'WIECHY: kwiatków {len(KW)}')
    return np.concatenate([V, np.array(VV)])


def mat(nazwa, lisc, pref=''):   # pref='wi_': szorstkość, połysk i prześwit wiech
    m = bpy.data.materials.new(nazwa)
    if not m.node_tree: m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = w(pref + 'szorst'); b.inputs['Specular IOR Level'].default_value = w(pref + 'polysk')
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'kol'
    hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = w('nasyc'); nt.links.new(at.outputs['Color'], hs.inputs['Color'])
    nt.links.new(hs.outputs['Color'], b.inputs['Base Color'])
    if lisc:   # liść paproci przepuszcza światło (jaśniejsze końce pod słońcem)
        tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); nt.links.new(hs.outputs['Color'], tr.inputs['Color'])
        mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = w(pref + 'przeswit')
        nt.links.new(b.outputs['BSDF'], mx.inputs[1]); nt.links.new(tr.outputs['BSDF'], mx.inputs[2])
        nt.links.new(mx.outputs['Shader'], nt.nodes['Material Output'].inputs['Surface'])
    return m


def siatka(nazwa, V, F, m, kol=None):
    me = bpy.data.meshes.new(nazwa); me.from_pydata(np.asarray(V).tolist(), [], np.asarray(F).tolist()); me.update()
    if kol is not None:
        at = me.attributes.new('kol', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.hstack([np.clip(kol, 0, 1), np.ones((len(kol), 1))]).astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', np.full(len(me.polygons), True, bool))
    o = bpy.data.objects.new(nazwa, me); bpy.context.scene.collection.objects.link(o); o.data.materials.append(m); return o


def ton_cieni(plik, g, pc):
    """Najciemniejsze piksele rośliny (jasność < percentyl pc wśród pikseli z alfą > 0) mnożone przez g + (1 − g)·Y/próg; reszta bez zmian."""
    im = bpy.data.images.load(plik); n = im.size[0] * im.size[1]; px = np.empty(n * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(-1, 4)
    a = px[:, 3] > 0; Y = px[:, :3].mean(1); t = float(np.percentile(Y[a], pc)) if a.any() else 0.0
    if t > 0: k = np.where(Y < t, g + (1 - g) * (Y / t), 1.0); px[:, :3] *= k[:, None]
    im.pixels.foreach_set(px.ravel()); im.filepath_raw = plik; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)
    print(f'TON CIENI g={g} próg Y={t * 255:.1f}')


def main1():
    t0 = time.time()
    ST.scena(A); sc = bpy.context.scene
    sc.cycles.max_bounces = 8; sc.cycles.transparent_max_bounces = 8   # wątki: -t z wiersza poleceń (lokalnie 2, Actions 0 = wszystkie rdzenie)
    sc.cycles.filter_width = w('filtr'); sc.cycles.use_denoising = w('odszum') > 0; sc.cycles.samples = int(w('probki'))
    pts = kepa()
    ST.swiatla(w('sw')); sc.world.node_tree.nodes['Background'].inputs[1].default_value = w('nieb'); sc.view_settings.exposure = w('eks')
    x0, x1 = pts[:, 0].min(), pts[:, 0].max(); z1 = pts[:, 2].max(); z0 = min(-0.5, pts[:, 2].min())
    u = math.radians(w('el')); px = w('px')
    ST._kamera(((x0 + x1) / 2, 0, (z0 + z1) / 2), (0, math.cos(u), -math.sin(u)), (x1 - x0) * 1.03, (z1 - z0) * 1.03, px, A, ogniskowa=w('ogn'))
    if A.tlo: ST.cien_pod(80, 40)
    ST.render(A, s('klucz'), kotwica=(0, 0, 0), px=px)
    if w('cien_ton') < 1: ton_cieni(os.path.join(A.out, s('klucz') + '.png'), w('cien_ton'), w('cien_p'))
    print(f'CZAS {time.time() - t0:.1f} s')


def ustaw(wr):
    WAR.clear()
    if EXTRA.get('--ustawienia'): WAR.update({k: v for k, v in json.load(open(EXTRA['--ustawienia'])).items()})
    if wr.strip().startswith('{'): WAR.update({k: v for k, v in json.loads(wr).items() if not k.startswith('_')})   # --wariant '<json>' (maszyny Actions, strojenie.py)
    else: WAR.update(dict((p.split('=') + [''])[:2] for p in wr.split(',') if p))


def main():
    if EXTRA.get('--warianty'):   # wiele wariantów w jednym procesie: wiersz „nazwa<TAB>k=v,…” → <out>/<nazwa>/
        baza = A.out
        for wiersz in open(EXTRA['--warianty']).read().splitlines():
            if not wiersz.strip(): continue
            nazwa, wr = (wiersz.split('\t') + [''])[:2]
            ustaw(wr); A.out = os.path.join(baza, nazwa); os.makedirs(A.out, exist_ok=True)
            open(os.path.join(A.out, 'wariant.txt'), 'w').write(wr + '\n'); main1()
        return
    ustaw(A.wariant); open(os.path.join(A.out, 'wariant.txt'), 'w').write(A.wariant + '\n'); main1()


main()
