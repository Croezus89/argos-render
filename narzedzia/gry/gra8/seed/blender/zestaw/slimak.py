# -*- coding: utf-8 -*-
"""ślimak ze spadochronem (23.11.2026, etap A, karta `studio/krytyk/seed-pilot/slimak-KARTA.md`; zastępuje rysunek kodem w drawSlimak).

Wzory projektantki (tylko wzór, ani piksela w grze): wzór (na ziemi) i `…-wzor-slimak-spadochron.jpg` (opad):
brązowa muszla w jasne i ciemne pasy z wyraźną spiralą i ciemną wargą, miodowe ciało z drobną łuską i jaśniejszą stopą, dwie długie czułki
z czarnymi błyszczącymi oczkami, dwie krótkie przy pyszczku, łagodny uśmiech; w opadzie skórzany pas z mosiężną klamrą i kółkiem na muszli,
czasza w barwach tęczy (pięć barw, płótno ze szwami, brzeg w łuki z węzełkami), linki zbiegają się w kółku.
Części osobno pod ruch w grze (kolejność rysowania): `slimak_czasza` (kotwica: kółko), linki rysuje kod (punkty w slimak_geo.json),
`slimak_czulek_d` (dalsza czułka, kotwica: podstawa), `slimak_cialo` (z głową, pyszczkiem i dolnymi czułkami), `slimak_muszla`, `slimak_pas`
(pas, klamra, kółko; tylko w opadzie), `slimak_czulek_b` (bliższa czułka). Wszystkie z jednej kamery, kotwica = środek długości przy spodzie stopy
(0, 0, 0), więc złożone w (0, 0) dają cały obraz; czułki i czasza mają kotwicę w punkcie obrotu (współrzędne w slimak_geo.json, j. gry, y w dół).
Układ: 1 j. Blendera = 1 j. gry (przed SLIMAK.sc); kamera patrzy w +Y; Z w górę; głowa w +X (gra: głowa w +x przy dir = 1). Długość ślimaka 38 j.
Bramka: `python3 -I studio/krytyk/seed-pilot/slimak/bramka-slimak.py <out>` (tor Chromium jak w grze).

Użycie: $BLENDER -b -t 2 -P gry/gra8/seed/blender/zestaw/slimak.py -- --out <katalog> [--only cialo,muszla,…] [--cel 520] [--samples 32]
        [--warianty <plik „nazwa<TAB>k=v,…”>] [--wariant k=v,…]
  Strojenie: --cel 300 --samples 12; finał: --cel 520 --samples 32 (eksport: LANCZOS do px 5, bez _z).
"""
import math, os, sys, json
import numpy as np
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import studio as ST

WARIANTY = ''
if '--warianty' in sys.argv:   # plik wariantów (strojenie lokalne); ST.argumenty go nie zna
    i = sys.argv.index('--warianty'); WARIANTY = sys.argv[i + 1]; del sys.argv[i:i + 2]
A = ST.argumenty()
PX = 5
CZESCI = ['slimak_czasza', 'slimak_czulek_d', 'slimak_cialo', 'slimak_muszla', 'slimak_pas', 'slimak_czulek_b']
# pokrętła (strojenie): barwy w sRGB, reszta mnożniki
P0 = {
    'm_jasny': '#c88a4e', 'm_ciemny': '#7d3f14', 'm_wierzch': '#a8743f', 'warga': '#3a1c0d', 'pasy': 1.0, 'pasy_n': 7.0, 'spirala': 1.0, 'skret': 1,
    'm_bump': 0.6, 'm_rough': 0.36, 'm_nas': 1.4, 'm_nas_j': 0.7, 'oko_rough': 0.12, 'oko_spec': 0.9, 'm_jas': 0.88,
    'cialo': '#bd8c4e', 'stopa': '#f3d6a6', 'grzbiet': '#ae8049', 'luska': 0.8, 'luska_skala': 1.8, 'luska_szew': 0.25, 'c_nas': 1.3, 'c_bump': 0.6, 'c_rough': 0.38, 'c_jas': 1.0,
    'oko': '#0b0705', 'usta': '#4a2412',
    'skora': '#4a2612', 'pas_szer': 1.55, 'oko_r': 1.25, 'mosiadz': '#d6aa45', 'klamra_metal': 0.7,
    'cz_R': '#d9342b', 'cz_O': '#f08a24', 'cz_Y': '#f5cf33', 'cz_G': '#68ad3a', 'cz_B': '#2f8fd2', 'cz_jas': 1.0, 'szew': 0.35,
    'czulki': 1.0,
    'sp_x': -8.0, 'sp_z': 12.0, 'sp_W': 1.8, 'sp_b': 0.1, 'sp_bt': 0.4, 'sp_end': -32.0, 'sp_k': 0.40, 'sp_tur': 3.0, 'sp_E': 1.6, 'sp_hel': 3.0, 'sp_ztop': 22.0,
    # runda 3 (23.11, druga uwaga koordynatora): połysk (lakier), smugi wzrostu w poprzek zwoju, muszla odchylona i szersza, warga nachodzi na ciało,
    # pełniejsza głowa i grubsza nasada szyi; domyślne = stan po rundzie E (bez zmian wyglądu)
    'blysk': 0.0, 'blysk_kat': 8.0, 'blysk_az': 35.0, 'blysk_el': 70.0,
    'odbl_cieply': 0.0, 'odbl_kolor': '#fff0d4', 'blysk_cieply': 0.0, 'oko_bulwa': 0.0, 'oko_male': 0.85, 'oko_wys': 0.4, 'wyp_glossy': 1.0, 'linie': 1.0, 'm_tint': 0.0, 'm_tint_kolor': '#e09050',   # runda 4 (23.11): ciepłe odbicia, oczko w bulwie czułka
    'c_coat': 0.0, 'c_coat_r': 0.15, 'c_sheen': 0.15, 'm_coat': 0.0, 'm_coat_r': 0.1, 'smugi': 0.0, 'smugi_n': 12.0, 'sp_zakl': 1.08, 'm_przyrost': 0.0, 'm_przyrost_n': 45.0, 'm_szew_h': 1.0, 'czulek_r': 1.0, 'm_dol': 0.0,
    'sp_rot': 0.0, 'sp_sx': 1.0, 'warga_f': 0.0, 'glowa': 1.0, 'szyja_r': 1.0, 'c_h': 0.0, 'sp_dx': 0.0, 'sp_dz': 0.0,
    # etap B (23.11, luki krytyka r1, studio/krytyk/seed-pilot/slimak-LUKI-r1.md); domyślne = stan etapu A
    'cien_muszli': 1.0, 'szyja_g': 1.0, 'kol': 0.0, 'ogon_x': -18.2, 'czolo_rx': 1.0, 'kol_x': 6.0, 'kol_z': 9.5, 'kol_rx': 2.8, 'kol_rz': 3.2, 'm_ciem_j': 1.0, 'cz_nas': 1.0, 'skl_g': 200.0, 'skl_gx': -0.5, 'skl_gy': 0.3, 'skl_f': 26, 'skl_rx': -9.0, 'skl_ry': 4.0, 'skl_air': 5.0, 'skl_bend': 0.05, 'skl_n': 12, 'skl_dt': 0.06, 'skl_comp': 15.0, 'garb_z': 5.2, 'garb_rx': 10.5, 'garb_rz': 3.6, 'plaszcz': 0.0, 'plaszcz_x': 2.0, 'plaszcz_z': 7.5, 'plaszcz_rx': 6.5, 'plaszcz_rz': 4.5,
    'szyja_s': 0.0, 'stopa_klin': 0.0, 'c_spec': 0.55, 'usta_r': 0.12,
    'g_jas': 1.0, 'g_nas': 1.0, 'g_x0': 4.0, 'g_x1': 8.0, 'g_zt': 10.0, 'g_spec': 1.0, 'l_gora': 1.0, 'l_z0': 7.0, 'l_z1': 11.0,   # etap B 23.11 (K13L/K13C): ciemniejszy, nasycony przód ciała i dół szyi (1,0 = bez zmian)
    'cz_ev': 0.0, 'cz_sheen': 0.3, 'cz_spec': 0.25, 'bil': 0.055, 'szew_w': 0.03, 'splot': 0.0, 'splot_skala': 0.0204, 'przeszycie': 0.0, 'cz_rough': 0.75,
    'c_sss': 0.0, 'c_sss_r': 0.6, 'l_kol': 1.0,   # 24.11 nowa metoda (projektantka odrzuciła ślimaka): skóra z podpowierzchniowym rozproszeniem, łuska tylko wypukłością (l_kol: udział spoin w barwie)
    'forma': 1, 'guzki': 0.0, 'usta_dx': 0.0, 'usta_dz': 0.0, 'pepek_uv': 0, 'm_spod': 0.0,   # 24.11 ostatnie przejście (wzór); domyślne = r2
    'pas_f1': 2.6, 'klamra_z': 12.5, 'obw': 0.0, 'obw_el': 35.0, 'obw_az': 180.0, 'obw_kat': 6.0,
}
NAJ = {'oko_spec': 0.2265, 'oko_r': 1.46, 'oko_rough': 0.2735, 'm_rough': 0.4429}   # runda B 23.11 (oczka zielone)
NAJ.update({'sp_b': 0.1, 'sp_bt': 0.4, 'm_bump': 0.7373, 'sp_x': -8.628, 'sp_z': 11.49, 'sp_W': 1.798, 'sp_k': 0.3957, 'sp_end': -23, 'sp_hel': 1.71,
            'sp_E': 1.435, 'm_nas': 1.197, 'm_nas_j': 0.7912, 'm_jas': 0.9105, 'pasy': 1.012, 'spirala': 1.168, 'luska': 0.7427, 'luska_skala': 1.307,
            'luska_szew': 0.2585, 'c_nas': 1.262, 'c_jas': 0.8799, 'c_bump': 0.3349})   # runda E 23.11 (wersja 7fa08e6f)
NAJ.update({"sp_W": 2.071, "sp_b": 0.313, "sp_bt": 0.522, "sp_dx": 2.969, "sp_dz": -2.045, "sp_x": -10.27, "sp_k": 0.363, "m_rough": 0.3, "c_sheen": 0.03, "c_coat": 1.0,
            "smugi_n": 40.0, "szyja_r": 1.1, "sp_ztop": 22.85, "m_jas": 0.936, "pasy": 1.637, "m_coat_r": 0.1271, "c_h": 0.0, "glowa": 1.028, "sp_end": 14.0, "warga_f": 0.1499,
            "sp_sx": 0.8677, "sp_z": 12.13, "sp_rot": 5.0, "oko_spec": 0.1112, "blysk_el": 50.0, "blysk_az": 72.0, "luska_szew": 0.3143, "blysk": 31, "blysk_kat": 11,
            "c_bump": 0.2921, "c_coat_r": 0.309, "c_rough": 0.2887, "luska_skala": 1.05, "odbl_cieply": 1.0, "blysk_cieply": 1.0, "oko_bulwa": 1.2, "oko_male": 0.95,
            "wyp_glossy": 0, "odbl_kolor": "#fff0d4", "c_jas": 0.851, "c_nas": 1.389, "linie": 0.4068, "luska": 0.4737, "m_coat": 0.08916, "m_nas": 1.252, "m_nas_j": 0.655,
            "m_tint": 0.7367, "oko_wys": 0.3916, "smugi": 0.09239})   # runda L 23.11: wariant 8fe32a6f w grze po etapie A
NAJ_A = dict(NAJ)
# etap B (luki krytyka r1): punkt wyjścia strojenia (propozycje krytyka, potem strojenie na Actions)
NAJ.update({'cien_muszli': 0.0, 'garb_z': 6.0, 'garb_rx': 11.0, 'garb_rz': 4.6, 'plaszcz': 1.0, 'warga_f': 0.3, 'szyja_s': 1.0, 'stopa_klin': 1.0, 'c_spec': 0.4,
            'c_rough': 0.48, 'usta_r': 0.2, 'oko_bulwa': 0.0, 'oko_r': 1.6, 'oko_spec': 0.9, 'oko_rough': 0.12, 'glowa': 1.35,
            'cz_ev': -1.0, 'cz_sheen': 0.05, 'cz_spec': 0.15, 'bil': 0.14, 'szew_w': 0.05, 'szew': 0.6, 'splot': 0.25, 'przeszycie': 1.0,
            'pas_f1': 3.05, 'klamra_z': 15.0, 'm_jas': 0.79, 'm_ciemny': '#5e2c0e', 'obw': 6.0, 'kol': 1.0})
P = dict(P0)


def war(tekst):
    t = (tekst or '').strip()
    if t.startswith('{'):   # GitHub Actions (render.yml) podaje wariant jako JSON; klucze z „_” to dane strojenia
        return {k: v for k, v in json.loads(t).items() if not k.startswith('_')}
    out = {}
    for kv in (tekst or '').replace(';', ',').split(','):
        if '=' not in kv: continue
        k, v = kv.split('=', 1); k = k.strip(); v = v.strip()
        try: out[k] = float(v) if ('.' in v or 'e' in v.lower()) else int(v)
        except ValueError: out[k] = v
    return out


def zapisz_png(f, arr):
    """PNG RGBA 16 bit wprost z tablicy 0–1."""
    import struct, zlib
    H, W = arr.shape[:2]
    d = (np.clip(arr, 0, 1) * 65535 + 0.5).astype('>u2').reshape(H, W * 4)
    raw = b''.join(b'\x00' + d[i].tobytes() for i in range(H))
    def blok(t, x): return struct.pack('>I', len(x)) + t + x + struct.pack('>I', zlib.crc32(t + x) & 0xffffffff)
    with open(f, 'wb') as o:
        o.write(b'\x89PNG\r\n\x1a\n' + blok(b'IHDR', struct.pack('>IIBBBBB', W, H, 16, 6, 0, 0, 0))
                + blok(b'IDAT', zlib.compress(raw, 6)) + blok(b'IEND', b''))


def obraz(nazwa, arr, kolor=True):
    """Obraz Blendera z tablicy (H×W×3|4 albo H×W, 0–1, wiersz 0 = góra) przez plik PNG w <out>/_tekstury."""
    if arr.ndim == 2: arr = np.dstack([arr, arr, arr])
    if arr.shape[2] == 3: arr = np.dstack([arr, np.ones(arr.shape[:2])])
    kat = os.path.join(A.out, '_tekstury'); os.makedirs(kat, exist_ok=True); f = os.path.join(kat, nazwa + '.png')
    zapisz_png(f, arr)
    im = bpy.data.images.load(f); im.colorspace_settings.name = 'sRGB' if kolor else 'Non-Color'; return im


def rgb(h, j=1.0):   # sRGB 0–1 (do tekstur)
    h = h.lstrip('#'); return np.array([min(1.0, int(h[i:i + 2], 16) / 255 * j) for i in (0, 2, 4)])


def szum(X, Z, skala, ziarno, n=7):
    """Gładki szum z sum sinusów o losowych kierunkach (bez zależności); wartości ok. −1…1."""
    r = np.random.default_rng(ziarno); s = np.zeros_like(X)
    for k in range(n):
        a = r.uniform(0, math.pi); f = skala * r.uniform(0.6, 1.6); s += np.sin((np.cos(a) * X + np.sin(a) * Z) * f + r.uniform(0, 6.3))
    return s / math.sqrt(n / 2)


def bsdf(nazwa, kolor, rough=0.5, spec=0.5, metal=0.0, sheen=0.0, coat=0.0, coat_r=0.1):
    m = bpy.data.materials.new(nazwa); m.use_nodes = True; N = m.node_tree.nodes; bs = N['Principled BSDF']
    bs.inputs['Base Color'].default_value = ST.srgb(kolor) if isinstance(kolor, str) else kolor
    bs.inputs['Roughness'].default_value = rough; bs.inputs['Metallic'].default_value = metal
    if 'Specular IOR Level' in bs.inputs: bs.inputs['Specular IOR Level'].default_value = spec
    if sheen and 'Sheen Weight' in bs.inputs: bs.inputs['Sheen Weight'].default_value = sheen
    if coat and 'Coat Weight' in bs.inputs: bs.inputs['Coat Weight'].default_value = coat; bs.inputs['Coat Roughness'].default_value = coat_r
    return m


def wezel(m, typ, **kw):
    n = m.node_tree.nodes.new(typ)
    for k, v in kw.items(): setattr(n, k, v)
    return n


def lacz(m, a, b): m.node_tree.links.new(a, b)


def obiekt(nazwa, bm, mat=None, gladko=True):
    me = bpy.data.meshes.new(nazwa); bm.to_mesh(me); bm.free()
    if gladko: me.shade_smooth()
    o = bpy.data.objects.new(nazwa, me); bpy.context.scene.collection.objects.link(o)
    if mat: me.materials.append(mat)
    return o


def zastosuj(o, *mods):
    """Modyfikatory (lista (typ, {ustawienia})) wypalone w nową siatkę obiektu."""
    for i, (typ, kw) in enumerate(mods):
        md = o.modifiers.new('m%d' % i, typ)
        for k, v in kw.items(): setattr(md, k, v)
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear(); stary = o.data; o.data = me; bpy.data.meshes.remove(stary); return o


def elipsoidy(bm, lista, seg=24):
    for (x, z, rx, ry, rz) in lista:
        g = bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=1.0)['verts']
        bmesh.ops.scale(bm, vec=(rx, ry, rz), verts=g); bmesh.ops.translate(bm, vec=(x, 0, z), verts=g)


def bvh(*obs):
    V, F = [], []
    for o in obs:
        n = len(V); mw = o.matrix_world
        V += [mw @ v.co for v in o.data.vertices]; F += [[n + i for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(V, F)


def rzut(drzewo, x, z, y0=-30.0):
    """Punkt powierzchni widoczny z kamery (promień z −Y w +Y) i normalna."""
    h = drzewo.ray_cast(Vector((x, y0, z)), Vector((0, 1, 0)))
    return (h[0], h[1]) if h[0] is not None else (Vector((x, 0, z)), Vector((0, -1, 0)))


# ---------------- ciało ----------------
def nasyc(h, f, dh=0.0):   # nasycenie barwy sRGB wokół jej średniej (f > 1 mocniej); dh: obrót odcienia HSV w stopniach (+ ku żółci)
    c = np.array([int(h.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)], float); c = np.clip(c.mean() + (c - c.mean()) * f, 0, 255)
    if dh:
        import colorsys; hh, ss, vv = colorsys.rgb_to_hsv(*(c / 255)); c = np.array(colorsys.hsv_to_rgb((hh + dh / 360) % 1, ss, vv)) * 255
    return '#%02x%02x%02x' % tuple(int(round(v)) for v in c)



def mieszaj_hex(a, b, f):   # liniowo w sRGB między barwami hex (f = 0 → a)
    ca, cb = [np.array([int(h.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)], float) for h in (a, b)]
    return '#%02x%02x%02x' % tuple(int(round(v)) for v in ca + (cb - ca) * f)


def cialo():
    bm = bmesh.new()
    stopa = []
    ox = P['ogon_x']   # etap B 23.11: początek ogona (S1: długość ≤ 40 j. przy większej głowie; -18,2 = jak dotąd)
    for x in np.linspace(ox, 13.0, 48):   # stopa od ogona (cienka) do szyi; gęsto, by brzeg był gładki (23.11: bez prążków)
        t = (x - ox) / (13.0 - ox); r = (0.35 + 2.9 * min(1.0, t * 1.6) ** 1.3) if P['stopa_klin'] else 1.15 + 2.1 * min(1.0, t * 1.9); stopa.append((x, r * 0.85, 1.6, r * 1.08 + 0.35, r * 0.95))   # (x, z, rx, ry, rz)
    sr, g = P['szyja_r'], P['glowa']
    szyja = [(9.6, 3.6, 3.7 * sr, 3.4 * sr, 3.5 * sr), (10.6, 7.2, 3.6 * (1 + 0.6 * (sr - 1)), 3.3 * (1 + 0.6 * (sr - 1)), 3.6 * (1 + 0.6 * (sr - 1))),
             (11.9, 10.6, 3.5, 3.2, 3.4), (14.2, 13.2, 3.9, 3.4, 3.6)]   # szyja: od muszli w górę do głowy (sr: grubsza nasada, klin jak we wzorze)
    if P['szyja_s']:   # etap B (krytyk r1 luka 3): szyja w kształcie S (pochylona do przodu, głowa wysunięta), nie pionowy kij
        sg = P['szyja_g']; szyja = szyja[:1] + [(11.0, 7.4) + tuple(v * sg for v in szyja[1][2:]), (13.0, 10.4) + tuple(v * sg for v in szyja[2][2:]), (15.6, 12.6) + tuple(v * (0.5 + 0.5 * sg) for v in szyja[3][2:])]   # sg: smuklejsza górna szyja (głowa ≥ 1,6 × szyja)
    szyja = [tuple(np.array(p) + (np.array(q) - np.array(p)) * f) for p, q in zip(szyja, szyja[1:]) for f in np.linspace(0, 1, 6, endpoint=False)] + szyja[-1:]   # gęsto: gładka szyja bez pierścieni
    glowa = [(13.9, 14.8, 3.1 * g * P['czolo_rx'], 2.8 * g, 2.6 * g), (16.4 + 0.6 * (g - 1), 12.0, 2.4 * g, 2.5 * g, 2.0 * g)]   # czoło i pysk   # czolo_rx (etap B): szersze czoło bez powiększania całej głowy (B3c przy S7)
    if g > 1: glowa.append((15.3, 13.2, 2.9 * g, 2.9 * g, 2.7 * g))   # policzki: pełna, zaokrąglona głowa
    if P['forma'] >= 2:   # 24.11 ostatnie przejście (wzór): niższe, dłuższe ciało; szyja jednym klinem w niewielką, zwężoną ku pyszczkowi głowę
        stopa = []
        for x in np.linspace(ox, 13.0, 56):
            t = (x - ox) / (13.0 - ox); r = 0.3 + 2.55 * min(1.0, t * 1.45) ** 1.25; stopa.append((x, r * 0.72, 1.6, r * 1.1 + 0.4, r * 0.82))
        szyja = [(7.4, 4.4, 3.8, 3.4, 3.8), (9.9, 7.6, 3.5 * sr, 3.0 * sr, 3.5 * sr), (12.2, 10.6, 2.9 * sr, 2.6 * sr, 2.9 * sr)]
        szyja = [tuple(np.array(p) + (np.array(q) - np.array(p)) * f) for p, q in zip(szyja, szyja[1:]) for f in np.linspace(0, 1, 8, endpoint=False)] + szyja[-1:]
        glowa = [(14.1, 13.0, 2.8 * g, 2.45 * g, 2.55 * g), (16.4, 12.4, 2.2 * g, 1.95 * g, 1.9 * g), (18.0, 12.0, 1.3 * g, 1.5 * g, 1.25 * g),   # czaszka, pysk, wargi
                 (13.1, 11.6, 2.5, 2.35, 2.4)]   # przejście szyi w głowę (bez przewężenia pod brodą)
    lista = stopa + [(-4.0, P['garb_z'], P['garb_rx'], 3.6, P['garb_rz'])] + szyja + glowa   # garb pod muszlą, szyja, głowa
    if P['plaszcz']: lista.append((P['plaszcz_x'], P['plaszcz_z'], P['plaszcz_rx'], 3.3, P['plaszcz_rz']))   # etap B: płaszcz wypełnia ujście muszli (bez prześwitu gleby)
    if P['kol']: lista.append((P['kol_x'], P['kol_z'], P['kol_rx'], 3.3, P['kol_rz']))   # etap B: kołnierz pod przednią wargą muszli (bramka B1b: szczelina x 4–7,6 j. przy kołysaniu)
    elipsoidy(bm, lista)
    o = obiekt('cialo', bm, gladko=False)
    zastosuj(o, ('REMESH', {'mode': 'VOXEL', 'voxel_size': 0.24}), ('SMOOTH', {'factor': 0.9, 'iterations': 10}))
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(0, 0, 1), clear_inner=True)
    bmesh.ops.holes_fill(bm, edges=bm.edges[:], sides=0)
    bm.to_mesh(o.data); bm.free(); o.data.shade_smooth()
    # materiał: miodowe ciało, łuska (Voronoi: ciemne krawędzie komórek i wypukłość), jaśniejsza stopa (dół), ciemniejszy grzbiet
    m = bsdf('cialo', P['cialo'], rough=P['c_rough'], spec=P['c_spec'], sheen=P['c_sheen'], coat=P['c_coat'], coat_r=P['c_coat_r'])
    bs = m.node_tree.nodes['Principled BSDF']; tc = wezel(m, 'ShaderNodeTexCoord'); sx = wezel(m, 'ShaderNodeSeparateXYZ'); lacz(m, tc.outputs['Object'], sx.inputs[0])
    if P['c_sss'] and 'Subsurface Weight' in bs.inputs:   # 24.11: gładka, jasnobeżowa skóra jak u projektantki (światło przenika brzegi), zamiast spękanej, ciemnej
        bs.inputs['Subsurface Weight'].default_value = P['c_sss']; bs.inputs['Subsurface Radius'].default_value = (1.0, 0.55, 0.28); bs.inputs['Subsurface Scale'].default_value = P['c_sss_r']
    if P['guzki'] > 0:   # 24.11 ostatnie przejście: gładka skóra z drobnymi okrągłymi guzkami (kopułka w każdej komórce Voronoi F1), nie spękana łuska
        vo = wezel(m, 'ShaderNodeTexVoronoi', feature='F1'); vo.inputs['Scale'].default_value = P['luska_skala']; lacz(m, tc.outputs['Object'], vo.inputs['Vector'])
        kr = wezel(m, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); kr.inputs['From Min'].default_value = P['guzki']; kr.inputs['From Max'].default_value = P['guzki'] * 0.35
        kr.inputs['To Min'].default_value = 0.0; kr.inputs['To Max'].default_value = 1.0; lacz(m, vo.outputs['Distance'], kr.inputs['Value'])
    else:
        vo = wezel(m, 'ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); vo.inputs['Scale'].default_value = P['luska_skala']; lacz(m, tc.outputs['Object'], vo.inputs['Vector'])
        kr = wezel(m, 'ShaderNodeMapRange'); kr.inputs['From Min'].default_value = 0.0; kr.inputs['From Max'].default_value = P['luska_szew']; lacz(m, vo.outputs['Distance'], kr.inputs['Value'])
    # barwa: stopa (z < 1,3) → ciało → grzbiet (wysoko na szyi i głowie lekko ciemniej)
    rz = wezel(m, 'ShaderNodeValToRGB'); e = rz.color_ramp.elements
    e[0].position = 0.1; e[0].color = ST.srgb(nasyc(P['stopa'], P['c_nas'], P['c_h']), P['c_jas'] - 1); e[1].position = 0.17; e[1].color = ST.srgb(nasyc(P['cialo'], P['c_nas'], P['c_h']), P['c_jas'] - 1)
    e3 = rz.color_ramp.elements.new(0.9); e3.color = ST.srgb(nasyc(P['grzbiet'], P['c_nas'], P['c_h']), P['c_jas'] - 1)
    zm = wezel(m, 'ShaderNodeMath', operation='DIVIDE'); zm.inputs[1].default_value = 18.0; lacz(m, sx.outputs['Z'], zm.inputs[0]); lacz(m, zm.outputs[0], rz.inputs['Fac'])
    # przód ciała i dół szyi (x > g_x0…g_x1, z < g_zt − 2…g_zt): HSV × g_jas (jasność), × g_nas (nasycenie), barwa bez zmian; głowa i brzeg nad g_zt bez zmian (C2: kontrast z łąką)
    mx_ = wezel(m, 'ShaderNodeMapRange'); mx_.inputs['From Min'].default_value = P['g_x0']; mx_.inputs['From Max'].default_value = P['g_x1']; lacz(m, sx.outputs['X'], mx_.inputs['Value'])
    mz_ = wezel(m, 'ShaderNodeMapRange'); mz_.inputs['From Min'].default_value = P['g_zt']; mz_.inputs['From Max'].default_value = P['g_zt'] - 2.0; lacz(m, sx.outputs['Z'], mz_.inputs['Value'])
    mg_ = wezel(m, 'ShaderNodeMath', operation='MULTIPLY'); lacz(m, mx_.outputs['Result'], mg_.inputs[0]); lacz(m, mz_.outputs['Result'], mg_.inputs[1])
    hs_ = wezel(m, 'ShaderNodeHueSaturation'); hs_.inputs['Saturation'].default_value = P['g_nas']; hs_.inputs['Value'].default_value = P['g_jas']
    lacz(m, mg_.outputs[0], hs_.inputs['Fac']); lacz(m, rz.outputs['Color'], hs_.inputs['Color'])
    if P['g_spec'] != 1.0:   # g_spec: odblask i lakier przodu × g_spec (biały połysk rozjaśniał i odbarwiał przód, render g1 23.11)
        gs_ = wezel(m, 'ShaderNodeMapRange'); gs_.inputs['To Min'].default_value = 1.0; gs_.inputs['To Max'].default_value = P['g_spec']; lacz(m, mg_.outputs[0], gs_.inputs['Value'])
        for we, v0 in (('Specular IOR Level', P['c_spec']), ('Coat Weight', P['c_coat'])):
            if we in bs.inputs and v0: mm_ = wezel(m, 'ShaderNodeMath', operation='MULTIPLY'); mm_.inputs[1].default_value = v0; lacz(m, gs_.outputs['Result'], mm_.inputs[0]); lacz(m, mm_.outputs[0], bs.inputs[we])
    ln = wezel(m, 'ShaderNodeMixRGB', blend_type='MULTIPLY'); lacz(m, hs_.outputs['Color'], ln.inputs[1])
    # spoiny łuski: ci = 1 − luska·f(z)·(1 − kr); f(z) wygasza łuskę na brzegu stopy (z < 2,4: gładki, jaśniejszy brzeg jak we wzorze)
    fz = wezel(m, 'ShaderNodeMapRange'); fz.inputs['From Min'].default_value = 1.0; fz.inputs['From Max'].default_value = 2.4; lacz(m, sx.outputs['Z'], fz.inputs['Value'])
    lz = wezel(m, 'ShaderNodeMath', operation='MULTIPLY'); lz.inputs[1].default_value = P['luska']
    if P['l_gora'] != 1.0:   # etap B (K12, arkusz łuski 23.11): wzór ma łuskę na dole ciała, szyja i głowa prawie gładkie; z l_z0 → l_z1: łuska × 1 → l_gora
        fg = wezel(m, 'ShaderNodeMapRange'); fg.inputs['From Min'].default_value = P['l_z0']; fg.inputs['From Max'].default_value = P['l_z1']; fg.inputs['To Min'].default_value = 1.0; fg.inputs['To Max'].default_value = P['l_gora']
        lacz(m, sx.outputs['Z'], fg.inputs['Value']); fm_ = wezel(m, 'ShaderNodeMath', operation='MULTIPLY'); lacz(m, fz.outputs['Result'], fm_.inputs[0]); lacz(m, fg.outputs['Result'], fm_.inputs[1]); lacz(m, fm_.outputs[0], lz.inputs[0])
    else: lacz(m, fz.outputs['Result'], lz.inputs[0])
    od = wezel(m, 'ShaderNodeMath', operation='SUBTRACT'); od.inputs[0].default_value = 1.0; lacz(m, kr.outputs['Result'], od.inputs[1])
    il = wezel(m, 'ShaderNodeMath', operation='MULTIPLY'); lacz(m, lz.outputs[0], il.inputs[0]); lacz(m, od.outputs[0], il.inputs[1])
    ci = wezel(m, 'ShaderNodeMath', operation='SUBTRACT'); ci.inputs[0].default_value = 1.0; lacz(m, il.outputs[0], ci.inputs[1])
    cl = ci
    if P['l_kol'] != 1.0:   # 24.11: spoiny łuski w barwie × l_kol (0 = łuska tylko wypukłością, bez ciemnych pęknięć)
        cl = wezel(m, 'ShaderNodeMapRange'); cl.inputs['To Min'].default_value = 1.0 - P['l_kol']; lacz(m, ci.outputs[0], cl.inputs['Value'])
    cc = wezel(m, 'ShaderNodeCombineXYZ'); [lacz(m, cl.outputs[0], cc.inputs[i]) for i in range(3)]
    lacz(m, cc.outputs[0], ln.inputs[2]); ln.inputs[0].default_value = 1.0; lacz(m, ln.outputs[0], bs.inputs['Base Color'])
    bp = wezel(m, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = P['c_bump']; bp.inputs['Distance'].default_value = 0.15
    lacz(m, ci.outputs[0], bp.inputs['Height']); lacz(m, bp.outputs['Normal'], bs.inputs['Normal'])
    o.data.materials.append(m)
    obs = [o]
    # dolne czułki przy pyszczku (krótkie, bliższa i dalsza)
    for dy in (-1.3, 1.3):
        e_ = (3.0 if P['szyja_s'] else 1.6) * (P['glowa'] - 1); dz_ = P['usta_dz']
        obs.append(rurka('czulek_dol', [(16.6 + e_, dy, 12.2 + dz_), (18.0 + e_, dy * 1.2, 12.5 + dz_), (19.1 + e_, dy * 1.25, 12.3 + dz_)], [v * P['czulek_r'] for v in (0.55, 0.4, 0.3)] if P['forma'] >= 2 else [0.55, 0.4, 0.3], m))
    D = bvh(o)
    # uśmiech: ciemna krzywa na bliższej stronie pyska
    pk = []
    for i in range(7):
        t = i / 6; x = 16.2 + 2.3 * t + 1.4 * (P['glowa'] - 1) + P['usta_dx']; z = 11.15 - 0.55 * math.sin(math.pi * t) + 0.25 * t + P['usta_dz']
        p, n = rzut(D, x, z); pk.append(tuple(p + n * 0.05))
    obs.append(rurka('usta', pk, [P['usta_r']] * 7, bsdf('usta', P['usta'], rough=0.6, spec=0.2)))
    return obs, D


def rurka(nazwa, pkt, prom, mat, bevel=0.5):
    c = bpy.data.curves.new(nazwa, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = bevel; c.bevel_resolution = 4; c.use_fill_caps = True
    s = c.splines.new('NURBS'); s.points.add(len(pkt) - 1); s.use_endpoint_u = True; s.order_u = min(4, len(pkt))
    for q, p, r in zip(s.points, pkt, prom): q.co = (p[0], p[1], p[2], 1.0); q.radius = r / bevel
    o = bpy.data.objects.new(nazwa, c); bpy.context.scene.collection.objects.link(o); c.materials.append(mat); return o


def czulek(nazwa, baza, oko, dy, m_cialo):
    """Długa czułka z czarnym błyszczącym oczkiem; baza wewnątrz głowy (gra obraca czułkę wokół bazy)."""
    bx, bz = baza; ox, oz = oko
    pkt = [(bx, dy * 0.6, bz - 1.2), (bx + (ox - bx) * 0.3, dy * 0.9, bz + (oz - bz) * 0.35), (bx + (ox - bx) * 0.75, dy, bz + (oz - bz) * 0.78), (ox, dy, oz - 0.5)]
    k = P['czulki']; pkt = [(bx + (p[0] - bx) * k, p[1], bz + (p[2] - bz) * k) for p in pkt]
    r = rurka(nazwa, pkt, [v * P['czulek_r'] for v in (0.95, 0.62, 0.48, 0.42)], m_cialo)   # czulek_r (24.11 r2): cieńsze czułki jak we wzorze
    c0 = (bx + (ox - bx) * k, dy, bz + (oz - bz) * k); R = P['oko_r']; dod = []
    if P['oko_bulwa'] > 0:   # runda 4: bulwa w barwie ciała na końcu czułki, małe czarne oczko osadzone z przodu (jak we wzorze)
        Rb = R * P['oko_bulwa']; bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, location=c0); b = bpy.context.object
        b.scale = (Rb, Rb * 0.95, Rb * 1.05); b.name = nazwa + '_bulwa'; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); bpy.ops.object.shade_smooth(); b.data.materials.append(m_cialo); dod = [b]   # współrzędne obiektu = świata (barwa ciała z wysokości)
        R = R * P['oko_male']; c0 = (c0[0] + P['oko_wys'] * Rb, c0[1] - 0.6 * P['oko_wys'] * Rb * (1 if dy < 0 else 0.3), c0[2] + 0.1 * Rb)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, location=c0); e = bpy.context.object
    e.scale = (R, R * 0.9, R); e.name = nazwa + '_oko'; bpy.ops.object.shade_smooth()
    e.data.materials.append(bsdf('oko', P['oko'], rough=P['oko_rough'], spec=P['oko_spec'])); return [r, e] + dod


# ---------------- muszla ----------------
MUSZLA_C = (-4.6, 13.3)   # punkt odniesienia muszli w geo (bez zmian od etapu A)
# 23.11 (uwagi koordynatora): muszla to rura nawinięta po spirali (2,5–3 zwoje widoczne z boku, ostatni zwój pęcznieje nad ciałem i kończy się
# ujściem z ciemną wargą), a nie spłaszczona kula z wirem w rogu. Pasy biegną wzdłuż rury (wzdłuż spirali, jak we wzorze), drobne linie przyrostu w poprzek.


def spirala():
    """Oś rury: t (obroty od ujścia, ≤ 0) → (x, y, z, ρ, ρy, α); skala tak, by szczyt muszli był na sp_ztop."""
    n = 900; t = np.linspace(-P['sp_tur'], 0, n)
    def R_(t):
        s = np.clip((t + P['sp_bt']) / P['sp_bt'], 0, 1); s = s * s * (3 - 2 * s); return (P['sp_W'] ** t) * (1 + P['sp_b'] * s)
    R = R_(t); al = math.radians(P['sp_end']) - 2 * math.pi * t   # zgodnie z ruchem wskazówek (z boku, głowa w prawo): od tyłu przez szczyt do przodu
    # runda 3: środek zwoju przesuwa się z jego wielkością (rzut helikoidy z boku: wierzchołek z tyłu, ostatni zwój wokół punktu z przodu);
    # grubość rury z odległości do poprzedniego zwoju w tych przesuniętych położeniach (zwój przylega do poprzedniego, bez prześwitu)
    f = R / R[-1]; sw = np.clip((t + 0.08) / 0.08, 0, 1); flara = 1 + P['warga_f'] * sw * sw * (3 - 2 * sw)   # rozchylona warga ujścia
    def uklad(sc):
        x, z = P['sp_x'] + P['sp_dx'] * f + R * sc * np.cos(al), P['sp_z'] + P['sp_dz'] * f + R * sc * np.sin(al)
        d = np.hypot(x - np.interp(t - 1, t, x), z - np.interp(t - 1, t, z)) * (t - 1 >= t[0]); rho = P['sp_k'] * R * sc
        for _ in range(4): rho = np.maximum(P['sp_k'] * R * sc, (d - np.interp(t - 1, t, rho, left=0)) * P['sp_zakl'])   # sp_zakl (24.11 r2): zwoje zachodzą na siebie, płytki szew bez czarnego rowka
        return x, z, rho * flara
    sc = 1.0
    for _ in range(10):
        x, z, rho = uklad(sc); i_ = np.argmax(z + rho); b_ = P['sp_z'] + P['sp_dz'] * f[i_]; sc *= (P['sp_ztop'] - b_) / (z[i_] + rho[i_] - b_)
    x, z, rho = uklad(sc); R = R * sc
    y = -P['sp_hel'] * (1 - R / R[-1])   # wierzchołek bliżej kamery (−y): kopułka zwojów jak we wzorze
    ry = np.minimum(rho * P['sp_E'], 8.4)
    return t, x, y, z, rho, ry, al


def tekstura_muszli(NT, NP):
    """Barwa i wysokość w (t, ψ): pasy wzdłuż rury (stałe ψ), linie przyrostu w poprzek (stałe t), ciemna warga przy ujściu, szew spirali."""
    T, Ps = np.meshgrid(np.linspace(-P['sp_tur'], 0, NT), np.linspace(0, 2 * math.pi, NP))
    n1 = szum(T * 3.0, Ps, 1.0, 7); n2 = szum(T * 9.0, Ps * 2, 1.0, 11)
    s = Ps * P['pasy_n'] / (2 * math.pi) + 0.35 * n1 + 0.08 * T
    pas = 0.5 + 0.5 * np.sin(2 * math.pi * s); pas = np.clip(0.5 + (pas - 0.5) * P['pasy'], 0, 1); pas = pas * pas * (3 - 2 * pas)
    jas, ciem = rgb(P['m_jasny'], P['m_jas']), rgb(P['m_ciemny'], P['m_jas'] * P['m_ciem_j'])
    jas = jas.mean() + (jas - jas.mean()) * P['m_nas_j']   # jasne pasy karmelowe (mniej nasycone niż ciemne)
    k = ciem[None, None] + (jas - ciem)[None, None] * pas[..., None]
    linie = 0.5 + 0.5 * np.sin(2 * math.pi * (T * 60 + 0.5 * n2))
    n3 = szum(T * 5.0, Ps * 0.5, 1.0, 13); sm = 0.5 + 0.5 * np.sin(2 * math.pi * (T * P['smugi_n'] + 0.9 * n3)); sm = sm * sm * (3 - 2 * sm)
    k = k * (1 + P['smugi'] * (sm[..., None] - 0.5))   # smugi wzrostu w poprzek zwoju (szerokie, nieregularne, jak we wzorze)
    k = k * (1 + 0.1 * P['linie'] * (linie[..., None] - 1))   # runda 4: siła drobnych linii przyrostu (krata)
    if P['m_przyrost'] > 0:   # 24.11 r2 (arkusz ze wzorem): gęste, cienkie pasy wzrostu w poprzek zwoju (stałe t, jak słoje), ciemny brąz na miodowym
        n4 = szum(T * 8.0, Ps * 0.7, 1.0, 17); n5 = szum(T * 2.5, Ps * 0.4, 1.0, 19); N_ = P['m_przyrost_n']
        g1 = 0.5 + 0.5 * np.sin(2 * math.pi * (T * N_ + 1.3 * n4)); g2 = 0.5 + 0.5 * np.sin(2 * math.pi * (T * N_ * 0.31 + 0.9 * n5))
        a_ = np.clip(0.62 * g1 ** 2.5 + 0.5 * g2 ** 1.5 - 0.08, 0, 1)[..., None]
        k = k * (1 - P['m_przyrost']) + (jas[None, None] + (ciem - jas)[None, None] * a_) * P['m_przyrost']
    szew = np.exp(-((np.cos(Ps) + 1) / 0.5) ** 2); k = k * (1 - 0.45 * P['spirala'] * szew[..., None])   # wnętrze zwoju (ψ = π) ciemniej
    wierz = np.exp((T + P['sp_tur']) / -0.35)[..., None]; k = k * (1 - wierz) + rgb(P['m_wierzch'])[None, None] * wierz   # jasny wierzchołek
    wg = np.clip((T + 0.035) / 0.02, 0, 1)[..., None]; k = k * (1 - wg) + rgb(P['warga'])[None, None] * wg   # warga ujścia
    sz = k.mean(-1, keepdims=True); k = sz + (k - sz) * P['m_nas']
    h = 0.5 + 0.25 * (pas - 0.5) + 0.12 * P['linie'] * (linie - 0.5) - 0.4 * P['m_szew_h'] * szew + 0.1 * P['smugi'] * (sm - 0.5) + (0.12 * P['m_przyrost'] * (g1 - 0.5) if P['m_przyrost'] > 0 else 0)
    return np.clip(k, 0, 1), np.clip(h, 0, 1)


def muszla():
    t, x, y, z, rho, ry, al = spirala(); n = len(t); M = 48; bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); V = []
    for i in range(n):
        nr = Vector((math.cos(al[i]), 0, math.sin(al[i]))); c = Vector((x[i], y[i], z[i]))
        V.append([bm.verts.new(c + nr * (rho[i] * math.cos(2 * math.pi * j / M)) + Vector((0, -1, 0)) * (ry[i] * math.sin(2 * math.pi * j / M))) for j in range(M)])
    for i in range(n - 1):
        for j in range(M):
            f = bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][(j + 1) % M], V[i][(j + 1) % M]))
            for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uv].uv = (a / (n - 1), b / M)
    for i, sgn in ((0, 1), (n - 1, -1)):   # zamknięcia: wierzchołek i ujście (warga)
        c = bm.verts.new(Vector((x[i], y[i], z[i]))); r = V[i] if sgn < 0 else V[i][::-1]
        for j in range(M):
            f = bm.faces.new((c, r[j], r[(j + 1) % M]))
            for l in f.loops: l[uv].uv = (i / (n - 1), 0.5)
    pp = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=float(rp := math.hypot(x[0] - P['sp_x'], z[0] - P['sp_z']) + 0.2))   # pępek: bez prześwitu w środku spirali
    for v in pp['verts']: v.co += Vector((P['sp_x'], y[0] + 0.6 * rp, P['sp_z']))   # cofnięty za wierzchołek: widać tylko dno, nie kulkę
    if P['pepek_uv']:   # 24.11 ostatnie przejście: pępek w barwie wierzchołka (bez pomarańczowej kropki z UV (0, 0))
        pf = set(f for v in pp['verts'] for f in v.link_faces)
        for f in pf:
            f.material_index = 1
            for l in f.loops: l[uv].uv = (0.0, 0.5)
    ka = math.radians(P['sp_rot'])   # odchylenie do tyłu (przód w dół) i poszerzenie wokół środka spirali
    for v in bm.verts:
        dx, dz = (v.co.x - P['sp_x']) * P['sp_sx'], v.co.z - P['sp_z']; v.co.x = P['sp_x'] + dx * math.cos(ka) + dz * math.sin(ka); v.co.z = P['sp_z'] - dx * math.sin(ka) + dz * math.cos(ka)
    o = obiekt('muszla', bm); o.data.shade_smooth()
    kol, wys = tekstura_muszli(1800, 256)
    m = bsdf('muszla', '#a75e2e', rough=P['m_rough'], spec=0.42, coat=P['m_coat'], coat_r=P['m_coat_r']); bs = m.node_tree.nodes['Principled BSDF']
    if P['m_tint'] > 0 and 'Specular Tint' in bs.inputs:   # runda 4: odblask muszli ciepły (barwiony odbłysk warstwy podstawowej), tło odbić zostaje jasne dla kontrastu brzegu
        bs.inputs['Specular Tint'].default_value = ST.srgb(mieszaj_hex('#ffffff', P['m_tint_kolor'], P['m_tint']))
    tc = wezel(m, 'ShaderNodeTexCoord')
    t1 = wezel(m, 'ShaderNodeTexImage', interpolation='Cubic', extension='EXTEND'); t1.image = obraz('muszla_kol', kol)
    t2 = wezel(m, 'ShaderNodeTexImage', interpolation='Cubic', extension='EXTEND'); t2.image = obraz('muszla_wys', wys, kolor=False)
    lacz(m, tc.outputs['UV'], t1.inputs['Vector']); lacz(m, tc.outputs['UV'], t2.inputs['Vector']); lacz(m, t1.outputs['Color'], bs.inputs['Base Color'])
    if P['m_spod'] > 0:   # 24.11 ostatnie przejście: spód ostatniego zwoju ciemnobrązowy jak warga na wzorze (zamiast brzoskwiniowej poświaty pod wargą)
        g2 = wezel(m, 'ShaderNodeNewGeometry'); s2 = wezel(m, 'ShaderNodeSeparateXYZ'); lacz(m, g2.outputs['Normal'], s2.inputs[0])
        m2 = wezel(m, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); m2.inputs['From Min'].default_value = 0.05; m2.inputs['From Max'].default_value = -0.45; m2.inputs['To Max'].default_value = P['m_spod']; lacz(m, s2.outputs['Z'], m2.inputs['Value'])
        x2 = wezel(m, 'ShaderNodeMixRGB', blend_type='MIX'); lacz(m, m2.outputs['Result'], x2.inputs[0]); lacz(m, t1.outputs['Color'], x2.inputs[1]); x2.inputs[2].default_value = ST.srgb(P['warga'])
        lacz(m, x2.outputs[0], bs.inputs['Base Color'])
    bp = wezel(m, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = P['m_bump']; bp.inputs['Distance'].default_value = 0.3
    lacz(m, t2.outputs['Color'], bp.inputs['Height']); lacz(m, bp.outputs['Normal'], bs.inputs['Normal'])
    if P['m_dol'] > 0 and 'Emission Strength' in bs.inputs:   # 24.11 r2: odbicie od ziemi na spodzie ostatniego zwoju (sprite muszli leży NA ciele, więc cień spodu był czarnym sierpem pod ujściem)
        ge = wezel(m, 'ShaderNodeNewGeometry'); sn = wezel(m, 'ShaderNodeSeparateXYZ'); lacz(m, ge.outputs['Normal'], sn.inputs[0])
        md = wezel(m, 'ShaderNodeMapRange'); md.inputs['From Min'].default_value = 0.1; md.inputs['From Max'].default_value = -0.7; md.inputs['To Max'].default_value = P['m_dol']; lacz(m, sn.outputs['Z'], md.inputs['Value'])
        lacz(m, t1.outputs['Color'], bs.inputs['Emission Color']); lacz(m, md.outputs['Result'], bs.inputs['Emission Strength'])
    o.data.materials.append(m)
    if P['pepek_uv']: o.data.materials.append(bsdf('pepek', P['warga'], rough=0.7, spec=0.1))   # pępek: matowy brąz wierzchołka
    return o


# ---------------- pas z klamrą i kółkiem ----------------
def pas(D):
    gora, dol = Vector((-3.4, 0, 21.0)), Vector((0.8, 0, 0.6)); u = (gora - dol).normalized(); O = Vector((-1.6, 0, 12.0))
    szer = Vector((-u.z, 0, u.x)).normalized(); Y = Vector((0, -1, 0))
    pkt = []
    for f in np.linspace(-0.35, P['pas_f1'], int(60 * (P['pas_f1'] + 0.35) / 2.95)):
        d = (u * math.cos(f) + Y * math.sin(f)).normalized(); h = D.ray_cast(O + d * 40, -d)
        if h[0] is not None: pkt.append((h[0], h[1]))
    # 23.11: napięty pas biegnie po otoczce wypukłej przekroju (przerzuca się nad szwami między zwojami muszli-spirali, bez schodków)
    Q = [((p - O).dot(u), (p - O).dot(Y)) for p, _ in pkt]; Qs = sorted(set(Q))
    def krzyz(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    dol_, gor_ = [], []
    for q in Qs:
        while len(dol_) >= 2 and krzyz(dol_[-2], dol_[-1], q) <= 0: dol_.pop()
        dol_.append(q)
    for q in reversed(Qs):
        while len(gor_) >= 2 and krzyz(gor_[-2], gor_[-1], q) <= 0: gor_.pop()
        gor_.append(q)
    H = dol_[:-1] + gor_[:-1]; nowe = []
    for (p, n), q in zip(pkt, Q):
        dq = np.array(q) / max(np.hypot(*q), 1e-9); naj = None
        for a, b in zip(H, H[1:] + H[:1]):   # przecięcie promienia z O w kierunku q z krawędzią otoczki
            a, b = np.array(a), np.array(b); e = b - a; M_ = np.array([[dq[0], -e[0]], [dq[1], -e[1]]])
            if abs(np.linalg.det(M_)) < 1e-9: continue
            s_, w_ = np.linalg.solve(M_, a)
            if s_ > 0 and -1e-6 <= w_ <= 1 + 1e-6 and (naj is None or s_ > naj[0]): naj = (s_, e)
        if naj is None: nowe.append((p, n)); continue
        s_, e = naj; nn = np.array([e[1], -e[0]]); nn = nn / np.linalg.norm(nn)
        if nn.dot(dq) < 0: nn = -nn
        nowe.append((O + u * (dq[0] * s_) + Y * (dq[1] * s_), (u * nn[0] + Y * nn[1]).normalized()))
    pkt = nowe
    bm = bmesh.new(); pr = []
    for p, n in pkt:
        c = p + n * 0.22; pr.append((bm.verts.new(c - szer * P['pas_szer']), bm.verts.new(c + szer * P['pas_szer'])))
    for a, b in zip(pr, pr[1:]): bm.faces.new((a[0], a[1], b[1], b[0]))
    o = obiekt('pas', bm); zastosuj(o, ('SOLIDIFY', {'thickness': 0.32, 'offset': 1.0}))
    ms = bsdf('skora', P['skora'], rough=0.55, spec=0.35)
    N = ms.node_tree.nodes; bs = N['Principled BSDF']; nz = wezel(ms, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 8
    bp = wezel(ms, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.35; lacz(ms, nz.outputs['Fac'], bp.inputs['Height']); lacz(ms, bp.outputs['Normal'], bs.inputs['Normal'])
    o.data.materials.append(ms)
    mm = bsdf('mosiadz', P['mosiadz'], rough=0.3, spec=0.5, metal=P['klamra_metal']); obs = [o]
    # klamra: prostokątna rama na bliższej stronie muszli w połowie jej wysokości (jak we wzorze); pas po otoczce, więc klamra na wierzchu
    p, n = min(((p, n) for p, n in pkt if p.y < -2), key=lambda q: abs(q[0].z - P['klamra_z']))
    t = u - n * u.dot(n); t.normalize(); s = n.cross(t).normalized(); c0 = p + n * 0.6
    for (a, b, wa, wb) in ((0, 1.35, 1.9, 0.26), (0, -1.35, 1.9, 0.26), (1.7, 0, 0.26, 1.6), (-1.7, 0, 0.26, 1.6), (0.1, 0, 0.16, 1.4)):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            l = v.co.copy(); v.co = c0 + s * (a + l.x * 2 * wa) + t * (b + l.y * 2 * wb) + n * (l.z * 0.42)
        try: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.08, segments=2, profile=0.5, affect='EDGES')
        except Exception as e: print('bevel klamry:', e)
        obs.append(obiekt('klamra', bm, mm))
    # kółko na szczycie muszli (linki zbiegają się w nim)
    p, n = min(pkt, key=lambda q: -q[0].z); kc = p + Vector((0, 0, 1.05))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.95, minor_radius=0.26, major_segments=32, minor_segments=10, location=kc, rotation=(math.pi / 2, 0, 0))
    k = bpy.context.object; k.name = 'kolko'; bpy.ops.object.shade_smooth(); k.data.materials.append(mm); obs.append(k)
    return obs, kc + Vector((0, 0, 0.7)), p   # linki zbiegają się w górnej części kółka


# ---------------- czasza ----------------
CZ_C = (-4.5, 33.6); CZ_R = 16.7; CZ_H = 13.6; KLIN0 = 252.0


SPLOT = [None]
SKL = 'czasza_skl' in sys.argv[sys.argv.index('--only') + 1].split(',') if '--only' in sys.argv else False   # tylko flipbook składania czaszy (Cloth)
TKANINA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tekstury', 'tkanina_nor.jpg')   # Poly Haven, CC0 (ZRODLA.md)


def czasza():
    if P['splot'] > 0:   # ładowany w każdym wariancie: ST.scena czyści bpy.data, obraz z poprzedniego wariantu jest już usunięty
        SPLOT[0] = bpy.data.images.load(TKANINA, check_existing=True); SPLOT[0].colorspace_settings.name = 'Non-Color'
    na, nt = 240, 44; T = np.linspace(0.02, 1.07, nt); Aa = np.radians(np.arange(na) * 360 / na)
    bm = bmesh.new(); V = []; szew = []
    for t in T:
        rz = []
        for a in Aa:
            f = ((math.degrees(a) - KLIN0) / 36.0) % 1.0; bil = P['bil'] * math.sin(math.pi * f) * math.sin(t * math.pi / 2) ** 0.6
            rho = CZ_R * math.sin(t * math.pi / 2) * (1 + bil)
            z = CZ_C[1] + CZ_H * math.cos(t * math.pi / 2) + 0.75 * math.sin(math.pi * f) * max(0.0, t - 0.85) / 0.22
            rz.append(bm.verts.new((CZ_C[0] + rho * math.cos(a), rho * math.sin(a), z))); szew.append(min(f, 1 - f))
        V.append(rz)
    top = bm.verts.new((CZ_C[0], 0, CZ_C[1] + CZ_H)); szew.append(0.5)
    mi = []
    for j in range(na):
        mi.append(bm.faces.new((top, V[0][j], V[0][(j + 1) % na])))
    for i in range(nt - 1):
        for j in range(na): mi.append(bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][(j + 1) % na], V[i][(j + 1) % na])))
    for fc in bm.faces:
        c = fc.calc_center_median(); a = math.degrees(math.atan2(c.y, c.x - CZ_C[0])) % 360; fc.material_index = int(((a - KLIN0) % 360) // 36) % 5
    bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = obiekt('czasza', bm)
    at = o.data.attributes.new('szew', 'FLOAT', 'POINT'); at.data.foreach_set('value', szew)
    zastosuj(o, ('SOLIDIFY', {'thickness': 0.22, 'offset': -1.0})); o.data.shade_smooth()
    for kl in ('cz_Y', 'cz_O', 'cz_R', 'cz_B', 'cz_G'):
        m = bsdf('czasza_' + kl, ST.srgb(nasyc(P[kl], P['cz_nas']), P['cz_jas'] - 1), rough=P['cz_rough'], spec=P['cz_spec'], sheen=P['cz_sheen']); N = m.node_tree.nodes; bs = N['Principled BSDF']
        at = wezel(m, 'ShaderNodeAttribute', attribute_name='szew')
        sr = wezel(m, 'ShaderNodeMapRange'); sr.inputs['From Min'].default_value = 0.0; sr.inputs['From Max'].default_value = P['szew_w']; lacz(m, at.outputs['Fac'], sr.inputs['Value'])
        mix = wezel(m, 'ShaderNodeMixRGB', blend_type='MULTIPLY'); mix.inputs[1].default_value = ST.srgb(nasyc(P[kl], P['cz_nas']), P['cz_jas'] - 1)
        ciem = wezel(m, 'ShaderNodeMath', operation='MULTIPLY_ADD'); ciem.inputs[1].default_value = P['szew']; ciem.inputs[2].default_value = 1 - P['szew']
        sz_ = ciem
        if P['przeszycie'] > 0:   # etap B (krytyk r1 luka 2): podwójne przeszycie wzdłuż szwu (dwie cienkie ciemne linie po obu stronach)
            for c_, w_ in ((0.075, 0.009), (0.105, 0.009)):
                d_ = wezel(m, 'ShaderNodeMath', operation='SUBTRACT'); d_.inputs[1].default_value = c_ * P['szew_w'] / 0.05 * 0.5; lacz(m, at.outputs['Fac'], d_.inputs[0])
                a_ = wezel(m, 'ShaderNodeMath', operation='ABSOLUTE'); lacz(m, d_.outputs[0], a_.inputs[0])
                g_ = wezel(m, 'ShaderNodeMapRange'); g_.inputs['From Min'].default_value = w_ * 0.5; g_.inputs['From Max'].default_value = w_; lacz(m, a_.outputs[0], g_.inputs['Value'])
                k_ = wezel(m, 'ShaderNodeMath', operation='MULTIPLY_ADD'); k_.inputs[1].default_value = 0.5 * P['przeszycie']; k_.inputs[2].default_value = 1 - 0.5 * P['przeszycie']
                lacz(m, g_.outputs['Result'], k_.inputs[0]); x_ = wezel(m, 'ShaderNodeMath', operation='MULTIPLY'); lacz(m, sz_.outputs[0], x_.inputs[0]); lacz(m, k_.outputs[0], x_.inputs[1]); sz_ = x_
        lacz(m, sr.outputs['Result'], ciem.inputs[0]); cc = wezel(m, 'ShaderNodeCombineXYZ'); [lacz(m, sz_.outputs[0], cc.inputs[i]) for i in range(3)]
        lacz(m, cc.outputs[0], mix.inputs[2]); mix.inputs[0].default_value = 1.0
        gb = wezel(m, 'ShaderNodeNewGeometry'); sp = wezel(m, 'ShaderNodeMixRGB', blend_type='MULTIPLY'); lacz(m, gb.outputs['Backfacing'], sp.inputs[0])
        sp.inputs[2].default_value = (0.55, 0.55, 0.55, 1); lacz(m, mix.outputs[0], sp.inputs[1]); lacz(m, sp.outputs[0], bs.inputs['Base Color'])
        if P['splot'] > 0:   # etap B: splot płótna z mapy normalnych tkaniny Poly Haven (CC0, ZRODLA.md), komórka ok. 0,4 j.
            tc_ = wezel(m, 'ShaderNodeTexCoord'); mp_ = wezel(m, 'ShaderNodeMapping'); mp_.inputs['Scale'].default_value = (P['splot_skala'],) * 3; lacz(m, (wezel(m, 'ShaderNodeAttribute', attribute_name='rest_position').outputs['Vector'] if SKL else tc_.outputs['Object']), mp_.inputs['Vector'])
            tx_ = wezel(m, 'ShaderNodeTexImage', interpolation='Cubic', projection='BOX'); tx_.projection_blend = 0.3; tx_.image = SPLOT[0]; lacz(m, mp_.outputs['Vector'], tx_.inputs['Vector'])
            nm_ = wezel(m, 'ShaderNodeNormalMap'); nm_.inputs['Strength'].default_value = P['splot']; lacz(m, tx_.outputs['Color'], nm_.inputs['Color']); lacz(m, nm_.outputs['Normal'], bs.inputs['Normal'])
        else:
            wv = wezel(m, 'ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 6.0; wv.inputs['Distortion'].default_value = 1.5
            bp = wezel(m, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.12; bp.inputs['Distance'].default_value = 0.05
            lacz(m, wv.outputs['Fac'], bp.inputs['Height']); lacz(m, bp.outputs['Normal'], bs.inputs['Normal'])
        o.data.materials.append(m)
    # węzełki na brzegu przy szwach + punkty zaczepu linek
    mw = bsdf('sznurek', '#c49a62', rough=0.8, spec=0.2); obs = [o]; zaczep = []
    for k in range(10):
        a = math.radians(KLIN0 + 36 * k); rho = CZ_R * math.sin(1.07 * math.pi / 2); z = CZ_C[1] + CZ_H * math.cos(1.07 * math.pi / 2)
        p = (CZ_C[0] + rho * math.cos(a), rho * math.sin(a), z - 0.15)
        if p[1] <= 1e-3: zaczep.append(p)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=0.55, location=p); w = bpy.context.object; w.name = 'wezel'
        bpy.ops.object.shade_smooth(); w.data.materials.append(mw); obs.append(w)
    zaczep.sort(key=lambda p: p[0]); return obs, zaczep


# ---------------- kamera, przebiegi, geometria do gry ----------------
def do_gry(p):
    """Punkt świata → j. gry względem kotwicy (0,0,0) (x w prawo, y w dół), przez tę samą kamerę co sprite'y."""
    s = bpy.context.scene; px = PX * ST.SKALA[0]
    a = world_to_camera_view(s, s.camera, Vector((0, 0, 0))); b = world_to_camera_view(s, s.camera, Vector(p))
    return [round((b.x - a.x) * s.render.resolution_x / px, 3), round(-(b.y - a.y) * s.render.resolution_y / px, 3)]


def skladanie(ob_cz, zaczep):
    """Etap B (krytyk r1 luka 6): czasza po lądowaniu składa się z Cloth: rzadka kopia kopuły (60 × 14, bez grubości) z fizyką tkaniny, czasza z renderu
    (z grubością, szwami i węzełkami) idzie za nią modyfikatorem Surface Deform. Grawitacja w dół, trochę ku ogonowi (−x) i do tyłu (+y, za ślimaka),
    kolizja tylko z ziemią (gra rysuje klatki 5 j. wyżej, G.dy, więc ziemia jest na z = −5); bez kolizji ze ślimakiem, który po lądowaniu odchodzi.
    Klatki co skl_dt s jako slimak_czasza_skl_k<i> (kotwica ślimaka), do geo: punkty zaczepu linek w każdej klatce."""
    DY = 5.0; s = bpy.context.scene; s.render.fps = 60; na, nt = 60, 14; T = np.linspace(0.02, 1.07, nt); Aa = np.radians(np.arange(na) * 360 / na)
    bm = bmesh.new(); V = []
    for t in T:
        rz = []
        for a in Aa:
            rho = CZ_R * math.sin(t * math.pi / 2); rz.append(bm.verts.new((CZ_C[0] + rho * math.cos(a), rho * math.sin(a), CZ_C[1] + CZ_H * math.cos(t * math.pi / 2))))
        V.append(rz)
    top = bm.verts.new((CZ_C[0], 0, CZ_C[1] + CZ_H))
    for j in range(na): bm.faces.new((top, V[0][j], V[0][(j + 1) % na]))
    for i in range(nt - 1):
        for j in range(na): bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][(j + 1) % na], V[i][(j + 1) % na]))
    me = bpy.data.meshes.new('proxy'); bm.to_mesh(me); bm.free(); px_ = bpy.data.objects.new('czasza_proxy', me); s.collection.objects.link(px_); px_.hide_render = True
    # brzeg trzymany linkami: przypięty i sprowadzany kluczem kształtu na ziemię (ku ogonowi i za ślimaka) w skl_f klatek z łagodnym startem;
    # reszta czaszy spada swobodnie i fałduje się na brzegu (szczyt szybciej niż brzeg, jak tkanina bez powietrza)
    brz = [v.index for v in me.vertices if v.index >= (nt - 1) * na and v.index < nt * na]
    vg = px_.vertex_groups.new(name='brzeg'); vg.add(brz, 1.0, 'REPLACE')
    px_.shape_key_add(name='Basis'); kz = px_.shape_key_add(name='ziemia')
    for i in brz:
        c = me.vertices[i].co; kz.data[i].co = Vector((c.x + P['skl_rx'], c.y * 0.85 + P['skl_ry'], -5.0 + 0.3))
    kz.value = 0.0; kz.keyframe_insert('value', frame=1); kz.value = 1.0; kz.keyframe_insert('value', frame=int(P['skl_f']))
    for fc in me.shape_keys.animation_data.action.fcurves if hasattr(me.shape_keys.animation_data.action, 'fcurves') else []:
        for kp in fc.keyframe_points: kp.interpolation = 'SINE'; kp.easing = 'EASE_IN'
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, -DY)); zm = bpy.context.object; zm.name = 'ziemia_kolizja'; zm.hide_render = True; zm.modifiers.new('k', 'COLLISION'); zm.collision.cloth_friction = 20.0
    cl = px_.modifiers.new('cloth', 'CLOTH'); cs = cl.settings; cs.quality = 10; cs.mass = 0.3; cs.air_damping = P['skl_air']
    cs.vertex_group_mass = 'brzeg'; cs.pin_stiffness = 1.0; cs.tension_stiffness = 15; cs.compression_stiffness = P['skl_comp']; cs.shear_stiffness = 5; cs.bending_stiffness = P['skl_bend']
    cc = cl.collision_settings; cc.use_collision = True; cc.distance_min = 0.25; cc.use_self_collision = True; cc.self_distance_min = 0.2
    n_kl = int(P['skl_n']); fk = [1 + round(i * P['skl_dt'] * 60) for i in range(n_kl)]; cl.point_cache.frame_start = 1; cl.point_cache.frame_end = fk[-1] + 1
    s.gravity = (P['skl_g'] * P['skl_gx'], P['skl_g'] * P['skl_gy'], -P['skl_g'])
    for o in ob_cz:
        o.add_rest_position_attribute = True; sd = o.modifiers.new('sd', 'SURFACE_DEFORM'); sd.target = px_
        with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o], selected_editable_objects=[o]): bpy.ops.object.surfacedeform_bind(modifier=sd.name)
    # punkty zaczepu linek: najbliższe wierzchołki rzadkiej kopuły
    pv = [v.co.copy() for v in me.vertices]; zi = [min(range(len(pv)), key=lambda i: (pv[i] - Vector(p)).length) for p in zaczep]
    ST.kamera_bok((-6.0, 0, 21.0), 72.0, 64.0, PX, A)
    for g in bpy.data.objects:
        if g.type not in ('CAMERA', 'LIGHT') and g not in ob_cz: g.hide_render = True
    s.view_settings.exposure = P['cz_ev']; geo = []
    for f in range(1, fk[-1] + 1):
        s.frame_set(f)
        if f in fk:
            i = fk.index(f); ev = px_.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
            geo.append([do_gry(tuple(ev.vertices[k].co)) for k in zi]); zs = [v.co.z for v in ev.vertices]; xs = [v.co.x for v in ev.vertices]
            print('SKL', i, 'f', f, 'z %.2f…%.2f x %.2f…%.2f' % (min(zs), max(zs), min(xs), max(xs))); ST.render(A, 'slimak_czasza_skl_k%d' % i, (0, 0, 0), PX)
    return geo


def jeden(w):
    P.clear(); P.update(P0); P.update(NAJ); P.update(war(w))
    ST.scena(A); s = bpy.context.scene; s.cycles.use_denoising = True
    ob_c, D = cialo(); m_c = ob_c[0].data.materials[0]
    ob_m = [muszla()]
    BAZA_D, OKO_D, BAZA_B, OKO_B = (12.6, 15.8), (11.3, 24.4), (14.6, 15.6), (17.95, 23.5)
    ob_cd = czulek('czulek_d', BAZA_D, OKO_D, 1.25, m_c); ob_cb = czulek('czulek_b', BAZA_B, OKO_B, -1.25, m_c)
    ob_p, kolko, szczyt = pas(bvh(ob_m[0], ob_c[0]))
    ob_cz, zaczep = czasza()
    ST.swiatla()
    if P['wyp_glossy'] < 0.5: bpy.data.objects['wypelnienie'].visible_glossy = False   # runda 4: chłodne wypełnienie bez odbicia (szary odblask na muszli)
    if P['odbl_cieply'] > 0:   # runda 4: odbicia (promienie glossy) widzą ciepłe miodowo-białe otoczenie zamiast szarego tła (szary odblask na muszli)
        w = bpy.context.scene.world; nt = w.node_tree; bg = nt.nodes['Background']; out = nt.nodes['World Output']
        b2 = nt.nodes.new('ShaderNodeBackground'); b2.inputs[0].default_value = ST.srgb(P['odbl_kolor']); b2.inputs[1].default_value = bg.inputs[1].default_value
        lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMixShader'); fm = nt.nodes.new('ShaderNodeMath'); fm.operation = 'MULTIPLY'
        fm.inputs[1].default_value = P['odbl_cieply']; nt.links.new(lp.outputs['Is Glossy Ray'], fm.inputs[0]); nt.links.new(fm.outputs[0], mx.inputs[0])
        nt.links.new(bg.outputs[0], mx.inputs[1]); nt.links.new(b2.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
    if P['blysk'] > 0:
        # Odblask nieba na mokrym ciele i lakierze muszli: tylko odbicia (bez światła rozproszonego), z kierunku wypełnienia studia
        # (niebo z prawej u góry, ST.swiatla: obrót (70, 0, 35)); węższa tarcza niż wypełnienie, więc odblask jest wyraźną plamą, a cienie bez zmian.
        b = ST._swiatlo('blysk', 'SUN', (P['blysk_el'], 0, P['blysk_az']), mieszaj_hex(ST.NIEBO_KOLOR, P['odbl_kolor'], P['blysk_cieply']), P['blysk'], P['blysk_kat'])
        b.visible_diffuse = False; b.visible_transmission = False; b.visible_volume_scatter = False
    obw = None
    if P['obw'] > 0:   # etap B (krytyk r1 luka 5): obwódka górnego konturu muszli: światło z tyłu i z góry, tylko w przebiegu muszli (oddziela muszlę od tła)
        obw = ST._swiatlo('obwodka', 'SUN', (P['obw_el'], 0, P['obw_az']), '#fff4e0', P['obw'], P['obw_kat'])
    G = {'slimak_cialo': ob_c, 'slimak_muszla': ob_m, 'slimak_czulek_d': ob_cd, 'slimak_czulek_b': ob_cb, 'slimak_pas': ob_p, 'slimak_czasza': ob_cz}
    ST.kamera_bok((0, 0, 24.0), 46.0, 52.0, PX, A)
    kotw = {'slimak_czulek_d': (BAZA_D[0], 1.25, BAZA_D[1]), 'slimak_czulek_b': (BAZA_B[0], -1.25, BAZA_B[1]), 'slimak_czasza': tuple(kolko)}
    # chowanie przy przebiegu: (części zasłaniające jako holdout)
    ZASL = {'slimak_pas': ('slimak_muszla', 'slimak_cialo'), 'slimak_czulek_b': ('slimak_cialo',)}
    bpy.context.view_layer.update()   # macierz kamery przed rzutowaniem punktów
    geo = {n: do_gry(k) for n, k in kotw.items()}
    geo.update({'brzeg': [do_gry(p) for p in zaczep], 'kolko': do_gry(kolko), 'szczyt': do_gry(szczyt), 'oko_b': do_gry((OKO_B[0], -1.25, OKO_B[1])),
                'oko_d': do_gry((OKO_D[0], 1.25, OKO_D[1])), 'muszla': do_gry((MUSZLA_C[0], 0, MUSZLA_C[1])), 'pysk': do_gry((17.5, 0, 12.0)),
                'czasza_gora': do_gry((CZ_C[0], 0, CZ_C[1] + CZ_H)), 'czasza_brzeg_z': do_gry((CZ_C[0], 0, CZ_C[1]))[1]})
    json.dump(geo, open(os.path.join(A.out, 'slimak_geo.json'), 'w'), indent=1)
    tylko = [x for x in A.only.split(',') if x]
    for n in CZESCI:
        if tylko and n.replace('slimak_', '') not in tylko: continue
        for g, obs in G.items():
            for o in obs:
                if g == n: o.hide_render = False; o.visible_camera = True; o.is_holdout = False
                elif n == 'slimak_czasza' or g == 'slimak_czasza' or (g == 'slimak_pas'): o.hide_render = True
                elif g in ZASL.get(n, ()): o.hide_render = False; o.visible_camera = True; o.is_holdout = True
                else: o.hide_render = False; o.visible_camera = False; o.is_holdout = False
                # etap B (krytyk r1 luka 1): w przebiegu ciała muszla nie rzuca twardego cienia (czarny półksiężyc pod spiralą migotał przy ruchu muszli); styk zostaje z cieniowania pośredniego
                o.visible_shadow = not (n == 'slimak_cialo' and g == 'slimak_muszla' and P['cien_muszli'] <= 0)
        if obw is not None: obw.hide_render = n != 'slimak_muszla'
        bpy.context.scene.view_settings.exposure = P['cz_ev'] if n == 'slimak_czasza' else 0.0   # etap B (luka 2): czasza bez przepaleń
        ST.render(A, n, kotw.get(n, (0, 0, 0)), PX)
    if SKL:
        geo['skl'] = skladanie(ob_cz, zaczep); geo['skl_dt'] = P['skl_dt']; json.dump(geo, open(os.path.join(A.out, 'slimak_geo_skl.json'), 'w'), indent=1)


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
