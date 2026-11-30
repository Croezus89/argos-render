# -*- coding: utf-8 -*-
"""„Zestaw Seed” (pilot 11.11.2026): jedno studio świateł dla wszystkich obiektów (`GRAFIKA-PLAN.md` §3.1).

Przekłada szablon wzorów („premium stylized-realistic 3D game asset”, widok z boku albo 3/4, kamera na połowie wysokości obiektu,
miękkie światło, okluzja, cień kontaktowy, tło ciepła szarość z beżem) na stałe ustawienia Blendera, żeby każdy obiekt lasu miał ten sam kąt,
światło i skalę, a porównanie ze wzorem w bramce (`porownaj.py`) było uczciwe.

Umowa (jak w rosliny.py): 1 j. Blendera = 1 j. gry; obiekt stoi na ziemi z = 0; pysk zwierzęcia w +X (gra rysuje „pyskiem w prawo”;
wzory patrzą w lewo, więc bramkę wołamy z --odbij). Render z przezroczystym tłem, cień kontaktowy w alfie (shadow catcher).

Użycie w skrypcie obiektu (Blender 4.2 LTS):
    import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import studio as ST
    A = ST.argumenty()                  # --out, --samples, --cel, --szybko, --tlo
    ST.scena(A)                         # Cycles CPU, ekspozycja, świat
    ... budowa obiektu ...
    ST.swiatla()                        # słońce projektantki z lewej u góry, wypełnienie, kontra, odbicie od ziemi
    ST.cien_pod(szer, gleb)             # cień kontaktowy
    ST.kamera_bok((cx, 0, cz), szer, wys, px, A)   # albo ST.kamera_34(...)
    ST.render(A, 'zw_lis', kotwica=(x, 0, 0), px=px)
"""
import bpy, math, os, sys, json, argparse
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

TLO_WZORU = '#efeae2'   # ciepła szarość z beżem (średnia teł wzorów wrzosu i jeża); do podglądu --tlo, w grze tło przezroczyste
SKALA = [1.0]

# ---------- BIBLIA ŚWIATŁA SEED (tor A sceny, 12.11.2026; GRAFIKA-PLAN.md §3.1 i §3.5) ----------
# Jedno słońce dla studia obiektów (swiatla() niżej) i dla sceny (blender/scena.py: niebo, ziemia, wzgórza, daleki las), żeby sprite'y z różnych dni
# i tło wyglądały na jeden świat. Wartości = te, w których od 11.11 renderują się lis, jeż i konewka (renderów nie zmieniają).
# Układ: kamera patrzy w +Y, lewo = −X, góra = +Z. Lampa SUN świeci wzdłuż swojej osi −Z.
SLONCE_ROT = (48, 0, -40)     # obrót lampy (stopnie XYZ): słońce z lewej u góry z przodu, wysokość ok. 42°, ok. 40° w lewo od osi kamery
SLONCE_KOLOR = '#fff0d8'      # ciepłe popołudniowe słońce (ok. 5600 K)
SLONCE_KAT = 18               # średnica tarczy w stopniach: miękki brzeg cienia
SLONCE_SILA = 3.4             # W/m² w studiu (scena z ziemią i niebem dobiera ekspozycję, kierunek i barwa te same)
NIEBO_KOLOR = '#eef3ff'       # chłodne wypełnienie z nieba (z prawej, przeciwnie do słońca)
ODBICIE_KOLOR = '#e9dcc4'     # ciepłe odbicie od ziemi od dołu
# W 2D (gra): jasna strona obiektów z lewej u góry; cień na ziemi pada w prawo i lekko w głąb; promienie i poświata od słońca na niebie
# (słońce w grze stoi u góry nad koronami: komputer ok. 40% szerokości, telefon ok. 57% przez licznik tlenu po lewej) idą w dół i w prawo.


def kierunek_slonca():
    """Wektor jednostkowy w stronę słońca (świat Blendera), wspólny dla studia i sceny (np. Sky Texture, cienie na ziemi)."""
    from mathutils import Euler
    d = Euler([math.radians(a) for a in SLONCE_ROT], 'XYZ').to_matrix() @ Vector((0, 0, 1))
    return d.normalized()


def argumenty():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='/tmp/seed-studio'); ap.add_argument('--only', default='')
    ap.add_argument('--samples', type=int, default=64); ap.add_argument('--szybko', action='store_true')
    ap.add_argument('--cel', type=int, default=0, help='najdłuższy bok renderu w px (przybliżenie); 0 = px na jednostkę')
    ap.add_argument('--tlo', action='store_true', help='nieprzezroczyste tło jak na wzorach (tylko podgląd)')
    ap.add_argument('--wariant', default='')
    A = ap.parse_args(argv); os.makedirs(A.out, exist_ok=True); return A


def srgb(h, j=0.0):
    h = h.lstrip('#'); c = [min(1.0, max(0.0, int(h[i:i + 2], 16) / 255 * (1 + j))) for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


def scena(A):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'
    s.cycles.samples = 16 if A.szybko else A.samples
    s.cycles.use_denoising = True; s.cycles.max_bounces = 6; s.cycles.transparent_max_bounces = 16
    s.render.film_transparent = not A.tlo
    s.view_settings.view_transform = 'Standard'; s.view_settings.look = 'None'; s.view_settings.exposure = 0.0
    s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'
    s.render.threads_mode = 'FIXED'; s.render.threads = max(2, os.cpu_count() or 2)
    w = bpy.data.worlds.new('studio'); s.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = srgb(TLO_WZORU); bg.inputs[1].default_value = 0.55
    return s


def _swiatlo(nazwa, typ, rot_deg, kolor, sila, rozmiar=0.0, loc=(0, 0, 0)):
    d = bpy.data.lights.new(nazwa, typ); d.energy = sila; d.color = srgb(kolor)[:3]
    if typ == 'SUN': d.angle = math.radians(rozmiar)
    else: d.size = rozmiar; d.shape = 'DISK'
    o = bpy.data.objects.new(nazwa, d); bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = [math.radians(a) for a in rot_deg]; o.location = loc; return o


def swiatla(sila=1.0, slonce=SLONCE_ROT):
    """Biblia światła Seed (stała dla wszystkich obiektów): słońce z lewej u góry z przodu (miękkie, kąt 18°), chłodniejsze wypełnienie z prawej,
    kontra z tyłu z prawej (jasny brzeg sierści), ciepłe odbicie od ziemi od dołu. Kierunki w układzie: kamera patrzy w +Y, lewo = −X.
    slonce: obrót słońca (stopnie XYZ); domyślnie jak dotąd, inny tylko na prośbę dla jednego obiektu (jeż r2: twarz jaśniejsza)."""
    _swiatlo('slonce', 'SUN', slonce, SLONCE_KOLOR, SLONCE_SILA * sila, SLONCE_KAT)
    _swiatlo('wypelnienie', 'SUN', (70, 0, 35), NIEBO_KOLOR, 0.9 * sila, 45)
    _swiatlo('kontra', 'SUN', (-55, 0, 160), '#fff6ea', 2.0 * sila, 8)
    _swiatlo('ziemia', 'SUN', (125, 0, 0), ODBICIE_KOLOR, 0.35 * sila, 40)


def cien_pod(szer, gleb, z=0.0, x=0.0):
    """Płaszczyzna łapiąca cień (shadow catcher): miękki cień kontaktowy zostaje w kanale alfa sprite'a."""
    bpy.ops.mesh.primitive_plane_add(size=1, location=(x, 0, z)); p = bpy.context.object
    p.scale = (szer, gleb, 1); p.is_shadow_catcher = True; p.name = 'cien'; return p


def _kamera(cel_pkt, kierunek, w, h, px, A, ogniskowa=70.0):
    """Kamera perspektywiczna (ogniskowa jak w szablonie projektantki, bez zniekształceń), z odległości dobranej tak, żeby obiekt w×h wypełniał kadr z marginesem 6%."""
    s = bpy.context.scene
    c = bpy.data.cameras.new('kam'); c.lens = ogniskowa; c.sensor_fit = 'HORIZONTAL'; c.sensor_width = 36.0
    o = bpy.data.objects.new('kam', c); s.collection.objects.link(o); s.camera = o
    k = (A.cel / max(w * px, h * px)) if A.cel else 1.0; SKALA[0] = k
    s.render.resolution_x = int(round(w * 1.12 * px * k)); s.render.resolution_y = int(round(h * 1.12 * px * k)); s.render.resolution_percentage = 100
    fov = 2 * math.atan(c.sensor_width / 2 / c.lens); odl = (w * 1.12 / 2) / math.tan(fov / 2)
    d = Vector(kierunek).normalized(); o.location = Vector(cel_pkt) - d * odl
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); c.clip_end = odl * 4
    return o


def kamera_bok(srodek, w, h, px, A, uniesienie=0.0):
    """Widok z boku (zwierzęta w grze idą w bok): kamera na połowie wysokości obiektu, patrzy w +Y; uniesienie w stopniach (lekko z góry)."""
    u = math.radians(uniesienie); return _kamera(srodek, (0, math.cos(u), -math.sin(u)), w, h, px, A)


def kamera_34(srodek, w, h, px, A, obrot=35.0, uniesienie=8.0):
    """Widok 3/4 (rośliny w grządkach): obrót wokół osi Z o `obrot` stopni od widoku z przodu, lekko z góry."""
    a, u = math.radians(obrot), math.radians(uniesienie)
    return _kamera(srodek, (math.sin(a) * math.cos(u), math.cos(a) * math.cos(u), -math.sin(u)), w, h, px, A)


def render(A, nazwa, kotwica, px):
    s = bpy.context.scene; bpy.context.view_layer.update()
    co = world_to_camera_view(s, s.camera, Vector(kotwica))
    ax, ay = co.x * s.render.resolution_x, (1 - co.y) * s.render.resolution_y
    s.render.filepath = os.path.join(A.out, nazwa + '.png'); bpy.ops.render.render(write_still=True)
    meta = {'px': round(px * SKALA[0], 4), 'px0': px, 'ax': round(ax, 2), 'ay': round(ay, 2), 'w': s.render.resolution_x, 'h': s.render.resolution_y}
    json.dump(meta, open(os.path.join(A.out, nazwa + '.json'), 'w')); print('RENDER', nazwa, meta)
