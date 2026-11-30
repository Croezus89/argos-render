# -*- coding: utf-8 -*-
"""motyl w nowym stylu (22.11.2026, karta `studio/krytyk/seed-pilot/motyl-KARTA.md`; zastępuje rusałkę pawika z rosliny.py → motyl).

Wzór projektantki: wzór (3 barwy × 5 póz; gra pokazuje motyla z góry z machaniem = kolumny 2–3).
Skrzydło monarchy: rysunek z `motyl_wzor.py` (obrys, żyłki, brzeg z kropkami, barwa ze wzoru) jako tekstura na lekko wygiętej płaszczyźnie
(prawa para skrzydeł od osi ciała w prawo; gra odbija ją na lewo i macha skalą X), oświetlona światłem studia (ST.swiatla), z wypukłymi żyłkami
(bump) i aksamitnym połyskiem łusek (sheen). Trzy barwy jako trzy sprite'y o tym samym obrysie i kotwicy (kod gry wybiera sprite po barwie,
bez barwienia w przeglądarce): `motyl_skrzydlo` (czerwony), `motyl_skrzydlo_zolty`, `motyl_skrzydlo_nieb`. Ciało `motyl_cialo`: brązowe,
puszyste (włoski na tułowiu i głowie), segmentowany odwłok, czułki z buławkami, duże czarne oczy z odblaskiem.
Układ: 1 j. Blendera = 1 j. gry; kamera patrzy w +Y (widok z góry na motyla = płaszczyzna XZ), oś ciała x = 0, kotwica (0, 0, 0) = środek
tułowia (px wycinka wzoru y 117). Skala S = 0,1375 j. na px wycinka wzoru (skrzydło 22 j. szerokości jak dotąd).

Użycie: $BLENDER -b -t 2 -P gry/gra8/seed/blender/zestaw/motyl.py -- --out <katalog> [--only skrzydla|cialo] [--cel 450] [--samples 32]
        [--warianty <plik „nazwa<TAB>k=v,…”>] [--wariant k=v,…]
  Strojenie: --cel 200 --samples 12; finał: --cel 450 --samples 32 (eksport: LANCZOS do px 4, bez _z).
"""
import math, os, sys
import numpy as np
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import studio as ST
import motyl_wzor as MW

WARIANTY = ''
if '--warianty' in sys.argv:   # plik wariantów (strojenie lokalne); ST.argumenty go nie zna
    i = sys.argv.index('--warianty'); WARIANTY = sys.argv[i + 1]; del sys.argv[i:i + 2]
A = ST.argumenty()
S = 0.1375; Y_OS = 117; PX = 4
# pokrętła (strojenie: --warianty / --wariant); klucze z MW.DOMYSLNE idą do rysunku skrzydła
P0 = {
    'jas': 1.0,         # mnożnik barwy tekstury (światło studia rozjaśnia/ściemnia płaską powierzchnię)
    'jas_czerw': 1.0, 'jas_zolty': 1.0, 'jas_nieb': 1.0,   # dodatkowy mnożnik dla barwy (barwy różnie znoszą światło)
    'wyg': 0.010,       # wygięcie skrzydła (głębokość ∝ x²): końce lekko do kamery
    'fala': 0.25,       # drobne pofalowanie wzdłuż promieni (j.)
    'bump': 0.35,       # siła wypukłości żyłek
    'sheen': 0.35, 'rough': 0.55, 'spec': 0.35,
    'tex_r': 4,         # tekstura: px na px wycinka
    'cialo': '#4f2612', 'cialo_jas': '#7a4224', 'cialo_ciem': '#2e1508', 'wlos_n': 700, 'wlos_dl': 0.05, 'tul_r': 2.65, 'odw_r': 1.95,
}
# wynik strojenia (22.11, runda 2 na GitHub Actions, wariant r1-16: bramka A zielona 0 z 23); zastępuje wartości wyjściowe
NAJ = {"jas": 0.8146, "jas_czerw": 1.023, "jas_zolty": 1.497, "jas_nieb": 1.091, "g_czerw": 0.9179, "g_zolty": 0.8105, "g_nieb": 0.7862, "sr_zolty": 0.3316, "sr_nieb": 0.1499, "kontrast": 1.367, "nasada": 0.419, "kom": 9.4, "gamma": 0.8502, "sheen": 0.04073, "spec": 0.128, "odstep_k": 1.315, "braz": "#1c0e06", "cialo": "#38190b"}
P = dict(P0); P.update(MW.DOMYSLNE); P.update(NAJ)


def war(tekst):
    t = (tekst or '').strip()
    if t.startswith('{'):   # GitHub Actions (render.yml) podaje wariant jako JSON; klucze z „_” to dane strojenia
        import json
        return {k: v for k, v in json.loads(t).items() if not k.startswith('_')}
    out = {}
    for kv in (tekst or '').replace(';', ',').split(','):
        if '=' not in kv: continue
        k, v = kv.split('=', 1); k = k.strip(); v = v.strip()
        try: out[k] = float(v) if ('.' in v or 'e' in v.lower()) else int(v)
        except ValueError: out[k] = v
    return out


def czysto():
    ST.scena(A); ST.swiatla()


def zapisz_png(f, arr):
    """PNG RGBA 16 bit wprost z tablicy 0–1 (bez przekształcenia widoku Blendera, które rozjaśniało barwy)."""
    import struct, zlib
    H, W = arr.shape[:2]
    d = (np.clip(arr, 0, 1) * 65535 + 0.5).astype('>u2').reshape(H, W * 4)
    raw = b''.join(b'\x00' + d[i].tobytes() for i in range(H))
    def blok(t, x): return struct.pack('>I', len(x)) + t + x + struct.pack('>I', zlib.crc32(t + x) & 0xffffffff)
    with open(f, 'wb') as o:
        o.write(b'\x89PNG\r\n\x1a\n' + blok(b'IHDR', struct.pack('>IIBBBBB', W, H, 16, 6, 0, 0, 0))
                + blok(b'IDAT', zlib.compress(raw, 6)) + blok(b'IEND', b''))


def obraz(nazwa, arr, kolor=True):
    """Obraz Blendera z tablicy (H×W×4 albo H×W, 0–1, wiersz 0 = góra) przez plik PNG w <out>/_tekstury
    (obraz tylko w pamięci Blender przy renderze generuje od nowa, czyli czarny)."""
    if arr.ndim == 2: arr = np.dstack([arr, arr, arr, np.ones_like(arr)])
    kat = os.path.join(A.out, '_tekstury'); os.makedirs(kat, exist_ok=True); f = os.path.join(kat, nazwa + '.png')
    zapisz_png(f, arr)
    im = bpy.data.images.load(f); im.colorspace_settings.name = 'sRGB' if kolor else 'Non-Color'; im.alpha_mode = 'STRAIGHT'; return im


def material_skrzydla(nazwa, rgba, h):
    m = bpy.data.materials.new(nazwa); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links
    bs = N['Principled BSDF']; uv = N.new('ShaderNodeTexCoord')
    t = N.new('ShaderNodeTexImage'); t.image = obraz(nazwa + '_kol', rgba); t.interpolation = 'Cubic'; t.extension = 'CLIP'
    th = N.new('ShaderNodeTexImage'); th.image = obraz(nazwa + '_wys', h, kolor=False); th.interpolation = 'Cubic'; th.extension = 'CLIP'
    Lk.new(uv.outputs['UV'], t.inputs['Vector']); Lk.new(uv.outputs['UV'], th.inputs['Vector'])
    mul = N.new('ShaderNodeMixRGB'); mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1.0
    mul.inputs[2].default_value = (P['_jas'], P['_jas'], P['_jas'], 1); Lk.new(t.outputs['Color'], mul.inputs[1])
    Lk.new(mul.outputs[0], bs.inputs['Base Color']); Lk.new(t.outputs['Alpha'], bs.inputs['Alpha'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = P['bump']; bp.inputs['Distance'].default_value = 0.08
    Lk.new(th.outputs['Color'], bp.inputs['Height']); Lk.new(bp.outputs['Normal'], bs.inputs['Normal'])
    bs.inputs['Roughness'].default_value = P['rough']
    for k, v in (('Specular IOR Level', P['spec']), ('Sheen Weight', P['sheen']), ('Sheen Roughness', 0.45)):
        if k in bs.inputs: bs.inputs[k].default_value = v
    if 'Sheen Tint' in bs.inputs:
        try: bs.inputs['Sheen Tint'].default_value = (1, 1, 1, 1)
        except TypeError: bs.inputs['Sheen Tint'].default_value = 0.5
    return m


def plaszczyzna(rama, nx=96, ny=120):
    """Siatka w płaszczyźnie XZ pokrywająca ramkę tekstury (px wycinka), UV 0–1, lekko wygięta (końce do kamery, czyli −Y)."""
    x0, y0, x1, y1 = rama; V = []; F = []; UV = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = i / nx, j / ny; cx = x0 + (x1 - x0) * u; cy = y1 - (y1 - y0) * v
            X = cx * S; Z = (Y_OS - cy) * S
            kat = math.atan2(Z, X + 1.0); r = math.hypot(X, Z)
            Y = -P['wyg'] * X * X - P['fala'] * 0.1 * math.sin(kat * 9) * min(1, r / 8)
            V.append((X, Y, Z)); UV.append((u, v))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i; F.append((a, a + 1, a + nx + 2, a + nx + 1))
    me = bpy.data.meshes.new('skrzydlo'); me.from_pydata(V, [], F); me.update()
    uvl = me.uv_layers.new(name='UV')
    for poly in me.polygons:
        for li in poly.loop_indices: uvl.data[li].uv = UV[me.loops[li].vertex_index]
    for poly in me.polygons: poly.use_smooth = True
    o = bpy.data.objects.new('skrzydlo', me); bpy.context.scene.collection.objects.link(o); return o


def skrzydla():
    prm = {k: P[k] for k in MW.DOMYSLNE}
    for barwa, nazwa in (('czerw', 'motyl_skrzydlo'), ('zolty', 'motyl_skrzydlo_zolty'), ('nieb', 'motyl_skrzydlo_nieb')):
        czysto()
        rgba, h, rama = MW.skrzydlo(barwa, int(P['tex_r']), prm)
        P['_jas'] = P['jas'] * P['jas_' + barwa]
        o = plaszczyzna(rama); o.data.materials.append(material_skrzydla(nazwa, rgba, h))
        x0, y0, x1, y1 = rama; w, hh = (x1 - x0) * S, (y1 - y0) * S
        ST.kamera_bok(((x0 + x1) / 2 * S, 0, (Y_OS - (y0 + y1) / 2) * S), w, hh, PX, A)
        ST.render(A, nazwa, (0, 0, 0), PX)


def mat(nazwa, kolor, rough=0.6, sheen=0.0, szum=0.0, kolor2=None, emisja=0.0, spec=None):
    m = bpy.data.materials.new(nazwa); m.use_nodes = True; N = m.node_tree.nodes; Lk = m.node_tree.links; bs = N['Principled BSDF']
    bs.inputs['Base Color'].default_value = ST.srgb(kolor); bs.inputs['Roughness'].default_value = rough
    if 'Sheen Weight' in bs.inputs: bs.inputs['Sheen Weight'].default_value = sheen
    if spec is not None and 'Specular IOR Level' in bs.inputs: bs.inputs['Specular IOR Level'].default_value = spec
    if szum:
        n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = szum * 10; n.inputs['Detail'].default_value = 6
        r = N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = ST.srgb(kolor2 or kolor); r.color_ramp.elements[1].color = ST.srgb(kolor)
        Lk.new(n.outputs['Fac'], r.inputs['Fac']); Lk.new(r.outputs['Color'], bs.inputs['Base Color'])
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6; bp.inputs['Distance'].default_value = 0.05
        Lk.new(n.outputs['Fac'], bp.inputs['Height']); Lk.new(bp.outputs['Normal'], bs.inputs['Normal'])
    if emisja:
        bs.inputs['Emission Color'].default_value = ST.srgb(kolor); bs.inputs['Emission Strength'].default_value = emisja
    return m


def kula(nazwa, c, r, m, seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, location=c); o = bpy.context.object; o.name = nazwa
    o.scale = r; bpy.ops.object.shade_smooth(); o.data.materials.append(m); return o


def Pc(cx, cy, g=0.0):   # px wycinka → j. (g: głębokość, ujemna = do kamery)
    return Vector((cx * S, g, (Y_OS - cy) * S))


def wlosy(o, n, dl, m):
    if n <= 0: return
    o.modifiers.new('wl', 'PARTICLE_SYSTEM'); ps = o.particle_systems[0].settings
    ps.type = 'HAIR'; ps.count = n; ps.use_advanced_hair = False; ps.hair_length = dl
    ps.brownian_factor = 0.06; ps.root_radius = 0.035; ps.tip_radius = 0.004; ps.radius_scale = 1.0; ps.display_step = 3; ps.render_step = 3
    o.data.materials.append(m); ps.material = len(o.data.materials)


def cialo():
    czysto()
    br = mat('cialo', P['cialo'], 0.75, sheen=0.3, szum=1.5, kolor2=P['cialo_ciem'], spec=0.2)
    wl = mat('wlos', P['cialo_jas'], 0.7, sheen=0.4)
    # tułów (puszysty), głowa, odwłok z 8 pierścieni
    t = kula('tulow', Pc(0, 125, 0.1), (P['tul_r'], 1.8, 3.1), br); wlosy(t, int(P['wlos_n']), P['wlos_dl'], wl)
    g = kula('glowa', Pc(0, 95, -0.1), (1.85, 1.25, 1.1), br); pass   # głowa bez włosków: zasłaniały oczy
    n = 7
    for i in range(n):
        k = i / (n - 1); cy = 152 + k * 50; r = P['odw_r'] * (1 - 0.3 * k * k)   # odwłok: zachodzące pierścienie (ciągły, z rowkami)
        kula('odw%d' % i, Pc(0, cy, 0.25), (r, r * 0.8, 0.85), br)
    oko = mat('oko', '#030203', 0.35, spec=0.15); blysk = mat('blysk', '#ffffff', 0.3, emisja=2.0)
    for s in (-1, 1):
        kula('oko%d' % s, Pc(s * 9.2, 92, -1.0), (0.74, 0.62, 0.76), oko, 24)
        kula('blysk%d' % s, Pc(s * 9.2 - 1.4, 89.6, -1.7), (0.17, 0.07, 0.17), blysk, 12)
        # czułek: krzywa od czoła do buławki (wzór: koniec ok. (±40, 24) px wycinka)
        cu = bpy.data.curves.new('czulek%d' % s, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.085; cu.bevel_resolution = 3
        sp = cu.splines.new('BEZIER'); sp.bezier_points.add(2)
        for bpnt, (x, y) in zip(sp.bezier_points, [(3.5, 87), (16, 55), (37, 28)]):
            bpnt.co = Pc(s * x, y, -0.3); bpnt.handle_left_type = bpnt.handle_right_type = 'AUTO'
        oc = bpy.data.objects.new('czulek%d' % s, cu); bpy.context.scene.collection.objects.link(oc); oc.data.materials.append(mat('czm%d' % s, '#3a2416', 0.5))
        bu = kula('bulawka%d' % s, Pc(s * 39.5, 25.5, -0.3), (0.34, 0.3, 0.56), mat('bul%d' % s, '#4a2c18', 0.45), 16)
        bu.rotation_euler = (0, math.radians(s * 52), 0)
    ST.kamera_bok((0, 0, 0.2), 12.5, 29.5, PX, A)
    ST.render(A, 'motyl_cialo', (0, 0, 0), PX)


def jeden(w):
    P.clear(); P.update(P0); P.update(MW.DOMYSLNE); P.update(NAJ); P.update(war(w))
    if A.only in ('', 'skrzydla'): skrzydla()
    if A.only in ('', 'cialo'): cialo()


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
