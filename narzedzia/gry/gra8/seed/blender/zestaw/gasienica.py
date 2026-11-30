# -*- coding: utf-8 -*-
"""gąsienica według wzoru (23.11.2026, karta `studio/krytyk/seed-pilot/gasienica-KARTA.md`; zastępuje rysunek kodem w drawGas).

Wzór: wzór (miernikowiec z boku, głową w lewo): gładkie, pulchne jasnozielone ciało z subtelnymi
poprzecznymi fałdami, jaśniejszy grzbiet, ciemniejszy oliwkowy brzuch, żółty pas wzdłuż boku z drobnymi czarnymi kropkami, pomarańczowa
lśniąca głowa z żuwaczkami, 3 pary cienkich nóżek za głową, 2 pary grubych posuwek na końcu.
Gra rozpina ciało na krzywej (kod `gasRys` w index.html), a części ruchome rysuje osobno, więc tu powstaje pięć sprite'ów (widok z boku,
głowa w lewo = −X, kamera patrzy w +Y, 1 j. Blendera = 1 j. gry):
  gas_cialo     ciało wyprostowane bez nóg i bez głowy; kotwica (0, 0, 0) = przedni koniec osi ciała (pod głową), oś ciała z = 0, ogon w +X
                (długość osi DL = 54 j. jak GAS.dl × GAS.sc w grze; za końcem osi tylko zaokrąglenie ogona)
  gas_glowa     puszka głowy, kotwica = środek głowy
  gas_zuwaczki  żuwaczki, kotwica = zawias pod przodem głowy (gra kołysze je przy jedzeniu)
  gas_noga      jedna nóżka tułowia, kotwica = nasada (góra), nóżka w dół i lekko do przodu (gra obraca ją w kroku)
  gas_posuwka   jedna posuwka, kotwica = nasada (góra), stopa z haczykami na dole (gra stawia stopę na ziemi)
Tekstura ciała (barwy, pas, kropki, fałdy) z numpy na siatce UV rury (u wzdłuż ciała, v dookoła; v = 0 grzbiet, 0,25 bok przy kamerze).

Użycie: $BLENDER -b -t 2 -P gry/gra8/seed/blender/zestaw/gasienica.py -- --out <katalog> [--only cialo|glowa|...] [--samples 32]
        [--warianty <plik „nazwa<TAB>k=v,…”>] [--wariant k=v,…]
  Strojenie: --samples 12 (gęstość renderu RPX px/j. z pokrętła 'rpx', domyślnie 16); finał: --samples 48.
  Eksport: python3 gry/gra8/seed/blender/eksport.py <katalog> gry/gra8/seed/index.html (LANCZOS do px PX = 4, bez _z).
"""
import math, os, sys, json
import numpy as np
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import studio as ST

WARIANTY = ''
if '--warianty' in sys.argv:
    i = sys.argv.index('--warianty'); WARIANTY = sys.argv[i + 1]; del sys.argv[i:i + 2]
A = ST.argumenty()
PX = 4          # px na j. w grze (jak motyl); render gęściej (rpx) i LANCZOS w eksport.py
DL = 54.0       # długość osi ciała = GAS.dl × GAS.sc
CZESCI = ('cialo', 'glowa', 'zuwaczki', 'noga', 'posuwka')
P0 = {
    'r': 3.05,            # promień ciała (wzór: grubość 95 px na 840 px długości ciała → 54 j. × 95 / 840 / 2)
    'r_przod': 0.74,      # promień tuż za głową względem r (tułów węższy)
    'czolo': 0.0,         # runda 3: długość zaokrąglonego przodu ciała względem promienia pod głową (0 = dawny płaski koniec x = −0,6; >0: kopuła, pierwszy pierścień nachodzi na głowę)
    'r_ogon': 0.86,       # promień przy końcu względem r
    'falda': 0.015,       # głębokość poprzecznych fałd (część r), projektantka: bez wyraźnych pierścieni
    'n_seg': 12,          # liczba fałd (segmentów) na długości
    'grzbiet': '#cfe06a', 'bok': '#9cc83a', 'brzuch': '#8e9d1c',   # barwy tekstury (sRGB) od grzbietu do brzucha
    'pas': '#f2df52', 'pas_v': 0.185, 'pas_sz': 0.02,             # żółty pas: położenie dookoła (v, 0 = grzbiet, 0,25 = bok) i szerokość
    'pas_jas': '#fbf3a6',                                            # jaśniejszy środek pasa
    'kropka': '#1a1a0c', 'kropka_r': 0.2, 'kropki_n': 2.2,          # czarne kropki (promień w j., ile na segment)
    'jas': 0.75, 'jas_cz': 0.62, 'jas_pas': 0.95, 'rough': 0.55, 'spec': 0.15, 'sss': 0.10, 'coat': 0.06,   # etap B: mniej połysku (plastikowa rura), cienki mokry blik z warstwy coat
    'glowa': '#a8701c', 'glowa_ciem': '#7a3e0c', 'glowa_r': 2.35, 'g_rough': 0.4, 'kolnierz': '#d6d468',
    'noga': '#97b23a', 'pazur': '#f09030', 'pazur_z': 0.32, 'noga_dl': 3.9, 'fald_ciem': 0.08,
    'posuwka': '#86a636',   # ciemniejsza niż dawniej (#9fbe3c): jasna posuwka odstawała od ciała jak osobny klocek
    'haczyki': '#5a4a1c', 'posuwka_dl': 3.9,
    'rpx': 16,            # gęstość renderu (px na j.)
    # pokrętła liczbowe do strojenia (23.11; barwy hex zostają bazą): odcień ku żółtemu, nasycenie i jasność ciała, głowy, grubość nóżek i posuwek
    'c_zolc': 0.0,        # przesunięcie odcienia ciała ku żółtemu (w stopniach HSV, + = cieplej)
    'c_grzb': 0.0,        # dodatkowe przesunięcie odcienia samego grzbietu ku zieleni (°)
    'c_nas': 1.0,         # mnożnik nasycenia barw ciała (grzbiet, bok, brzuch)
    'b_odc': 0.0, 'b_jas': 1.0,   # brzuch: przesunięcie odcienia ku zieleni (°) i mnożnik jasności
    'g_odc': 0.0, 'g_nas': 1.0, 'g_jas': 1.0, 'gc_nas': 1.0, 'gc_jas': 1.0,   # głowa: przesunięcie odcienia (°), nasycenie, jasność; gc_*: dodatkowo ciemny spód głowy (cień ciepły, nie szary)
    'noga_r': 1.0, 'posuwka_r': 1.0,            # mnożnik promieni nóżki i posuwki
    'noga_jas': 1.0, 'posuwka_jas': 1.0,        # runda 3 (23.11 w nocy): jasność nóżki i posuwki (wzór: nóżki jasne, prawie w kolorze ciała)
    # etap B (23.11, luki krytyka r1: gasienica-LUKI-r1.md 1, 4–7)
    'g_coat': 0.1, 'g_spec': 0.3, 'g_os': (0.95, 0.75, 0.9), 'g_poch': -30.0, 'g_oczka': 0.1, 'g_szew': 0.035, 'g_warga': 1.0,   # g_oczka: promień przyoczek (× glowa_r, 0 = brak), g_szew: ciemny szew czołowy (Y), g_warga: skala ciemnego aparatu gębowego
    # głowa: matowa puszka zamiast lśniącego koralika, spłaszczona, twarzą w dół
    'g_szum': 0.35, 'g_szum_s': 5.0,             # głowa: drobna faktura puszki (szum proceduralny: mnożnik barwy ±g_szum, skala w 1/j.)
    'kolnierz_s': 0.35, 'fald_brz': 1.0, 'grz_nas': 1.0, 'pas_nas': 1.0, 'pos_gora': 1.0, 'pas_obw': 0.0, 'pas_obw_sz': 0.07,                          # rozjaśnienie kołnierza za głową (dawniej 0,7: obrysowywał głowę jak osobną kulkę)
    'fald_p': 1.0,                               # profil segmentu: sin(π f)^(2 fald_p); 1 = szeroki cos² (wypukły segment), dawniej wąski gauss 0,07 okresu
    'fald_mid': 0.25,                            # płytka fałdka pośrodku segmentu (część głębokości)
    'grz_jas': 1.12,                             # grzbiet jaśniej (mnożnik barwy)
    'brzuch_cien': '#6d9a14', 'b_cien': 0.5,    # cień brzucha nasyconą zielenią (dawniej szarawy oliwkowy: musztarda)
    'kropki_los': 1.0, 'linia': 0.06,            # rozrzut kropek; ciemna linia nad pasem (dawniej 0,18: ciemny pas przy v 0,1 zamiast jasnego grzbietu wzoru)
    'b_nas': 1.25, 'bok_jas': 1.0, 'pod': 0.3, 'pod_kolor': '#a9c84a',               # nasycenie brzucha (wzór: C 51–68 aż do spodu), jasność boku                           # rozrzut kropek w poprzek (część pas_sz): bez regularnych rzędów
    'kolano': 38.0, 'noga_zw': 0.35, 'pazur_dl': 0.55,   # nóżka: kolano w 45% zgięte do przodu, zwężenie ku czubkowi, stożek pazurka (j.)
    'pos_poch': 35.0, 'pos_prof': (1.45, 0.95, 0.58, 0.45), 'podeszwa': 0.25,   # posuwka: mięsisty stożek odchylony do tyłu, ciemna podeszwa (j.)
    'pos_nas': 1.0,       # 24.11 (krytyk r2, luka 2): mnożnik nasycenia posuwki (w grze była blada, miętowa: C 44–50 wobec 54–55 we wzorze)
}
NAJ = {"kropka_r": 0.2721, "gc_nas": 1.15, "g_rough": 0.35, "c_zolc": 9, "c_nas": 1.012, "jas": 0.8299, "jas_pas": 0.95, "g_odc": 9, "g_nas": 1.9, "g_jas": 0.84, "gc_jas": 1.7, "r": 3.403, "b_odc": 0, "b_jas": 0.9006, "c_grzb": 13, "fald_ciem": 0.196, "falda": 0.1, "noga_jas": 0.95, "posuwka_dl": 2.57, "posuwka_jas": 1.111, "posuwka_r": 1.337, "czolo": 0.6113, "glowa_r": 2.85, "r_przod": 0.8211, "noga_r": 0.8101, "noga_dl": 2.099, "fald_brz": 0.5, "pos_prof": [1.6, 0.85, 0.42, 0.34], "glowa": "#d07a00", "glowa_ciem": "#8a4008", "g_spec": 0.2, "g_coat": 0.15, "pazur": "#d85a10", "pazur_z": 0.35, "pazur_dl": 0.5, "noga_zw": 0.5, "kolano": 35, "g_szum": 0.17, "grz_nas": 0.8172, "pas_nas": 1.4, "b_nas": 1.717, "b_cien": 0.5153, "linia": 0.1194, "pos_poch": 45, "pos_gora": 1.079, "grz_jas": 1.0, "pos_nas": 1.2, "podeszwa": 0.35}   # etap B 23.11: strojenie gasienica-b (Actions, 130 war.) + ręcznie r14–r17 (głowa: nasycenie, szczegół), w grze WYGLĄD B 11/15 (czerwone tylko B5 pazurki, B7 profil, B8b ×2)
# odrzucone 23.11 (blady żółty kij na szczudłach, uwagi koordynatora): {"jas_pas":0.8517,"posuwka_r":1.046,"kropka_r":0.2721,"r":3.556,"c_zolc":12.64,"c_nas":1.14,"jas":0.7681,"noga_r":1.295,"noga_dl":5.784,"g_nas":1.345,"glowa_r":2.835,"g_odc":7.422,"g_jas":0.8547,"gc_jas":1.984,"gc_nas":1.172,"g_rough":0.9936}
P = dict(P0); P.update(NAJ)


def war(tekst):
    t = (tekst or '').strip()
    if t.startswith('{'):
        return {k: v for k, v in json.loads(t).items() if not k.startswith('_')}
    out = {}
    for kv in (tekst or '').replace(';', ',').split(','):
        if '=' not in kv: continue
        k, v = kv.split('=', 1); k = k.strip(); v = v.strip()
        try: out[k] = float(v) if ('.' in v or 'e' in v.lower()) else int(v)
        except ValueError: out[k] = v
    return out


def hexrgb(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
def przestaw(h, odc=0.0, nas=1.0, jas=1.0):   # hex → hex po przesunięciu odcienia (°) i mnożnikach nasycenia i jasności (HSV)
    import colorsys
    r, g, b = hexrgb(h); H, S_, V = colorsys.rgb_to_hsv(r, g, b); H = (H + odc / 360) % 1; S_ = min(1, S_ * nas); V = min(1, V * jas)
    return '#%02x%02x%02x' % tuple(int(round(c * 255)) for c in colorsys.hsv_to_rgb(H, S_, V))


def zapisz_png(f, arr):
    import struct, zlib
    H, W = arr.shape[:2]
    d = (np.clip(arr, 0, 1) * 65535 + 0.5).astype('>u2').reshape(H, W * 4)
    raw = b''.join(b'\x00' + d[i].tobytes() for i in range(H))
    def blok(t, x): return struct.pack('>I', len(x)) + t + x + struct.pack('>I', zlib.crc32(t + x) & 0xffffffff)
    with open(f, 'wb') as o:
        o.write(b'\x89PNG\r\n\x1a\n' + blok(b'IHDR', struct.pack('>IIBBBBB', W, H, 16, 6, 0, 0, 0))
                + blok(b'IDAT', zlib.compress(raw, 6)) + blok(b'IEND', b''))


def obraz(nazwa, arr, kolor=True):
    if arr.ndim == 2: arr = np.dstack([arr, arr, arr, np.ones_like(arr)])
    kat = os.path.join(A.out, '_tekstury'); os.makedirs(kat, exist_ok=True); f = os.path.join(kat, nazwa + '.png')
    zapisz_png(f, arr[::-1])   # wiersz 0 obrazu = v = 1 w Blenderze
    im = bpy.data.images.load(f); im.colorspace_settings.name = 'sRGB' if kolor else 'Non-Color'; return im


def promien(x):
    """Promień ciała w punkcie osi x (0 = pod głową, DL = koniec osi)."""
    u = x / DL; r = P['r']
    s = lambda a, b, t: np.clip((t - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((t - a) / (b - a), 0, 1))
    return r * (P['r_przod'] + (1 - P['r_przod']) * s(0.0, 0.2, u)) * (1 - (1 - P['r_ogon']) * s(0.8, 1.0, u))


def faldy(x, mid=True):
    """0–1: rowek fałdy co DL / n_seg (szczyt przy f = 0,5), od ok. 0,1 do 0,95 długości. Etap B: szeroki profil sin(π f)^(2 fald_p) (wypukły segment
    jak wzór: ok. połowa okresu ciemniej) i płytka fałdka pośrodku segmentu; dawniej wąski gauss 0,07 okresu (kreski jak bambus)."""
    f = (x / DL * P['n_seg']) % 1; g = np.abs(np.sin(np.pi * f)) ** (2 * P['fald_p']) + (P['fald_mid'] if mid else 0.0) * np.exp(-(np.minimum(f, 1 - f) / 0.05) ** 2)
    return g * np.clip((x - 0.06 * DL) / (0.06 * DL), 0, 1) * np.clip((0.97 * DL - x) / (0.04 * DL), 0, 1)


def tekstura():
    """Barwa (U × V) i wysokość: u wzdłuż osi (0 = przód), v dookoła (0 grzbiet, 0,25 bok przy kamerze, 0,5 brzuch)."""
    NU, NV = 1536, 384; u = (np.arange(NU) + .5) / NU; v = (np.arange(NV) + .5) / NV
    U, V = np.meshgrid(u, v); x = U * (DL + P['r']) - 0.0
    vv = np.minimum(V, 1 - V)   # symetria: obie strony takie same
    g, b, z = (hexrgb(przestaw(P[k], -P['c_zolc'] + (P['c_grzb'] if k == 'grzbiet' else 0) + (P['b_odc'] if k == 'brzuch' else 0), P['c_nas'] * (P['b_nas'] if k == 'brzuch' else P['grz_nas'] if k == 'grzbiet' else 1.0),
                               P['b_jas'] if k == 'brzuch' else (P['bok_jas'] if k == 'bok' else 1.0))) for k in ('grzbiet', 'bok', 'brzuch'))   # b_odc, b_jas: ciemniejszy, zieleńszy brzuch (23.11 wieczorem: oliwkowy spód zlewał się z żółtozieloną kępą trawy)   # c_grzb: grzbiet zieleńszy od boku (wzór: góra boku h ok. 111°, pod pasem 104°)   # odcień zielony ~75°: minus = ku żółtemu (60°)
    g = np.clip(g * P['grz_jas'], 0, 1); bc = hexrgb(przestaw(P['brzuch_cien'], -P['c_zolc'], P['c_nas'])); z = z * (1 - P['b_cien']) + bc * P['b_cien']   # etap B: grzbiet jaśniej, cień brzucha nasyconą zielenią
    t1 = np.clip(vv / 0.2, 0, 1)[..., None]; t2 = np.clip((vv - 0.2) / 0.3, 0, 1)[..., None]
    kol = np.where(vv[..., None] < 0.2, g * (1 - t1) + b * t1, b * (1 - t2) + z * t2)
    rng = np.random.default_rng(7)
    kol = kol * (1 + 0.035 * (rng.standard_normal((NV, NU, 1)) * 0.5))   # drobna niejednorodność skóry
    # pas: miękki brzeg, jaśniejszy środek
    d = np.abs(vv - P['pas_v']) / P['pas_sz']; w = np.clip(1.4 - d, 0, 1)[..., None] * (x > 0.04 * DL)[..., None]
    w2 = np.clip(1 - d * 1.6, 0, 1)[..., None]
    kol = kol * P['jas']; pj = P['jas_pas']   # ciało przyciemnione pod światło studia, pas jasny (na wzorze świeci jak jasna linia)
    kol = kol * (1 - w) + hexrgb(przestaw(P['pas'], 0, P['pas_nas'])) * pj * w; kol = kol * (1 - 0.6 * w2) + hexrgb(P['pas_jas']) * pj * 0.6 * w2
    if P['pas_obw'] > 0:   # etap B (B7): blade, mniej nasycone pasma tuż nad i pod pasem (wzór: C 52–57 przy pasie, sam pas C 72)
        mo = (np.clip(1 - np.abs(vv - P['pas_v']) / P['pas_obw_sz'], 0, 1) * (1 - w[..., 0]))[..., None] * P['pas_obw']; sz_ = kol.mean(-1, keepdims=True)
        kol = kol * (1 - mo) + sz_ * mo
    dl_ = np.abs(vv - (P['pas_v'] - P['pas_sz'] * 2.2)) / (P['pas_sz'] * 0.6); kol = kol * (1 - P['linia'] * np.clip(1 - dl_, 0, 1)[..., None])   # ciemniejsza linia tuż nad pasem (wzór)
    # fałdy: ciemniejszy rowek
    fd = faldy(x)[..., None]; kol = kol * (1 - P['fald_ciem'] * fd)   # segment: szeroki cień ku fałdzie (etap B)
    kz = np.clip(1 - x / 3.0, 0, 1)[..., None] * P['kolnierz_s']; kol = kol * (1 - kz) + hexrgb(P['kolnierz']) * kz   # jaśniejszy kołnierz za głową (wzór)
    # kropki: przy górnym brzegu pasa (po jednej na segment), mniejsze pod pasem i rozsiane na boku
    obw = 2 * math.pi * P['r']
    kropki = []
    n = int(P['n_seg'])
    for i in range(n):
        xs = (i + 0.5) / n * DL * 0.95 + 0.03 * DL
        kl = lambda: rng.uniform(-1, 1) * P['pas_sz'] * P['kropki_los']   # etap B: rozbite regularne rzędy
        kropki.append((xs + rng.uniform(-1, 1), P['pas_v'] - P['pas_sz'] * 1.6 + kl(), P['kropka_r']))
        if rng.random() < P['kropki_n'] - 1: kropki.append((xs + rng.uniform(-1.8, 1.8), P['pas_v'] + P['pas_sz'] * 2.2 + kl(), P['kropka_r'] * 0.8))
        kropki.append((xs + rng.uniform(1.2, 2.4), P['pas_v'] - P['pas_sz'] * 1.4 + kl(), P['kropka_r'] * 0.8))
        if rng.random() < 0.6: kropki.append((xs + rng.uniform(-2, 2), rng.uniform(0.07, 0.15), P['kropka_r'] * 0.6))
    ciem = np.zeros((NV, NU))
    for (xs, vs, rr) in kropki:
        for vk in (vs, 1 - vs):
            dd = np.hypot(x - xs, (V - vk) * obw); ciem = np.maximum(ciem, np.clip(1.5 - dd / rr, 0, 1))
    kol = kol * (1 - ciem[..., None]) + hexrgb(P['kropka']) * ciem[..., None]
    kol = np.clip(kol, 0, 1)
    h = 0.5 - 0.5 * fd[..., 0] + 0.15 * ciem
    return np.dstack([kol, np.ones((NV, NU))]), h


def mat_tex(nazwa, rgba, h):
    m = bpy.data.materials.new(nazwa); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links
    bs = N['Principled BSDF']; uv = N.new('ShaderNodeTexCoord')
    t = N.new('ShaderNodeTexImage'); t.image = obraz(nazwa + '_kol', rgba); t.interpolation = 'Cubic'
    th = N.new('ShaderNodeTexImage'); th.image = obraz(nazwa + '_wys', h, kolor=False); th.interpolation = 'Cubic'
    Lk.new(uv.outputs['UV'], t.inputs['Vector']); Lk.new(uv.outputs['UV'], th.inputs['Vector'])
    Lk.new(t.outputs['Color'], bs.inputs['Base Color'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.5; bp.inputs['Distance'].default_value = 0.15
    Lk.new(th.outputs['Color'], bp.inputs['Height']); Lk.new(bp.outputs['Normal'], bs.inputs['Normal'])
    ustaw(bs, P['rough'], P['spec'], P['coat'], P['sss'])
    if 'Subsurface Radius' in bs.inputs: bs.inputs['Subsurface Radius'].default_value = (0.6, 0.9, 0.3)
    return m


def ustaw(bs, rough, spec, coat=0.0, sss=0.0):
    bs.inputs['Roughness'].default_value = rough
    for k, v in (('Specular IOR Level', spec), ('Coat Weight', coat), ('Coat Roughness', 0.3), ('Subsurface Weight', sss)):
        if k in bs.inputs: bs.inputs[k].default_value = v


def mat(nazwa, kolor, rough=0.5, spec=0.4, coat=0.0, kolor2=None, os_z=None, szum=None):
    """Materiał jednolity; kolor2 + os_z = (z0, z1) w 0–1 wysokości ramki obiektu: przejście barwy (nóżka: nasada zielona, pazur pomarańczowy)."""
    m = bpy.data.materials.new(nazwa); m.use_nodes = True; N = m.node_tree.nodes; Lk = m.node_tree.links; bs = N['Principled BSDF']
    J = P['jas_cz']; sr = lambda h: tuple(c * J for c in ST.srgb(h)[:3]) + (1.0,)   # przyciemnienie pod światło studia (jak 'jas' tekstury ciała)
    bs.inputs['Base Color'].default_value = sr(kolor); ustaw(bs, rough, spec, coat)
    if kolor2:
        tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); Lk.new(tc.outputs['Generated'], sep.inputs[0])   # 0–1 w ramce obiektu (dół = 0)
        mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = os_z[0]; mr.inputs['From Max'].default_value = os_z[1]
        Lk.new(sep.outputs['Z'], mr.inputs['Value'])
        r = N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = sr(kolor2); r.color_ramp.elements[1].color = sr(kolor)
        r.color_ramp.elements[0].position = 0.35; r.color_ramp.elements[1].position = 0.65
        Lk.new(mr.outputs['Result'], r.inputs['Fac']); Lk.new(r.outputs['Color'], bs.inputs['Base Color'])
    if szum and szum[0] > 0:   # etap B: drobna faktura (szum proceduralny w układzie obiektu): barwa × (1 ± szum[0]) i lekki relief
        tc2 = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = szum[1]; nz.inputs['Detail'].default_value = 4.0
        Lk.new(tc2.outputs['Object'], nz.inputs['Vector'])
        mr2 = N.new('ShaderNodeMapRange'); mr2.inputs['To Min'].default_value = 1 - szum[0]; mr2.inputs['To Max'].default_value = 1 + szum[0]; mr2.inputs['From Min'].default_value = 0.3; mr2.inputs['From Max'].default_value = 0.7
        Lk.new(nz.outputs['Fac'], mr2.inputs['Value'])
        mu = N.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs['Factor'].default_value = 1.0
        zr = bs.inputs['Base Color'].links[0].from_socket if bs.inputs['Base Color'].is_linked else None
        if zr is not None: Lk.new(zr, mu.inputs[6])
        else: mu.inputs[6].default_value = bs.inputs['Base Color'].default_value
        Lk.new(mr2.outputs['Result'], mu.inputs[7]); Lk.new(mu.outputs[2], bs.inputs['Base Color'])
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.35; bp.inputs['Distance'].default_value = 0.08
        Lk.new(nz.outputs['Fac'], bp.inputs['Height']); Lk.new(bp.outputs['Normal'], bs.inputs['Normal'])
    return m


def obiekt(nazwa, V, F, UV=None):
    me = bpy.data.meshes.new(nazwa); me.from_pydata(V, [], F); me.update()
    if UV is not None:
        uvl = me.uv_layers.new(name='UV')
        for poly in me.polygons:
            for li in poly.loop_indices: uvl.data[li].uv = UV[me.loops[li].vertex_index]
    for poly in me.polygons: poly.use_smooth = True
    o = bpy.data.objects.new(nazwa, me); bpy.context.scene.collection.objects.link(o); return o


def cialo():
    """Rura wzdłuż +X od x = −0,6 (pod głową) do DL + zaokrąglenie ogona; przekrój kołowy z fałdami."""
    NUu, NVv = 360, 64; V = []; F = []; UV = []
    x0, x1 = (-max(0.6, P['czolo'] * promien(0.0)) if P['czolo'] else -0.6), DL + promien(DL) * 0.95
    for i in range(NUu + 1):
        t = i / NUu; x = x0 + (x1 - x0) * t
        r0 = promien(min(x, DL)); fx = P['falda'] * faldy(x, mid=False); r = r0 * (1 - fx)   # bryła: wypukły segment bez fałdki pośrodku (ta tylko w barwie)
        if x > DL: r *= math.sqrt(max(0.0, 1 - ((x - DL) / (x1 - DL)) ** 2))   # zaokrąglony koniec
        if x < 0: r *= math.sqrt(max(0.0, 1 - (x / x0) ** 2 * (1.0 if P['czolo'] else 0.6)))   # czolo: przód domknięty kopułą jak ogon
        for j in range(NVv):
            fi = j / NVv * 2 * math.pi   # 0 = grzbiet (+Z), π/2 = do kamery (−Y)
            rj = r0 * (1 - fx * (P['fald_brz'] + (1 - P['fald_brz']) * (1 + math.cos(fi)) / 2)) * (r / max(r0 * (1 - fx), 1e-9))   # etap B: fałdy głębsze na grzbiecie niż na brzuchu (fald_brz; sylwetka wzoru), końce jak r
            V.append((x, -rj * math.sin(fi), rj * math.cos(fi))); UV.append(((x + 0.0) / (DL + P['r']), j / NVv))
    for i in range(NUu):
        for j in range(NVv):
            a = i * NVv + j; b = i * NVv + (j + 1) % NVv; F.append((a, b, b + NVv, a + NVv))
    # UV bez szwu: ostatnia kolumna v = 1 dzieli wierzchołki z v = 0; szew na brzuchu (v = 0,5 to brzuch… szew na grzbiecie) jest po drugiej stronie niewidoczny
    o = obiekt('cialo', V, F, UV); rgba, h = tekstura(); o.data.materials.append(mat_tex('cialo', rgba, h)); return o


def kula(nazwa, c, r, m, seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, location=c); o = bpy.context.object; o.name = nazwa
    o.scale = r; bpy.ops.object.shade_smooth(); o.data.materials.append(m); return o


def rurka(nazwa, pkt, prom, m):
    """Krzywa z promieniem w punktach (nóżki, żuwaczki)."""
    cu = bpy.data.curves.new(nazwa, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 1.0; cu.bevel_resolution = 4; cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(len(pkt) - 1)
    for p, (x, y, z), rr in zip(sp.points, pkt, prom): p.co = (x, y, z, 1); p.radius = rr
    o = bpy.data.objects.new(nazwa, cu); bpy.context.scene.collection.objects.link(o); o.data.materials.append(m); return o


def glowa():
    gr = P['glowa_r']
    m = mat('glowa', przestaw(P['glowa'], P['g_odc'], P['g_nas'], P['g_jas']), P['g_rough'], P['g_spec'], P['g_coat'], szum=(P['g_szum'], P['g_szum_s']), kolor2=przestaw(przestaw(P['glowa_ciem'], P['g_odc'], P['g_nas'], P['g_jas']), 0, P['gc_nas'], P['gc_jas']), os_z=(0.0, 0.62))
    sx, sy, sz = P['g_os']; o = kula('glowa', (0, 0, 0), (gr * sx, gr * sy, gr * sz), m, 48); o.rotation_euler = (0, math.radians(P['g_poch']), 0)
    wg = P['g_warga']; w = kula('warga', (-gr * 0.55, -gr * 0.2, -gr * 0.72), (gr * 0.26 * wg, gr * 0.36 * wg, gr * 0.17 * wg), mat('warga', '#5a2e0a', 0.5, 0.3), 24)   # ciemny aparat gębowy z przodu u dołu
    rot = lambda v: Vector(v) @ o.rotation_euler.to_matrix().transposed()   # punkt elipsoidy głowy po obrocie
    pow_ = lambda th, ph, k=0.97: tuple(rot((gr * sx * k * math.cos(ph) * math.cos(th), gr * sy * k * math.cos(ph) * math.sin(th), gr * sz * k * math.sin(ph))))   # th: kąt w poziomie od +X, ph: wysokość
    cz = [o, w]
    if P['g_oczka'] > 0:   # etap B (luka 1, „gładka piłka”): przyoczka (stemmata) półkolem z boku u dołu przodu, jak u prawdziwych gąsienic: ciemne, lśniące
        mo = mat('oczko', '#1a0f06', 0.2, 0.7, 0.5)
        for i, (th, ph) in enumerate([(-2.35, -0.05), (-2.55, -0.2), (-2.75, -0.3), (-2.2, -0.25)]):
            cz.append(kula('oczko%d' % i, pow_(th, ph, 0.93), (gr * P['g_oczka'],) * 3, mo, 12))
    if P['g_szew'] > 0:   # szew czołowy w kształcie odwróconego Y (ciemna bruzda na płytce czołowej)
        ms = mat('szew', '#4a2408', 0.6, 0.2); r_ = gr * P['g_szew']
        cz.append(rurka('szew0', [pow_(-1.6, 1.2, 1.0), pow_(-2.2, 0.75, 1.0), pow_(-2.75, 0.45, 1.0)], [r_, r_, r_], ms))
        cz.append(rurka('szew1', [pow_(-2.75, 0.45, 1.0), pow_(-3.0, 0.0, 1.0)], [r_, r_ * 0.8], ms))
        cz.append(rurka('szew2', [pow_(-2.75, 0.45, 1.0), pow_(-2.6, 0.0, 1.0), pow_(-2.45, -0.35, 1.0)], [r_, r_, r_ * 0.8], ms))
    return cz


def zuwaczki():
    m = mat('zuw', '#6a3a10', 0.35, 0.5)
    return [rurka('zuw%d' % k, [(0, -0.2 + k * 0.4, 0), (-0.35, -0.2 + k * 0.4, -0.45), (-0.3, -0.1 + k * 0.2, -0.85)], [0.32, 0.22, 0.06], m) for k in (0, 1)]


def noga():   # runda 3: wzór ma 3 cienkie, krótkie, jasne nóżki z małym pazurkiem (dawny stożek od grubej nasady do szpica wyglądał jak grzebień)
    # etap B (luka 5, „grzebień kołków”): udo prawie pionowe do kolana w 45% długości, goleń zgięta do przodu (−X) o 'kolano', zwężenie ku czubkowi, pomarańczowy stożek pazurka
    d = P['noga_dl']; r = P['noga_r']; m = mat('noga', przestaw(P['noga'], -P['c_zolc'], P['c_nas'], P['noga_jas']), 0.45, 0.4, kolor2=P['pazur'], os_z=(0.0, P['pazur_z']))   # goleń ku pazurkowi pomarańczowa (wzór)
    k = math.radians(P['kolano']); kx, kz = -0.08, -d * 0.45; ex, ez = kx - math.sin(k) * d * 0.55, kz - math.cos(k) * d * 0.55; zw = P['noga_zw']
    gol = [(kx + (ex - kx) * t, 0, kz + (ez - kz) * t) for t in (0.5, 1.0)]
    o = rurka('noga', [(0, 0, 0.3), (-0.03, 0, kz * 0.5), (kx, 0, kz)] + gol, [x * r for x in (0.62, 0.56, 0.5, 0.5 * (1 + zw) / 2 + 0.05, 0.62 * zw)], m)
    pl = P['pazur_dl']; px_, pz_ = ex - math.sin(k + 0.25) * pl, ez - math.cos(k + 0.25) * pl
    pz = rurka('pazur', [(ex + math.sin(k) * 0.05, 0, ez + math.cos(k) * 0.05), ((ex + px_) / 2, 0, (ez + pz_) / 2), (px_, 0, pz_)], [0.62 * zw * r * 1.05, 0.62 * zw * r * 0.6, 0.03], mat('pazur', P['pazur'], 0.4, 0.4))
    return [o, pz]


def posuwka():   # runda 3: krępa, prawie walec, w kolorze ciała, z ciemną podeszwą (wzór: grube posuwki stoją na ziemi na końcu ciała)
    # etap B (luka 6, „klocki Lego”): mięsisty stożek odchylony do tyłu (+X, ku ogonowi) o 'pos_poch', ciemna podeszwa
    d = P['posuwka_dl']; r = P['posuwka_r']; m = mat('posuwka', przestaw(P['posuwka'], -P['c_zolc'], P['c_nas'] * P['pos_nas'], P['posuwka_jas']), 0.5, 0.25)
    k = math.radians(P['pos_poch']); pk = lambda t: (math.sin(k) * d * t, 0, 0.3 - t * (0.3 + d * math.cos(k)))   # od nasady (z 0,3) do stopy (z −d·cos k)
    o = rurka('posuwka', [(0, 0, 1.2)] + [pk(t) for t in (0.0, 0.45, 0.8, 1.0)], [x * r for x in (P['pos_prof'][0] * P['pos_gora'],) * 2 + tuple(P['pos_prof'][1:])], m)   # pionowy początek (schowany w ciele): poziomy wierzch zamiast skośnej pokrywy
    sx, _, sz = pk(1.0); rp = P['pos_prof'][3] * r * 1.05   # 24.11: spód podeszwy zawsze na z sz − 0,30 (grubsza podeszwa rośnie w górę, stopa w grze stoi tam, gdzie stała)
    st = kula('stopa', (sx + math.sin(k) * 0.05, 0, sz - 0.30 + P['podeszwa']), (rp, rp, P['podeszwa']), mat('stopa', P['haczyki'], 0.6, 0.2), 24); st.rotation_euler = (0, -k, 0)
    return [o, st]


RAMY = {   # część: (budowa, środek kadru, szer., wys., kotwica)
    'cialo': (cialo, lambda: (DL / 2, 0, 0), lambda: DL + 2 * P['r'] + 1, lambda: 2 * P['r'] + 1, (0, 0, 0)),
    'glowa': (glowa, lambda: (0, 0, 0), lambda: 2 * P['glowa_r'] + 0.8, lambda: 2 * P['glowa_r'] + 0.8, (0, 0, 0)),
    'zuwaczki': (zuwaczki, lambda: (-0.2, 0, -0.45), lambda: 1.6, lambda: 1.6, (0, 0, 0)),
    'noga': (noga, lambda: (-0.7, 0, -P['noga_dl'] / 2 - 0.2), lambda: 3.0, lambda: P['noga_dl'] + 1.6, (0, 0, 0)),
    'posuwka': (posuwka, lambda: (0.5 + math.sin(math.radians(P['pos_poch'])) * P['posuwka_dl'] / 2, 0, -P['posuwka_dl'] / 2 + 0.6), lambda: 2.8 * P['posuwka_r'] + 2.0 + math.sin(math.radians(P['pos_poch'])) * P['posuwka_dl'], lambda: P['posuwka_dl'] + 3.0, (0, 0, 0)),   # kadr rośnie z pochyleniem (stopa nie ucięta)
}


def jeden(w):
    P.clear(); P.update(P0); P.update(NAJ); P.update(war(w))
    for cz in CZESCI:
        if A.only and cz not in A.only.split(','): continue
        ST.scena(A); ST.swiatla()
        if P['pod'] > 0 and cz == 'cialo': ST._swiatlo('pod', 'SUN', (160, 0, 0), P['pod_kolor'], P['pod'] * ST.SLONCE_SILA, 40)   # etap B (luka 7): zielone światło z dołu, brzuch nasycony jak wzór, nie szary cień
        bud, sr, sz, wy, kot = RAMY[cz]; bud()
        cel0 = A.cel; A.cel = int(round(max(sz(), wy()) * P['rpx']))
        ST.kamera_bok(sr(), sz(), wy(), PX, A); ST.render(A, 'gas_' + cz, kot, PX); A.cel = cel0


if WARIANTY:
    b0 = A.out
    for wiersz in open(WARIANTY).read().splitlines():
        if not wiersz.strip(): continue
        nazwa, w = (wiersz.split('\t') + [''])[:2]; A.out = os.path.join(b0, nazwa); os.makedirs(A.out, exist_ok=True)
        open(os.path.join(A.out, 'wariant.txt'), 'w').write(w + '\n'); jeden(w)
    A.out = b0
else:
    if A.wariant.strip(): open(os.path.join(A.out, 'wariant.txt'), 'w').write(A.wariant + '\n')
    jeden(A.wariant)
