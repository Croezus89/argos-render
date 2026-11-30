# -*- coding: utf-8 -*-
"""pszczoła miodna w nowym stylu (22.11.2026, karta `studio/krytyk/seed-pilot/pszczola-KARTA.md`; zastępuje pszczołę z rosliny.py → nosiciele).

Wzór projektantki: wzór (Honeybee, 5 póz); gra pokazuje pszczołę w locie z boku (nosiciel nasion), więc
bierzemy pozę „lot” (4.: odwłok opuszczony, nogi zwisają, skrzydła w górę), wycinek arkusza x 1300–1712, y 100–460, odbity w poziomie
(gra rysuje „głową w prawo”, a `p.dir` odbija). Punkty niżej są w px tego odbitego wycinka (oś y w dół).
Dwa sprite'y jak dotąd (kod gry: ciało, na nim skrzydło machane skalą Y wokół nasady w punkcie (−1, −2) j. od kotwicy ciała):
  `pszczola`: głowa z wielkim czarnym okiem i czułkami, puszysty złoty tułów (włoski), odwłok w złote i ciemnobrązowe pasy (pasy z
              położenia wzdłuż osi odwłoka: te same na powierzchni i na włoskach), nogi zwisające (tylna z szerokim goleniem);
  `pszczola_skrzydlo`: cztery przezroczyste skrzydła z żyłkami (rysunek numpy na płaszczyźnie), kotwica = nasada.
Układ: 1 j. Blendera = 1 j. gry, kamera patrzy w +Y; kotwica ciała (0, 0, 0) = px (235, 198); nasada skrzydeł px (210, 148) = (−1, +2) j.
S = 0,04 j. na px wycinka (ciało bez skrzydeł ok. 13 j. szerokości, jak dotąd).

Użycie: $BLENDER -b -t 2 -P gry/gra8/seed/blender/zestaw/pszczola.py -- --out <katalog> [--only cialo|skrzydlo|klatki] [--cel 300] [--samples 16]
        [--warianty <plik „nazwa<TAB>k=v,…”>] [--wariant k=v,…]
  Strojenie: --cel 300 --samples 16; finał: --cel 420 --samples 64 (eksport: LANCZOS do px 9, bez _z).
"""
import math, os, sys
import numpy as np
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import studio as ST

WARIANTY = ''
if '--warianty' in sys.argv:   # plik wariantów (strojenie lokalne); ST.argumenty go nie zna
    i = sys.argv.index('--warianty'); WARIANTY = sys.argv[i + 1]; del sys.argv[i:i + 2]
A = ST.argumenty()
S = 0.04; XA, YA = 235, 198; PX = 9
NASADA = (210, 148)   # px: nasada skrzydeł (= kotwica sprite'a skrzydła; w grze translate(−1, −2) od kotwicy ciała)
P0 = {
    'zloto': '#d08a10', 'zloto_jas': '#eaa420', 'odw_zl': '#b8700f', 'odw_zl_jas': '#d08a18', 'ciemny': '#2a1a0e', 'odw_ciem': '#1e120a', 'noga': '#1c130d', 'oko': '#060404',
    'wlos': '#df9a1a', 'wlos_jas': '#f2b632', 'wlos_n': 4500, 'wlos_dl': 0.28, 'glowa_wl_n': 1400, 'glowa_wl_dl': 0.12,
    'odw_wl_n': 1800, 'odw_wl_dl': 0.16, 'pas_n': 4.4, 'pas_ciem': 0.46, 'pas_faza': 0.08,
    'odw_r': 2.6, 'tul_r': 1.9, 'noga_r': 2.0, 'skr_sk': 1.0, 'ciem_j': 0.35, 'oko_spec': 0.6, 'oko_rough': 0.2, 'oko_r': 1.0, 'blysk': 1.0, 'sheen': 0.5, 'jas': 1.0,
    'skr_alfa': 0.5, 'skr_kol': '#f6eedf', 'zyl_kol': '#7a4a1e', 'zyl_alfa': 0.9, 'zyl_gr': 1.8, 'skr_brzeg': 0.55,
    'noga_dl': 1.0, 'czul_y': 0.0,   # 23.11: długość nóg (skala od biodra; wzór: nogi zwisają ok. 0,5 j. niżej niż w pierwszym renderze)
    'odw_sheen': -1.0,   # 23.11: połysk aksamitny odwłoka osobno (−1 = jak 'sheen'); mniejszy = ciemne pasy naprawdę ciemne, jak na wzorze
    'spod_ciem': 0.0,   # 23.11: spód tułowia między nogami ciemniejszy (wzór: cień pod tułowiem i odwłokiem, L < 30 jak nogi); 0 = złoty, 1 = ciemny
    'pylek_r': 0.4, 'pylek': '#e2901a', 'pylek_jas': '#f6c244',   # 23.11: koszyczek z pyłkiem na goleni tylnej nogi (mniejszy na środkowej), wzór: pomarańczowy puszek na nogach
    'klatki': 1, 'k1_kat': 62.0, 'k2_kat': 135.0,   # 23.11 (ruch): klatki trzepotu pszczola_skrzydlo_k1/_k2, obrót skrzydeł wokół osi tułowia (stopnie; 0 = poza wzoru); k2 135 zamiast 118: przy 118 skrzydło w dole prawie bokiem (pole 0,35 klatki 0, w zawisie znikało), przy 135 pole 0,53
}
# 23.11.2026 strojenie A–G na Actions (bramka-pszczola.py zielona: G r2-07, 0 czerwonych z 18, wynik 0,27; wybrany zamiast r1-11 (0,25),
# bo ma więcej złota w pasach jak wzór; zielona E r2-06 odrzucona: odwłok prawie cały ciemny, obejście bramki); oko_r 0,9: w renderze końcowym (64 próbki) oko ciemniejsze, O1 1,65 > 1,6, po zmianie 0,72–1,11;
# skrzydła skr_kol #f3e2c0, skr_alfa 0,68 (zamiast #eed3a4, 0,53): na telefonie w grze skrzydeł prawie nie było widać na trawie (W4 23 przy progu 20), teraz W4 34, W1/W2 dalej przy wzorze
NAJ = {"skr_kol": "#f3e2c0", "skr_alfa": 0.68, "zyl_alfa": 0.7914, "zyl_gr": 1.177, "skr_brzeg": 0.3931, "zloto": "#d49618", "odw_zl": "#b87a1a", "odw_zl_jas": "#d08a18", "wlos": "#e0a628", "noga_dl": 1.003, "noga": "#1c130d", "tul_r": 1.787, "czul_y": -6, "odw_r": 2.529, "wlos_dl": 0.246, "pas_n": 4.74, "pas_faza": 0.1324, "ciem_j": 0.1465, "noga_r": 3.321, "odw_sheen": 0.1147, "odw_wl_dl": 0.2516, "pas_ciem": 0.5754, "pylek_r": 0.5276, "spod_ciem": 0.3279, "oko_r": 0.9}
P = dict(P0); P.update(NAJ)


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


def Pc(x, y, g=0.0):   # px wycinka → j. (g: głębokość, ujemna = do kamery)
    return Vector(((x - XA) * S, g, (YA - y) * S))


def czysto():
    ST.scena(A); ST.swiatla()


def rgb(h, j=1.0):
    c = ST.srgb(h); return (c[0] * j, c[1] * j, c[2] * j, 1.0)


def mat(nazwa, kolor, rough=0.5, sheen=0.0, spec=0.5, emisja=0.0):
    m = bpy.data.materials.new(nazwa); m.use_nodes = True; bs = m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = rgb(kolor, P['jas']); bs.inputs['Roughness'].default_value = rough
    if 'Sheen Weight' in bs.inputs: bs.inputs['Sheen Weight'].default_value = sheen
    if 'Specular IOR Level' in bs.inputs: bs.inputs['Specular IOR Level'].default_value = spec
    if emisja: bs.inputs['Emission Color'].default_value = ST.srgb(kolor); bs.inputs['Emission Strength'].default_value = emisja
    return m


def mat_szum(nazwa, k1, k2, rough=0.6, sheen=0.4, skala=6.0):
    """Barwa z szumem między k1 i k2 (włoski: każdy pas nieco inny)."""
    m = mat(nazwa, k1, rough, sheen); N = m.node_tree.nodes; Lk = m.node_tree.links; bs = N['Principled BSDF']
    n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = skala; n.inputs['Detail'].default_value = 4
    r = N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = rgb(k1, P['jas']); r.color_ramp.elements[1].color = rgb(k2, P['jas'])
    r.color_ramp.elements[0].position = 0.35; r.color_ramp.elements[1].position = 0.7
    Lk.new(n.outputs['Fac'], r.inputs['Fac']); Lk.new(r.outputs['Color'], bs.inputs['Base Color']); return m


def mat_pasy(nazwa, p0, d, dl, k_zl, k_zl2, k_ci, rough=0.6, sheen=0.4, cj=1.0):
    """Pasy odwłoka z położenia (współrzędne obiektu, odwłok ma macierz jednostkową): t = (P − p0)·d / dl, pas ciemny w tylnej części
    każdego segmentu (fract(t·n + faza) > 1 − pas_ciem), koniec (t > 0,9) ciemny. Te same pasy na powierzchni i na włoskach."""
    m = mat(nazwa, k_zl, rough, sheen); N = m.node_tree.nodes; Lk = m.node_tree.links; bs = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord'); dot = N.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'; dot.inputs[1].default_value = tuple(d)
    Lk.new(tc.outputs['Object'], dot.inputs[0])
    t = N.new('ShaderNodeMath'); t.operation = 'MULTIPLY_ADD'; t.inputs[1].default_value = 1.0 / dl; t.inputs[2].default_value = -p0.dot(d) / dl
    Lk.new(dot.outputs['Value'], t.inputs[0])
    s = N.new('ShaderNodeMath'); s.operation = 'MULTIPLY_ADD'; s.inputs[1].default_value = P['pas_n']; s.inputs[2].default_value = P['pas_faza']
    Lk.new(t.outputs[0], s.inputs[0])
    fr = N.new('ShaderNodeMath'); fr.operation = 'FRACT'; Lk.new(s.outputs[0], fr.inputs[0])
    kon = N.new('ShaderNodeMath'); kon.operation = 'GREATER_THAN'; kon.inputs[1].default_value = 0.9; Lk.new(t.outputs[0], kon.inputs[0])
    mx = N.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; Lk.new(fr.outputs[0], mx.inputs[0]); Lk.new(kon.outputs[0], mx.inputs[1])
    r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
    e[0].position = 0.0; e[0].color = rgb(k_zl2, P['jas']); e[1].position = 1 - P['pas_ciem'] - 0.06; e[1].color = rgb(k_zl, P['jas'])
    e3 = e.new(1 - P['pas_ciem'] + 0.02); e3.color = rgb(k_ci, P['jas'] * cj); e4 = e.new(1.0); e4.color = rgb(k_ci, P['jas'] * cj * 0.8)
    Lk.new(mx.outputs[0], r.inputs['Fac']); Lk.new(r.outputs['Color'], bs.inputs['Base Color'])
    return m


def kula(nazwa, c, r, m, seg=32, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, location=c); o = bpy.context.object; o.name = nazwa
    o.scale = r; o.rotation_euler = rot; bpy.ops.object.shade_smooth(); o.data.materials.append(m); return o


def wlosy(o, n, dl, m, rozrzut=0.06):
    if n <= 0: return
    o.modifiers.new('wl', 'PARTICLE_SYSTEM'); ps = o.particle_systems[0].settings
    ps.type = 'HAIR'; ps.count = int(n); ps.use_advanced_hair = False; ps.hair_length = dl
    ps.brownian_factor = rozrzut; ps.root_radius = 0.04; ps.tip_radius = 0.004; ps.radius_scale = 1.0; ps.display_step = 3; ps.render_step = 3
    o.data.materials.append(m); ps.material = len(o.data.materials)


def krzywa(nazwa, pkt, r, m):
    """Rurka po punktach (px wycinka, g) z promieniem w każdym punkcie (j.)."""
    cu = bpy.data.curves.new(nazwa, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 1.0; cu.bevel_resolution = 4; cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pkt) - 1)
    for b, (x, y, g), rr in zip(sp.bezier_points, pkt, r):
        b.co = Pc(x, y, g); b.handle_left_type = b.handle_right_type = 'AUTO'; b.radius = rr
    o = bpy.data.objects.new(nazwa, cu); bpy.context.scene.collection.objects.link(o); o.data.materials.append(m); return o


def noga(nazwa, stawy, rm, m):
    """Noga z segmentów (udo, goleń, stopa): w środku segmentu promień rm, w stawie przewężenie (segmenty widać na telefonie)."""
    pk = []; rr = []; k = P['noga_r']; s0 = stawy[0]
    stawy = [tuple(s0[j] + (q[j] - s0[j]) * (P['noga_dl'] if j < 2 else 1.0) for j in range(3)) for q in stawy]
    for i in range(len(stawy) - 1):
        a, b = stawy[i], stawy[i + 1]
        for t, f in ((0.0, 0.55), (0.3, 1.0), (0.7, 0.95)):
            pk.append(tuple(a[j] + (b[j] - a[j]) * t for j in range(3))); rr.append(rm[i] * f * k)
    pk.append(stawy[-1]); rr.append(rm[-1] * 0.5 * k)
    return krzywa(nazwa, pk, rr, m)


def odwlok(m_pasy, p0, p1):
    """Odwłok: rura wzdłuż odcinka p0 → p1 (j.), przekrój elipsa, profil gruszki, lekkie stopnie segmentów (tylny brzeg każdego segmentu
    zachodzi na następny)."""
    d = (p1 - p0); dl = d.length; d.normalize(); u = Vector((0, 1, 0)); v = d.cross(u).normalized()
    nU, nV = 64, 40; V = []; F = []
    for i in range(nU + 1):
        t = i / nU
        prof = max(0.0, math.sin(math.pi * min(1.0, 0.15 + 0.85 * t))) ** 0.45 if t < 0.995 else 0.0   # gruszka: pełna do ok. 3/4, potem zwęża się do żądła
        fr = (t * P['pas_n'] + P['pas_faza']) % 1.0
        stop = 0.955 + 0.045 * fr   # stopnie segmentów
        r = P['odw_r'] * prof * stop; c = p0 + d * (t * dl)
        for j in range(nV):
            a = 2 * math.pi * j / nV
            V.append(tuple(c + v * (r * math.cos(a)) + u * (r * 0.92 * math.sin(a))))
    for i in range(nU):
        for j in range(nV):
            a = i * nV + j; b = i * nV + (j + 1) % nV; F.append((a, b, b + nV, a + nV))
    V.append(tuple(p0 + d * (-0.01))); V.append(tuple(p0 + d * dl)); n0 = len(V) - 2
    for j in range(nV): F.append((n0, (j + 1) % nV, j)); F.append((n0 + 1, nU * nV + j, nU * nV + (j + 1) % nV))
    me = bpy.data.meshes.new('odwlok'); me.from_pydata(V, [], F); me.update()
    for poly in me.polygons: poly.use_smooth = True
    o = bpy.data.objects.new('odwlok', me); bpy.context.scene.collection.objects.link(o); o.data.materials.append(m_pasy); return o, dl


NOGI = {   # px wycinka, g; promienie segmentów (udo, goleń, stopa; × noga_r). 23.11: stawy odczytane z powiększenia wzoru (strojenie B: nogi za długie,
    # biodra za bardzo z przodu); bliższe: przednia (1), środkowa (2), tylna z szerokim goleniem (3); dalsze cienkie (4, 5)
    'noga1': ([(232, 232, -0.9), (225, 282, -1.1), (213, 302, -1.1), (200, 316, -1.0)], [0.13, 0.11, 0.04]),
    'noga2': ([(190, 235, -1.2), (184, 283, -1.4), (176, 316, -1.4), (166, 335, -1.3)], [0.13, 0.11, 0.04]),
    'noga3': ([(157, 215, -1.6), (149, 282, -1.9), (143, 320, -1.9), (132, 343, -1.8)], [0.15, 0.13, 0.05]),
    'noga4': ([(262, 232, 0.9), (258, 262, 1.0), (240, 288, 1.0), (222, 310, 1.0)], [0.08, 0.06, 0.03]),
    'noga5': ([(275, 232, 0.9), (284, 256, 1.0), (278, 276, 1.0), (255, 298, 1.0)], [0.1, 0.08, 0.035]),
}


def cialo():
    czysto()
    ciem = mat('ciemny', P['ciemny'], 0.55, sheen=0.3, spec=0.4)
    sc = P['spod_ciem']; zl_s = '#' + ''.join('%02x' % round(int(P['zloto'][i:i + 2], 16) * (1 - sc) + int(P['ciemny'][i:i + 2], 16) * sc) for i in (1, 3, 5))
    s_ = kula('spod', Pc(250, 228, 0.2), (1.3, 1.4, 1.1), mat_szum('spod', zl_s, P['ciemny'], 0.7, 0.3, 4.0))   # spód tułowia nad nogami (masa między nogami jak na wzorze)
    wlosy(s_, int(P['wlos_n'] * 0.3), P['wlos_dl'] * 0.8, mat_szum('wlos_s', zl_s if sc > 0 else P['wlos'], P['ciemny'], 0.7, 0.3, 7.0), 0.08)
    wl = mat_szum('wlos', P['wlos'], P['wlos_jas'], 0.65, sheen=P['sheen'], skala=9.0)
    # tułów: ciemna kula z gęstymi złotymi włoskami
    t = kula('tulow', Pc(214, 170, 0.0), (P['tul_r'], P['tul_r'] * 0.95, P['tul_r'] * 1.2), mat_szum('tul', P['zloto'], P['ciemny'], 0.7, 0.3, 4.0))
    wlosy(t, P['wlos_n'], P['wlos_dl'], wl, 0.08)
    # głowa: lekko pochylona do przodu, złota twarz (krótkie włoski), duże czarne oko z odblaskiem
    g = kula('glowa', Pc(292, 184, 0.0), (1.4, 1.3, 2.15), mat_szum('glowa', P['zloto'], P['zloto_jas'], 0.7, 0.3, 5.0), rot=(0, math.radians(-14), 0))
    wlosy(g, P['glowa_wl_n'], P['glowa_wl_dl'], wl, 0.05)
    ro = P['oko_r']; oko = mat('oko', P['oko'], P['oko_rough'], spec=P['oko_spec'])
    kula('oko', Pc(275, 182, -0.95), (0.85 * ro, 0.6, 1.3 * ro), oko, 40, rot=(0, math.radians(-12), 0))
    if P['blysk'] > 0:
        kula('blysk', Pc(266, 160, -1.42), (0.16, 0.05, 0.26), mat('blysk', '#ffffff', 0.3, emisja=1.6 * P['blysk']), 12, rot=(0, math.radians(-15), 0))
    kula('zuwaczka', Pc(301, 236, -0.2), (0.32, 0.3, 0.45), mat('zuw', '#3a2414', 0.4), 16, rot=(0, math.radians(20), 0))
    # czułki: trzonek i biczyk z kolankiem
    czm = mat('czulek', '#22160e', 0.35, spec=0.6)
    cy = P['czul_y']   # 23.11 (strojenie A: na wzorze bliższy czułek wznosi się wyżej)
    krzywa('czulek1', [(305, 150, -0.6), (318, 132 - cy * .5, -0.6), (338, 119 - cy, -0.6), (365, 116 - cy, -0.6), (396, 127 - cy * .7, -0.6)], [0.14, 0.12, 0.12, 0.11, 0.11], czm)
    krzywa('czulek2', [(316, 156, 0.5), (330, 147, 0.5), (346, 143, 0.5), (366, 152, 0.5), (382, 168, 0.5)], [0.13, 0.11, 0.11, 0.1, 0.1], czm)
    # odwłok w pasy
    p0 = Pc(205, 182, 0.1); p1 = Pc(86, 285, 0.2); d = (p1 - p0).normalized(); dl = (p1 - p0).length
    mp = mat_pasy('pasy', p0, d, dl, P['odw_zl'], P['odw_zl_jas'], P['odw_ciem'], 0.6, P['sheen'] if P['odw_sheen'] < 0 else P['odw_sheen'], P['ciem_j'])
    o, _ = odwlok(mp, p0, p1); wlosy(o, P['odw_wl_n'], P['odw_wl_dl'], mp, 0.04)
    # nogi (px, g; promień j.): przednia, środkowa, tylna z szerokim goleniem, dalsze ciemniejsze
    nm = mat('noga', P['noga'], 0.38, sheen=0.2, spec=0.6); nd = mat('noga_d', P['noga'], 0.5, spec=0.3)
    for n, (st, rm) in NOGI.items(): noga(n, st, rm, nd if n in ('noga4', 'noga5') else nm)   # tylna (noga3): szeroki goleń (koszyczek)
    if P['pylek_r'] > 0:   # pyłek: puszysta grudka na środku goleni (staw 1 → 2), od strony kamery, wydłużona wzdłuż nogi
        mpy = mat_szum('pylek', P['pylek'], P['pylek_jas'], 0.8, 0.5, 8.0)
        for n, f in (('noga3', 1.0), ('noga2', 0.7)):
            st = NOGI[n][0]; q = [Pc(*st[0][:2]) + (Pc(*s_[:2]) - Pc(*st[0][:2])) * P['noga_dl'] for s_ in st[1:3]]
            c = (q[0] + q[1]) / 2; c.y = (st[1][2] + st[2][2]) / 2 - 0.25; r = P['pylek_r'] * f
            kat = math.atan2(q[1].x - q[0].x, q[1].z - q[0].z)
            pk = kula('pylek_' + n, c, (r, r * 0.8, r * 1.35), mpy, 20, rot=(0, kat, 0)); wlosy(pk, int(260 * f), 0.07, mpy, 0.05)
    ST.kamera_bok(Pc(240, 225), 330 * S, 250 * S, PX, A)
    ST.render(A, 'pszczola', (0, 0, 0), PX)
    # kotwica ziarenka (j. gry od kotwicy ciała, y w dół): między końcami przedniej i środkowej nogi (tam pszczoła trzyma ziarenko);
    # eksport.py przenosi zx, zy do manifestu, gra wiesza ziarenko w tym punkcie
    k = P['noga_dl']; z = [Pc(*NOGI[n][0][0][:2]) + (Pc(*NOGI[n][0][-1][:2]) - Pc(*NOGI[n][0][0][:2])) * k for n in ('noga1', 'noga2')]
    zx, zy = (z[0].x + z[1].x) / 2, -(z[0].z + z[1].z) / 2
    import json; f = os.path.join(A.out, 'pszczola.json'); m = json.load(open(f)); m['zx'] = round(zx, 2); m['zy'] = round(zy, 2); json.dump(m, open(f, 'w'))


# ---------- skrzydła: rysunek numpy (obrys, żyłki) na płaszczyźnie ----------
# obrys: krawędź przednia (od nasady do wierzchołka) i tylna (od nasady do wierzchołka), px wycinka; g: głębokość (prawie 0: kamera
# perspektywiczna powiększa płaszczyzny bliżej niej, a kotwica liczona jest dla g = 0; g tylko ustala, które skrzydło jest z przodu)
SKRZ = [
    ('przednie_bl', [(205, 145), (150, 90), (117, 70), (83, 53), (50, 40), (22, 41), (9, 52)], [(205, 148), (160, 132), (110, 118), (67, 108), (35, 85), (12, 62), (9, 55)], -0.06),
    ('tylne_bl', [(200, 148), (150, 128), (100, 118), (68, 117), (60, 124)], [(200, 152), (140, 153), (100, 148), (68, 135), (60, 126)], -0.03),
    ('przednie_da', [(245, 108), (240, 83), (220, 57), (200, 37), (177, 22), (163, 19), (147, 22), (140, 30)], [(245, 112), (205, 108), (175, 100), (155, 85), (143, 67), (138, 45), (140, 32)], 0.03),
]


def _probkuj(pl, n):
    p = np.array(pl, float); dl = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t = np.linspace(0, dl[-1], n)
    return np.c_[np.interp(t, dl, p[:, 0]), np.interp(t, dl, p[:, 1])]


def rysunek_skrzydla(przod, tyl, R=4):
    """RGBA (H×W×4, 0–1) skrzydła i ramka (px wycinka). Żyłki w układzie (u wzdłuż, v w poprzek) między krawędzią przednią i tylną."""
    n = 60; A_ = _probkuj(przod, n); B_ = _probkuj(tyl, n)
    def pt(u, v):
        i = np.clip(u, 0, 1) * (n - 1); i0 = np.floor(i).astype(int); i1 = np.minimum(i0 + 1, n - 1); f = (i - i0)[..., None]
        a = A_[i0] * (1 - f) + A_[i1] * f; b = B_[i0] * (1 - f) + B_[i1] * f; return a * (1 - np.asarray(v)[..., None]) + b * np.asarray(v)[..., None]
    obrys = np.r_[A_, B_[::-1]]
    x0, y0 = obrys.min(0) - 3; x1, y1 = obrys.max(0) + 3
    W, H = int((x1 - x0) * R), int((y1 - y0) * R)
    yy, xx = np.mgrid[0:H, 0:W]; X = x0 + (xx + 0.5) / R; Y = y0 + (yy + 0.5) / R
    # wnętrze wielokąta (parzystość przecięć) + odległość od brzegu (miękka krawędź)
    wew = np.zeros((H, W), bool); dmin = np.full((H, W), 1e9)
    def odc(p, q):
        dx, dy = q[0] - p[0], q[1] - p[1]; l2 = dx * dx + dy * dy + 1e-9
        t = np.clip(((X - p[0]) * dx + (Y - p[1]) * dy) / l2, 0, 1); return np.hypot(X - p[0] - t * dx, Y - p[1] - t * dy)
    for k in range(len(obrys)):
        p, q = obrys[k], obrys[(k + 1) % len(obrys)]
        c = ((p[1] > Y) != (q[1] > Y)) & (X < (q[0] - p[0]) * (Y - p[1]) / (q[1] - p[1] + 1e-12) + p[0]); wew ^= c
        dmin = np.minimum(dmin, odc(p, q))
    # żyłki: wzdłużne (v stałe) i poprzeczne (u stałe), tworzą komórki jak u pszczoły (komórka brzeżna, trzy podbrzeżne, dyskowe)
    zyl = []
    for v, u0, u1 in ((0.0, 0.0, 0.72), (0.14, 0.02, 0.78), (0.36, 0.04, 0.66), (0.62, 0.06, 0.5), (0.85, 0.1, 0.35)):
        u = np.linspace(u0, u1, 24); zyl.append(pt(u, np.full_like(u, v)))
    for u, v0, v1 in ((0.32, 0.0, 0.62), (0.47, 0.14, 0.36), (0.56, 0.14, 0.62), (0.66, 0.0, 0.36), (0.5, 0.36, 0.85), (0.72, 0.0, 0.14)):
        v = np.linspace(v0, v1, 10); zyl.append(pt(np.full_like(v, u), v))
    u = np.linspace(0.72, 0.9, 10); zyl.append(pt(u, 0.14 * (1 - (u - 0.72) / 0.18) ** 2))   # zamknięcie komórki brzeżnej
    dz = np.full((H, W), 1e9)
    for pl in zyl:
        for k in range(len(pl) - 1): dz = np.minimum(dz, odc(pl[k], pl[k + 1]))
    gr = P['zyl_gr'] / 2   # połowa grubości żyłki (px wycinka); brzegi wygładzone na 1 px tekstury
    a_z = np.clip((gr - dz) * R + 0.5, 0, 1) * P['zyl_alfa']
    a_b = np.clip((0.9 - dmin) * R + 0.5, 0, 1) * P['skr_brzeg'] * wew   # ciemniejszy brzeg skrzydła
    nas = np.hypot(X - przod[0][0], Y - przod[0][1]); mlecz = 1 + 0.5 * np.exp(-nas / 25)   # przy nasadzie gęściej
    a_m = np.clip(P['skr_alfa'] * mlecz, 0, 1) * wew * np.clip(dmin * R + 0.5, 0, 1)
    a_ln = np.clip(np.maximum(a_z * (wew | (dmin < 0.6)), a_b), 0, 1)
    km = np.array(ST.srgb(P['skr_kol'])[:3]) ** (1 / 2.2); kz = np.array(ST.srgb(P['zyl_kol'])[:3]) ** (1 / 2.2)
    al = a_ln + a_m * (1 - a_ln)
    kol = (kz[None, None] * a_ln[..., None] + km[None, None] * (a_m * (1 - a_ln))[..., None]) / np.maximum(al, 1e-6)[..., None]
    rgba = np.dstack([kol, al]); return rgba, (x0, y0, x1, y1)


def zapisz_png(f, arr):
    """PNG RGBA 16 bit wprost z tablicy 0–1 (jak motyl.py)."""
    import struct, zlib
    H, W = arr.shape[:2]
    d = (np.clip(arr, 0, 1) * 65535 + 0.5).astype('>u2').reshape(H, W * 4)
    raw = b''.join(b'\x00' + d[i].tobytes() for i in range(H))
    def blok(t, x): return struct.pack('>I', len(x)) + t + x + struct.pack('>I', zlib.crc32(t + x) & 0xffffffff)
    with open(f, 'wb') as o:
        o.write(b'\x89PNG\r\n\x1a\n' + blok(b'IHDR', struct.pack('>IIBBBBB', W, H, 16, 6, 0, 0, 0))
                + blok(b'IDAT', zlib.compress(raw, 6)) + blok(b'IEND', b''))


def skrzydla(nazwa_spr='pszczola_skrzydlo', kat_obr=0.0):
    """kat_obr: obrót skrzydeł wokół osi tułowia (oś X przez nasadę każdego skrzydła; stopnie): bliższe skrzydła idą w dół do kamery,
    dalsze w dół za tułów (od ok. 90° całe za tułowiem: nie rysujemy go, tułów i tak je zasłania)."""
    czysto()
    kat = os.path.join(A.out, '_tekstury'); os.makedirs(kat, exist_ok=True)
    for nazwa, przod, tyl, g in SKRZ:
        if kat_obr > 90 and g > 0: continue
        sr = np.mean(np.r_[przod, tyl], 0); k = P['skr_sk']   # skala obrysu wokół środka skrzydła
        przod = [tuple(sr + (np.array(q) - sr) * k) for q in przod]; tyl = [tuple(sr + (np.array(q) - sr) * k) for q in tyl]
        rgba, (x0, y0, x1, y1) = rysunek_skrzydla(przod, tyl)
        f = os.path.join(kat, nazwa + '.png'); zapisz_png(f, rgba)
        im = bpy.data.images.load(f); im.colorspace_settings.name = 'sRGB'; im.alpha_mode = 'STRAIGHT'
        m = bpy.data.materials.new(nazwa); m.use_nodes = True; N = m.node_tree.nodes; Lk = m.node_tree.links; bs = N['Principled BSDF']
        t = N.new('ShaderNodeTexImage'); t.image = im; t.interpolation = 'Cubic'; t.extension = 'CLIP'
        Lk.new(t.outputs['Color'], bs.inputs['Base Color']); Lk.new(t.outputs['Alpha'], bs.inputs['Alpha'])
        bs.inputs['Roughness'].default_value = 0.25
        if 'Specular IOR Level' in bs.inputs: bs.inputs['Specular IOR Level'].default_value = 0.35
        V = [tuple(Pc(x0, y1, g)), tuple(Pc(x1, y1, g)), tuple(Pc(x1, y0, g)), tuple(Pc(x0, y0, g))]
        me = bpy.data.meshes.new(nazwa); me.from_pydata(V, [], [(0, 1, 2, 3)]); me.update()
        uv = me.uv_layers.new(name='UV')
        for li, (a, b) in zip(range(4), [(0, 0), (1, 0), (1, 1), (0, 1)]): uv.data[li].uv = (a, b)
        o = bpy.data.objects.new(nazwa, me); bpy.context.scene.collection.objects.link(o); me.materials.append(m)
        if kat_obr:   # obrót wokół osi X przez nasadę skrzydła (bliższe: +kąt, do kamery; dalsze: −kąt, od kamery)
            pv = Pc(*przod[0], g); me.transform(__import__('mathutils').Matrix.Translation(-pv)); o.location = pv
            o.rotation_euler = (math.radians(kat_obr if g < 0 else -kat_obr), 0, 0)
    if kat_obr: ST.kamera_bok(Pc(125, 130), 260 * S, 230 * S, PX, A)
    else: ST.kamera_bok(Pc(118, 92), 250 * S, 170 * S, PX, A)
    ST.render(A, nazwa_spr, tuple(Pc(*NASADA)), PX)


def jeden(w):
    P.clear(); P.update(P0); P.update(NAJ); P.update(war(w))
    if A.only in ('', 'cialo'): cialo()
    if A.only in ('', 'skrzydlo'): skrzydla()
    if A.only in ('', 'skrzydlo', 'klatki') and P['klatki']:
        skrzydla('pszczola_skrzydlo_k1', P['k1_kat']); skrzydla('pszczola_skrzydlo_k2', P['k2_kat'])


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
