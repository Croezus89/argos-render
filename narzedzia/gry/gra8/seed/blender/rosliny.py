# -*- coding: utf-8 -*-
"""
sprite'y z Blendera, runda 1 (6.11.2026): konewka, grządka (sucha i mokra), nasiono, kiełek, sadzonka.
Wzór: gry/gra7/burn/blender/ i gry/gra7/wreck/blender/ (Cycles na procesorze, kamera ortograficzna, przezroczyste tło).

Umowa:
- 1 jednostka Blendera = 1 jednostka logiczna gry (układ L w index.html); render PX px na jednostkę (domyślnie 2, nasiono 4).
- Kamera ortograficzna z przodu, lekko z góry (12°), patrzy w +Y; x w prawo, z w górę.
- Każdy obiekt ma punkt zaczepienia (kotwicę) w 3D: rzut kotwicy na obraz trafia do manifestu (ax, ay w px),
  gra rysuje sprite tak, żeby kotwica wypadła w punkcie z kodu (konewka: środek korpusu, rośliny i grządka: środek grządki na ziemi).
- Światło dzienne: ciepłe słońce z lewej góry z przodu, chłodne niebo jako wypełnienie, słońce z tyłu z prawej na krawędzie.
- Tylko materiały proceduralne (szum, kolory), bez tekstur i bez AI.

Użycie (Blender 4.2 LTS):
  $BLENDER -b -P gry/gra8/seed/blender/rosliny.py -- --out <katalog roboczy> [--only konewka,grzadka] [--szybko]
Potem: python3 gry/gra8/seed/blender/eksport.py <katalog roboczy>  (WebP do gry/gra8/seed/sprites/ i manifest.json)
"""
import bpy, math, os, sys, json, argparse
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument('--out', default='/tmp/seed-blender')
ap.add_argument('--only', default='')
ap.add_argument('--szybko', action='store_true')
ap.add_argument('--samples', type=int, default=64)
ap.add_argument('--cel', type=int, default=0)   # runda 5: render w dużej rozdzielczości (najdłuższy bok w px) do przybliżenia; eksport robi z niego też małą wersję
ap.add_argument('--wariant', default='')   # 22.11 (kopczyk): jeden wariant parametrów (JSON z Actions albo k=v,k=v)
ap.add_argument('--warianty', default='')   # 22.11 (kopczyk): plik wariantów „nazwa<TAB>k=v,…” (wiele w jednym procesie, strojenie lokalne)
ap.add_argument('--pp-gat', default='')      # 11.12 (okładka EW): to samo co PP_GAT, z linii poleceń (render na Actions bez zmiennych)
ap.add_argument('--pp-widoki', default='')   # 11.12: to samo co PP_WIDOKI (np. przod)
ap.add_argument('--pp-skos', default='')     # 11.12 (okładka EW, wzór okładki): widok „skos”, lista kątów [[obrót_z, odchył_x], …] w stopniach
A = ap.parse_args(argv)
if A.pp_gat: os.environ['PP_GAT'] = A.pp_gat
if A.pp_widoki: os.environ['PP_WIDOKI'] = A.pp_widoki
if A.pp_skos: os.environ['PP_SKOS'] = A.pp_skos
os.makedirs(A.out, exist_ok=True)
TILT = math.radians(12)
SKALA = [1.0]   # mnożnik rozdzielczości z --cel (kamera ustawia, render zapisuje w meta)


def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


def czysto():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'
    s.cycles.samples = 16 if A.szybko else A.samples
    s.cycles.use_denoising = True
    s.render.film_transparent = True
    s.view_settings.view_transform = 'Standard'; s.view_settings.look = 'None'; s.view_settings.exposure = 0.15
    s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'
    w = bpy.data.worlds.new('niebo'); s.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = srgb('#bcd9f2'); bg.inputs[1].default_value = 0.55
    return s


def slonce(nazwa, rot_deg, kolor, sila, kat=6):
    d = bpy.data.lights.new(nazwa, 'SUN'); d.energy = sila; d.color = srgb(kolor)[:3]; d.angle = math.radians(kat)
    o = bpy.data.objects.new(nazwa, d); bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = [math.radians(a) for a in rot_deg]; return o


def swiatla():
    slonce('slonce', (50, 0, -35), '#fff1d6', 3.2, 5)       # ciepłe z lewej góry z przodu
    slonce('krawedz', (-60, 0, 150), '#e6f0ff', 2.2, 4)     # z tyłu z prawej: jasna krawędź sylwetki
    slonce('dol', (120, 0, 10), '#cfe6b8', 0.35, 20)        # odbicie od trawy od dołu


def swiatla_g():   # G (krytyk oprawy r2, 9.11): miękkie światło zasobów finalnych; ciemność wrzosu i jeża to był cień własny, nie kolor (V kwiatów 0,62 → 0,70)
    swiatla(); slonce('przod', (78, 0, 0), '#fff6ec', 0.7, 30); bpy.data.lights['slonce'].angle = math.radians(20)
    bpy.context.scene.world.node_tree.nodes['Background'].inputs[1].default_value = 0.6


def mat(nazwa, kolor, szorstkosc=0.5, metal=0.0, sheen=0.0, szum=None, bump=0.0, kolor2=None):
    m = bpy.data.materials.new(nazwa); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = szorstkosc; b.inputs['Metallic'].default_value = metal
    if sheen: b.inputs['Sheen Weight'].default_value = sheen
    if szum or kolor2:
        tex = nt.nodes.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value = szum or 0.3; tex.inputs['Detail'].default_value = 8
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].color = srgb(kolor); ramp.color_ramp.elements[1].color = srgb(kolor2 or kolor)
        ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[1].position = 0.7
        nt.links.new(tex.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
        if bump:
            bn = nt.nodes.new('ShaderNodeBump'); bn.inputs['Strength'].default_value = bump
            nt.links.new(tex.outputs['Fac'], bn.inputs['Height']); nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
    else:
        b.inputs['Base Color'].default_value = srgb(kolor)
    return m


def daj(o, m):
    o.data.materials.clear(); o.data.materials.append(m); return o


def gladko(o, poziom=2):
    o.modifiers.new('sub', 'SUBSURF').levels = poziom; o.modifiers['sub'].render_levels = poziom
    for p in o.data.polygons: p.use_smooth = True
    return o


def kamera(srodek, w, h, px):
    s = bpy.context.scene
    c = bpy.data.cameras.new('kam'); c.type = 'ORTHO'; c.ortho_scale = max(w, h)
    o = bpy.data.objects.new('kam', c); s.collection.objects.link(o); s.camera = o
    o.rotation_euler = (math.radians(90) - TILT, 0, 0)
    o.location = Vector(srodek) + Vector((0, -400 * math.cos(TILT), 400 * math.sin(TILT)))
    k = (A.cel / max(w * px, h * px)) if A.cel else 1.0; SKALA[0] = k
    s.render.resolution_x = int(w * px * k); s.render.resolution_y = int(h * px * k); s.render.resolution_percentage = 100
    return o


def render(nazwa, kotwica, px):
    s = bpy.context.scene; bpy.context.view_layer.update()   # macierze kamery po ustawieniu, inaczej kotwica liczy się ze starej pozycji
    co = world_to_camera_view(s, s.camera, Vector(kotwica))
    ax, ay = co.x * s.render.resolution_x, (1 - co.y) * s.render.resolution_y
    s.render.filepath = os.path.join(A.out, nazwa + '.png'); bpy.ops.render.render(write_still=True)
    meta = {'px': round(px * SKALA[0], 4), 'px0': px, 'ax': round(ax, 2), 'ay': round(ay, 2), 'w': s.render.resolution_x, 'h': s.render.resolution_y}
    json.dump(meta, open(os.path.join(A.out, nazwa + '.json'), 'w')); print('RENDER', nazwa, meta)


def walec(nazwa, r1, r2, h, loc, rot=(0, 0, 0), seg=40, m=None):
    bpy.ops.mesh.primitive_cone_add(vertices=seg, radius1=r1, radius2=r2, depth=h, location=loc, rotation=rot)
    o = bpy.context.object; o.name = nazwa
    for p in o.data.polygons: p.use_smooth = True
    if m: daj(o, m)
    return o


def bevel(o, szer=1.2, seg=3):
    b = o.modifiers.new('fz', 'BEVEL'); b.width = szer; b.segments = seg; b.limit_method = 'ANGLE'; return o


# ---------- obiekty ----------
def konewka():
    czysto(); swiatla()
    farba = mat('farba', '#d4502f', 0.3, 0.2, kolor2='#e0623a', szum=0.08)   # czerwono-pomarańczowa: odcina się od zieleni trawy i roślin
    blacha = mat('blacha', '#9aa7ad', 0.35, 0.85)
    ciemna = mat('ciemna', '#8f2f1c', 0.45, 0.2)
    # korpus: lekko zwężający się walec (środek korpusu = kotwica w (0,0,0) przesunięta jak w grze: rr(-34,-26,62,48))
    k = walec('korpus', 25, 22, 44, (0, 0, 0), m=farba); bevel(k, 2.2, 4)
    walec('dno', 25.4, 25.4, 3, (0, 0, -21), m=ciemna)
    bpy.ops.mesh.primitive_torus_add(major_radius=22.2, minor_radius=1.8, location=(0, 0, 22)); daj(bpy.context.object, ciemna)
    # rączka: łuk nad korpusem od tyłu do środka
    bpy.ops.mesh.primitive_torus_add(major_radius=17, minor_radius=2.6, location=(-6, 0, 22), rotation=(math.radians(90), 0, 0), major_segments=48)
    r = bpy.context.object; daj(r, farba)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
    for v in r.data.vertices: v.select = (r.matrix_world @ v.co).z < 23
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.delete(type='VERT'); bpy.ops.object.mode_set(mode='OBJECT')
    # dziobek: od dołu z przodu w prawo do góry, z sitkiem na końcu
    kat = math.radians(32); dl = 58; start = Vector((20, 0, -8)); kier = Vector((math.cos(kat), 0, math.sin(kat)))
    mid = start + kier * dl / 2
    walec('dziobek', 5.2, 3.0, dl, mid, rot=(0, math.radians(90) - kat, 0), m=farba)
    koniec = start + kier * dl
    s = walec('sitko', 3.2, 7.5, 7, koniec + kier * 3, rot=(0, math.radians(90) - kat, 0), m=blacha); bevel(s, 0.8, 2)
    walec('tarcza', 7.6, 7.6, 1.2, koniec + kier * 6.8, rot=(0, math.radians(90) - kat, 0), m=blacha)
    kamera((22, 0, 6), 150, 100, 2); render('konewka', (0, 0, 0), 2)   # kotwica = środek korpusu


def grzadka(mokra=False):
    czysto(); swiatla()
    ziemia = mat('ziemia', '#3f2a1a' if mokra else '#6b4a2e', 0.55 if mokra else 0.92, 0, szum=0.45, bump=0.6,
                 kolor2='#2c1d12' if mokra else '#5a3c24')
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=1, location=(0, 0, 0))
    o = bpy.context.object; o.scale = (50, 30, 13); daj(o, ziemia)
    for p in o.data.polygons: p.use_smooth = True
    tx = bpy.data.textures.new('grudki', 'CLOUDS'); tx.noise_scale = 0.35
    d = o.modifiers.new('grudki', 'DISPLACE'); d.texture = tx; d.strength = 0.08; d.mid_level = 0.5
    o.modifiers.new('sub', 'SUBSURF').levels = 1
    # kamyki na brzegu (stałe miejsca, żeby obie wersje się pokrywały)
    kam = mat('kamyk', '#8d8579', 0.7, 0)
    for i, (x, y, r) in enumerate([(-38, -8, 2.6), (-22, -22, 2.0), (31, -16, 2.4), (42, -4, 1.8), (6, -26, 1.6)]):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r, location=(x, y, 3.5))
        k = bpy.context.object; k.scale = (1.2, 1, 0.7); daj(k, kam)
    # dół grządki ucięty płaszczyzną ziemi (z < 0 niewidoczne, ziemia w grze rysuje się pod spodem)
    b = o.modifiers.new('ciecie', 'BOOLEAN')
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -50)); c = bpy.context.object; c.scale = (200, 200, 100); c.hide_render = True
    b.object = c; b.operation = 'DIFFERENCE'
    kamera((0, 0, 4), 110, 50, 2); render('grzadka_mokra' if mokra else 'grzadka', (0, 0, 0), 2)


def nasiono():
    czysto(); swiatla()
    lup = mat('lupina', '#c9a26a', 0.55, 0, szum=1.2, kolor2='#a77c45', bump=0.2)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1, location=(0, 0, 4))
    o = bpy.context.object; o.scale = (7, 5, 4.6); o.rotation_euler = (0, math.radians(-12), 0); daj(o, lup)
    for p in o.data.polygons: p.use_smooth = True
    kamera((0, 0, 4), 22, 14, 4); render('nasiono', (0, 0, 0), 4)


def lisc(nazwa, loc, dl, sz, rot, m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=loc)
    o = bpy.context.object; o.name = nazwa; o.scale = (dl, sz * 0.3, sz); o.rotation_euler = rot; daj(o, m)   # płaszczyzna liścia w XZ: widać ją z przodu
    for p in o.data.polygons: p.use_smooth = True
    sb = o.modifiers.new('wygiecie', 'SIMPLE_DEFORM'); sb.deform_method = 'BEND'; sb.angle = math.radians(30); sb.deform_axis = 'Y'
    return o


def kielek():
    czysto(); swiatla()
    lodyga = mat('lodyga', '#5fae4f', 0.5, 0, sheen=0.3)
    lisce = mat('liscienie', '#6cc25a', 0.45, 0, sheen=0.5, szum=0.6, kolor2='#82d46a')
    walec('lodyga', 1.6, 1.1, 34, (0, 0, 17), m=lodyga)
    lisc('l1', (-9, 0, 34), 10, 5.5, (0, math.radians(-25), 0), lisce)
    lisc('l2', (9, 0, 37), 10, 5.5, (0, math.radians(25), math.radians(180)), lisce)
    kamera((0, 0, 22), 46, 50, 3); render('kielek', (0, 0, 0), 3)


def korona(srodek, r, m, ziarno):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=r, location=srodek)
    o = bpy.context.object; daj(o, m)
    tx = bpy.data.textures.new('liscie%d' % ziarno, 'VORONOI'); tx.noise_scale = r * 0.018 + 0.12
    d = o.modifiers.new('kepki', 'DISPLACE'); d.texture = tx; d.strength = r * 0.22; d.mid_level = 0.6
    for p in o.data.polygons: p.use_smooth = True
    return o


def sadzonka():
    czysto(); swiatla()
    kora = mat('kora', '#6b4528', 0.8, 0, szum=0.9, kolor2='#5a381f', bump=0.4)
    liscie = mat('liscie', '#4f9c45', 0.6, 0, sheen=0.4, szum=0.12, kolor2='#62b350', bump=0.3)
    walec('pien', 4.2, 2.2, 70, (0, 0, 35), m=kora)
    walec('galaz1', 1.8, 0.9, 24, (-8, 0, 58), rot=(0, math.radians(-40), 0), m=kora)
    walec('galaz2', 1.8, 0.9, 22, (8, 0, 62), rot=(0, math.radians(42), 0), m=kora)
    for i, (x, z, r) in enumerate([(0, 98, 26), (-20, 82, 18), (19, 85, 19), (-6, 116, 15), (10, 112, 14)]):
        korona((x, -2 if i % 2 else 2, z), r, liscie, i)
    kamera((0, 0, 66), 96, 140, 2); render('sadzonka', (0, 0, 0), 2)


# ---------- runda 2 (6.11): 15 gatunków drzew (las w tle, sadzonka obecnego gatunku, obrazek na karcie nowego gatunku) ----------
def stos_stozkow(z0, h, r0, n, m, ziarno, ostre=1.0):   # iglaste: stożki od dołu do góry, każdy węższy
    for k in range(n):
        t = k / max(1, n - 1); r = r0 * (1 - 0.8 * t); hz = h / n * 1.9
        bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=r, radius2=r * 0.08, depth=hz, location=(0, 0, z0 + h * t * 0.86 + hz / 2))
        o = bpy.context.object; daj(o, m)
        tx = bpy.data.textures.new('igly%d_%d' % (ziarno, k), 'VORONOI'); tx.noise_scale = 0.18
        d = o.modifiers.new('igly', 'DISPLACE'); d.texture = tx; d.strength = 2.4 * ostre; d.mid_level = 0.6
        o.modifiers.new('sub', 'SUBSURF').levels = 1
        for pp in o.data.polygons: pp.use_smooth = True


def drzewo_gatunek(i, nazwa, typ, korona_kol, korona_kol2, pien_kol, h=130, sz=1.0, kepki=None, pien_r=5.0, plik=None, dodatki=None):
    czysto(); swiatla()
    kora = mat('kora', pien_kol, 0.8, 0, szum=0.9, kolor2=pien_kol, bump=0.4)
    lis = mat('liscie', korona_kol, 0.6, 0, sheen=0.4, szum=0.12, kolor2=korona_kol2, bump=0.3)
    if typ == 'brzoza':
        kora = mat('kora_brzozy', '#f2efe6', 0.6, 0, szum=2.2, kolor2='#2b2a28', bump=0.3)   # biała kora z ciemnymi plamami
        kora.node_tree.nodes['Color Ramp'].color_ramp.elements[0].position = 0.57; kora.node_tree.nodes['Color Ramp'].color_ramp.elements[1].position = 0.6
    if typ in ('lisciaste', 'brzoza', 'wisnia'):
        walec('pien', pien_r, pien_r * 0.5, h * 0.62, (0, 0, h * 0.31), m=kora)
        walec('g1', pien_r * 0.4, pien_r * 0.2, h * 0.22, (-h * 0.07, 0, h * 0.5), rot=(0, math.radians(-38), 0), m=kora)
        walec('g2', pien_r * 0.4, pien_r * 0.2, h * 0.2, (h * 0.07, 0, h * 0.53), rot=(0, math.radians(40), 0), m=kora)
        for j, (x, z, r) in enumerate(kepki):
            korona((x * sz, -2 if j % 2 else 2, z), r * sz, lis, 100 * i + j)
    elif typ == 'wierzba':
        walec('pien', pien_r, pien_r * 0.6, h * 0.55, (0, 0, h * 0.27), m=kora)
        for j, (x, z, r) in enumerate(kepki):
            o = korona((x, 0, z), r, lis, 100 * i + j); o.scale = (1.0, 0.8, 1.35)
            tw = bpy.data.textures.new('witki%d' % j, 'WOOD'); tw.wood_type = 'BANDNOISE'; tw.noise_scale = 0.6
            dw = o.modifiers.new('witki', 'DISPLACE'); dw.texture = tw; dw.strength = 4.0; dw.direction = 'X'
    elif typ == 'iglaste':
        walec('pien', pien_r, pien_r * 0.4, h * 0.95, (0, 0, h * 0.47), m=kora)
        stos_stozkow(h * 0.08, h * 0.9, 46 * sz, 7, lis, i)   # 6.11 r2: szerzej i gęściej (5 wąskich stożków wyglądało jak wieżyczka)
    elif typ == 'sosna':
        walec('pien', pien_r, pien_r * 0.55, h * 0.8, (0, 0, h * 0.4), m=kora)
        for j, (x, z, r) in enumerate(kepki):
            o = korona((x, 0, z), r, lis, 100 * i + j); o.scale = (1.25, 1.0, 0.62)
    elif typ == 'sekwoja':
        walec('pien', pien_r, pien_r * 0.35, h * 0.98, (0, 0, h * 0.49), m=kora)
        stos_stozkow(h * 0.34, h * 0.66, 32 * sz, 7, lis, i, ostre=0.8)
    if dodatki: dodatki(h, sz, kepki)   # runda 5: owoce na koronie (jarzębina)
    kamera((0, 0, h * 0.55), 120 * max(1.0, sz), h * 1.12, 2); render(plik or 'drzewo_%d' % i, (0, 0, 0), 2)


KR = [(0, 98, 26), (-22, 82, 19), (21, 85, 20), (-7, 116, 16), (11, 112, 15)]
GAT = [   # (nazwa, typ, kolor korony, kolor 2, kora, wysokość, szerokość, kępki, promień pnia)
    ('oak', 'lisciaste', '#4f8f3e', '#62a64c', '#6b4528', 130, 1.15, KR + [(-30, 96, 15), (30, 98, 15)], 6),
    ('birch', 'brzoza', '#9cc65a', '#b5d86c', '#f2efe6', 145, 0.8, [(0, 112, 18), (-14, 96, 14), (14, 100, 14), (0, 128, 13)], 3.6),
    ('pine', 'sosna', '#2f6b3a', '#3f7d45', '#a5603a', 150, 1.0, [(0, 132, 22), (-18, 120, 15), (17, 124, 15)], 4.6),
    ('maple', 'lisciaste', '#d2622a', '#e8873a', '#5e3b22', 128, 1.05, KR, 5.4),
    ('beech', 'lisciaste', '#6a9a3a', '#86b04a', '#8f8a80', 140, 0.95, [(0, 104, 24), (-16, 88, 18), (16, 90, 18), (0, 124, 18)], 5.2),
    ('spruce', 'iglaste', '#2c5a3a', '#3a6e45', '#5a3a24', 140, 1.0, None, 4.4),
    ('willow', 'wierzba', '#8fbf5a', '#a8d06a', '#6a5236', 120, 1.2, [(0, 92, 30), (-24, 82, 22), (24, 84, 22)], 6),
    ('cherry', 'wisnia', '#f2a7c3', '#fbd3e1', '#5a3328', 118, 1.05, KR, 5),
    ('linden', 'lisciaste', '#8db842', '#a4c95a', '#6b4a2e', 138, 1.0, [(0, 100, 27), (-18, 86, 20), (18, 88, 20), (0, 122, 19)], 5.6),
    ('ash', 'lisciaste', '#5c9b4c', '#77b25e', '#7d7468', 136, 1.0, [(0, 106, 18), (-20, 92, 15), (20, 94, 15), (-9, 120, 13), (12, 118, 13), (0, 88, 14)], 4.6),
    ('larch', 'iglaste', '#c9a43a', '#dcbb52', '#6b4528', 140, 0.85, None, 4),
    ('elm', 'lisciaste', '#4d8a45', '#62a052', '#6b4a32', 135, 1.2, [(-24, 112, 20), (24, 112, 20), (0, 116, 22), (-12, 96, 15), (12, 96, 15)], 5.2),
    ('chestnut', 'lisciaste', '#3f7a35', '#548f43', '#5a3a26', 132, 1.15, KR + [(-26, 100, 16), (26, 100, 16), (0, 82, 18)], 6.4),
    ('sequoia', 'sekwoja', '#355f35', '#45743f', '#9a4a2c', 175, 1.0, None, 7.5),
    ('ancient', 'lisciaste', '#3c6e34', '#4f8540', '#4f3422', 140, 1.45, KR + [(-34, 92, 18), (34, 94, 18), (-20, 112, 16), (22, 114, 16)], 10),
]


def drzewa():
    for i, g in enumerate(GAT):
        drzewo_gatunek(i, g[0], g[1], g[2], g[3], g[4], h=g[5], sz=g[6], kepki=g[7], pien_r=g[8])


# ---------- runda 3 (6.11): teren: wzgórza na horyzoncie i kępki trawy na pierwszym planie ----------
def wzgorza():   # r2 (6.11): więcej nachodzących wzgórz na różnych głębokościach (bez szwów), kadr od ziemi w górę (bez dolnych połówek)
    czysto(); swiatla()
    import random; random.seed(8)
    dal = mat('wzgorza_dal', '#86b884', 0.95, 0, szum=0.04, kolor2='#97c493')
    blisko = mat('wzgorza', '#64a050', 0.9, 0, szum=0.06, kolor2='#78b25c', bump=0.15)
    for (y0, m, hmax, n) in [(330, dal, 95, 9), (150, blisko, 58, 11)]:
        for k in range(n):
            x = -470 + k * 940 / (n - 1) + random.uniform(-40, 40); r = random.uniform(110, 170); h = random.uniform(hmax * 0.5, hmax)
            bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=1, location=(x, y0 + random.uniform(-60, 60), 0))
            o = bpy.context.object; o.scale = (r, 90, h); daj(o, m)
            for pp in o.data.polygons: pp.use_smooth = True
    lis = mat('drzewka', '#4f8f45', 0.8, 0, szum=0.2, kolor2='#5f9f50')
    for k in range(30):
        x = random.uniform(-420, 420); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=random.uniform(6, 11), location=(x, 75, random.uniform(14, 34))); daj(bpy.context.object, lis)
    kamera((0, 0, 100), 820, 200, 1.5); render('wzgorza', (0, 0, 0), 1.5)


def _holdout_pod(z0=0.0):   # niebo r1 (karta nieba 19.11, L1): płaska podstawa chmury = wszystko poniżej z0 niewidoczne (Holdout), kłębki spodu zostają nad z0
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, z0 - 500)); o = bpy.context.object; o.scale = (2000, 2000, 1000); o.is_holdout = True; return o


def mat_chmury(nazwa, spod, cialo, szczyt, z0, z1, bump=0.35, skala=0.18):
    """Principled bez połysku; barwa z wysokości w świecie (spód → ciało → ciepły szczyt) + drobny szum jasności i wypukłości (faktura kłębków)."""
    m = bpy.data.materials.new(nazwa); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 1.0; b.inputs['Specular IOR Level'].default_value = 0.0; b.inputs['Sheen Weight'].default_value = 0.4
    g = nt.nodes.new('ShaderNodeNewGeometry'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(g.outputs['Position'], sep.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = z0; mr.inputs['From Max'].default_value = z1; nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    sz = nt.nodes.new('ShaderNodeTexNoise'); sz.inputs['Scale'].default_value = skala; sz.inputs['Detail'].default_value = 6; sz.inputs['Roughness'].default_value = 0.6
    nt.links.new(g.outputs['Position'], sz.inputs['Vector'])
    dod = nt.nodes.new('ShaderNodeMath'); dod.operation = 'ADD'; dod.use_clamp = True
    sk = nt.nodes.new('ShaderNodeMath'); sk.operation = 'MULTIPLY_ADD'; sk.inputs[1].default_value = 0.22; sk.inputs[2].default_value = -0.11
    nt.links.new(sz.outputs['Fac'], sk.inputs[0]); nt.links.new(mr.outputs['Result'], dod.inputs[0]); nt.links.new(sk.outputs[0], dod.inputs[1])
    rp = nt.nodes.new('ShaderNodeValToRGB'); e = rp.color_ramp.elements
    e[0].position = 0.0; e[0].color = srgb(spod); e[1].position = 1.0; e[1].color = srgb(szczyt); x = e.new(0.42); x.color = srgb(cialo)
    nt.links.new(dod.outputs[0], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], b.inputs['Base Color'])
    if bump:
        bn = nt.nodes.new('ShaderNodeBump'); bn.inputs['Strength'].default_value = bump; bn.inputs['Distance'].default_value = 1.0
        sz2 = nt.nodes.new('ShaderNodeTexNoise'); sz2.inputs['Scale'].default_value = skala * 4; sz2.inputs['Detail'].default_value = 4; nt.links.new(g.outputs['Position'], sz2.inputs['Vector'])
        nt.links.new(sz2.outputs['Fac'], bn.inputs['Height']); nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
    return m


def swiatla_chmur(cieplo='#fff1d6', sila=3.0, wyp='#9cc3ee', wyp_sila=1.2, tlo='#bcd9f2', tlo_sila=0.5):
    """Słońce z góry i lekko z prawej (ciepły szczyt), wypełnienie z dołu kolorem nieba (błękitny spód), tło nieba jako światło otoczenia."""
    slonce('slonce', (28, 0, 20), cieplo, sila, 12)
    slonce('dol', (160, 0, 0), wyp, wyp_sila, 40)
    bg = bpy.context.scene.world.node_tree.nodes['Background']; bg.inputs[0].default_value = srgb(tlo); bg.inputs[1].default_value = tlo_sila


def cumulus(seed, szer, wys, m, n_cialo=7, n_klebki=70, n_spod=12, r_kl=(3.0, 8.0), r_sp=(3.0, 6.0), kopula=0.36, skrz=0.34):
    """Cumulus z płaską podstawą (z = 0): profil wysokości h(t) = kopuła na środkowej 1/3 + niskie, długie skrzydła; ciało ze spłaszczonych elipsoid
    dotykających profilu, kłębki (kalafior) na wierzchu, drobne spłaszczone kule wzdłuż spodu (postrzępiony brzeg)."""
    import random; random.seed(seed); pol = szer / 2; ciala = []
    def h(t): return wys * (skrz + (1 - skrz) * math.exp(-(t / kopula) ** 2)) * (1 - 0.55 * max(0.0, abs(t) - 0.75) / 0.25)
    for k in range(n_cialo):
        t = -0.86 + 1.72 * (k + random.uniform(0.3, 0.7)) / n_cialo; x = t * pol; hz = h(t) * random.uniform(0.92, 1.05)
        rz = hz * 0.62; rx = max(rz * 1.5, pol / n_cialo * 1.9); z = hz - rz
        ciala.append((x, z, rx, rz)); kula((x, random.uniform(-3, 3), z), (rx, rz * 1.1, rz), m, 40)
    for k in range(n_klebki):   # kłębki: punkt na górnej części elipsy ciała, od strony kamery; większe w kopule
        x, z, rx, rz = random.choice(ciala); a = random.uniform(0.2, math.pi - 0.2); r = random.uniform(*r_kl) * (0.6 + 0.6 * rz / (wys * 0.62))
        kula((x + math.cos(a) * rx * 0.85, -rz * 0.45 + random.uniform(-2, 2), z + math.sin(a) * rz * 0.85), (r * 1.1, r, r * 0.9), m, 24)
    for k in range(n_spod):   # postrzępiony spód: drobne spłaszczone kule tuż nad podstawą, aż do końców skrzydeł
        x = random.uniform(-pol * 0.97, pol * 0.97); r = random.uniform(*r_sp)
        kula((x, -random.uniform(4, 9), r * 0.2), (r * 1.8, r, r * 0.5), m, 20)
    _holdout_pod(0.0)


def chmury():   # niebo r1 (karta nieba 19.11, L1): płaskie, szerokie cumulusy (W/H 3–4) z kłębkami, ciepłym szczytem i błękitnym spodem zamiast zlepków kul
    for v, (szer, wys, nk, kop) in enumerate([(128, 40, 6, 0.23), (136, 37, 7, 0.34), (124, 33, 6, 0.34)]):
        czysto(); swiatla_chmur(tlo='#a3cbf6', tlo_sila=0.6); bpy.context.scene.view_settings.exposure = -0.2
        m = mat_chmury('chmura', '#7cb8ec', '#eef3f9', '#fff4e2', 0, wys * 0.95)
        cumulus(41 + v, szer, wys, m, nk, kopula=kop); kamera((0, 0, wys * 0.45), szer + 16, wys + 14, 2); render('chmura_%d' % v, (0, 0, wys * 0.45), 2)


def chmura_deszcz():   # niebo r1 (karta nieba 19.11, L5): chmurka podlewająca tej samej budowy co cumulus, szersza (ok. 100 j.), spód ciemniejszy i chłodniejszy
    czysto(); swiatla_chmur(tlo='#a3cbf6', tlo_sila=0.6); bpy.context.scene.view_settings.exposure = -0.1
    m = mat_chmury('chmura_d', '#86bdec', '#f6f9fc', '#fffaf2', 0, 36)
    cumulus(78, 88, 54, m, 6, 80, 10, (2.0, 4.5), (3.0, 5.0), kopula=0.22, skrz=0.28); kamera((0, 0, 24), 100, 64, 2.5); render('chmura_deszcz', (0, 0, 2), 2.5)   # niebo-b (D1): wyższa kopuła


BURZA_VOL = {'elip': [(-10, 0, 20, 112, 45, 16), (10, 0, 40, 92, 42, 20), (0, 0, 60, 74, 38, 20), (15, 0, 80, 55, 34, 26)],   # (x, y, z, ax, ay, az): pasy kłębów jak na wzorze (dolny szeroki, środkowe, kopuła)
             'albedo': '#98a2b4', 'nskala': 0.06, 'nrozc': (0.55, 1, 1.6), 'amp': 1.3, 'thr': 0.05, 'szer': 0.2, 'D': 0.45, 'slonce': 50.0, 'tlo_sila': 0.06, 'ekspo': -1.9}


def mat_burza_vol(p):
    """Objętość (Principled Volume) w sześcianie: gęstość = max(1 − |(p − c)/a|) po elipsoidach + szum fBm rozciągnięty w poziomie (smugi i strzępy jak na wzorze), bez siatek z kul."""
    m = bpy.data.materials.new('burza_vol'); m.use_nodes = True; nt = m.node_tree; N, Ln = nt.nodes.new, nt.links.new
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n)
    out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
    pv = N('ShaderNodeVolumePrincipled'); pv.inputs['Color'].default_value = srgb(p['albedo']); pv.inputs['Anisotropy'].default_value = 0.0
    pos = N('ShaderNodeTexCoord').outputs['Object']; ksz = None
    for (x, y, z, ax, ay, az) in p['elip']:
        s1 = N('ShaderNodeVectorMath'); s1.operation = 'SUBTRACT'; s1.inputs[1].default_value = (x, y, z); Ln(pos, s1.inputs[0])
        s2 = N('ShaderNodeVectorMath'); s2.operation = 'MULTIPLY'; s2.inputs[1].default_value = (1 / ax, 1 / ay, 1 / az); Ln(s1.outputs[0], s2.inputs[0])
        s3 = N('ShaderNodeVectorMath'); s3.operation = 'LENGTH'; Ln(s2.outputs[0], s3.inputs[0])
        s4 = N('ShaderNodeMath'); s4.operation = 'SUBTRACT'; s4.inputs[0].default_value = 1.0; Ln(s3.outputs['Value'], s4.inputs[1])
        if ksz is None: ksz = s4.outputs[0]
        else: mx = N('ShaderNodeMath'); mx.operation = 'MAXIMUM'; Ln(ksz, mx.inputs[0]); Ln(s4.outputs[0], mx.inputs[1]); ksz = mx.outputs[0]
    ns = N('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = p['nskala']; ns.inputs['Detail'].default_value = 12; ns.inputs['Roughness'].default_value = 0.62
    if 'Distortion' in ns.inputs: ns.inputs['Distortion'].default_value = 0.2
    rz = N('ShaderNodeVectorMath'); rz.operation = 'MULTIPLY'; rz.inputs[1].default_value = tuple(p['nrozc']); Ln(pos, rz.inputs[0]); Ln(rz.outputs[0], ns.inputs['Vector'])
    sz = N('ShaderNodeMath'); sz.operation = 'MULTIPLY_ADD'; sz.inputs[1].default_value = p['amp']; sz.inputs[2].default_value = -0.5 * p['amp']; Ln(ns.outputs['Fac'], sz.inputs[0])
    su = N('ShaderNodeMath'); su.operation = 'ADD'; Ln(ksz, su.inputs[0]); Ln(sz.outputs[0], su.inputs[1])
    mr = N('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = p['thr']; mr.inputs['From Max'].default_value = p['thr'] + p['szer']; mr.inputs['To Max'].default_value = p['D']
    Ln(su.outputs[0], mr.inputs['Value']); Ln(mr.outputs['Result'], pv.inputs['Density']); Ln(pv.outputs['Volume'], out.inputs['Volume'])
    return m


def chmura_burza(p=None):   # niebo-burza (20.11, wzór 18.11: 3 ciemne kłęby): chmura z objętości zamiast kul (bez widocznych kul), pasy kłębów, jasne strzępy na szczytach pasów, ciemny spód z samocienia; W/H ok. 2,3
    p = p or BURZA_VOL; s = czysto(); s.cycles.samples = 48; s.cycles.volume_bounces = 1
    swiatla_chmur('#f2f4fa', p['slonce'], '#5a6578', 0.05, '#7c8698', p['tlo_sila']); s.view_settings.exposure = p['ekspo']
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0)); o = bpy.context.object; o.scale = (360, 120, 260)   # domena objętości (współrzędne obiektu = świat)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.data.materials.append(mat_burza_vol(p))
    kamera((0, 0, 60), 300, 160, 1.6); render('chmura_burza', (0, 0, 20), 1.6)


def slonce_tlo():   # niebo r1 (karta nieba 19.11, L3/N5): tarcza tej samej barwy (N3), miękki brzeg (alfa 1 → 0 na 0,83 R … 1,0 R)
    czysto(); R = 30
    m = bpy.data.materials.new('slonce'); m.use_nodes = True; nt = m.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF'])
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = srgb('#ffe58a'); em.inputs['Strength'].default_value = 1.6
    tc = nt.nodes.new('ShaderNodeTexCoord'); dl = nt.nodes.new('ShaderNodeVectorMath'); dl.operation = 'LENGTH'; nt.links.new(tc.outputs['Object'], dl.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; mr.inputs['From Min'].default_value = 0.83 * R; mr.inputs['From Max'].default_value = 1.0 * R
    nt.links.new(dl.outputs['Value'], mr.inputs['Value'])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(mr.outputs['Result'], mx.inputs[0]); nt.links.new(em.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    bpy.ops.mesh.primitive_circle_add(vertices=128, radius=R, fill_type='NGON', location=(0, 0, 0)); o = bpy.context.object; daj(o, m)
    o.rotation_euler = (math.radians(90) - TILT, 0, 0)   # płaski dysk prostopadle do kamery
    kamera((0, 0, 0), 70, 70, 2); render('slonce', (0, 0, 0), 2)


def kepki_trawy():
    import random
    for v in range(3):
        czysto(); swiatla(); random.seed(20 + v)
        tr = mat('trawa', '#4f9a3c', 0.7, 0, sheen=0.4, szum=0.5, kolor2='#7cc05a')
        for k in range(14 + 4 * v):
            a = random.uniform(-0.5, 0.5); h = random.uniform(10, 20); x = random.uniform(-10, 10)
            walec('zdzblo', 1.1, 0.05, h, (x + math.sin(a) * h / 2, random.uniform(-3, 3), math.cos(a) * h / 2), rot=(0, a, 0), seg=6, m=tr)
        kamera((0, 0, 10), 36, 26, 3); render('trawa_%d' % v, (0, 0, 0), 3)


# ---------- runda 4 (6.11, czwarta opinia projektantki): rośliny z różnych grup, losowane od początku (kwiaty, krzewy, drzewa, rzadkie) ----------
# Kwiaty i krzewy w tym samym stylu co drzewa (te same światła i materiały proceduralne). Kwiaty twarzą do kamery (płatki w płaszczyźnie XZ), kotwica u nasady.
# „mloda” = młoda roślinka na etap 2 (zamiast sadzonki drzewa), żeby do końca nie było wiadomo, co wyrośnie.
def emisja(m, kolor, sila):
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = srgb(kolor); b.inputs['Emission Strength'].default_value = sila; return m


def platek(c, dl, sz, kat, m, grub=1.4, odl=0.9, zgiecie=18):   # płatek w płaszczyźnie XZ, wychodzi ze środka c pod kątem kat (stopnie)
    k = math.radians(kat)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1, location=(c[0] + math.cos(k) * dl * odl, c[1], c[2] + math.sin(k) * dl * odl))
    o = bpy.context.object; o.scale = (dl, grub, sz); o.rotation_euler = (0, -k, 0); daj(o, m)
    for pp in o.data.polygons: pp.use_smooth = True
    if zgiecie:
        sb = o.modifiers.new('wygiecie', 'SIMPLE_DEFORM'); sb.deform_method = 'BEND'; sb.angle = math.radians(zgiecie); sb.deform_axis = 'Z'
    return o


def kula(c, s, m, seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=1, location=c)
    o = bpy.context.object; o.scale = s; daj(o, m)
    for pp in o.data.polygons: pp.use_smooth = True
    return o


def lodyga_z_liscmi(h, r=1.4, lisce=((0.35, -1, 11, 4.5), (0.55, 1, 10, 4.2))):
    zl = mat('lodyga', '#4f9a3c', 0.55, 0, sheen=0.3)
    lm = mat('lisc', '#5aa848', 0.5, 0, sheen=0.5, szum=0.6, kolor2='#73bd5a')
    walec('lodyga', r, r * 0.7, h, (0, 0, h / 2), m=zl)
    for j, (f, s, dl, sz) in enumerate(lisce):
        lisc('l%d' % j, (s * dl * 0.85, 0, h * f), dl, sz, (0, math.radians(-30 * s), 0 if s < 0 else math.radians(180)), lm)


def kwiat(i):
    czysto(); swiatla()
    if i == 0:   # mak
        lodyga_z_liscmi(44, 1.2)
        pl = mat('mak', '#e0362c', 0.45, 0, sheen=0.6, szum=0.5, kolor2='#c8261f')
        c = (0, -1, 50)
        for j in range(5): platek(c, 8.5, 7.5, 90 + j * 72, pl, grub=1.2, odl=0.75)
        kula((0, -2.6, 50), (3.2, 2.2, 3.2), mat('srodek', '#2b3a22', 0.6, 0, szum=1.5, kolor2='#1c2416', bump=0.4))
        cz = mat('precik', '#1a1a1a', 0.5)
        for j in range(12): a = math.radians(j * 30); kula((math.cos(a) * 4.4, -3.2, 50 + math.sin(a) * 4.4), (0.8, 0.8, 0.8), cz, 12)
        kamera((0, 0, 32), 44, 66, 3)
    elif i == 1:   # stokrotka (margerytka)
        lodyga_z_liscmi(42, 1.1)
        pl = mat('platki', '#fbfaf3', 0.5, 0, sheen=0.4, szum=0.8, kolor2='#e9e6da')
        for j in range(16): platek((0, -1, 48), 7.5, 1.7, j * 22.5, pl, grub=0.9, odl=1.0, zgiecie=10)
        kula((0, -2.4, 48), (4.4, 2.4, 4.4), mat('srodek', '#f2b91c', 0.6, 0, szum=2.5, kolor2='#d99a10', bump=0.6))
        kamera((0, 0, 32), 44, 66, 3)
    elif i == 2:   # tulipan
        lodyga_z_liscmi(40, 1.3, ((0.25, -1, 15, 4.2), (0.4, 1, 14, 4.0)))
        pl = mat('tulipan', '#e8475f', 0.4, 0, sheen=0.5, szum=0.7, kolor2='#f47c8b')
        for (x, y, rz, sx) in [(-3.4, 1.5, 14, 1.0), (3.4, 1.5, -14, 1.0), (0, 2.2, 0, 1.1), (-2.2, -1.6, 8, 0.95), (2.2, -1.8, -8, 0.95)]:
            o = kula((x, y, 47), (4.6 * sx, 3.4, 9.0), pl); o.rotation_euler = (0, math.radians(rz), 0)
        kamera((0, 0, 30), 44, 64, 3)
    elif i == 3:   # dzwonki
        lodyga_z_liscmi(40, 1.0)
        zl = mat('lodyga2', '#4f9a3c', 0.55, 0, sheen=0.3)   # r2: łodyga wygina się łukiem w prawo, dzwonki wiszą pod łukiem (r1: łuk sterczał w górę)
        luk = [(0, 40), (3.5, 45.5), (8.5, 48), (13.5, 46.5), (17.5, 42)]
        for (x0, z0), (x1, z1) in zip(luk, luk[1:]):
            dl = math.hypot(x1 - x0, z1 - z0); walec('luk', 1.0, 0.9, dl + 0.6, ((x0 + x1) / 2, 0, (z0 + z1) / 2), rot=(0, math.atan2(x1 - x0, z1 - z0), 0), m=zl)
        dz = mat('dzwonek', '#5b6ee1', 0.45, 0, sheen=0.5, szum=0.8, kolor2='#8293f2')
        for (x, z), s in zip(luk[1:], (0.9, 1.0, 1.05, 1.1)):
            walec('szypulka', 0.45, 0.45, 3.2, (x, 0, z - 1.6), m=zl)
            walec('dzwon', 4.8 * s, 1.8 * s, 7.5 * s, (x, -0.5, z - 6.5 * s), m=dz)
            walec('brzeg', 5.3 * s, 4.8 * s, 1.3 * s, (x, -0.5, z - 10.6 * s), m=dz)
        kamera((5, 0, 28), 50, 62, 3)
    elif i == 4:   # słonecznik
        lodyga_z_liscmi(74, 2.0, ((0.35, -1, 15, 7.5), (0.55, 1, 14, 7.0)))
        pl = mat('slonecznik', '#f6c21c', 0.45, 0, sheen=0.5, szum=0.6, kolor2='#ffd94d')
        for j in range(22): platek((0, -1.5, 80), 8.5, 2.9, j * (360 / 22), pl, grub=1.0, odl=1.15, zgiecie=12)
        kula((0, -3.4, 80), (9.5, 3.4, 9.5), mat('tarcza', '#5a3a1a', 0.8, 0, szum=3.0, kolor2='#3d2610', bump=0.8))
        kamera((0, 0, 48), 56, 104, 2.5)
    render('kwiat_%d' % i, (0, 0, 0), 2.5 if i == 4 else 3)


def krzew(i):
    czysto(); swiatla()
    import random; random.seed(70 + i)
    if i in (0, 1):   # bukszpan, krzew jagód
        kol = ('#4e8f3e', '#64a64c') if i == 0 else ('#3f7a35', '#548f43')
        lis = mat('krzew', kol[0], 0.65, 0, sheen=0.4, szum=0.12, kolor2=kol[1], bump=0.3)
        kepki = [(0, 22, 20), (-19, 16, 15), (19, 17, 15), (-9, 31, 13), (10, 31, 12), (-28, 10, 10), (28, 11, 10)]
        for j, (x, z, r) in enumerate(kepki): korona((x, -2 if j % 2 else 2, z), r, lis, 300 + 10 * i + j)
        if i == 1:
            jag = mat('jagoda', '#7a1e4a', 0.3, 0, sheen=0.2); jag2 = mat('jagoda2', '#c2263a', 0.3, 0)
            for k in range(22):
                x = random.uniform(-28, 28); z = random.uniform(8, 36) - abs(x) * 0.25
                kula((x, -18 - random.uniform(0, 3), max(6, z)), (2.2, 2.2, 2.2), jag if k % 3 else jag2, 16)
        kamera((0, 0, 22), 80, 52, 2)
    else:   # lawenda
        lod = mat('lodyzki', '#7d9a72', 0.6, 0, sheen=0.3)
        kw = mat('lawenda', '#8e6bc9', 0.5, 0, sheen=0.5, szum=1.5, kolor2='#b294e6', bump=0.3)
        baza = mat('baza', '#6f8f66', 0.7, 0, szum=0.3, kolor2='#86a67b')
        for j, (x, z, r) in enumerate([(0, 6, 11), (-12, 5, 8), (12, 5, 8)]): korona((x, 0, z), r, baza, 330 + j)
        for k in range(17):
            a = math.radians(-38 + k * 76 / 16 + random.uniform(-3, 3)); h = random.uniform(30, 40)
            walec('lodyzka', 0.55, 0.4, h, (math.sin(a) * h / 2, random.uniform(-3, 3), math.cos(a) * h / 2), rot=(0, a, 0), seg=8, m=lod)
            for q in range(6):
                d = h + q * 1.9; kula((math.sin(a) * d, random.uniform(-3, 3) - 0.5, math.cos(a) * d), (1.5, 1.5, 1.8), kw, 12)
        kamera((0, 0, 24), 64, 54, 2.5)
    render('krzew_%d' % i, (0, 0, 0), 2.5 if i == 2 else 2)


def rzadki():   # księżycowy kwiat (rzadka roślina): blade płatki z lekkim świeceniem, świecący środek, kilka iskier
    czysto(); swiatla()
    lodyga_z_liscmi(46, 1.3)
    # r2: r1 był prześwietloną białą plamą (za mocne świecenie na bieli): płatki błękitno-liliowe, świecenie słabe, wewnętrzne jaśniejsze
    pl = emisja(mat('ksiezyc', '#b9cdfb', 0.35, 0, sheen=0.6, szum=0.7, kolor2='#8fa9f2'), '#a9c2ff', 0.12)
    pl2 = emisja(mat('ksiezyc2', '#efe4ff', 0.35, 0, sheen=0.6, szum=0.7, kolor2='#d8c6ff'), '#e6dcff', 0.15)
    for j in range(6): platek((0, -1, 52), 9.5, 6.4, 90 + j * 60, pl, grub=1.1, odl=0.8)
    for j in range(6): platek((0, -1.8, 52), 6.0, 3.8, 120 + j * 60, pl2, grub=1.0, odl=0.7)
    kula((0, -3.2, 52), (3.0, 2.0, 3.0), emisja(mat('serce', '#fff6c8', 0.4), '#fff1a8', 2.2))
    isk = emisja(mat('iskra', '#fffbe6', 0.4), '#fff4c2', 4.0)
    for (x, z, s) in [(-15, 62, 1.0), (14, 66, 0.8), (-11, 42, 0.7), (16, 46, 0.9), (2, 71, 0.6)]: kula((x, -6, z), (s, s, s), isk, 12)
    kamera((0, 0, 36), 48, 74, 3); render('rzadki_0', (0, 0, 0), 3)


def mloda():   # młoda roślinka na etap 2: łodyżka i liście, bez pnia i bez korony (nie zdradza, co wyrośnie)
    czysto(); swiatla()
    lm = mat('liscienie', '#6cc25a', 0.45, 0, sheen=0.5, szum=0.6, kolor2='#82d46a')
    walec('lodyga', 1.9, 1.2, 46, (0, 0, 23), m=mat('lodyga', '#5fae4f', 0.5, 0, sheen=0.3))
    for j, (z, s, dl) in enumerate([(14, -1, 10), (20, 1, 11), (28, -1, 10.5), (34, 1, 10), (41, 0, 7)]):
        if s: lisc('l%d' % j, (s * dl * 0.85, 0, z), dl, 5.2, (0, math.radians(-30 * s), 0 if s < 0 else math.radians(180)), lm)
        else: o = lisc('l%d' % j, (0, 0, z + 4), 7, 4.4, (0, math.radians(90), 0), lm)
    kamera((0, 0, 26), 50, 58, 3); render('mloda', (0, 0, 0), 3)


# ---------- runda 5 (6.11, piąta opinia projektantki): jej katalog 20 roślin leśnych w 5 warstwach (runo, poszycie, krzewy, drzewa, epickie) ----------
# Rozmiary jak w naturze względem siebie (1 j. = 1 j. gry): kępka trawy ok. 26, kamyk 14, krzewy 50–85, drzewa 110–150; gra skaluje je według poziomu głębi.
def kepa_lisci(c, n, dl, sz, m, rozrzut=(10, 6), seed=0, pion=False):   # kępka małych liści wokół punktu (borówki, brusznica)
    import random; random.seed(seed)
    for k in range(n):
        a = random.uniform(0, 360); x = c[0] + random.uniform(-rozrzut[0], rozrzut[0]); z = c[2] + random.uniform(-rozrzut[1], rozrzut[1])
        lisc('kl', (x, c[1] + random.uniform(-3, 1), z), dl * random.uniform(0.8, 1.15), sz, (math.radians(random.uniform(-20, 20)), math.radians(a), 0), m)


def r_trawa():
    czysto(); swiatla(); import random; random.seed(501)
    tr = mat('trawa', '#4f9a3c', 0.7, 0, sheen=0.4, szum=0.5, kolor2='#86c860')
    for k in range(30):
        a = random.uniform(-0.6, 0.6); h = random.uniform(14, 27); x = random.uniform(-7, 7)
        walec('zdzblo', 1.15, 0.05, h, (x + math.sin(a) * h / 2, random.uniform(-3, 3), math.cos(a) * h / 2), rot=(0, a, 0), seg=6, m=tr)
    kamera((0, 0, 13), 40, 32, 3); render('r_trawa', (0, 0, 0), 3)


def r_kamien():
    czysto(); swiatla()
    sk = mat('skala', '#8d8a82', 0.85, 0, szum=1.6, kolor2='#6c6a64', bump=0.8)
    o = kula((0, 0, 6), (12, 9, 7.5), sk, 48); tx = bpy.data.textures.new('skala', 'CLOUDS'); tx.noise_scale = 0.6   # r2: gładki, obły kamień (r1 kanciasty od Voronoi)
    d = o.modifiers.new('ksztalt', 'DISPLACE'); d.texture = tx; d.strength = 1.0; d.mid_level = 0.5
    mech = mat('mech', '#5e9a3a', 0.9, 0, sheen=0.6, szum=0.25, kolor2='#7db84a', bump=0.6)
    for (x, y, z, r) in [(-2, -1, 11.5, 7), (5, -2, 10, 5), (-7, -3, 8.5, 4.5)]: m2 = korona((x, y, z), r, mech, 510 + int(x)); m2.scale = (1.15, 0.9, 0.45)
    kamera((0, 0, 7), 34, 22, 3); render('r_kamien', (0, 0, 0), 3)


def r_borowka():
    czysto(); swiatla(); import random; random.seed(502)
    lod = mat('lodyzki', '#5d8a3a', 0.6, 0); lm = mat('lisc_b', '#4f9a3c', 0.5, 0, sheen=0.4, szum=0.8, kolor2='#6bb04c')
    jag = mat('borowka', '#2a3566', 0.35, 0, sheen=0.9, szum=2.0, kolor2='#47528a')
    for k in range(8):
        a = math.radians(random.uniform(-40, 40)); h = random.uniform(16, 26)
        walec('lodyzka', 0.55, 0.3, h, (math.sin(a) * h / 2, random.uniform(-2, 2), math.cos(a) * h / 2), rot=(0, a, 0), seg=8, m=lod)
        for q in range(4): d = h * (0.45 + q * 0.17); lisc('l', (math.sin(a) * d + (2.2 if q % 2 else -2.2), -1, math.cos(a) * d), 2.6, 1.6, (0, math.radians(random.uniform(-40, 40)), 0), lm)
    for k in range(14): kula((random.uniform(-11, 11), -4 - random.uniform(0, 2), random.uniform(5, 18)), (1.6, 1.6, 1.6), jag, 16)
    kamera((0, 0, 13), 36, 32, 3); render('r_borowka', (0, 0, 0), 3)


def r_poziomka():
    czysto(); swiatla()
    lod = mat('lodyzki', '#5a9a40', 0.6, 0); lm = mat('lisc_p', '#3f8f35', 0.5, 0, sheen=0.4, szum=1.0, kolor2='#5aa848', bump=0.3)
    for (x, h, a) in [(-6, 9, -25), (-1, 12, -5), (5, 10, 20), (9, 7, 40)]:
        aa = math.radians(a); walec('ogonek', 0.4, 0.3, h, (x + math.sin(aa) * h / 2, 0, math.cos(aa) * h / 2), rot=(0, aa, 0), seg=8, m=lod)
        tx, tz = x + math.sin(aa) * h, math.cos(aa) * h
        for k, b in enumerate((-40, 0, 40)): lisc('l', (tx + math.sin(math.radians(b)) * 3, -0.5 + k * 0.3, tz + math.cos(math.radians(b)) * 3), 3.6, 2.6, (0, math.radians(-b - 90), 0), lm)
    bial = mat('platki', '#fbfaf3', 0.5, 0, sheen=0.4); srod = mat('srodek', '#f2c01c', 0.6)
    for (x, z) in [(-8, 15), (3, 16)]:
        walec('szyp', 0.3, 0.3, z, (x, 0, z / 2), m=lod)
        for j in range(5): platek((x, -1.5, z), 1.9, 1.7, 90 + j * 72, bial, grub=0.5, odl=0.8, zgiecie=0)
        kula((x, -2.2, z), (0.9, 0.7, 0.9), srod, 12)
    trus = mat('poziomka', '#d8262c', 0.35, 0, sheen=0.3, szum=3, kolor2='#b51a20', bump=0.5)
    for (x, z) in [(-3, 5), (7, 4), (11, 7)]:
        walec('szyp', 0.25, 0.25, 4, (x, -1, z + 3), m=lod); kula((x, -2.5, z), (1.6, 1.6, 2.1), trus, 16)
    kamera((0, 0, 9), 34, 24, 3); render('r_poziomka', (0, 0, 0), 3)


def r_konwalia():
    czysto(); swiatla()
    lm = mat('lisc_k', '#3f8f3f', 0.45, 0, sheen=0.5, szum=0.7, kolor2='#5aa858')
    for s in (-1, 1): o = lisc('l', (s * 3.5, 0.5, 13), 14, 5.2, (0, math.radians(-70 * s), 0), lm)
    lod = mat('lodyga', '#6aa84f', 0.5, 0); walec('lodyga', 0.5, 0.4, 25, (1.5, -1, 12.5), rot=(0, math.radians(8), 0), m=lod)
    bial = mat('dzwonki', '#fbfbf5', 0.4, 0, sheen=0.5)
    for k in range(6):
        z = 24 - k * 2.6; x = 3.4 + k * 0.35
        walec('szyp', 0.2, 0.2, 2.2, (x, -1.4, z), rot=(0, math.radians(70), 0), m=lod)
        kula((x + 1.6, -1.8, z - 1.4), (1.5, 1.5, 1.7), bial, 16)
    kamera((1, 0, 14), 32, 32, 3); render('r_konwalia', (0, 0, 0), 3)


def r_paproc():
    czysto(); swiatla()
    lm = mat('paproc', '#3f8f35', 0.55, 0, sheen=0.5, szum=0.8, kolor2='#5fae45'); lod = mat('osadka', '#5a8a35', 0.6)
    for f in range(9):
        a = math.radians(-72 + f * 18); L = 40 - abs(f - 4) * 3
        prev = (0, 0, 0)
        for s in range(12):
            t = (s + 1) / 12; d = t * L; x = math.sin(a) * d; z = math.cos(a) * d - (t * t) * 9 * abs(math.sin(a))
            if s % 3 == 0: walec('os', 0.45, 0.35, L / 4 + 0.5, ((prev[0] + x) / 2, 0, (prev[2] + z) / 2), rot=(0, math.atan2(x - prev[0], z - prev[2]), 0), seg=6, m=lod); prev = (x, 0, z)
            dl = (1 - t) * 5.5 + 1.5
            for side in (-1, 1): lisc('p', (x + math.cos(a) * side * dl * 0.8, -0.5 + f * 0.05, z - math.sin(a) * side * dl * 0.8), dl, 1.1, (0, -a + math.radians(90 if side < 0 else -90), 0), lm)
    kamera((0, 0, 20), 76, 46, 2.5); render('r_paproc', (0, 0, 0), 2.5)


def r_brusznica():
    czysto(); swiatla(); import random; random.seed(503)
    lm = mat('lisc_br', '#2f6e32', 0.25, 0, sheen=0.3, szum=0.8, kolor2='#3f8240')
    lod = mat('lod', '#6b5236', 0.7)
    for k in range(7):
        a = math.radians(random.uniform(-45, 45)); h = random.uniform(10, 17)
        walec('lodyzka', 0.5, 0.3, h, (math.sin(a) * h / 2, 0, math.cos(a) * h / 2), rot=(0, a, 0), seg=8, m=lod)
    for k in range(46):
        x = random.uniform(-11, 11); z = random.uniform(4, 16) - abs(x) * 0.25
        o = kula((x, random.uniform(-4, 2), z), (1.9, 0.6, 1.35), lm, 12); o.rotation_euler = (0, math.radians(random.uniform(0, 180)), 0)
    jag = mat('brusznica', '#c8102e', 0.25, 0, sheen=0.2)
    for (cx, cz) in [(-5, 10), (4, 12), (8, 7)]:
        for q in range(5): kula((cx + random.uniform(-2, 2), -5, cz + random.uniform(-1.6, 1.6)), (1.35, 1.35, 1.35), jag, 14)
    kamera((0, 0, 10), 32, 24, 3); render('r_brusznica', (0, 0, 0), 3)


def r_skrzyp():
    czysto(); swiatla(); import random; random.seed(504)
    lod = mat('skrzyp', '#5c9a3c', 0.6, 0, sheen=0.3); wez = mat('wezel', '#2e4a26', 0.7)
    for k in range(6):
        a = math.radians(random.uniform(-14, 14)); h = random.uniform(30, 42); x0 = random.uniform(-7, 7)
        walec('pagon', 0.9, 0.5, h, (x0 + math.sin(a) * h / 2, random.uniform(-2, 2), math.cos(a) * h / 2), rot=(0, a, 0), seg=10, m=lod)
        for q in range(1, int(h / 4)):
            d = q * 4; cx, cz = x0 + math.sin(a) * d, math.cos(a) * d
            walec('wezel', 1.0, 1.0, 0.6, (cx, 0, cz), rot=(0, a, 0), seg=10, m=wez)
            dl = max(1.5, 7 * (1 - d / h))
            for j in range(8):
                b = math.radians(j * 45); dx, dy = math.cos(b), math.sin(b)
                walec('igla', 0.22, 0.05, dl, (cx + dx * dl / 2, dy * dl / 2, cz - dl * 0.18), rot=(math.radians(-60) * dy, math.radians(70) * dx, 0), seg=5, m=lod)
    kamera((0, 0, 20), 40, 46, 3); render('r_skrzyp', (0, 0, 0), 3)


def r_borowiki():
    czysto(); swiatla()
    noz = mat('trzon', '#eadcc0', 0.7, 0, szum=2.5, kolor2='#d7c6a4', bump=0.3); kap = mat('kapelusz', '#8a5a2b', 0.55, 0, sheen=0.2, szum=1.2, kolor2='#6e4320', bump=0.3)
    gab = mat('rurki', '#d8c27a', 0.8)
    for (x, r, h) in [(-6, 8.5, 9), (6, 6, 7), (13, 3.8, 4.5)]:
        kula((x, 0, h * 0.55), (r * 0.55, r * 0.55, h * 0.62), noz)
        kula((x, 0, h + r * 0.1), (r * 0.95, r * 0.95, r * 0.18), gab)
        kula((x, 0, h + r * 0.28), (r, r, r * 0.55), kap)
    kamera((2, 0, 9), 38, 22, 3); render('r_borowiki', (0, 0, 0), 3)


def r_wilcza():
    czysto(); swiatla()
    lod = mat('lodyga', '#5a9a40', 0.6); lm = mat('lisc_w', '#3f8a38', 0.5, 0, sheen=0.4, szum=0.8, kolor2='#57a24a')
    walec('lodyga', 0.6, 0.45, 20, (0, 0, 10), m=lod)
    for (b, y) in [(0, 0.5), (180, 0.5), (35, -2), (145, -2)]:
        k = math.radians(b); lisc('l', (math.cos(k) * 6, y, 19 + math.sin(k) * 0.8), 6.5, 3.6, (0, -k, 0), lm)
    walec('szyp', 0.3, 0.3, 4, (0, -1, 22), m=lod)
    kula((0, -1.5, 25), (2.3, 2.3, 2.3), mat('jagoda', '#151520', 0.12, 0, sheen=0.1))
    kamera((0, 0, 14), 30, 32, 3); render('r_wilcza', (0, 0, 0), 3)


def krzak_baza(kol, kol2, kepki, seed):
    lis = mat('krzew', kol, 0.65, 0, sheen=0.4, szum=0.12, kolor2=kol2, bump=0.3)
    for j, (x, z, r) in enumerate(kepki): korona((x, -2 if j % 2 else 2, z), r, lis, seed + j)


def r_roza():
    czysto(); swiatla(); import random; random.seed(505)
    kep = [(0, 30, 20), (-20, 22, 16), (20, 23, 16), (-10, 42, 14), (11, 41, 14), (-29, 12, 11), (29, 12, 11)]
    krzak_baza('#3f7a35', '#54913f', kep, 600)
    rz = mat('roza', '#f08aa8', 0.45, 0, sheen=0.6, szum=0.6, kolor2='#f7b2c6'); sr = mat('srodek', '#f2c01c', 0.6); owoc = mat('owoc', '#c8231e', 0.3)
    for (x, z) in [(-14, 30), (6, 44), (18, 28), (-24, 16), (0, 22), (24, 14), (-6, 38), (12, 34)]:
        y = -16 - random.uniform(0, 3)
        for j in range(5): platek((x, y, z), 3.4, 3.0, 90 + j * 72, rz, grub=0.6, odl=0.7, zgiecie=0)
        kula((x, y - 0.8, z), (1.2, 0.8, 1.2), sr, 12)
    for (x, z) in [(-18, 38), (16, 20), (-4, 14), (26, 30)]: kula((x, -15, z), (1.5, 1.5, 2.1), owoc, 14)
    kamera((0, 0, 28), 84, 60, 2); render('r_roza', (0, 0, 0), 2)


def r_jezyna():
    czysto(); swiatla(); import random; random.seed(506)
    kep = [(0, 24, 20), (-19, 17, 15), (19, 18, 15), (-9, 34, 13), (10, 34, 12), (-28, 10, 10), (28, 11, 10)]
    krzak_baza('#355f30', '#4a7d3c', kep, 620)
    cz = mat('jezyna', '#1d1424', 0.2, 0, sheen=0.4); dojr = mat('jezyna2', '#7a1e4a', 0.3)
    for k in range(20):
        x = random.uniform(-28, 28); z = max(6, random.uniform(8, 38) - abs(x) * 0.25); m = dojr if k % 4 == 0 else cz
        for q in range(5): kula((x + random.uniform(-1, 1), -18 - random.uniform(0, 3), z + random.uniform(-1, 1)), (1.1, 1.1, 1.1), m, 10)
    kamera((0, 0, 22), 80, 52, 2); render('r_jezyna', (0, 0, 0), 2)


def r_bez():
    czysto(); swiatla(); import random; random.seed(507)
    kora = mat('kora', '#7d7064', 0.8, 0, szum=1.0, kolor2='#62574c', bump=0.4)
    for a in (-22, -8, 8, 22): aa = math.radians(a); walec('pien', 2.0, 1.1, 46, (math.sin(aa) * 23, 0, math.cos(aa) * 23), rot=(0, aa, 0), m=kora)
    kep = [(0, 60, 20), (-20, 52, 16), (20, 53, 16), (-10, 70, 14), (11, 70, 14), (-28, 42, 11), (28, 42, 11)]
    krzak_baza('#4a8a3e', '#62a250', kep, 640)
    bial = mat('baldach', '#f6f2df', 0.6, 0, sheen=0.3)
    for (x, z) in [(-16, 62), (6, 74), (20, 56), (-26, 46), (-4, 54), (26, 44), (12, 66)]:
        for q in range(16):
            a = random.uniform(0, 2 * math.pi); r = random.uniform(0, 4.5); kula((x + math.cos(a) * r, -19 - random.uniform(0, 2), z + math.sin(a) * r * 0.5), (0.9, 0.9, 0.9), bial, 8)
    kamera((0, 0, 46), 96, 100, 2); render('r_bez', (0, 0, 0), 2)   # p0.9f: kadr wyżej i szerzej (r1 ucinał wierzch korony, w dużym obrazie lasu widać prostą kreskę)


def r_leszczyna():
    czysto(); swiatla(); import random; random.seed(508)
    kora = mat('kora', '#8a6a4a', 0.75, 0, szum=1.2, kolor2='#6e5238', bump=0.3)
    for a in (-30, -16, -4, 8, 20, 32): aa = math.radians(a + random.uniform(-3, 3)); walec('pien', 1.6, 0.8, 60, (math.sin(aa) * 30, 0, math.cos(aa) * 30), rot=(0, aa, 0), m=kora)
    kep = [(0, 70, 20), (-22, 62, 17), (22, 63, 17), (-11, 82, 15), (12, 82, 15), (-32, 50, 12), (32, 50, 12)]
    krzak_baza('#6a9a3e', '#86b450', kep, 660)
    kot = mat('kotka', '#d9c45a', 0.7, 0, szum=3, kolor2='#b9a03e', bump=0.4)
    for k in range(12): x = random.uniform(-30, 30); z = random.uniform(48, 74); kula((x, -18, z), (1.0, 1.0, 3.6), kot, 10)
    kamera((0, 0, 50), 104, 112, 2); render('r_leszczyna', (0, 0, 0), 2)   # p0.9f: jak bez (r1 ucinał wierzch i boki)


def jarzebiny(h, sz, kepki):
    import random; random.seed(509)
    jag = mat('jarzebina', '#e2481c', 0.3, 0, sheen=0.2)
    for (x, z, r) in kepki:
        for c in range(2):
            cx = x * sz + random.uniform(-r * 0.5, r * 0.5); cz = z + random.uniform(-r * 0.5, r * 0.3)
            for q in range(7): kula((cx + random.uniform(-2.2, 2.2), -r * sz * 0.85 - 2, cz + random.uniform(-1.8, 1.8)), (1.3, 1.3, 1.3), jag, 10)


def r_drzewa():
    ASH = [(0, 106, 18), (-20, 92, 15), (20, 94, 15), (-9, 120, 13), (12, 118, 13), (0, 88, 14)]
    drzewo_gatunek(50, 'brzoza', 'brzoza', '#6fae45', '#86c257', '#f2efe6', 140, 1.0, [(0, 110, 24), (-17, 94, 19), (17, 98, 19), (0, 128, 18), (-9, 80, 14), (10, 82, 14)], 4.6, plik='r_brzoza')   # r2: większa korona, grubszy pień
    drzewo_gatunek(51, 'sosna', 'sosna', '#2f6b3a', '#3f7d45', '#a5603a', 110, 0.9, [(0, 52, 22), (-13, 64, 18), (13, 67, 18), (0, 78, 17), (-8, 90, 13), (8, 92, 12), (0, 102, 9)], 4.2, plik='r_sosna')   # r2: młoda sosna jako stożek z kęp (r1 wyglądał jak lizak)
    drzewo_gatunek(52, 'jarzebina', 'lisciaste', '#5d9c48', '#78b35a', '#7a6a58', 125, 1.15, [(x, z * 0.92, r * 1.3) for (x, z, r) in ASH], 5.0, plik='r_jarzebina', dodatki=jarzebiny)   # r2: większa korona
    drzewo_gatunek(53, 'klon', 'lisciaste', '#4f9a3c', '#67b04c', '#5e3b22', 132, 1.25, [(x, z, r * 1.15) for (x, z, r) in KR] + [(-28, 90, 15), (28, 92, 15)], 6.0, plik='r_klon')   # r2: szersza korona
    drzewo_gatunek(54, 'dab', 'lisciaste', '#3c6e34', '#4f8540', '#4f3422', 150, 1.5, KR + [(-34, 92, 18), (34, 94, 18), (-20, 112, 16), (22, 114, 16)], 10.5, plik='r_dab')



def r_mlode():   # M7c (projektantka 9.11: „Będzie kategoria młodych drzewek, które będą niższe niż dorosłe drzewa, a wyższe niż krzaki”): smukły pień, korona z nachodzących kęp jak u dorosłych, ale mniejsza
    drzewo_gatunek(60, 'dab_m', 'lisciaste', '#4a8a3a', '#62a64c', '#6b4a2e', 80, 1.0, [(0, 58, 16), (-12, 48, 12), (12, 49, 12), (-7, 68, 12), (8, 67, 11), (0, 76, 9)], 2.8, plik='r_dab_m')   # młody dąb: od niego zaczyna się gra, przy 50% lasu staje się starym dębem
    drzewo_gatunek(61, 'brzoza_m', 'brzoza', '#7cb84e', '#96cc5e', '#f2efe6', 92, 1.0, [(0, 66, 14), (-10, 56, 11), (10, 58, 11), (-5, 76, 11), (5, 78, 10), (0, 86, 8), (0, 50, 9)], 2.2, plik='r_brzoza_m')   # młoda brzoza: biały pień, jasne liście
    drzewo_gatunek(62, 'swierk_m', 'iglaste', '#2f6440', '#3d7a4c', '#5a3a24', 84, 0.62, None, 2.4, plik='r_swierk_m')   # młody świerk: inna sylwetka (choinka), żeby kategoria była urozmaicona



def zwierzeta_lasu():   # M7c (projektantka 9.11: „Co 25% wzrostu lasu … można dodać w oddali lisa, wilka, dzika wskakującego do lasu”): trzy zwierzęta w skoku, pyskiem w prawo
    def noga(hx, hy, hz, dl, kat, r, m, lapa_m):   # kończyna od biodra (hx, hz) pod kątem kat od pionu (ujemny: do przodu); zwraca wysokość łapy
        a = math.radians(kat); walec('noga', r, r * 0.6, dl, (hx - dl / 2 * math.sin(a), hy, hz - dl / 2 * math.cos(a)), rot=(0, a, 0), m=m)
        bx, bz = hx - dl * math.sin(a), hz - dl * math.cos(a); kula((bx, hy, bz), (r * 0.95, r * 0.8, r * 0.75), lapa_m, 12); return bz
    def scena(nazwa, srodek, w, h, dolne):
        kamera(srodek, w, h, 3); render(nazwa, (0, 0, min(dolne)), 3)
    wsp = lambda: (mat('oko_zl', '#120c0a', 0.12), emisja(mat('blask_zl', '#ffffff', 0.2), '#ffffff', 1.2), mat('nos_zl', '#151010', 0.25))   # po czysto(): materiały każdej sceny od nowa
    # lis: rudy, biała pierś i koniec ogona, czarne łapki i końce uszu, puszysty ogon
    czysto(); swiatla(); oko, blask, czarny = wsp()
    rudy = mat('lis', '#d4692a', 0.75, 0, sheen=0.7, szum=1.6, kolor2='#c05a22'); bial = mat('lis_bial', '#f4ede2', 0.7, 0, sheen=0.5); ciem = mat('lis_lapy', '#2b1d17', 0.6, 0, sheen=0.4)
    o = kula((0, 0, 20), (16, 6.2, 7.2), rudy, 40); o.rotation_euler = (0, math.radians(-8), 0)
    kula((11, -1.2, 17.5), (7, 5, 5.2), bial, 24); kula((18.5, 0, 25.5), (6.4, 5, 5.4), rudy, 32); kula((24.5, 0, 24), (4.4, 2.5, 2.4), rudy, 24); kula((22, -1.6, 22.6), (4.2, 3.2, 2.4), bial, 20)
    kula((28.6, 0, 24.3), (1.1, 1.1, 1.0), czarny, 12); kula((22.0, -3.5, 26.6), (1.0, 0.5, 1.0), oko, 12); kula((21.8, -3.9, 27.0), (0.3, 0.2, 0.3), blask, 8)
    for y2 in (-2.4, 2.4): walec('ucho', 2.5, 0.15, 6.5, (16.8, y2, 32.5), rot=(0, math.radians(-12), 0), m=rudy); walec('ucho_k', 1.2, 0.1, 2.4, (17.4, y2 - 0.2 * (y2 > 0) + 0.2 * (y2 < 0), 35.2), rot=(0, math.radians(-12), 0), m=ciem)
    o = kula((-22, 0, 23), (11, 4.2, 4.6), rudy, 32); o.rotation_euler = (0, math.radians(-14), 0); kula((-32, 0, 25.6), (3.8, 3.2, 3.2), bial, 20)
    d = [noga(12, -2.6, 16, 13, -58, 1.9, rudy, ciem), noga(10, 2.6, 16, 13, -48, 1.9, rudy, ciem), noga(-11, -2.6, 17, 14, 60, 2.3, rudy, ciem), noga(-13, 2.6, 17, 14, 50, 2.3, rudy, ciem)]
    scena('zw_lis', (-1, 0, 20), 72, 36, d)
    # wilk: szary z jaśniejszym brzuchem i pyskiem, ciemniejszy grzbiet, dłuższe nogi
    czysto(); swiatla(); oko, blask, czarny = wsp()
    szary = mat('wilk', '#7f7a74', 0.8, 0, sheen=0.6, szum=1.8, kolor2='#5f5a55'); jasny = mat('wilk_jasny', '#d6d0c6', 0.75, 0, sheen=0.5); ciem = mat('wilk_lapy', '#4a4440', 0.7)
    o = kula((0, 0, 24), (19, 7.2, 8.6), szary, 40); o.rotation_euler = (0, math.radians(-7), 0); kula((-1, 0, 27.6), (17.5, 6.6, 5.4), mat('wilk_grzbiet', '#68635e', 0.8, 0, sheen=0.55, szum=1.8, kolor2='#57524e'), 24)
    kula((12, -1.6, 21), (6.4, 5.4, 4.8), jasny, 24); kula((22, 0, 30), (8.2, 6.2, 6.9), szary, 32); kula((29, 0, 28.2), (5.4, 3.0, 2.9), szary, 24); kula((26, -1.9, 26.4), (5, 3.6, 2.6), jasny, 20)
    kula((34.2, 0, 28.6), (1.3, 1.3, 1.1), czarny, 12); kula((25.6, -4.2, 31.2), (1.1, 0.55, 1.0), mat('oko_wilk', '#c9a227', 0.2), 12); kula((25.7, -4.6, 31.2), (0.45, 0.2, 0.55), oko, 8)
    for y2 in (-2.8, 2.8): walec('ucho', 2.8, 0.2, 7, (19.5, y2, 38), rot=(0, math.radians(-14), 0), m=szary)
    o = kula((-25, 0, 26), (12, 4.0, 4.4), szary, 32); o.rotation_euler = (0, math.radians(10), 0); kula((-35.5, 0, 24.4), (3.6, 3.0, 3.0), mat('wilk_ogon_k', '#3e3a37', 0.8), 20)
    d = [noga(14, -3, 19, 16, -56, 2.2, szary, ciem), noga(12, 3, 19, 16, -44, 2.2, szary, ciem), noga(-13, -3, 20, 17, 58, 2.6, szary, ciem), noga(-15, 3, 20, 17, 46, 2.6, szary, ciem)]
    scena('zw_wilk', (0, 0, 22), 86, 44, d)
    # dzik: ciemnobrązowy, krępy, szczecina na karku, ryj z jasną tarczą, białe szable
    czysto(); swiatla(); oko, blask, czarny = wsp()
    brazowy = mat('dzik', '#4b3a2f', 0.9, 0, sheen=0.5, szum=2.2, kolor2='#3a2c23'); ciem = mat('dzik_ciem', '#2a201a', 0.85, 0, sheen=0.4)
    o = kula((0, 0, 20), (18, 8.6, 10), brazowy, 40); o.rotation_euler = (0, math.radians(-5), 0)
    for k in range(16): walec('szczecina', 0.9, 0.08, (3.6 if k % 2 else 2.6) - abs(k - 5) * 0.12, (10 - k * 1.7, (k % 3 - 1) * 0.8, 29.6 - abs(k - 4) * 0.28), rot=(0, math.radians(-30 + k * 3 + (k % 2) * 8), 0), m=ciem)   # gęsta, nierówna szczecina
    kula((18, 0, 20), (8.4, 6.4, 7.4), brazowy, 32); o = walec('ryj', 3.8, 2.9, 9, (26, 0, 16), rot=(0, math.radians(108), 0), m=brazowy)
    walec('tarcza', 2.9, 2.9, 0.8, (30.4, 0, 14.6), rot=(0, math.radians(108), 0), m=mat('dzik_tarcza', '#b88a78', 0.5)); kula((30.8, -0.9, 14.8), (0.45, 0.3, 0.6), czarny, 8); kula((30.8, 0.9, 14.8), (0.45, 0.3, 0.6), czarny, 8)
    for y2 in (-2.6, 2.6): walec('szabla', 0.75, 0.1, 4.2, (27.0, y2, 17.0), rot=(0, math.radians(-25), 0), m=mat('kiel', '#f3eee2', 0.3))
    kula((21.5, -4.6, 23), (1.0, 0.5, 0.9), oko, 12); kula((21.4, -5.0, 23.3), (0.3, 0.2, 0.3), blask, 8)
    for y2 in (-3.0, 3.0): o = kula((14.5, y2, 27.5), (2.4, 1.0, 3.4), brazowy, 16); o.rotation_euler = (math.radians(y2 * 6), math.radians(-30), 0)
    walec('ogonek', 0.7, 0.4, 6, (-19.5, 0, 22), rot=(0, math.radians(-40), 0), m=ciem)
    d = [noga(11, -3.4, 13, 11, -45, 2.4, brazowy, ciem), noga(9, 3.4, 13, 11, -30, 2.4, brazowy, ciem), noga(-11, -3.4, 13, 11, 48, 2.7, brazowy, ciem), noga(-13, 3.4, 13, 11, 34, 2.7, brazowy, ciem)]
    scena('zw_dzik', (3, 0, 17), 66, 40, d)



# ---------- G (próba 9.11, partner: „zrób próbę z wrzosem i jeżem z już finalnym wyglądem”): grafika finalna według wzorów ----------
# Wzory (obrazy z AI, tylko wzór; w plikach gry nic z nich): wzór, -wzor-jez.jpg, prompty: 2026-11-09-prompty-projektantki.md.
# Sposób: tysiące drobnych elementów (kwiatki, listki, kolce) składane w JEDNĄ siatkę z kolorem w atrybucie (szybki render na procesorze), materiały z atrybutu
# koloru, łodygi jako krzywe z grubością malejącą ku końcom; wszystko z liczb z promptów projektantki (paleta hex, proporcje).
class Zbior:   # składa kopie małej siatki (wierzchołki, ściany) w jedną siatkę z kolorem na każdy element
    def __init__(s): s.v = []; s.f = []; s.k = []
    def dodaj(s, V, F, M, kol):   # kol: jeden kolor albo lista kolorów dla każdej ściany
        o = len(s.v); s.v += [tuple(M @ Vector(v)) for v in V]; s.f += [tuple(i + o for i in f) for f in F]; s.k += kol if isinstance(kol, list) else [kol] * len(F)
    def obiekt(s, nazwa, m, gladkie=True):
        me = bpy.data.meshes.new(nazwa); me.from_pydata(s.v, [], s.f); me.update()
        at = me.color_attributes.new('kol', 'FLOAT_COLOR', 'CORNER')
        for poly, c in zip(me.polygons, s.k):
            for li in poly.loop_indices: at.data[li].color = c
        for poly in me.polygons: poly.use_smooth = gladkie
        o = bpy.data.objects.new(nazwa, me); bpy.context.scene.collection.objects.link(o); daj(o, m); return o


def mat_atr(nazwa, szorstkosc=0.55, sss=0.0, sheen=0.0, bump=0.0, przeswit=0.0):   # materiał z koloru w atrybucie „kol” (każdy element ma swój odcień)
    m = bpy.data.materials.new(nazwa); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'kol'; nt.links.new(a.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = szorstkosc
    if sss: b.inputs['Subsurface Weight'].default_value = sss; nt.links.new(a.outputs['Color'], b.inputs['Subsurface Radius']) if False else None; b.inputs['Subsurface Scale'].default_value = 0.3
    if sheen: b.inputs['Sheen Weight'].default_value = sheen
    if przeswit: b.inputs['Transmission Weight'].default_value = przeswit
    if bump:
        t = nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 40; bn = nt.nodes.new('ShaderNodeBump'); bn.inputs['Strength'].default_value = bump
        nt.links.new(t.outputs['Fac'], bn.inputs['Height']); nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
    return m



def ao_wstaw(nt, b, dist=1.5, mn=0.3):   # KRYTYK r3: ciemne wnętrze kępy (wzór: L*<20 w 15% kępy, my 4,6%)
    wej = [l for l in nt.links if l.to_node == b and l.to_socket.name == 'Base Color']
    if not wej: return
    src = wej[0].from_socket; nt.links.remove(wej[0])
    aon = nt.nodes.new('ShaderNodeAmbientOcclusion'); aon.inputs['Distance'].default_value = dist
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = mn; nt.links.new(aon.outputs['AO'], mr.inputs['Value'])
    mul = nt.nodes.new('ShaderNodeMixRGB'); mul.blend_type = 'MULTIPLY'; mul.inputs['Fac'].default_value = 1.0
    nt.links.new(src, mul.inputs[1]); nt.links.new(mr.outputs['Result'], mul.inputs[2]); nt.links.new(mul.outputs['Color'], b.inputs['Base Color'])

def lin(kolor, j=0.0):   # hex → kolor liniowy RGBA z lekką zmianą jasności j (−1…1)
    c = srgb(kolor); f = 1 + j; return (min(1, c[0] * f), min(1, c[1] * f), min(1, c[2] * f), 1.0)


def baza_od(d):   # macierz obrotu: oś Z elementu w kierunku d
    return Vector((0, 0, 1)).rotation_difference(Vector(d).normalized()).to_matrix().to_4x4()


def dzwonek():   # dzwoneczek wrzosu (krytyk oprawy 9.11): 4 wyraźne płatki z wcięciami, rozchylony brzeg, widoczny otwór (oś −Z = otwór)
    V, F = [(0, 0, 0)], []
    n = 16; pier = [(0.0, 0.22), (-0.35, 0.55), (-0.85, 0.74), (-1.22, 0.76), (-1.48, 0.98)]
    for zi, (z, r) in enumerate(pier):
        for k in range(n):
            a = k / n * math.tau; c4 = max(0.0, math.cos(4 * a))
            if zi == len(pier) - 1: rr = r * (0.86 + 0.18 * c4); zz = z - 0.22 * c4 + 0.12 * (1 - c4)
            else: rr, zz = r, z
            V.append((math.cos(a) * rr, math.sin(a) * rr, zz))
    for k in range(n): F.append((0, 1 + k, 1 + (k + 1) % n))
    for zi in range(len(pier) - 1):
        for k in range(n): a0 = 1 + zi * n + k; a1 = 1 + zi * n + (k + 1) % n; F.append((a0, a1, a1 + n, a0 + n))
    return V, F


def listek():   # łuskowaty listek wrzosu: trójkątny, z zaokrąglonym czubkiem (oś Z = długość)
    return [(-0.32, 0, 0), (0.32, 0, 0), (0, -0.18, 0.05), (-0.16, 0, 1.0), (0.16, 0, 1.0), (0, 0, 1.45)], [(0, 1, 4, 3), (3, 4, 5), (0, 2, 1)]


TEKSTURY = os.environ.get('TEKSTURY', '/tmp/seed-tekstury')   # tekstury Poly Haven CC0 pobrane poza repo (curl z dl.polyhaven.org), np. bark_willow_diff_1k.jpg, _nor_gl_1k.jpg


def kora_tekstura(nt, b, kolor_wej, nazwa, skala=0.35, mnoz=0.6):   # tekstura kory (Box, współrzędne obiektu) mnożona z kolorem z rampy; mapa normalnych; bez pliku: szum
    pd, pn = os.path.join(TEKSTURY, nazwa + '_diff_1k.jpg'), os.path.join(TEKSTURY, nazwa + '_nor_gl_1k.jpg')
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (skala, skala, skala); nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    if not os.path.exists(pd):
        t = nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 6; bn = nt.nodes.new('ShaderNodeBump'); bn.inputs['Strength'].default_value = 0.5
        nt.links.new(mp.outputs['Vector'], t.inputs['Vector']); nt.links.new(t.outputs['Fac'], bn.inputs['Height']); nt.links.new(bn.outputs['Normal'], b.inputs['Normal']); print('UWAGA: brak tekstury', pd); return
    td = nt.nodes.new('ShaderNodeTexImage'); td.image = bpy.data.images.load(pd); td.projection = 'BOX'; td.projection_blend = 0.25; nt.links.new(mp.outputs['Vector'], td.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs['Fac'].default_value = mnoz; nt.links.new(kolor_wej, mx.inputs[1]); nt.links.new(td.outputs['Color'], mx.inputs[2]); nt.links.new(mx.outputs['Color'], b.inputs['Base Color'])
    if os.path.exists(pn):
        tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(pn); tn.image.colorspace_settings.name = 'Non-Color'; tn.projection = 'BOX'; tn.projection_blend = 0.25; nt.links.new(mp.outputs['Vector'], tn.inputs['Vector'])
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.6; nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])


def cien_pod(w, h, z=0.0):   # płaszczyzna łapiąca cień (shadow catcher): miękki cień pod rzeczą zostaje w kanale alfa sprite'a
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, z)); o = bpy.context.object; o.scale = (w, h, 1); o.is_shadow_catcher = True; o.name = 'cien'; return o


def wrzos(plik='r_wrzos', ziarno=4207):   # Calluna vulgaris w pełni kwitnienia (prompt projektantki 9.11): kępa szersza niż wysoka, z jednej nasady łodygi w wachlarz, gęste kłosy dzwoneczków
    import random
    czysto(); swiatla_g(); random.seed(ziarno)   # G r3: miękkie światło (krytyk r2)
    PAL = ['#B99ACF', '#B99ACF', '#D6BCE0', '#A94E83', '#A94E83', '#C4508E', '#C4508E', '#C94A8C', '#D27BB0', '#D27BB0', '#85466F']   # paleta z promptu (#B99ACF, #A94E83, #D6BCE0, #85466F) i dwa odcienie różu z obrazka-wzoru, gdzie róż jest mocniejszy
    LISC = ['#5f6b2c', '#6e7a33', '#55622a', '#727a38', '#66702e', '#4f5a26', '#7a7434']   # KRYTYK r4: listki widoczne między kłosami (wzór: zieleń 10% kępy, my 3,9%)   # G r3: ciemniej, zieleń nie wychodzi przed kwiaty   # oliwkowa, szałwiowa, leśna zieleń, brązowozielona
    krz = bpy.data.curves.new('lodygi', 'CURVE'); krz.dimensions = '3D'; krz.bevel_depth = 1.0; krz.bevel_resolution = 3; krz.use_fill_caps = False   # G r3: bez płaskich denek, łodyga przechodzi z pnia bez złączki
    kw, li = Zbior(), Zbior(); DV, DF = dzwonek(); LV, LF = listek()
    SZ, WYS = 46.0, 25.0   # pół szerokości i wysokość kępy w jednostkach gry (wzór: wachlarz szerszy niż wysoki)
    bb = [1e9, -1e9, 1e9, -1e9]   # zakres x i z (kadr kamery z tego, co powstało)
    def galaz(p0, kier, dl, gr, kwitnie, kroki=10, lisc=(0.2, 0.62), od=0.42, zw=(0.05, 0.2)):   # od: od której części gałązki zaczyna się kłos; zw: wygięcie w górę (zewnętrzne gałęzie słabiej, kopuła zamiast wachlarza)
        pkt = []; p = Vector(p0); d = Vector(kier).normalized()
        for i in range(kroki + 1):
            t = i / kroki; pkt.append((p.copy(), gr * (1 - 0.88 * t) + 0.03)); bb[0] = min(bb[0], p.x); bb[1] = max(bb[1], p.x); bb[2] = min(bb[2], p.z); bb[3] = max(bb[3], p.z)
            d = (d + Vector((random.uniform(-.2, .2), random.uniform(-.14, .14), zw[0] + zw[1] * t * t))).normalized(); p = p + d * (dl / kroki)   # kłosy na końcach stają pionowo (jak na wzorze)
        sp = krz.splines.new('POLY'); sp.points.add(len(pkt) - 1)
        for i, (q, r) in enumerate(pkt): sp.points[i].co = (q.x, q.y, q.z, 1); sp.points[i].radius = r
        for i, (q, r) in enumerate(pkt[1:], 1):   # listki w 4 rzędach wzdłuż młodszej części łodygi (między kłosami widać zieleń)
            t = i / kroki
            if not (lisc[0] <= t <= lisc[1]): continue   # w kłosie listki zasłaniałyby kwiaty
            prev = pkt[i - 1][0]; os_ = (q - prev).normalized()
            for k in range(4):
                for s2 in range(3):
                    pos = prev.lerp(q, (s2 + 0.5) / 3); boki = os_.orthogonal().normalized(); boki.rotate(Matrix.Rotation(k * math.pi / 2 + s2 * 0.5, 3, os_))
                    dl2 = (os_ * 0.8 + boki * 0.6).normalized(); M = Matrix.Translation(pos + boki * 0.1) @ baza_od(dl2) @ Matrix.Scale(random.uniform(0.22, 0.3), 4)   # KRYTYK r4: większe listki
                    li.dodaj(LV, LF, M, lin(random.choice(LISC), random.uniform(-.15, .15)))
        if kwitnie:   # kłos: gęste dzwoneczki na ostatnich 50% gałązki, na czubku pąki
            n = max(10, min(26, int((1 - od) * dl / 0.22))); npk = random.randint(2, 3); rk = random.random(); kk = '#A3305E' if rk < 0.25 else '#C8508C' if rk < 0.58 else '#D877B0' if rk < 0.80 else '#E2A0C4' if rk < 0.94 else '#85466F'   # KRYTYK r4: kłos krótki i gęsty (co 0,22 j.), jeden kolor na kłos, paleta z obrazka-wzoru (odcień 344–9°; my 318–343°)   # G r3: pąki tylko na 2–3 ostatnich pozycjach, ostatni zamyka czubek łodyżki
            for j in range(n):
                t = min(1.0, od + (1 - od) * (j / (n - 1)) ** 0.8); i = min(kroki - 1, int(t * kroki)); f = t * kroki - i; a, b2 = pkt[i][0], pkt[i + 1][0]   # kwiaty i pąki do samego czubka (bez gołych patyków)
                pos = a.lerp(b2, f); os_ = (b2 - a).normalized(); boki = os_.orthogonal().normalized(); boki.rotate(Matrix.Rotation(j * 2.4 + random.uniform(-.4, .4), 3, os_))
                ku = (boki * 0.6 - os_ * 0.1 + Vector((0, 0, -0.75))).normalized() if j < n - 1 else -os_; paczek = j >= n - npk; sc = (random.uniform(0.22, 0.26) if paczek else 0.30 * random.uniform(0.85, 1.12))   # G r3: kwiatek ok. 1% szerokości krzaka jak na wzorze
                M = Matrix.Translation(pos + boki * (0.0 if j == n - 1 else 0.2 if paczek else 0.28)) @ baza_od(-ku) @ Matrix.Scale(sc, 4)   # KRYTYK r4: dzwonki bliżej łodyżki (smukły kłos, przerwy między kłosami)   # dzwonki tuż przy łodyżce: kłos jak smukła świeczka
                wy = max(0.0, min(1.0, (pos.z - 8) / 22)); rr_ = random.random(); pr = 0.42 - 0.10 * wy; rl = 1 - pr - 0.08   # G r3 (krytyk r2): róż wraca: 35% dzwonków różowych w dolnej połowie, 25% u góry, śliwka 8%, reszta lawenda i lila 3:1
                kol = random.choice(['#b06a8a', '#9a5a6e', '#8a7a4a']) if paczek else (kk if random.random() < 0.85 else random.choice(['#C8508C', '#D877B0', '#A3305E']))   # róż nasycony (#A94E83 z promptu dawał w renderze tylko 5% różowych pikseli)
                kw.dodaj(DV, DF, M, lin(kol, random.uniform(-.08, .04)))   # bez prześwietlonych, prawie białych dzwonków
    PNIE = []   # 7 grubych, drzewiastych pni z nasady, każdy rozwidla się w kilka łodyg (jak na wzorze)
    for k in range(7):
        u = (k + .5) / 7 * 2 - 1; d = Vector((math.sin(u * math.radians(62)) * 0.9, random.uniform(-.6, .6), 0.8)).normalized(); dlp = random.uniform(2.6, 4.2)
        o_ = Vector((u * 1.6, random.uniform(-.7, .7), 0.5)); q = o_ + d * dlp; sp = krz.splines.new('POLY'); sp.points.add(3)   # KRYTYK r4: pnie wychodzą z kilku miejsc kopczyka (było z jednego punktu: „wachlarz”)
        for i in range(4): t = i / 3; pp = o_.lerp(q, t) + Vector((random.uniform(-.5, .5), random.uniform(-.5, .5), 0)) * (0 < i < 3); sp.points[i].co = (pp.x, pp.y, pp.z, 1); sp.points[i].radius = 0.5 - 0.2 * t   # G r3: smuklejsze pnie (krytyk: rury)
        PNIE.append(q)
    for k in range(58):   # łodygi z rozwidleń pni w wachlarz: boczne dłuższe i niżej, środkowe krótsze i wyżej
        u = (k + random.uniform(-.35, .35)) / 57 * 2 - 1; ang = u * math.radians(84); g = random.uniform(-0.55, 0.55)   # KRYTYK r3: bez poziomych skrajnych gałęzi
        kier = Vector((math.sin(ang) * 1.15, g, math.cos(ang) * 0.8 + 0.05)); dl = (25 - 6 * abs(u) ** 1.5) * random.uniform(0.9, 1.1)   # KRYTYK r4: boki kopuły niżej (obrys 75/90%: 0,89/0,79 wobec 0,70/0,60)   # KRYTYK r3: najwyżej w środku (lekka kopuła z promptu)   # G r3 (krytyk r2): kopuła, najszerzej w połowie wysokości (wcześniej wachlarz najszerszy u góry)
        p0 = PNIE[min(6, max(0, int((u + 1) / 2 * 7)))]; dl *= 0.9; zew = abs(u) > 0.45
        if abs(u) > 0.62: p0 = Vector((0, 0, 0.5)).lerp(p0, 0.35); dl *= 1.08 if abs(u) < 0.9 else 1.0   # G r3: skrajne gałęzie od dołu pnia, prawie poziomo przy ziemi, końce w górę (szeroki dół kopuły jak na wzorze)
        galaz(p0, kier, dl, 0.27, True, lisc=(0.1, 0.8), od=0.78, zw=(0.02, 0.16) if abs(u) > 0.62 else (0.02, 0.08) if zew else (0.05, 0.2))   # promień startu 0,30 = koniec pnia
        if zew:   # zewnętrzne gałęzie: kwitnące pędy boczne skierowane w górę (dół kępy nie jest gołą miotłą)
            for b in range(random.randint(3, 5)):
                t = random.uniform(0.10, 0.35); q = p0 + kier.normalized() * dl * t; kb = (kier.normalized() + Vector((random.uniform(-.3, .3), random.uniform(-.4, .4), 0.35))).normalized()
                galaz(q, kb, dl * random.uniform(0.40, 0.575), 0.18, True, kroki=7, od=0.6, zw=(0.02, 0.1), lisc=(0.1, 0.6))   # G r3: niskie pędy boczne dłuższe o 15% (szerokość dołu kopuły)
        for b in range(random.randint(8, 10) if abs(u) < 0.45 else random.randint(5, 7)):   # KRYTYK r4: krótkie gałązki z kłosem na zewnętrznej części gałęzi, w środku kępy gęściej (wzór: dużo krótkich kłosów, między nimi listki i pnie)
            t = random.uniform(0.15, 0.85) if abs(u) < 0.45 else random.uniform(0.3, 0.85); q = p0 + kier.normalized() * dl * t; kb = (kier.normalized() + Vector((random.uniform(-.6, .6), random.uniform(-1.0, -0.4) if abs(u) < 0.45 else random.uniform(-.6, .6), 0.3))).normalized()   # KRYTYK r4: w środku kępy kłosy do kamery (środek/boki)
            galaz(q, kb, dl * random.uniform(0.18, 0.3), 0.12, True, kroki=6, od=0.45, lisc=(0.05, 0.5))
        if abs(u) < 0.4:   # KRYTYK r3 (WC): niskie kwitnące pędy w środku, skierowane do kamery (zasłaniają wachlarz łodyg nad nasadą)
            for b in range(3):
                t = random.uniform(0.05, 0.3); q = p0 + kier.normalized() * dl * t; kb = Vector((random.uniform(-.6, .6), random.uniform(-.9, -.3), 0.6)).normalized()
                galaz(q, kb, dl * random.uniform(0.3, 0.45), 0.18, b == 0, kroki=7, od=0.6, lisc=(0.05, 1.0))   # KRYTYK r4: nad nasadą zieleń, jeden krótki kłos
        for b in range(random.randint(3, 4)):   # KRYTYK r4: zielone gałązki też w środku, też w środku (nad nasadą zieleń i pnie jak na wzorze)   # zielone gałązki bez kwiatów (KRYTYK r3: nie w środku, tam był zielony klin) (listki między kłosami i nisko przy pniu, jak na wzorze)
            t = random.uniform(0.03, 0.3); q = p0 + kier.normalized() * dl * t; kb = (kier.normalized() + Vector((random.uniform(-.8, .8), random.uniform(-.9, -.1), 0.1))).normalized()   # KRYTYK r4: nisko i w stronę kamery (wzór: nad nasadą zielone gałązki, nie goły wachlarz łodyg)
            galaz(q, kb, dl * random.uniform(0.25, 0.45), 0.14, False, kroki=5, lisc=(0.05, 1.0))
    o = bpy.data.objects.new('lodygi', krz); bpy.context.scene.collection.objects.link(o)
    ml = bpy.data.materials.new('kora_wrzos'); ml.use_nodes = True; nt = ml.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.8
    tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.0; mr.inputs['From Max'].default_value = WYS * 0.8
    rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = srgb('#5a3a26'); rp.color_ramp.elements[1].color = srgb('#a4643a'); rp.color_ramp.elements[0].position = 0.2; rp.color_ramp.elements[1].position = 0.85   # KRYTYK r4: łodygi rdzawobrązowe jak na wzorze (było szarooliwkowe; brąz 5,7% kępy wobec 35%)   # stare łodygi szarobrązowe (taupe), młode oliwkowe
    nt.links.new(tc.outputs['Object'], sx.inputs[0]); nt.links.new(sx.outputs['Z'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], b.inputs['Base Color'])
    kora_tekstura(nt, b, rp.outputs['Color'], 'bark_willow', 0.35, 0.6)   # kora Poly Haven CC0 (krytyk: łodygi bez materiału, std 7 wobec 18 na wzorze)
    o.data.materials.append(ml)
    ml_ao = ml.node_tree; ao_wstaw(ml_ao, ml_ao.nodes['Principled BSDF'], 2.0, 0.25)
    mp_ = mat_atr('platki', 0.65, sss=0.08); mp_.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0.3; ao_wstaw(mp_.node_tree, mp_.node_tree.nodes['Principled BSDF'], 1.2, 0.55)
    ml2 = mat_atr('liscie_wrzos', 0.7, bump=0.1); ao_wstaw(ml2.node_tree, ml2.node_tree.nodes['Principled BSDF'], 2.0, 0.25)
    kw.obiekt('kwiaty', mp_); li.obiekt('liscie', ml2, gladkie=False)
    mg = bpy.data.materials.new('gleba_wrzos'); mg.use_nodes = True; ng = mg.node_tree; bg = ng.nodes['Principled BSDF']; bg.inputs['Roughness'].default_value = 0.92; kb_ = ng.nodes.new('ShaderNodeRGB'); kb_.outputs[0].default_value = srgb('#7a5638')   # KRYTYK r4: ciemniejsza ściółka (było pomarańczowe „talerzyk”: wzór L* 31, C* 24, h 60)
    kora_tekstura(ng, bg, kb_.outputs[0], 'forest_leaves_04', 1.6, 1.0)   # G r3 (krytyk r2): kopczyk ściółki z liści, Poly Haven CC0 forest_leaves_04 (wcześniej płaski placek, std L 12 wobec 43 na wzorze); skala we współrzędnych obiektu (±1), nie w jednostkach sceny
    gl = kula((0, 0, -0.3), (7.6, 5.2, 0.6), mg, 64); tx = bpy.data.textures.new('gruda', 'CLOUDS'); tx.noise_scale = 0.9   # KRYTYK r4: kopczyk 0,39 szerokości kępy (było 0,29)
    dsp = gl.modifiers.new('grudy', 'DISPLACE'); dsp.texture = tx; dsp.strength = 0.35; gl.modifiers.new('sub', 'SUBSURF').render_levels = 2
    kor = bpy.data.curves.new('korzenie', 'CURVE'); kor.dimensions = '3D'; kor.bevel_depth = 1.0; kor.bevel_resolution = 3; kor.use_fill_caps = False
    for k in range(6):   # G r3: łukowate korzenie z nasady, wychodzą nad ściółkę i znikają w niej (wcześniej proste stożki jak kołki)
        a = k / 6 * math.tau + random.uniform(-.25, .25) + 0.3; d2 = Vector((math.cos(a), math.sin(a) * 0.75, 0)); sp = kor.splines.new('POLY'); sp.points.add(3)
        for i, (rr, z, rad) in enumerate([(0.2, 0.6, 0.3), (1.6, 0.9, 0.22), (3.0, 0.5, 0.13), (4.3, -0.4, 0.06)]): q = d2 * rr * random.uniform(0.9, 1.1); sp.points[i].co = (q.x, q.y, z, 1); sp.points[i].radius = rad
    for k in range(14):   # cienkie korzonki rozchodzące się po ściółce (kontrast u podstawy jak na wzorze)
        a = random.uniform(0, math.tau); d2 = Vector((math.cos(a), math.sin(a) * 0.7, 0)); sp = kor.splines.new('POLY'); sp.points.add(3); r0 = random.uniform(0.5, 1.5); dl_ = random.uniform(3.0, 5.5)
        for i in range(4): t = i / 3; q = d2 * (r0 + dl_ * t) + Vector((random.uniform(-.3, .3), random.uniform(-.3, .3), 0)); sp.points[i].co = (q.x, q.y, 0.35 - 0.45 * t * t, 1); sp.points[i].radius = 0.12 - 0.09 * t
    for k in range(420):   # ściółka: patyczki i igiełki na kopczyku (KRYTYK r4: gęściej i do samego brzegu: brzeg poszarpany, nie gładka elipsa)
        a = random.uniform(0, math.tau); rr = 7.4 * math.sqrt(random.random()); c0 = Vector((math.cos(a) * rr, math.sin(a) * rr * 0.7, 0)); z0 = -0.3 + 0.6 * math.sqrt(max(0.0, 1 - (c0.x / 6.5) ** 2 - (c0.y / 4.6) ** 2)) + 0.05; kk = random.uniform(0, math.tau); dl_ = random.uniform(0.5, 1.1)
        sp = kor.splines.new('POLY'); sp.points.add(1); sp.points[0].co = (c0.x, c0.y, z0, 1); sp.points[1].co = (c0.x + math.cos(kk) * dl_, c0.y + math.sin(kk) * dl_ * 0.7, z0 + random.uniform(-.1, .1), 1); sp.points[0].radius = sp.points[1].radius = random.uniform(0.04, 0.08)
    ok_ = bpy.data.objects.new('korzenie', kor); bpy.context.scene.collection.objects.link(ok_); ok_.data.materials.append(ml)
    print('WRZOS kwiatki', len(kw.k) // len(DF), 'listki', len(li.k) // len(LF), 'zakres x', round(bb[0], 1), round(bb[1], 1), 'z', round(bb[2], 1), round(bb[3], 1))
    cx, w2, h2 = (bb[0] + bb[1]) / 2, bb[1] - bb[0] + 8, bb[3] + 6
    kamera((cx, 0, h2 / 2 - 1.5), w2, h2 + 3, 3); render(plik, (0, 0, 0), 3)




def kolec():   # kolec jeża (krytyk oprawy r2): sześciokątny, ciemny przez 80% długości, zwężający się kremowy koniec 0,80–0,95 (jasna smuga jak na wzorze, nie kropka), ciemny czubek; zwraca też numer pasa każdej ściany
    V, F, P = [], [], []; n = 6; pier = [(0.0, 1.0), (0.5, 0.78), (0.82, 0.34), (0.95, 0.1), (0.995, 0.025)]   # KRYTYK r3 (D): kremowa smuga 0,82–0,95
    for z, r in pier:
        for k in range(n): a = k / n * math.tau; V.append((math.cos(a) * r, math.sin(a) * r, z))
    V.append((0, 0, 1.0)); top = len(V) - 1
    pas = [0, 0, 1, 2]   # odcinki między pierścieniami: ciemny, ciemny, krem, ciemny czubek
    for zi in range(len(pier) - 1):
        for k in range(n): a0 = zi * n + k; a1 = zi * n + (k + 1) % n; F.append((a0, a1, a1 + n, a0 + n)); P.append(pas[zi])
    for k in range(n): F.append(((len(pier) - 1) * n + k, (len(pier) - 1) * n + (k + 1) % n, top)); P.append(2)
    return V, F, P


def futro_na(o, gestosc, dl, kolor, kolor2, waga, nazwa='futro'):   # prawdziwe włoski (Cycles): cząsteczki HAIR z dziećmi, gęstość z wagi wierzchołków (np. tylko spód i pyszczek)
    vg = o.vertex_groups.new(name=nazwa + '_w'); mw = o.matrix_world
    for v in o.data.vertices: vg.add([v.index], max(0.0, min(1.0, waga(mw @ v.co))), 'REPLACE')
    hm = bpy.data.materials.new(nazwa + '_m'); hm.use_nodes = True; nt = hm.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF']); out = nt.nodes['Material Output']
    hb = nt.nodes.new('ShaderNodeBsdfHairPrincipled'); hb.parametrization = 'COLOR'; hb.inputs['Color'].default_value = srgb(kolor); hb.inputs['Roughness'].default_value = 0.45
    inf = nt.nodes.new('ShaderNodeHairInfo'); mx = nt.nodes.new('ShaderNodeMixRGB'); mx.inputs[1].default_value = srgb(kolor2); mx.inputs[2].default_value = srgb(kolor)
    nt.links.new(inf.outputs['Intercept'], mx.inputs['Fac']); nt.links.new(mx.outputs['Color'], hb.inputs['Color']); nt.links.new(hb.outputs[0], out.inputs['Surface'])
    o.data.materials.append(hm); bpy.context.view_layer.objects.active = o; mod = o.modifiers.new(nazwa, 'PARTICLE_SYSTEM'); ps = o.particle_systems[-1]; st = ps.settings   # lista slotów materiału bierze się z aktywnego obiektu
    st.type = 'HAIR'; st.count = gestosc; st.hair_length = dl; st.use_advanced_hair = True; st.material_slot = hm.name
    st.child_type = 'INTERPOLATED'; st.rendered_child_count = 8; st.child_percent = 3; st.roughness_1 = 0.06; st.roughness_2 = 0.03; st.kink = 'NO'
    st.root_radius = 0.07; st.tip_radius = 0.0; st.radius_scale = 1.0; st.use_hair_bspline = True; st.render_step = 3
    st.normal_factor = 1.0; st.tangent_factor = 0.0; st.factor_random = 0.25
    ps.vertex_group_density = vg.name; ps.vertex_group_length = vg.name
    return o


def wlos():   # krótki włosek futra: czworokątny stożek, nasada ciemniejsza (ściany 0–3), koniec jaśniejszy (4–7)
    V = [(math.cos(k * math.pi / 2) * 1, math.sin(k * math.pi / 2) * 1, 0) for k in range(4)] + [(math.cos(k * math.pi / 2) * .55, math.sin(k * math.pi / 2) * .55, .5) for k in range(4)] + [(0, 0, 1)]
    F = [(k, (k + 1) % 4, (k + 1) % 4 + 4, k + 4) for k in range(4)] + [(k + 4, (k + 1) % 4 + 4, 8) for k in range(4)]
    return V, F


def futro_siatka(zb, n, punkt, kier, dl, kol0, kol1, gr=0.075):   # n włosków: punkt() → (pozycja, normalna), kier(pos, normalna) → kierunek; kolor od nasady do końca
    import random
    WV, WF = wlos()
    for i in range(n):
        p, nrm = punkt(); d = kier(p, nrm); L = random.uniform(*dl); M = Matrix.Translation(p) @ baza_od(d) @ Matrix.Diagonal((gr, gr, L, 1))
        a = lin(random.choice(kol0), random.uniform(-.1, .1)); b = lin(random.choice(kol1), random.uniform(-.1, .1)); zb.dodaj(WV, WF, M, [a] * 4 + [b] * 4)


def na_elipsoidzie(c, r, warunek=lambda n: True):   # losowy punkt na elipsoidzie (środek c, półosie r) z normalną; warunek na kierunek normalnej
    import random
    while True:
        v = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized()
        if not warunek(v): continue
        p = Vector((c[0] + v.x * r[0], c[1] + v.y * r[1], c[2] + v.z * r[2])); nrm = Vector((v.x / r[0], v.y / r[1], v.z / r[2])).normalized(); return p, nrm


def rodzic(dziecko, r):   # przypina obiekt do rodzica bez zmiany położenia (chód: tułów i biodra)
    bpy.context.view_layer.update(); dziecko.parent = r; dziecko.matrix_parent_inverse = r.matrix_world.inverted(); return dziecko


def jez_jablko(baza, wys=6.0):   # jabłko z modelu Poly Haven CC0 food_apple_01 (dołek, ogonek, przetchlinki); kolor: tekstura modelu nałożona na rampę wzdłuż X (czerwień → pomarańcz → żółtozielony, jak na wzorze)
    g = os.path.join(TEKSTURY, 'food_apple_01', 'food_apple_01_1k.gltf')
    if not os.path.exists(g): print('UWAGA: brak modelu jabłka', g); return None
    przed = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=g); nowe = list(set(bpy.data.objects) - przed); o = [q for q in nowe if q.type == 'MESH'][0]
    for q in nowe:
        if q is not o: bpy.data.objects.remove(q, do_unlink=True)
    o.parent = None; o.location = (0, 0, 0); o.rotation_euler = (0, 0, 0); bpy.context.view_layer.update()
    zz = [v.co.z for v in o.data.vertices]; xs = [v.co.x for v in o.data.vertices]; k = wys / (max(xs) - min(xs)); o.scale = (k, k, k)   # szerokość jabłka wys j. (model w metrach, początek pod spodem)
    m = bpy.data.materials.new('jablko'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.45; b.inputs['Coat Weight'].default_value = 0.15; b.inputs['Specular IOR Level'].default_value = 0.3   # KRYTYK r4: połysk (wzór L* p95 78, my 64)
    td = nt.nodes.new('ShaderNodeTexImage'); td.image = bpy.data.images.load(os.path.join(TEKSTURY, 'food_apple_01', 'textures', 'food_apple_01_diff_1k.jpg'))
    tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sx.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = min(xs); mr.inputs['From Max'].default_value = max(xs); nt.links.new(sx.outputs['X'], mr.inputs['Value'])
    tn = nt.nodes.new('ShaderNodeTexNoise'); tn.inputs['Scale'].default_value = 40.0; tn.inputs['Detail'].default_value = 4; ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = 0.14; ad.inputs[2].default_value = -0.07   # granica kolorów nierówna (smugi)
    nt.links.new(tn.outputs['Fac'], ad.inputs[0]); a2 = nt.nodes.new('ShaderNodeMath'); a2.operation = 'ADD'; nt.links.new(mr.outputs['Result'], a2.inputs[0]); nt.links.new(ad.outputs['Value'], a2.inputs[1])
    rp = nt.nodes.new('ShaderNodeValToRGB'); e0, e1 = rp.color_ramp.elements[0], rp.color_ramp.elements[1]; e0.position = 0.0; e0.color = srgb('#c41018'); e1.position = 0.92; e1.color = srgb('#d8b434')
    e2 = rp.color_ramp.elements.new(0.36); e2.color = srgb('#d0221a'); e3 = rp.color_ramp.elements.new(0.56); e3.color = srgb('#e05a1c'); e4 = rp.color_ramp.elements.new(0.78); e4.color = srgb('#e4962a')   # KRYTYK r4: czerwień/pomarańcz/żółć 43/40/18% jak wzór (było 61/25/11), bez zieleni
    nt.links.new(a2.outputs['Value'], rp.inputs['Fac'])
    sw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(td.outputs['Color'], sw.inputs['Color']); mn = nt.nodes.new('ShaderNodeMath'); mn.operation = 'MULTIPLY_ADD'; mn.inputs[1].default_value = 1.6; mn.inputs[2].default_value = 0.55   # jasność z tekstury (plamki, smugi), średnio ok. 1
    nt.links.new(sw.outputs['Val'], mn.inputs[0]); mx = nt.nodes.new('ShaderNodeVectorMath'); mx.operation = 'SCALE'; nt.links.new(rp.outputs['Color'], mx.inputs[0]); nt.links.new(mn.outputs['Value'], mx.inputs['Scale']); nt.links.new(mx.outputs['Vector'], b.inputs['Base Color'])
    pn = os.path.join(TEKSTURY, 'food_apple_01', 'textures', 'food_apple_01_nor_gl_1k.jpg')
    if os.path.exists(pn):
        tn2 = nt.nodes.new('ShaderNodeTexImage'); tn2.image = bpy.data.images.load(pn); tn2.image.colorspace_settings.name = 'Non-Color'; nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.8
        nt.links.new(tn2.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    pj = bpy.data.objects.new('jablko_os', None); bpy.context.scene.collection.objects.link(pj); pj.location = baza; o.location = baza; bpy.context.view_layer.update()
    top = max(o.data.vertices, key=lambda v: v.co.z).co; T0 = o.matrix_world @ Vector((top.x, top.y, top.z)); kc = bpy.data.curves.new('ogonek', 'CURVE'); kc.dimensions = '3D'; kc.bevel_depth = 1.0; kc.bevel_resolution = 2; sp = kc.splines.new('POLY'); sp.points.add(2)   # KRYTYK r4: ogonek nad obrysem (wzór: 7% wysokości jabłka; model ma go w dołku, z kamery 12° nie wystaje)
    for i, (dx, dz, rr) in enumerate([(0.0, -0.5, 0.2), (0.12, 0.5, 0.16), (0.42, 1.25, 0.12)]): sp.points[i].co = (T0.x + dx, T0.y, T0.z + dz, 1); sp.points[i].radius = rr
    og = bpy.data.objects.new('ogonek', kc); bpy.context.scene.collection.objects.link(og); og.data.materials.append(mat('ogonek_m', '#4a2c14', 0.7)); rodzic(og, o)
    rodzic(o, pj); return pj


def jez_odcinek(nazwa, l, r0, r1, m, nfut, FK0, FK1, fdl=(0.3, 0.55)):   # odcinek nogi wzdłuż −Z od stawu w (0, 0, 0), z futrem skierowanym w dół i do tyłu; zwraca pusty obiekt stawu
    import random
    przed = set(bpy.data.objects); walec(nazwa, r1, r0, l, (0, 0, -l / 2), m=m)
    nf = Zbior(); futro_siatka(nf, nfut, lambda: (lambda a, t: (Vector((math.cos(a) * (r0 + (r1 - r0) * t), math.sin(a) * (r0 + (r1 - r0) * t), -l * t)), Vector((math.cos(a), math.sin(a), 0))))(random.uniform(0, math.tau), random.uniform(0.02, 0.98)),
                               lambda p, nrm: (nrm * 0.3 + Vector((-0.25, 0, -0.95))).normalized(), fdl, FK0, FK1, 0.06); nf.obiekt(nazwa + '_f', mat_atr(nazwa + '_fm', 0.75))
    st = bpy.data.objects.new(nazwa + '_staw', None); bpy.context.scene.collection.objects.link(st)
    for ob in set(bpy.data.objects) - przed:
        if ob is not st: rodzic(ob, st)
    return st


def jez_stopa(lapa, pazur):   # stopa od kostki w (0, 0, 0): poduszka, 4 paluszki (promień 0,3) i jasne pazurki 0,7; podeszwa na z = −0,77
    przed = set(bpy.data.objects); kula((0.45, 0, -0.4), (1.05, 0.85, 0.38), lapa, 20)
    for dy in (-0.66, -0.22, 0.22, 0.66):
        kula((1.5 - 0.25 * abs(dy), dy * 1.12, -0.5), (0.45, 0.3, 0.27), lapa, 12); walec('pazur', 0.11, 0.02, 0.62, (2.15 - 0.25 * abs(dy), dy * 1.12, -0.62), rot=(0, math.radians(108), 0), m=pazur)   # paluszki rozstawione wachlarzem, pazurki w dół
    st = bpy.data.objects.new('stopa_staw', None); bpy.context.scene.collection.objects.link(st)
    for ob in set(bpy.data.objects) - przed:
        if ob is not st: rodzic(ob, st)
    return st


def jez_ik(H, T, l1, l2):   # dwa odcinki w płaszczyźnie XZ: biodro H, kostka T (Vector); staw zgięty do tyłu; zwraca kolano
    d = T - H; dl = min(d.length, l1 + l2 - 0.02); u = d.normalized(); al = math.acos(max(-1.0, min(1.0, (l1 * l1 + dl * dl - l2 * l2) / (2 * l1 * dl))))
    ux, uz = u.x * math.cos(-al) - u.z * math.sin(-al), u.x * math.sin(-al) + u.z * math.cos(-al); return Vector((H.x + l1 * ux, H.y, H.z + l1 * uz))


def jez_ustaw(st, A, B):   # pusty obiekt odcinka: staw w A, oś −Z w stronę B (obrót wokół Y)
    st.location = A; d = B - A; st.rotation_euler = (0, math.atan2(-d.x, -d.z), 0)


def jez_final(klatek=8, plik='zw_jez', px=6):   # G (9.11, krytyk oprawy r1–r2): jeż według wzoru i promptu projektantki; tułów, głowa, jabłko i nogi z kolanem osobno (chód: stopa płasko w podporze, ruch wtórny głowy i jabłka)
    import random
    czysto(); swiatla_g(); slonce('jez_dol', (105, 0, 20), '#ffe2c0', 0.5, 30); random.seed(1909); bpy.context.scene.world.node_tree.nodes['Background'].inputs[0].default_value = srgb('#e2d6c6')   # KRYTYK r4: niebo sceny jeża ciepłe, nie niebieskie (wzór: kolce a* 14, b* 25; my a* 8–11, b* 20)   # ciepłe odbicie od ziemi: brzuch i nogi nie toną w cieniu
    s0 = bpy.context.scene; s0.cycles.samples = max(A.samples, 96)
    CX, CZ, RX, RY, RZ = 0.0, 12.6, 14.8, 9.4, 9.2   # KRYTYK r3 (luka 7): dłuższy i niższy tułów (długość/wysokość 1,51 → ok. 1,6 jak wzór), wyżej nad ziemią   # tułów: zwarty owal (projektantka: okrąglutki), nieco wyżej (widać malutkie nóżki)
    tulow = bpy.data.objects.new('tulow', None); s0.collection.objects.link(tulow); tulow.location = (CX, 0, 0)
    glowa = bpy.data.objects.new('glowa', None); s0.collection.objects.link(glowa); glowa.location = (CX + 8.0, 0, CZ - 1.0)   # oś kiwania głową (kark)
    przed = set(bpy.data.objects)
    kula((CX, 0, CZ), (RX * 0.98, RY * 0.98, RZ * 0.98), mat('jez_skora', '#3a2312', 1.0), 48)   # ciemna skóra pod kolcami (przerwy nie szarzeją)
    FUT0, FUT1 = ['#94582a', '#86501f'], ['#d8954e', '#cc8a44', '#e0a05a']; GL0, GL1 = ['#c08448', '#b87a42'], ['#f2c68c', '#eabb7e', '#f8d29c']   # boki nasycone (krytyk r2), głowa jaśniejsza
    tyl = lambda p, nrm: (nrm * 0.45 + Vector((-0.85, 0, -0.15))).normalized()   # futro układa się do tyłu i lekko w dół
    ft = Zbior()
    futro_siatka(ft, 3500, lambda: na_elipsoidzie((CX, 0, CZ), (RX, RY, RZ), lambda v: v.x > 0.42 and v.z >= 0.05), tyl, (0.7, 1.1), GL0, GL1, 0.075)   # kark i policzki w kolorze głowy (bez ciemnego „kaptura”)
    futro_siatka(ft, 9000, lambda: na_elipsoidzie((CX, 0, CZ), (RX, RY, RZ), lambda v: v.z < 0.05), lambda p, nrm: (nrm * 0.45 + Vector((-0.7, 0, -0.45))).normalized(), (0.9, 1.5), FUT0, FUT1, 0.08)   # spód i boki pod kolcami
    futro_siatka(ft, 2200, lambda: na_elipsoidzie((CX + 1.5, -0.4, CZ - 4.6), (RX * 0.82, RY * 0.86, 5.0), lambda v: v.z < -0.2), lambda p, nrm: (nrm * 0.5 + Vector((-0.6, 0, -0.5))).normalized(), (0.5, 0.8), ['#c88a48'], ['#dea25c', '#e2ae6c'], 0.07)   # brzuch nasycony (krytyk r2: #e9c48e)
    ft.obiekt('futro', mat_atr('futro', 0.75, sheen=0.35))
    UCHO = Vector((CX + 11.6, -4.1, CZ + 2.5))
    zb = Zbior(); KV, KF, KP = kolec(); KOL = [['#2e1003', '#260c02', '#361404'], ['#c4945c', '#b88a52', '#cc9e68'], ['#2e1003', '#361404', '#260c02']]; KOLP = ['#6a4422', '#5e3a1c', '#744a28']   # KRYTYK r4: krem ciepły L* ok. 64 (był #a87c4a: L*>60 tylko 4% kolców wobec 10% na wzorze), ciemny pas ciemniejszy (p10 L* 18 wobec 11); KOLP: jaśniejszy kolec przy karku (wzór: ciemne 0,35 w pasie karku, my 0,52)   # ciemny kolec, kremowy pas, ciemny czubek (krytyk r2)
    for k in range(10000):   # kolce: kopuła od czoła po zad i na boki do futra, różne kierunki (kolczasta krawędź), bez kolców przy uchu; granica na czole poszarpana
        if k % 6 == 0: u0 = random.uniform(-0.99, 0.74); v0 = random.uniform(-0.15, math.pi + 0.15); dk = Vector((0, random.uniform(-.1, .1), random.uniform(-.05, .1))); dl0 = random.uniform(4.4, 6.0)   # KRYTYK r4: kolce w kępkach po 6 (wzór: jodełki jasnych końców z ciemnymi przerwami, koherencja 0,58; my 0,45)
        u = max(-0.99, min(0.74, u0 + random.uniform(-0.035, 0.035))); v = v0 + random.uniform(-0.05, 0.05); r = math.sqrt(1 - u * u); j = random.uniform(-0.08, 0.08)
        nx, ny, nz = u, math.cos(v) * r, math.sin(v) * r
        if nz < -0.12 or (u > 0.45 + j and nz < 0.42) or (u > 0.62 + j and nz < 0.6): continue
        c = Vector((CX + nx * RX * 0.96, ny * RY * 0.96, CZ + nz * RZ * 0.96))
        if (c - UCHO).length < 2.8: continue
        n_ = Vector((nx, ny, nz)); t_ = Vector((-1.0, 0.0, -0.2)); t_ = (t_ - n_ * n_.dot(t_)).normalized()   # KRYTYK r3: kolce leżą wzdłuż skóry do tyłu
        st = random.random() < 0.08 and nz > 0.45; d = (t_ + n_ * (random.uniform(0.55, 0.85) if st else random.uniform(0.1, 0.28)) + dk + Vector((0, random.uniform(-.03, .03), random.uniform(-.02, .03)))).normalized()   # KRYTYK r4: kierunek wspólny dla kępki   # co siódmy kolec sterczy (poszarpany obrys grzbietu jak na wzorze)
        dl = dl0 * random.uniform(0.9, 1.1) * (0.7 if u > 0.4 else 0.85 if u > 0.25 else 1.0) * (1.12 if st else 1.0); M = Matrix.Translation(c) @ baza_od(d) @ Matrix.Diagonal((0.3, 0.3, dl * 1.2, 1))
        kol = [lin(random.choice(KOLP if (p == 0 and u > 0.3) else KOL[p]), random.uniform(-.12, .12)) for p in KP]; zb.dodaj(KV, KF, M, kol)
    n = 0
    while n < 600:   # grzywka: krótsze kolce na ciemieniu (granica z futrem głowy bez „kaptura”)
        u = random.uniform(0.5, 0.8); v = random.uniform(0.15, math.pi - 0.15); r = math.sqrt(1 - u * u); nx, ny, nz = u, math.cos(v) * r, math.sin(v) * r
        if nz < 0.38: continue
        c = Vector((CX + nx * RX * 0.97, ny * RY * 0.97, CZ + nz * RZ * 0.97))
        if (c - UCHO).length < 2.6: continue
        d = (Vector((nx, ny, nz)) * random.uniform(0.35, 0.7) + Vector((-0.9, random.uniform(-.3, .3), random.uniform(-.15, .3)))).normalized(); M = Matrix.Translation(c) @ baza_od(d) @ Matrix.Diagonal((0.28, 0.28, random.uniform(2.0, 3.0), 1))
        zb.dodaj(KV, KF, M, [lin(random.choice(KOL[p]), random.uniform(-.12, .12)) for p in KP]); n += 1
    kk = zb.obiekt('kolce', mat_atr('kolce', 0.8)); kk.active_material.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0.25   # matowe: odbłyski nieba nie szarzą ciemnych kolców
    for ob in set(bpy.data.objects) - przed: rodzic(ob, tulow)
    przed = set(bpy.data.objects)   # głowa: osobno (kiwa się w chodzie)
    GL, GR = (CX + 11.2, 0, CZ - 1.8), (6.2, 5.1, 5.0); kula(GL, (GR[0] * .97, GR[1] * .97, GR[2] * .97), mat('glowa_s', '#b48655', 0.9), 40)
    pysk = walec('pysk', 4.2, 1.05, 5.0, (CX + 16.7, 0, CZ - 2.9), rot=(0, math.radians(98), 0), m=mat('pysk_s', '#7a5236', 0.85)); gladko(pysk, 1)   # pyszczek ciemnieje ku nosowi (krytyk r2)
    fg = Zbior()
    futro_siatka(fg, 7000, lambda: na_elipsoidzie(GL, GR, lambda v: v.x > -0.6), tyl, (0.6, 1.0), GL0, GL1, 0.07)   # głowa: jasne, karmelowe
    sn = lambda t0, t1: (lambda t, a: (Vector((CX + 14.0 + 5.0 * t, math.cos(a) * (4.0 - 2.9 * t), CZ - 2.4 - 0.9 * t + math.sin(a) * (4.0 - 2.9 * t))), Vector((0, math.cos(a), math.sin(a)))))(random.uniform(t0, t1), random.uniform(0, math.tau))
    kp = lambda p, nrm: (nrm * 0.5 + Vector((-0.85, 0, 0))).normalized()
    futro_siatka(fg, 1700, lambda: sn(0.0, 0.45), kp, (0.4, 0.65), ['#9a6c44'], ['#d2a06a', '#c89462'], 0.05)   # pyszczek przy głowie: jaśniejszy
    futro_siatka(fg, 2300, lambda: sn(0.4, 1.0), kp, (0.3, 0.5), ['#5e3e28'], ['#8a6448', '#7e5a40'], 0.045)   # do samego czubka: ciemnobrązowe (wzór)
    fg.obiekt('futro_g', mat_atr('futro_g', 0.75, sheen=0.35))
    nos = mat('nos', '#1c110b', 0.2); nos.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 0.15
    kula((CX + 18.6, 0, CZ - 3.2), (1.15, 1.05, 0.9), nos, 20)   # nos osadzony na stożku pyszczka (nie kulka na czubku)
    for dy in (-0.42, 0.42): kula((CX + 19.6, dy, CZ - 3.45), (0.2, 0.2, 0.2), mat('nozdrze', '#050303', 0.6), 10)
    oko = mat('teczowka', '#140a06', 0.3); oko.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 0.0; oko.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0.05   # KRYTYK r3: oko ciemne, jeden błysk
    E = Vector((CX + 15.0, -3.95, CZ - 0.4)); kula(tuple(E), (1.0, 0.5, 1.0), oko, 24); kula(tuple(E + Vector((0.05, -0.28, 0.02))), (0.55, 0.3, 0.55), mat('zrenica', '#020101', 0.2), 16)   # tęczówka i źrenica pod lakierem
    kula(tuple(E + Vector((0, 0.15, 0))), (1.22, 0.42, 1.15), mat('powieka', '#2a1810', 0.7), 20)   # płaska ciemna powieka za gałką oka (bez „gogli”)
    kula(tuple(E + Vector((-0.25, -0.5, 0.35))), (0.2, 0.1, 0.2), emisja(mat('blask_oka', '#ffffff', 0.2), '#ffffff', 3.0), 8)   # mały błysk
    o = kula(tuple(UCHO), (2.3, 0.8, 2.3), mat('ucho', '#c08a70', 0.7), 20); o.rotation_euler = (0, 0, math.radians(25)); o = kula(tuple(UCHO + Vector((0.15, -0.6, -0.25))), (1.4, 0.3, 1.4), mat('ucho_w', '#5c2c2c', 0.9), 16); o.rotation_euler = (0, 0, math.radians(25))   # KRYTYK r4: muszla i wnętrze różowawe (wzór a* 18, my 13), wnętrze mniejsze i niżej: jasny brzeg dookoła, nie „dziura”   # wnętrze ucha wciśnięte w muszlę
    for ob in set(bpy.data.objects) - przed:
        if ob is not glowa: rodzic(ob, glowa)
    rodzic(glowa, tulow)
    AX, AZ = CX - 1.5, CZ + RZ + 0.45; jab = jez_jablko(Vector((AX, 0.4, AZ)), 8.7)   # KRYTYK r4: szerokość jabłka 0,207 → 0,237 długości ciała (wzór)
    if jab: jab.rotation_euler = (math.radians(-12), 0, math.radians(-14)); rodzic(jab, tulow)   # KRYTYK r3 (luka 8): ogonek wystaje nad obrys
    lapa = mat('lapa', '#4a2814', 0.75); pazur = mat('pazur', '#7a6650', 0.45); noga_m = mat('noga_s', '#54260a', 1.0); FK0, FK1 = ['#5a2806', '#52240a'], ['#8c4612', '#82400e']   # nogi ciemne (krytyk r2)
    NOGI = [(8.2, -4.4, 0.0), (8.8, 4.2, math.pi), (-7.6, -4.2, math.pi), (-7.0, 4.4, 0.0)]   # przednia bliższa w parze z tylną dalszą (przekątne)
    BIODRO, L1, L2, ZA, AMP, UNIES = 6.8, 3.45, 3.4, 0.77, 2.49, 1.2   # KRYTYK r3 (luka 7): dłuższe nogi (AMP bez zmian: 1,8 j. gry na klatkę zostaje)   # AMP: pół kroku (stopa w podporze od +AMP do −AMP; 4 klatki × 1,2457 j. = 1,8 j. gry na klatkę przy skali 1,445)
    nogi = []
    for (x, y, f) in NOGI:
        u = jez_odcinek('udo', L1, 1.3, 1.1, noga_m, 520, FK0, FK1); g = jez_odcinek('golen', L2, 1.1, 0.85, noga_m, 460, FK0, FK1); s = jez_stopa(lapa, pazur)   # KRYTYK r3: grubsze nogi (0,06 → ok. 0,075 długości ciała)
        nogi.append((x, y, f, u, g, s))
    kamera((CX + 4, 0, 13), 52, 34, px)
    for k in range(klatek):   # chód: przekątne pary nóg; podpór 4 klatki, stopa sunie liniowo i leży płasko; przeniesienie z uniesieniem i palcami w dół
        ph = k / klatek * math.tau
        tulow.location.z = -0.35 * math.cos(2 * ph); tulow.rotation_euler = (0, math.radians(1.5 * math.sin(ph)), 0)   # najwyżej w środku podporu
        glowa.rotation_euler = (0, math.radians(2.0 * math.cos(2 * ph)), 0); glowa.location.z = CZ - 1.0 + 0.2 * math.cos(2 * ph + 0.5)   # ruch wtórny głowy
        if jab: jab.rotation_euler = (math.radians(-12), math.radians(3.0 * math.sin(ph - 0.6)), math.radians(-14)); jab.location.z = AZ + 0.15 * math.cos(2 * ph - 0.8)   # jabłko spóźnia się za grzbietem
        bpy.context.view_layer.update()
        for (x, y, f, u, g, s) in nogi:
            H = tulow.matrix_world @ Vector((x, y, BIODRO)); q = (ph + f) % math.tau
            if q < math.pi: sx = AMP * (1 - 2 * q / math.pi); sz = ZA; kat = 0.0
            else: t = (q - math.pi) / math.pi; sx = -AMP + 2 * AMP * (1 - math.cos(math.pi * t)) / 2; sz = ZA + UNIES * math.sin(math.pi * t); kat = 15 * math.sin(math.pi * t)
            T = Vector((x + sx, y, sz)); K = jez_ik(H, T, L1, L2); jez_ustaw(u, H, K); jez_ustaw(g, K, T); s.location = T; s.rotation_euler = (0, math.radians(kat), 0)
        render(plik + ('' if klatek == 1 else '_k%d' % k), (0, 0, 0), px)
        if k == 0 and klatek > 1: render(plik, (0, 0, 0), px)


def r_muchomor():
    czysto(); swiatla()
    noz = mat('trzon', '#f4f0e6', 0.6, 0, szum=2.5, kolor2='#e2dccd'); kula((0, 0, 7), (2.4, 2.4, 7.5), noz)
    walec('pierscien', 3.4, 2.6, 1.1, (0, 0, 11), m=noz)
    kap = emisja(mat('kapelusz', '#d6201f', 0.4, 0, sheen=0.3, szum=1.0, kolor2='#e8392b'), '#ff3a2a', 0.12)
    kula((0, 0, 15.5), (9.5, 9.5, 5.2), kap); kula((0, 0, 13.6), (8.8, 8.8, 1.4), noz)
    krop = mat('kropki', '#fffaf0', 0.6)
    for (x, z, s) in [(-5, 18.5, 1.3), (0, 20.3, 1.2), (5, 18.3, 1.4), (-7.6, 15.6, 1.0), (7.8, 15.8, 1.0), (-2.5, 16.8, 0.9), (2.8, 16.2, 0.9)]: kula((x, -6.4 + abs(x) * 0.25, z), (s, s * 0.6, s), krop, 12)
    isk = emisja(mat('iskra', '#fffbe6', 0.4), '#fff4c2', 4.0)
    for (x, z, s) in [(-12, 22, 0.8), (11, 25, 0.7), (-10, 8, 0.6), (13, 11, 0.8)]: kula((x, -7, z), (s, s, s), isk, 10)
    kamera((0, 0, 13), 32, 30, 3); render('r_muchomor', (0, 0, 0), 3)


# ---------- M9 (specyfikacja projektantki 11.11, pkt 9.2 i 9.3): nagrody od zwierząt, w obecnym stylu gry (finalna grafika w G) ----------
# Kaktus z nasiona wilka (50% lasu: „Z nasiona wyrośnie wyjątkowa roślina. Na obecnym etapie ma to być kaktus.”) i magiczne trufle dzika (75% lasu).
# Kaktus: pędy z żebrami jako jedna siatka (przekrój z żebrami przesuwany wzdłuż ścieżki, zaokrąglony wierzchołek, kolor w wierzchołkach: jasne grzbiety),
# areole z drobnymi kolcami na grzbietach żeber, dwa kwiaty i pąk z płatków, iskry jak u muchomora. Render: --only r_kaktus --cel 800 (duży r_kaktus_z i mały r_kaktus).
def miesz_kol(a, b, t):   # mieszanie kolorów liniowych RGBA
    t = max(0.0, min(1.0, t)); return tuple(a[i] + (b[i] - a[i]) * t for i in range(4))


def rama_m(X, Y, Z):   # macierz 4×4 z osi X, Y, Z (kolumny)
    return Matrix(((X.x, Y.x, Z.x, 0), (X.y, Y.y, Z.y, 0), (X.z, Y.z, Z.z, 0), (0, 0, 0, 1)))


def bezier3(p0, p1, p2, p3, n=80):
    p0, p1, p2, p3 = map(Vector, (p0, p1, p2, p3))
    return [p0 * (1 - t) ** 3 + p1 * 3 * (1 - t) ** 2 * t + p2 * 3 * (1 - t) * t * t + p3 * t ** 3 for t in (i / n for i in range(n + 1))]


def sciezka_rowno(pkt, krok):   # łamana → punkty co równy odcinek (równe pierścienie i odstępy areoli)
    d = [0.0]
    for a, b in zip(pkt, pkt[1:]): d.append(d[-1] + (b - a).length)
    n = max(2, round(d[-1] / krok)); out = []; j = 0
    for i in range(n + 1):
        s = d[-1] * i / n
        while j < len(d) - 2 and d[j + 1] < s: j += 1
        t = (s - d[j]) / max(1e-9, d[j + 1] - d[j]); out.append(pkt[j].lerp(pkt[j + 1], min(1.0, t)))
    return out, d[-1] / n


def ramki(P):   # styczne i oś przekroju bez skrętu (transport równoległy) wzdłuż ścieżki
    T = [(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized() for i in range(len(P))]
    n = T[0].cross(Vector((0, 1, 0))) if abs(T[0].y) < 0.9 else T[0].cross(Vector((1, 0, 0)))
    N = [n.normalized()]
    for i in range(1, len(P)): N.append((T[i - 1].rotation_difference(T[i]) @ N[-1]).normalized())
    return T, N


def siatka_v(nazwa, V, F, Cv, m):   # siatka z kolorem w każdym wierzchołku (gładkie przejścia, np. jasne grzbiety żeber)
    me = bpy.data.meshes.new(nazwa); me.from_pydata(V, [], F); me.update()
    at = me.color_attributes.new('kol', 'FLOAT_COLOR', 'POINT')
    for i, c in enumerate(Cv): at.data[i].color = c
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(nazwa, me); bpy.context.scene.collection.objects.link(o); daj(o, m); return o


def kulka_vf(seg=8, pier=5):   # mała kula (wierzchołki, ściany) do Zbior
    V = [(0, 0, -1)]; F = []
    for i in range(1, pier):
        fi = -math.pi / 2 + math.pi * i / pier
        for k in range(seg): a = 2 * math.pi * k / seg; V.append((math.cos(fi) * math.cos(a), math.cos(fi) * math.sin(a), math.sin(fi)))
    V.append((0, 0, 1)); top = len(V) - 1
    for k in range(seg): F.append((0, 1 + (k + 1) % seg, 1 + k))
    for i in range(pier - 2):
        for k in range(seg): a = 1 + i * seg + k; b = 1 + i * seg + (k + 1) % seg; F.append((a, b, b + seg, a + seg))
    o = 1 + (pier - 2) * seg
    for k in range(seg): F.append((o + k, o + (k + 1) % seg, top))
    return V, F


def kolec_kaktusa(r, h, seg=5):   # cienki kolec wzdłuż Z: jasna nasada, ciemniejszy, słomkowy czubek
    V = [(math.cos(2 * math.pi * k / seg) * r, math.sin(2 * math.pi * k / seg) * r, 0) for k in range(seg)]
    V += [(math.cos(2 * math.pi * k / seg) * r * 0.45, math.sin(2 * math.pi * k / seg) * r * 0.45, h * 0.62) for k in range(seg)] + [(0, 0, h)]
    F = [(k, (k + 1) % seg, seg + (k + 1) % seg, seg + k) for k in range(seg)] + [(seg + k, seg + (k + 1) % seg, 2 * seg) for k in range(seg)]
    return V, F, [lin('#f7efd4')] * seg + [lin('#c9a066')] * seg


def platek_vf(dl, sz, miska=0.35, wywin=0.15, U=8, W=4):   # płatek: X = długość, Y = szerokość, Z = wnętrze kwiatu; brzegi uniesione (miska), koniec wywinięty na zewnątrz (wywin < 0: do środka, pąk)
    V, F, Uf = [], [], []
    for i in range(U + 1):
        u = i / U; w = sz * 0.5 * (0.22 * (1 - u) + 0.78 * max(0.0, math.sin(math.pi * u ** 0.85)) ** 0.75)
        for j in range(W + 1): v = -1 + 2 * j / W; V.append((u * dl, v * w, miska * w * v * v - wywin * dl * u * u))
    for i in range(U):
        for j in range(W): a = i * (W + 1) + j; F.append((a, a + 1, a + W + 2, a + W + 1)); Uf.append((i + 0.5) / U)
    return V, F, Uf


KAKTUS_KOL = {'dolina': '#2c6a3a', 'bok': '#4a9a4c', 'grzbiet': '#93d27c', 'mlody': '#b6e08c', 'nasada': '#7a8a4e'}


def ped_kaktusa(nazwa, P, R0, R1, zebra, m, gl=0.17, faza=math.pi / 2, wys_cap=0.85, dno=False):   # pęd z żebrami wzdłuż ścieżki P (równe odstępy); zwraca dane do areoli
    T, N = ramki(P); M = zebra * 8; L = len(P); K = {k: lin(v) for k, v in KAKTUS_KOL.items()}
    pier = []
    for i in range(L):
        t = i / (L - 1); r = (R0 + (R1 - R0) * t) * (1 + 0.035 * math.sin(math.pi * min(1.0, t * 1.4)))   # lekkie wybrzuszenie w dolnej części
        pier.append((P[i], T[i], N[i], r, 1.0, 0.0))
    pe, te, ne = P[-1], T[-1], N[-1]
    for j in range(1, 15):
        fi = math.radians(87 * j / 14); pier.append((pe + te * R1 * wys_cap * math.sin(fi), te, ne, R1 * math.cos(fi), math.cos(fi) ** 0.55, math.sin(fi)))
    V, F, C = [], [], []
    for (c, t_, n_, r, e, wz) in pier:
        b_ = t_.cross(n_)
        for k in range(M):
            th = faza + 2 * math.pi * k / M; f = ((1 + math.cos(zebra * (th - faza))) / 2) ** 0.7
            d = n_ * math.cos(th) + b_ * math.sin(th); p = c + d * r * (1 - gl * e * (1 - f)); V.append(tuple(p))
            kol = miesz_kol(K['dolina'], K['bok'], f * 1.7); kol = miesz_kol(kol, K['grzbiet'], f ** 5 * (0.85 + 0.15 * wz)); kol = miesz_kol(kol, K['mlody'], wz ** 1.5 * 0.6)
            C.append(miesz_kol(kol, K['nasada'], (1 - p.z / 3.5) * 0.55) if p.z < 3.5 else kol)
    nR = len(pier)
    for i in range(nR - 1):
        for k in range(M): a = i * M + k; b = i * M + (k + 1) % M; F.append((a, b, b + M, a + M))
    V.append(tuple(pe + te * R1 * wys_cap)); C.append(K['mlody']); top = len(V) - 1; o_ = (nR - 1) * M
    for k in range(M): F.append((o_ + k, o_ + (k + 1) % M, top))
    if dno:
        V.append(tuple(P[0])); C.append(K['dolina']); bot = len(V) - 1
        for k in range(M): F.append(((k + 1) % M, k, bot))
    siatka_v(nazwa, V, F, C, m)
    return {'P': P, 'T': T, 'N': N, 'R0': R0, 'R1': R1, 'zebra': zebra, 'faza': faza, 'wys_cap': wys_cap}


def kwiat_kaktusa(zb, c, a, R=1.0, pak=False):   # kwiat z trzech okółków płatków (koralowy róż, jaśniejszy do środka), pręciki i słupek; pak: zamknięty pąk z zielonymi łuskami
    import random
    a = a.normalized(); r0 = a.cross(Vector((0, 1, 0)))
    if r0.length < 0.1: r0 = a.cross(Vector((1, 0, 0)))
    r0.normalize(); r1 = a.cross(r0)
    W = [(13, 20, 4.7, 2.1, 0.35, 0.20, '#d6466f', '#ff92a8', 0.0, 0.45), (11, 40, 4.0, 1.85, 0.40, 0.14, '#e65b86', '#ffb3c3', 0.5, 0.32),
         (8, 62, 3.0, 1.55, 0.40, 0.06, '#ef789a', '#ffd9e2', 0.25, 0.2)]
    if pak: W = [(6, 50, 2.0, 1.4, 0.30, 0.10, '#4f9446', '#86c063', 0.0, 0.5), (7, 79, 3.8, 2.1, 0.55, -0.10, '#9cbd68', '#f2708f', 0.5, 0.25), (5, 83, 3.6, 1.8, 0.55, -0.12, '#c9a06e', '#f58aa3', 0.0, 0.1)]
    for (n, al, dl, sz, mi, wy, k0, k1, prz, odl) in W:
        PV, PF, PU = platek_vf(dl * R, sz * R, mi, wy); kol = [miesz_kol(lin(k0), lin(k1), u ** 0.8) for u in PU]
        for j in range(n):
            fi = 2 * math.pi * (j + prz) / n + random.uniform(-0.07, 0.07); rr = r0 * math.cos(fi) + r1 * math.sin(fi); al_ = math.radians(al + random.uniform(-5, 5))
            X = rr * math.cos(al_) + a * math.sin(al_); Z = -rr * math.sin(al_) + a * math.cos(al_); Y = Z.cross(X)
            zb.dodaj(PV, PF, Matrix.Translation(c + rr * odl * R) @ rama_m(X, Y, Z), kol)
    if pak: return
    KV, KF = kulka_vf(8, 5)
    zb.dodaj(KV, KF, Matrix.Translation(c + a * 0.25 * R) @ rama_m(r0, r1, a) @ Matrix.Diagonal((1.1 * R, 1.1 * R, 0.45 * R, 1)), lin('#b8325a'))   # ciemniejsze gardło kwiatu
    for k in range(26):   # pręciki: jasne nitki i żółte pylniki w pierścieniu wokół słupka
        fi = random.uniform(0, 2 * math.pi); rr = r0 * math.cos(fi) + r1 * math.sin(fi); q = c + a * random.uniform(1.0, 1.55) * R + rr * random.uniform(0.35, 0.95) * R
        NV, NF, _ = kolec_kaktusa(0.06 * R, (q - c).length); zb.dodaj(NV, NF, Matrix.Translation(c) @ baza_od(q - c), lin('#fff1c6'))
        zb.dodaj(KV, KF, Matrix.Translation(q) @ Matrix.Diagonal((0.2 * R, 0.2 * R, 0.2 * R, 1)), lin('#ffcf3a', random.uniform(-0.1, 0.1)))
    SV, SF, _ = kolec_kaktusa(0.16 * R, 2.1 * R); zb.dodaj(SV, SF, Matrix.Translation(c) @ baza_od(a), lin('#f6f2d6'))   # słupek
    for k in range(6):
        fi = 2 * math.pi * k / 6; rr = r0 * math.cos(fi) + r1 * math.sin(fi)
        zb.dodaj(KV, KF, Matrix.Translation(c + a * 2.15 * R + rr * 0.22 * R) @ rama_m(rr, a.cross(rr), a) @ Matrix.Diagonal((0.32 * R, 0.13 * R, 0.13 * R, 1)), lin('#d9f09c'))   # znamię: 6 jasnozielonych łatek


def r_kaktus():   # pkt 9.2: wyjątkowa roślina z nasiona wilka: kaktus kolumnowy z dwoma ramionami, jasne areole z drobnymi kolcami, dwa kwiaty i pąk, iskry
    import random
    czysto(); swiatla(); random.seed(911)
    cial = mat_atr('kaktus', 0.42, sheen=0.15, bump=0.03)
    kolce, kwiaty = Zbior(), Zbior()
    RP = 7.0   # promień pnia
    pien, hp = sciezka_rowno(bezier3((0, 0, 0), (0.6, 0, 16), (-1.0, 0, 31), (0.2, 0, 46)), 0.55)   # pień lekko wygięty (żywa roślina, nie walec)
    lewe, hl = sciezka_rowno(bezier3((-2, 0.4, 16.5), (-11.5, 0.4, 15.5), (-14.8, -1.6, 20.0), (-14.8, -2.2, 33.5)), 0.45)   # lewe ramię: wychodzi poziomo, łokciem w górę, lekko do widza
    prawe, hr = sciezka_rowno(bezier3((2, -0.4, 26.0), (10.0, -0.4, 25.2), (12.8, 1.2, 29.0), (12.8, 1.8, 38.5)), 0.45)   # prawe: wyżej, krótsze, lekko w głąb
    RA = [(lewe, 4.9, 4.6, 8), (prawe, 4.2, 3.9, 8)]
    d_pien = ped_kaktusa('pien', pien, RP * 1.04, RP * 0.94, 9, cial, dno=True)
    d_ram = [ped_kaktusa('ramie%d' % i, P, r0, r1, z, cial, gl=0.18, faza=math.pi / 2 + 0.3 * i) for i, (P, r0, r1, z) in enumerate(RA)]
    AV, AF = kulka_vf(8, 5)

    def w_ramieniu(p):   # areola pnia schowana w ramieniu (kolce nie mogą przebijać ramienia)
        return any(min((p - q).length for q in P[::3]) < r0 + 0.6 for (P, r0, r1, z) in RA)

    def w_pniu(p):
        return math.hypot(p.x, p.y) < RP * 1.02 and p.z < 47

    def areola(p, n, t, dl=1.0):
        s = n.cross(t).normalized(); t = s.cross(n).normalized()
        kolce.dodaj(AV, AF, Matrix.Translation(p) @ rama_m(t, s, n) @ Matrix.Diagonal((0.46, 0.46, 0.3, 1)), lin('#f4ecd6', random.uniform(-0.07, 0.03)))
        for k in range(5):
            if k == 0: d = n * 0.9 + t * 0.4   # środkowy kolec: na zewnątrz i lekko w górę
            else: fi = math.radians(45 + 90 * (k - 1) + random.uniform(-15, 15)); d = n * 0.45 + (t * math.cos(fi) + s * math.sin(fi)) * 0.85
            KV, KF, KC = kolec_kaktusa(0.1, dl * (1.5 if k == 0 else random.uniform(0.85, 1.15)))
            kolce.dodaj(KV, KF, Matrix.Translation(p + n * 0.1) @ baza_od(d), KC)

    def areole_pedu(d, krok, od, pomin):
        P, T, N, z = d['P'], d['T'], d['N'], d['zebra']; h = (P[1] - P[0]).length; L = len(P)
        for q in range(z):
            th = d['faza'] + 2 * math.pi * q / z; s = od + (krok * 0.5 if q % 2 else 0.0)
            while s < h * (L - 1) - 0.3:
                i = min(L - 1, round(s / h)); t_ = i / (L - 1); r = (d['R0'] + (d['R1'] - d['R0']) * t_) * (1 + 0.035 * math.sin(math.pi * min(1.0, t_ * 1.4)))
                b_ = T[i].cross(N[i]); n = N[i] * math.cos(th) + b_ * math.sin(th); p = P[i] + n * r
                if not pomin(p): areola(p, n, T[i])
                s += krok
            pe, te, ne = P[-1], T[-1], N[-1]; be = te.cross(ne); nc = ne * math.cos(th) + be * math.sin(th)
            for fi_d in ((24, 46, 66) if q % 2 == 0 else (35, 57)):   # areole na zaokrąglonym wierzchołku, coraz gęściej ku środkowi
                fi = math.radians(fi_d); p = pe + te * d['R1'] * d['wys_cap'] * math.sin(fi) + nc * d['R1'] * math.cos(fi)
                areola(p, (nc * math.cos(fi) + te * math.sin(fi)).normalized(), (te * math.cos(fi) - nc * math.sin(fi)).normalized(), 0.8)

    areole_pedu(d_pien, 2.5, 1.2, w_ramieniu)
    for d, (P, r0, r1, z) in zip(d_ram, RA): areole_pedu(d, 2.3, RP + 1.2, w_pniu)
    kolce.obiekt('areole', mat_atr('areole', 0.7, sheen=0.3))
    gora = lambda d: d['P'][-1] + d['T'][-1] * d['R1'] * d['wys_cap']
    kwiat_kaktusa(kwiaty, gora(d_pien) + Vector((0, -0.6, -0.6)), d_pien['T'][-1] + Vector((0.1, -0.75, 0)), 1.32)   # kwiaty duże i zwrócone do widza: czytelne z daleka
    kwiat_kaktusa(kwiaty, gora(d_ram[0]) + Vector((0, -0.5, -0.5)), d_ram[0]['T'][-1] + Vector((-0.3, -0.7, 0)), 1.12)
    kwiat_kaktusa(kwiaty, gora(d_ram[1]) + Vector((0, -0.3, -0.4)), d_ram[1]['T'][-1] + Vector((0.25, -0.45, 0)), 1.1, pak=True)
    mk = mat_atr('kwiaty', 0.45, sheen=0.5); nt = mk.node_tree; bk = nt.nodes['Principled BSDF']   # lekka poświata w kolorze płatków (magiczna roślina, jak kapelusz muchomora)
    nt.links.new(nt.nodes['Color Attribute'].outputs['Color'], bk.inputs['Emission Color']); bk.inputs['Emission Strength'].default_value = 0.12
    kwiaty.obiekt('kwiaty', mk)
    isk = emisja(mat('iskra', '#fffbe6', 0.4), '#fff4c2', 4.0)
    for (x, z, s) in [(-22, 44, 0.9), (19, 50, 0.8), (-9, 62, 0.7), (21, 27, 0.75), (-22, 22, 0.6), (8, 60, 0.6)]: kula((x, -12, z), (s, s, s), isk, 10)
    kamera((-1, 0, 30), 50, 70, 2); render('r_kaktus', (0, 0, 0), 2)


SKORKA_K, SKORKA_COAT, SKORKA_SPEC = (float(os.environ.get(k, v)) for k, v in (('SKORKA_K', 0.45), ('SKORKA_COAT', 0.55), ('SKORKA_SPEC', 0.05)))   # strojenie: zmienne środowiska; 18.11 r2: sam kolor ×0,55 dawał L* 32 → 30 (jasność skórki to głównie szeroki odblask Specular przy szorstkości 0,6), więc kolor ×0,45 i Specular 0,5 → 0,05; Coat (połysk brodawek) bez zmian; skórka L* p50 ok. 21 / 19 (trufla / trufla_2); 18.11 (krytyk oprawy r2, T2): mnożnik koloru bazowego skórki trufli (wzór 2026-11-14-wzor-trufla-pory.jpg: trufla prawie czarna, ciemniejsza od gleby o ok. 25 L*)
ciemniej = lambda c, k: tuple(x * k for x in c[:3]) + (1.0,)


GLEBA_KOL, GLEBA_K = '#84522a', 0.22   # ziemia pod truflą: rgb(105,80,60) z celu krytyka; GLEBA_K strojone na renderze
PALETA_MECH = ('#206a18', '#3f9a2a', '#7ac84a')   # jak PALETA_MCHU w scena.py


def trufla(plik='trufla', ziarno=1, skala=(6.0, 5.0, 4.3), obrot=25, ciecie=None, gleb=2.6, bryla=0.3, px=12):   # pkt 9.3: magiczna trufla od dzika (4 na ziemi poziomu 1): ciemna bulwa w drobnych brodawkach, jasny odblask, cień kontaktowy; ciecie: kierunek przekroju (jasny miąższ w białe żyłki)
    import random
    czysto(); swiatla(); random.seed(ziarno)
    sk = bpy.data.materials.new('skorka'); sk.use_nodes = True; nt = sk.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 10.0; nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(vo.outputs['Distance'], inv.inputs[1])   # brodawki: wypukłe środki komórek
    sz = nt.nodes.new('ShaderNodeTexNoise'); sz.inputs['Scale'].default_value = 2.5; nt.links.new(tc.outputs['Object'], sz.inputs['Vector'])
    s3 = nt.nodes.new('ShaderNodeMath'); s3.operation = 'MULTIPLY'; s3.inputs[1].default_value = 0.2; nt.links.new(sz.outputs['Fac'], s3.inputs[0])
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY_ADD'; mx.inputs[1].default_value = 0.65; nt.links.new(inv.outputs['Value'], mx.inputs[0]); nt.links.new(s3.outputs['Value'], mx.inputs[2])   # brodawki + duże plamy jaśniej/ciemniej
    rp = nt.nodes.new('ShaderNodeValToRGB'); e0, e1 = rp.color_ramp.elements; e0.position, e1.position = 0.3, 0.85; e0.color = ciemniej(srgb('#1a120b'), SKORKA_K); e1.color = ciemniej(srgb('#5e3e27'), SKORKA_K)   # prawie czarny brąz w bruzdach, jaśniejszy na brodawkach; 18.11 (krytyk r2 T2): ×0,55 (liniowo), skórka L* 32–33 → ok. 20 jak we wzorze, połysk i przekrój bez zmian
    nt.links.new(mx.outputs['Value'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], b.inputs['Base Color'])
    bn = nt.nodes.new('ShaderNodeBump'); bn.inputs['Strength'].default_value = 0.35; bn.inputs['Distance'].default_value = 0.03; nt.links.new(inv.outputs['Value'], bn.inputs['Height']); nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.6; b.inputs['Specular IOR Level'].default_value = SKORKA_SPEC; b.inputs['Coat Weight'].default_value = SKORKA_COAT; b.inputs['Coat Roughness'].default_value = 0.24; b.inputs['Coat Tint'].default_value = srgb('#ffe2c4')   # wilgotny połysk: jasny, ciepły odblask (bez metalicznej szarości)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=6, radius=1, location=(0, 0, skala[2] * 0.8))
    o = bpy.context.object; o.name = 'trufla'; o.scale = skala; o.rotation_euler = (0, 0, math.radians(obrot)); daj(o, sk)
    for p in o.data.polygons: p.use_smooth = True
    pu = bpy.data.objects.new('ziarno', None); bpy.context.scene.collection.objects.link(pu); pu.location = (random.uniform(-50, 50), random.uniform(-50, 50), random.uniform(-50, 50))
    tx = bpy.data.textures.new('bryla', 'CLOUDS'); tx.noise_scale = 0.8
    d = o.modifiers.new('bryla', 'DISPLACE'); d.texture = tx; d.strength = bryla; d.mid_level = 0.5; d.texture_coords = 'OBJECT'; d.texture_coords_object = pu   # nieregularna bulwa
    tv = bpy.data.textures.new('brodawki', 'VORONOI'); tv.noise_scale = 0.09
    d2 = o.modifiers.new('brodawki', 'DISPLACE'); d2.texture = tv; d2.strength = -0.012; d2.mid_level = 0.5   # drobne brodawki także w sylwetce
    if ciecie:
        mm = bpy.data.materials.new('miazsz'); mm.use_nodes = True; nt = mm.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.6
        tc = nt.nodes.new('ShaderNodeTexCoord'); zyl = None
        for (sc, gr) in ((1.7, 0.014), (3.4, 0.009)):   # żyłki: dwie sieci cienkich, krętych linii (izolinie szumu), grubsze i cieńsze
            ns = nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = sc; ns.inputs['Detail'].default_value = 2.5; ns.inputs['Distortion'].default_value = 0.4; nt.links.new(tc.outputs['Object'], ns.inputs['Vector'])
            od = nt.nodes.new('ShaderNodeMath'); od.operation = 'SUBTRACT'; od.inputs[1].default_value = 0.5; nt.links.new(ns.outputs['Fac'], od.inputs[0])
            ab = nt.nodes.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; nt.links.new(od.outputs['Value'], ab.inputs[0])
            mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = gr; mr.inputs['From Max'].default_value = gr * 0.35; nt.links.new(ab.outputs['Value'], mr.inputs['Value'])
            if zyl is None: zyl = mr
            else: mxx = nt.nodes.new('ShaderNodeMath'); mxx.operation = 'MAXIMUM'; nt.links.new(zyl.outputs[0], mxx.inputs[0]); nt.links.new(mr.outputs['Result'], mxx.inputs[1]); zyl = mxx
        rp = nt.nodes.new('ShaderNodeValToRGB'); el = rp.color_ramp.elements; el[0].position, el[1].position = 0.0, 1.0; el[0].color = srgb('#a27a58'); el[1].color = srgb('#efe4cf')   # miąższ orzechowy (jaśniejszy od skórki), cienkie białe żyłki
        ns = nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 14.0; nt.links.new(tc.outputs['Object'], ns.inputs['Vector'])   # drobna, ziarnista faktura miąższu
        bn = nt.nodes.new('ShaderNodeBump'); bn.inputs['Strength'].default_value = 0.25; bn.inputs['Distance'].default_value = 0.02; nt.links.new(ns.outputs['Fac'], bn.inputs['Height']); nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
        dl = nt.nodes.new('ShaderNodeVectorMath'); dl.operation = 'LENGTH'; nt.links.new(tc.outputs['Object'], dl.inputs[0])   # ciemniejsza obwódka pod skórką (odległość od środka bulwy)
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.55; mr.inputs['From Max'].default_value = 1.0; mr.inputs['To Max'].default_value = 0.55; nt.links.new(dl.outputs['Value'], mr.inputs['Value'])
        cie = nt.nodes.new('ShaderNodeMixRGB'); cie.inputs['Color2'].default_value = srgb('#3a271b'); nt.links.new(mr.outputs['Result'], cie.inputs['Fac']); nt.links.new(rp.outputs['Color'], cie.inputs['Color1'])
        pl = nt.nodes.new('ShaderNodeMixRGB'); pl.blend_type = 'MULTIPLY'; pl.inputs['Fac'].default_value = 0.35; nt.links.new(cie.outputs['Color'], pl.inputs['Color1']); nt.links.new(ns.outputs['Color'], pl.inputs['Color2'])
        nt.links.new(zyl.outputs[0], rp.inputs['Fac']); nt.links.new(pl.outputs['Color'], b.inputs['Base Color'])
        bpy.ops.mesh.primitive_cube_add(size=1); c = bpy.context.object; c.scale = (40, 40, 40); n = Vector(ciecie).normalized()
        c.rotation_euler = baza_od(n).to_euler(); c.location = Vector((0, 0, skala[2] * 0.8)) + n * (gleb + 20); daj(c, mm); c.hide_render = True
        bo = o.modifiers.new('ciecie', 'BOOLEAN'); bo.object = c; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'; bo.material_mode = 'TRANSFER'
    bpy.ops.mesh.primitive_circle_add(vertices=96, radius=1, fill_type='NGON', location=(2.2, 1.0, 0)); cp = bpy.context.object; cp.scale = (11.5, 7.5, 1); cp.is_shadow_catcher = True; cp.name = 'cien'   # cień kontaktowy na elipsie wokół trufli (płaszczyzna 40×40 dawała słabą alfę od nieba w całym kadrze i eksport nie przycinał)
    for sw in ('krawedz', 'dol'): bpy.data.lights[sw].use_shadow = False   # cień na ziemi tylko od słońca i nieba (cień krawędzi szedł daleko w przód)
    sc = bpy.context.scene; sc.cycles.use_denoising = False; sc.cycles.samples = 64 if A.szybko else 512   # odszumianie zostawiało linie alfy 5–7 na krawędziach kadru (eksport nie przycinał); mały kadr, więc więcej próbek
    kamera((2.5, 0, 4), 26, 15, px); render(plik, (0, 0, 0), px)   # kadr z zapasem na cień w prawo (słońce z lewej)


def trufla_gleba(plik='trufla_gleba', px=4):   # 18.11 (krytyk oprawy r2, T1): rozkopana ziemia pod truflą jak we wzorze (zamiast płaskiej elipsy 30×9): nieregularny kopczyk
    # z teksturą forrest_ground_01 (Poly Haven CC0, katalog z TEKSTURY), 4 grudki, 2 kępki mchu; środek ziemi ok. rgb(105,80,60) (L* 34–37, a* +5…+9, b* +13…+18), pełne krycie, miękki brzeg ok. 2–3 j.
    import random, bmesh
    import numpy as np
    czysto(); swiatla(); random.seed(5)
    tek = os.environ.get('TEKSTURY', '')
    def obraz(n, nie_kolor=False):
        im = bpy.data.images.load(os.path.join(tek, n), check_existing=True)
        if nie_kolor: im.colorspace_settings.name = 'Non-Color'
        return im
    def ziemia_mat(nazwa, kolor, k_zdj=0.0):
        m = bpy.data.materials.new(nazwa); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / 30, 1 / 30, 1 / 30); nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])   # 1 kafel zdjęcia = 30 j.
        td = nt.nodes.new('ShaderNodeTexImage'); td.image = obraz('forrest_ground_01_diff_1k.jpg'); td.projection = 'BOX'; td.projection_blend = 0.3; nt.links.new(mp.outputs['Vector'], td.inputs['Vector'])
        tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = obraz('forrest_ground_01_nor_gl_1k.jpg', True); tn.projection = 'BOX'; tn.projection_blend = 0.3; nt.links.new(mp.outputs['Vector'], tn.inputs['Vector'])
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(td.outputs['Color'], bw.inputs['Color'])
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.02; mr.inputs['From Max'].default_value = 0.30; mr.inputs['To Min'].default_value = 0.3; mr.inputs['To Max'].default_value = 2.0; nt.links.new(bw.outputs['Val'], mr.inputs['Value'])   # rysunek grudek i patyczków ze zdjęcia (jasność)
        mu = nt.nodes.new('ShaderNodeVectorMath'); mu.operation = 'SCALE'; mu.inputs[0].default_value = kolor[:3]; nt.links.new(mr.outputs['Result'], mu.inputs['Scale'])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[0].default_value = k_zdj; nt.links.new(mu.outputs['Vector'], mx.inputs[6]); nt.links.new(td.outputs['Color'], mx.inputs[7])   # barwa zdjęcia wyłączona (k_zdj 0: zielonkawa oliwka zdjęcia zbijała a* poniżej +5), rysunek tylko z jasności
        nt.links.new(mx.outputs[2], b.inputs['Base Color'])
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.9; nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
        b.inputs['Roughness'].default_value = 0.92; return m
    zm = ziemia_mat('gleba', ciemniej(srgb(GLEBA_KOL), GLEBA_K))
    zg = ziemia_mat('grudki', ciemniej(srgb(GLEBA_KOL), GLEBA_K * 0.85))
    NR, NT, RX, RY = 24, 120, 30.0, 46.0
    fz = [random.uniform(0, 6.3) for _ in range(4)]
    brzeg = lambda t: 1 + 0.07 * math.sin(3 * t + fz[0]) + 0.05 * math.sin(5 * t + fz[1]) + 0.035 * math.sin(8 * t + fz[2]) + 0.025 * math.sin(13 * t + fz[3])   # nieregularny obrys rozkopanej ziemi
    prof = lambda r: 2.0 * (1 - r ** 2) + 4.6 * math.exp(-((r - 0.58) / 0.22) ** 2)   # płytka niecka w środku (tu leży trufla), wał wyrzuconej ziemi, brzeg na 0
    bm = bmesh.new(); V = [bm.verts.new((0, 0, prof(0)))]
    for i in range(1, NR + 1):
        r = i / NR
        for j in range(NT):
            t = j / NT * 2 * math.pi; R = r * brzeg(t); V.append(bm.verts.new((RX * R * math.cos(t), RY * R * math.sin(t), prof(r) * (0.8 + 0.4 * math.sin(2 * t + 1.3)))))
    idx = lambda i, j: 1 + (i - 1) * NT + j % NT
    for j in range(NT): bm.faces.new((V[0], V[idx(1, j)], V[idx(1, j + 1)]))
    for i in range(1, NR):
        for j in range(NT): bm.faces.new((V[idx(i, j)], V[idx(i + 1, j)], V[idx(i + 1, j + 1)], V[idx(i, j + 1)]))
    me = bpy.data.meshes.new('kopczyk'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('kopczyk', me); bpy.context.scene.collection.objects.link(o); daj(o, zm)
    for p in o.data.polygons: p.use_smooth = True
    tx = bpy.data.textures.new('grudy', 'CLOUDS'); tx.noise_scale = 1.3
    d = o.modifiers.new('grudy', 'DISPLACE'); d.texture = tx; d.strength = 2.0; d.mid_level = 0.5; d.direction = 'Z'   # drobne grudy na powierzchni
    for (x, y, rr) in [(-21, -22, 2.8), (13, -30, 2.3), (27, -6, 2.6), (-4, -36, 2.0)]:   # 4 grudki na wale z przodu i z boku (widać je w sylwetce)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=rr, location=(x, y, 0.9 * rr)); g = bpy.context.object; g.scale = (1.25, 1.0, 0.8); g.rotation_euler = (0, 0, random.uniform(0, 3)); daj(g, zg)
        t2 = bpy.data.textures.new('gr', 'CLOUDS'); t2.noise_scale = 0.9; dd = g.modifiers.new('gr', 'DISPLACE'); dd.texture = t2; dd.strength = 0.5
    mech = mat('mech', PALETA_MECH[0], 0.85, 0, szum=0.9, bump=0.8, kolor2=PALETA_MECH[1])
    for (x, y, sx, sy) in [(-25, -14, 6.0, 5.0), (23, -22, 5.0, 4.2)]:   # 2 kępki mchu na brzegu (wzór: zielone poduszki mchu na ziemi)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1, location=(x, y, 0.6)); k = bpy.context.object; k.scale = (sx, sy, 2.2); daj(k, mech)
        for pp in k.data.polygons: pp.use_smooth = True
        t3 = bpy.data.textures.new('mech', 'VORONOI'); t3.noise_scale = 0.35; dm = k.modifiers.new('mech', 'DISPLACE'); dm.texture = t3; dm.strength = 0.7
    sc = bpy.context.scene; sc.cycles.samples = 32 if A.szybko else 256
    kamera((0, 0, 1.5), 72, 26, px); render(plik, (0, 0, 0), px)
    f = os.path.join(A.out, plik + '.png'); im = bpy.data.images.load(f); w, h = im.size; a = np.array(im.pixels[:]).reshape(h, w, 4)   # miękki brzeg: alfa × gładki krok z rozmytej twardej alfy (ok. 2–3 j. do pełnego krycia)
    tw = (a[..., 3] > 0.5).astype(float); sg = 1.4 * px; xs = np.arange(-int(3 * sg), int(3 * sg) + 1); kk = np.exp(-xs ** 2 / (2 * sg * sg)); kk /= kk.sum()
    bl = np.apply_along_axis(lambda v: np.convolve(v, kk, 'same'), 1, tw); bl = np.apply_along_axis(lambda v: np.convolve(v, kk, 'same'), 0, bl)
    st = np.clip((bl - 0.5) / 0.45, 0, 1); a[..., 3] *= st * st * (3 - 2 * st); im.pixels[:] = a.ravel(); im.filepath_raw = f; im.file_format = 'PNG'; im.save()


def trufle():
    trufla('trufla', 3, (6.0, 5.0, 4.4), 25, ciecie=(0.3, -0.75, 0.8), gleb=2.9)   # przekrój z góry z przodu: czytelna trufla, nie kamień
    trufla('trufla_2', 8, (6.6, 5.0, 4.2), -30, ciecie=(-0.7, -0.7, 0.15), gleb=3.4, bryla=0.42)   # inny kształt, mniejszy przekrój z boku


# ---------- M10 (specyfikacja projektantki 11.11, pkt 10.5 „Bobry”): dwa bobry niosą choinkę z lasu i wskakują do wody; po reklamie jeziorko z trzciną na poziomie 1 ----------
# Bóbr w stylu jeża z G: tułów, głowa, ogon i stopy jako bryły z profilu (przekrój eliptyczny wzdłuż osi X, gładka sylwetka bez szwów), futro z kilkudziesięciu tysięcy
# włosków w jednej siatce (kolor z miejsca: ciemny grzbiet, jaśniejsze boki i brzuch, jasny pyszczek), płaski łuskowaty ogon obrócony do widza (szeroki i czytelny z boku),
# głowa lekko zwrócona do gracza, żeby oba jasne siekacze były widoczne. Render: --only bobr (zw_bobr i zw_bobr_niesie). Jeziorko: --only jeziorko --cel 1000.
def hermit(tab):   # gładka funkcja z tabeli wierszy (x, wartości…): sklejana Hermite'a ze stycznymi Catmulla-Roma (profil bryły bez załamań)
    xs = [r[0] for r in tab]; n = len(tab)
    def f(x):
        x = max(xs[0], min(xs[-1], x)); i = 0
        while i < n - 2 and x > xs[i + 1]: i += 1
        h = xs[i + 1] - xs[i]; t = (x - xs[i]) / h; t2 = t * t; t3 = t2 * t; out = []
        for j in range(1, len(tab[0])):
            m0 = (tab[min(i + 1, n - 1)][j] - tab[max(i - 1, 0)][j]) / (xs[min(i + 1, n - 1)] - xs[max(i - 1, 0)])
            m1 = (tab[min(i + 2, n - 1)][j] - tab[i][j]) / (xs[min(i + 2, n - 1)] - xs[i])
            out.append((2 * t3 - 3 * t2 + 1) * tab[i][j] + (t3 - 2 * t2 + t) * h * m0 + (-2 * t3 + 3 * t2) * tab[i + 1][j] + (t3 - t2) * h * m1)
        return out
    return f


def bryla_x(nazwa, tab, m, n=72, seg=40, c0=3.0, c1=3.0):   # bryła wzdłuż osi X z tabeli wierszy (x, góra, dół, pół szerokości): przekrój eliptyczny, końce zaokrąglone na długości c0 i c1
    import bmesh
    f = hermit(tab); x0, x1 = tab[0][0], tab[-1][0]; V, F = [], []
    def prof(x):   # → środek przekroju w pionie, pół wysokości, pół szerokości
        g, d, w = f(x); k = 1.0
        if c0 > 0 and x < x0 + c0: k = math.sqrt(max(0.0, 1 - ((x0 + c0 - x) / c0) ** 2))
        if c1 > 0 and x > x1 - c1: k = min(k, math.sqrt(max(0.0, 1 - ((x - x1 + c1) / c1) ** 2)))
        return (g + d) / 2, (g - d) / 2 * k, w * k
    xs = [x0 + (x1 - x0) * (1 - math.cos(math.pi * i / n)) / 2 for i in range(1, n)]   # gęściej przy zaokrąglonych końcach
    for x in xs:
        zc, hz, w = prof(x)
        for k in range(seg): a = 2 * math.pi * k / seg; V.append((x, -w * math.sin(a), zc + hz * math.cos(a)))
    for i in range(len(xs) - 1):
        for k in range(seg): a = i * seg + k; b = i * seg + (k + 1) % seg; F.append((a, b, b + seg, a + seg))
    V.append((x0, 0, prof(x0)[0])); p0 = len(V) - 1; V.append((x1, 0, prof(x1)[0])); p1 = len(V) - 1; o_ = (len(xs) - 1) * seg
    for k in range(seg): F.append((p0, (k + 1) % seg, k)); F.append((o_ + k, o_ + (k + 1) % seg, p1))
    me = bpy.data.meshes.new(nazwa); me.from_pydata(V, [], F); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(nazwa, me); bpy.context.scene.collection.objects.link(o); daj(o, m); return o, prof


def w_bryle(p, prof, x0, x1, marg=0.0):   # czy punkt leży wewnątrz bryły z profilu (marg: o ile głębiej niż powierzchnia, część promienia)
    if not x0 < p.x < x1: return False
    zc, hz, w = prof(p.x)
    return hz > 0.05 and w > 0.05 and (p.y / w) ** 2 + ((p.z - zc) / hz) ** 2 < (1 - marg) ** 2


def w_elipsie(p, c, r, marg=0.0):
    return ((p.x - c[0]) / r[0]) ** 2 + ((p.y - c[1]) / r[1]) ** 2 + ((p.z - c[2]) / r[2]) ** 2 < (1 - marg) ** 2


def pole(o):
    return sum(p.area for p in o.data.polygons)


def punkty_na(o, n, warunek=None):   # n losowych punktów na powierzchni siatki (według pola ścian) z wygładzoną normalną, we współrzędnych świata; warunek na punkt i normalną
    import random
    me = o.data; mw = o.matrix_world; nm = mw.to_3x3().inverted().transposed(); P = list(me.polygons); W = [p.area for p in P]; out = []; proby = 0
    while len(out) < n and proby < 40:
        proby += 1
        for p in random.choices(P, weights=W, k=n - len(out)):
            vs = [me.vertices[i] for i in p.vertices]
            if len(vs) == 4: s, t = random.random(), random.random(); wg = [(1 - s) * (1 - t), s * (1 - t), s * t, (1 - s) * t]
            else: r1, r2 = math.sqrt(random.random()), random.random(); wg = [1 - r1, r1 * (1 - r2), r1 * r2]
            co = Vector(); no = Vector()
            for v, wi in zip(vs, wg): co += v.co * wi; no += v.normal * wi
            pw = mw @ co; nw = (nm @ no).normalized()
            if warunek is None or warunek(pw, nw): out.append((pw, nw))
    return out


def wzdluz(kier, podn=0.2, rozrzut=0.1):   # kierunek włosa: wzdłuż skóry w stronę kier, lekko odstaje od skóry o podn
    import random
    kier = Vector(kier).normalized()
    def k(p, n):
        t = kier - n * n.dot(kier)
        if t.length < 1e-3: t = Vector((-1, 0, 0)) - n * n.x
        return (t.normalized() + n * podn + Vector((random.uniform(-rozrzut, rozrzut), random.uniform(-rozrzut, rozrzut), random.uniform(-rozrzut, rozrzut)))).normalized()
    return k


def futro_pkt(zb, pkt, kier, dl, kolf, gr=0.075):   # włoski w podanych punktach: kolf daje kolor nasady i końca (liniowe RGBA)
    import random
    WV, WF = wlos()
    for p, nrm in pkt:
        a, b = kolf(p, nrm); zb.dodaj(WV, WF, Matrix.Translation(p) @ baza_od(kier(p, nrm)) @ Matrix.Diagonal((gr, gr, random.uniform(*dl), 1)), [a] * 4 + [b] * 4)


def odcien(c, j):   # kolor liniowy jaśniej lub ciemniej o j
    return (c[0] * (1 + j), c[1] * (1 + j), c[2] * (1 + j), 1.0)


BOBR = {'grzbiet': ('#4a1a02', '#974c0d'), 'bok': ('#7a2e06', '#b96211'), 'brzuch': ('#6a2c0a', '#a86525'), 'pysk': ('#7a3e18', '#e8a858'), 'nos': ('#2a170c', '#5a3920')}   # 23.11 (wzór 2026-11-14 bobry z choinką): ciepła rudo-kasztanowa sierść, jaśniejszy pyszczek (dawniej szarobrązowa); bramka B1 (23.11 wieczór): jasne końce sierści ×0,84 (tułów L* 49 przy wzorze 35)


def kol_bobra(g, pysk=0.0, ciemny=0.0, p=None):   # g: −1 brzuch, 0 bok, 1 grzbiet; pysk: domieszka jasnego pyszczka; ciemny: domieszka ciemnej sierści przy nosie; p: miejsce (plamy) → nasada i koniec włoska
    import random
    from mathutils import noise
    g = max(-1.0, min(1.0, g * 1.25))
    if g > 0: a = miesz_kol(lin(BOBR['bok'][0]), lin(BOBR['grzbiet'][0]), g); b = miesz_kol(lin(BOBR['bok'][1]), lin(BOBR['grzbiet'][1]), g ** 0.8)
    else: a = miesz_kol(lin(BOBR['bok'][0]), lin(BOBR['brzuch'][0]), (-g) ** 1.3); b = miesz_kol(lin(BOBR['bok'][1]), lin(BOBR['brzuch'][1]), (-g) ** 1.3)
    if pysk: a = miesz_kol(a, lin(BOBR['pysk'][0]), pysk); b = miesz_kol(b, lin(BOBR['pysk'][1]), pysk)
    if ciemny: a = miesz_kol(a, lin(BOBR['nos'][0]), ciemny); b = miesz_kol(b, lin(BOBR['nos'][1]), ciemny)
    j = random.uniform(-0.14, 0.12) + (0.2 * noise.noise(Vector(p) * 0.32) if p is not None else 0.0); jb = j + (0.22 if random.random() < 0.12 else 0.0)   # plamy jaśniejszej i ciemniejszej sierści (pasma mokrego futra); co ósmy włos z jaśniejszym końcem: połysk
    return odcien(a, j), odcien(b, jb)


def pusty(nazwa, loc=(0, 0, 0)):
    e = bpy.data.objects.new(nazwa, None); bpy.context.scene.collection.objects.link(e); e.location = loc; return e


def grupa(przed, r):   # nowe obiekty od chwili przed przypina do rodzica r
    for ob in set(bpy.data.objects) - przed:
        if ob is not r and ob.parent is None: rodzic(ob, r)


def mat_luski(nazwa, k0, k1, skala=1.1):   # skórzasta łuska ogona bobra: komórki Voronoi (jaśniejsze płytki, ciemne bruzdy) z wypukłością, lekki połysk
    m = bpy.data.materials.new(nazwa); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = skala; nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.0; mr.inputs['From Max'].default_value = 0.16; nt.links.new(vo.outputs['Distance'], mr.inputs['Value'])
    ns = nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 0.6; nt.links.new(tc.outputs['Object'], ns.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY_ADD'; mx.inputs[1].default_value = 0.8; nt.links.new(mr.outputs['Result'], mx.inputs[0]); nt.links.new(ns.outputs['Fac'], mx.inputs[2])
    mx2 = nt.nodes.new('ShaderNodeMath'); mx2.operation = 'MULTIPLY'; mx2.inputs[1].default_value = 0.8; nt.links.new(mx.outputs['Value'], mx2.inputs[0])
    rp = nt.nodes.new('ShaderNodeValToRGB'); e0, e1 = rp.color_ramp.elements; e0.position, e1.position = 0.25, 0.95; e0.color = srgb(k0); e1.color = srgb(k1); nt.links.new(mx2.outputs['Value'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], b.inputs['Base Color'])
    bn = nt.nodes.new('ShaderNodeBump'); bn.inputs['Strength'].default_value = 0.45; bn.inputs['Distance'].default_value = 0.06; nt.links.new(mr.outputs['Result'], bn.inputs['Height']); nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.5; b.inputs['Coat Weight'].default_value = 0.2; b.inputs['Coat Roughness'].default_value = 0.35
    return m


def bobr_lapka(skora, pazur):   # przednia łapka od nadgarstka w (0, 0, 0): dłoń i pięć krótkich palców z pazurkami; spód na z = −0,95
    przed = set(bpy.data.objects); kula((0.45, 0, -0.42), (1.2, 1.0, 0.52), skora, 20)
    for dy in (-0.82, -0.41, 0.0, 0.41, 0.82):
        x = 1.5 - 0.32 * abs(dy); kula((x, dy * 1.05, -0.62), (0.5, 0.25, 0.27), skora, 12); walec('pazur', 0.1, 0.02, 0.5, (x + 0.55, dy * 1.05, -0.74), rot=(0, math.radians(110), 0), m=pazur)
    st = pusty('lapka_staw'); grupa(przed, st); return st


def bobr_stopa(skora, pazur):   # tylna stopa od pięty w (0, 0, 0): duża, płaska, z błoną między pięcioma palcami (palce wachlarzem), pazury; podeszwa na z = −1,05
    przed = set(bpy.data.objects)
    bryla_x('stopa', [(-1.0, 0.9, -1.05, 1.0), (1.2, 0.8, -1.05, 1.35), (3.6, 0.35, -1.05, 1.9), (5.8, -0.1, -1.05, 2.5), (7.0, -0.35, -1.05, 2.7)], skora, n=30, seg=24, c0=1.0, c1=0.9)
    for i, a in enumerate((-32, -16, 0, 16, 32)):
        k = math.radians(a); x0 = 5.4 + 1.6 * math.cos(k); y0 = 1.6 * math.sin(k) * 1.3; dl = 1.5 if abs(a) < 30 else 1.25
        o = kula((x0, y0, -0.68), (dl, 0.42, 0.34), skora, 14); o.rotation_euler = (0, 0, k * 0.8)
        walec('pazur', 0.13, 0.02, 0.7, (x0 + (dl + 0.2) * math.cos(k * 0.8), y0 + (dl + 0.2) * math.sin(k * 0.8), -0.82), rot=(0, math.radians(100), k * 0.8), m=pazur)
    st = pusty('stopa_staw'); grupa(przed, st); return st


BOB_AMP, BOB_BUJ, BOB_SHEEN = 3.4, 0.25, 0.12   # 23.11: krok przednich i tylnych łap równy (stopa w podporze cofa się o BOB_AMP na klatkę, gra przesuwa parę o tyle samo: bez ślizgania); bujanie tułowia (gra unosi drzewo o tyle samo); słabszy połysk sierści (sheen bielił rudą barwę wzoru)


def bobr(plik='zw_bobr', niesie=False, px=6, klatek=1):   # pkt 10.5:bóbr z boku, pyskiem w prawo, idzie na czterech łapach; niesie: grzbiet pochylony do przodu, nogi ugięte, głowa niżej (ciężar choinki na plecach)
    import random
    czysto(); swiatla_g(); slonce('bobr_dol', (105, 0, 20), '#ffe2c0', 0.5, 30); random.seed(2010)
    bpy.context.scene.world.node_tree.nodes['Background'].inputs[0].default_value = srgb('#e2d6c6')   # ciepłe niebo sceny zwierzęcia, jak u jeża
    s0 = bpy.context.scene; s0.cycles.samples = max(A.samples, 96); G = 0.25 if A.szybko else 1.0
    skora = mat('bobr_skora', '#2e190b', 0.9, 0, szum=1.5, kolor2='#3d2210')   # ciemna skóra pod futrem (przerwy między włoskami nie jaśnieją)
    P0 = Vector((-4.0, 0, 7.0)); tulow = pusty('tulow', P0); glowa = pusty('glowa', (11.0, 0, 11.6))   # osie obrotu: tułów (przy niesieniu) i kark
    przed = set(bpy.data.objects)
    TB = [(-19.5, 12.0, 8.0, 0.0), (-17.5, 15.8, 4.2, 7.6), (-13, 19.2, 2.9, 10.1), (-7.5, 20.8, 2.6, 10.8), (-2, 20.6, 2.9, 10.4), (3, 19.2, 3.4, 9.3), (7.5, 17.4, 4.0, 8.0), (10.5, 16.6, 4.7, 7.2), (14.5, 15.8, 5.6, 6.3), (16.5, 15.0, 6.2, 5.6)]   # brzuch nisko nad ziemią (krótkie łapy bobra)
    X0, X1 = TB[0][0], TB[-1][0]; cialo, pc = bryla_x('cialo', TB, skora, c0=3.6, c1=2.5)
    UDA = [((-8.8, -6.6, 7.6), (7.0, 3.6, 6.2)), ((-8.8, 6.6, 7.6), (7.0, 3.6, 6.2))]   # uda tylnych nóg: wypukłość zadu z boku
    for c, r in UDA: kula(c, r, skora, 32)
    def g_ciala(p):
        zc, hz, w = pc(p.x); return max(-1.0, min(1.0, (p.z - zc) / max(hz, 0.5)))
    ft = Zbior(); tyl = wzdluz((-1, 0, -0.32), 0.12, 0.07)   # gładka, przylegająca sierść (nie jeżowa)
    pk = punkty_na(cialo, int(pole(cialo) * 18 * G), lambda p, n: not any(w_elipsie(p, c, r, 0.04) for c, r in UDA))
    futro_pkt(ft, [q for q in pk if q[0].x < 9.5], tyl, (0.75, 1.25), lambda p, n: kol_bobra(g_ciala(p), p=p), 0.075)
    futro_pkt(ft, [q for q in pk if q[0].x >= 9.5], wzdluz((-1, 0, -0.32), 0.3, 0.08), (1.0, 1.6), lambda p, n: kol_bobra(g_ciala(p), p=p), 0.075)   # szyja: dłuższy, odstający włos zachodzi na policzki
    for c, r in UDA:
        pk = []
        while len(pk) < int(1900 * G):
            p, n = na_elipsoidzie(c, r)
            if not w_bryle(p, pc, X0, X1, 0.04): pk.append((p, n))
        futro_pkt(ft, pk, wzdluz((-0.8, 0, -0.6), 0.12, 0.07), (0.7, 1.15), lambda p, n: kol_bobra(max(-1.0, min(0.6, g_ciala(p))) - 0.15, p=p), 0.075)
    ft.obiekt('futro', mat_atr('futro', 0.62, sheen=BOB_SHEEN))
    grupa(przed, tulow)
    przed = set(bpy.data.objects)   # głowa osobno: zwrócona lekko do gracza (widać oba siekacze), przy niesieniu niżej
    TG = [(8.0, 14.0, 8.0, 3.4), (10.5, 16.2, 6.2, 5.6), (13.2, 17.6, 5.0, 6.6), (16.0, 17.3, 4.9, 6.3), (18.8, 15.5, 5.2, 5.2), (21.5, 13.6, 5.5, 4.3), (23.7, 12.5, 5.9, 3.8), (25.6, 11.7, 6.8, 3.2)]   # duża, pyzata głowa (przyjazne proporcje jak u jeża)
    H0, H1 = TG[0][0], TG[-1][0]; leb, pg = bryla_x('leb', TG, skora, c0=2.8, c1=2.0)
    BR = ((22.2, 0, 5.45), (2.3, 2.6, 1.4)); kula(*BR, skora, 24)   # podbródek za siekaczami
    def kol_glowy(p):
        zc, hz, w = pg(p.x); g = max(-1.0, min(1.0, (p.z - zc) / max(hz, 0.5))); ps = max(0.0, min(1.0, (p.x - 18.8) / 4.2)) * (0.55 + 0.45 * max(0.0, 1 - abs(g)))
        pl = max(0.0, min(1.0, -g * 1.4)) * 0.35   # jaśniejsze, pyzate policzki pod okiem
        return kol_bobra(g * 0.8, min(1.0, ps + pl), max(0.0, min(1.0, (p.x - 24.4) / 1.4)) * max(0.0, min(1.0, (p.z - 10.0) / 1.5)) * 0.7, p)
    fg = Zbior()
    pk = punkty_na(leb, int(pole(leb) * 24 * G), lambda p, n: not w_elipsie(p, BR[0], BR[1], 0.05) and not w_bryle(p, pc, X0, X1, 0.06))
    kark = [q for q in pk if q[0].x < 13.6]; pk = [q for q in pk if q[0].x >= 13.6]
    futro_pkt(fg, pk, wzdluz((-1, 0, -0.15), 0.18, 0.08), (0.45, 0.85), lambda p, n: kol_glowy(p), 0.062)
    futro_pkt(fg, kark, wzdluz((-1, 0, -0.25), 0.14, 0.08), (0.8, 1.3), lambda p, n: kol_glowy(p), 0.07)   # dłuższy włos na karku przykrywa styk głowy z tułowiem
    pk = []
    while len(pk) < int(500 * G):
        p, n = na_elipsoidzie(*BR)
        if not w_bryle(p, pg, H0, H1, 0.05): pk.append((p, n))
    futro_pkt(fg, pk, wzdluz((-0.6, 0, -0.8), 0.25, 0.1), (0.35, 0.6), lambda p, n: kol_bobra(-0.8, 0.8), 0.06)
    fg.obiekt('futro_g', mat_atr('futro_g', 0.62, sheen=BOB_SHEEN))
    def na_glowie(x, z, ys=-1, wgl=0.0):   # punkt na powierzchni głowy (strona ys) o danym x, z
        zc, hz, w = pg(x); q = max(0.0, 1 - ((z - zc) / hz) ** 2); return Vector((x, ys * (w * math.sqrt(q) - wgl), z))
    nos = mat('nos_b', '#1e110a', 0.28); nos.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 0.35
    o = kula((25.0, 0, 11.45), (1.5, 1.95, 1.15), nos, 24); o.rotation_euler = (0, math.radians(-14), 0)   # duży ciemny nos na czubku pyska
    for dy in (-0.75, 0.75): o = kula((26.35, dy, 11.3), (0.38, 0.33, 0.22), mat('nozdrze_b', '#060302', 0.6), 10); o.rotation_euler = (0, 0, math.radians(dy * 40))
    kula((23.7, 0, 6.15), (0.9, 1.45, 0.6), mat('pyszczek_w', '#2a130c', 0.7), 16)   # ciemne wnętrze za siekaczami: widać je tylko w szparze
    zab = mat('siekacz', '#f2d6a0', 0.3); zab.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 0.4
    FI = math.radians(-28)   # para siekaczy obrócona do widza mocniej niż głowa: oba widać z boku, z ciemną szparą między nimi
    for dy in (-0.8, 0.8):   # dwa jasne, szerokie siekacze spod wargi, lekko do przodu
        bpy.ops.mesh.primitive_cube_add(size=1, location=(24.45 - dy * math.sin(FI), dy * math.cos(FI), 5.4)); o = bpy.context.object; o.scale = (0.72, 1.25, 2.9); o.rotation_euler = (0, math.radians(-9), FI); daj(o, zab)
        b_ = o.modifiers.new('fz', 'BEVEL'); b_.width = 0.24; b_.segments = 3
        for pp in o.data.polygons: pp.use_smooth = True
    oko = mat('oko_b', '#120906', 0.3); oko.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0.05
    E = na_glowie(18.6, 14.2, -1, -0.15); kula(tuple(E), (1.12, 0.6, 1.06), oko, 24); kula(tuple(E + Vector((0.05, -0.33, 0.02))), (0.66, 0.33, 0.62), mat('zrenica_b', '#020101', 0.2), 16)
    kula(tuple(E + Vector((0, 0.12, 0))), (1.34, 0.5, 1.26), mat('powieka_b', '#24140a', 0.7), 20)   # ciemna obwódka oka
    kula(tuple(E + Vector((-0.26, -0.58, 0.36))), (0.24, 0.1, 0.24), emisja(mat('blask_b', '#ffffff', 0.2), '#ffffff', 3.0), 8)   # błysk
    for ys in (-1, 1):   # małe okrągłe uszy z tyłu głowy
        U = na_glowie(11.9, 16.0, ys, 0.3); o = kula(tuple(U), (1.55, 0.8, 1.4), mat('ucho_b', '#3e2312', 0.8), 20); o.rotation_euler = (math.radians(ys * 20), 0, math.radians(-ys * 25))
        o = kula(tuple(U + Vector((0.2, ys * 0.45, -0.1))), (0.88, 0.3, 0.8), mat('ucho_bw', '#22120a', 0.9), 14); o.rotation_euler = (math.radians(ys * 20), 0, math.radians(-ys * 25))
    grupa(przed, glowa); rodzic(glowa, tulow)
    przed = set(bpy.data.objects)   # ogon: płaska, łuskowata wiosło, nasada w futrze
    L = 17.0; TO = [(-L, 0.5, -0.5, 1.6), (-15.5, 0.62, -0.62, 3.9), (-12, 0.72, -0.72, 4.6), (-8, 0.8, -0.8, 4.4), (-4.5, 0.95, -0.95, 3.5), (-2, 1.35, -1.35, 2.5), (0, 1.8, -1.8, 2.1)]
    ogon, po = bryla_x('ogon', TO, mat_luski('ogon_m', '#140a06', '#4e3022', 1.4), n=60, seg=40, c0=2.8, c1=0.0)
    fo = Zbior(); pk = punkty_na(ogon, int(140 * G), lambda p, n: p.x > -2.6 + random.uniform(-0.6, 0.6))
    futro_pkt(fo, pk, wzdluz((-1, 0, 0), 0.15, 0.1), (0.7, 1.1), lambda p, n: kol_bobra(0.2), 0.07); fo.obiekt('futro_o', mat_atr('futro_o', 0.62, sheen=BOB_SHEEN))
    os_o = pusty('ogon_os'); grupa(przed, os_o); os_o.location = (-16.6, 0, 6.0); os_o.rotation_euler = (math.radians(38), math.radians(-11 - 10 * niesie), 0)   # wiosło obrócone do widza: płaska góra ogona czytelna z boku
    rodzic(os_o, tulow)
    if niesie: tulow.rotation_euler = (0, math.radians(4.0), 0); tulow.location.z += 1.4; glowa.rotation_euler = (0, math.radians(7), math.radians(-21))   # ciężar na grzbiecie: tułów niżej i pochylony do przodu, głowa w dół
    else: glowa.rotation_euler = (0, 0, math.radians(-21))
    bpy.context.view_layer.update()
    lapa = mat('lapa_b', '#2a1608', 0.55, 0, sheen=0.15, szum=3.0, kolor2='#3a2010', bump=0.25); pazur = mat('pazur_b', '#5c4a3c', 0.4)
    FK0, FK1 = ['#4a1e08', '#52240c'], ['#8d4518', '#813e14']
    NOGI = [(7.6, -4.6, 5.8, 10.4, 'p'), (7.6, 4.6, 5.8, 5.2, 'p'), (-8.0, -6.8, 4.5, -12.0, 't'), (-8.0, 6.8, 4.5, -8.6, 't')]   # staw (łokieć, kolano) w tułowiu → nadgarstek albo pięta: krok w fazie styku (przekątne pary)
    if klatek > 1:   # krytyk oprawy M8 r1 (luka 4): bóbr niosący idzie (4 klatki): przekątne pary nóg w przeciwfazie jak jez_final, stopa płasko w podporze, przednie łapy w przeniesieniu uniesione wysoko pod pień (dłoń podwinięta)
        Z0, PY, HY = tulow.location.z, tulow.rotation_euler.y, glowa.rotation_euler.y; OR = os_o.rotation_euler.copy(); nogi = []
        for (x, y, z, xs, typ), f in zip(NOGI, (0.0, math.pi, math.pi, 0.0)):   # para A: przednia bliższa + tylna dalsza, para B: przednia dalsza + tylna bliższa
            p_ = typ == 'p'; X0 = (7.8 if p_ else -9.9) + (-1.2 if niesie else 0.0); ZG = 0.95 if p_ else 1.05
            S = tulow.matrix_world @ (Vector((x, y, z)) - P0); l0 = (Vector((X0, y, ZG)) - S).length
            st = jez_odcinek('noga', l0, 2.1 if p_ else 2.6, 1.45 if p_ else 1.8, skora, int((360 if p_ else 420) * G), FK0, FK1, (0.5, 0.85))
            nogi.append((x, y, z, X0, ZG, f, p_, l0, st, bobr_lapka(lapa, pazur) if p_ else bobr_stopa(lapa, pazur)))
        kamera((-4.5, 0, 11), 68, 30, px)
        for k in range(klatek):
            ph = k / klatek * math.tau
            tulow.location.z = Z0 - BOB_BUJ * math.cos(2 * ph); tulow.rotation_euler.y = PY + math.radians(0.8 * math.sin(ph))   # najwyżej w środku podporu, lekkie kołysanie tułowia
            glowa.rotation_euler.y = HY + math.radians(3.5 * math.cos(2 * ph + 0.6)); os_o.rotation_euler = (OR.x, OR.y + math.radians(2.0 * math.sin(ph)), OR.z + math.radians(5.0 * math.sin(ph - 0.8)))   # ruch wtórny głowy i ogona (spóźniony)
            bpy.context.view_layer.update()
            for (x, y, z, X0, ZG, f, p_, l0, st, s) in nogi:
                AMP, UN, KAT = (BOB_AMP, 1.8, 38.0) if p_ else (BOB_AMP, 1.5, 18.0); q = (ph + f) % math.tau
                if q < math.pi: sx = AMP * (1 - 2 * q / math.pi); sz = ZG; kat = 0.0
                else: t = (q - math.pi) / math.pi; sx = -AMP + 2 * AMP * (1 - math.cos(math.pi * t)) / 2; sz = ZG + UN * math.sin(math.pi * t); kat = KAT * math.sin(math.pi * t)
                S = tulow.matrix_world @ (Vector((x, y, z)) - P0); T = Vector((X0 + sx, y, sz)); st.scale = (1, 1, (T - S).length / l0); jez_ustaw(st, S, T)
                s.location = T; s.rotation_euler = (0, math.radians(kat), 0)
            render(plik + '_k%d' % k, (0, 0, 0), px)
        return
    for (x, y, z, xs, typ) in NOGI:
        S = tulow.matrix_world @ (Vector((x, y, z)) - P0); T = Vector((xs + (-1.2 if niesie else 0.0), y, 0.95 if typ == 'p' else 1.05)); dl = (T - S).length
        st = jez_odcinek('noga', dl, 2.1 if typ == 'p' else 2.6, 1.45 if typ == 'p' else 1.8, skora, int((360 if typ == 'p' else 420) * G), FK0, FK1, (0.5, 0.85)); jez_ustaw(st, S, T)
        s = bobr_lapka(lapa, pazur) if typ == 'p' else bobr_stopa(lapa, pazur); s.location = T
    kamera((-4.5, 0, 11), 68, 30, px); render(plik, (0, 0, 0), px)


def bobry():
    bobr('zw_bobr'); bobr('zw_bobr_niesie', True)


def wm(nt, op, a, b=None, c=None):   # węzeł Math: wejścia to gniazda albo liczby
    n = nt.nodes.new('ShaderNodeMath'); n.operation = op
    for i, v in enumerate((a, b, c)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def gladki_prog(nt, v, a, b):   # smoothstep(a, b, v) jako Map Range
    n = nt.nodes.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; n.inputs['From Min'].default_value = a; n.inputs['From Max'].default_value = b; nt.links.new(v, n.inputs['Value']); return n.outputs['Result']


def mat_slojow(nazwa, R, n=5.4, os_='X'):   # przekrój pnia (oś pnia = oś X obiektu, albo Z dla czół polan): rampa #e9c792 (rdzeń) → #b07a45 (obwód), ok. 5 ciemnych słojów (gęstsze ku korze), ciemny rdzeń, ciemny pas łyka i kory na brzegu
    m = bpy.data.materials.new(nazwa); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.8
    tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sx.inputs[0])
    u_, v_ = (sx.outputs['Y'], sx.outputs['Z']) if os_ == 'X' else (sx.outputs['X'], sx.outputs['Y'])
    r = wm(nt, 'DIVIDE', wm(nt, 'SQRT', wm(nt, 'ADD', wm(nt, 'MULTIPLY', u_, u_), wm(nt, 'MULTIPLY', v_, v_))), R)
    ns = nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 0.9; ns.inputs['Detail'].default_value = 3; nt.links.new(tc.outputs['Object'], ns.inputs['Vector'])
    d = wm(nt, 'ADD', r, wm(nt, 'MULTIPLY', wm(nt, 'SUBTRACT', ns.outputs['Fac'], 0.5), 0.07))   # słoje lekko nieregularne
    g = wm(nt, 'MULTIPLY', wm(nt, 'POWER', d, 0.85), n); dist = wm(nt, 'ABSOLUTE', wm(nt, 'SUBTRACT', wm(nt, 'FRACT', g), 0.5))
    pier = wm(nt, 'MULTIPLY', wm(nt, 'MULTIPLY', gladki_prog(nt, dist, 0.36, 0.47), gladki_prog(nt, d, 0.05, 0.1)), wm(nt, 'SUBTRACT', 1.0, gladki_prog(nt, d, 0.84, 0.88)))
    rp = nt.nodes.new('ShaderNodeValToRGB'); E = rp.color_ramp.elements; E[0].position, E[0].color = 0.0, srgb('#8a5a32'); E[1].position, E[1].color = 1.0, srgb('#4a2f1c')
    for poz, kol in [(0.06, '#e9c792'), (0.84, '#b07a45'), (0.89, '#7a4f2e'), (0.93, '#5b3b24')]: E.new(poz).color = srgb(kol)
    nt.links.new(d, rp.inputs['Fac'])
    mx = nt.nodes.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; nt.links.new(pier, mx.inputs['Fac']); nt.links.new(rp.outputs['Color'], mx.inputs[1]); mx.inputs[2].default_value = srgb('#9a7f6a')   # ciemny słój: ok. 0,6 jasności drewna
    nt.links.new(mx.outputs['Color'], b.inputs['Base Color'])
    bn = nt.nodes.new('ShaderNodeBump'); bn.inputs['Strength'].default_value = 0.15; nt.links.new(pier, bn.inputs['Height']); nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
    return m


def scieta_choinka(plik='scieta_choinka', px=5):   # pkt 10.5 (krytyk oprawy M8 r1, luka 4): ścięty świerk, który niosą bobry: leży czubkiem w lewo (pierwszy bóbr ma czubek na plecach), z prawej skośny przekrój pieńka ze słojami (od strony tylnego bobra), korona ze stożków jak młody świerk w lesie
    import random, bmesh
    czysto(); swiatla_g(); slonce('kl_dol', (105, 0, 20), '#ffe2c0', 0.5, 30); random.seed(1105)
    bpy.context.scene.world.node_tree.nodes['Background'].inputs[0].default_value = srgb('#e2d6c6')   # ciepłe niebo jak w scenie bobrów (to samo światło na kłodzie i zwierzętach)
    s0 = bpy.context.scene; s0.cycles.samples = max(A.samples, 96)
    LB, HK, R0, NK = 22.0, 58.0, 10.0, 7   # goły pień od cięcia do korony, długość korony (parametr stos_stozkow), promień dolnego okółka, liczba okółków; ok. 4:1, bo w grze kłoda (wysokość = wysokość bobra) sięga od nosa przedniego bobra do barku tylnego, a między bobrami zostaje przerwa
    RC, RT, BETA = 4.0, 1.0, math.radians(50)   # promień pnia przy cięciu i w koronie, skos cięcia (płaszczyzna obrócona do widza: przekrój widać z boku)
    XK = -(LB + HK * 0.8)   # pień biegnie w głąb korony prawie do czubka
    kora = mat('kora_ch', '#4e3626', 0.85, 0, szum=1.6, kolor2='#6a4a33'); nt = kora.node_tree; b = nt.nodes['Principled BSDF']
    kora_tekstura(nt, b, nt.nodes['Color Ramp'].outputs['Color'], 'bark_willow', 0.42, 0.75)   # kora Poly Haven CC0 (bark_willow) na kolorze świerka
    NU, NA = 36, 40; V, F = [], []
    def promien(u): return (RT + (RC - RT) * u ** 0.7) * (1 + 0.12 * max(0.0, (u - 0.88) / 0.12) ** 2)   # zbieżysty pień, lekkie rozszerzenie przy cięciu (nasada)
    for i in range(NU + 1):
        u = i / NU; r = promien(u)
        for k in range(NA):
            a = math.tau * k / NA; y, z = r * math.cos(a) * (1 + 0.04 * math.sin(3 * a + 1)), r * math.sin(a) * (1 + 0.04 * math.sin(3 * a + 1))
            V.append(((1 - u) * XK + u * (y * math.tan(BETA)), y, z))   # ostatni pierścień leży na płaszczyźnie cięcia x = y·tg β
    for i in range(NU):
        for k in range(NA): a0 = i * NA + k; a1 = i * NA + (k + 1) % NA; F.append((a0, a1, a1 + NA, a0 + NA))
    V.append((XK, 0, 0)); c0 = len(V) - 1; V.append((0, 0, 0)); c1 = len(V) - 1; o_ = NU * NA
    for k in range(NA): F.append((c0, (k + 1) % NA, k))
    nc = len(F)
    for k in range(NA): F.append((o_ + k, o_ + (k + 1) % NA, c1))
    me = bpy.data.meshes.new('pien_ch'); me.from_pydata(V, [], F); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = p.index < nc; p.material_index = 1 if p.index >= nc else 0
    pien = bpy.data.objects.new('pien_ch', me); s0.collection.objects.link(pien); pien.data.materials.append(kora); pien.data.materials.append(mat_slojow('sloje', promien(1.0) * 1.02))
    for (u, a, dl) in [(0.62, 1.9, 2.2), (0.48, -2.3, 1.8), (0.35, 0.6, 1.6), (0.72, -0.9, 1.4)]:   # sęki po obciętych dolnych gałęziach
        r = promien(1 - u); x = -u * LB; d = Vector((-0.45, math.cos(a), math.sin(a))).normalized()
        o = walec('sek', 0.55, 0.38, dl, tuple(Vector((x, 0, 0)) + Vector((0, math.cos(a), math.sin(a))) * r + d * dl * 0.4), m=kora); o.rotation_euler = Vector((0, 0, 1)).rotation_difference(d).to_euler()
    korona_choinki(LB, HK, R0, NK, Matrix.Rotation(math.radians(-90), 4, 'Y'))   # oś drzewa (+Z) → −X: czubek w lewo
    kamera((-44, 0, 0), 104, 30, px); render(plik, (0, 0, 0), px)   # kotwica: środek przekroju (gra kładzie ją nad barkiem tylnego bobra)


def korona_choinki(z0, h, r0, n, M, ziarno=77):   # okółki jak w stos_stozkow (sylwetka młodego świerka z lasu), ale z gałęziami: ząbkowany, opadający brzeg okółka, ciemny spód, jaśniejsze końce, kępki igieł
    import random
    random.seed(ziarno); zb = Zbior(); NA, NU = 72, 9
    CI, CJ, CS = lin('#123d24'), lin('#2e7a40'), lin('#0d2817')   # wnętrze, końce gałęzi, spód okółka
    for k in range(n):
        t = k / max(1, n - 1); R = r0 * (1 - 0.8 * t); hz = h / n * 1.9; zk = z0 + h * t * 0.86; fi = random.uniform(0, math.tau); zab = 9 + (2 if k < 3 else 0)
        V, F, K = [], [], []
        for j in range(NU + 1):
            u = j / NU
            for i in range(NA):
                a = math.tau * i / NA; sc = max(0.0, math.cos(zab * a + fi)) ** 2 * (1 - u) ** 2; r = R * (1 - u) ** 0.95 * (1 + 0.16 * sc)
                V.append((r * math.cos(a), r * math.sin(a), zk + u * hz - 0.22 * hz * (1 - u) ** 3 - 0.05 * hz * sc))   # brzeg opada (końce gałęzi w dół), ząbki to końce gałęzi
        for i in range(NA): V.append((0.3 * R * math.cos(math.tau * i / NA), 0.3 * R * math.sin(math.tau * i / NA), zk + 0.2 * hz))   # spód okółka: wklęsły, do pnia
        for j in range(NU):
            for i in range(NA):
                a0 = j * NA + i; a1 = j * NA + (i + 1) % NA; F.append((a0, a1, a1 + NA, a0 + NA)); u = (j + 0.5) / NU; sc = max(0.0, math.cos(zab * math.tau * (i + 0.5) / NA + fi)) ** 2
                c = miesz_kol(CI, CJ, max(0.0, min(1.0, (1 - u) ** 1.6 * (0.55 + 0.45 * sc)))); K.append(odcien(c, random.uniform(-0.12, 0.1)))
        b0 = (NU + 1) * NA
        for i in range(NA): F.append((b0 + i, b0 + (i + 1) % NA, (i + 1) % NA, i)); K.append(odcien(CS, random.uniform(-0.1, 0.1)))
        zb.dodaj(V, F, M, K)
    o = zb.obiekt('korona_ch', mat_atr('igly_ch', 0.7, sheen=0.08)); ao_wstaw(o.active_material.node_tree, o.active_material.node_tree.nodes['Principled BSDF'], 3.0, 0.35)
    o.modifiers.new('sub', 'SUBSURF').levels = 2; o.modifiers['sub'].render_levels = 2
    tx = bpy.data.textures.new('igly_ch', 'VORONOI'); tx.noise_scale = 0.55; d = o.modifiers.new('igly', 'DISPLACE'); d.texture = tx; d.strength = 0.9; d.mid_level = 0.55   # kępki igieł
    return o


# ---------- M8 (krytyk oprawy M8 r1, luka 6; specyfikacja projektantki 11.11, pkt 10.7 „Harcerze”): namioty, harcerze i ognisko z Blendera zamiast kształtów rysowanych kodem ----------
def tkanina(nt, b, kolor_wej, nazwa='rough_linen', skala=0.18, kontrast=2.2, norm=0.8):   # tkanina Poly Haven CC0 (rough_linen: zdjęcie płótna) jako faktura: odcień szarości ×kontrast wokół średniej, mnożony przez kolor; mapa normalnych; bez pliku: szum
    pd, pn = os.path.join(TEKSTURY, nazwa + '_diff_1k.jpg'), os.path.join(TEKSTURY, nazwa + '_nor_gl_1k.jpg')
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (skala, skala, skala); nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    if not os.path.exists(pd):
        nt.links.new(kolor_wej, b.inputs['Base Color']); print('UWAGA: brak tekstury', pd); return
    td = nt.nodes.new('ShaderNodeTexImage'); td.image = bpy.data.images.load(pd); td.projection = 'BOX'; td.projection_blend = 0.3; nt.links.new(mp.outputs['Vector'], td.inputs['Vector'])
    bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(td.outputs['Color'], bw.inputs[0])
    f = wm(nt, 'MAXIMUM', wm(nt, 'ADD', wm(nt, 'MULTIPLY', wm(nt, 'SUBTRACT', bw.outputs[0], 0.38), kontrast), 1.0), 0.2)   # średnia płótna (liniowo) ok. 0,38 → 1,0
    mx = nt.nodes.new('ShaderNodeVectorMath'); mx.operation = 'SCALE'; nt.links.new(kolor_wej, mx.inputs[0]); nt.links.new(f, mx.inputs['Scale']); nt.links.new(mx.outputs['Vector'], b.inputs['Base Color'])
    if os.path.exists(pn):
        tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(pn); tn.image.colorspace_settings.name = 'Non-Color'; tn.projection = 'BOX'; tn.projection_blend = 0.3; nt.links.new(mp.outputs['Vector'], tn.inputs['Vector'])
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = norm; nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])


def brzeg_wstaw(nt, b, zb, k):   # 1.12 (krytyk gry r9, A4): kolor bazowy × od k przy ziemi (z = 0) do 1 na wysokości zb; mnożenie szarym zostawia odcień płótna
    wej = [l for l in nt.links if l.to_node == b and l.to_socket.name == 'Base Color']
    if not wej: return
    src = wej[0].from_socket; nt.links.remove(wej[0])
    geo = nt.nodes.new('ShaderNodeNewGeometry'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(geo.outputs['Position'], sep.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.0; mr.inputs['From Max'].default_value = zb; mr.inputs['To Min'].default_value = k; mr.inputs['To Max'].default_value = 1.0
    mr.interpolation_type = 'SMOOTHSTEP'; nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    mul = nt.nodes.new('ShaderNodeMixRGB'); mul.blend_type = 'MULTIPLY'; mul.inputs['Fac'].default_value = 1.0
    nt.links.new(src, mul.inputs[1]); nt.links.new(mr.outputs['Result'], mul.inputs[2]); nt.links.new(mul.outputs['Color'], b.inputs['Base Color'])


def mat_tk(nazwa, kolor, skala=0.18, szorstkosc=0.85, sheen=0.3, kontrast=2.2):   # materiał z tkaniny w kolorze
    m = bpy.data.materials.new(nazwa); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = szorstkosc; b.inputs['Sheen Weight'].default_value = sheen
    rgb = nt.nodes.new('ShaderNodeRGB'); rgb.outputs[0].default_value = srgb(kolor); tkanina(nt, b, rgb.outputs[0], skala=skala, kontrast=kontrast); return m


def siatka(nazwa, V, F, m, gladkie=True):
    import bmesh
    me = bpy.data.meshes.new(nazwa); me.from_pydata(V, [], F); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = gladkie
    o = bpy.data.objects.new(nazwa, me); bpy.context.scene.collection.objects.link(o); daj(o, m); return o


def lina(A, B, r, m, nazwa='linka'):   # cienki walec od A do B
    A, B = Vector(A), Vector(B); d = B - A; o = walec(nazwa, r, r, d.length, tuple((A + B) / 2), seg=8, m=m); o.rotation_euler = Vector((0, 0, 1)).rotation_difference(d).to_euler(); return o


def wygas_brzeg(plik, m=0.1):   # resztka cienia (półprzezroczyste piksele) łagodnie do zera przy brzegach kadru: bez prostokątnej „ramki” sprite'a na tle gry
    import numpy as np
    f = os.path.join(A.out, plik + '.png'); im = bpy.data.images.load(f); w, h = im.size; px = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)
    rx = np.clip(np.minimum(np.arange(w), w - 1 - np.arange(w)) / (m * w), 0, 1); ry = np.clip(np.minimum(np.arange(h), h - 1 - np.arange(h)) / (m * h), 0, 1); k = np.minimum.outer(ry, rx); k = k * k * (3 - 2 * k)
    a = px[..., 3]; px[..., 3] = np.where(a < 0.5, a * k, a); im.pixels[:] = px.ravel(); im.filepath_raw = f; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)


def cienie_slonca():   # na płaszczyźnie cienia zostaje tylko miękki cień słońca (światła pomocnicze nisko nad ziemią rzucały długie smugi poza kadr sprite'a)
    for l in bpy.data.lights:
        if l.type == 'SUN' and l.name != 'slonce': l.use_shadow = False   # Blender 5: use_shadow (dawne cycles.cast_shadow)


def namiot_stary(kolor='#d9792f', plik='namiot', px=5, proporzec=None):   # pkt 10.7: namiot dwuspadowy (płótno Poly Haven CC0 w kolorze), front z uchylonym wejściem i ciepłym światłem latarenki, maszty, linki i śledzie; ustawiony skosem (front i bliższy dach widać naraz)
    import random
    czysto(); swiatla_g(); random.seed(707); s0 = bpy.context.scene; s0.cycles.samples = max(A.samples, 96)
    s0.world.node_tree.nodes['Background'].inputs[0].default_value = srgb('#e2d6c6')
    L, W, H = 56.0, 21.0, 36.0; NU, NV = 28, 14   # długość kalenicy, pół szerokości podłogi, wysokość
    plotno = mat_tk('plotno', kolor, 0.16, 0.85, 0.3, 2.6); ao_wstaw(plotno.node_tree, plotno.node_tree.nodes['Principled BSDF'], 5.0, 0.5); ciemny = mat_tk('lamowka', '#' + ''.join('%02x' % int(int(kolor[i:i + 2], 16) * 0.62) for i in (1, 3, 5)), 0.16)
    zb = pusty('namiot')
    przed = set(bpy.data.objects)
    for s in (-1, 1):   # dwa skrzydła dachu z lekkim zwisem między masztami
        V, F = [], []
        no = Vector((0, s * H, W)).normalized()
        for i in range(NU + 1):
            x = -L / 2 + L * i / NU
            for j in range(NV + 1):
                v = j / NV; zw = 1.9 * math.sin(math.pi * i / NU) ** 0.8 * math.sin(math.pi * min(1.0, v)) ** 0.8 + 0.35 * math.sin(i * 1.7 + j * 0.9) * math.sin(math.pi * v) + 0.5 * max(0.0, 1 - abs(i / NU - 0.5) * 6) * math.sin(math.pi * v * 3) ** 2   # zwis płótna i drobne fałdy
                p = Vector((x, s * W * v * 1.02, H * (1 - v) + 0.2)) - no * zw; V.append(tuple(p))
        for i in range(NU):
            for j in range(NV): a = i * (NV + 1) + j; F.append((a, a + 1, a + NV + 2, a + NV + 1))
        o = siatka('dach', V, F, plotno); sl = o.modifiers.new('grub', 'SOLIDIFY'); sl.thickness = 0.35
        for xs in (-L / 6, L / 6):   # szwy paneli płótna od kalenicy do dołu
            i = round((xs + L / 2) / L * NU); lina(Vector(V[i * (NV + 1)]) + no * 0.3, Vector(V[i * (NV + 1) + NV]) + no * 0.3, 0.22, ciemny, 'szew')
    for xg, typ in ((-L / 2, 'tyl'), (L / 2, 'przod')):   # szczyty: tył pełny, przód z wejściem (trójkątny otwór, poły zwinięte na boki)
        if typ == 'tyl':
            o = siatka('szczyt_t', [(xg, -W, 0.2), (xg, W, 0.2), (xg, 0, H + 0.2)], [(0, 1, 2)], plotno); o.modifiers.new('grub', 'SOLIDIFY').thickness = 0.35
        else:
            wd, hd = 0.5 * W, 0.8 * H
            for s in (-1, 1):
                V = [(xg, s * W, 0.2), (xg, s * wd, 0.2), (xg, 0, hd), (xg, 0, H + 0.2)]; o = siatka('szczyt_p', V, [(0, 1, 2, 3)], plotno); o.modifiers.new('grub', 'SOLIDIFY').thickness = 0.35
                rz = lina((xg + 0.7, s * wd * 1.05, 0.6), (xg + 0.5, s * 0.6, hd - 0.5), 1.0, ciemny, 'pola')   # zwinięta poła przy krawędzi wejścia
    for i, x in enumerate((-L / 2, L / 2)):   # lamówki: kalenica i dół dachu, krawędzie szczytu
        lina((x, -W * 1.02, 0.35), (x, 0, H + 0.4), 0.42, ciemny, 'lam'); lina((x, W * 1.02, 0.35), (x, 0, H + 0.4), 0.42, ciemny, 'lam')
    lina((-L / 2, 0, H + 0.5), (L / 2, 0, H + 0.5), 0.5, ciemny, 'lam_k')
    for s in (-1, 1): lina((-L / 2, s * W * 1.02, 0.4), (L / 2, s * W * 1.02, 0.4), 0.55, ciemny, 'lam_d')
    drewno = mat('maszt', '#8a6440', 0.6)
    for x in (-L / 2 - 0.4, L / 2 + 0.4): walec('maszt', 0.55, 0.5, H + 3.0, (x, 0, (H + 3.0) / 2), m=drewno); kula((x, 0, H + 3.2), (0.8, 0.8, 0.8), drewno, 12)
    sznur = mat('sznur', '#efe4c8', 0.7); slad = mat('sled', '#a9b0b5', 0.35, 0.6)
    def sled(P):   # śledź wbity skosem, z haczykiem
        o = walec('sled', 0.3, 0.22, 2.6, (P[0], P[1], 0.9), m=slad); o.rotation_euler = (0, math.radians(18 if P[0] > 0 else -18), 0); kula((P[0], P[1], 2.2), (0.45, 0.45, 0.3), slad, 10)
    for sx in (-1, 1):
        x = sx * (L / 2 + 0.4); P = (sx * (L / 2 + 15), 0, 0); lina((x, 0, H + 2.4), (P[0], 0, 2.0), 0.2, sznur); sled(P)
        for s in (-1, 1):
            Q = (sx * L * 0.3, s * (W + 9), 0); lina((sx * L * 0.3, s * W * 1.02, 0.8), (Q[0], Q[1], 2.0), 0.2, sznur); sled(Q)
    for s in (-1, 1):
        for x in (-L / 2 + 1, L / 2 - 1): sled((x + (1.5 if x > 0 else -1.5), s * (W + 1.6), 0))
    siatka('podloga', [(-L / 2, -W, 0.25), (L / 2, -W, 0.25), (L / 2, W, 0.25), (-L / 2, W, 0.25)], [(0, 1, 2, 3)], mat('podloga', '#4b4038', 0.9))
    o = walec('spiwor', 3.0, 3.0, 13.0, (L / 2 - 9, -4.5, 3.2), m=mat_tk('spiwor', '#c0392b', 0.4)); o.rotation_euler = (math.radians(90), 0, math.radians(12)); gladko(o, 1)   # zwinięty śpiwór w wejściu
    lat = kula((L / 2 - 6, 0, H * 0.55), (1.3, 1.3, 1.6), emisja(mat('latarka', '#ffd59a', 0.3), '#ffc277', 12.0), 16); lat.active_material.cycles.emission_sampling = 'NONE'   # latarenka pod kalenicą: ciepłe światło wnętrza (bez próbkowania jak lampa: inaczej płaszczyzna cienia łapie cień płótna wokół namiotu)
    lina((L / 2 - 6, 0, H * 0.55 + 1.6), (L / 2 - 6, 0, H - 1.0), 0.12, sznur)
    sw = bpy.data.lights.new('wnetrze', 'POINT'); sw.energy = 16000; sw.color = srgb(NM['sw_kol'])[:3]; sw.shadow_soft_size = 2.0; sw.cycles.cast_shadow = False; ol = bpy.data.objects.new('wnetrze', sw); s0.collection.objects.link(ol); ol.location = (L / 2 - 8, 0, H * 0.5)
    if proporzec:   # proporczyk na przednim maszcie
        o = siatka('proporzec', [(L / 2 + 0.4, 0, H + 2.9), (L / 2 + 0.4, 0, H + 0.9), (L / 2 + 6.0, 0.6, H + 2.0)], [(0, 1, 2)], mat_tk('proporzec_m', proporzec, 0.4)); o.modifiers.new('grub', 'SOLIDIFY').thickness = 0.2
    grupa(przed, zb); zb.rotation_euler = (0, 0, math.radians(-52))   # front do gracza z prawej (wejście widać)
    cien_pod(160, 120); cienie_slonca()
    kamera((8, 0, 16), 112, 62, px); render(plik, (0, 0, 0), px); wygas_brzeg(plik)

# 1.12 (krytyk oprawy r8, luka 2): namioty według wzoru obozu harcerzy: oliwkowe płótno (kolor próbkowany
# z jej obrazka, Lab ok. 42/-13/41 na ekranie), żółta lilijka z geometrii na bocznym skrzydle, skrzyżowane drewniane tyczki u szczytu z obu końców, latarnia w wejściu,
# zwinięta mata przy boku. Ze wzoru tylko kolor płótna i kształt (zasada 24.11), nic nie śledzimy. Dawne namioty: namiot_stary (sprite'y *_stary).
NM = {'plotno': '#383e02', 'plotno_b': '#353c04', 'tk': 0.16, 'sheen': 0.05, 'lil': '#e0a812', 'lil_h': 18.0, 'lil_v': 0.47, 'lil_x': 0.0, 'tycz': '#b07c3a', 'tycz_r': 0.7,
      'tycz_e': 5.0, 'lat': '#e0a812', 'lat_s': 5.0, 'lat_x': -1.0, 'swiatlo': 30000.0, 'sw_kol': '#ffc35a', 'mata': '#9c8040', 'podloga': '#8a6a3a', 'sznur': '#d9c9a0', 'ciem': 0.62,
      'brz_k': 0.66, 'brz_z': 7.0}
# 1.12 (krytyk gry r9, A3 i A4): latarnia świeci żółcią lilijki (lat = NM['lil'], dawniej #ffc35a przy sile 20 i 4 j. w głąb wejścia: na telefonie niewidoczna), wisi w samym wejściu
# (lat_x: przesunięcie od krawędzi wejścia; kształt bez zmian), cieplejsze i mocniejsze światło wnętrza (jak złote wnętrze w jej wzorze);
# brzeg płótna przy ziemi ciemniejszy w tym samym odcieniu (mnożnik jasności brz_k od ziemi do wysokości brz_z, L* ok. -8): namiot nie zlewa się z łąką i grzybami.


def lilijka_kontury():   # lilijka (fleur-de-lis) w kwadracie jednostkowym: x od -0,5 do 0,5, y od 0 do 1; lista zamkniętych konturów 2D
    def luk(P, w0, n=20, ost=0.0):   # pasek wzdłuż krzywej Béziera 3. stopnia (4 punkty P), szerokość od w0 do ost (zwężony koniec)
        L, R = [], []
        for i in range(n + 1):
            t = i / n; u = 1 - t; p = [u ** 3 * P[0][k] + 3 * u * u * t * P[1][k] + 3 * u * t * t * P[2][k] + t ** 3 * P[3][k] for k in (0, 1)]
            d = [3 * u * u * (P[1][k] - P[0][k]) + 6 * u * t * (P[2][k] - P[1][k]) + 3 * t * t * (P[3][k] - P[2][k]) for k in (0, 1)]; dl = math.hypot(*d) or 1; nx, ny = -d[1] / dl, d[0] / dl
            w = (w0 + (ost - w0) * t ** 1.5) * (0.7 + 0.5 * math.sin(math.pi * min(1, t * 1.1)))
            L.append((p[0] + nx * w, p[1] + ny * w)); R.append((p[0] - nx * w, p[1] - ny * w))
        return L + R[::-1]
    srodek = [(0, 1.0), (0.08, 0.9), (0.15, 0.77), (0.19, 0.63), (0.17, 0.48), (0.12, 0.37), (0.06, 0.3), (0, 0.26)]
    K = [srodek + [(-x, y) for x, y in srodek[-2:0:-1]],
         [(-0.27, 0.2), (0.27, 0.2), (0.29, 0.255), (0.27, 0.31), (-0.27, 0.31), (-0.29, 0.255)],   # opaska
         [(-0.06, 0.22), (0.06, 0.22), (0.045, 0.11), (0, 0.03), (-0.045, 0.11)]]   # dolny trzonek
    for s in (-1, 1):
        K.append([(s * x, y) for x, y in luk(((0.07, 0.3), (0.16, 0.66), (0.5, 0.8), (0.43, 0.42)), 0.075, ost=0.02)])   # boczny płatek zawinięty w dół
        K.append([(s * x, y) for x, y in luk(((0.05, 0.21), (0.12, 0.08), (0.26, 0.04), (0.32, 0.13)), 0.045, ost=0.01)])   # dolny wąs
    return K


def lilijka(nazwa, srodek, os_x, os_y, h, m, cel=None):   # lilijka na płaszczyźnie (os_x, os_y), wysokość h; przyklejona do powierzchni cel (shrinkwrap)
    import bmesh
    os_z = os_x.cross(os_y).normalized(); me = bpy.data.meshes.new(nazwa); bm = bmesh.new()
    for K in lilijka_kontury():
        V = [bm.verts.new(Vector(srodek) + os_x * (x * h) + os_y * ((y - 0.5) * h)) for x, y in K]
        try: bm.faces.new(V)
        except ValueError: pass
    bmesh.ops.triangulate(bm, faces=bm.faces[:]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        if f.normal.dot(os_z) < 0: f.normal_flip()
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(nazwa, me); bpy.context.scene.collection.objects.link(o); daj(o, m)
    if cel:
        sw = o.modifiers.new('przyklej', 'SHRINKWRAP'); sw.target = cel; sw.wrap_method = 'PROJECT'; sw.use_negative_direction = True; sw.use_project_z = False
        sw.use_project_x = False; sw.use_project_y = False; sw.wrap_mode = 'OUTSIDE_SURFACE'; sw.offset = 0.18
    o.modifiers.new('grub', 'SOLIDIFY').thickness = 0.12
    return o


def namiot(kolor=None, plik='namiot', px=5, wariant=0):   # namiot harcerski według wzoru obozu (parametry NM; wariant 1 = drugi namiot: inny odcień płótna)
    import random
    czysto(); swiatla_g(); random.seed(707 + wariant); s0 = bpy.context.scene; s0.cycles.samples = max(A.samples, 96)
    s0.world.node_tree.nodes['Background'].inputs[0].default_value = srgb('#e2d6c6')
    L, W, H = 56.0, 21.0, 36.0; NU, NV = 28, 14   # długość kalenicy, pół szerokości podłogi, wysokość (bez zmian: ta sama kamera i kotwica co dawne sprite'y)
    kolor = kolor or (NM['plotno_b'] if wariant else NM['plotno'])
    plotno = mat_tk('plotno', kolor, NM['tk'], 0.85, NM['sheen'], 2.6); ao_wstaw(plotno.node_tree, plotno.node_tree.nodes['Principled BSDF'], 5.0, 0.5)
    if NM['brz_k'] < 1: brzeg_wstaw(plotno.node_tree, plotno.node_tree.nodes['Principled BSDF'], NM['brz_z'], NM['brz_k'])
    ciemny = mat_tk('lamowka', '#' + ''.join('%02x' % int(int(kolor[i:i + 2], 16) * NM['ciem']) for i in (1, 3, 5)), 0.3)
    zb = pusty('namiot'); przed = set(bpy.data.objects); dachy = {}
    for s in (-1, 1):   # dwa skrzydła dachu z lekkim zwisem
        V, F = [], []
        no = Vector((0, s * H, W)).normalized()
        for i in range(NU + 1):
            x = -L / 2 + L * i / NU
            for j in range(NV + 1):
                v = j / NV; zw = 1.4 * math.sin(math.pi * i / NU) ** 0.8 * math.sin(math.pi * min(1.0, v)) ** 0.8 + 0.3 * math.sin(i * 1.7 + j * 0.9 + wariant) * math.sin(math.pi * v)
                p = Vector((x, s * W * v * 1.02, H * (1 - v) + 0.2)) - no * zw; V.append(tuple(p))
        for i in range(NU):
            for j in range(NV): a = i * (NV + 1) + j; F.append((a, a + 1, a + NV + 2, a + NV + 1))
        o = siatka('dach', V, F, plotno); o.modifiers.new('grub', 'SOLIDIFY').thickness = 0.35; dachy[s] = o
        for xs in (-L / 3, L / 3):   # szwy paneli płótna od kalenicy do dołu (z dala od lilijki)
            i = round((xs + L / 2) / L * NU); lina(Vector(V[i * (NV + 1)]) + no * 0.3, Vector(V[i * (NV + 1) + NV]) + no * 0.3, 0.2, ciemny, 'szew')
    for xg, typ in ((-L / 2, 'tyl'), (L / 2, 'przod')):   # szczyty: tył pełny, przód z wejściem (poły zwinięte na boki)
        if typ == 'tyl':
            o = siatka('szczyt_t', [(xg, -W, 0.2), (xg, W, 0.2), (xg, 0, H + 0.2)], [(0, 1, 2)], plotno); o.modifiers.new('grub', 'SOLIDIFY').thickness = 0.35
        else:
            wd, hd = 0.55 * W, 0.85 * H
            for s in (-1, 1):
                V = [(xg, s * W, 0.2), (xg, s * wd, 0.2), (xg, 0, hd), (xg, 0, H + 0.2)]; o = siatka('szczyt_p', V, [(0, 1, 2, 3)], plotno); o.modifiers.new('grub', 'SOLIDIFY').thickness = 0.35
                lina((xg + 0.7, s * wd * 1.05, 0.6), (xg + 0.5, s * 0.8, hd - 0.5), 1.1, plotno, 'pola')   # zwinięta poła przy krawędzi wejścia
    for x in (-L / 2, L / 2):   # lamówki krawędzi szczytów
        lina((x, -W * 1.02, 0.35), (x, 0, H + 0.4), 0.4, ciemny, 'lam'); lina((x, W * 1.02, 0.35), (x, 0, H + 0.4), 0.4, ciemny, 'lam')
    lina((-L / 2, 0, H + 0.5), (L / 2, 0, H + 0.5), 0.5, ciemny, 'lam_k')
    for s in (-1, 1): lina((-L / 2, s * W * 1.02, 0.4), (L / 2, s * W * 1.02, 0.4), 0.5, ciemny, 'lam_d')
    # lilijka (znak harcerski) na skrzydle zwróconym do gracza (s = -1 po obrocie -52°), żółta, z geometrii
    sl = Vector((0, -W, -H)).normalized(); v = NM['lil_v']; c = Vector((NM['lil_x'], -W * v * 1.02, H * (1 - v) + 0.2)) + Vector((0, -H, W)).normalized() * 0.6
    lilijka('lilijka', c, Vector((1, 0, 0)), -sl, NM['lil_h'], mat('lilijka_m', NM['lil'], 0.55, sheen=0.2), dachy[-1])
    drewno = mat('tyczka', NM['tycz'], 0.6, szum=0.9, bump=0.15); sznur = mat('sznur', NM['sznur'], 0.7); slad = mat('sled', '#a9b0b5', 0.35, 0.6)
    szczyty = []
    for xg, dx in ((-L / 2 - 0.9, -1), (L / 2 + 0.9, 1)):   # skrzyżowane tyczki u szczytu z obu końców (jak w jej wzorze), wiązanie sznurem w krzyżu
        Ap = Vector((xg, 0, H + 0.9))
        for s, ox in ((-1, -0.45), (1, 0.45)):
            F0 = Vector((xg + ox, s * W * 1.12, 0.0)); d = (Ap + Vector((ox, 0, 0)) - F0).normalized(); T = Ap + Vector((ox, 0, 0)) + d * NM['tycz_e']
            lina(F0, T, NM['tycz_r'], drewno, 'tyczka'); kula(tuple(T), (NM['tycz_r'] * 1.05,) * 3, drewno, 10)
            for k in (0.55, 0.8):   # owijki sznura na tyczce
                P = F0 + (T - F0) * k; kula(tuple(P), (NM['tycz_r'] * 1.35, NM['tycz_r'] * 1.35, NM['tycz_r'] * 1.35), sznur, 10)
        kula(tuple(Ap), (1.6, 1.6, 1.3), sznur, 12); szczyty.append(Ap)
    def sled(P):   # śledź wbity skosem
        o = walec('sled', 0.3, 0.22, 2.6, (P[0], P[1], 0.9), m=slad); o.rotation_euler = (0, math.radians(18 if P[0] > 0 else -18), 0); kula((P[0], P[1], 2.2), (0.45, 0.45, 0.3), slad, 10)
    for sx, Ap in zip((-1, 1), szczyty):
        P = (sx * (L / 2 + 15), 0, 0); lina(tuple(Ap), (P[0], 0, 2.0), 0.22, sznur); sled(P)
        for s in (-1, 1):
            Q = (sx * L * 0.3, s * (W + 9), 0); lina((sx * L * 0.3, s * W * 1.02, 0.8), (Q[0], Q[1], 2.0), 0.2, sznur); sled(Q)
    siatka('podloga', [(-L / 2, -W, 0.25), (L / 2, -W, 0.25), (L / 2, W, 0.25), (-L / 2, W, 0.25)], [(0, 1, 2, 3)], mat_tk('podloga', NM['podloga'], 0.3))
    o = walec('spiwor', 3.0, 3.0, 12.0, (L / 2 - 10, 5.0, 3.2), m=mat_tk('spiwor', '#7a4f2a', 0.4)); o.rotation_euler = (math.radians(90), 0, math.radians(-8)); gladko(o, 1)   # zwinięty śpiwór w głębi
    # zwinięta mata przy boku zwróconym do gracza (jak w jej wzorze: rulon z widocznym spiralnym końcem i dwoma paskami)
    mt = mat_tk('mata', NM['mata'], 0.5); mr = mat('mata_kon', '#' + ''.join('%02x' % int(int(NM['mata'][i:i + 2], 16) * 0.45) for i in (1, 3, 5)), 0.8)
    xm, ym, rm, lm = -L / 2 + 13 - 6 * wariant, -W - 4.2, 3.4, 13.0
    o = walec('mata', rm, rm, lm, (xm, ym, rm), m=mt); o.rotation_euler = (0, math.radians(90), 0); gladko(o, 1)
    for ex in (-1, 1):
        for r in (rm * 0.35, rm * 0.68, rm * 0.95):
            bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.16, location=(xm + ex * lm / 2, ym, rm), rotation=(0, math.radians(90), 0)); daj(bpy.context.object, mr)
        bpy.ops.mesh.primitive_torus_add(major_radius=rm + 0.1, minor_radius=0.3, location=(xm + ex * lm * 0.28, ym, rm), rotation=(0, math.radians(90), 0)); daj(bpy.context.object, sznur)
    # latarnia w wejściu pod szczytem: daszek, szklany klosz z ciepłym światłem, podstawa, pałąk
    lx, lz = L / 2 + NM['lat_x'], H * 0.6; metal = mat('lat_metal', '#3b2c1c', 0.45, 0.6)
    walec('lat_dol', 2.0, 2.0, 0.7, (lx, 0, lz - 2.3), m=metal); walec('lat_dach', 2.1, 0.6, 1.6, (lx, 0, lz + 2.7), m=metal)
    szk = walec('lat_klosz', 1.7, 1.7, 4.0, (lx, 0, lz), m=emisja(mat('lat_szklo', '#ffe3a8', 0.2), NM['lat'], NM['lat_s'])); szk.active_material.cycles.emission_sampling = 'NONE'
    for a in range(4): walec('lat_pret', 0.18, 0.18, 4.2, (lx + 1.8 * math.cos(a * math.pi / 2 + 0.6), 1.8 * math.sin(a * math.pi / 2 + 0.6), lz), m=metal)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.15, location=(lx, 0, lz + 4.0), rotation=(math.radians(90), 0, 0)); daj(bpy.context.object, metal)
    lina((lx, 0, lz + 4.9), (lx, 0, H - 0.6), 0.14, sznur)
    sw = bpy.data.lights.new('wnetrze', 'POINT'); sw.energy = NM['swiatlo']; sw.color = srgb(NM['sw_kol'])[:3]; sw.shadow_soft_size = 2.0; sw.use_shadow = False
    ol = bpy.data.objects.new('wnetrze', sw); s0.collection.objects.link(ol); ol.location = (lx - 2, 0, lz)
    grupa(przed, zb); zb.rotation_euler = (0, 0, math.radians(-52))   # front do gracza z prawej (wejście widać), skrzydło z lilijką do gracza z lewej
    cien_pod(160, 120); cienie_slonca()
    kamera((8, 0, 16), 112, 62, px); render(plik, (0, 0, 0), px); wygas_brzeg(plik)


def namioty():   # wariant: --wariant JSON albo k=v (Actions, strojenie.py) zmienia NM
    NM.update(kp_war(A.wariant or ''))
    if A.wariant.strip(): open(os.path.join(A.out, 'wariant.txt'), 'w').write(A.wariant + '\n')
    namiot(None, 'namiot_pomaranczowy', wariant=0); namiot(None, 'namiot_niebieski', wariant=1)


def namioty_stare():   # dawne namioty (do 1.12): pomarańczowy z proporczykiem i niebieski; sprite'y *_stary dla flagi window.__namiotStary
    namiot_stary('#c95f22', 'namiot_pomaranczowy_stary', proporzec='#f2c230'); namiot_stary('#2a6a96', 'namiot_niebieski_stary')



# harcerz: postać z boku (twarzą w prawo, głowa obrócona do gracza), stawy jako puste obiekty, pozy obrotami; wymiary bazowe (ok. 27 j.) ×F
HARC_F = 1.62
HARC_W = {'a': {'skora': '#f2c9a5', 'wlosy': '#6b4326', 'warkocze': False, 'spodenki': '#2f3e5c'},
          'b': {'skora': '#c98f62', 'wlosy': '#2e1c12', 'warkocze': True, 'spodenki': '#2f3e5c'},
          'c': {'skora': '#eebb95', 'wlosy': '#7a4a26', 'warkocze': False, 'spodenki': '#5f6236', 'koszula': '#a98f5c', 'kieszen': '#98804f', 'chusta': '#e2682c', 'but': '#7a4a2a', 'czapka': True, 'plecak': True, 'pasek_skarpet': False}}   # pkt 8 listy projektantki (23.11): harcerz kucający bokiem ze wzoru 2026-11-13-wzor-harcerz.jpg (czapka z daszkiem, oliwkowe szorty, pomarańczowa chusta, plecak z karimatą i kubkiem)


def harcerz_buduj(war='a'):
    import random, bmesh
    random.seed(4110 + ord(war)); P = HARC_W[war]
    skora = mat('skora', P['skora'], 0.5); skora.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value = 0.15; skora.node_tree.nodes['Principled BSDF'].inputs['Subsurface Scale'].default_value = 0.2
    koszula = mat_tk('koszula', P.get('koszula', '#c7ad74'), 0.55, 0.85, 0.35, 1.6); kieszen = mat_tk('kieszen', P.get('kieszen', '#b39860'), 0.55, 0.85, 0.35, 1.6)
    spodenki = mat_tk('spodenki', P['spodenki'], 0.55, 0.85, 0.3, 1.6); skarpety = mat_tk('skarpety', '#ece4d0', 0.7, 0.9, 0.4, 1.2); pasek_sk = mat('pasek_skarpet', '#3e7a3e', 0.8)
    but = mat('but', P.get('but', '#5a3a24'), 0.45, 0, szum=2.0, kolor2='#4a2e1c', bump=0.15); podeszwa = mat('podeszwa', '#2a1d14', 0.7)
    chusta = mat_tk('chusta', P.get('chusta', '#c8392e'), 0.55, 0.8, 0.35, 1.4); suwak = mat('suwak', '#6b4a2c', 0.5)
    pas = mat('pas', '#4a3220', 0.5); klamra = mat('klamra', '#c9a54a', 0.3, 0.8)
    wlosy = mat('wlosy', P['wlosy'], 0.55, 0, szum=6.0, kolor2=P['wlosy'], bump=0.3); wlosy.node_tree.nodes['Principled BSDF'].inputs['Sheen Weight'].default_value = 0.3
    filc = mat('filc', '#a27e4b', 0.85, 0, szum=3.0, kolor2='#93703f', bump=0.1); filc.node_tree.nodes['Principled BSDF'].inputs['Sheen Weight'].default_value = 0.4; tasma = mat('tasma', '#4b3221', 0.6)
    J = {}
    def staw(n, loc, r=None):
        e = pusty(n, loc); J[n] = e
        if r: rodzic(e, J[r])
        return e
    def przypnij(przed, r):   # nowe obiekty (bez rodzica) do stawu r
        for ob in set(bpy.data.objects) - przed:
            if ob.parent is None and ob is not J[r] and ob.name not in J: rodzic(ob, J[r])
    staw('skala', (0, 0, 0)); staw('miednica', (0, 0, 9.6), 'skala'); staw('kregoslup', (0, 0, 10.2), 'miednica'); staw('glowa', (0.1, 0, 18.4), 'kregoslup')
    for s, st in ((-1, 'P'), (1, 'L')):   # P: bliższa strona (do gracza, −Y), L: dalsza
        staw('bark' + st, (0.1, s * 3.15, 16.3), 'kregoslup'); staw('lokiec' + st, (0.1, s * 3.15, 13.0), 'bark' + st); staw('nadgarstek' + st, (0.1, s * 3.15, 10.0), 'lokiec' + st)
        staw('biodro' + st, (0, s * 1.5, 9.4), 'miednica'); staw('kolano' + st, (0, s * 1.5, 5.5), 'biodro' + st); staw('kostka' + st, (0, s * 1.5, 1.5), 'kolano' + st)
    # miednica: spodenki i pas
    przed = set(bpy.data.objects)
    kula((0, 0, 9.7), (2.55, 3.0, 1.9), spodenki, 32)
    o = walec('pas', 2.0, 2.0, 0.55, (0, 0, 10.75), m=pas, seg=48); o.scale = (1.13, 1.36, 1)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(2.3, 0, 10.75)); o = bpy.context.object; o.scale = (0.22, 0.85, 0.6); daj(o, klamra); bevel(o, 0.07, 2)
    przypnij(przed, 'miednica')
    # tułów: koszula, kieszenie, naszywka, szyja, chusta
    przed = set(bpy.data.objects)
    o = kula((0.05, 0, 14.0), (2.45, 2.95, 4.15), koszula, 40); kula((0.02, 0, 11.6), (2.22, 2.65, 1.5), koszula, 32)   # koszula wpuszczona w spodenki (pełniejszy dół)
    for s in (-1, 1): kula((0.1, s * 2.6, 16.1), (1.35, 1.25, 1.2), koszula, 24)   # barki
    for s in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(2.1, s * 1.25, 14.7)); o = bpy.context.object; o.scale = (0.5, 1.15, 1.25); o.rotation_euler = (0, math.radians(-14), 0); daj(o, kieszen); bevel(o, 0.18, 2)
        kula((2.5, s * 1.25, 15.25), (0.18, 0.18, 0.18), mat('guzik', '#5a4630', 0.4), 8)
    walec('szyja', 0.95, 0.9, 1.8, (0.15, 0, 18.0), m=skora)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.25, minor_radius=0.45, location=(0.25, 0, 17.75), rotation=(0, math.radians(-16), 0)); daj(bpy.context.object, chusta); gladko(bpy.context.object, 1)   # zwinięta chusta na karku
    bpy.ops.mesh.primitive_torus_add(major_radius=0.36, minor_radius=0.17, location=(1.75, 0, 16.75), rotation=(0, math.radians(90), 0)); daj(bpy.context.object, suwak)   # skórzany suwak
    for s in (-1, 1): o = kula((1.95 + 0.05 * s, s * 0.32, 15.6), (0.28, 0.42, 1.15), chusta, 16); o.rotation_euler = (math.radians(s * 10), math.radians(-12), 0)   # końce chusty na piersi
    o = siatka('chusta_tyl', [(-1.3, -1.8, 17.9), (-1.3, 1.8, 17.9), (-2.45, 0, 14.3), (-2.0, -0.9, 16.2), (-2.0, 0.9, 16.2)], [(0, 3, 2, 4, 1)], chusta); o.modifiers.new('grub', 'SOLIDIFY').thickness = 0.15   # trójkąt chusty na plecach
    if P.get('plecak'):   # plecak na plecach (−X): worek z klapą, boczna kieszeń, zwinięta karimata na górze, metalowy kubek przy dole, szelka przez bark
        pl = mat_tk('plecak', '#77693a', 0.55, 0.85, 0.3, 1.5); kl = mat_tk('klapa', '#655a30', 0.55, 0.85, 0.3, 1.5); km_ = mat_tk('karimata', '#a8875a', 0.5, 0.85, 0.3, 1.4); rz = mat('rzemien', '#5a3c22', 0.55)
        for loc, sc_, m_, b_ in (((-3.55, 0, 13.9), (2.1, 4.0, 4.6), pl, 0.6), ((-3.65, 0, 15.7), (2.3, 4.1, 1.5), kl, 0.4), ((-3.4, -2.15, 13.0), (1.5, 0.55, 2.1), kl, 0.2)):
            bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.scale = sc_; daj(o, m_); bevel(o, b_, 3)
        walec('karimata', 1.15, 1.15, 5.4, (-3.45, 0, 17.4), rot=(math.radians(90), 0, 0), m=km_)
        for sy in (-1.7, 1.7): walec('troki', 1.22, 1.22, 0.32, (-3.45, sy, 17.4), rot=(math.radians(90), 0, 0), m=rz)
        walec('kubek', 0.68, 0.6, 1.3, (-4.0, -2.35, 11.4), m=mat('kubek', '#b9c0c6', 0.25, 0.9))
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0.7, -2.2, 15.2)); o = bpy.context.object; o.scale = (0.5, 0.35, 3.6); o.rotation_euler = (0, math.radians(-30), 0); daj(o, rz); bevel(o, 0.1, 2)
    przypnij(przed, 'kregoslup')
    # ręce: rękaw z mankietem, ramię, przedramię, dłoń
    for s, st in ((-1, 'P'), (1, 'L')):
        przed = set(bpy.data.objects)
        walec('rekaw', 1.18, 1.32, 2.4, (0.1, s * 3.15, 15.4), m=koszula); walec('mankiet', 1.28, 1.28, 0.45, (0.1, s * 3.15, 14.15), m=koszula)
        walec('ramie', 0.78, 0.86, 3.3, (0.1, s * 3.15, 14.65), m=skora); kula((0.1, s * 3.15, 13.0), (0.8, 0.8, 0.8), skora, 16)
        if st == 'P': o = kula((0.1, s * 4.35, 15.5), (0.65, 0.12, 0.65), mat('naszywka', '#2e6b3a', 0.6), 16)   # naszywka na rękawie
        przypnij(przed, 'bark' + st)
        przed = set(bpy.data.objects)
        walec('przedramie', 0.66, 0.78, 3.0, (0.1, s * 3.15, 11.5), m=skora)
        przypnij(przed, 'lokiec' + st)
        przed = set(bpy.data.objects)
        kula((0.15, s * 3.15, 9.25), (0.62, 0.52, 0.95), skora, 16); o = kula((0.55, s * 3.0, 9.55), (0.25, 0.25, 0.5), skora, 10); o.rotation_euler = (0, math.radians(-25), 0)
        przypnij(przed, 'nadgarstek' + st)
        przed = set(bpy.data.objects)   # nogawka, udo, kolano
        walec('nogawka', 1.45, 1.55, 2.6, (0, s * 1.55, 8.3), m=spodenki); walec('udo', 1.0, 1.12, 3.0, (0, s * 1.5, 6.6), m=skora); kula((0, s * 1.5, 5.5), (1.02, 1.02, 1.02), skora, 16)
        przypnij(przed, 'biodro' + st)
        przed = set(bpy.data.objects)   # podkolanówka z zielonym paskiem
        walec('lydka', 0.88, 1.05, 3.6, (0, s * 1.5, 3.4), m=skarpety); walec('wywiniecie', 1.12, 1.14, 0.7, (0, s * 1.5, 4.9), m=skarpety)
        if P.get('pasek_skarpet', True): walec('pasek', 1.15, 1.15, 0.22, (0, s * 1.5, 4.75), m=pasek_sk)
        przypnij(przed, 'kolano' + st)
        przed = set(bpy.data.objects)   # but
        walec('cholewka', 1.05, 1.0, 1.4, (0, s * 1.5, 1.35), m=but); o = kula((0.7, s * 1.5, 0.75), (1.75, 1.05, 0.85), but, 24)
        o = kula((0.7, s * 1.5, 0.22), (1.85, 1.1, 0.3), podeszwa, 20)
        przypnij(przed, 'kostka' + st)
    # głowa: twarz do +X (staw obraca ją do gracza)
    przed = set(bpy.data.objects)
    GC = Vector((0.3, 0, 21.4)); kula(tuple(GC), (3.45, 3.3, 3.5), skora, 48)
    def na_glowie(th, z, glb=0.0):   # punkt na powierzchni głowy: kąt th wokół Z od przodu, wysokość z
        dz = (z - GC.z) / 3.5; q = math.sqrt(max(0.0, 1 - dz * dz)); return Vector((GC.x + 3.45 * q * math.cos(th) * (1 - glb), 3.3 * q * math.sin(th) * (1 - glb), z))
    oko = mat('oko_h', '#24160f', 0.25); oko.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 0.5
    for s in (-1, 1):
        th = math.radians(28 * s); E = na_glowie(th, 21.75, 0.02); o = kula(tuple(E), (0.42, 0.56, 0.8), oko, 20); o.rotation_euler = (0, 0, th)
        B = E + Vector((math.cos(th) * 0.35 - 0.12, math.sin(th) * 0.35 - 0.16, 0.36)); kula(tuple(B), (0.12, 0.15, 0.18), emisja(mat('blask_h', '#ffffff', 0.2), '#ffffff', 2.5), 8)
        o = kula(tuple(na_glowie(th * 1.05, 23.05, -0.03)), (0.22, 0.62, 0.17), wlosy, 12); o.rotation_euler = (math.radians(-s * 8), 0, th)   # brwi
        o = kula(tuple(na_glowie(math.radians(47 * s), 20.6, 0.04)), (0.2, 0.8, 0.55), mat('policzek', '#ea9783', 0.6), 16); o.rotation_euler = (0, 0, math.radians(47 * s))   # rumieńce
        o = kula(tuple(na_glowie(math.radians(88 * s), 21.3, -0.02)), (0.55, 0.32, 0.85), skora, 16)   # uszy
    kula(tuple(na_glowie(0, 21.0, -0.06)), (0.5, 0.45, 0.42), skora, 16)   # nosek
    bpy.ops.mesh.primitive_torus_add(major_radius=0.7, minor_radius=0.13, major_segments=24, minor_segments=8); o = bpy.context.object
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y > -0.05], context='VERTS'); bm.to_mesh(o.data); bm.free()   # uśmiech: dolna połowa pierścienia
    o.matrix_world = Matrix.Translation(na_glowie(0, 20.15, 0.03)) @ Matrix.Rotation(math.radians(24), 4, 'Y') @ Matrix.Rotation(math.radians(90), 4, 'Z') @ Matrix.Rotation(math.radians(90), 4, 'X') @ Matrix.Diagonal((0.8, 0.8, 0.8, 1)); daj(o, mat('usta', '#8a3a32', 0.5))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, radius=1, location=(0, 0, 0)); o = bpy.context.object   # włosy: czapka bez twarzy, grzywka nad czołem
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if (v.co.x > 0.05 and v.co.z < 0.52) or v.co.z < -0.55 or (v.co.x > -0.25 and v.co.z < 0.0)], context='VERTS'); bm.to_mesh(o.data); bm.free()
    o.location = tuple(GC + Vector((-0.12, 0, 0.15))); o.scale = (3.62, 3.5, 3.62); daj(o, wlosy); gladko(o, 1); o.modifiers.new('grub', 'SOLIDIFY').thickness = 0.12
    if P['warkocze']:   # dwa warkocze za uszami, gumki
        for s in (-1, 1):
            for i in range(11):   # splot: nachodzące, skośne ogniwa na przemian
                t = i / 10; o = kula((-1.6 - 0.5 * t + 0.12 * (-1) ** i, s * (2.6 + 0.4 * t), 20.6 - 4.3 * t), (0.66 - 0.22 * t, 0.62 - 0.2 * t, 0.5 - 0.12 * t), wlosy, 16); o.rotation_euler = (0, math.radians(28 * (-1) ** i), 0)
            kula((-2.1, s * 3.0, 16.1), (0.32, 0.32, 0.25), mat('gumka', '#f2c230', 0.5), 10); o = kula((-2.15, s * 3.05, 15.5), (0.45, 0.4, 0.6), wlosy, 12)
    if P.get('czapka'):   # czapka z daszkiem (wzór): oliwkowa główka uniesiona z przodu, żółta lamówka, złota lilijka, daszek lekko w górę
        ol = mat_tk('czapka', '#6b6c3a', 0.5, 0.85, 0.3, 1.4); zo = mat('lamowka', '#e8b833', 0.45)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, radius=1, location=(0, 0, 0)); o = bpy.context.object
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.02], context='VERTS'); bm.to_mesh(o.data); bm.free()
        o.location = (0.25, 0, 22.4); o.scale = (3.85, 3.72, 3.15); o.rotation_euler = (0, math.radians(-18), 0); daj(o, ol); gladko(o, 1); o.modifiers.new('grub', 'SOLIDIFY').thickness = 0.1
        bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=0.05, major_segments=48, minor_segments=8, location=(0.25, 0, 22.42)); o = bpy.context.object; o.scale = (3.88, 3.75, 3.0); o.rotation_euler = (0, math.radians(-18), 0); daj(o, zo)
        walec('daszek', 2.25, 2.25, 0.42, (4.5, 0, 23.65), rot=(0, math.radians(-12), 0), m=ol, seg=48); o = bpy.context.object; o.scale = (1.0, 1.25, 1.0); bevel(o, 0.1, 2)
        walec('daszek_l', 2.32, 2.32, 0.16, (4.52, 0, 23.42), rot=(0, math.radians(-12), 0), m=zo, seg=48); bpy.context.object.scale = (1.0, 1.28, 1.0)
        o = kula((3.75, -0.0, 24.6), (0.2, 0.55, 0.62), mat('lilijka', '#e3b53a', 0.35, 0.6), 12); o.rotation_euler = (0, math.radians(-30), 0)
        kula((-0.7, 0, 25.55), (0.35, 0.35, 0.18), ol, 10)   # guzik na szczycie
    else:
        walec('rondo', 5.3, 5.3, 0.32, (0.25, 0, 24.05), m=filc, seg=64); bpy.context.object.rotation_euler = (0, math.radians(-4), 0); bevel(bpy.context.object, 0.14, 2)   # kapelusz harcerski: szerokie rondo
        walec('tasma', 2.95, 2.95, 0.6, (0.25, 0, 24.5), m=tasma, seg=48)
        V, F = [], []   # główka kapelusza (Montana peak): cztery wgniecenia zbiegające się w szczyt, niska i szeroka
        for j, (z, r) in enumerate([(24.2, 3.05), (25.2, 2.95), (26.1, 2.55), (26.8, 1.75), (27.2, 0.6)]):
            for i in range(32):
                a = math.tau * i / 32; w = 1 - (0.2 * j / 4) * max(0.0, math.cos(4 * a)) ** 2; V.append((0.25 + r * w * math.cos(a), r * w * math.sin(a), z - (0.35 * j / 4) * max(0.0, math.cos(4 * a))))
        for j in range(4):
            for i in range(32): F.append((j * 32 + i, j * 32 + (i + 1) % 32, (j + 1) * 32 + (i + 1) % 32, (j + 1) * 32 + i))
        V.append((0.25, 0, 27.35)); F += [(4 * 32 + i, 4 * 32 + (i + 1) % 32, len(V) - 1) for i in range(32)]
        o = siatka('glowka', V, F, filc); o.rotation_euler = (0, 0, math.radians(45)); gladko(o, 1)
    przypnij(przed, 'glowa')
    return J


def harcerz_poza(J, poza, k=0):   # pozy: siedzi (na pieńku, dłonie do ogniska), biegnie (4 klatki), siekiera (2 klatki: zamach, uderzenie przy pniu)
    for n, e in J.items():
        if n != 'skala': e.rotation_euler = (0, 0, 0)
    J['miednica'].location = (0, 0, 9.6)
    def kat(n, a=0.0, b=0.0, c=0.0): J[n].rotation_euler = (math.radians(b), -math.radians(a), math.radians(c))   # a: do przodu (wokół Y), b: na bok (wokół X), c: obrót wokół Z
    if poza == 'siedzi':
        kat('kregoslup', -10); kat('glowa', 6, 0, -42)
        for st, s in (('P', -1), ('L', 1)): kat('biodro' + st, 86, 0, s * 4); kat('kolano' + st, -84); kat('kostka' + st, -4); kat('bark' + st, 48, s * 6); kat('lokiec' + st, 26)
        J['nadgarstekP'].rotation_euler = (0, -math.radians(10), 0)
    elif poza == 'biegnie':
        F = [dict(bP=38, kP=-14, bL=-30, kL=-88, rP=-38, lP=88, rL=46, lL=96, z=-0.2), dict(bP=4, kP=-28, bL=42, kL=-104, rP=-10, lP=84, rL=14, lL=90, z=0.6)][k % 2]
        if k >= 2: F = dict(bP=F['bL'], kP=F['kL'], bL=F['bP'], kL=F['kP'], rP=F['rL'], lP=F['lL'], rL=F['rP'], lL=F['lP'], z=F['z'])
        kat('kregoslup', -14); kat('glowa', 10, 0, -32)
        kat('biodroP', F['bP']); kat('kolanoP', F['kP']); kat('biodroL', F['bL']); kat('kolanoL', F['kL'])
        kat('kostkaP', 12 if F['kP'] < -60 else -6); kat('kostkaL', 12 if F['kL'] < -60 else -6)
        kat('barkP', F['rP'], -8); kat('lokiecP', F['lP']); kat('barkL', F['rL'], 8); kat('lokiecL', F['lL'])
    elif poza == 'kuca':   # pkt 8 (wzór 2026-11-13): przysiad na całych stopach, przedramiona na kolanach, dłonie lekko wyciągnięte do przodu (do ogniska), głowa trochę do gracza
        kat('kregoslup', -22); kat('glowa', 14, 0, -26)
        for st, s in (('P', -1), ('L', 1)): kat('biodro' + st, 128 + (5 if st == 'L' else 0), 0, s * 7); kat('kolano' + st, -166); kat('kostka' + st, 38 - (4 if st == 'L' else 0)); kat('bark' + st, 20, s * 4); kat('lokiec' + st, 72)
        for st in 'PL': J['nadgarstek' + st].rotation_euler = (0, math.radians(34), 0)
    elif poza == 'siekiera':
        kat('biodroP', 16); kat('kolanoP', -10); kat('biodroL', -14); kat('kolanoL', -12); kat('kostkaL', 6)
        if k == 0: kat('kregoslup', 10); kat('glowa', -6, 0, -30); kat('barkP', 192, -10); kat('lokiecP', 24); kat('barkL', 184, 14); kat('lokiecL', 30)   # zamach: dłonie za głową, siekierka nad kapeluszem (twarz odsłonięta)
        else: kat('kregoslup', -16); kat('glowa', 8, 0, -22); kat('barkP', 56, -4); kat('lokiecP', 20); kat('barkL', 60, 10); kat('lokiecL', 18)   # uderzenie: ostrze przy pniu na wysokości pasa
    bpy.context.view_layer.update()
    buty = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent in (J['kostkaP'], J['kostkaL'])]
    zmin = min((o.matrix_world @ v.co).z for o in buty for v in o.data.vertices)
    J['miednica'].location.z -= zmin / HARC_F - (0.5 if poza == 'biegnie' and k % 2 else 0.0)   # stopa na ziemi (w biegu klatki 1 i 3: lot)
    bpy.context.view_layer.update()


def siekierka(J):   # siekierka w bliższej dłoni (wisi w dół przy rękach opuszczonych; ostrze do tyłu, więc przy uderzeniu tnie w dół i w przód)
    przed = set(bpy.data.objects)
    rek = mat('trzonek', '#c89b62', 0.55, 0, szum=4.0, kolor2='#b0844f', bump=0.1); stal = mat('stal', '#a3abb3', 0.32, 0.75); ostrze = mat('ostrze', '#dfe4e8', 0.25, 0.85)
    walec('trzonek', 0.34, 0.28, 6.2, (0.2, -3.15, 9.45 - 2.6), m=rek, seg=16)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.45, -3.15, 3.75)); o = bpy.context.object; o.scale = (2.7, 0.7, 1.45); daj(o, stal); bevel(o, 0.2, 2)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-1.85, -3.15, 3.75)); o = bpy.context.object; o.scale = (0.4, 0.55, 2.2); daj(o, ostrze); bevel(o, 0.14, 2)
    nowe = list(set(bpy.data.objects) - przed)
    for ob in nowe: rodzic(ob, J['nadgarstekP'])
    return nowe


def harcerze():   # wszystkie sprite'y harcerzy: harcerz (a): siedzi, bieg 4 klatki, siekierka 2 klatki; harcerka (b): siedzi, bieg 4 klatki
    for war, nazwa in (('a', 'harcerz'), ('b', 'harcerka')):
        czysto(); swiatla_g(); s0 = bpy.context.scene; s0.cycles.samples = max(A.samples, 96); s0.world.node_tree.nodes['Background'].inputs[0].default_value = srgb('#e2d6c6')
        J = harcerz_buduj(war); J['skala'].scale = (HARC_F, HARC_F, HARC_F)
        przed = set(bpy.data.objects)   # pieniek do siedzenia (tylko w pozie „siedzi”)
        km = mat('kora_p', '#5e4330', 0.85, 0, szum=1.5, kolor2='#6e4f36'); kora_tekstura(km.node_tree, km.node_tree.nodes['Principled BSDF'], km.node_tree.nodes['Color Ramp'].outputs['Color'], 'bark_willow', 0.3, 0.7)
        sied = walec('pieniek', 2.1, 2.1, 7.4, (-0.6 * HARC_F, 0, 2.05 * HARC_F), m=km); sied.rotation_euler = (math.radians(90), 0, 0); sied.scale = (HARC_F, HARC_F, HARC_F)
        sl = mat_slojow('sloje_p', 2.0 * 0.95, 3.0, 'Z')
        for sy in (-1, 1): c = walec('czolo_p', 2.0, 2.0, 0.1, (-0.6 * HARC_F, sy * 3.72 * HARC_F, 2.05 * HARC_F), m=sl); c.rotation_euler = (math.radians(90), 0, 0); c.scale = (HARC_F, HARC_F, HARC_F)
        siedzisko = set(bpy.data.objects) - przed
        for o in siedzisko: o.hide_render = True
        topor = siekierka(J) if war == 'a' else []
        def ustaw(poza, k, plik):
            for o in topor: o.hide_render = poza != 'siekiera'
            for o in siedzisko: o.hide_render = poza != 'siedzi'
            harcerz_poza(J, poza, k)
            if poza == 'siekiera':
                g = [o for o in topor if o.data.materials[0].name == 'ostrze'][0]; c = g.matrix_world.translation; print('OSTRZE', plik, round(c.x, 2), round(c.z, 2))
            kamera((3.0 if poza == 'siekiera' else 0.5, 0, 23), 48 if poza == 'siekiera' else 40, 52, 5); render(plik, (0, 0, 0), 5)
        ustaw('siedzi', 0, nazwa + '_siedzi')
        for k in range(4): ustaw('biegnie', k, nazwa + '_biegnie_k%d' % k)
        if war == 'a':
            for k in range(2): ustaw('siekiera', k, nazwa + '_siekiera_k%d' % k)


def harcerz_kuca(plik='harcerz_kuca', px=5):   # pkt 8 listy projektantki (decyzja partnera 23.11): jeden harcerz kucający bokiem, w grze ten sam sprite odbity po drugiej stronie ogniska
    czysto(); swiatla_g(); s0 = bpy.context.scene; s0.cycles.samples = max(A.samples, 96); s0.world.node_tree.nodes['Background'].inputs[0].default_value = srgb('#e2d6c6')
    J = harcerz_buduj('c'); J['skala'].scale = (HARC_F, HARC_F, HARC_F); harcerz_poza(J, 'kuca')
    kamera((0.0, 0, 17), 50, 40, px); render(plik, (1.0 * HARC_F, 0, 0), px)


def ognisko(plik='ognisko', px=5):   # pkt 10.7: krąg kamieni i polana ustawione w stożek, popiół i węgielki (płomień rysuje gra)
    import random
    czysto(); swiatla_g(); random.seed(4646); s0 = bpy.context.scene; s0.cycles.samples = max(A.samples, 96); s0.world.node_tree.nodes['Background'].inputs[0].default_value = srgb('#e2d6c6')
    for i in range(11):   # kamienie: obłe, różne odcienie szarości i brązu
        a = math.tau * i / 11 + random.uniform(-0.12, 0.12); R = 8.2 + random.uniform(-0.4, 0.4); s = random.uniform(1.6, 2.3)
        m = mat('kamien%d' % i, random.choice(['#8d877d', '#7b766d', '#9a9286', '#6f6a63']), 0.8, 0, szum=1.2, kolor2=random.choice(['#6b665e', '#857c70']), bump=0.5)
        o = kula((R * math.cos(a), R * math.sin(a) * 0.9, s * 0.45), (s * random.uniform(1.0, 1.25), s * random.uniform(0.85, 1.05), s * random.uniform(0.6, 0.8)), m, 24); o.rotation_euler = (0, 0, a + random.uniform(-0.4, 0.4))
        tx = bpy.data.textures.new('k%d' % i, 'CLOUDS'); tx.noise_scale = 0.7; d = o.modifiers.new('d', 'DISPLACE'); d.texture = tx; d.strength = 0.35
    kula((0, 0, 0.1), (6.8, 6.2, 0.55), mat('popiol', '#4a4642', 0.95, 0, szum=3.0, kolor2='#2c2a28', bump=0.4), 32)   # popiół
    for i in range(14): a = random.uniform(0, math.tau); r = random.uniform(0.5, 5.0); kula((r * math.cos(a), r * math.sin(a), 0.5), (random.uniform(0.35, 0.7),) * 3, mat('wegiel%d' % i, '#1d1a18', 0.6), 10)
    kora = mat('kora_o', '#5a3f2b', 0.85, 0, szum=1.5, kolor2='#6e4f36'); nt = kora.node_tree; kora_tekstura(nt, nt.nodes['Principled BSDF'], nt.nodes['Color Ramp'].outputs['Color'], 'bark_willow', 0.5, 0.7)
    sl = mat_slojow('sloje_o', 0.65, 3.2, 'Z')
    def polano(A_, B_, r):
        A_, B_ = Vector(A_), Vector(B_); d = B_ - A_; o = walec('polano', r, r * 0.92, d.length, tuple((A_ + B_) / 2), seg=24, m=kora); o.rotation_euler = Vector((0, 0, 1)).rotation_difference(d).to_euler()
        for P_, n_ in ((A_, -d), (B_, d)):   # jasne czoła polan ze słojami
            c = walec('czolo', r * 0.9, r * 0.9, 0.12, tuple(P_ + n_.normalized() * 0.03), seg=24, m=sl); c.rotation_euler = Vector((0, 0, 1)).rotation_difference(n_).to_euler()
    for i in range(5):   # stożek z polan nad popiołem
        a = math.tau * i / 5 + 0.3; polano((5.0 * math.cos(a), 5.0 * math.sin(a), 0.6), (0.45 * math.cos(a), 0.45 * math.sin(a), 7.2), 0.72)
    polano((-6.8, -2.6, 0.8), (6.4, -3.6, 1.0), 0.85); polano((-5.0, 3.2, 0.8), (6.0, 2.0, 0.9), 0.8)   # dwa polana leżące na krzyż
    cien_pod(60, 44); cienie_slonca()
    kamera((3, 0, 5), 38, 22, px); render(plik, (0, 0, 0), px); wygas_brzeg(plik)


def stozek_vf(r, h, seg=6):   # źdźbło trawy jak w r_trawa: smukły stożek wzdłuż Z od podstawy w (0, 0, 0)
    V = [(math.cos(2 * math.pi * k / seg) * r, math.sin(2 * math.pi * k / seg) * r, 0) for k in range(seg)] + [(0, 0, h)]
    return V, [(k, (k + 1) % seg, seg) for k in range(seg)]


def wstega_vf(h, sz, zg, U=10):   # liść trzciny (pałki): płaska wstęga zwężająca się ku górze, wygina się łukiem w stronę +X (zg: kąt końca w ćwiartkach obrotu), płaszczyzna liścia w XZ
    V, F, Uf = [], [], []; x = z = 0.0
    for i in range(U + 1):
        u = i / U; th = zg * u * u * math.pi / 2; w = sz * 0.5 * (1 - u ** 1.6) + 0.03
        if i: x += math.sin(th) * h / U; z += math.cos(th) * h / U
        V += [(x - math.cos(th) * w, 0, z + math.sin(th) * w), (x + math.cos(th) * w, 0, z - math.sin(th) * w)]
    for i in range(U): a = 2 * i; F.append((a, a + 1, a + 3, a + 2)); Uf.append((i + 0.5) / U)
    return V, F, Uf


def lisc_lilii_vf(r, wciecie=0.42, seg=28):   # pływający liść lilii: płaski krąg z wcięciem do środka, brzeg lekko uniesiony; ściany: środek → brzeg (do koloru)
    V = [(0, 0, 0.05)]; F = []; Uf = []; a0 = wciecie / 2; n = seg
    for k in range(n + 1):
        a = a0 + (2 * math.pi - 2 * a0) * k / n; V += [(math.cos(a) * r * 0.62, math.sin(a) * r * 0.62, 0.08), (math.cos(a) * r, math.sin(a) * r, 0.22)]
    for k in range(n): a = 1 + 2 * k; F.append((0, a, a + 2)); Uf.append(0.3); F.append((a, a + 1, a + 3, a + 2)); Uf.append(0.85)
    return V, F, Uf


def lilia(zb, c, R=1.0, pak=False):   # grzybień (lilia wodna): białe płatki z różowymi końcami w trzech okółkach, zielone działki od spodu, złoty środek z pręcikami; pak: zamknięty pączek
    import random
    a = Vector((0, 0, 1)); r0 = Vector((1, 0, 0)); r1 = Vector((0, 1, 0))
    W = [(4, 4, 3.4, 1.7, 0.30, 0.04, '#5f8f3c', '#8fb45c', 0.12, 0.3), (9, 16, 3.5, 1.45, 0.38, 0.05, '#f4eef0', '#f6b9cc', 0.0, 0.28), (9, 38, 3.1, 1.3, 0.42, 0.03, '#fbf7f8', '#f9cddb', 0.5, 0.2), (7, 62, 2.4, 1.05, 0.45, -0.02, '#fffdfb', '#fbe0e8', 0.25, 0.12)]
    if pak: W = [(4, 72, 2.6, 1.6, 0.5, -0.14, '#5f8f3c', '#93b85e', 0.0, 0.2), (5, 80, 2.7, 1.4, 0.5, -0.16, '#f2e6ea', '#f3a9c0', 0.5, 0.1)]
    for (n, al, dl, sz, mi, wy, k0, k1, prz, odl) in W:
        PV, PF, PU = platek_vf(dl * R, sz * R, mi, wy); kol = [miesz_kol(lin(k0), lin(k1), u ** 1.3) for u in PU]
        for j in range(n):
            fi = 2 * math.pi * (j + prz) / n + random.uniform(-0.08, 0.08); rr = r0 * math.cos(fi) + r1 * math.sin(fi); al_ = math.radians(al + random.uniform(-4, 4))
            X = rr * math.cos(al_) + a * math.sin(al_); Z = -rr * math.sin(al_) + a * math.cos(al_); Y = Z.cross(X)
            zb.dodaj(PV, PF, Matrix.Translation(c + rr * odl * R) @ rama_m(X, Y, Z), kol)
    if pak: return
    KV, KF = kulka_vf(8, 5)
    zb.dodaj(KV, KF, Matrix.Translation(c + a * 0.35 * R) @ Matrix.Diagonal((0.85 * R, 0.85 * R, 0.4 * R, 1)), lin('#e8a51c'))   # złote dno kwiatu
    for k in range(30):   # pręciki: złote, gęsty wianuszek wokół środka
        fi = 2 * math.pi * k / 30 + random.uniform(-0.05, 0.05); rr = r0 * math.cos(fi) + r1 * math.sin(fi); q = c + a * random.uniform(0.9, 1.35) * R + rr * random.uniform(0.55, 0.85) * R
        NV, NF, _ = kolec_kaktusa(0.07 * R, (q - c).length); zb.dodaj(NV, NF, Matrix.Translation(c + rr * 0.25 * R) @ baza_od(q - c), lin('#f4c430'))
        zb.dodaj(KV, KF, Matrix.Translation(q) @ Matrix.Diagonal((0.17 * R, 0.17 * R, 0.17 * R, 1)), lin('#ffd84a', random.uniform(-0.1, 0.1)))


def kamyk(c, r, m, ziarno, zan=0.0):   # obły kamyk jak r_kamien (kula z łagodnym szumem); zan: część schowana w ziemi albo w wodzie
    o = kula((c[0], c[1], c[2] + r * 0.62 * (0.55 - zan)), (r * 1.2, r, r * 0.62), m, 32); tx = bpy.data.textures.new('kamyk%d' % ziarno, 'CLOUDS'); tx.noise_scale = 0.6
    pu = pusty('kz%d' % ziarno, (ziarno * 7.3, ziarno * 3.1, ziarno * 5.7)); d = o.modifiers.new('ksztalt', 'DISPLACE'); d.texture = tx; d.strength = r * 0.18; d.mid_level = 0.5; d.texture_coords = 'OBJECT'; d.texture_coords_object = pu
    o.rotation_euler = (0, 0, math.radians(ziarno * 37)); return o


def jeziorko(plik='jeziorko', px=3):   # pkt 10.5: po reklamie bobrów „specjalna roślina otoczona światłami: trzcina i małe jeziorko” (poziom 1, 5 minut); wyjątkowy prezent, szersze niż wysokie
    import random
    czysto(); swiatla(); random.seed(1105); s0 = bpy.context.scene; s0.cycles.samples = max(A.samples, 128)
    RX, RY, B = 24.0, 30.0, 7.0   # tafla głęboka w osi Y: z kamery 12° nad ziemią widać ją jako owal ok. 4 : 1 (jak grządka)
    obrys = lambda a: 1 + 0.05 * math.sin(3 * a + 0.7) + 0.03 * math.sin(5 * a + 2.1) + 0.018 * math.sin(9 * a + 0.3)   # nieregularny brzeg, nie idealna elipsa
    S = 180; V = [(0, 0, -0.3)] + [(RX * obrys(a) * math.cos(a), RY * obrys(a) * math.sin(a), -0.3) for a in (2 * math.pi * k / S for k in range(S))]
    me = bpy.data.meshes.new('woda'); me.from_pydata(V, [], [(0, 1 + k, 1 + (k + 1) % S) for k in range(S)]); me.update(); woda = bpy.data.objects.new('woda', me); s0.collection.objects.link(woda)
    wm = bpy.data.materials.new('woda'); wm.use_nodes = True; nt = wm.node_tree; b = nt.nodes['Principled BSDF']; woda.data.materials.append(wm)
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / RX, 1 / RY, 0); nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    dl_ = nt.nodes.new('ShaderNodeVectorMath'); dl_.operation = 'LENGTH'; nt.links.new(mp.outputs['Vector'], dl_.inputs[0])
    rp = nt.nodes.new('ShaderNodeValToRGB'); el = rp.color_ramp.elements; el[0].position, el[1].position = 0.0, 1.0; el[0].color = srgb('#16627a'); el[1].color = srgb('#6fae95')   # głęboki środek, płytki zielonkawy brzeg
    e2 = el.new(0.62); e2.color = srgb('#2a7d8c'); nt.links.new(dl_.outputs['Value'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.05; b.inputs['IOR'].default_value = 1.33
    ns = nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 0.22; ns.inputs['Detail'].default_value = 3; nt.links.new(tc.outputs['Object'], ns.inputs['Vector'])
    bn = nt.nodes.new('ShaderNodeBump'); bn.inputs['Strength'].default_value = 0.18; bn.inputs['Distance'].default_value = 0.2; nt.links.new(ns.outputs['Fac'], bn.inputs['Height']); nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])   # drobne fale: odbicie nieba się łamie
    M, S2 = 16, 180; V, F, C, Sv = [], [], [], []   # brzeg: pierścień od dna pod wodą przez wał z błotem do trawy, kolor w wierzchołkach
    TR = ['#5b9a3a', '#67a844', '#4f8d34', '#74b24c', '#5f9e3e']
    for j in range(M + 1):
        s = j / M; sm = lambda a_, b_, x: max(0.0, min(1.0, (x - a_) / (b_ - a_))) ** 2 * (3 - 2 * max(0.0, min(1.0, (x - a_) / (b_ - a_))))
        for k in range(S2):
            a = 2 * math.pi * k / S2; o_ = obrys(a); sz = B * (0.75 + 0.25 * math.sin(4 * a + 1.3) + 0.15 * math.sin(7 * a))
            rx, ry = RX * o_ - 1.2 + s * (sz + 1.2), RY * o_ - 1.2 + s * (sz + 1.2)
            z = -0.7 + 2.0 * sm(0.0, 0.3, s) - 1.3 * sm(0.42, 1.0, s) + (random.uniform(-0.12, 0.12) if 0 < j < M else 0.0)
            V.append((rx * math.cos(a), ry * math.sin(a), z)); Sv.append(s)
            bl = miesz_kol(lin('#3f2f22'), lin('#6e5a3a'), sm(0.08, 0.3, s)); tr = lin(random.choice(TR), random.uniform(-0.08, 0.08)); C.append(miesz_kol(bl, tr, sm(0.24, 0.42, s)))
    for j in range(M):
        for k in range(S2): a = j * S2 + k; b_ = j * S2 + (k + 1) % S2; F.append((a, b_, b_ + S2, a + S2))
    mb = mat_atr('brzeg', 0.8, sheen=0.3, bump=0.15); nt = mb.node_tree; at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'skraj'   # skraj brzegu łagodnie przezroczysty: w grze zlewa się z trawą poziomu 1 (bez twardej krawędzi naklejki)
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.72; mr.inputs['From Max'].default_value = 1.0; mr.inputs['To Min'].default_value = 1.0; mr.inputs['To Max'].default_value = 0.0
    nt.links.new(at.outputs['Fac'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], nt.nodes['Principled BSDF'].inputs['Alpha'])
    o = siatka_v('brzeg', V, F, C, mb); sk_ = o.data.attributes.new('skraj', 'FLOAT', 'POINT')
    for i, v in enumerate(Sv): sk_.data[i].value = v
    def na_brzegu(a, s):   # punkt na brzegu: kąt a, s od wody (0) do skraju (1)
        o_ = obrys(a); sz = B * (0.75 + 0.25 * math.sin(4 * a + 1.3) + 0.15 * math.sin(7 * a)); r_ = lambda R_: R_ * o_ - 1.2 + s * (sz + 1.2)
        sm = lambda a_, b_, x: max(0.0, min(1.0, (x - a_) / (b_ - a_))) ** 2 * (3 - 2 * max(0.0, min(1.0, (x - a_) / (b_ - a_))))
        return Vector((r_(RX) * math.cos(a), r_(RY) * math.sin(a), -0.7 + 2.0 * sm(0.0, 0.3, s) - 1.3 * sm(0.42, 1.0, s)))
    tr = Zbior(); SV, SF = stozek_vf(1.0, 1.0)
    for k in range(70):   # kępki trawy wokół (z przodu niższe, żeby nie zasłaniały wody), gęściej z boków i z tyłu
        a = random.uniform(0, 2 * math.pi); s = random.uniform(0.38, 0.92); p = na_brzegu(a, s); przod = max(0.0, -math.sin(a))
        if 1.25 < a % (2 * math.pi) < 1.95: continue   # z tyłu po prawej rośnie trzcina
        for q in range(random.randint(5, 9)):
            h = random.uniform(3.0, 8.5) * (1 - 0.55 * przod); kl = math.radians(random.uniform(-28, 28)); ky = math.radians(random.uniform(-15, 15)); r = random.uniform(0.45, 0.62)
            M_ = Matrix.Translation(p + Vector((random.uniform(-1.2, 1.2), random.uniform(-1.0, 1.0), -0.2))) @ Matrix.Rotation(kl, 4, 'Y') @ Matrix.Rotation(ky, 4, 'X') @ Matrix.Diagonal((r, r, h, 1))
            tr.dodaj(SV, SF, M_, [lin(random.choice(['#4f9a3c', '#5ea844', '#6fb84e', '#86c860']), random.uniform(-0.1, 0.06))] * len(SF))
    tr.obiekt('trawa', mat_atr('trawa_j', 0.7, sheen=0.4))
    skala = mat('skala', '#8d8a82', 0.85, 0, szum=1.6, kolor2='#6c6a64', bump=0.8); mokra = mat('skala_m', '#6f6c66', 0.35, 0, szum=1.6, kolor2='#55534e', bump=0.6)
    KAM = [(-0.62 * math.pi, 0.45, 3.0, 0), (-0.69 * math.pi, 0.75, 2.0, 0), (-0.55 * math.pi, 0.05, 1.7, 1), (-0.32 * math.pi, 0.3, 2.5, 0), (-0.27 * math.pi, 0.02, 1.5, 1), (0.95 * math.pi, 0.35, 2.4, 0),
           (0.82 * math.pi, 0.5, 1.6, 0), (0.08 * math.pi, 0.25, 1.9, 0), (-0.1 * math.pi, 0.55, 1.3, 0), (0.62 * math.pi, 0.4, 2.2, 0)]   # kąt, miejsce na brzegu, promień, czy mokry (do połowy w wodzie)
    for i, (a, s, r, mk) in enumerate(KAM): p = na_brzegu(a, s); kamyk((p.x, p.y, max(p.z, -0.3)), r, mokra if mk else skala, i + 1, 0.35 if mk else 0.1)
    mech = mat('mech', '#5e9a3a', 0.9, 0, sheen=0.6, szum=0.25, kolor2='#7db84a', bump=0.6)
    for (i, dx, dz, rr) in [(0, -0.6, 1.1, 1.9), (3, 0.4, 0.9, 1.4), (5, -0.3, 0.9, 1.5)]:   # mech na trzech kamieniach (jak r_kamien)
        a, s, r, mk = KAM[i]; p = na_brzegu(a, s); m2 = korona((p.x + dx, p.y - 0.4, max(p.z, -0.3) + r * 0.62 * 0.9 + dz * 0.3), rr, mech, 700 + i); m2.scale = (1.2, 0.9, 0.42)
    lz = Zbior()   # trzcina z tyłu po prawej: liście (wstęgi) i pałki wodne z brązowymi kolbami
    TC = Vector((15.5, 21.0, 0)); lodyga_k = ['#5d8f3a', '#6c9c42']
    for k in range(34):
        x = TC.x + random.gauss(0, 3.4); y = TC.y + random.gauss(0, 2.6); h = random.uniform(15, 30) * (1 - 0.25 * abs(x - TC.x) / 8); zg = random.uniform(0.15, 0.55) * random.choice((-1, 1))
        WV, WF, WU = wstega_vf(h, random.uniform(0.9, 1.25), zg); kol = [miesz_kol(lin(random.choice(lodyga_k)), lin(random.choice(['#8fc05a', '#a6c866', '#b9c96e'])), u ** 1.4) for u in WU]
        lz.dodaj(WV, WF, Matrix.Translation((x, y, -0.4)) @ Matrix.Rotation(math.radians(random.uniform(-35, 35)), 4, 'Z'), kol)
    PALKI = [(13.0, 19.5, 27.0, -4), (16.5, 22.5, 31.5, 3), (18.8, 18.5, 24.0, 7), (14.6, 24.0, 29.0, -2), (20.5, 22.0, 21.5, 10), (11.2, 22.5, 22.5, -8)]   # x, y, wysokość, pochylenie
    kolba = mat('kolba', '#5e341a', 0.75, 0, sheen=0.8, szum=6.0, kolor2='#74431f', bump=0.35); kolba.node_tree.nodes['Principled BSDF'].inputs['Sheen Tint'].default_value = srgb('#c99a6a')   # aksamitna kolba pałki wodnej
    for (x, y, h, kat) in PALKI:
        d = Vector((math.sin(math.radians(kat)), 0, math.cos(math.radians(kat)))); SV2, SF2 = stozek_vf(0.32, h + 3.0, 8)
        lz.dodaj(SV2, SF2, Matrix.Translation((x, y, -0.4)) @ baza_od(d), [lin('#6a9a40')] * len(SF2))
        o = kula(tuple(Vector((x, y, -0.4)) + d * (h - 2.6)), (0.95, 0.95, 3.0), kolba, 24); o.rotation_euler = (0, math.radians(kat), 0)
    lz.obiekt('trzcina', mat_atr('trzcina', 0.6, sheen=0.4))
    lw = Zbior(); kw = Zbior()   # liście lilii wodnej na tafli, kwiat i pączek
    LL = [(-8.5, -13.0, 3.6, 20), (-14.5, -1.0, 3.0, 150), (-3.0, 7.5, 2.6, 250), (5.0, -17.0, 2.4, 95), (10.5, 3.0, 2.2, 205), (-12.5, 14.0, 2.0, 15), (-1.5, -21.0, 2.1, 300)]
    for (x, y, r, rot) in LL:
        LV, LF, LU = lisc_lilii_vf(r); kol = [miesz_kol(lin('#3c7d34', random.uniform(-0.1, 0.05)), lin('#5fae4a'), u) for u in LU]
        lw.dodaj(LV, LF, Matrix.Translation((x, y, -0.32)) @ Matrix.Rotation(math.radians(rot), 4, 'Z'), kol)
    lw.obiekt('liscie_lilii', mat_atr('liscie_lilii', 0.35, sheen=0.2))
    lilia(kw, Vector((-8.5, -13.0, -0.1)), 1.4); lilia(kw, Vector((5.0, -17.0, -0.1)), 1.0, pak=True)
    mk = mat_atr('kwiat_lilii', 0.45, sheen=0.5); nt = mk.node_tree; bk = nt.nodes['Principled BSDF']   # lekka poświata płatków (magiczny prezent, jak kwiaty kaktusa)
    nt.links.new(nt.nodes['Color Attribute'].outputs['Color'], bk.inputs['Emission Color']); bk.inputs['Emission Strength'].default_value = 0.15
    kw.obiekt('kwiaty', mk)
    kn = Zbior(); KV, KF = kulka_vf(8, 5)   # knieć błotna przy brzegu po lewej: błyszczące, okrągłe liście i żółte kwiaty (kolor prezentu na tle zieleni)
    for (a, s, n) in [(0.86 * math.pi, 0.3, 4), (-0.76 * math.pi, 0.35, 3), (-0.42 * math.pi, 0.4, 2)]:
        p0 = na_brzegu(a, s)
        for q in range(n):
            c = p0 + Vector((random.uniform(-2.2, 2.2), random.uniform(-1.5, 1.5), 0)); h = random.uniform(2.2, 4.2)
            for l in range(3):
                LV, LF, LU = lisc_lilii_vf(random.uniform(1.0, 1.4), 0.5, 18); kol = [miesz_kol(lin('#2f6f2a'), lin('#4c9a3a'), u) for u in LU]
                kn.dodaj(LV, LF, Matrix.Translation(c + Vector((0, 0, h * random.uniform(0.25, 0.55)))) @ Matrix.Rotation(math.radians(random.uniform(0, 360)), 4, 'Z') @ Matrix.Rotation(math.radians(random.uniform(15, 40)), 4, 'X'), kol)
            SV2, SF2 = stozek_vf(0.16, h, 6); kn.dodaj(SV2, SF2, Matrix.Translation(c), [lin('#4f8a34')] * len(SF2)); f = c + Vector((0, -0.3, h))
            PV, PF, PU = platek_vf(1.25, 1.05, 0.45, 0.05, 6, 3); kol = [miesz_kol(lin('#e9a90c'), lin('#ffd93a'), u) for u in PU]
            for j in range(5):
                fi = 2 * math.pi * j / 5 + random.uniform(-0.1, 0.1); rr = Vector((math.cos(fi), math.sin(fi), 0)); al_ = math.radians(32); ax = Vector((0.0, -0.45, 0.9)).normalized()
                X = (rr - ax * ax.dot(rr)).normalized() * math.cos(al_) + ax * math.sin(al_); Z = (ax * math.cos(al_) - (rr - ax * ax.dot(rr)).normalized() * math.sin(al_)); Y = Z.cross(X)
                kn.dodaj(PV, PF, Matrix.Translation(f + X * 0.15) @ rama_m(X, Y, Z), kol)
            kn.dodaj(KV, KF, Matrix.Translation(f + Vector((0, -0.25, 0.2))) @ Matrix.Diagonal((0.42, 0.42, 0.3, 1)), lin('#d8900a'))
    kn.obiekt('kniec', mat_atr('kniec', 0.35, sheen=0.3))
    isk = emisja(mat('iskra', '#fffbe6', 0.4), '#fff4c2', 4.0)
    for (x, z, s) in [(-27, 13, 0.75), (25, 30, 0.7), (-6, 22, 0.6), (31, 10, 0.65), (-33, 4, 0.55), (6, 34, 0.6), (-17, 27, 0.5)]: kula((x, -40, z), (s, s, s), isk, 10)
    Y0 = -(RY * obrys(-math.pi / 2) + B * (0.75 + 0.25 * math.sin(-2 * math.pi + 1.3) + 0.15 * math.sin(-3.5 * math.pi)))   # przedni skraj brzegu: kotwica (gra stawia podstawę obrazka w punkcie miejsca, jak u roślin)
    kamera((0, 0, 14.5), 78, 54, px); render(plik, (0, Y0, 0), px)


def nosiciele():
    czysto(); swiatla()   # ptak (sikorka) z boku, dziobem w prawo; skrzydło osobno
    pios = mat('piora', '#6b7d8c', 0.6, 0, sheen=0.5, szum=1.2, kolor2='#5a6b78'); brz = mat('brzuch', '#f2c84b', 0.6, 0, sheen=0.4)
    kula((0, 0, 0), (7, 5, 5.2), pios); kula((1.5, -2.2, -1.2), (5, 3, 3.6), brz); kula((6.5, 0, 3.2), (3.6, 3.4, 3.4), mat('glowa', '#2b3440', 0.5))
    kula((7.6, -2.4, 3.0), (1.6, 1.0, 1.4), mat('policzek', '#f4f1ea', 0.6)); kula((8.4, -2.7, 4.0), (0.7, 0.5, 0.7), mat('oko', '#0b0b0b', 0.15))
    o = walec('dziob', 1.0, 0.05, 3.0, (10.6, 0, 3.0), rot=(0, math.radians(90), 0), m=mat('dziob', '#3a3a3a', 0.4))
    o = walec('ogon', 2.6, 0.6, 7, (-8.5, 0, 1.2), rot=(0, math.radians(-75), 0), m=pios); o.scale = (1, 0.35, 1)
    kamera((0, 0, 1), 26, 16, 4); render('ptak', (0, 0, 0), 4)
    czysto(); swiatla(); sk = mat('skrzydlo', '#56687a', 0.6, 0, sheen=0.5, szum=1.5, kolor2='#465665')
    o = kula((-4, 0, 0), (5.2, 1.2, 2.4), sk); o.rotation_euler = (0, math.radians(-12), 0)
    for k in range(4): kula((-8.5 + k * 1.4, -0.6, -1.0 - k * 0.2), (2.0, 0.8, 0.9), mat('lotka%d' % k, '#3f4d5a', 0.6), 16)
    kamera((-4, 0, 0), 16, 8, 4); render('ptak_skrzydlo', (0, 0, 0), 4)
    czysto(); swiatla()   # pszczoła z boku, głową w prawo
    czarny = mat('czarny', '#1c1712', 0.55, 0, sheen=0.8)
    pas = mat('paski', '#f2b21c', 0.55, 0, sheen=0.8); nt = pas.node_tree; b = nt.nodes['Principled BSDF']   # r2: jedno ciało w paski (r1: osobne kule wyglądały jak plasterki)
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'; wv.inputs['Scale'].default_value = 0.55; wv.inputs['Distortion'].default_value = 0
    rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.interpolation = 'CONSTANT'; rp.color_ramp.elements[0].color = srgb('#1c1712'); rp.color_ramp.elements[1].position = 0.5; rp.color_ramp.elements[1].color = srgb('#f2b21c')
    nt.links.new(wv.outputs['Fac'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], b.inputs['Base Color'])
    kula((-0.8, 0, 0), (4.6, 2.9, 2.9), pas, 48)
    kula((-5.2, 0, -0.3), (1.0, 1.0, 1.0), czarny, 16); kula((3.6, 0, 0.3), (1.9, 2.2, 2.2), czarny, 24); kula((4.4, -1.8, 0.9), (0.6, 0.4, 0.6), mat('oko', '#050505', 0.1), 12)
    kamera((0, 0, 0), 14, 10, 6); render('pszczola', (0, 0, 0), 6)
    czysto(); swiatla(); sk = mat('skrzydlo_p', '#eef6ff', 0.15, 0); sk.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.55
    o = kula((0, 0, 3), (2.6, 0.3, 3.4), sk); o.rotation_euler = (0, math.radians(-20), 0)
    kamera((0, 0, 3), 8, 9, 6); render('pszczola_skrzydlo', (0, 0, 0), 6)


def ptak_front():   # p0.9c (projektantka: „leci bokiem, a miałby lecieć frontem … zamachać skrzydłami, upuścić nasionko i polecieć do tyłu do lasu”): sikorka od przodu i od tyłu, skrzydło osobno
    for widok in ('przod', 'tyl'):
        czysto(); swiatla()
        zol = mat('brzuch', '#f2c84b', 0.6, 0, sheen=0.4); czar = mat('czarny', '#1f242b', 0.5, 0, sheen=0.3); biel = mat('policzek', '#f4f1ea', 0.6)
        grzb = mat('grzbiet', '#7c8f5a', 0.6, 0, sheen=0.4, szum=1.2, kolor2='#6b7d4c'); ogon = mat('ogon', '#56687a', 0.6, 0, sheen=0.4)
        if widok == 'przod':
            kula((0, 0, 0), (5.6, 5, 6.2), zol, 48)                                   # brzuszek (żółty) do kamery
            kula((0, -4.35, -0.3), (1.05, 0.9, 5.4), czar, 32)                        # czarny pasek przez brzuszek (r2: ciągły, na powierzchni)
            kula((0, -0.5, 7.0), (4.2, 4.0, 3.9), czar, 48)                           # głowa
            for s in (-1, 1):
                kula((s * 2.4, -2.4, 6.4), (1.6, 1.0, 1.4), biel, 24)                 # białe policzki
                kula((s * 1.5, -3.55, 8.1), (0.95, 0.5, 0.95), mat('obwodka%d' % s, '#5a5f66', 0.4), 16)   # r2: jaśniejsza obwódka, żeby oko było widać na czarnej głowie
                kula((s * 1.5, -3.85, 8.1), (0.68, 0.4, 0.68), mat('oko%d' % s, '#0b0b0b', 0.12), 16)
                kula((s * 1.3, -4.15, 8.35), (0.3, 0.15, 0.3), emisja(mat('blask%d' % s, '#ffffff', 0.2), '#ffffff', 1.5), 8)
                walec('noga', 0.35, 0.3, 2.2, (s * 1.6, -1, -6.6), m=mat('noga%d' % s, '#7a6e66', 0.6))
            walec('dziob', 0.8, 0.05, 2.6, (0, -4.9, 7.0), rot=(math.radians(90), 0, 0), m=mat('dziob', '#7a7a7a', 0.4))   # r2: jaśniejszy, widać go na tle głowy
        else:
            kula((0, 0, 0), (5.6, 5, 6.2), grzb, 48)                                  # grzbiet (oliwkowy)
            kula((0, 0.5, 7.0), (4.2, 4.0, 3.9), czar, 48)
            for s in (-1, 1): o = kula((s * 4.2, -1.5, 0.8), (2.2, 2.6, 4.6), mat('pokrywy%d' % s, '#5f7286', 0.6, 0, sheen=0.4), 32)   # r2: złożone skrzydła po bokach grzbietu (bez białej plamki: wyglądała jak oko)
            kula((0, -3.3, 5.0), (1.9, 0.7, 1.3), mat('kark', '#f4f1ea', 0.6), 20)   # p0.9j: biała plamka na karku (jak u bogatki): od razu widać tył głowy
            for s in (-1, 1): kula((s * 4.6, -3.0, 2.4), (1.4, 0.4, 0.45), mat('pasek_s%d' % s, '#e9e7dc', 0.6), 12)   # jasne paski na skrzydłach
            o = walec('ogon', 2.2, 1.0, 5, (0, -2.2, -7.2), rot=(math.radians(-12), 0, 0), m=ogon); o.scale = (1, 0.25, 1)
        kamera((0, 0, 1), 20, 22, 4); render('ptak_' + widok, (0, 0, 0), 4)
    czysto(); swiatla()   # skrzydło od przodu: od barku (x = 0) w prawo, lotki ciemniejsze, biały pasek
    sk = mat('skrzydlo', '#5f7286', 0.6, 0, sheen=0.5, szum=1.5, kolor2='#4f6173')
    o = kula((5.5, 0, 0), (6, 1.3, 2.6), sk, 32); o.rotation_euler = (0, math.radians(8), 0)
    kula((6, -0.9, 1.6), (4.4, 0.5, 0.35), mat('pasek', '#e9e7dc', 0.6), 16)   # r2: cienki pasek przy górnej krawędzi
    for k in range(5): kula((8 + k * 1.3, -0.4, -1.6 + k * 0.25), (2.2, 0.7, 0.9), mat('lotka%d' % k, '#3e4d5c', 0.6), 16)
    kamera((7, 0, 0), 18, 9, 4); render('ptak_skrzydlo_f', (0, 0, 0), 4)


def motyl():   # p0.9e (wiadomość w sesji 6.11: „Dodaj również motylka w grze. Ma być zaskoczeniem gdzie można go znaleźć ale równiecześnie ma być to wyraziste i zauważalne”)
    # Rusałka pawik (Aglais io, częsta na skrajach polskich lasów): rdzawe skrzydła z „pawimi oczkami”, najbardziej wyrazisty motyl w naszym lesie.
    # Widok z góry na rozłożone skrzydła (płaszczyzna XZ, twarzą do kamery); prawa para skrzydeł osobno, od tułowia (x = 0) w prawo: gra odbija ją na lewo
    # i macha skalą w poziomie; tułów z czułkami osobno, rysowany na skrzydłach.
    czysto(); swiatla()
    rdza = mat('rdza', '#c0361f', 0.5, 0, sheen=0.7, szum=1.6, kolor2='#a82c1b'); brzeg = mat('brzeg', '#3b261a', 0.55, 0, sheen=0.6)
    nasada = mat('nasada', '#6e2a1c', 0.55, 0, sheen=0.6); ochra = mat('ochra', '#ecc85e', 0.45, 0, sheen=0.4); krem = mat('krem', '#efe2c0', 0.5, 0, sheen=0.3)
    czarny = mat('czarny_m', '#16131b', 0.4, 0, sheen=0.5); niebo = emisja(mat('niebieski', '#7fb2f0', 0.3, 0, sheen=0.6), '#7fb2f0', 0.25)
    fiolet = mat('fiolet', '#7d3b4a', 0.45, 0, sheen=0.5); szary = mat('szary', '#9a958f', 0.55, 0, sheen=0.5); bialy = emisja(mat('bialy_m', '#ffffff', 0.3), '#ffffff', 0.6)
    def plat(cx, cz, sx, sz, rot, m, y, seg=48):   # płaska elipsa w płaszczyźnie XZ; mniejsze y = bliżej kamery (wyżej w stosie)
        o = kula((cx, y, cz), (sx, 0.22, sz), m, seg); o.rotation_euler = (0, math.radians(rot), 0); return o
    # przednie skrzydło (w górę i w prawo) i tylne (w dół, zaokrąglone): ciemny brzeg pod spodem, rdza na wierzchu, ciemniejsza nasada przy tułowiu
    plat(10.6, 6.4, 11.6, 6.9, -27, brzeg, 0.5); plat(10.1, 6.0, 10.6, 6.0, -27, rdza, 0.2)
    plat(8.2, -5.6, 8.6, 6.8, 38, brzeg, 0.55); plat(7.8, -5.3, 7.6, 5.9, 38, rdza, 0.25)
    plat(3.4, 2.2, 4.0, 3.0, -20, nasada, -0.05, 32); plat(3.2, -2.6, 3.6, 3.2, 30, nasada, -0.05, 32)
    # pawie oko na przednim skrzydle (przy wierzchołku): ochrowa obwódka, fiolet, czarny środek z niebieskimi plamkami, biały błysk
    plat(14.3, 9.5, 4.3, 3.5, -27, ochra, -0.35, 40); plat(14.4, 9.5, 3.4, 2.7, -27, fiolet, -0.6, 40); plat(14.6, 9.4, 2.4, 1.9, -27, czarny, -0.85, 32)
    for (x, z, r) in [(13.8, 9.9, 0.75), (15.1, 8.9, 0.85), (15.4, 10.0, 0.55)]: plat(x, z, r, r * 0.85, 0, niebo, -1.1, 20)
    plat(14.2, 10.4, 0.45, 0.35, 0, bialy, -1.3, 16)
    # przednia krawędź: czarne i kremowe kreski (jak u pawika)
    for k, (x, z) in enumerate([(4.4, 8.44), (6.88, 10.15), (9.59, 11.43), (12.53, 12.25)]): plat(x, z, 1.7, 0.75, 63, czarny if k % 2 == 0 else krem, -0.4, 20)   # w poprzek krawędzi (r2: większe, r1 wyglądały jak kropki)
    # oko na tylnym skrzydle: szara obwódka, czarny środek, niebieskie plamki
    plat(10.2, -8.0, 3.6, 3.1, 38, szary, -0.35, 40); plat(10.3, -8.0, 2.8, 2.4, 38, czarny, -0.6, 32)
    for (x, z, r) in [(9.7, -7.4, 0.6), (10.9, -8.5, 0.7), (10.1, -8.9, 0.45)]: plat(x, z, r, r * 0.85, 0, niebo, -0.85, 20)
    kamera((10, 0, 0.7), 24, 30, 4); render('motyl_skrzydlo', (0, 0, 0), 4)
    czysto(); swiatla()   # tułów: owłosiony, ciemnobrązowy; głowa z oczami i dwoma czułkami z buławkami
    wlos = mat('wlos', '#3a2619', 0.85, 0, sheen=0.25, szum=3.0, kolor2='#24170f')   # r2: ciemnobrązowy (r1 z mocnym połyskiem wyszedł szary)
    kula((0, -0.6, 1.0), (1.9, 1.6, 3.4), wlos, 32); kula((0, -0.4, -5.2), (1.35, 1.2, 4.6), wlos, 32); kula((0, -0.8, 5.0), (1.5, 1.4, 1.4), wlos, 24)
    for s in (-1, 1):
        kula((s * 1.05, -1.9, 5.4), (0.6, 0.45, 0.6), mat('oko_m%d' % s, '#0d0b0e', 0.15), 16)
        o = walec('czulek', 0.18, 0.14, 7.5, (s * 1.9, -0.8, 9.4), rot=(0, math.radians(s * 24), 0), m=mat('czulek%d' % s, '#2a211c', 0.5))
        kula((s * 3.45, -0.8, 12.85), (0.5, 0.5, 0.75), mat('bulawka%d' % s, '#efe2c0', 0.5), 12)
    kamera((0, 0, 2), 12, 26, 4); render('motyl_cialo', (0, 0, 0), 4)


def jez():   # M7e (projektantka 9.11: „Jeż ma wyglądać przyjaźnie. Okrąglutki. Malutkie nóżki. Ten, który mamy, to jakby polował”; wzór wzór, tylko jako wzór):
    # okrągłe ciało, kopuła gęstych kolców położonych do tyłu (ciemna nasada, jasny koniec), karmelowy pyszczek z jaśniejszym policzkiem, krótki nosek, duże oko z błyskiem,
    # zaokrąglone uszko z różowym środkiem, malutkie łapki pod brzuchem, jabłko na grzbiecie (p0.14: projektantka chciała jeża z jabłuszkiem)
    import random
    czysto(); swiatla(); random.seed(911)
    futro = mat('jez_futro', '#6e5038', 0.85, 0, sheen=0.7, szum=2.5, kolor2='#5c412c'); kol = mat('kolce', '#4a3322', 0.6, 0, sheen=0.35, szum=1.4, kolor2='#5e4430')
    koniec = mat('kolce_koniec', '#dcc7a2', 0.6, 0, sheen=0.3); ciemny = mat('kolce_czubek', '#3a281b', 0.6)
    kula((0, 0, 9.6), (12.4, 9.4, 9.6), futro, 48); kula((1.5, -0.4, 5.2), (10.5, 8.6, 5.0), mat('jez_brzuch', '#b48d6a', 0.85, 0, sheen=0.6), 32)
    for k in range(1100):
        u = random.uniform(-0.99, 0.56); v = random.uniform(-0.35, math.pi + 0.35)   # u: wzdłuż ciała (−tył, +przód), v: dookoła przez grzbiet
        nx, ny, nz = u, math.cos(v) * math.sqrt(1 - u * u), math.sin(v) * math.sqrt(1 - u * u)
        if nz < -0.3 or (u > 0.35 and nz < 0.35): continue   # boki do połowy wysokości, przy głowie tylko czubek
        c = (nx * 12.0, ny * 9.0, 9.6 + nz * 9.2); d = (Vector((nx, ny, nz)) * 0.8 + Vector((-0.6, 0, 0.08))).normalized(); dl = random.uniform(3.0, 4.2)   # położone do tyłu: gładka, przyjazna sylwetka
        bpy.ops.mesh.primitive_cone_add(vertices=7, radius1=1.0, radius2=0.08, depth=dl, location=(c[0] + d.x * dl / 2, c[1] + d.y * dl / 2, c[2] + d.z * dl / 2))
        o = bpy.context.object; o.rotation_euler = Vector((0, 0, 1)).rotation_difference(d).to_euler(); daj(o, kol)
        if k % 3 != 2:   # jasny pas przy końcu i ciemny czubek (kolce pasiaste jak na wzorze)
            t = dl * 0.42; bpy.ops.mesh.primitive_cone_add(vertices=7, radius1=0.5, radius2=0.06, depth=t, location=(c[0] + d.x * (dl - t / 2 + 0.05), c[1] + d.y * (dl - t / 2 + 0.05), c[2] + d.z * (dl - t / 2 + 0.05)))
            o = bpy.context.object; o.rotation_euler = Vector((0, 0, 1)).rotation_difference(d).to_euler(); daj(o, koniec if k % 3 == 0 else ciemny)
    twarz = mat('pysk', '#c99c70', 0.75, 0, sheen=0.7, szum=2.0, kolor2='#b9895f'); jasna = mat('policzek', '#ead2ae', 0.75, 0, sheen=0.6)
    kula((10.2, 0, 8.4), (6.4, 6.0, 5.8), twarz, 40); kula((12.8, -2.4, 6.6), (3.8, 2.6, 2.7), jasna, 24)   # głowa i jaśniejszy policzek
    kula((15.9, 0, 6.8), (3.4, 2.6, 2.4), twarz, 32); kula((18.6, 0, 7.1), (1.35, 1.25, 1.15), mat('nos', '#151012', 0.12), 16)   # krótki, zaokrąglony pyszczek
    kula((19.0, -0.7, 7.6), (0.4, 0.28, 0.35), emisja(mat('blask_nos', '#ffffff', 0.2), '#ffffff', 0.8), 8)
    kula((13.4, -4.6, 9.6), (1.35, 0.75, 1.45), mat('oko_j', '#0d0b0c', 0.12), 20); kula((13.1, -5.2, 10.2), (0.5, 0.25, 0.5), emisja(mat('blask_j', '#ffffff', 0.2), '#ffffff', 1.4), 8)   # duże, okrągłe oko z błyskiem
    kula((9.6, -3.8, 13.4), (1.9, 0.9, 2.0), mat('ucho_j', '#b98a66', 0.7), 20); kula((9.8, -4.5, 13.4), (1.15, 0.35, 1.25), mat('ucho_w', '#d99c98', 0.6), 16)   # uszko z różowym środkiem
    lp = mat('lapka', '#4a3020', 0.7)
    for (x, y) in ((-6.5, -4.2), (7.0, -4.4), (-5.5, 4.2), (8.0, 4.4)): kula((x, y, 1.0), (2.0, 1.6, 1.3), lp, 16)   # malutkie łapki pod brzuchem
    jab = mat('jablko', '#b8231c', 0.32, 0, szum=1.6, kolor2='#d9a63a', bump=0.15)   # jabłuszko na grzbiecie (kolce je podtrzymują)
    kula((-1.8, 0.5, 22.2), (4.3, 4.3, 3.9), jab, 48); kula((-1.8, 0.5, 25.9), (1.2, 1.2, 0.5), mat('jablko_dolek', '#5e1410', 0.5), 16)
    walec('ogonek', 0.32, 0.22, 2.4, (-1.5, 0.5, 27.0), rot=(0, math.radians(14), 0), m=mat('ogonek_j', '#4a2f1a', 0.7))
    o = kula((0.3, 0.5, 27.4), (2.2, 0.35, 1.0), mat('listek_j', '#4f8a2c', 0.55, 0, sheen=0.3, szum=2.0, kolor2='#3c6e20'), 20); o.rotation_euler = (0, math.radians(-28), math.radians(10))
    kamera((3, 0, 13), 44, 33, 4); render('zw_jez', (0, 0, 0), 4)

def jelonek(poza='bok'):   # jelonek (sarna, koźlę): rudy grzbiet z białymi cętkami, cienkie nogi, duże uszy; M6d (projektantka 8.11): ten sam model w trzech pozach
    # 'bok' z boku (pyskiem w prawo), 'glowa' głowa odwrócona do gracza („może się zatrzymać, odwrócić głowę do gracza na 2 s”),
    # 'je' szyja z głową nisko przy roślinach („obniżyć szyję z głową do ziemi, jakby jadł”); te same kamera i kotwica, więc pozy nakładają się w grze
    import random
    from mathutils import Matrix
    czysto(); swiatla(); random.seed(903)
    rudy = mat('jelonek', '#b5703a', 0.8, 0, sheen=0.7, szum=1.8, kolor2='#9c5e30'); bial = mat('cetki', '#f3e9d6', 0.7, 0, sheen=0.4); kop = mat('kopytka', '#2a1e18', 0.5)
    kula((0, 0, 29), (18, 8.5, 10.5), rudy, 40); kula((0, -0.5, 23.5), (14, 7, 5), mat('brzuch_jl', '#e6cba6', 0.8, 0, sheen=0.5), 32)   # r2: większy tułów, jasny brzuch
    for k in range(18): kula((random.uniform(-13, 12), -8.0, random.uniform(28, 36)), (1.4, 0.6, 1.1), bial, 12)
    for (x, y, a) in ((-12, -3, 6), (-9.5, 3, -4), (10, -3, -5), (12.5, 3, 4)):   # r2: krótsze, grubsze nogi, lekko ugięte
        walec('udo', 2.6, 1.8, 11, (x, y, 17), rot=(0, math.radians(a), 0), m=rudy); walec('noga', 1.6, 1.2, 12, (x + a * 0.08, y, 6.5), m=rudy); walec('kop', 1.25, 1.2, 2.2, (x + a * 0.1, y, 1.1), m=kop)
    szyja = walec('szyja', 4.2, 3.4, 15, (15.5, 0, 39), rot=(0, math.radians(30), 0), m=rudy)
    oko = mat('oko_jl', '#140d0a', 0.12); blask = emisja(mat('blask_jl', '#ffffff', 0.2), '#ffffff', 1.2)
    g = [kula((20.5, 0, 46.5), (6.6, 4.6, 5.0), rudy, 32), kula((25.6, 0, 45), (3.0, 3.2, 2.7), mat('pysk_j', '#d9b48c', 0.7), 24), kula((28.0, 0, 45.4), (1.1, 1.3, 1.0), mat('nos_jl', '#1a1210', 0.2), 12)]
    for s2 in (-1, 1): g += [kula((21.4, s2 * 4.0, 48.4), (1.7, 0.9, 1.8), oko, 16), kula((21.0, s2 * 4.6, 49.0), (0.5, 0.3, 0.5), blask, 8)]   # drugie oko widać tylko w pozie „glowa”
    for s2 in (-1, 1): o = kula((16.8, s2 * 2.6, 52.5), (2.8, 1.1, 5.2), rudy, 20); o.rotation_euler = (math.radians(s2 * 22), math.radians(-28), 0); g.append(o)
    kula((-18, 0, 33), (2.4, 2.2, 2.8), bial, 16)   # ogonek
    bpy.context.view_layer.update()
    obrot = lambda obiekty, P, R: [setattr(o, 'matrix_world', Matrix.Translation(P) @ R @ Matrix.Translation(-P) @ o.matrix_world) for o in obiekty]
    if poza == 'glowa': obrot(g, Vector((17.5, 0, 46.5)), Matrix.Rotation(math.radians(-80), 4, 'Z'))   # pyskiem do kamery (kamera patrzy od strony −y), lekko w bok, żeby było widać kształt pyska
    if poza == 'je':   # szyja wydłużona o JE_DL i opuszczona o JE_KAT wokół nasady na łopatkach
        JE_KAT, JE_DL, JE_GLOWA = 118, 1.45, 62
        szyja.scale = (1, 1, JE_DL); bpy.context.view_layer.update()
        kier = (szyja.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized(); przes = kier * 15 * (JE_DL - 1) / 2
        szyja.location = szyja.location + przes; [setattr(o, 'location', o.location + przes * 2) for o in g]; bpy.context.view_layer.update()
        obrot([szyja] + g, Vector((12.0, 0, 33.0)), Matrix.Rotation(math.radians(JE_KAT), 4, 'Y'))
        bpy.context.view_layer.update(); obrot(g, g[0].matrix_world.translation.copy(), Matrix.Rotation(math.radians(-JE_GLOWA), 4, 'Y'))   # sama głowa wraca pyskiem w dół, uszami w górę (jak u pasącej się sarny)
    bpy.context.view_layer.update(); nos = g[2].matrix_world.translation; print('JELONEK', poza, 'nos', tuple(round(v, 1) for v in nos))
    kamera((5, 0, 28), 62, 62, 3); render('zw_jelonek' + ('' if poza == 'bok' else '_' + poza), (0, 0, 0), 3)


def pomocnicy():   # p0.9j (projektantka 6.11: cztery leśne pomocniki): jeż, zając i jelonek z boku (pyskiem w prawo), pradawne drzewo mądrości, chmura burzowa
    import random
    jez()
    # --- zając: siedzi na długich skokach, długie uszy z ciemnymi końcami, biały ogonek
    czysto(); swiatla()
    fut = mat('zajac', '#a88a6a', 0.85, 0, sheen=0.9, szum=2.0, kolor2='#8f7254'); jas = mat('zajac_jasny', '#e8dcc8', 0.8, 0, sheen=0.8)
    kula((0, 0, 13), (11, 7, 10), fut, 40); kula((-7, -1.5, 7), (7.5, 5.8, 7), fut, 32)   # tułów i udo tylnej łapy
    o = kula((-3, -2, 1.3), (8, 2.6, 1.6), fut, 24)   # stopa tylna
    for x in (7, 9.5): walec('przednia', 1.3, 1.1, 11, (x, -1.5 if x == 7 else 1.5, 5.5), rot=(0, math.radians(-6), 0), m=fut)
    kula((10.5, 0, 22), (6.2, 5.2, 5.6), fut, 32); kula((15.2, 0, 21), (2.6, 3.4, 2.4), jas, 24)   # głowa i pyszczek
    kula((17.4, 0, 21.6), (0.9, 1.1, 0.8), mat('nos_z', '#c98a8a', 0.4), 12); kula((12.8, -4.6, 23.6), (1.4, 0.8, 1.6), mat('oko_z', '#1a120c', 0.12), 16)
    for s2, x in ((-1, 7.5), (1, 9.5)):
        o = kula((x, s2 * 1.8, 33), (2.6, 1.2, 10), fut, 24); o.rotation_euler = (math.radians(s2 * 8), math.radians(-22), 0)
        o = kula((x - 3.6, s2 * 1.8, 42), (1.6, 1.0, 2.6), mat('ucho_koniec%d' % s2, '#2c221a', 0.7), 16); o.rotation_euler = (0, math.radians(-22), 0)
    kula((-11.5, 0, 13), (3.2, 3.2, 3.2), jas, 20)   # ogonek
    kamera((3, 0, 22), 40, 52, 4); render('zw_zajac', (0, 0, 0), 4)
    jelonek('bok')
    # --- pradawne drzewo mądrości: skręcony pień, korona z fioletowo-turkusowych kul, świecące pnącza zwisające z gałęzi (jak drzewo z „Avatara”)
    czysto(); swiatla(); random.seed(904)
    kora = mat('kora_m', '#5a4a6a', 0.8, 0, szum=1.2, kolor2='#463a54', bump=0.5)
    for k in range(5): a = math.radians(-14 + k * 7); walec('pien', 12 - k * 1.2, 6 - k * 0.6, 110, (math.sin(a) * 20, 0, 55), rot=(0, a * 0.6, 0), m=kora)   # r2: wyższy pień
    for (a, dl) in ((-62, 60), (-35, 50), (35, 52), (62, 58)): r = math.radians(a); walec('konar', 5, 2, dl, (math.sin(r) * dl * 0.45, 0, 108 + math.cos(r) * dl * 0.3), rot=(0, r, 0), m=kora)   # konary pod koroną
    for k in range(6): a = math.radians(k * 60 + 20); walec('korzen', 4, 1, 34, (math.cos(a) * 14, math.sin(a) * 6, 4), rot=(0, math.radians(90 - 12), a), m=kora)
    kor = emisja(mat('korona_m', '#33266a', 0.6, 0, sheen=0.5, szum=0.06, kolor2='#1a5470'), '#4a32a0', 0.1)   # r2: ciemniejsza korona (pnącza świecą mocniej)
    for (x, z, r) in [(0, 146, 30), (-34, 140, 28), (34, 141, 28), (-66, 128, 24), (66, 129, 24), (-92, 116, 18), (92, 117, 18), (-16, 160, 22), (18, 161, 22)]: korona((x, 0, z), r, kor, 905 + int(x))   # parasol
    swi = [emisja(mat('pnacze%d' % k, c, 0.4), c, 1.6) for k, c in enumerate(['#ff4fb8', '#3fd6ff', '#ff6fd2', '#55e8ff', '#c27aff'])]   # r3: słabsze świecenie, żeby kolor nie przechodził w biel
    for k in range(70):   # r2: dużo długich pnączy do samej ziemi (jak wierzba), różowe i turkusowe
        x0 = random.uniform(-100, 100); z0 = 128 - abs(x0) * 0.15 + random.uniform(-6, 6); dl = random.uniform(60, z0 - 12); m = swi[k % 5]
        for j in range(int(dl / 3.2)): kula((x0 + math.sin(j * 0.35 + k) * 1.8, -random.uniform(28, 34), z0 - j * 3.2), (0.75, 0.75, 1.4), m, 8)
    for k in range(60): kula((random.uniform(-95, 95), -random.uniform(30, 36), random.uniform(115, 175)), (1.2, 1.2, 1.2), swi[k % 5], 8)   # świecące drobinki w koronie
    if os.environ.get('STARE_DRZEWO_M') == '1':   # 25.11: drzewo mądrości z zestaw/drzewo.py (G['drzewo_madrosci']); stary render tylko na żądanie, nie nadpisuje nowego
        kamera((0, 0, 95), 230, 200, 2); render('drzewo_madrosci', (0, 0, 0), 2)
    chmura_burza()   # niebo r1 (karta nieba 19.11): chmura burzowa z osobnego generatora



def wiewiorka():   # M1b (plan projektantki 7.11: „Zróbmy jeża, zająca i wiewiórkę”): ruda wiewiórka siedzi pyskiem w prawo, puszysty ogon w kształcie S, pędzelki na uszach, żołądź w łapkach; grafika tymczasowa jak reszta pomocników (docelowa w paczce G)
    czysto(); swiatla()
    fut = mat('wiewiorka', '#b8562a', 0.85, 0, sheen=0.9, szum=2.0, kolor2='#9a4522'); jas = mat('wiew_brzuch', '#f1e3c8', 0.8, 0, sheen=0.7)
    ogon = mat('wiew_ogon', '#c8662f', 0.9, 0, sheen=1.0, szum=2.5, kolor2='#a64d24'); ciem = mat('wiew_pedzelki', '#5a2a14', 0.8, 0, sheen=0.5)
    kula((0, 0, 12), (8, 6.5, 10.5), fut, 40); kula((3.6, -0.4, 11), (5, 5.6, 8), jas, 32)   # tułów i jasny brzuch
    kula((-2, -1.5, 4), (6, 4.5, 4.5), fut, 32); kula((1.8, -2.2, 1.2), (4.6, 1.8, 1.2), fut, 24)   # udo i stopa tylnej łapy
    kula((7, 0, 22), (5.6, 4.8, 5.2), fut, 32); kula((11.5, 0, 21), (2.4, 2.8, 2.2), jas, 24)   # głowa i pyszczek
    kula((13.6, 0, 21.4), (0.8, 0.9, 0.7), mat('wiew_nos', '#2a1a14', 0.3), 12); kula((9, -4.2, 23.6), (1.3, 0.8, 1.5), mat('wiew_oko', '#120c0a', 0.12), 16)
    kula((9.1, -4.7, 24.1), (0.4, 0.3, 0.4), emisja(mat('wiew_blask', '#ffffff', 0.2), '#ffffff', 1.2), 8)
    for s2 in (-1, 1): kula((5.5, s2 * 2.4, 28.5), (1.4, 0.9, 2.8), fut, 16); kula((5.2, s2 * 2.4, 31.6), (0.9, 0.6, 1.7), ciem, 12)   # uszy z pędzelkami
    for y in (-2.2, 2.2): walec('lapka', 1.0, 0.9, 6, (9.5, y, 14.5), rot=(0, math.radians(55), 0), m=fut)   # przednie łapki
    kula((12, 0, 13.6), (1.9, 1.9, 2.3), mat('zoladz', '#9a6a32', 0.5, 0, szum=1.0, kolor2='#7a4f22'), 20); kula((12, 0, 15.6), (2.1, 2.1, 0.9), mat('zoladz_cz', '#6a4a2a', 0.8), 16)
    P = [(-8, 5, 4), (-12.5, 9, 5.5), (-15, 15, 7), (-15, 22, 7.8), (-12, 28.5, 7.5), (-7, 32.5, 6.6), (-2.5, 32, 5.2), (0, 29.5, 3.8)]
    import random; random.seed(907)
    for i in range(len(P) - 1):   # gęsto nakładające się kłębki z rozrzutem: puszysty ogon w kształcie S (r1 wyglądał jak gąsienica)
        for j in range(5):
            f = j / 5; x = P[i][0] + (P[i + 1][0] - P[i][0]) * f; z = P[i][1] + (P[i + 1][1] - P[i][1]) * f; r = P[i][2] + (P[i + 1][2] - P[i][2]) * f
            for q in range(3): rr = r * random.uniform(0.55, 0.8); kula((x + random.uniform(-r, r) * 0.45, 1.5 + random.uniform(-r, r) * 0.4, z + random.uniform(-r, r) * 0.45), (rr, rr * 0.9, rr), ogon, 20)
    kamera((-1, 0, 18), 42, 46, 4); render('zw_wiewiorka', (0, 0, 0), 4)

def pasy(nazwa, kolory, skala=0.9, szorstkosc=0.6, kier='Z'):   # M6c: prążki (sójka: niebieskie lusterko w czarne paski)
    m = bpy.data.materials.new(nazwa); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = szorstkosc; b.inputs['Sheen Weight'].default_value = 0.3
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = kier; wv.inputs['Scale'].default_value = skala; wv.inputs['Distortion'].default_value = 0.6
    rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.interpolation = 'CONSTANT'; el = rp.color_ramp.elements
    for k, c in enumerate(kolory):
        e = el[k] if k < 2 else el.new(k / len(kolory)); e.position = k / len(kolory); e.color = srgb(c)
    nt.links.new(wv.outputs['Fac'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], b.inputs['Base Color']); return m


# M6c (projektantka 8.11: „Damy na początek ze 3 rodzaje ptaszków: rudzika, srokę, czyli ciut większy, i może sójkę … ptaszek jak przyleci, to ze trzy razy podskoczy
# tak jak wróble robią i dopiero położy nasiono”): każdy gatunek od przodu (leci do grządki), od tyłu (wraca w las) i skrzydło od przodu (jak sikorka z p0.9c);
# kolory z prawdziwych ptaków: rudzik (pomarańczowa pierś i twarz w szarej obwódce, biały brzuch, oliwkowobrązowy grzbiet), sroka (czarna głowa i pierś
# z połyskiem, biały brzuch i barki, długi ogon z zielonym połyskiem, białe lotki), sójka (różowobeżowa, biała szyja, czarny wąs, kreskowany ciemieniem,
# niebieskie lusterko w czarne prążki, biały kuper i czarny ogon). Kotwica (0, 0, 0) = środek tułowia; nóżki 9,5 j. niżej jak u sikorki.
PTAKI3 = {
  'gil': dict(typ='rudzik', cialo=(5.9, 5.3, 6.0), glowa=(4.3, 4.1, 4.0), brzuch='#e9e4dc', piers='#d63c5c', piers2='#e0506c', obw='#8a9099', grzbiet='#7d838d', grzbiet2='#6c7280',   # M7e (projektantka 9.11: „małe ptaszki w 3 różnych kolorach”): gil, czerwona pierś, szary grzbiet
              skrz='#24262b', lotki='#16181c', pasek='#e6e6e0', ogon='#1c1d21', dziob='#1d1c1e', noga='#8a7a76', ogon_dl=4.4, w=21, h=24),
  'modraszka': dict(typ='rudzik', cialo=(5.6, 5.0, 5.8), glowa=(4.2, 4.0, 3.9), brzuch='#f2ecd2', piers='#f0cf3a', piers2='#f5dc5c', obw='#e8e6dc', grzbiet='#3f7bc9', grzbiet2='#356bb0',   # modraszka: żółta pierś, niebieskie ciemię i skrzydła
              skrz='#3a74c4', lotki='#2b5596', pasek='#f2f2ea', ogon='#2f5f9e', dziob='#2a2a2e', noga='#7f8a99', ogon_dl=4.2, w=21, h=24),
  'rudzik': dict(cialo=(5.9, 5.2, 6.0), glowa=(4.3, 4.1, 4.0), brzuch='#efe8dc', piers='#e0662a', piers2='#ea7b38', obw='#9aa4ab', grzbiet='#7f6a49', grzbiet2='#6d5a3c',
                 skrz='#7a6446', lotki='#54442f', pasek='#b59b6c', ogon='#6a5639', dziob='#3a3330', noga='#9c7f72', ogon_dl=4.6, w=21, h=24),
  'sroka': dict(cialo=(5.4, 4.8, 6.7), glowa=(4.0, 3.9, 3.9), brzuch='#f1f1ec', piers='#16181d', piers2='#23262e', obw=None, grzbiet='#15171c', grzbiet2='#1d2430',
                skrz='#1b2740', lotki='#121418', pasek='#f3f3ee', ogon='#14231f', dziob='#111214', noga='#1a1a1c', ogon_dl=15.0, w=22, h=36),
  'sojka': dict(cialo=(5.7, 5.1, 6.3), glowa=(4.2, 4.0, 4.0), brzuch='#cfa592', piers='#c48f7a', piers2='#d1a08a', obw=None, grzbiet='#b38672', grzbiet2='#a37664',
                skrz='#151517', lotki='#151517', pasek='#f0eee8', ogon='#18181b', dziob='#2a2826', noga='#b9958a', ogon_dl=6.4, w=22, h=26),
}
def ptaki3():
    for g, P in PTAKI3.items():
        if A.only == 'ptaki_male' and g not in ('gil', 'modraszka'): continue
        ty = P.get('typ', g)   # M7e: gil i modraszka z modelu rudzika (inne kolory)
        for widok in ('przod', 'tyl'):
            czysto(); swiatla(); c, gl = P['cialo'], P['glowa']
            biel = mat('biel_' + g, P['brzuch'], 0.65, 0, sheen=0.5, szum=2.2, kolor2='#e4ddd0' if g != 'sojka' else '#c49884')
            gz = mat('glowa_z_' + g, P['grzbiet'], 0.55, 0, sheen=0.5, szum=1.6, kolor2=P['grzbiet2'])
            if widok == 'przod':
                kula((0, 0, 0), c, biel, 48)                                                        # tułów (brzuch)
                kula((0, -0.6, 7.0), gl, gz, 48)                                                    # głowa (ciemię, boki)
                if ty == 'rudzik':
                    kula((0, -1.1, 2.6), (c[0] * 0.92, c[1] * 0.92, 4.9), mat('obw_r', P['obw'], 0.6, 0, sheen=0.5), 40)   # szara obwódka wokół pomarańczu
                    kula((0, -1.6, 3.0), (c[0] * 0.86, c[1] * 0.9, 4.6), mat('piers_r', P['piers'], 0.6, 0, sheen=0.6, szum=2.4, kolor2=P['piers2']), 40)
                    kula((0, -1.4, 6.7), (3.5, 3.25, 3.1), mat('twarz_r', P['piers'], 0.6, 0, sheen=0.6, szum=2.4, kolor2=P['piers2']), 40)   # pomarańczowa twarz
                    if g == 'gil':   # 9.11 (krytyk oprawy: gil i rudzik jak ten sam ptak): czarna czapka od nasady dzioba po kark, czarna plamka przy dziobie
                        czapka = mat('czapka_g', '#141518', 0.45, 0, sheen=0.5); kula((0, -0.9, 9.0), (gl[0] * 1.04, gl[1] * 1.04, 2.5), czapka, 40); kula((0, -3.9, 7.2), (1.6, 0.9, 1.35), czapka, 20)
                elif g == 'sroka':
                    kula((0, -0.9, 3.6), (c[0] * 0.8, c[1] * 0.9, 3.9), mat('piers_s', P['piers'], 0.35, 0, sheen=0.8, szum=1.4, kolor2=P['piers2']), 40)   # czarna pierś z połyskiem
                    o = kula((0, -0.6, 7.0), gl, mat('glowa_s', P['piers'], 0.35, 0, sheen=0.8, szum=1.4, kolor2=P['piers2']), 48)
                    for sx in (-1, 1): kula((sx * 4.6, -1.0, 1.0), (1.6, 2.6, 4.2), mat('bark_s%d' % sx, '#f3f3ee', 0.6, 0, sheen=0.4), 24)   # białe barki po bokach
                else:
                    kula((0, -2.3, 5.0), (2.0, 1.7, 1.6), mat('gardlo_j', '#efe6dc', 0.65, 0, sheen=0.5), 32)   # białe gardło
                    kula((0, -0.6, 7.0), gl, mat('glowa_j', '#cdb8a8', 0.6, 0, sheen=0.5, szum=3.5, kolor2='#5a4a40'), 48)   # kreskowane ciemię
                    for sx in (-1, 1):
                        o = kula((sx * 2.5, -3.6, 6.1), (0.42, 0.4, 1.35), mat('was%d' % sx, '#151515', 0.5), 16); o.rotation_euler = (0, math.radians(sx * 38), 0)   # czarny wąs
                        o = kula((sx * 4.9, -0.4, 1.4), (1.3, 2.4, 3.2), pasy('lusterko%d' % sx, ['#2f6fd6', '#121216', '#8fc3f5', '#121216'], 1.6), 24)   # niebieskie lusterko na złożonym skrzydle
                for sx in (-1, 1):
                    oko_o = '#5a5f66' if g != 'sojka' else '#dfe6ee'; dy = -0.75 if ty == 'rudzik' else 0   # rudzik: oko na pomarańczowej twarzy
                    kula((sx * 1.5, -3.45 + dy, 8.0), (1.0, 0.5, 1.0), mat('obwodka%d' % sx, oko_o, 0.4), 16)
                    kula((sx * 1.5, -3.8 + dy, 8.0), (0.7, 0.4, 0.7), mat('oko%d' % sx, '#0b0b0b', 0.12), 16)
                    kula((sx * 1.3, -4.1 + dy, 8.25), (0.3, 0.15, 0.3), emisja(mat('blask%d' % sx, '#ffffff', 0.2), '#ffffff', 1.5), 8)
                    walec('noga', 0.35, 0.3, 2.4, (sx * 1.6, -1, -6.7), m=mat('noga%d' % sx, P['noga'], 0.6))
                walec('dziob', 0.8 if g != 'sroka' else 1.0, 0.05, 2.6 if ty == 'rudzik' else 3.4, (0, -5.3 if ty == 'rudzik' else -4.9, 7.0), rot=(math.radians(90), 0, 0), m=mat('dziob', P['dziob'], 0.4))
            else:
                kula((0, 0, 0), c, mat('grzbiet_' + g, P['grzbiet'], 0.5, 0, sheen=0.6, szum=1.5, kolor2=P['grzbiet2']), 48)
                kula((0, 0.5, 7.0), gl, gz if g != 'sojka' else mat('glowa_jt', '#cdb8a8', 0.6, 0, sheen=0.5, szum=3.5, kolor2='#5a4a40'), 48)
                if g == 'gil': kula((0, 0.9, 8.6), (gl[0] * 1.05, gl[1] * 1.02, 2.9), mat('czapka_gt', '#141518', 0.45, 0, sheen=0.5), 40)   # czarna czapka widoczna też od tyłu
                for sx in (-1, 1):
                    kula((sx * 4.2, -1.5, 0.8), (2.2, 2.6, 4.6), mat('pokrywy%d' % sx, P['skrz'], 0.55, 0, sheen=0.5, szum=1.5, kolor2=P['lotki']), 32)   # złożone skrzydła
                    if g == 'sroka': kula((sx * 3.4, -2.6, 3.0), (1.9, 1.0, 2.6), mat('bark_t%d' % sx, '#f3f3ee', 0.6), 20); kula((sx * 4.8, -2.4, -2.2), (1.0, 0.8, 2.4), mat('lotki_b%d' % sx, '#f3f3ee', 0.6), 16)   # białe barki i lotki
                    if g == 'sojka': kula((sx * 4.7, -2.6, 2.2), (1.4, 0.9, 2.2), pasy('lust_t%d' % sx, ['#2f6fd6', '#121216', '#8fc3f5', '#121216'], 1.6), 20); kula((sx * 4.6, -2.6, -1.8), (1.0, 0.7, 1.6), mat('plamka%d' % sx, '#f0eee8', 0.6), 12)
                    if ty == 'rudzik': kula((sx * 4.6, -3.0, 2.0), (1.3, 0.4, 0.4), mat('pasek_s%d' % sx, P['pasek'], 0.6), 12)
                if g == 'sojka': kula((0, -3.0, -4.6), (2.6, 1.0, 1.8), mat('kuper', '#f4f2ee', 0.6), 20)   # biały kuper
                ogm = mat('ogon_' + g, P['ogon'], 0.35 if g == 'sroka' else 0.55, 0.25 if g == 'sroka' else 0, sheen=0.5)
                if g == 'sroka': o = kula((0, -2.0, -4.4 - P['ogon_dl'] / 2), (2.3, 0.55, P['ogon_dl'] / 2 + 0.6), ogm, 32); o.rotation_euler = (math.radians(-6), 0, 0)   # długi stopniowany ogon (zwęża się ku końcowi)
                else: o = walec('ogon', 2.2, 1.0, P['ogon_dl'], (0, -2.2, -5.0 - P['ogon_dl'] / 2), rot=(math.radians(-10), 0, 0), m=ogm); o.scale = (1, 0.25, 1)
            kamera((0, 0, 1 - (P['h'] - 22) / 2), P['w'], P['h'], 4); render('pt_%s_%s' % (g, widok), (0, 0, 0), 4)
        czysto(); swiatla()   # skrzydło od przodu: od barku (x = 0) w prawo
        sk = mat('skrzydlo_' + g, P['skrz'], 0.55, 0, sheen=0.5, szum=1.5, kolor2=P['lotki'])
        o = kula((5.5, 0, 0), (6, 1.3, 2.6), sk, 32); o.rotation_euler = (0, math.radians(8), 0)
        if ty == 'rudzik': kula((6, -0.9, 1.6), (4.4, 0.5, 0.35), mat('pasek', P['pasek'], 0.6), 16)
        if g == 'sojka': o = kula((4.6, -0.9, 0.9), (3.4, 0.6, 1.5), pasy('lust_s', ['#2f6fd6', '#121216', '#8fc3f5', '#121216'], 1.6, kier='X'), 24)   # niebieskie lusterko w prążki
        for k in range(5):
            kol = P['lotki'] if not (g == 'sroka' and k < 4) else '#f3f3ee'   # sroka: białe lotki wewnętrzne, czarne końce
            kula((8 + k * 1.3, -0.4, -1.6 + k * 0.25), (2.2, 0.7, 0.9), mat('lotka%d' % k, kol, 0.6), 16)
            if g == 'sroka' and k < 4: kula((9.3 + k * 1.3, -0.5, -2.2 + k * 0.25), (1.0, 0.6, 0.6), mat('koniec%d' % k, '#121418', 0.5), 12)
            if g == 'sojka' and k == 2: kula((9.4, -0.6, -1.0), (1.3, 0.5, 0.6), mat('plamka_s', '#f0eee8', 0.6), 12)
        kamera((7, 0, 0), 18, 9, 4); render('pt_%s_skrzydlo' % g, (0, 0, 0), 4)


def mat_pion(nazwa, dol, gora, z0=-0.45, z1=0.25, szum=1.8, szorstkosc=0.6, sheen=0.5):   # M8: kolor od dołu (brzuch) do góry (grzbiet) we współrzędnych obiektu, granica postrzępiona szumem jak pióra
    m = bpy.data.materials.new(nazwa); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = szorstkosc; b.inputs['Sheen Weight'].default_value = sheen
    tc = nt.nodes.new('ShaderNodeTexCoord'); xyz = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], xyz.inputs[0])
    sz = nt.nodes.new('ShaderNodeTexNoise'); sz.inputs['Scale'].default_value = szum; sz.inputs['Detail'].default_value = 6
    sz_m = nt.nodes.new('ShaderNodeMath'); sz_m.operation = 'MULTIPLY_ADD'; sz_m.inputs[1].default_value = 0.3; sz_m.inputs[2].default_value = -0.15
    nt.links.new(sz.outputs['Fac'], sz_m.inputs[0])
    suma = nt.nodes.new('ShaderNodeMath'); suma.operation = 'ADD'; nt.links.new(xyz.outputs['Z'], suma.inputs[0]); nt.links.new(sz_m.outputs[0], suma.inputs[1])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = z0; mr.inputs['From Max'].default_value = z1; nt.links.new(suma.outputs[0], mr.inputs['Value'])
    rp = nt.nodes.new('ShaderNodeValToRGB'); el = rp.color_ramp.elements; el[0].color = srgb(dol); el[1].color = srgb(gora)
    nt.links.new(mr.outputs['Result'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], b.inputs['Base Color']); return m


def maska(nt, xyz, ax, az, z0, z1, szum=6.0):   # M8: maska 0…1 z kierunku ax·x + z (współrzędne obiektu), brzeg postrzępiony szumem
    sz = nt.nodes.new('ShaderNodeTexNoise'); sz.inputs['Scale'].default_value = szum; sz.inputs['Detail'].default_value = 4
    o = nt.nodes.new('ShaderNodeMath'); o.operation = 'MULTIPLY_ADD'; o.inputs[1].default_value = 0.16; o.inputs[2].default_value = -0.08; nt.links.new(sz.outputs['Fac'], o.inputs[0])
    kx = nt.nodes.new('ShaderNodeMath'); kx.operation = 'MULTIPLY_ADD'; kx.inputs[1].default_value = ax; nt.links.new(xyz.outputs['X'], kx.inputs[0])
    kz = nt.nodes.new('ShaderNodeMath'); kz.operation = 'MULTIPLY'; kz.inputs[1].default_value = az; nt.links.new(xyz.outputs['Z'], kz.inputs[0]); nt.links.new(kz.outputs[0], kx.inputs[2])
    su = nt.nodes.new('ShaderNodeMath'); su.operation = 'ADD'; nt.links.new(kx.outputs[0], su.inputs[0]); nt.links.new(o.outputs[0], su.inputs[1])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = z0; mr.inputs['From Max'].default_value = z1; nt.links.new(su.outputs[0], mr.inputs['Value'])
    return mr.outputs['Result']


def miesz(nt, f, a, b):   # M8: kolor a → b według maski f
    m = nt.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; nt.links.new(f, m.inputs[0]); nt.links.new(a, m.inputs[6]); nt.links.new(b, m.inputs[7]); return m.outputs[2]


def mat_glowa_sojki(P):   # M8: głowa sójki z boku: różowo-płowe policzki, jasne ciemię w ciemne kreski wzdłuż głowy (aż do czoła), białe gardło
    m = bpy.data.materials.new('glowa_sojki'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.6; b.inputs['Sheen Weight'].default_value = 0.5
    tc = nt.nodes.new('ShaderNodeTexCoord'); xyz = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], xyz.inputs[0])
    ps = nt.nodes.new('ShaderNodeTexNoise'); ps.inputs['Scale'].default_value = 2.4; ps.inputs['Detail'].default_value = 6; nt.links.new(tc.outputs['Generated'], ps.inputs['Vector'])
    rt = nt.nodes.new('ShaderNodeValToRGB'); el = rt.color_ramp.elements; el[0].color = srgb(P['grzbiet']); el[1].color = srgb(P['piers2']); nt.links.new(ps.outputs['Fac'], rt.inputs['Fac'])
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.8, 5.5, 5.5); nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    kr = nt.nodes.new('ShaderNodeTexNoise'); kr.inputs['Scale'].default_value = 2.2; kr.inputs['Detail'].default_value = 2; nt.links.new(mp.outputs['Vector'], kr.inputs['Vector'])
    rk = nt.nodes.new('ShaderNodeValToRGB'); el = rk.color_ramp.elements; el[0].position = 0.52; el[0].color = srgb('#cdb8a8'); el[1].position = 0.56; el[1].color = srgb('#4a3c34')   # kreski na ciemieniu
    nt.links.new(kr.outputs['Fac'], rk.inputs['Fac'])
    kol = miesz(nt, maska(nt, xyz, 0.32, 1.0, 0.22, 0.36), rt.outputs['Color'], rk.outputs['Color'])
    gardlo = nt.nodes.new('ShaderNodeRGB'); gardlo.outputs[0].default_value = srgb('#efe6dc')
    kol = miesz(nt, maska(nt, xyz, 0.6, -1.0, 0.55, 0.68), kol, gardlo.outputs[0])
    nt.links.new(kol, b.inputs['Base Color']); return m


# M8 (projektantka 11.11: „Ptak powinien zawijać po łuku … Zrzut ziarenka powinien nastąpić wtedy, gdy ptak jest widoczny z perspektywy bocznej”): sójka z boku,
# dziobem w prawo (+X), w locie (nogi podkulone); kolory jak pt_sojka_przod i pt_sojka_tyl. Kotwica (0, 0, 0) = środek tułowia jak u przodu.
# pt_sojka_bok: ze złożonym skrzydłem po stronie kamery (szybowanie, zrzut ziarenka); pt_sojka_bok_lot: bez niego (gdy macha pt_sojka_skrzydlo_bok, inaczej bliższe skrzydło byłoby podwójne).
# Skrzydło do machania: pt_sojka_skrzydlo_bok, kotwica w barku SOJKA_BARK, oś skrzydła 30° nad poziomem w lewo.
SOJKA_BARK = (1.6, -3.4, 2.6)   # bark na tułowiu (punkt obrotu skrzydła), w jednostkach Blendera
def sojka_bok():
    P = PTAKI3['sojka']; gl = P['glowa']
    for nazwa, zlozone in (('pt_sojka_bok', True), ('pt_sojka_bok_lot', False)):
        czysto(); swiatla()
        cialo = mat_pion('sojka_cialo', P['brzuch'], P['grzbiet'], szum=2.2)
        czarny = mat('sojka_czarny', P['skrz'], 0.55, 0, sheen=0.5, szum=1.5, kolor2=P['lotki'])
        biel = mat('sojka_biel', '#f4f2ee', 0.6, 0, sheen=0.4)
        o = kula((0, 0, 0), (6.6, 5.2, 5.4), cialo, 48); o.rotation_euler = (0, math.radians(-10), 0)           # tułów, lekko dziobem w górę
        o = kula((-5.7, 0, 1.1), (1.8, 2.6, 1.3), biel, 24); o.rotation_euler = (0, math.radians(-10), 0)       # biały kuper nad ogonem
        kula((-4.9, -0.4, -3.1), (1.8, 2.2, 1.1), mat('sojka_podogonie', '#efe6dc', 0.6, 0, sheen=0.4), 24)      # jasne podogonie
        o = kula((-10.2, 0, -1.3), (4.6, 1.8, 1.15), mat('ogon_sojka', P['ogon'], 0.55, 0, sheen=0.5), 32); o.rotation_euler = (0, math.radians(-10), 0)   # czarny ogon
        hx, hz = 5.4, 4.6
        kula((hx, 0, hz), gl, mat_glowa_sojki(P), 48)                                                             # głowa: policzki, ciemię w kreski, gardło
        o = kula((hx + 2.3, -2.9, hz - 1.5), (0.55, 0.9, 1.6), mat('was', '#151515', 0.5), 16); o.rotation_euler = (0, math.radians(40), 0)   # czarny wąs od kącika dzioba w dół
        ex, ez = hx + 1.6, hz + 0.8
        kula((ex, -3.45, ez), (1.0, 0.5, 1.0), mat('obwodka', '#dfe6ee', 0.4), 16)                                 # jasne oko z obwódką
        kula((ex, -3.8, ez), (0.7, 0.4, 0.7), mat('oko', '#0b0b0b', 0.12), 16)
        kula((ex - 0.2, -4.1, ez + 0.25), (0.3, 0.15, 0.3), emisja(mat('blask', '#ffffff', 0.2), '#ffffff', 1.5), 8)
        walec('dziob', 0.85, 0.06, 3.4, (hx + 5.1, -0.1, hz - 0.6), rot=(0, math.radians(96), 0), m=mat('dziob', P['dziob'], 0.4))
        if zlozone:
            o = kula((-0.6, -4.3, 0.8), (5.4, 1.5, 2.5), czarny, 40); o.rotation_euler = (0, math.radians(-8), 0)   # złożone skrzydło
            for k in range(2):                                                                                    # końce lotek nad kuprem
                o = kula((-4.2 - k * 0.9, -4.4 + k * 0.2, -0.1 - k * 0.3), (2.3, 0.9, 0.95), czarny, 20); o.rotation_euler = (0, math.radians(-4 + k * 3), 0)
            o = kula((2.3, -5.1, 1.5), (2.1, 0.7, 1.4), pasy('lust_b', ['#2f6fd6', '#121216', '#8fc3f5', '#121216'], 1.6, kier='X'), 24); o.rotation_euler = (0, math.radians(-8), 0)   # niebieskie lusterko w prążki
            o = kula((-0.6, -5.3, 0.2), (1.9, 0.5, 0.75), mat('plamka', '#f0eee8', 0.6), 16); o.rotation_euler = (0, math.radians(-8), 0)   # biała plamka na lotkach
        for y in (-1.4, 1.4):                                                                                     # nogi podkulone do tyłu
            walec('noga', 0.32, 0.24, 2.2, (-1.2, y, -5.5), rot=(0, math.radians(-110), 0), m=mat('noga', P['noga'], 0.6))
            kula((-2.4, y, -6.0), (0.9, 0.45, 0.4), mat('palce', P['noga'], 0.6), 12)
        kamera((-1.5, 0, 1.5), 30, 20, 4); render(nazwa, (0, 0, 0), 4)
        s = bpy.context.scene; co = world_to_camera_view(s, s.camera, Vector(SOJKA_BARK))
        print('BARK px', nazwa, round(co.x * s.render.resolution_x, 2), round((1 - co.y) * s.render.resolution_y, 2))
    czysto(); swiatla()   # skrzydło z boku: od barku (0, 0, 0) w lewo i w górę, krawędź natarcia u góry, lotki na końcu
    os_ = bpy.data.objects.new('os_skrzydla', None); bpy.context.scene.collection.objects.link(os_)
    czesci = []
    czesci.append(kula((-2.0, -0.2, 0.6), (2.0, 0.9, 1.4), mat_pion('sk_pokrywy', P['grzbiet2'], P['grzbiet'], szum=2.0), 24))   # pokrywy przy barku w kolorze grzbietu
    czarny = mat('sk_czarny', P['skrz'], 0.55, 0, sheen=0.5, szum=1.5, kolor2=P['lotki'])
    czesci.append(kula((-6.5, 0, -0.3), (6.4, 0.7, 3.0), czarny, 40))
    czesci.append(kula((-5.0, -0.5, 1.0), (2.8, 0.5, 1.5), pasy('sk_lust', ['#2f6fd6', '#121216', '#8fc3f5', '#121216'], 1.6, kier='X'), 24))   # niebieskie lusterko w prążki
    czesci.append(kula((-3.4, -0.45, -1.3), (1.4, 0.45, 0.75), mat('sk_plamka', '#f0eee8', 0.6), 16))           # biała plamka u nasady lotek
    for k in range(4): czesci.append(kula((-2.6 - k * 1.7, -0.05, -2.6), (1.1, 0.55, 1.5), czarny, 16))           # lotki drugiego rzędu (falisty tylny brzeg)
    for k in range(6):                                                                                            # lotki pierwszego rzędu rozłożone w wachlarz
        a = 18 - k * 12; d = Vector((-math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        o = kula(Vector((-10.0, -0.1 + k * 0.05, 0.2)) + d * 2.2, (2.6, 0.45, 0.62), czarny, 16); o.rotation_euler = (0, math.radians(a), 0); czesci.append(o)
    for o in czesci: o.parent = os_
    os_.rotation_euler = (0, math.radians(30), 0)
    kamera((-6.0, 0, 3.0), 18, 16, 4); render('pt_sojka_skrzydlo_bok', (0, 0, 0), 4)


def mysz():   # M6c (projektantka 8.11: „Dołóżmy myszkę, która też z wykrzyknikiem … powoli będzie się skradać … zabiera i szybko ucieka”): mysz leśna z boku, pyszczkiem w prawo
    czysto(); swiatla()
    fut = mat('mysz_futro', '#8b6a4b', 0.75, 0, sheen=0.9, szum=3.0, kolor2='#74583d'); brz = mat('mysz_brzuch', '#e8dfd2', 0.75, 0, sheen=0.7)
    roz = mat('mysz_roz', '#e9a3a3', 0.5, 0, sheen=0.3)
    kula((0, 0, 3.4), (6.2, 3.6, 3.4), fut, 40); kula((0.8, -1.1, 2.5), (5.0, 2.6, 2.3), brz, 32)                 # tułów i jasny brzuszek
    kula((5.6, 0, 4.4), (3.5, 2.9, 2.9), fut, 40); kula((8.7, 0, 4.0), (2.0, 1.6, 1.5), fut, 24)                  # głowa i pyszczek
    kula((10.5, -0.1, 4.1), (0.55, 0.5, 0.5), roz, 16)                                                             # różowy nosek
    kula((7.1, -2.35, 5.3), (0.95, 0.55, 1.0), mat('mysz_oko', '#0b0b0b', 0.1), 16); kula((7.4, -2.8, 5.65), (0.32, 0.15, 0.32), emisja(mat('mysz_blask', '#ffffff', 0.2), '#ffffff', 1.4), 8)
    for dx in (0, -1.4):                                                                                          # duże uszy (bliższe i dalsze)
        o = kula((4.6 + dx, -0.4 + dx * 0.6, 7.6), (2.0, 0.45, 2.2), fut, 24); o.rotation_euler = (0, math.radians(-12), 0)
        o = kula((4.6 + dx, -0.85 + dx * 0.6, 7.6), (1.35, 0.2, 1.55), roz, 16); o.rotation_euler = (0, math.radians(-12), 0)
    for x in (3.4, -3.2): kula((x + 0.6, -1.7, 0.45), (1.2, 0.8, 0.5), roz, 12)                                 # łapki
    for k in range(3):                                                                                            # wąsiki
        o = walec('was', 0.05, 0.02, 3.0, (10.9, -1.3, 3.6 + k * 0.6), rot=(0, math.radians(90 - 28 + k * 28), math.radians(-14)), m=mat('was%d' % k, '#3a302a', 0.5))
    pts = [(-5.8 - k * 1.25, 0, 2.6 - math.sin(k / 10 * math.pi) * 2.2 + k * 0.12) for k in range(12)]             # długi ogonek łukiem
    for k in range(11):
        a, b = Vector(pts[k]), Vector(pts[k + 1]); d = b - a; c = (a + b) / 2
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.42 - k * 0.025, depth=d.length + 0.15, location=c)
        o = bpy.context.object; o.rotation_euler = Vector((0, 0, 1)).rotation_difference(d).to_euler(); daj(o, roz)
    kamera((-1.5, 0, 4.2), 30, 13, 4); render('mysz', (0, 0, 0), 4)


def dzieciol():   # M6c (projektantka 8.11: „Las mógłby odwiedzać dzięcioł. Siadać na pniu i stukać w drzewo. Raz na 10 minut … powiązany z kornikami”): dzięcioł duży
    # z boku, przyczepiony do pnia po prawej (dziób w prawo); czarny grzbiet z białymi barkami i prążkami na skrzydle, biały policzek z czarnym wąsem,
    # czerwony kark (samiec) i czerwone podogonie, płowy brzuch; sztywny ogon podparty o pień. Kotwica: pazurki na pniu. Skrzydło rozpostarte osobno (lot falisty)
    czysto(); swiatla()
    cz = mat('dz_czarny', '#17181c', 0.45, 0, sheen=0.6, szum=1.4, kolor2='#22252c'); bl = mat('dz_bialy', '#f2efe8', 0.6, 0, sheen=0.4)
    cerw = mat('dz_czerwony', '#c51f2a', 0.5, 0, sheen=0.4); plow = mat('dz_brzuch', '#d8c9ae', 0.7, 0, sheen=0.5, szum=2.0, kolor2='#c9b899')
    o = kula((0, 0, 0), (3.2, 3.0, 6.6), cz, 40); o.rotation_euler = (0, math.radians(12), 0)                      # tułów (pionowo, lekko pochylony do pnia)
    o = kula((1.3, -0.7, -0.4), (2.3, 2.6, 5.6), plow, 32); o.rotation_euler = (0, math.radians(12), 0)            # płowy brzuch od strony pnia
    o = kula((-0.6, -1.9, 0.6), (2.6, 1.3, 5.2), pasy('dz_skrzydlo', ['#17181c', '#17181c', '#17181c', '#17181c', '#e9e5dc'], 1.5), 32); o.rotation_euler = (0, math.radians(12), 0)   # skrzydło w białe prążki
    o = kula((0.0, -2.6, 3.0), (1.8, 0.7, 2.9), bl, 20); o.rotation_euler = (0, math.radians(12), 0)               # biały bark
    o = kula((0.9, -1.2, -5.6), (1.4, 1.4, 1.8), cerw, 20)                                                          # czerwone podogonie
    o = kula((1.6, 0, -9.0), (1.1, 0.7, 4.2), cz, 20); o.rotation_euler = (0, math.radians(-22), 0)                # sztywny ogon do pnia
    kula((2.4, 0, 7.2), (3.1, 2.9, 2.9), cz, 40)                                                                    # głowa (czarne ciemię)
    kula((3.0, -2.0, 6.6), (2.0, 0.9, 1.6), bl, 24)                                                                 # biały policzek
    o = kula((2.4, -2.5, 5.4), (2.2, 0.4, 0.45), cz, 12); o.rotation_euler = (0, math.radians(-18), 0)            # czarny wąs
    kula((0.0, -1.5, 8.1), (1.3, 1.2, 1.3), cerw, 20)                                                               # czerwony kark
    kula((3.6, -2.55, 7.6), (0.75, 0.45, 0.8), mat('dz_oko', '#0b0b0b', 0.1), 16); kula((3.85, -2.95, 7.9), (0.28, 0.14, 0.28), emisja(mat('dz_blask', '#ffffff', 0.2), '#ffffff', 1.4), 8)
    walec('dziob', 0.95, 0.12, 4.4, (7.2, 0, 7.0), rot=(0, math.radians(90), 0), m=mat('dz_dziob', '#3b3a3c', 0.35))   # mocny dziób dłutowaty
    for z in (-2.2, -0.6): o = walec('palce', 0.32, 0.2, 2.4, (3.9, -1.0, z), rot=(0, math.radians(70), 0), m=mat('dz_noga%d' % int(z * 10), '#6f6a66', 0.6))
    kamera((1.6, 0, -0.5), 22, 30, 4); render('dzieciol', (5.0, 0, -1.4), 4)
    czysto(); swiatla()   # skrzydło rozpostarte z boku: od barku (x = 0) w lewo, czarne z białymi plamkami na lotkach
    cz = mat('dz_czarny', '#17181c', 0.45, 0, sheen=0.6, szum=1.4, kolor2='#22252c'); bl = mat('dz_bialy', '#f2efe8', 0.6, 0, sheen=0.4)   # nowa scena: materiały od nowa
    o = kula((-5, 0, 0), (5.6, 1.0, 2.4), cz, 32); o.rotation_euler = (0, math.radians(-8), 0)
    for k in range(6):
        kula((-8.5 - k * 1.1, -0.3, -1.4 + k * 0.32), (2.0, 0.6, 0.8), mat('dz_lotka%d' % k, '#17181c', 0.55), 16)
        for j in range(2): kula((-8.0 - k * 1.1, -0.9, -1.8 + k * 0.32 + j * 0.9), (0.45, 0.25, 0.3), bl, 8)
    kamera((-6, 0, 0), 18, 9, 4); render('dzieciol_skrzydlo', (0, 0, 0), 4)


# ---------- gniazdo (karta grządki r1, etap A, 19.11) ----------
# Wzór projektantki 2026-11-18-wzor-grzadki-gniazda.jpg, gniazdo środkowe: gruby wał mchu (torus z włosiem) wokół ciemnej, grudkowatej ziemi,
# pod spodem ciemny dywan ściółki (Poly Haven forrest_ground_01, CC0). Trzy sprite'y na wspólnym płótnie 131 × 82 j. z jedną kotwicą
# (środek ziemi): grzadka (wał + ziemia), grzadka_mokra (tylko ziemia, mokra, wał jako Holdout), grzadka_dywan (ściółka z cieniem gniazda).
# Kamera z elewacją 23° (otwór ziemi wys./szer. 0,38 jak u projektantki), px 4 (125 j. = 500 px).
GN = dict(wal_szum=3.0, plamy=0.9, mech_jas=1.35, guzy=(3.2, 1.4), mech_plamy=(0.1, 2.2), mech_plamy_skala=1.0, clump=0.85, gr_jas=(0.10, 3.6), baza_z='#140700', R=55.0, rw=7.5, zs=1.4, zl=-2.0, ziemia_r=48.0, ziemia_z=8.0, kopula=2.0, grudki=4200, gr_r=(0.45, 1.05), gr_plask=(0.4, 0.75), gr_rough=0.45, wlosy=5500, dzieci=12, dl=2.6, r0=0.3, tilt=22.0,
          mech=('#3d2a02', '#9a7a0a', '#ffc414'), ziemia='#7a4412', dyw_L=0.32, mokra=0.13, odszum=False, probki=64, coat=(1.0, 0.18), dyw_tyl=112.0, tilt_h=90, seed=1911)
GN.update(json.loads(os.environ.get('GNIAZDO', '{}')))   # strojenie bez edycji pliku: GNIAZDO='{"dl": 2.2}'


def kamera_tilt(srodek, w, h, px, tilt_deg):
    global TILT
    t0 = TILT; TILT = math.radians(tilt_deg)
    try: return kamera(srodek, w, h, px)
    finally: TILT = t0


def mat_mech(nazwa, kol, jasn=1.0):   # włos mchu: kolor po długości (Hair Info → Intercept) od ciemnej nasady do jasnej, żółtozielonej końcówki
    hm = bpy.data.materials.new(nazwa); hm.use_nodes = True; nt = hm.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF']); out = nt.nodes['Material Output']
    hb = nt.nodes.new('ShaderNodeBsdfHairPrincipled'); hb.parametrization = 'COLOR'; hb.inputs['Roughness'].default_value = 0.5
    inf = nt.nodes.new('ShaderNodeHairInfo'); r = nt.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
    e[0].position = 0.0; e[0].color = srgb(kol[0]); e[1].position = 1.0; e[1].color = srgb(kol[2]); m = e.new(0.5); m.color = srgb(kol[1])
    ns = nt.nodes.new('ShaderNodeMath'); ns.operation = 'ADD'   # przesunięcie kolorów na włos (Random), żeby końcówki nie były identyczne
    rn = nt.nodes.new('ShaderNodeMath'); rn.operation = 'MULTIPLY_ADD'; nt.links.new(inf.outputs['Random'], rn.inputs[0]); rn.inputs[1].default_value = 0.3; rn.inputs[2].default_value = -0.15
    nt.links.new(inf.outputs['Intercept'], ns.inputs[0]); nt.links.new(rn.outputs[0], ns.inputs[1]); nt.links.new(ns.outputs[0], r.inputs['Fac'])
    br = nt.nodes.new('ShaderNodeMixRGB'); br.blend_type = 'MULTIPLY'; br.inputs['Fac'].default_value = 1.0
    tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = GN['mech_plamy_skala']; nz.inputs['Detail'].default_value = 2
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector']); mr = nt.nodes.new('ShaderNodeMapRange'); nt.links.new(nz.outputs['Fac'], mr.inputs['Value'])
    mr.inputs['From Min'].default_value = 0.3; mr.inputs['From Max'].default_value = 0.7; mr.inputs['To Min'].default_value = jasn * GN['mech_plamy'][0]; mr.inputs['To Max'].default_value = jasn * GN['mech_plamy'][1]
    nt.links.new(mr.outputs[0], br.inputs[2])   # plamy jasności w skali ok. 1,5 j. (drobna faktura wału jak u projektantki: ciemne przerwy między kępkami)
    nt.links.new(r.outputs['Color'], br.inputs[1]); nt.links.new(br.outputs['Color'], hb.inputs['Color']); nt.links.new(hb.outputs[0], out.inputs['Surface'])
    return hm


def wlosie(o, n, dl, hm, waga, dzieci=6, los=0.4, r0=0.16, nazwa='mech'):   # włosie mchu: Hair + dzieci Interpolated, Clump 0,3, gęstość z wagi wierzchołków
    vg = o.vertex_groups.new(name=nazwa + '_w'); mw = o.matrix_world
    for v in o.data.vertices: vg.add([v.index], max(0.0, min(1.0, waga(mw @ v.co))), 'REPLACE')
    o.data.materials.append(hm); bpy.context.view_layer.objects.active = o
    o.modifiers.new(nazwa, 'PARTICLE_SYSTEM'); ps = o.particle_systems[-1]; st = ps.settings
    st.type = 'HAIR'; st.count = n; st.hair_length = dl; st.use_advanced_hair = True; st.material_slot = hm.name
    st.child_type = 'INTERPOLATED'; st.rendered_child_count = dzieci; st.child_percent = 1; st.clump_factor = 0.3; st.roughness_1 = 0.25; st.roughness_endpoint = 0.15
    st.child_length = 0.8; st.child_length_threshold = 0.4
    st.root_radius = r0; st.tip_radius = 0.15; st.radius_scale = 1.0; st.use_hair_bspline = True; st.render_step = 3
    st.normal_factor = 1.0; st.factor_random = los; st.brownian_factor = 0.1; st.length_random = 0.4
    ps.vertex_group_density = vg.name; ps.seed = GN['seed']
    return ps


def gn_wal(m_baza, hm):   # wał: torus (przekrój 15 × 11 j. nad gruntem), szum Clouds 1,5 / 6 (nieregularny pierścień), włosie
    bpy.ops.mesh.primitive_torus_add(major_radius=GN['R'], minor_radius=GN['rw'], major_segments=160, minor_segments=28, location=(0, 0, GN['zl']))
    o = bpy.context.object; o.name = 'wal'; o.scale = (1, 1, GN['zs']); bpy.ops.object.transform_apply(scale=True)
    tx = bpy.data.textures.new('wal_szum', 'CLOUDS'); tx.noise_scale = 6.0
    d = o.modifiers.new('szum', 'DISPLACE'); d.texture = tx; d.strength = GN['wal_szum']; d.mid_level = 0.5; d.texture_coords = 'GLOBAL'
    bpy.ops.object.modifier_apply(modifier='szum')
    o.modifiers.new('sub', 'SUBSURF').levels = 1; bpy.ops.object.modifier_apply(modifier='sub')
    tx2 = bpy.data.textures.new('wal_guzy', 'CLOUDS'); tx2.noise_scale = GN['guzy'][1]; tx2.noise_depth = 1
    d2 = o.modifiers.new('guzy', 'DISPLACE'); d2.texture = tx2; d2.strength = GN['guzy'][0]; d2.mid_level = 0.5; d2.texture_coords = 'GLOBAL'
    bpy.ops.object.modifier_apply(modifier='guzy')   # drobne guzy 2–4 j.: cienie między kępkami mchu (faktura wału M3)
    import bmesh, mathutils.noise as mn_
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.5], context='VERTS'); bm.to_mesh(o.data); bm.free()
    for p in o.data.polygons: p.use_smooth = True
    plama = lambda p: max(0.35, min(1.0, 0.65 + GN['plamy'] * mn_.noise(p * 0.22)))
    daj(o, m_baza); ps = wlosie(o, GN['wlosy'], GN['dl'], hm, lambda p: plama(p) if p.z > 0.3 else 0.0, GN['dzieci'], 0.4, GN['r0'])
    ps.vertex_group_length = ps.vertex_group_density; ps.settings.clump_factor = GN['clump']
    return o


def gn_ziemia(m_z):   # ziemia: dysk Ø 95 na +8, kopuła +2, 1 800–2 500 grudek (ico subdiv 2, r 0,6–1,5, kilka do 2) w 2 warstwach
    import bmesh, random
    rnd = random.Random(GN['seed']); R = GN['ziemia_r']; z0 = GN['ziemia_z']; k = GN['kopula']
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=R, depth=z0, location=(0, 0, z0 / 2)); b = bpy.context.object; b.name = 'ziemia_baza'; daj(b, mat('ziemia_baza', GN['baza_z'], 0.9))
    bm = bmesh.new(); kl = bm.loops.layers.color.new('kol'); tpl = bmesh.new(); bmesh.ops.create_icosphere(tpl, subdivisions=2, radius=1.0)
    tv = [v.co.copy() for v in tpl.verts]; tf = [[v.index for v in f.verts] for f in tpl.faces]; tpl.free()
    for i in range(GN['grudki']):
        warstwa = 0 if i < GN['grudki'] * 0.55 else 1
        while True:
            x, y = rnd.uniform(-R, R), rnd.uniform(-R, R)
            if x * x + y * y < (R - 1.0) ** 2: break
        rr = rnd.uniform(*GN['gr_r']) if rnd.random() > 0.04 else rnd.uniform(1.4, 2.0)
        sx, sy, sz = rr * rnd.uniform(0.8, 1.4), rr * rnd.uniform(0.8, 1.25), rr * rnd.uniform(*GN['gr_plask'])
        zc = z0 + k * (1 - (x * x + y * y) / R ** 2) + (0.0 if warstwa == 0 else 0.5) + rnd.uniform(-0.3, 0.3)
        M = Matrix.Rotation(rnd.uniform(0, 6.283), 4, 'Z') @ Matrix.Rotation(rnd.uniform(-0.9, 0.9), 4, 'X')
        vs = [bm.verts.new(Vector((x, y, zc)) + (M @ Vector((c.x * sx, c.y * sy, c.z * sz)))) for c in tv]
        j_ = rnd.uniform(*GN['gr_jas']) / GN['gr_jas'][1];   # atrybut bajtowy (0–1): skala wraca w materiale
        c_ = (j_, j_ * rnd.uniform(0.9, 1.08), j_ * rnd.uniform(0.85, 1.1), 1.0)
        for f in tf:
            ff = bm.faces.new([vs[j] for j in f])
            for l in ff.loops: l[kl] = c_
    me = bpy.data.meshes.new('grudki'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('grudki', me); bpy.context.scene.collection.objects.link(o)
    tx = bpy.data.textures.new('gr_szum', 'CLOUDS'); tx.noise_scale = 1.2
    d = o.modifiers.new('szum', 'DISPLACE'); d.texture = tx; d.strength = 0.3; d.mid_level = 0.5; d.texture_coords = 'GLOBAL'
    for p in me.polygons: p.use_smooth = True
    daj(o, m_z); return [b, o]


def mat_ziemia(nazwa, kolor, rough, clear=0.0, mn=1.0):   # brąz z drobną zmianą odcienia (szum w przestrzeni obiektu); szczeliny i wierzchołki robi światło
    m = bpy.data.materials.new(nazwa); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough
    if clear: b.inputs['Coat Weight'].default_value = clear; b.inputs['Coat Roughness'].default_value = GN['coat'][1]
    t = nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 0.45; t.inputs['Detail'].default_value = 4
    r = nt.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
    c = srgb(kolor); ciem = tuple(x * 0.75 * mn for x in c[:3]) + (1,); jas = tuple(min(1, x * 1.2 * mn) for x in c[:3]) + (1,)
    e[0].position = 0.3; e[0].color = ciem; e[1].position = 0.7; e[1].color = jas
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'kol'; mx = nt.nodes.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs['Fac'].default_value = 1
    sk = nt.nodes.new('ShaderNodeVectorMath'); sk.operation = 'SCALE'; sk.inputs['Scale'].default_value = GN['gr_jas'][1]; nt.links.new(at.outputs['Color'], sk.inputs[0])
    nt.links.new(t.outputs['Fac'], r.inputs['Fac']); nt.links.new(r.outputs['Color'], mx.inputs[1]); nt.links.new(sk.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs['Color'], b.inputs['Base Color']); return m


def gn_dywan():   # ciemna ściółka pod gniazdem: forrest_ground_01 (diff + nor_gl), brzeg poszarpany (szum, rampa alfy ok. 4 j.), rzadkie kępki mchu i igły
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=160, y_subdivisions=160, size=1, location=(0, 0, 0)); o = bpy.context.object; o.name = 'dywan'
    o.scale = (140, 240, 1); bpy.ops.object.transform_apply(scale=True)
    m = bpy.data.materials.new('dywan'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; out = nt.nodes['Material Output']
    b.inputs['Roughness'].default_value = 0.9
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); s = 1 / 70.0; mp.inputs['Scale'].default_value = (s, s, s)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    td = nt.nodes.new('ShaderNodeTexImage'); td.image = bpy.data.images.load(os.path.join(TEKSTURY, 'forrest_ground_01_diff_1k.jpg')); nt.links.new(mp.outputs['Vector'], td.inputs['Vector'])
    br = nt.nodes.new('ShaderNodeBrightContrast'); br.inputs['Bright'].default_value = 0; br.inputs['Contrast'].default_value = 0.15; nt.links.new(td.outputs['Color'], br.inputs['Color'])
    mx = nt.nodes.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs['Fac'].default_value = 1; mx.inputs[2].default_value = (GN['dyw_L'],) * 3 + (1,)
    nt.links.new(br.outputs['Color'], mx.inputs[1]); nt.links.new(mx.outputs['Color'], b.inputs['Base Color'])
    tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(os.path.join(TEKSTURY, 'forrest_ground_01_nor_gl_1k.jpg')); tn.image.colorspace_settings.name = 'Non-Color'
    nt.links.new(mp.outputs['Vector'], tn.inputs['Vector']); nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.0
    nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    # alfa: elipsa (boki 66, przód 99, tył 89 j.) z szumem na brzegu
    sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sp.inputs[0])
    def mth(op, a, bb=None):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, bb)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: nt.links.new(v, n.inputs[i])
        return n.outputs[0]
    gt = mth('GREATER_THAN', sp.outputs['Y'], 0.0); ry = mth('ADD', mth('MULTIPLY', gt, GN['dyw_tyl'] - 99.0), 99.0)
    dx = mth('DIVIDE', sp.outputs['X'], 66.0); dy = mth('DIVIDE', sp.outputs['Y'], ry); d = mth('SQRT', mth('ADD', mth('MULTIPLY', dx, dx), mth('MULTIPLY', dy, dy)))
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.08; nz.inputs['Detail'].default_value = 6; nz.inputs['Roughness'].default_value = 0.65
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    d2 = mth('ADD', d, mth('MULTIPLY', mth('SUBTRACT', nz.outputs['Fac'], 0.5), 0.16))
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.98; mr.inputs['From Max'].default_value = 0.92; nt.links.new(d2, mr.inputs['Value'])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); ms = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(mr.outputs[0], ms.inputs['Fac'])
    nt.links.new(tr.outputs[0], ms.inputs[1]); nt.links.new(b.outputs[0], ms.inputs[2]); nt.links.new(ms.outputs[0], out.inputs['Surface'])
    daj(o, m)
    # kępki mchu (ok. 8% dywanu) i igły: włosie z wagą z szumu, tylko w dywanie
    def wewn(p): return (p.x / 62) ** 2 + (p.y / (GN['dyw_tyl'] - 6 if p.y > 0 else 95)) ** 2 < 1 and (p.x / 64) ** 2 + (p.y / 64) ** 2 > 0.9
    import mathutils.noise as mn_
    wlosie(o, 4000, 0.9, mat_mech('mech_dyw', ('#1c2604', '#4d6410', '#a3a82a'), 0.8), lambda p: 1.0 if wewn(p) and mn_.noise(p * 0.12) > 0.42 else 0.0, 6, 0.5, 0.18, 'kepki')
    wlosie(o, 700, 2.2, mat_mech('igly', ('#1e1208', '#4a3018', '#6a4a2a'), 0.8), lambda p: 1.0 if wewn(p) else 0.0, 0, 1.0, 0.18, 'igly')
    o.particle_systems[-1].settings.normal_factor = 0.15; o.particle_systems[-1].settings.factor_random = 1.2
    return o


def gniazdo():
    czysto(); swiatla(); s = bpy.context.scene; s.cycles.use_denoising = GN['odszum']; s.cycles.samples = GN.get('probki', s.cycles.samples)
    hm = mat_mech('mech', GN['mech'], GN['mech_jas']); m_baza = mat('wal_baza', '#1f1c03', 0.8, szum=1.2, kolor2='#3a3306')
    m_z = mat_ziemia('ziemia', GN['ziemia'], GN['gr_rough']); wal = gn_wal(m_baza, hm); ziemia = gn_ziemia(m_z); dyw = gn_dywan()
    kot = (0, 0, GN['ziemia_z'] + 0.5); kamera_tilt((0, 0, 2.0), 131, GN['tilt_h'], 4, GN['tilt'])
    # 1) grzadka: wał + ziemia; dywan niewidoczny dla kamery (zostaje odbicie światła)
    dyw.is_holdout = True; render('grzadka', kot, 4)
    # 2) grzadka_mokra: tylko ziemia, ciemniejsza i błyszcząca; wał zasłania (Holdout)
    m_m = mat_ziemia('ziemia_mokra', GN['ziemia'], 0.2, GN['coat'][0], GN['mokra'])
    daj(ziemia[1], m_m); daj(ziemia[0], mat('ziemia_baza_m', '#080300', 0.3))
    wal.is_holdout = True; render('grzadka_mokra', kot, 4)
    # 3) grzadka_dywan: ściółka z cieniem gniazda (gniazdo rzuca cień, niewidoczne dla kamery)
    wal.is_holdout = False; dyw.is_holdout = False
    for o in [wal] + ziemia: o.visible_camera = False
    render('grzadka_dywan', kot, 4)



# ===== Ptaki pierzaste (etap A 22.11.2026: gil, rudzik, sikorka według wzorów) =====
# Wspólny model: tułów w kształcie kropli i głowa jako jedna gładka bryła (pole odległości, gładkie połączenie), kolor w wierzchołkach z map stref
# (granice postrzępione szumem jak pióra), drobny wzór piór w shaderze (łuski Voronoi, delikatne prążki); osobne pióra (lotki, pokrywy, sterówki)
# jako cienkie listki z jaśniejszą stosiną, ciemniejszym brzegiem i jaśniejszym końcem; złożone skrzydła leżą na grzbiecie (pióra dopasowane do bryły).
# Kolory i kształty z pikseli arkuszy projektantki (wzór); bramka: studio/krytyk/seed-pilot/ptaki/bramka.py.
from mathutils import noise as pp_noise

PP_C = Vector((0.0, -0.3, 3.0))   # środek, z którego bryła jest gwiaździsta (promienie do powierzchni)
PP_GEO = dict(cialo_c=(0.0, 0.0, 1.3), cialo_g=(6.3, 5.3, 6.2), cialo_d=(5.8, 5.0, 6.6), glowa_c=(0.0, -0.7, 8.0), glowa_r=(3.75, 3.5, 3.5), k=2.0)


def pp_ss(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t)


def pp_elip(p, c, r):
    q = math.sqrt(((p[0] - c[0]) / r[0]) ** 2 + ((p[1] - c[1]) / r[1]) ** 2 + ((p[2] - c[2]) / r[2]) ** 2); return (q - 1) * min(r)


def pp_pole(p, G=PP_GEO):   # < 0 wewnątrz: tułów (kropla: szerszy u góry, dłuższy u dołu) ∪ głowa, gładko
    c = G['cialo_c']; t = pp_ss(-3.0, 3.0, p[2] - c[2]); rg, rd = G['cialo_g'], G['cialo_d']
    r = [rd[i] + (rg[i] - rd[i]) * t for i in range(3)]
    fb = pp_elip(p, c, r); fh = pp_elip(p, G['glowa_c'], G['glowa_r']); k = G['k']
    h = max(k - abs(fb - fh), 0.0) / k; return min(fb, fh) - h * h * k * 0.25


def pp_promien(d, c=PP_C, rmax=16.0):   # odległość od c do powierzchni wzdłuż kierunku d
    a, b = 0.0, rmax
    for _ in range(28):
        m = (a + b) / 2
        if pp_pole(c + d * m) < 0: a = m
        else: b = m
    return (a + b) / 2


def pp_na_pow(q, off=0.0):   # punkt q wypchnięty na powierzchnię bryły (+off), jeśli leży w środku; poza bryłą zostaje
    d = Vector(q) - PP_C; n = d.length
    if n < 1e-6: return Vector(q)
    d /= n; r = pp_promien(d)
    return PP_C + d * (r + off) if n < r + off else Vector(q)


def pp_lin(h, j=1.0):
    c = srgb(h); return Vector((c[0] * j, c[1] * j, c[2] * j))


def pp_szum(p, s=1.0, o=0.0):
    return pp_noise.noise(Vector((p[0] * s + o, p[1] * s + 17.3 * (1 + o), p[2] * s - 5.1)))


def pp_mat_pior(nazwa, skala=1.7, luski=0.10, prazki=0.05, bump=0.15, szorstkosc=0.72, sheen=0.15, spek=0.25):   # kolor z wierzchołków × łuski piór (Voronoi, ciemniejsza krawędź) × prążki
    m = bpy.data.materials.new(nazwa); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = szorstkosc; b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Specular IOR Level'].default_value = spek
    a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'kol'
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (skala, skala, skala * 0.7)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.feature = 'F1'; vo.inputs['Scale'].default_value = 1.0; vo.inputs['Randomness'].default_value = 0.8; nt.links.new(mp.outputs['Vector'], vo.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.15; mr.inputs['From Max'].default_value = 0.75
    mr.inputs['To Min'].default_value = 1.0 + luski * 0.4; mr.inputs['To Max'].default_value = 1.0 - luski; nt.links.new(vo.outputs['Distance'], mr.inputs['Value'])   # miękkie łuski piór: jaśniejszy środek, ciemniejszy brzeg
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 1.6; wv.inputs['Distortion'].default_value = 6.0; wv.inputs['Detail'].default_value = 3
    wv.bands_direction = 'Z'; nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    mw = nt.nodes.new('ShaderNodeMapRange'); mw.inputs['To Min'].default_value = 1.0 - prazki; mw.inputs['To Max'].default_value = 1.0 + prazki; nt.links.new(wv.outputs['Fac'], mw.inputs['Value'])
    m1 = nt.nodes.new('ShaderNodeVectorMath'); m1.operation = 'MULTIPLY'; nt.links.new(a.outputs['Color'], m1.inputs[0]); nt.links.new(mr.outputs['Result'], m1.inputs[1])
    m2 = nt.nodes.new('ShaderNodeVectorMath'); m2.operation = 'MULTIPLY'; nt.links.new(m1.outputs[0], m2.inputs[0]); nt.links.new(mw.outputs['Result'], m2.inputs[1])
    nt.links.new(m2.outputs[0], b.inputs['Base Color'])
    if bump:
        bn = nt.nodes.new('ShaderNodeBump'); bn.inputs['Strength'].default_value = bump; bn.invert = True; nt.links.new(vo.outputs['Distance'], bn.inputs['Height']); nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
    return m


def pp_mat_lotka(nazwa, szorstkosc=0.65, sheen=0.15, chorag=0.06, spek=0.3):   # pióro: kolor z wierzchołków × delikatne promienie chorągiewki (UV: u wzdłuż, v w poprzek)
    m = bpy.data.materials.new(nazwa); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = szorstkosc; b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Specular IOR Level'].default_value = spek
    a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'kol'
    uv = nt.nodes.new('ShaderNodeUVMap'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(uv.outputs['UV'], sx.inputs[0])
    av = nt.nodes.new('ShaderNodeMath'); av.operation = 'ABSOLUTE'; nt.links.new(sx.outputs['Y'], av.inputs[0])
    s1 = wm(nt, 'MULTIPLY_ADD', av.outputs[0], 3.0, sx.outputs['X']); s2 = wm(nt, 'MULTIPLY', s1, 9.0 * math.pi); sn = wm(nt, 'SINE', s2)
    f = wm(nt, 'MULTIPLY_ADD', sn, chorag, 1.0)
    m1 = nt.nodes.new('ShaderNodeVectorMath'); m1.operation = 'MULTIPLY'; nt.links.new(a.outputs['Color'], m1.inputs[0]); nt.links.new(f, m1.inputs[1])
    nt.links.new(m1.outputs[0], b.inputs['Base Color']); return m


def pp_siatka(nazwa, V, F, C, m, UV=None):
    import bmesh
    me = bpy.data.meshes.new(nazwa); me.from_pydata([tuple(v) for v in V], [], F); me.update()
    at = me.color_attributes.new('kol', 'FLOAT_COLOR', 'POINT')
    for i, c in enumerate(C): at.data[i].color = (c[0], c[1], c[2], 1.0)
    if UV is not None:
        ul = me.uv_layers.new(name='UVMap')
        for lp in me.loops: ul.data[lp.index].uv = UV[lp.vertex_index]
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(nazwa, me); bpy.context.scene.collection.objects.link(o); daj(o, m); return o


def pp_bryla(kolor, m, nlat=96, nlon=168):   # tułów i głowa: siatka szerokość × długość wokół PP_C, wierzchołki na powierzchni pola
    V, C, F = [], [], []
    for i in range(1, nlat):
        th = math.pi * i / nlat
        for j in range(nlon):
            ph = 2 * math.pi * j / nlon; d = Vector((math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)))
            V.append(PP_C + d * pp_promien(d))
    top = len(V); V.append(PP_C + Vector((0, 0, 1)) * pp_promien(Vector((0, 0, 1)))); bot = len(V); V.append(PP_C + Vector((0, 0, -1)) * pp_promien(Vector((0, 0, -1))))
    for i in range(nlat - 2):
        for j in range(nlon):
            a, b = i * nlon + j, i * nlon + (j + 1) % nlon; F.append((a, a + nlon, b + nlon, b))
    for j in range(nlon):
        F.append((top, j, (j + 1) % nlon)); o = (nlat - 2) * nlon; F.append((bot, o + (j + 1) % nlon, o + j))
    for v in V:
        e = 1e-3; n = Vector((pp_pole(v + Vector((e, 0, 0))) - pp_pole(v - Vector((e, 0, 0))), pp_pole(v + Vector((0, e, 0))) - pp_pole(v - Vector((0, e, 0))), pp_pole(v + Vector((0, 0, e))) - pp_pole(v - Vector((0, 0, e))))).normalized()
        C.append(kolor(v, n))
    o = pp_siatka('cialo', V, F, C, m)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o


def pp_pioro(nazwa, poz, kol, m, ns=10, nc=6):   # listek pióra: poz(s, c) → punkt 3D (s 0 nasada … 1 koniec, c −1 … 1 w poprzek), kol(s, c) → kolor liniowy
    V, C, UV, F = [], [], [], []
    for i in range(ns + 1):
        s = i / ns
        for j in range(nc + 1):
            c = -1 + 2 * j / nc; V.append(poz(s, c)); C.append(kol(s, c)); UV.append((s, c))
    for i in range(ns):
        for j in range(nc):
            a = i * (nc + 1) + j; F.append((a, a + 1, a + nc + 2, a + nc + 1))
    return pp_siatka(nazwa, V, F, C, m, UV)


def pp_szer(s, tip=0.32):   # zarys pióra: wąska nasada, pełna chorągiew, zaokrąglony koniec
    w = min(1.0, 0.45 + 0.55 * s / 0.35)
    if s > 1 - tip: w *= math.sqrt(max(0.0, 1 - ((s - (1 - tip)) / tip) ** 2))
    return max(w, 0.04)


def pp_kol_piora(baza, ciemny, jasny, kraniec=None, stosina=None, asym=0.55, brzeg=0.72, nasada=None, kr0=0.72):
    """Kolor listka: jedna strona chorągwi ciemniejsza (ciemny), druga jasna (jasny), ciemny cienki brzeg, jaśniejsza stosina, kraniec przy końcu."""
    B, D, J = pp_lin(baza), pp_lin(ciemny), pp_lin(jasny); K = pp_lin(kraniec) if kraniec else None; S = pp_lin(stosina) if stosina else None; N = pp_lin(nasada) if nasada else None
    def f(s, c):
        t = (1 + c * (1.0 if asym > 0 else -1.0)) / 2; col = D.lerp(B, pp_ss(0.3, 0.5, t)).lerp(J, pp_ss(0.55, 0.85, t) * min(1.0, abs(asym) * 1.6))
        if K is not None: col = col.lerp(K, pp_ss(kr0, kr0 + 0.12, s) * 0.92)
        if N is not None: col = col.lerp(N, 1 - pp_ss(0.05, 0.35, s))
        if S is not None and abs(c) < 0.2: col = col.lerp(S, 0.6)
        e = c * (1.0 if asym >= 0 else -1.0)
        if e > 0.78: col = col.lerp(J, 0.45)   # odsłonięty brzeg chorągwi jaśniejszy (rąbek)
        elif e < -0.85: col = col * brzeg
        return col
    return f


def pp_kol_lotki(baza, ciemny, jasny, kraniec=None, kr0=0.72, nasada=None):
    """Lotka od spodu (jak na arkuszu): odsłonięta połowa (c > 0) z ciemnym pasem przy stosinie i jasnym brzegiem, jaśniejszy koniec, cienki ciemny obrys."""
    B, D, J = pp_lin(baza), pp_lin(ciemny), pp_lin(jasny); K = pp_lin(kraniec) if kraniec else None; N = pp_lin(nasada) if nasada else None
    def f(s, c):
        col = B.lerp(D, pp_ss(-0.15, 0.1, c) * (1 - pp_ss(0.45, 0.65, c))).lerp(J, pp_ss(0.55, 0.8, c))
        if K is not None: col = col.lerp(K, pp_ss(kr0, kr0 + 0.14, s) * 0.9)
        if N is not None: col = col.lerp(N, 1 - pp_ss(0.0, 0.3, s))
        return col * 0.72 if abs(c) > 0.9 else col
    return f


def pp_listek_plaski(nazwa, A_, B_, sz, kol, m, y=0.0, zgiecie=0.0):   # pióro w płaszczyźnie XZ od A_ do B_ (skrzydło w locie), lekko wygięte
    A_, B_ = Vector((A_[0], 0, A_[1])), Vector((B_[0], 0, B_[1])); d = B_ - A_; L = d.length; d /= L; n = Vector((-d.z, 0, d.x))
    def poz(s, c):
        p = A_ + d * (s * L) + n * (c * sz * 0.5 * pp_szer(s)) + n * (zgiecie * math.sin(math.pi * s) * L * 0.06); p.y = y - 0.004 * abs(c); return p
    return pp_pioro(nazwa, poz, kol, m)


def pp_y_grzbiet(x, z, y_poza):   # y powierzchni grzbietu (od tyłu, +y) nad punktem (x, z); poza sylwetką: y_poza
    ys = [i * 0.25 - 1.0 for i in range(40)]; wew = [y for y in ys if pp_pole(Vector((x, y, z))) < 0]
    if not wew: return None
    a, b = max(wew), max(wew) + 0.25
    for _ in range(20):
        m_ = (a + b) / 2
        if pp_pole(Vector((x, m_, z))) < 0: a = m_
        else: b = m_
    return a


def pp_listek_na(nazwa, A_, B_, sz, kol, m, off=0.25, y_poza=3.6):   # pióro na grzbiecie: zarys w rzucie z tyłu (x, z), y na powierzchni bryły (+off); poza bryłą y_poza (nad ogonem)
    A_, B_ = Vector((A_[0], 0, A_[1])), Vector((B_[0], 0, B_[1])); d = B_ - A_; L = d.length; d /= L; n = Vector((-d.z, 0, d.x))
    def poz(s, c):
        q = A_ + d * (s * L) + n * (c * sz * 0.5 * pp_szer(s)); y = pp_y_grzbiet(q.x, q.z, y_poza)
        y = y_poza if y is None else (max(y, y_poza) if q.z < -2.0 else y); q.y = y + off - 0.05 * abs(c); return q
    return pp_pioro(nazwa, poz, kol, m)


def pp_oko(c, r, m_oko, m_blask, m_obw=None, kier=(0, -1, 0)):
    k = Vector(kier).normalized()
    if m_obw: kula(tuple(c - k * 0.05), (r * 1.22, r * 1.22, r * 1.22), m_obw, 20)
    kula(tuple(c), (r, r, r), m_oko, 24)
    kula(tuple(c + k * (r * 0.85) + Vector((-0.22 * r, 0, 0.32 * r))), (r * 0.28, r * 0.16, r * 0.28), m_blask, 10)


def pp_stozek(nazwa, baza, kier, r, dl, m, sp=(1.0, 1.0)):   # dziób: krótki stożek od podstawy w kierunku kier (sp: spłaszczenie x, z)
    k = Vector(kier).normalized(); o = walec(nazwa, r, 0.04, dl, tuple(baza + k * (dl / 2)), m=m, seg=24)
    o.rotation_euler = Vector((0, 0, 1)).rotation_difference(k).to_euler(); o.scale = (sp[0], sp[1], 1.0); return o


def pp_noga(sx, P, m):   # cienki skok i palce (trzy z przodu, jeden z tyłu), stopa na z ≈ −7,9 (sroka: dłuższe nogi, P['nogi'] = (x biodra, z biodra, x stopy, z stopy))
    hx, hz, fx, fz = P.get('nogi', (1.55, -4.3, 1.85, -7.7)); g0, g1 = Vector((sx * hx, -0.6, hz)), Vector((sx * fx, -1.0, fz))
    lina(g0, g1, 0.2, m, 'skok'); lina(g0 + Vector((0, 0.1, 0.6)), g0, 0.34, m, 'udo')
    for kx, ky in ((-0.75, -1.25), (0.0, -1.45), (0.75, -1.25), (0.0, 1.0)):
        e = g1 + Vector((kx * 1.35 + sx * 0.35, ky, -0.15)); lina(g1, e, 0.16, m, 'palec')


# Skrzydło w locie, etap B (22.11): rozpostarty wachlarz jak na arkuszach projektantki (prawe skrzydło z „lot z przodu”, obrócone osią do poziomu).
# Współrzędne wzoru w j. (x w prawo, y w dół; 15,5 × 7,1 j. jak wycinek bramki): końce lotek na zarysie wzoru, nasady na kości (ramię → dłoń),
# pokrywy jako jedna plama nad nasadami (krzywa końców dużych pokryw `pokr`), drobne pokrywy wzdłuż krawędzi natarcia. Kotwica (bark) = najbardziej
# lewy punkt sylwetki, w połowie wysokości (jak owal do 22.11); gra obraca skrzydło wokół niej.
PP_SKRZ = dict(
    kotw=(0.35, 3.7), sk=0.885,
    l2=[(0.2, 3.85), (0.95, 4.95), (2.3, 5.65), (3.55, 6.15), (5.0, 6.55), (6.55, 6.8), (8.15, 6.9)],   # lotki II rzędu i ramienne: końce
    l1=[(9.85, 6.8), (11.6, 6.3), (13.2, 5.6), (14.35, 4.6), (15.0, 3.6), (15.35, 2.55), (14.7, 1.05), (12.65, 0.3)],   # lotki I rzędu: końce
    kosc=[(1.5, 1.9), (4.0, 1.75), (7.2, 1.7), (9.2, 1.45), (10.4, 1.2)],   # nasady lotek (ramię i dłoń)
    natarcie=[(0.3, 3.3), (2.0, 1.6), (4.0, 0.55), (6.5, 0.55), (9.0, 0.85), (11.0, 0.75)],   # krawędź natarcia (górny brzeg pokryw)
    pokr=[(0.6, 3.6), (2.0, 3.4), (4.0, 3.2), (6.5, 3.1), (8.5, 2.6), (10.0, 1.8), (11.0, 1.25)],   # końce dużych pokryw (dolny brzeg plamy pokryw)
    sz2=1.7, sz1=1.45, tip2=0.34, tip1=0.5, n_pk=(11, 12, 13), sr=0.55, zb2=0.55, zb1=0.6, piv1=(9.2, 1.45), piv2=(4.0, 1.75), roz1=1.0, roz2=1.0, dl1=1.0, dl2=1.0)


def pp_kol_wach(jasna, ciemny, kraniec, ud=0.3, kr0=0.72, kr_ud=0.9):
    """Lotka skrzydła w locie (etap B): jasna chorągiew, ciemny brzeg (ud = udział szerokości po stronie c < 0, odsłoniętej spod sąsiedniego pióra), ciemny koniec od kr0, cienki obrys:
    jedno pióro = jedna jasna plama z ciemną krawędzią (bez prążków co 2 px, które na telefonie migotały kratką)."""
    J, D, K = pp_lin(jasna), pp_lin(ciemny), pp_lin(kraniec)
    def f(s, c):
        col = J.lerp(D, pp_ss(1 - 2 * ud - 0.12, 1 - 2 * ud + 0.12, -c)).lerp(K, pp_ss(kr0, kr0 + 0.1, s) * kr_ud)
        col = col.lerp(D, (1 - pp_ss(0.05, 0.4, s)) * 0.6)   # nasada pod pokrywami ciemniej (cień pod pokrywami jak na wzorze)
        return col.lerp(D, 0.55) if abs(c) > 0.86 else col
    return f


def pp_lamana(pkt, x):   # y łamanej pkt [(x, y)…] w punkcie x (poza zakresem: wartość skrajna)
    if x <= pkt[0][0]: return pkt[0][1]
    for (x0, y0), (x1, y1) in zip(pkt, pkt[1:]):
        if x <= x1: return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return pkt[-1][1]


def pp_po_luku(pkt, t):   # punkt łamanej w ułamku t jej długości
    d = [math.dist(a, b) for a, b in zip(pkt, pkt[1:])]; L = sum(d) * min(max(t, 0.0), 1.0)
    for (a, b), di in zip(zip(pkt, pkt[1:]), d):
        if L <= di: return (a[0] + (b[0] - a[0]) * L / di, a[1] + (b[1] - a[1]) * L / di)
        L -= di
    return pkt[-1]


def pp_listek_lot(nazwa, A_, B_, sz, kol, m, y=0.0, zgiecie=0.0, tip=0.32):   # pióro w płaszczyźnie XZ (jak pp_listek_plaski), koniec zwężony według tip
    A_, B_ = Vector((A_[0], 0, A_[1])), Vector((B_[0], 0, B_[1])); d = B_ - A_; L = d.length; d /= L; n = Vector((-d.z, 0, d.x))
    def poz(s, c):
        p = A_ + d * (s * L) + n * (c * sz * 0.5 * pp_szer(s, tip)) + n * (zgiecie * math.sin(math.pi * s) * L * 0.06); p.y = y - 0.004 * abs(c); return p
    return pp_pioro(nazwa, poz, kol, m, ns=12)


def pp_skrzydlo_lot(P):   # skrzydło w locie od przodu (spód, jak na wzorze): wachlarz lotek wokół kotwicy w barku (0, 0, 0)
    przed0 = set(bpy.data.objects); W = dict(P['skrz_lot']); W.update(json.loads(os.environ.get('PP_SKRZ_LOT', '{}'))); K = dict(PP_SKRZ); K.update(W.get('ksztalt', {})); ml = pp_mat_lotka('lotka_' + P['g'], chorag=W.get('chorag', 0.03)); kol = {}   # PP_SKRZ_LOT: strojenie barw wachlarza (render jednego gatunku)
    for n in ('lotki1', 'lotki2', 'duze', 'srednie', 'drobne'):
        if n.startswith('lotki') and 'w' + n[-1] in W: f = pp_kol_wach(*W['w' + n[-1]][:3], ud=W['w' + n[-1]][3], kr0=W['w' + n[-1]][4], kr_ud=W['w' + n[-1]][5] if len(W['w' + n[-1]]) > 5 else 0.9)
        elif n.startswith('lotki'): f = pp_kol_lotki(*W[n][:3], kraniec=W[n][3] if len(W[n]) > 3 else None, kr0=W.get('kr0', 0.72))
        elif 'p_' + n in W: f = pp_kol_wach(*W['p_' + n][:3], ud=W['p_' + n][3], kr0=W['p_' + n][4], kr_ud=W['p_' + n][5])   # pokrywy etapu B: jednolita plama
        else: f = pp_kol_piora(W[n][2], W[n][1], W[n][2], kraniec=W[n][3] if len(W[n]) > 3 else None, nasada=W[n][1], asym=0.3)
        if W.get('prazki', {}).get(n): f = pp_prazki(f, *W['prazki'][n])   # sójka: lusterko w czarne prążki
        kol[n] = (lambda s, c, f=f: f(s, c) * W.get('jas_b', 0.5))   # płaszczyzna skrzydła patrzy w kamerę i łapie pełne światło: kolor ciemniej (kalibracja do arkusza)
    K.update(json.loads(os.environ.get('PP_KSZTALT', '{}')))   # strojenie kształtu wachlarza bez zmiany pliku (render jednego gatunku)
    for kl, kp, kr, kd in (('l1', 'piv1', 'roz1', 'dl1'), ('l2', 'piv2', 'roz2', 'dl2')):   # sójka 24.11: przerwy w wachlarzu przez kąt rozwarcia (końce obrócone wokół nasady, szerokość piór bez zmian)
        if K.get(kr, 1.0) != 1.0 or K.get(kd, 1.0) != 1.0:
            px_, py_ = K[kp]; kat = [math.atan2(t[1] - py_, t[0] - px_) for t in K[kl]]; sr_ = sum(kat) / len(kat)
            K[kl] = [(px_ + math.hypot(t[0] - px_, t[1] - py_) * K.get(kd, 1.0) * math.cos(sr_ + (a_ - sr_) * K.get(kr, 1.0)), py_ + math.hypot(t[0] - px_, t[1] - py_) * K.get(kd, 1.0) * math.sin(sr_ + (a_ - sr_) * K.get(kr, 1.0))) for t, a_ in zip(K[kl], kat)]
    kx, ky = K['kotw']; sk = K['sk']
    def Q(p): return ((p[0] - kx) * sk, (ky - p[1]) * sk)   # wzór (x, y w dół) → płaszczyzna skrzydła (x, z w górę), kotwica w (0, 0)
    y = [0.0]
    def dalej(): y[0] -= 0.012; return y[0]
    kosc = K['kosc']; n2, n1 = len(K['l2']), len(K['l1'])
    nas2 = [pp_po_luku(kosc[:3], 0.5 + (i / (n2 - 1) - 0.5) * K['zb2']) for i in range(n2)]   # nasady lotek II rzędu ściśnięte na środku ramienia: wachlarz
    nas1 = [pp_po_luku(kosc[2:], 0.5 + (i / (n1 - 1) - 0.5) * K['zb1']) for i in range(n1)]   # nasady lotek I rzędu na środku dłoni
    for i, (a, t) in enumerate(zip(nas2, K['l2'])):   # od ciała do nadgarstka: dalsze pióro przykrywa bliższe
        pp_listek_lot('l2_%d' % i, Q(a), Q(t), K['sz2'] * sk, kol['lotki2'], ml, y=dalej(), zgiecie=0.25, tip=K['tip2'])
    for i, (a, t) in enumerate(zip(nas1, K['l1'])):   # lotki I rzędu: od nadgarstka (wewnętrzne) do skrajnej, końce zwężone, wachlarz z przerwami
        pp_listek_lot('l1_%d' % i, Q(a), Q(t), K['sz1'] * sk * (1 - 0.25 * i / (n1 - 1)), kol['lotki1'], ml, y=dalej(), zgiecie=-0.3, tip=K['tip1'])
    nat = K['natarcie']
    for rz, (nazwa, n_, f1, f0, sz) in enumerate((('duze', K['n_pk'][0], 1.0, 0.45, 1.45), ('srednie', K['n_pk'][1], K['sr'], 0.12, 1.3), ('drobne', K['n_pk'][2], 0.3, -0.1, 1.15))):
        x0, x1 = nat[0][0] + 0.4, K['pokr'][-1][0] - 0.3 * rz   # pokrywy: jedna plama z trzech rzędów; końce na krzywej pokr (duże), w ułamku f1 drogi od krawędzi natarcia
        for i in reversed(range(n_)):
            x = x0 + (x1 - x0) * i / (n_ - 1); yn, yp = pp_lamana(nat, x), pp_lamana(K['pokr'], x)
            a = (x, max(yn + 0.15, yn + f0 * (yp - yn))); t = (x + (x - 5.5) * 0.2 * f1, yn + f1 * (yp - yn))   # końce rozchodzą się od środka wachlarza
            if t[1] - a[1] > 0.5: pp_listek_lot('pk%d_%d' % (rz, i), Q(a), Q(t), sz * sk, kol[nazwa], ml, y=dalej(), tip=0.45)
    for i in range(4):   # nasada przy ciele: pióra ramienne od krawędzi natarcia do kotwicy (wypełniają lewy skos jak na wzorze)
        a = pp_po_luku(nat[:2], i / 3); b = (0.55 + 0.3 * i, 3.3 - 0.35 * i)
        pp_listek_lot('pb_%d' % i, Q(a), Q(b), 1.3 * sk, kol['srednie'], ml, y=dalej(), tip=0.4)
    R = Matrix.Rotation(-TILT, 4, 'X') @ Matrix.Diagonal((W.get('sz_x', 1.0), 1.0, W.get('sz_z', 1.0), 1.0))   # płaszczyzna skrzydła prostopadle do kamery, kotwica w barku
    for o in set(bpy.data.objects) - przed0:   # tylko pióra skrzydła (sójka z boku: tułów już stoi w scenie)
        if o.type == 'MESH': o.matrix_world = R @ o.matrix_world


def pp_ptak(P, widok):   # tułów, głowa, oczy, dziób, nogi, ogon i złożone skrzydła; widok 'tyl' = ten sam ptak obrócony o 180° wokół Z
    g = P['g']; mc = pp_mat_pior('pior_' + g, **P.get('pior', {})); ml = pp_mat_lotka('lotka_' + g, chorag=0.14)
    przed = set(bpy.data.objects)
    pp_bryla(P['kolor'], mc)
    G = PP_GEO; gc = Vector(G['glowa_c'])
    for sx in (-1, 1):   # oczy na powierzchni głowy
        d = Vector((sx * P.get('oko_x', 0.47), -0.86, P.get('oko_z', 0.17))).normalized(); q = gc + d * 4.0
        while pp_pole(q) > 0: q -= d * 0.02
        pp_oko(q - d * 0.18 + Vector((0, 0, 0)), P['oko_r'], mat('oko_' + g, '#0a0a0b', 0.08), emisja(mat('blask_' + g, '#ffffff', 0.2), '#ffffff', 2.0), mat('obw_' + g, P['oko_obw'], 0.45) if P.get('oko_obw') else None, kier=d)
    d = Vector((0, -1, -0.12)).normalized(); q = gc + d * 4.0
    while pp_pole(q) > 0: q -= d * 0.02
    D = P['dziob']; md = mat('dziob_' + g, D['kol'], 0.32, 0, sheen=0.2)
    pp_stozek('dziob', q - d * 0.35, d, D['r'], D['dl'] + 0.35, md, sp=D.get('sp', (1.0, 0.85)))
    mn = mat('noga_' + g, P['noga'], 0.55)
    for sx in (-1, 1):
        if not P.get('bez_nog'): pp_noga(sx, P, mn)
    T = P['ogon']; nT = T['n']; bx, by, bz = T.get('baza', (0.9, 3.0, -2.3))   # ogon: wachlarz sterówek za tułowiem, w dół i lekko do tyłu
    for i in sorted(range(nT), key=lambda i: -abs(i - (nT - 1) / 2)) if T.get('grad') else range(nT):   # sroka: ogon stopniowany (środkowe najdłuższe, na wierzchu)
        u = (i / (nT - 1)) * 2 - 1; dl = T['dl'] * (1 - T.get('grad', 0.0) * u * u); baza = Vector((u * bx, by, bz)); kon = Vector((u * T['roz'], by + dl * T.get('odch', 0.55), bz - dl))
        kk = pp_kol_piora(*T['kol'][:3], kraniec=T['kol'][3] if len(T['kol']) > 3 else None, asym=0.55 if u < 0 else -0.55)
        if T.get('biale_brzegi') and abs(u) > 0.85: kk = pp_kol_piora(T['biale_brzegi'], T['kol'][1], T['biale_brzegi'])
        if T.get('kol_kon'): kk = (lambda s, c, f=kk, K=pp_lin(T['kol_kon']), k0=T.get('kon0', 0.55): f(s, c).lerp(K, pp_ss(k0, 1.0, s) * 0.85))   # opalizacja (sroka): koniec pióra w innym odcieniu
        if T.get('bok'): baza = Vector((u * 0.3, by + u * 0.5, bz)); kon = Vector((u * 0.4, by + dl * T.get('odch', 0.55) + u * T['bok'], bz - dl))   # sójka z boku: wachlarz w pionie
        dd = (kon - baza); L = dd.length; dd /= L; nn = dd.cross(Vector((1, 0, 0)) if T.get('bok') else Vector((0, -1, 0))).normalized()
        def poz(s, c, baza=baza, dd=dd, L=L, nn=nn, u=u):
            p = baza + dd * (s * L) + nn * (c * T['sz'] * 0.5 * pp_szer(s, 0.25)); p.y += 0.12 * (1 - abs(u)) - 0.03 * abs(c) + T.get('nad', 0.0) * (1 - abs(u)); return p
        pp_pioro('ster_%d' % i, poz, kk, ml)
    mz = pp_mat_lotka('zl_' + g, **P['mat_zl']) if P.get('mat_zl') else ml   # sójka 24.11: czarne lotki złożone matowe (bez połysku, L ok. 15 jak we wzorze)
    for sx in (() if P.get('bez_zl') else (-1, 1)):   # złożone skrzydła na grzbiecie (rzut z tyłu: x, z; y na powierzchni)
        for k, (a, b, sz, kol, off) in enumerate(P['zlozone'](sx)):
            pp_listek_na('zl_%d_%d' % (sx, k), a, b, sz, kol, mz, off=off)
    if P.get('extra'): P['extra'](widok)
    if widok == 'tyl':
        R = Matrix.Rotation(math.pi, 4, 'Z')
        for o in set(bpy.data.objects) - przed:
            if o.parent is None: o.matrix_world = R @ o.matrix_world


PP_PAD = dict(S=(0.2, 5.0), T=(6.4, -4.4), W=4.8, sp=0.32, gr=0.75, kol=('#86603e', '#4a2e18', '#c49a6c'), pasy=2.6)


def pp_skrzydlo_gladkie(sx, m, D):   # 11.12 (3) okładka EW: złożone skrzydło rudzika z boku jak na wzorze okładki: gładka poduszka na boku tułowia (kropla od barku w dół i do tyłu), koniec wystaje nad ogon
    S, T = Vector(D['S']), Vector(D['T']); a = T - S; L = a.length; a /= L; n = Vector((-a.y, a.x))   # rzut z boku (y do tyłu, z w górę); +c: górna, tylna krawędź
    ns, nc = 44, 18; V, C, F = [], [], []; baza, ciem, kraj = pp_lin(D['kol'][0]), pp_lin(D['kol'][1]), pp_lin(D['kol'][2]); ost = [None] * (nc + 1)
    def grad(q):
        e = 1e-3; return Vector(tuple(pp_pole(q + Vector(t) * e) - pp_pole(q - Vector(t) * e) for t in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))).normalized()
    for i in range(ns + 1):
        s = i / ns; w = D['W'] * 0.5 * ((s / D['sp']) ** 0.5 if s < D['sp'] else ((1 - s) / (1 - D['sp'])) ** 0.85 * 0.97 + 0.03)
        for j in range(nc + 1):
            c = -1 + 2 * j / nc; y, z = S + a * (s * L) + n * (c * w); x = sx * 14.0
            while sx * x > 0 and pp_pole(Vector((x, y, z))) > 0: x -= sx * 0.04
            if sx * x > 0:
                lo, hi = x, x + sx * 0.04
                for _ in range(12):
                    mid = (lo + hi) / 2
                    if pp_pole(Vector((mid, y, z))) > 0: hi = mid
                    else: lo = mid
                q = Vector((hi, y, z)); nr = grad(q); ost[j] = (q.x, nr)
            else: q = Vector((ost[j][0] if ost[j] else sx * 2.0, y, z)); nr = ost[j][1] if ost[j] else Vector((sx, 0, 0))   # koniec poza obrysem tułowia: dalej w tej samej odległości od osi
            t = 0.05 + D['gr'] * math.sqrt(max(0.0, 1 - c * c)) * pp_ss(0.0, 0.22, s) * (1 - 0.6 * pp_ss(0.6, 1.0, s))
            V.append(q + nr * t)
            k = ((c + 1) * D['pasy'] + 0.3 * s) % 1.0; pas = pp_ss(0.3, 0.6, s) * (1 - pp_ss(0.0, 0.14, min(k, 1 - k)))   # lotki: ciemne szczeliny wzdłuż skrzydła w dolnej połowie
            col = baza.lerp(kraj, pp_ss(0.35, 1.0, c) * 0.55 + pp_ss(0.75, 1.0, s) * 0.25).lerp(ciem, max(pas * 0.7, pp_ss(0.8, 1.0, -c) * 0.45))
            C.append(col)
    for i in range(ns):
        for j in range(nc):
            q0 = i * (nc + 1) + j; f = (q0, q0 + 1, q0 + nc + 2, q0 + nc + 1); F.append(f if sx > 0 else f[::-1])
    o = pp_siatka('skrz_gl_%d' % sx, V, F, C, m)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o


def pp_render(P, gat_klucze):   # PP_WIDOKI=przod,tyl,skrzydlo (podgląd jednego widoku, np. z --cel)
    wid = os.environ.get('PP_WIDOKI', 'przod,tyl,skrzydlo').split(',')
    for widok, klucz in zip(('przod', 'tyl'), gat_klucze[:2]):
        if widok not in wid: continue
        czysto(); swiatla(); pp_ptak(P, widok)
        kamera((0, 0, P.get('kam_z', 1 - (P['h'] - 22) / 2)), P['w'], P['h'], 4); render(klucz, (0, 0, 0), 4)
    if 'skos' in wid:   # 11.12 okładka EW (wzór okładki): ten sam model pod skosem, pierś i dziób w lewo, głowa lekko w górę
        for kz, kx, *bz in json.loads(os.environ.get('PP_SKOS', '[[-40, -8]]')):   # trzeci element 1: bez złożonych skrzydeł (liście na grzbiecie są pod rzut z przodu i pod skosem odstają)
            czysto(); swiatla(); przed = set(bpy.data.objects); Q = dict(P, bez_zl=True) if bz and bz[0] in (1, 4) else P
            NAD = dict(bz[1]) if bz and len(bz) > 1 else {}; Q = dict(Q); Q.update(NAD.pop('P', {})); geo0 = dict(PP_GEO); PP_GEO.update(NAD.pop('geo', {})); PP_KOL_RUD.clear(); PP_KOL_RUD.update(NAD.pop('kol_rud', {}))   # 11.12 (4): okładka, rudzik na grzędzie jak na wzorze okładki (krótkie nogi, jaśniejszy brąz), model gry bez zmian
            pp_ptak(Q, 'przod')
            if bz and bz[0] in (2, 3):   # 11.12 (2) partner: rudzik jak na wzorze, skrzydło przylega do boku; 2: przyklejone tylko na tułowiu (końce nad ogonem bez zmian), 3: całe
                cialo = bpy.data.objects.get('cialo')
                for sx in (-1, 1):
                    for k, el in enumerate(P['zlozone'](sx)):
                        o = bpy.data.objects.get('zl_%d_%d' % (sx, k))
                        if not o or not cialo: continue
                        vg = o.vertex_groups.new(name='przyl')
                        for v in o.data.vertices:
                            zw = (o.matrix_world @ v.co).z; vg.add([v.index], 1.0 if bz[0] == 3 else pp_ss(-3.4, -1.6, zw), 'REPLACE')
                        md_ = o.modifiers.new('przyl', 'SHRINKWRAP'); md_.target = cialo; md_.wrap_method = 'NEAREST_SURFACEPOINT'; md_.wrap_mode = 'OUTSIDE_SURFACE'
                        md_.offset = el[4] * 0.6; md_.vertex_group = 'przyl'
            if bz and bz[0] == 4:   # 11.12 (3) partner: „rudzik … wyglada zupelnie inaczej niz na wzorze okładki”: z boku jedno oko, gładkie złożone skrzydło przylega do boku, koniec nad ogonem
                bpy.context.view_layer.update()
                for o in [o for o in set(bpy.data.objects) - przed if o.type == 'MESH' and o.active_material and o.active_material.name.split('_')[0] in ('oko', 'blask', 'obw')]:
                    if sum((o.matrix_world @ v.co).x for v in o.data.vertices) < 0: bpy.data.objects.remove(o)   # dalsze oko (lewa strona ptaka) z boku tylko wystaje z obrysu głowy
                D = dict(PP_PAD); D.update(NAD)
                for sx in (-1, 1): pp_skrzydlo_gladkie(sx, bpy.data.materials['pior_' + P['g']], D)
            PP_GEO.clear(); PP_GEO.update(geo0); PP_KOL_RUD.clear()
            R = Matrix.Rotation(math.radians(kz), 4, 'Z') @ Matrix.Rotation(math.radians(kx), 4, 'X')
            for o in set(bpy.data.objects) - przed:
                if o.parent is None: o.matrix_world = R @ o.matrix_world
            kamera((0, 0, P.get('kam_z', 1 - (P['h'] - 22) / 2)), P['w'] * 1.4, P['h'] * 1.15, 4)
            render('%s_skos_%d_%d%s' % (gat_klucze[0].rsplit('_', 1)[0], abs(kz), abs(kx), {1: '_bz', 2: '_prz', 3: '_przc', 4: '_gl' + (str(bz[1].get('nr', '')) if len(bz) > 1 else '')}.get(bz[0], '') if bz else ''), (0, 0, 0), 4)
    if 'skrzydlo' in wid:
        czysto(); swiatla(); pp_skrzydlo_lot(P)
        kamera((8.0, 0, 0), 18, 9, 4); render(gat_klucze[2], (0, 0, 0), 4)


PP_BOK = dict(ogon_bok=1.2, th_cialo=76.0, th_glowa=14.0, z0=2.0, z1=9.5, piv=(0.0, 3.0, 6.2), dziob=(13.5, 1.5), bark=(-3.2, 2.4, 4.6), sk_k=1.0, sk_kat=30.0, zl_k=0.72, zl_kat=-12.0, zl_y=-7.2,
              geo=dict(cialo_g=(6.0, 4.5, 6.8), cialo_d=(5.5, 4.2, 7.6), glowa_r=(3.0, 2.9, 2.7), glowa_c=(0.0, -1.5, 7.2)), oko_x=1.5, oko_z=0.2, oko_obw='#3a3640', oko_r=0.6,
              was=dict(was_x0=2.3, was_k=0.5, was_sz=0.48, was_y=0.2, was_z0=5.9))   # 24.11 r3: z boku dłuższy, smuklejszy tułów, mniejsza i niżej osadzona głowa, ciemne oko z błyskiem, krótki czarny wąs pod okiem
PP_BOK.update(json.loads(os.environ.get('PP_BOK', '{}')))


def pp_bok_przeksztalc(obj, B):   # stojący ptak (dziób −y) → lot z boku: tułów pochylony do poziomu, głowa prawie prosto (gięcie na szyi), dziób w +x
    bpy.context.view_layer.update(); piv = Vector(B['piv']); Rz = Matrix.Rotation(math.pi / 2, 3, 'Z')   # macierze świeżych obiektów (dziób: stożek z obrotem)
    def f(p):
        t = pp_ss(B['z0'], B['z1'], p.z); a = math.radians(B['th_cialo'] * (1 - t) + B['th_glowa'] * t); d = p - piv
        return Rz @ (piv + Vector((d.x, d.y * math.cos(a) - d.z * math.sin(a), d.y * math.sin(a) + d.z * math.cos(a))))
    for o in obj:
        if o.type != 'MESH': continue
        mw = o.matrix_world.copy(); inv = mw.inverted()
        for v in o.data.vertices: v.co = inv @ f(mw @ v.co)
        o.data.update()
    return f


def pp_skrzydlo_bok(P, k, kat, przes=Vector((0, 0, 0))):   # skrzydło w locie (ten sam wachlarz piór co przodem) widziane z boku: lustro, obrót w płaszczyźnie o kat, nasada w (0, 0, 0) + przes
    przed = set(bpy.data.objects); pp_skrzydlo_lot(P); R = Matrix.Rotation(-TILT, 4, 'X')
    M = Matrix.Translation(przes) @ R @ Matrix.Rotation(math.radians(kat), 4, 'Y') @ Matrix.Diagonal((-k, k, k, 1.0)) @ R.inverted()
    for o in set(bpy.data.objects) - przed:
        if o.type == 'MESH': o.matrix_world = M @ o.matrix_world


def pp_bok(P):   # sójka z boku: pt_sojka_bok_lot (bez skrzydeł), pt_sojka_bok (ze złożonym skrzydłem), pt_sojka_skrzydlo_bok (nasada w barku); kotwica jak w grze (dziób w (13,5; −1,5) od kotwicy)
    B = PP_BOK
    for klucz, zl in (('pt_sojka_bok_lot', False), ('pt_sojka_bok', True)):
        geo0, soj0 = dict(PP_GEO), dict(PP_SOJKA); PP_GEO.update({k: tuple(v) for k, v in B['geo'].items()}); PP_SOJKA.update(B['was'])   # 24.11 r3: z boku smuklejszy, dłuższy tułów i mniejsza głowa; wąs zawinięty na bok głowy
        czysto(); swiatla(); Q = dict(P); Q.update(bez_nog=True, bez_zl=True, ogon=dict(P['ogon'], bok=B['ogon_bok']), oko_x=B['oko_x'], oko_z=B['oko_z'], oko_obw=B.get('oko_obw', P.get('oko_obw')), oko_r=B.get('oko_r', P['oko_r'])); PP_SOJKA['bok'] = 1; przed = set(bpy.data.objects); pp_ptak(Q, 'przod'); nowe = set(bpy.data.objects) - przed
        f = pp_bok_przeksztalc(nowe, B)
        dz = [o for o in nowe if o.name.startswith('dziob')]; tip = max((o.matrix_world @ v.co for o in dz for v in o.data.vertices), key=lambda q: q.x)
        cel = Vector((B['dziob'][0], tip.y, B['dziob'][1] / math.cos(TILT))); T = Matrix.Translation(cel - tip)
        for o in nowe: o.matrix_world = T @ o.matrix_world
        bark = T @ f(Vector(B['bark']))
        if zl: pp_skrzydlo_bok(P, B['zl_k'], B['zl_kat'], Vector((bark.x, B['zl_y'], bark.z)))
        kamera((-0.5, 0, 1.5), 32, 20, 4); render(klucz, (0, 0, 0), 4); PP_SOJKA.clear(); PP_SOJKA.update(soj0); PP_GEO.clear(); PP_GEO.update(geo0)
        s = bpy.context.scene; bpy.context.view_layer.update(); co = world_to_camera_view(s, s.camera, bark); ct = world_to_camera_view(s, s.camera, T @ tip)
        print('BOK', klucz, 'bark px', round(co.x * s.render.resolution_x, 2), round((1 - co.y) * s.render.resolution_y, 2), 'dziob px', round(ct.x * s.render.resolution_x, 2), round((1 - ct.y) * s.render.resolution_y, 2), 'bark world', tuple(round(c, 2) for c in bark))
    czysto(); swiatla(); pp_skrzydlo_bok(P, B['sk_k'], B['sk_kat'])
    kamera((-6.0, 0, 3.0), 18, 16, 4); render('pt_sojka_skrzydlo_bok', (0, 0, 0), 4)


def pp_kol_gil(v, n):   # strefy gila (arkusz projektantki): czarna czapka od dzioba po kark i podbródek, ceglasta pierś i policzki, szary grzbiet, biały kuper, jasny spód
    x, y, z = v; j = pp_szum(v, 1.4) * 0.6; j2 = pp_szum(v, 3.4, 2.0) * 0.3
    czap, czer, czer2, szary, biel, biel2 = pp_lin('#0a090b'), pp_lin('#dc4019'), pp_lin('#c13212'), pp_lin('#67626a'), pp_lin('#d8c8bc'), pp_lin('#8f5a3a')
    zc = 7.25 + min(1.0, max(0.0, (y + 3.6) / 6.0)) * 2.2 + 0.25 * abs(x) / 3.5
    m_cap = pp_ss(-0.22, 0.22, z - zc - j - j2)
    m_pod = pp_ss(-0.2, 0.2, 1.25 + 0.3 * j - abs(x)) * pp_ss(-0.2, 0.2, -1.9 - y) * pp_ss(-0.2, 0.2, z - 6.35 - j2)   # czarny podbródek przy dziobie
    m_gr = pp_ss(-0.3, 0.3, y - (1.25 - 0.25 * min(7.0, max(-2.0, z)) + j + j2))
    m_sp = pp_ss(-0.3, 0.3, (-2.55 + 0.45 * j + j2 + 0.12 * abs(x)) - z)
    c = czer.lerp(czer2, pp_ss(3.0, -2.0, z))
    c = c.lerp(biel.lerp(biel2, pp_ss(-2.5, -4.1, z)), m_sp)   # jasny spód, niżej szarobeżowy w cieniu (jak na wzorze)
    c = c.lerp(szary.lerp(biel, pp_ss(-0.9, -1.5, z + j2)), m_gr)   # grzbiet szary, kuper biały
    return c.lerp(czap, max(m_cap, m_pod))


def pp_zlozone_gil(sx):   # złożone skrzydło gila w rzucie z tyłu: czarne lotki zbiegają się nad ogonem, czarne pokrywy, szeroki biały pasek (końce dużych pokryw)
    cz, ci, kr = '#111013', '#060507', '#4a484e'; L = []
    for i in range(7):   # lotki: od zewnątrz do środka (wewnętrzne na wierzchu), końce schodzą nad ogon
        L.append(((sx * (5.5 - i * 0.7), 3.5 - i * 0.2), (sx * (3.6 - i * 0.53), -3.4 - i * 0.2), 2.3, pp_kol_piora(cz, ci, kr, asym=0.5 * sx), 0.18 + 0.04 * i))
    for i in range(8):   # duże pokrywy z białym końcem: szeroki biały pasek
        L.append(((sx * (2.0 + i * 0.47), 4.8 - i * 0.12), (sx * (1.8 + i * 0.55), 2.3 - i * 0.12), 1.7, pp_kol_piora(cz, ci, kr, kraniec='#f3efec', asym=0.4 * sx, kr0=0.5), 0.5))
    for i in range(7):   # średnie pokrywy
        L.append(((sx * (2.6 + i * 0.3), 5.5 - i * 0.12), (sx * (2.6 + i * 0.45), 3.9 - i * 0.15), 1.5, pp_kol_piora(cz, ci, kr, asym=0.4 * sx), 0.62))
    return L


PP_KOL_RUD = {}   # 11.12 okładka: nadpisanie kolorów rudzika w jednym wariancie skosu


def pp_kol_rudzik(v, n):   # strefy rudzika (arkusz projektantki): brązowa czapka i grzbiet, pomarańczowa twarz i pierś w niebieskoszarej obwódce, biały brzuch
    x, y, z = v; j = pp_szum(v, 1.4) * 0.6; j2 = pp_szum(v, 3.4, 2.0) * 0.3
    braz, braz2, pom, pom2, szn, biel, biel2 = (pp_lin(PP_KOL_RUD.get(k, h)) for k, h in (('braz', '#8e5d30'), ('braz2', '#7c5029'), ('pom', '#cc4c06'), ('pom2', '#b9430a'), ('szn', '#8f969e'), ('biel', '#c2ae9a'), ('biel2', '#97806c')))
    m_f = pp_ss(-0.4, 0.4, -1.6 - y + 0.4 * j) * pp_ss(-0.4, 0.4, 3.5 - z)   # przód tułowia (brzuch); głowa i grzbiet brązowe
    c = braz.lerp(braz2, pp_ss(2.0, -4.0, z)).lerp(biel.lerp(biel2, pp_ss(-1.5, -4.3, z + j2)), m_f)
    zb = -0.2 + 0.1 * x * x + 0.5 * j + j2; zc = 9.55 + 0.6 * min(1.0, max(0.0, (y + 3.0) / 3.0)) + j2   # dół śliniaka, linia czapki nad okiem
    m_or = pp_ss(-0.25, 0.25, -2.5 - y + 0.3 * j) * pp_ss(-0.25, 0.25, z - zb) * pp_ss(-0.2, 0.2, zc - z)
    m_brz = pp_ss(-0.3, 0.3, -1.75 - y + 0.3 * j) * pp_ss(-0.3, 0.3, z - zb + 0.6) * pp_ss(-0.2, 0.2, zc + 0.3 - z)
    c = c.lerp(szn, m_brz * 0.85).lerp(pom.lerp(pom2, pp_ss(5.0, 1.0, z)), m_or)
    return c


def pp_zlozone_rudzik(sx):   # złożone skrzydło rudzika z tyłu: brązowe lotki nad ogonem, pokrywy z płowymi końcami (bez białego paska)
    cz, ci, kr = '#7a5232', '#3e2814', '#b58a5e'; L = []
    for i in range(7):
        L.append(((sx * (5.5 - i * 0.7), 3.5 - i * 0.2), (sx * (3.6 - i * 0.53), -3.2 - i * 0.2), 2.3, pp_kol_piora(cz, ci, kr, asym=0.5 * sx), 0.18 + 0.04 * i))
    for i in range(8):
        L.append(((sx * (2.0 + i * 0.47), 4.8 - i * 0.12), (sx * (1.8 + i * 0.55), 2.3 - i * 0.12), 1.7, pp_kol_piora('#6e4526', '#3a2312', '#a87a4e', kraniec='#b88c5c', asym=0.4 * sx, kr0=0.72), 0.5))
    for i in range(7):
        L.append(((sx * (2.6 + i * 0.3), 5.5 - i * 0.12), (sx * (2.6 + i * 0.45), 3.9 - i * 0.15), 1.5, pp_kol_piora('#7c4e28', '#3e2611', '#b48552', kraniec='#c4925c', asym=0.4 * sx, kr0=0.72), 0.62))
    return L


def pp_kol_sikorka(v, n):   # strefy bogatki (arkusz projektantki): czarna głowa z białymi policzkami, czarna obroża i pas przez żółtą pierś, oliwkowy grzbiet
    x, y, z = v; j = pp_szum(v, 1.4) * 0.6; j2 = pp_szum(v, 3.4, 2.0) * 0.3; ax = abs(x)
    cz, zol, zol2, oliw, oliw2, biel = (pp_lin(h) for h in ('#0a0907', '#e0b40c', '#b98f10', '#7e6c18', '#6e6a40', '#efece8'))
    m_f = pp_ss(-0.4, 0.4, -1.0 - y + 0.4 * j)   # przód: żółta pierś; tył: oliwkowy grzbiet
    c = oliw.lerp(oliw2, pp_ss(0.5, -3.5, z + j2)).lerp(zol.lerp(zol2, pp_ss(2.5, -3.5, z + j2)), m_f)
    m_glowa = pp_ss(-0.2, 0.2, z - 5.95 - 0.25 * j2 + 0.35 * min(1.0, max(0.0, (y + 1.0) / 3.0)))   # czarna głowa z obrożą (z tyłu niżej)
    sz_pas = 0.75 + 0.3 * max(0.0, 1.5 - z) + 0.25 * j   # pas przez pierś, rozszerza się ku brzuchowi
    m_pas = pp_ss(-0.2, 0.2, sz_pas - ax) * pp_ss(-0.3, 0.3, -1.5 - y) * pp_ss(-0.3, 0.3, z + 4.2)
    m_gard = pp_ss(-0.2, 0.2, 1.2 - ax) * pp_ss(-0.3, 0.3, -2.0 - y)   # czarne gardło pod dziobem
    c = c.lerp(cz, max(m_glowa, m_pas, m_gard))
    m_pol = pp_ss(-0.18, 0.18, ax - 0.95 - 0.15 * j2 - 0.25 * max(0.0, 6.9 - z)) * pp_ss(-0.2, 0.2, z - 6.05 + 0.15 * j2) * pp_ss(-0.2, 0.2, 8.45 - z) * pp_ss(-0.3, 0.3, 1.2 - y)   # biały policzek pod okiem
    m_kark = pp_ss(-0.2, 0.2, 0.45 - ax - 0.4 * abs(z - 7.0)) * pp_ss(-0.3, 0.3, y - 2.0)   # biała plamka na karku
    return c.lerp(biel, max(m_pol, m_kark))


def pp_zlozone_sikorka(sx):   # złożone skrzydło bogatki z tyłu: niebieskoszare lotki z jasnymi brzegami, ciemne pokrywy z białym paskiem
    cz, ci, kr = '#363d4d', '#181b22', '#6b7488'; L = []
    for i in range(7):
        L.append(((sx * (5.1 - i * 0.5), 3.5 - i * 0.2), (sx * (3.9 - i * 0.4), -3.4 - i * 0.2), 2.3, pp_kol_piora(cz, ci, kr, asym=0.5 * sx), 0.18 + 0.04 * i))
    for i in range(8):
        L.append(((sx * (2.8 + i * 0.3), 4.8 - i * 0.12), (sx * (2.7 + i * 0.36), 2.3 - i * 0.12), 1.7, pp_kol_piora('#3c4252', '#1c1f27', '#6d778a', kraniec='#eeeeee', asym=0.4 * sx, kr0=0.55), 0.5))
    for i in range(7):
        L.append(((sx * (3.1 + i * 0.2), 5.5 - i * 0.12), (sx * (3.2 + i * 0.3), 3.9 - i * 0.15), 1.5, pp_kol_piora('#5a6478', '#2a2f3a', '#8a94a6', asym=0.4 * sx), 0.62))
    return L



def pp_kol_sroka(v, n):   # strefy sroki (arkusz projektantki): czarna głowa, pierś i grzbiet z granatowym połyskiem, biały brzuch i boki (śliniak w kształcie V), biały bark z boku
    x, y, z = v; j = pp_szum(v, 1.4) * 0.5; j2 = pp_szum(v, 3.4, 2.0) * 0.25; ax = abs(x); S = PP_SROKA
    cz, cz2, gr, biel, biel2 = (pp_lin(h) for h in (S['czarny'], S['czarny2'], S['granat'], S['bialy'], S['bialy2']))
    c = cz.lerp(cz2, pp_ss(6.0, 10.0, z)).lerp(gr, pp_ss(-1.0, 3.0, y) * pp_ss(-2.0, 4.0, z) * 0.6)   # głowa szarawo-czarna (połysk), grzbiet z granatem
    zv = S['v0'] + S['v1'] * ax + S['v2'] * ax * ax + 0.3 * j   # górna granica bieli: V pod czarnym śliniakiem
    m_b = pp_ss(-0.25, 0.25, zv - z) * pp_ss(-0.3, 0.3, z - S['dol'] - 0.3 * j2) * pp_ss(-0.4, 0.4, S['bok_y'] - y + 0.4 * j)
    c = c.lerp(biel.lerp(biel2, pp_ss(1.0, -3.5, z) * pp_ss(-1.0, 1.0, y)), m_b)
    m_bark = pp_ss(-0.3, 0.3, ax - S['bark_x'] - 0.2 * j) * pp_ss(-0.3, 0.3, z - S['bark_z0']) * pp_ss(-0.3, 0.3, S['bark_z1'] - z + 0.3 * j2) * pp_ss(-0.4, 0.4, y - S['bark_y'])   # biały bark: boki i grzbiet (z przodu tylko brzeg)
    m_sk = pp_ss(0.55, 0.75, abs(n[0])) * pp_ss(-0.4, 0.4, z + 2.2) * pp_ss(-0.4, 0.4, 4.6 - z + 0.4 * j) * pp_ss(-0.4, 0.4, y + 1.6)   # z przodu na bokach brzeg złożonego skrzydła (czarny z granatem)
    return c.lerp(biel, m_bark).lerp(pp_lin(S['skrz_bok']), m_sk)


def pp_zlozone_sroka(sx):   # złożone skrzydło sroki z tyłu: czarne lotki z granatowym połyskiem zbiegają się nad ogonem, granatowe pokrywy, na wierzchu biały bark
    S = PP_SROKA; lc, lci, lkr = S['lotki_z']; pc, pci, pkr = S['pokrywy_z']; L = []
    for i in range(7):
        L.append(((sx * (S['zl_x0'] - i * 0.42), 4.6 - i * 0.18), (sx * (S['zl_x1'] + 0.6 - i * 0.1), S['zl_z1'] - i * 0.12), 2.3, pp_kol_piora(lc, lci, lkr, asym=0.5 * sx), 0.18 + 0.04 * i))
    for i in range(7):
        L.append(((sx * (2.0 + i * 0.4), 5.4 - i * 0.12), (sx * (1.9 + i * 0.45), 2.2 - i * 0.12), 1.6, pp_kol_piora(pc, pci, pkr, asym=0.4 * sx), 0.5))
    for i in range(6):   # bark: białe pióra łopatkowe na wierzchu, wzdłuż krawędzi skrzydła
        L.append(((sx * (S['bark_x'] - 0.6 + i * 0.26), S['bark_z1'] - 0.2 - i * 0.05), (sx * (S['bark_x'] - 0.1 + i * 0.28), S['bark_z0'] + 0.2 - i * 0.1), 1.7, pp_kol_piora(S['bialy'], S['bialy2'], S['bialy'], asym=0.3), 0.75))
    return L


PP_SROKA = dict(czarny='#060709', czarny2='#26272d', granat='#141b2c', bialy='#d8d0c2', bialy2='#a69d8f', skrz_bok='#141c30', v0=-1.0, v1=0.45, v2=0.16, dol=-3.4, bok_y=1.2,
                bark_x=2.6, bark_z0=3.9, bark_z1=8.0, bark_y=-0.3, lotki_z=('#151b2a', '#07080d', '#28354f'), pokrywy_z=('#1a2c52', '#0a0f1e', '#2a4674'), zl_x0=4.4, zl_x1=0.6, zl_z1=-2.0)
PP_SROKA.update(json.loads(os.environ.get('PP_SROKA', '{}')))   # strojenie barw i plam bez zmiany pliku

def pp_prazki(f, kol, n, s0=0.0, s1=1.0, sila=0.92):   # poprzeczne prążki na piórze (lusterko sójki: niebieskie z czarnymi), n prążków między s0 i s1
    K = pp_lin(kol)
    def g(s, c):
        col = f(s, c)
        if s0 <= s <= s1: col = col.lerp(K, pp_ss(-0.25, 0.25, math.sin((s - s0) / (s1 - s0) * n * 2 * math.pi)) * sila)
        return col
    return g


PP_SOJKA = dict(piers='#a27358', piers2='#936850', brzuch='#af9a87', grzbiet='#895c42', grzbiet2='#7a5038', czapka='#b29b8a', kreski='#2a221e', twarz='#c2ab99', gardlo='#efe4d8',
                was='#121012', kuper='#fff3e6', niebieski='#3f7fd6', niebieski2='#7fb2ee', czarny='#141417', czarny2='#060608', szary='#2c2c31', bialy='#f2eee8',
                was_x0=0.85, was_k=0.55, was_sz=0.42, was_z0=5.3, was_z1=7.15, cap_z=9.9, sk_z0=-1.2, sk_z1=4.4, lot_z1=-2.7, lot_x1=1.5, bok=0)
PP_SOJKA.update(json.loads(os.environ.get('PP_SOJKA', '{}')))   # strojenie barw i plam bez zmiany pliku


def pp_kol_sojka(v, n):   # strefy sójki (arkusz projektantki): płowo-różowa pierś, rdzawy grzbiet, jasna czapka w czarne kreski, jasna twarz i gardło, czarne wąsy, biały kuper, niebieskie lusterko z boku
    x, y, z = v; j = pp_szum(v, 1.4) * 0.5; j2 = pp_szum(v, 3.4, 2.0) * 0.25; ax = abs(x); S = PP_SOJKA; L = {k: pp_lin(S[k]) for k in ('piers', 'piers2', 'brzuch', 'grzbiet', 'grzbiet2', 'czapka', 'kreski', 'twarz', 'gardlo', 'was', 'kuper', 'niebieski', 'czarny')}
    c = L['piers'].lerp(L['piers2'], pp_ss(4.0, -1.0, z) * 0.5).lerp(L['brzuch'], pp_ss(-0.5, -3.5, z + j))   # pierś, niżej jaśniejszy spód
    m_gr = pp_ss(-0.6, 0.6, y - (0.9 - 0.12 * min(8.0, max(-3.0, z)) + j + j2))   # grzbiet rdzawy (z tyłu)
    c = c.lerp(L['grzbiet'].lerp(L['grzbiet2'], pp_ss(6.0, 0.0, z) * 0.6), m_gr)
    m_tw = pp_ss(-0.3, 0.3, -2.2 - y) * pp_ss(-0.3, 0.3, z - 5.4 - j2) * pp_ss(-0.3, 0.3, 8.6 - z) * pp_ss(-0.3, 0.3, 2.6 - ax)   # jasne policzki i gardło z przodu głowy
    c = c.lerp(L['twarz'].lerp(L['gardlo'], pp_ss(7.0, 5.8, z) * pp_ss(1.6, 0.8, ax)), m_tw)
    zc = S['cap_z'] + min(1.0, max(0.0, (y + 3.0) / 6.0)) * (-0.6) + 0.2 * ax / 3.5
    m_cap = pp_ss(-0.25, 0.25, z - zc - j2) * pp_ss(-0.6, 0.6, -0.4 - y)   # czapka: jasna, w czarne kreski wzdłuż głowy (na karku przechodzi w rdzawy grzbiet)
    kreski = pp_ss(0.35, 0.75, math.sin(x * 5.2 + 1.3 * j)) * pp_ss(-0.5, 0.5, y + 0.5)
    c = c.lerp(L['czapka'].lerp(L['kreski'], kreski * 0.85), m_cap)
    zx = S['was_x0'] + S['was_k'] * (S['was_z1'] - z)   # wąs: od kącika dzioba ukośnie w dół i na zewnątrz
    m_was = pp_ss(-0.12, 0.12, S['was_sz'] - abs(ax - zx)) * pp_ss(-0.15, 0.15, z - S['was_z0']) * pp_ss(-0.15, 0.15, S['was_z1'] - z) * pp_ss(-0.3, 0.3, S.get('was_y', -1.4) - y)
    c = c.lerp(L['was'], m_was)
    m_ku = pp_ss(-0.3, 0.3, 2.0 - ax + 0.2 * j) * pp_ss(-0.3, 0.3, z + 3.0) * pp_ss(-0.3, 0.3, 0.2 - z) * pp_ss(-0.4, 0.4, y - 1.5)   # biały kuper nad ogonem
    c = c.lerp(L['kuper'], m_ku)
    m_sk = pp_ss(0.55, 0.75, abs(n[0])) * pp_ss(-0.4, 0.4, z - S['sk_z0']) * pp_ss(-0.4, 0.4, S['sk_z1'] - z + 0.4 * j) * pp_ss(-0.4, 0.4, y + 1.4)   # z przodu na bokach brzeg skrzydła: niebieskie lusterko w czarne prążki
    pr = pp_ss(-0.3, 0.3, math.sin(z * 3.4))
    return c.lerp(L['niebieski'].lerp(L['czarny'], pr * 0.8), m_sk * (1 - S['bok']))   # z boku (lot) skrzydło rysuje gra osobno


def pp_zlozone_sojka(sx):   # złożone skrzydło sójki z tyłu: czarne lotki zbiegają się nad białym kuprem (przerwa w środku), biała plama lotek II rzędu, czarne lotki III rzędu z jasnym rąbkiem, niebieskie lusterko na barku
    S = PP_SOJKA; cz, ci, kr = S['czarny'], S['czarny2'], S['szary']; L = []
    for i in range(7):   # lotki I i II rzędu: od zewnątrz do środka
        L.append(((sx * (5.0 - i * 0.38), 2.6 - i * 0.2), (sx * (S['lot_x1'] + 2.0 - i * 0.3), S['lot_z1'] - i * 0.12), 2.6, pp_kol_piora(cz, ci, kr, asym=0.5 * sx), 0.18 + 0.04 * i))
    for i in range(3):   # biała plama: lotki II rzędu u nasady
        L.append(((sx * (4.3 - i * 0.3), 1.6 - i * 0.1), (sx * (4.1 - i * 0.3), -0.2 - i * 0.1), 1.3, pp_kol_piora(S['bialy'], '#c8c2ba', S['bialy'], asym=0.3), 0.47))
    for i in range(3):   # lotki III rzędu: czarne z jasnym rąbkiem, na wierzchu, końce nad kuprem
        L.append(((sx * (2.3 - i * 0.3), 2.2 - i * 0.1), (sx * (S['lot_x1'] + 0.2 + 0.15 * i), S['lot_z1'] - 0.3), 1.5, pp_kol_piora(cz, ci, '#55545a', asym=0.6 * sx), 0.55))
    for i in range(6):   # lusterko: duże pokrywy, niebieskie w czarne prążki, na barku
        f = pp_prazki(pp_kol_piora(S['niebieski'], '#24508c', S['niebieski2'], asym=0.4 * sx), S['czarny2'], 3, 0.15, 1.0)
        L.append(((sx * (4.2 + i * 0.2), 3.9 - i * 0.12), (sx * (4.4 + i * 0.22), 1.6 - i * 0.1), 1.1, f, 0.62))
    return L


PP = {
  'gil': dict(g='gil', klucze=('pt_gil_przod', 'pt_gil_tyl', 'pt_gil_skrzydlo'), w=21, h=24, kolor=pp_kol_gil, zlozone=pp_zlozone_gil,
              oko_r=0.62, oko_obw='#3a3a3e', dziob=dict(kol='#232025', r=0.95, dl=1.35, sp=(1.0, 0.9)), noga='#5b4d47',
              ogon=dict(n=11, dl=6.0, roz=1.9, sz=1.45, kol=('#060507', '#010102', '#302f35', '#232227')),
              skrz_lot=dict(w1=('#dcd2cc', '#66574e', '#5a4c44', 0.28, 0.76, 0.7), w2=('#c4b6ad', '#54463e', '#4a3e37', 0.42, 0.72, 0.7), p_duze=('#4a3e36', '#342a24', '#d8cdc6', 0.25, 0.42, 0.6), p_srednie=('#3a302a', '#30271f', '#3a302a', 0.2, 0.8, 0.0), p_drobne=('#7a6a60', '#54463d', '#7a6a60', 0.2, 0.8, 0.0), jas_b=0.38, lotki1=('#857469', '#2e2520', '#cdbfb6', '#d6cbc5'), lotki2=('#64554c', '#211a16', '#c0b2a8', '#cfc3bc'),
                            duze=('#5e5047', '#2a221e', '#d0c2b8', '#e6dcd5'), srednie=('#5e4f46', '#3a2f29', '#bfb1a8'), drobne=('#5e4f46', '#3a2f29', '#a29389'))),
  'rudzik': dict(g='rudzik', klucze=('pt_rudzik_przod', 'pt_rudzik_tyl', 'pt_rudzik_skrzydlo'), w=21, h=24, kolor=pp_kol_rudzik, zlozone=pp_zlozone_rudzik,
              geo=dict(cialo_g=(5.85, 5.3, 6.2), cialo_d=(5.4, 5.0, 6.6), glowa_r=(3.55, 3.5, 3.5)),
              oko_r=0.8, oko_z=0.2, dziob=dict(kol='#2a2420', r=0.5, dl=1.55, sp=(1.0, 0.75)), noga='#6b5546',
              ogon=dict(n=11, dl=5.0, roz=1.7, sz=1.45, kol=('#6c3a16', '#3c200a', '#8e5c2e')),
              skrz_lot=dict(sz_x=1.12, w1=('#f2e6dc', '#7a5a44', '#6a4c38', 0.22, 0.76, 0.7), w2=('#d8c0ae', '#8a6650', '#6e503c', 0.42, 0.72, 0.7), p_duze=('#7a5a40', '#3a2412', '#9a7656', 0.25, 0.6, 0.5), p_srednie=('#5a3b22', '#3a2412', '#5a3b22', 0.2, 0.8, 0.0), p_drobne=('#a0642a', '#4a2e16', '#a0642a', 0.2, 0.8, 0.0), jas_b=0.38, lotki1=('#977663', '#3e2a1c', '#d7c3b4', '#e0cfc0'), lotki2=('#8e6c56', '#382518', '#cdb19e', '#dac0ae'),
                            duze=('#5e3f26', '#2e1c0f', '#a8845f', '#c49a6c'), srednie=('#6e4524', '#3a2412', '#b98a5a'), drobne=('#764a24', '#3c2410', '#d0a375'))),
  'sikorka': dict(g='sikorka', klucze=('ptak_przod', 'ptak_tyl', 'ptak_skrzydlo_f'), w=21, h=24, kolor=pp_kol_sikorka, zlozone=pp_zlozone_sikorka,
              geo=dict(cialo_g=(5.8, 5.3, 6.2), cialo_d=(5.3, 5.0, 6.6), glowa_r=(3.6, 3.5, 3.5)),
              oko_r=0.62, dziob=dict(kol='#232226', r=0.65, dl=1.1, sp=(1.0, 0.85)), noga='#5d6470',
              ogon=dict(n=11, dl=6.0, roz=1.8, sz=1.45, kol=('#262b3a', '#101318', '#3a4358'), biale_brzegi='#d8dade'),
              skrz_lot=dict(w1=('#ebe6e3', '#4a403d', '#3e3533', 0.2, 0.82, 0.6), w2=('#c0b6b3', '#3e3533', '#342c2a', 0.42, 0.72, 0.6), p_duze=('#3a3533', '#1a1616', '#d0cac6', 0.25, 0.5, 0.85), p_srednie=('#2f2a27', '#1a1616', '#2f2a27', 0.2, 0.8, 0.0), p_drobne=('#4a5a78', '#2a3040', '#4a5a78', 0.2, 0.8, 0.0), jas_b=0.38, lotki1=('#8c807b', '#1a1414', '#ece6e3', '#f2eeec'), lotki2=('#6c615e', '#120e0e', '#dcd6d3', '#e8e3e1'),
                            duze=('#4e4643', '#161212', '#b0a7a1', '#c8c0ba'), srednie=('#574f4a', '#2a2422', '#a89f94'), drobne=('#574f4a', '#2a2422', '#bdb4a7'))),
  'sroka': dict(g='sroka', klucze=('pt_sroka_przod', 'pt_sroka_tyl', 'pt_sroka_skrzydlo'), w=24, h=32, kam_z=-1.0, kolor=pp_kol_sroka, zlozone=pp_zlozone_sroka,
              geo=dict(cialo_c=(0.0, 0.0, 2.8), cialo_g=(5.5, 4.6, 5.0), cialo_d=(5.3, 4.8, 6.8), glowa_c=(0.0, -0.9, 9.5), glowa_r=(3.05, 3.0, 2.75), k=1.4),
              pior=dict(sheen=0.05, spek=0.15), oko_r=0.44, oko_x=0.5, oko_z=0.2, dziob=dict(kol='#26262b', r=0.85, dl=2.4, sp=(1.0, 0.8)), noga='#1c1c20', nogi=(1.5, -3.6, 2.0, -9.1),
              ogon=dict(n=11, dl=6.5, odch=0.4, roz=2.2, sz=1.5, grad=0.45, baza=(0.8, 3.0, -2.6), nad=0.15, kol=('#1d4a46', '#0c1a1c', '#2c6060'), kol_kon='#2c2f52', kon0=0.6),
              skrz_lot=dict(sz_x=1.12, w1=('#f0ece8', '#1c1b1f', '#1c1b1f', 0.22, 0.78, 1.0), w2=('#e8e2dc', '#1c1b1f', '#1c1b1f', 0.42, 0.66, 1.0), p_duze=('#1a1c22', '#0c0d10', '#1a1c22', 0.2, 0.8, 0.0), p_srednie=('#22303f', '#0c0d10', '#22303f', 0.2, 0.8, 0.0), p_drobne=('#1a1c22', '#0c0d10', '#1a1c22', 0.2, 0.8, 0.0), jas_b=0.5, kr0=0.7, jas=0.85, lotki1=('#15161b', '#f2efe9', '#15161b', '#101115'), lotki2=('#15161b', '#b4b3b0', '#1e1f25', '#1a1b20'),
                            duze=('#1a1c22', '#0c0d10', '#2a2d36'), srednie=('#1a1c22', '#0c0d10', '#2a2d36'), drobne=('#1a1c22', '#0c0d10', '#30333c'))),
  'sojka': dict(g='sojka', klucze=('pt_sojka_przod', 'pt_sojka_tyl', 'pt_sojka_skrzydlo'), w=22, h=25, kolor=pp_kol_sojka, zlozone=pp_zlozone_sojka, bok=True, mat_zl=json.loads(os.environ.get('PP_MAT_ZL', '{"szorstkosc": 0.9, "sheen": 0.0, "chorag": 0.1, "spek": 0.1}')),
              geo=dict(cialo_g=(6.4, 5.4, 6.1), cialo_d=(5.9, 5.0, 6.5), glowa_c=(0.0, -0.7, 7.9), glowa_r=(3.8, 3.6, 3.35)),
              oko_r=0.52, oko_obw='#8fa0b0', dziob=dict(kol='#2c2a2c', r=0.85, dl=1.9, sp=(1.0, 0.85)), noga='#8a6c5c',
              ogon=dict(n=11, dl=6.4, roz=1.45, sz=1.25, baza=(0.7, 3.3, -2.1), odch=0.8, kol=('#121214', '#050506', '#24242a')),
              skrz_lot=dict(sz_x=0.97, ksztalt=dict(roz1=1.3), w1=('#dcc6b4', '#2a1a10', '#34241a', 0.45, 0.8, 0.5), w2=('#d8c2ae', '#2a1a10', '#34241a', 0.45, 0.74, 0.5),   # 24.11 r2: wachlarz rozwarty (roz1), lotki ciemne z jasną chorągwią jak na wzorze (A3), węższe (A2 bez wzrostu wysokości, A4)
                            p_duze=('#5a80b4', '#1c3a6c', '#121216', 0.25, 0.85, 0.7), p_srednie=('#6088bc', '#1c3a6c', '#6088bc', 0.2, 0.8, 0.0), p_drobne=('#9a6a4a', '#5a3a26', '#9a6a4a', 0.2, 0.8, 0.0),
                            prazki=dict(duze=('#0a0b10', 3, 0.1, 0.85), srednie=('#0a0b10', 2, 0.2, 1.0)), jas_b=0.38)),
}


def ptaki_pierzaste():   # PP_GAT=gil,rudzik,sikorka (domyślnie wszystkie gotowe); PP_NADPISZ='{"gil": {...}}' do strojenia bez zmiany pliku
    nad = json.loads(os.environ.get('PP_NADPISZ', '{}'))
    for g in [x for x in os.environ.get('PP_GAT', ','.join(PP)).split(',') if x]:
        P = dict(PP[g]); P.update(nad.get(g, {})); geo0 = dict(PP_GEO); PP_GEO.update(P.get('geo', {}))   # sylwetka gatunku (smuklejszy rudzik)
        pp_render(P, P['klucze'])
        if P.get('bok') and 'bok' in os.environ.get('PP_WIDOKI', 'przod,tyl,skrzydlo,bok').split(','): pp_bok(P)   # sójka: trzy widoki z boku
        PP_GEO.clear(); PP_GEO.update(geo0)
# ---------- kopczyk (grządka według wzoru z 22.11; karta studio/krytyk/seed-pilot/grzadka-kopczyk-KARTA.md) ----------
# Wzór 2026-11-22-wzor-grzadki-kopczyki.jpg zastępuje gniazda: niski, stożkowy kopczyk gruzełkowatej, ciemnobrązowej ziemi wprost na mchu (bez wału),
# drobne szare kamyki u podstawy i w mchu, mech dochodzi do samej ziemi. Te same trzy sprite'y na wspólnym płótnie (px 4): grzadka (kopczyk + kamyki),
# grzadka_mokra (sam kopczyk, mokry: ciemniej i połysk; kamyki i mech jako Holdout, obrys 1:1 z suchym), grzadka_dywan (plama mchu bez dziury, z cieniem
# kopczyka). Kotwica = środek podstawy kopczyka na ziemi (0, 0, 0). Bez tekstur (wszystko proceduralne: render na Actions bez pobierania).
# Punkt startu: profil i obrys z trufla_gleba(), grudki i materiał ziemi z gn_ziemia()/mat_ziemia(), włosie mchu z wlosie()/mat_mech().
KP = dict(R=46.0, ry=0.85, h=23.0, p=1.0, top=0.06, sx=2.0, brz=0.05, n=5200, gr0=0.45, gr1=1.05, duze=0.05, gd0=1.3, gd1=2.0, pl0=0.55, pl1=0.85, roz=90,
          ziemia='#6a3a18', jas0=0.5, jas1=1.5, baza='#24120a', rough=0.85, mokra=0.6, coat=0.3, coat_r=0.35, kam=22, kam_kol='#8d887e', kam0=0.7, kam1=1.7,
          mech='#7d8a24', mech_zew='#5a8f2a', mech_n=12000, mech_dl=0.6, mech_jas=0.85, mech_k0='#1e2a04', mech_k1='#4f6a10', mech_k2='#a0b020', dx=64.0, dyp=68.0, dyt=58.0, dyw_szum=0.14, bump=0.5,
          tilt=22.0, probki=64, odszum=1, seed=2211, zs=1.0, zv=1.0, ms=1.0, mv=1.0, mp0=0.1, mp1=2.2, sw=1.0, sw_tlo=1.0, sw_inne=1.0, sw_x=50.0, spec=0.5, zh=0.0, roz_r=1.0, roz_d=1.16, spec_tint=0.0, roz_przod=0.0, szp=0.0, szp_e=1.5, kadr=156.0)
KP.update(dict(ziemia='#74481a', baza='#140a04', ms=1.15, mp0=0.5, mp1=1.3, pl0=0.6, pl1=0.9, gr0=0.45, gr1=1.2, duze=0.08, gd0=1.6, gd1=2.4, kam=26, kam0=1.3, kam1=2.6, zs=1.6, jas0=0.5, jas1=1.5, sw_tlo=0.15, sw_inne=0.3, mv=0.8, mech_dl=0.15, n=6500, zh=-4, brz=0.07272, coat=0.1264, coat_r=0.7425, h=21, mokra=0.1731, p=0.8606, rough=0.531, roz=222, roz_d=1.168, roz_r=2.32, spec=0.5473, spec_tint=0.8069, sw=4.503, sw_x=71, sx=-1, top=0.2304, zv=0.4144))   # etap A (22.11): najlepszy z rundy 3 na Actions (b65f153b7608, strojenie/kopczyk.json)
KP.update(json.loads(os.environ.get('KOPCZYK', '{}')))   # strojenie bez edycji pliku: KOPCZYK='{"h": 16}'


def kp_hsv(h, sm, vm, dh=0.0):   # kolor hex z mnożnikiem nasycenia i jasności (strojenie liczbami zamiast napisów)
    import colorsys
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)); hh, ss, vv = colorsys.rgb_to_hsv(r, g, b); r, g, b = colorsys.hsv_to_rgb((hh + dh / 360) % 1, min(1, ss * sm), min(1, vv * vm))
    return '#%02x%02x%02x' % tuple(round(255 * c) for c in (r, g, b))


def kp_war(w):   # wariant „k=v,k=v” albo JSON (Actions, strojenie.py; klucze od „_” pomijane); liczby z napisów
    if not w.strip(): return {}
    d = {k: v for k, v in json.loads(w).items() if not k.startswith('_')} if w.strip().startswith('{') else dict((p.split('=') + [''])[:2] for p in w.split(',') if p)
    o = {}
    for k, v in d.items():
        try: o[k] = float(v) if isinstance(v, str) and not v.startswith('#') else v
        except ValueError: o[k] = v
    return o


def kp_prof(x, y):   # wysokość powierzchni kopczyka w (x, y): stożek z zaokrąglonym szczytem (hiperbola, szerokość top), zbocza lekko wklęsłe (p), szczyt przesunięty o sx
    R, ry = KP['R'], KP['ry']; t = math.atan2(y / ry, x); rr = math.hypot(x, y / ry) / R / kp_brzeg(t)
    x2 = x - KP['sx'] * max(0.0, 1 - rr); r = math.hypot(x2, y / ry) / R / kp_brzeg(t); r = min(1.0, r)
    tp = KP['top']; g = (math.sqrt(1 + tp * tp) - math.sqrt(r * r + tp * tp)) / (math.sqrt(1 + tp * tp) - tp)
    s = KP['szp']   # wzór: kopuła na stromym cokole (p < 1) z wyraźnym szczytem (stożek o udziale szp)
    return KP['h'] * ((1 - s) * max(0.0, g) ** KP['p'] + s * max(0.0, 1 - r) ** KP['szp_e']), r


_KPF = []
def kp_brzeg(t):   # nieregularny obrys podstawy (jak trufla_gleba)
    f = _KPF; a = KP['brz']; b = KP.get('brz2', 0.0)   # brz2: drobne, poszarpane zęby obrysu (płaska grządka 23.11; kopczyk bez nich)
    w = 1 + a * (math.sin(3 * t + f[0]) + 0.7 * math.sin(5 * t + f[1]) + 0.5 * math.sin(8 * t + f[2]) + 0.35 * math.sin(13 * t + f[3]))
    return w + b * (math.sin(21 * t + f[4]) + 0.8 * math.sin(34 * t + f[5]) + 0.6 * math.sin(55 * t + f[6]) + 0.5 * math.sin(89 * t + f[7])) if b and len(f) > 7 else w


def kp_mat_ziemia(nazwa, kolor, rough, coat=0.0, mn=1.0):   # brąz z szumem i jasnością grudki z atrybutu 'kol' (jak mat_ziemia, bez GN)
    m = bpy.data.materials.new(nazwa); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = KP['spec']
    st = KP['spec_tint']; b.inputs['Specular Tint'].default_value = tuple(1 - st + st * x / max(srgb(kolor)[:3]) for x in srgb(kolor)[:3]) + (1,)   # wzór: ciepłe, płowe odblaski grud zamiast białych
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = KP['coat_r']
    t = nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 0.45; t.inputs['Detail'].default_value = 4
    r = nt.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; c = srgb(kolor)
    e[0].position = 0.3; e[0].color = tuple(x * 0.8 * mn for x in c[:3]) + (1,); e[1].position = 0.7; e[1].color = tuple(min(1, x * 1.15 * mn) for x in c[:3]) + (1,)
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'kol'; mx = nt.nodes.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs['Fac'].default_value = 1
    sk = nt.nodes.new('ShaderNodeVectorMath'); sk.operation = 'SCALE'; sk.inputs['Scale'].default_value = KP['jas1']; nt.links.new(at.outputs['Color'], sk.inputs[0])
    nt.links.new(t.outputs['Fac'], r.inputs['Fac']); nt.links.new(r.outputs['Color'], mx.inputs[1]); nt.links.new(sk.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs['Color'], b.inputs['Base Color'])
    return m


def kp_grudki(rnd, nazwa, punkty, m):   # grudki (ico subdiv 2, spłaszczone, obrócone) jako jedna siatka z jasnością w atrybucie 'kol'
    import bmesh
    bm = bmesh.new(); kl = bm.loops.layers.color.new('kol'); tpl = bmesh.new(); bmesh.ops.create_icosphere(tpl, subdivisions=2, radius=1.0)
    tv = [v.co.copy() for v in tpl.verts]; tf = [[v.index for v in f.verts] for f in tpl.faces]; tpl.free()
    for (x, y, z, rr) in punkty:
        sx, sy, sz = rr * rnd.uniform(0.8, 1.35), rr * rnd.uniform(0.8, 1.2), rr * rnd.uniform(KP['pl0'], KP['pl1'])
        M = Matrix.Rotation(rnd.uniform(0, 6.283), 4, 'Z') @ Matrix.Rotation(rnd.uniform(-0.6, 0.6), 4, 'X')
        vs = [bm.verts.new(Vector((x, y, z)) + (M @ Vector((c.x * sx, c.y * sy, c.z * sz)))) for c in tv]
        j = rnd.uniform(KP['jas0'], KP['jas1']) / KP['jas1']; c_ = (j, j * rnd.uniform(0.92, 1.06), j * rnd.uniform(0.88, 1.08), 1.0)
        for f in tf:
            ff = bm.faces.new([vs[k] for k in f])
            for l in ff.loops: l[kl] = c_
    me = bpy.data.meshes.new(nazwa); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(nazwa, me); bpy.context.scene.collection.objects.link(o)
    for p in me.polygons: p.use_smooth = True
    tx = bpy.data.textures.new(nazwa + '_sz', 'CLOUDS'); tx.noise_scale = 1.1; d = o.modifiers.new('szum', 'DISPLACE'); d.texture = tx; d.strength = 0.35; d.mid_level = 0.5; d.texture_coords = 'GLOBAL'
    daj(o, m); return o


def kp_kopiec(rnd, m_z, m_baza):   # siatka kopca (ciemna ziemia między grudkami) + grudki na powierzchni w 2 warstwach + okruchy u podstawy
    import bmesh
    NR, NT, R, ry = 40, 180, KP['R'], KP['ry']; bm = bmesh.new(); V = [bm.verts.new((KP['sx'], 0, kp_prof(KP['sx'], 0)[0]))]
    for i in range(1, NR + 1):
        for j in range(NT):
            t = j / NT * 2 * math.pi; rr = i / NR * kp_brzeg(t); x, y = R * rr * math.cos(t), R * ry * rr * math.sin(t); V.append(bm.verts.new((x, y, kp_prof(x, y)[0] - 0.4)))
    idx = lambda i, j: 1 + (i - 1) * NT + j % NT
    for j in range(NT): bm.faces.new((V[0], V[idx(1, j)], V[idx(1, j + 1)]))
    for i in range(1, NR):
        for j in range(NT): bm.faces.new((V[idx(i, j)], V[idx(i + 1, j)], V[idx(i + 1, j + 1)], V[idx(i, j + 1)]))
    me = bpy.data.meshes.new('kopiec'); bm.to_mesh(me); bm.free(); k = bpy.data.objects.new('kopiec', me); bpy.context.scene.collection.objects.link(k); daj(k, m_baza)
    for p in me.polygons: p.use_smooth = True
    pk = []; n = int(KP['n'])
    for i in range(n):
        while True:
            x, y = rnd.uniform(-R * 1.15, R * 1.15), rnd.uniform(-R * ry * 1.15, R * ry * 1.15); z, r = kp_prof(x, y)
            if r < 0.985: break
        duza = rnd.random() < KP['duze']; rr = rnd.uniform(KP['gd0'], KP['gd1']) if duza else rnd.uniform(KP['gr0'], KP['gr1'])
        rr *= 1 - 0.35 * r * r   # przy podstawie drobniej (wzór: duże grudy na zboczu, okruchy na dole)
        warstwa = 0 if i < n * 0.55 else 1
        pk.append((x, y, z + (0.15 if warstwa == 0 else 0.55) * rr + rnd.uniform(-0.15, 0.15), rr))
    for i in range(int(KP['roz'])):   # okruchy rozsypane na mchu tuż przy podstawie (delikatny brzeg zamiast ostrej elipsy)
        t = rnd.uniform(math.pi + 0.35, 2 * math.pi - 0.35) if rnd.random() < KP['roz_przod'] else rnd.uniform(0, 2 * math.pi)   # przód (y < 0): wzór ma poszarpany dolny brzeg, boki zostają zwarte
        rr0 = rnd.uniform(0.96, KP['roz_d']) * kp_brzeg(t); rr = rnd.uniform(0.35, 0.85) * KP['roz_r']
        pk.append((R * rr0 * math.cos(t), R * ry * rr0 * math.sin(t), 0.35 * rr, rr))
    g = kp_grudki(rnd, 'grudki', pk, m_z); return [k, g]


def kp_kamyki(rnd):   # drobne szare kamyki u podstawy i w mchu wokół (wzór: kilka kamyczków, jasnoszare, zaokrąglone)
    m = mat('kamyk', KP['kam_kol'], 0.7, szum=1.4, kolor2='#6c675e', bump=0.3); ob = []
    for i in range(int(KP['kam'])):
        t = rnd.uniform(0, 2 * math.pi); d = rnd.uniform(1.0, 1.12) if i < KP['kam'] * 0.6 else rnd.uniform(1.15, 1.32)
        x, y = KP['R'] * d * kp_brzeg(t) * math.cos(t), KP['R'] * KP['ry'] * d * kp_brzeg(t) * math.sin(t); r = rnd.uniform(KP['kam0'], KP['kam1'])
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=(x, y, 0.3 * r)); o = bpy.context.object; o.scale = (rnd.uniform(1.0, 1.4), rnd.uniform(0.9, 1.2), 0.65)
        o.rotation_euler = (0, 0, rnd.uniform(0, 3.1)); daj(o, m)
        for p in o.data.polygons: p.use_smooth = True
        ob.append(o)
    return ob


def kp_dywan():   # plama mchu (bez dziury): siatka z guzami (Voronoi), kolor z szumu: środek żółtawy mech jak u projektantki, brzeg zieleń trawy sceny; brzeg alfy poszarpany
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=200, y_subdivisions=150, size=1, location=(0, 0, 0)); o = bpy.context.object; o.name = 'dywan'
    o.scale = (2 * KP['dx'] + 8, KP['dyp'] + KP['dyt'] + 8, 1); o.location = (0, (KP['dyt'] - KP['dyp']) / 2, 0); bpy.ops.object.transform_apply(location=True, scale=True)
    tx = bpy.data.textures.new('mech_guzy', 'VORONOI'); tx.noise_scale = 1.1; d = o.modifiers.new('guzy', 'DISPLACE'); d.texture = tx; d.strength = 0.5; d.texture_coords = 'GLOBAL'
    bpy.ops.object.modifier_apply(modifier='guzy')
    m = bpy.data.materials.new('dywan'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; out = nt.nodes['Material Output']; b.inputs['Roughness'].default_value = 0.9
    tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sp.inputs[0])
    def mth(op, a, bb=None):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, bb)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: nt.links.new(v, n.inputs[i])
        return n.outputs[0]
    gt = mth('GREATER_THAN', sp.outputs['Y'], 0.0); ry = mth('ADD', mth('MULTIPLY', gt, KP['dyt'] - KP['dyp']), KP['dyp'])
    dx = mth('DIVIDE', sp.outputs['X'], KP['dx']); dy = mth('DIVIDE', sp.outputs['Y'], ry); dd = mth('SQRT', mth('ADD', mth('MULTIPLY', dx, dx), mth('MULTIPLY', dy, dy)))
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.09; nz.inputs['Detail'].default_value = 6; nz.inputs['Roughness'].default_value = 0.65; nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    d2 = mth('ADD', dd, mth('MULTIPLY', mth('SUBTRACT', nz.outputs['Fac'], 0.5), KP['dyw_szum'] * 2))
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.99; mr.inputs['From Max'].default_value = KP.get('dyw_mi', 0.86); nt.links.new(d2, mr.inputs['Value'])   # dyw_mi: szerokość miękkiego brzegu alfy (płaska 23.11: szerzej, bez obwódki)
    # kolor: drobny szum (kępki mchu ok. 1,5 j.) × plamy jasności; środek → brzeg: barwa mchu projektantki → zieleń trawy sceny
    n1 = nt.nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 0.7; n1.inputs['Detail'].default_value = 8; n1.inputs['Roughness'].default_value = 0.7; nt.links.new(tc.outputs['Object'], n1.inputs['Vector'])
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 0.9; nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
    r1 = nt.nodes.new('ShaderNodeValToRGB'); e = r1.color_ramp.elements; e[0].position = 0.3; e[0].color = (0.45, 0.45, 0.45, 1); e[1].position = 0.75; e[1].color = (1.25, 1.25, 1.25, 1)
    nt.links.new(n1.outputs['Fac'], r1.inputs['Fac'])
    kz = nt.nodes.new('ShaderNodeMix'); kz.data_type = 'RGBA'; fz = nt.nodes.new('ShaderNodeMapRange'); fz.inputs['From Min'].default_value = KP.get('dyw_f0', 0.45); fz.inputs['From Max'].default_value = KP.get('dyw_f1', 0.95)
    nt.links.new(dd, fz.inputs['Value']); nt.links.new(fz.outputs[0], kz.inputs[0]); kz.inputs[6].default_value = srgb(KP['mech']); kz.inputs[7].default_value = srgb(KP['mech_zew'])
    mx = nt.nodes.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs['Fac'].default_value = 1; nt.links.new(kz.outputs[2], mx.inputs[1]); nt.links.new(r1.outputs['Color'], mx.inputs[2])
    mv = nt.nodes.new('ShaderNodeMixRGB'); mv.blend_type = 'MULTIPLY'; mv.inputs['Fac'].default_value = KP.get('dyw_vo', 0.35); nt.links.new(mx.outputs['Color'], mv.inputs[1]); nt.links.new(vo.outputs['Distance'], mv.inputs[2])
    nt.links.new(mv.outputs['Color'], b.inputs['Base Color'])
    bn = nt.nodes.new('ShaderNodeBump'); bn.inputs['Strength'].default_value = KP['bump']; nt.links.new(n1.outputs['Fac'], bn.inputs['Height']); nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); ms = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(mr.outputs[0], ms.inputs['Fac'])
    nt.links.new(tr.outputs[0], ms.inputs[1]); nt.links.new(b.outputs[0], ms.inputs[2]); nt.links.new(ms.outputs[0], out.inputs['Surface']); daj(o, m)
    import mathutils.noise as mn_
    def wewn(p):   # włosie mchu w plamie, poza kopcem; przy podstawie gęsto (mech dochodzi do samej ziemi), dalej plamy; ku brzegowi rzednie z szumem (bez gładkiej elipsy)
        e = math.sqrt((p.x / KP['dx']) ** 2 + (p.y / (KP['dyt'] if p.y > 0 else KP['dyp'])) ** 2) + 0.25 * mn_.noise(p * 0.09)
        rr = math.hypot(p.x, p.y / KP['ry']) / KP['R'] / kp_brzeg(math.atan2(p.y / KP['ry'], p.x))
        if rr < 0.97 or e > 0.95 or rr > KP.get('dyw_rmax', 99.0): return 0.0   # dyw_rmax: mech z włosiem tylko w pasie przy ziemi (płaska 23.11), dalej gładki dywan znika w łące
        brzeg = max(0.0, min(1.0, (0.95 - e) / KP.get('dyw_bw', 0.3))); plama = 0.55 + 0.45 * max(-1.0, min(1.0, 1.6 * mn_.noise(p * 0.13 + Vector((7, 3, 0)))))
        return brzeg * (1.0 if rr < 1.1 else plama) * max(0.0, min(1.0, (KP.get('dyw_rmax', 99.0) - rr) / 0.25))
    wlosie(o, int(KP['mech_n']), KP['mech_dl'], mat_mech('mech_kp', (KP['mech_k0'], KP['mech_k1'], KP['mech_k2']), KP['mech_jas']), wewn, 6, 0.5, 0.16, 'mech')
    return o


def kopczyk():
    import random
    czysto(); swiatla(); s = bpy.context.scene; s.cycles.use_denoising = bool(KP['odszum'])
    bpy.data.lights['slonce'].energy *= KP['sw']; bpy.data.objects['slonce'].rotation_euler[0] = math.radians(KP['sw_x']); bpy.data.lights['krawedz'].energy *= KP['sw_inne']; bpy.data.lights['dol'].energy *= KP['sw_inne']; bg = s.world.node_tree.nodes['Background']; bg.inputs[1].default_value *= KP['sw_tlo']; s.cycles.samples = int(KP['probki'])   # wzór: mocne światło z lewej góry, głębokie cienie między grudami
    rnd = random.Random(int(KP['seed'])); _KPF[:] = [rnd.uniform(0, 6.3) for _ in range(4)]
    KP['ziemia'] = kp_hsv(KP['ziemia'], KP['zs'], KP['zv'], KP['zh']); KP['baza'] = kp_hsv(KP['baza'], KP['zs'], KP['zv'], KP['zh'])
    for k in ('mech', 'mech_zew', 'mech_k0', 'mech_k1', 'mech_k2'): KP[k] = kp_hsv(KP[k], KP['ms'], KP['mv'])
    GN['mech_plamy'] = (KP['mp0'], KP['mp1'])
    m_z = kp_mat_ziemia('ziemia', KP['ziemia'], KP['rough']); m_b = mat('kopiec_baza', KP['baza'], 0.9)
    kop = kp_kopiec(rnd, m_z, m_b); kam = kp_kamyki(rnd); dyw = kp_dywan()
    kot = (0, 0, 0); kamera_tilt((0, 0, -6.5), KP['kadr'], 90, 4, KP['tilt'])   # kadr 131 j. obcinał boki dywanu (D3, 22.11)
    # 1) grzadka: kopczyk + kamyki; dywan (z włosiem mchu) jako Holdout: mech przy podstawie przycina ziemię
    dyw.is_holdout = True; render('grzadka', kot, 4)
    # 2) grzadka_mokra: sam kopczyk, ciemniejszy i błyszczący; kamyki i dywan zasłaniają (Holdout), więc obrys = ziemia z suchej
    daj(kop[1], kp_mat_ziemia('ziemia_mokra', KP['ziemia'], 0.25, KP['coat'], KP['mokra'])); daj(kop[0], mat('kopiec_baza_m', '#0a0502', 0.3))
    for o in kam: o.is_holdout = True
    render('grzadka_mokra', kot, 4)
    # 3) grzadka_dywan: mech z cieniem kopczyka (kopczyk niewidoczny dla kamery), kamyki widoczne
    dyw.is_holdout = False
    for o in kam: o.is_holdout = False
    for o in kop: o.visible_camera = False
    render('grzadka_dywan', kot, 4)


def kopczyk_zadanie():   # wariant(y): --warianty <plik> (wiele w jednym procesie, strojenie lokalne), --wariant JSON (Actions) albo k=v
    baza = dict(KP)
    def jeden(w):
        KP.clear(); KP.update(baza); KP.update(kp_war(w)); kopczyk()
    if A.warianty:
        b0 = A.out
        for wiersz in open(A.warianty).read().splitlines():
            if not wiersz.strip(): continue
            nazwa, w = (wiersz.split('\t') + [''])[:2]; A.out = os.path.join(b0, nazwa); os.makedirs(A.out, exist_ok=True)
            open(os.path.join(A.out, 'wariant.txt'), 'w').write(w + '\n'); jeden(w)
        A.out = b0; return
    if A.wariant.strip(): open(os.path.join(A.out, 'wariant.txt'), 'w').write(A.wariant + '\n')
    jeden(A.wariant)


# ---------- płaska grządka (wzór 23.11 „pierwszy plan”; karta studio/krytyk/seed-pilot/grzadki-plaskie-KARTA.md) ----------
# Wzór 2026-11-23-wzor-pierwszy-plan-runo-grzadki-plaskie.jpg zastępuje kopczyki: płaska, nieregularna, wydłużona plama ciemnej, drobnoziarnistej ziemi
# z jasnymi drobinkami, bez wału i bez obwódki; mech wchodzi w brzeg językami i kępkami. Te same trzy sprite'y na wspólnym płótnie (px 4) co kopczyk:
# grzadka (ziemia; mech na brzegu jako Holdout wycina ją), grzadka_mokra (sama ziemia, ciemniej i połysk, obrys ⊂ suchej), grzadka_dywan (plama mchu bez
# dziury, z kępkami mchu na ziemi). Kotwica = środek plamy na ziemi (0, 0, 0). Siatka i grudki z kopczyka (kp_kopiec przy niskim h), obrys kp_brzeg + brz2.
PS = dict(mech_hl=0.35, kep_hl=0.8, kep_z=0.6, bz_sz=150.0, bz_b=0.4, bz_j=1.0, dyw_rmax=99.0, R=51.5, ry=0.68, h=0.9, p=1.0, top=0.5, sx=0.0, brz=0.06, brz2=0.012, dyw_mi=0.86, dyw_f0=0.45, dyw_f1=0.95, dyw_vo=0.35, dyw_bw=0.3, n=11000, gr0=0.28, gr1=0.7, duze=0.03, gd0=0.9, gd1=1.3, pl0=0.45, pl1=0.75, roz=160, roz_d=1.06, roz_r=0.6,
          ziemia='#6a4628', baza='#2e1c10', jas0=0.45, jas1=1.5, rough=0.8, kam=10, kam0=0.5, kam1=1.1, kam_w=260, kw0=0.18, kw1=0.42, kw_kol='#b9aa92',
          mech='#8a8a26', mech_zew='#5a8f2a', mech_n=12000, mech_dl=0.15, mech_jas=0.85, dx=70.0, dyp=50.0, dyt=44.0, dyw_szum=0.14,
          kep_n=2600, kep_dl=1.1, kep_pas=0.8, kep_jez=0.55, kep_pl=0.12, mh=0.0, sw=2.0, sw_x=60.0, sw_tlo=0.5, sw_inne=0.6, spec=0.4, spec_tint=0.6,
          zs=1.0, zv=1.0, zh=0.0, ms=1.0, mv=1.0, mp0=0.5, mp1=1.3, kadr=154.0, wys=64.0, mokra=0.62, coat=0.25, coat_r=0.5, seed=2311, odszum=1, probki=64)
PS.update(dict(probki=32, odszum=1, mech_zew='#4f923d', pl0=0.3, pl1=0.5, duze=0.02, mokra=0.3, kam=6, dyp=52, dyt=46, dx=72, dyw_szum=0.22, dyw_mi=0.6, dyw_f0=0.2, dyw_f1=0.7, baza='#4a3018', n=6000, gr0=0.2, spec=0.2, rough=0.95, dyw_rmax=1.45, kep_z=0.7, dyw_bw=0.5, mech_n=20000, ms=1.216, mv=0.7911, mh=-7, jas0=0.2688, jas1=1.637, sw=2.506, sw_x=74, zs=1.138, zv=1.114, brz=0.0486, brz2=0.02069, kep_n=5934, kep_pas=1.148, mech_hl=0.7201, kep_hl=1.007, ry=0.6285, gr1=0.5383, bz_j=1.246, bz_b=0.607, dyw_vo=0.6844, mp0=0.3535, mp1=1.509))   # etap A (23.11): najlepszy z rundy 2 strojenia --do-celu na Actions (50d99f6138b2, strojenie/plaska.json, 0 czerwonych); próbki 32 jak w strojeniu (render 64 próbek przesuwa segmentację ziemi przy 1366: S3 0,51, czerwone)
PS.update(json.loads(os.environ.get('PLASKA', '{}')))   # strojenie bez edycji pliku: PLASKA='{"ry": 0.7}'


def ps_kepki(rnd):   # kępki mchu na ziemi przy brzegu: niewidoczny emiter tuż nad ziemią, włosie w pasie brzegu (języki z szumu) i rzadkie kępki głębiej
    import mathutils.noise as mn_
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=220, y_subdivisions=110, size=1, location=(0, 0, KP['kep_z'])); o = bpy.context.object; o.name = 'kepki'
    o.scale = (2 * KP['R'] * 1.25, 2 * KP['R'] * KP['ry'] * 1.25, 1); bpy.ops.object.transform_apply(scale=True)
    def waga(p):
        rr = math.hypot(p.x, p.y / KP['ry']) / KP['R'] / kp_brzeg(math.atan2(p.y / KP['ry'], p.x))
        if rr > 1.02 or rr < 0.3: return 0.0
        jez = 0.5 + 0.5 * mn_.noise(p * 0.11 + Vector((3, 9, 0)))   # języki mchu wchodzące w ziemię
        pas = max(0.0, min(1.0, (rr - (1 - KP['kep_pas'] * 0.25 * (0.4 + jez))) / 0.06))
        kepka = 1.0 if mn_.noise(p * 0.32 + Vector((11, 5, 0))) > 1 - KP['kep_pl'] * 2 and rr > 0.45 else 0.0
        return max(pas * (KP['kep_jez'] + (1 - KP['kep_jez']) * jez), kepka)
    wlosie(o, int(KP['kep_n']), KP['kep_dl'], mat_mech('mech_kep', (KP['mech_k0'], KP['mech_k1'], KP['mech_k2']), KP['mech_jas']), waga, 8, 0.5, 0.14, 'kep')
    o.show_instancer_for_render = False; return o


def ps_drobinki(rnd):   # jasne drobinki (kamyczki, okruchy) rozsiane po całej ziemi jak na wzorze
    pk = []
    for i in range(int(KP['kam_w'])):
        while True:
            x, y = rnd.uniform(-KP['R'], KP['R']), rnd.uniform(-KP['R'] * KP['ry'], KP['R'] * KP['ry']); z, r = kp_prof(x, y)
            if r < 0.95: break
        rr = rnd.uniform(KP['kw0'], KP['kw1']); pk.append((x, y, z + 0.35 + 0.3 * rr, rr))
    m = mat('drobinki', KP['kw_kol'], 0.75, szum=1.4, kolor2='#8a7f6c', bump=0.2); return kp_grudki(rnd, 'drobinki', pk, m)


def plaska():
    import random
    baza = dict(KP); KP.update(PS)
    try:
        czysto(); swiatla(); s = bpy.context.scene; s.cycles.use_denoising = bool(KP['odszum'])
        bpy.data.lights['slonce'].energy *= KP['sw']; bpy.data.objects['slonce'].rotation_euler[0] = math.radians(KP['sw_x']); bpy.data.lights['krawedz'].energy *= KP['sw_inne']; bpy.data.lights['dol'].energy *= KP['sw_inne']; bg = s.world.node_tree.nodes['Background']; bg.inputs[1].default_value *= KP['sw_tlo']; s.cycles.samples = int(KP['probki'])
        rnd = random.Random(int(KP['seed'])); _KPF[:] = [rnd.uniform(0, 6.3) for _ in range(8)]
        KP['ziemia'] = kp_hsv(KP['ziemia'], KP['zs'], KP['zv'], KP['zh']); KP['baza'] = kp_hsv(KP['baza'], KP['zs'], KP['zv'], KP['zh'])
        for k in ('mech', 'mech_zew', 'mech_k0', 'mech_k1', 'mech_k2'): KP[k] = kp_hsv(KP[k], KP['ms'], KP['mv'], KP['mh'])
        GN['mech_plamy'] = (KP['mp0'], KP['mp1'])
        m_z = kp_mat_ziemia('ziemia', KP['ziemia'], KP['rough']); m_b = mat('plama_baza', KP['baza'], 0.9, szum=KP['bz_sz'], bump=KP['bz_b'], kolor2=kp_hsv(KP['ziemia'], 1.0, KP['bz_j']))   # drobna ziemia między grudkami: szum barwy + bump (ok. 0,7 j.)
        kop = kp_kopiec(rnd, m_z, m_b)
        for o in kop: o.location.z += 0.35   # ziemia nad guzami dywanu (Voronoi ±0,25), żeby Holdout dywanu nie dziurawił środka plamy
        dro = ps_drobinki(rnd); kam = kp_kamyki(rnd); kep = ps_kepki(rnd); dyw = kp_dywan()
        dyw.particle_systems[-1].settings.hair_length = KP['mech_hl']; kep.particle_systems[-1].settings.hair_length = KP['kep_hl']   # długość włosia w j.: wlosie() ustawia normal_factor = 1 po hair_length, więc mech był trawą ok. 1,5 j. (test 23.11)
        kot = (0, 0, 0); kamera_tilt((0, 0, 0), KP['kadr'], KP['wys'], 4, KP['tilt'])
        # 1) grzadka: ziemia + drobinki + kamyki; dywan i kępki mchu jako Holdout (mech wycina brzeg ziemi)
        dyw.is_holdout = True; kep.is_holdout = True; render('grzadka', kot, 4)
        # 2) grzadka_mokra: sama ziemia, ciemniejsza i błyszcząca; kamyki, dywan i kępki zasłaniają (Holdout), więc obrys ⊂ suchej
        daj(kop[1], kp_mat_ziemia('ziemia_mokra', KP['ziemia'], 0.25, KP['coat'], KP['mokra'])); daj(kop[0], mat('plama_baza_m', '#0a0502', 0.3))
        for o in kam: o.is_holdout = True
        render('grzadka_mokra', kot, 4)
        # 3) grzadka_dywan: mech z kępkami (ziemia niewidoczna dla kamery, rzuca cień), kamyki widoczne
        dyw.is_holdout = False; kep.is_holdout = False
        for o in kam: o.is_holdout = False
        for o in kop + [dro]: o.visible_camera = False
        render('grzadka_dywan', kot, 4)
    finally:
        KP.clear(); KP.update(baza)


def plaska_zadanie():   # jak kopczyk_zadanie: --warianty <plik>, --wariant JSON (Actions) albo k=v; warianty nadpisują PS
    baza = dict(PS)
    def jeden(w):
        PS.clear(); PS.update(baza); PS.update(kp_war(w)); plaska()
    if A.warianty:
        b0 = A.out
        for wiersz in open(A.warianty).read().splitlines():
            if not wiersz.strip(): continue
            nazwa, w = (wiersz.split('\t') + [''])[:2]; A.out = os.path.join(b0, nazwa); os.makedirs(A.out, exist_ok=True)
            open(os.path.join(A.out, 'wariant.txt'), 'w').write(w + '\n'); jeden(w)
        A.out = b0; return
    if A.wariant.strip(): open(os.path.join(A.out, 'wariant.txt'), 'w').write(A.wariant + '\n')
    jeden(A.wariant)


ZADANIA5 = {'ptak_front': ptak_front, 'chmura_deszcz': chmura_deszcz, 'r_trawa': r_trawa, 'r_kamien': r_kamien, 'r_borowka': r_borowka, 'r_poziomka': r_poziomka, 'r_konwalia': r_konwalia, 'r_paproc': r_paproc,
            'r_brusznica': r_brusznica, 'r_skrzyp': r_skrzyp, 'r_borowiki': r_borowiki, 'r_wilcza': r_wilcza, 'r_roza': r_roza, 'r_jezyna': r_jezyna,
            'r_bez': r_bez, 'r_leszczyna': r_leszczyna, 'r_drzewa': r_drzewa, 'r_muchomor': r_muchomor, 'r_mlode': r_mlode}
ZADANIA_M7 = {'zwierzeta_lasu': lambda: zwierzeta_lasu(), 'wrzos': lambda: wrzos(), 'jez_final': lambda: jez_final(), 'jez_podglad': lambda: jez_final(1, 'zw_jez')}


ZADANIA_M9 = {'r_kaktus': r_kaktus, 'trufle': trufle, 'trufla_gleba': trufla_gleba}   # pkt 9.2 i 9.3 specyfikacji projektantki 11.11 (nagrody wilka i dzika)
ZADANIA_M10 = {'bobr': bobry, 'bobr_idzie': lambda: bobr('zw_bobr'), 'bobr_niesie': lambda: bobr('zw_bobr_niesie', True), 'jeziorko': jeziorko, 'scieta_choinka': scieta_choinka, 'bobr_niesie_chod': lambda: bobr('zw_bobr_niesie', True, klatek=4), 'namioty': namioty, 'namioty_stare': namioty_stare, 'harcerze': harcerze, 'harcerz_kuca': harcerz_kuca, 'ognisko': ognisko}   # pkt 10.5 specyfikacji projektantki 11.11 (bobry)


ZADANIA = {**ZADANIA5, **ZADANIA_M7, **ZADANIA_M9, **ZADANIA_M10, 'jez': jez, 'ptaki3': ptaki3, 'ptaki_pierzaste': ptaki_pierzaste, 'ptaki_male': ptaki3, 'sojka_bok': sojka_bok, 'mysz': mysz, 'dzieciol': dzieciol, 'nosiciele': nosiciele, 'motyl': motyl, 'pomocnicy': pomocnicy, 'jelonek': lambda: [jelonek(p) for p in ('bok', 'glowa', 'je')], 'wiewiorka': wiewiorka, 'katalog': lambda: [f() for f in ZADANIA5.values()], 'kwiaty': lambda: [kwiat(i) for i in range(5)], 'krzewy': lambda: [krzew(i) for i in range(3)], 'rzadki': rzadki, 'mloda': mloda,
           'konewka': konewka, 'drzewa': drzewa, 'wzgorza': wzgorza, 'trawa': kepki_trawy, 'chmury': chmury, 'chmura_burza': chmura_burza, 'slonce': slonce_tlo, 'grzadka': lambda: grzadka(False), 'grzadka_mokra': lambda: grzadka(True), 'gniazdo': gniazdo, 'kopczyk': kopczyk_zadanie, 'plaska': plaska_zadanie,
           'nasiono': nasiono, 'kielek': kielek, 'sadzonka': sadzonka}
for n in (A.only.split(',') if A.only else ZADANIA):
    ZADANIA[n]()
