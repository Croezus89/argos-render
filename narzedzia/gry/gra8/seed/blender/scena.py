# -*- coding: utf-8 -*-
"""scena lasu w grafice finalnej (tor A, 12.11.2026; GRAFIKA-PLAN.md §3.5 i §5).

Niebo, wzgórza, daleki las, ziemia i ścieżka renderowane w Blenderze w tym samym świetle co studio obiektów (biblia światła w `studio.py`:
kierunek, barwa i miękkość słońca, chłodne wypełnienie z nieba), żeby sprite'y roślin i zwierząt pasowały do tła. Ziemia i ścieżka z tekstur
CC0 Poly Haven (zdjęcia mchu i ściółki: forrest_ground_01, forest_leaves_02, forest_leaves_04; źródła w sprites/ZRODLA.md), daleki las z generatora drzew
`zestaw/drzewo.py` (od 12.11, drzewa r1; dawne bryły z kęp Voronoi: --las-stary), perspektywa powietrzna w materiale
(mieszanie z barwą mgły według odległości od kamery). Bez obrazów z AI.

Wirtualna kamera gry (ziemia i ścieżka): oko H_OKA = 185 j. świata nad ziemią, ogniskowa F = 500 j. ekranu; wiersz ekranu y_off j. pod horyzontem
= ziemia w odległości F·H_OKA/y_off, a 1 j. świata ma tam y_off/H_OKA j. ekranu (pasy lasu w grze: warstwa 1 skala ok. 1,1 przy y_off 214 na telefonie,
ok. 0,74 przy 128 na komputerze, czyli H_OKA ok. 175–195). Kod gry kładzie obraz ziemi górną krawędzią na horyzoncie (L.horyzont) i skaluje
tak, żeby wiersz G_OFF trafił w poziom grządek (L.ground); ścieżkę rysuje sam (geometria z glSciezka) z kafla `sc_sciezka` w perspektywie.

Obrazy (katalog roboczy → `eksport.py` → sprites/*.webp, manifest):
  sc_niebo          niebo z Sky Texture (wielokrotne rozpraszanie, słońce z biblii), od horyzontu do 45° w górę, przez całą szerokość
  sc_wzgorza        zalesione wzgórza daleko za lasem, w mgle (pasek do kafelkowania, odbijany co drugi jak dotąd)
  sc_las            daleki las na horyzoncie: 3 rzędy drzew coraz mniejsze i bardziej we mgle (pasek na całą szerokość lasu)
  sc_ziemia_pion    ziemia od horyzontu do dołu ekranu w pionie (450 j. szerokości + zapas, 274 j. horyzont → grządki)
  sc_ziemia_poziom  to samo w poziomie (1000 j. + zapas, 172 j. horyzont → grządki)
  sc_sciezka        kafel ścieżki z góry (ściółka, brzegi z mchem w kanale alfa), powtarzalny wzdłuż

Użycie (Blender 5.2 LTS, 2 wątki):
  $BLENDER -b -t 2 -P gry/gra8/seed/blender/scena.py -- --out <katalog roboczy> --tekstury <katalog tekstur Poly Haven 2k> [--only niebo,ziemia] [--szybko]
Potem: python3 gry/gra8/seed/blender/eksport.py <katalog roboczy> gry/gra8/seed/index.html
"""
import bpy, math, os, sys, json, argparse, random
from mathutils import Vector, Matrix, noise
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import studio as ST

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument('--out', default='/tmp/seed-scena'); ap.add_argument('--only', default='')
ap.add_argument('--tekstury', default=os.environ.get('TEKSTURY', ''))
ap.add_argument('--samples', type=int, default=48); ap.add_argument('--szybko', action='store_true')
ap.add_argument('--px', type=float, default=0, help='nadpisuje px na jednostkę (podgląd)')
ap.add_argument('--las-stary', action='store_true', help='daleki las z dawnych brył (kule Voronoi) zamiast generatora drzew')
ap.add_argument('--wariant', default='', help='strojenie łąki (osadzenie 22.11): JSON albo k=v,… nadpisuje LAKA; bez --only renderuje ziemia_pion i ziemia_poziom')
A = ap.parse_args(argv); os.makedirs(A.out, exist_ok=True)

F, H_OKA = 500.0, 185.0            # wirtualna kamera gry (opis wyżej)
MGLA = '#d3e6ef'
KORONY_GESTOSC, LITTER_MAX = 0.75, 0.35   # laka-b: ściółka 0,55 → 0,35 (brąz w dali łąki obniżał C* dali, D2)
GRADIENT_NIEBA = [(0.0, '#b2dcfb'), (0.45, '#addafb'), (0.53, '#9ccffb'), (0.68, '#5eaafc'), (1.0, '#58a4fa')]   # pozycje = sin(kąt)/0,70; w grze widoczny pas to tg(kąt) 0,23–0,61 (glNiebo: góra ekranu = 0,6)   # niebo r1 (karta nieba 19.11, sekcja 5): dół ≈ Lab 85; −7; −21, góra ≈ Lab 71; −1; −44
SILA_NIEBA, AEROZOL = 0.2, 1.6   # niebo jasne u góry (licznik tlenu na niebie: pierścień napisu nie ciemniejszy niż w dawnej grze), bez przepalenia przy horyzoncie
PALETA_MCHU = ('#2a5a00', '#4e8800', '#86b412')   # łąka A (20.11, karta łąki 5.1): żółtsza zieleń wzoru (h* ok. 121, C* ok. 64, L* ok. 50); r4 nasycenie (Ł1); dawniej ('#2c5400', '#4f7d00', '#80a618'), ('#206a18', '#3f9a2a', '#7ac84a')
ZDZBLA_U = {'pion': dict(w=1.5, asp=4.0, ciem=0.0, jasn=2.15, drobne=0.9), 'poziom': dict(w=1.5, asp=4.0, ciem=0.08, jasn=2.0, drobne=0.6)}   # laka-b r4: na telefonie ciemniejsze szczeliny i więcej pojedynczych źdźbeł (Ł4 0,46)   # laka-b r3: w = szerokość kępki w j. ekranu (mapowanie prawie ekranowe)   # laka-b r2: w poziomie łąka dalej od kamery, źdźbła szersze (Ł5); ciemniejsze szczeliny (Ł3, Ł4)
ZDZBLA = ZDZBLA_U['pion']   # laka-b: mocniejsze i dłuższe źdźbła (Ł4 0,32–0,44, Ł5 w poziomie 0,7); było w=2.2, asp=3.2, ciem=0.32, jasn=1.8
# Osadzenie 22.11 (karta osadzenia 4B, T1/T2): łąka z prawdziwych źdźbeł zamiast smug szumu. Kępki źdźbeł (geometria, instancje Geometry Nodes)
# rozsiane równo w przestrzeni ekranu gry: wysokość kępki na ekranie h0 j. w wierszu grządek, w głąb maleje łagodnie (∝ y_off^p, jak ZDZBLA);
# barwa źdźbła = barwa ziemi (mat_ziemi) w punkcie nasady, nasada ciemna, koniec jasny; podłoże pod źdźbłami ciemniejsze (szczeliny).
# osadzenie 22.11: strojenie na Actions (render/strojenie/laka.json r1, laka2.json r2, po 17 wariantów), wybrany r2 420533d69e55:
# proxy T1 0,86, T2 1,03, T3 0,94; tel. C* 60 h* 125 L* 52, PC C* 58 L* 50 (laka-proxy.py); smuga 0,295 → 0,2: render 2k dał Ł5 PC 0,80 (próg 0,80), mniej pionowych smug
LAKA = dict(wl=1, h0=3.416, p=0.4988, gest=0.1514, n_zd=7, szer=0.1306, rozrzut=0.18, pochyl=66.29, zgiecie=74.85, dl_min=0.55, seg=4, protos=12,
            nasada=0.8845, koniec=1.964, grad_p=0.8, los_jas=0.3072, szorst=0.85, smuga=0.2, podloze=1.169, los_h=0.3, y_min=5.0, ziarno=22, zolc=0.02169, zolty=(0.42, 0.6, 0.05))
# A3 (27.11, karta krytyka 27.11 L2/L5): faktura łąki malejąca z odległością (kont_bl/kont_dal: amplituda rysunku zdjęcia mchu blisko/daleko,
# zd_dal: kontrast nasada–koniec źdźbła daleko), miękkie plamy cienia kęp i nierówności (cien: głębia, cien_sk: skala szumu w j. świata^-1,
# cien_p: próg, cien_dal: udział w dali) i winieta ku brzegom obrazu ziemi (vin od promienia vin_r); y_bl/y_dal: odległość (j. świata) „blisko”/„daleko”.
# Wartości domyślne = ziemia sprzed A3 (kontrola ujemna); ustawienia z strojenia: LAKA_A3 niżej.
LAKA.update(kont_bl=1.0, kont_dal=1.0, zd_dal=1.0, cien=0.0, cien_sk=0.02, cien_p=0.45, cien_dal=0.3, vin=0.0, vin_r=0.65, y_bl=300.0, y_dal=2000.0)
# A3b (27.11): strojenie A3 pokazało, że jasność i kontrast nie ruszają barwy dominującej (52% klatki w jednym przedziale odcienia): plamy barwy z szumu w świecie,
# suche ku żółci/oliwce (sucha: przesunięcie odcienia HSV, sucha_sat: nasycenie w nich) i wilgotne ku chłodnej zieleni (wilg); sucha_sk skala, sucha_p próg (udział suchych)
LAKA.update(sucha=0.0, sucha_sat=1.0, wilg=0.0, sucha_sk=0.01, sucha_p=0.52)
if A.wariant.strip():
    _w = json.loads(A.wariant) if A.wariant.strip().startswith('{') else dict((p.split('=') + [''])[:2] for p in A.wariant.split(',') if p)
    LAKA.update({k: float(v) for k, v in _w.items() if not k.startswith('_') and k in LAKA})
    open(os.path.join(A.out, 'wariant.txt'), 'w').write(A.wariant + '\n')
    if not A.only: A.only = 'ziemia_pion,ziemia_poziom'
#   # łąka A: źdźbła w przestrzeni ekranu (szerokość w j. świata, wydłużenie w pionie ekranu, szczeliny i końcówki)
LAS_NAS = (1.75, 1.25)   # łąka A: nasycenie i jasność barw dalekiego lasu (HueSaturation przed BSDF)
PALETA_SCIEZKI = ('#633e24', '#ab7641', '#cea46c')   # ścieżka A (karta 5.2): ciepła ubita ziemia wzoru (54; 40; 68)   # ziemia sceny: cień mchu, mech, mech w słońcu (wizja głębi 6.11: C* ok. 43; pomiar r1: C* 36 dawało szary pierścień wokół konewki, 12 zamiast ≥ 28; r3: odcień o ok. 8° ku błękitnej zieleni, jak pasy dawnej gry: trufle i konewka z boku)                   # barwa powietrza przy horyzoncie (perspektywa powietrzna; ta sama w kodzie gry: GL_MGLA_KOL)
EKRAN = {   # okno obrazu ziemi w jednostkach ekranu: szerokość (wokół środka polany), wiersz grządek pod horyzontem, wysokość obrazu pod horyzontem
    'pion': {'W': 570, 'G_OFF': 274, 'DOL': 640},
    'poziom': {'W': 1120, 'G_OFF': 172, 'DOL': 286},
}


def czysto(przezroczyste=True, samples=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'
    s.cycles.samples = 12 if A.szybko else (samples or A.samples)
    s.cycles.use_denoising = not A.szybko; s.cycles.max_bounces = 4
    s.render.film_transparent = przezroczyste
    s.view_settings.view_transform = 'Standard'; s.view_settings.look = 'None'; s.view_settings.exposure = 0.0
    s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'
    s.render.threads_mode = 'FIXED'; s.render.threads = 2
    return s


def swiat(sila=0.55, kolor=ST.NIEBO_KOLOR, niebo_kamery=None):
    """Świat: do oświetlenia jednolite chłodne niebo z biblii; kamera (gdy niebo_kamery) widzi Sky Texture."""
    w = bpy.data.worlds.new('niebo'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree
    bg = nt.nodes['Background']; bg.inputs[0].default_value = ST.srgb(kolor); bg.inputs[1].default_value = sila
    if niebo_kamery is not None:
        sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'MULTIPLE_SCATTERING'
        d = ST.kierunek_slonca(); sky.sun_elevation = math.asin(max(-1, min(1, d.z))); sky.sun_rotation = math.atan2(d.y, d.x) - math.pi / 2
        sky.sun_disc = False; sky.altitude = 200; sky.air_density = 1.0; sky.aerosol_density = niebo_kamery.get('aerozol', 1.6)
        b2 = nt.nodes.new('ShaderNodeBackground'); b2.inputs[1].default_value = niebo_kamery.get('sila', 0.06)
        nt.links.new(sky.outputs['Color'], b2.inputs['Color'])
        if niebo_kamery.get('gradient'):   # niebo r1 (karta nieba 19.11, L4/N1): kamera widzi gradient wysokości kąta (dół przy horyzoncie jasny, góra nasycony błękit) zamiast płaskiego Sky Texture
            tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
            mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.0; mr.inputs['From Max'].default_value = 0.70; nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
            rp = nt.nodes.new('ShaderNodeValToRGB'); el = rp.color_ramp.elements; g = niebo_kamery['gradient']
            el[0].position, el[0].color = g[0][0], ST.srgb(g[0][1]); el[1].position, el[1].color = g[-1][0], ST.srgb(g[-1][1])
            for (q, c) in g[1:-1]: e = el.new(q); e.color = ST.srgb(c)
            nt.links.new(mr.outputs['Result'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], b2.inputs['Color']); b2.inputs[1].default_value = 1.0
        lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); nt.links.new(bg.outputs[0], mx.inputs[1]); nt.links.new(b2.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], nt.nodes['World Output'].inputs['Surface'])
    return w


def slonce(sila=1.0):
    """Słońce z biblii światła (studio.py): ten sam obrót, barwa i miękkość co dla obiektów."""
    d = bpy.data.lights.new('slonce', 'SUN'); d.energy = ST.SLONCE_SILA * sila; d.color = ST.srgb(ST.SLONCE_KOLOR)[:3]; d.angle = math.radians(ST.SLONCE_KAT)
    o = bpy.data.objects.new('slonce', d); bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = [math.radians(a) for a in ST.SLONCE_ROT]; return o


def kamera_gry(W, yT, yB, px, x_cam=0.0, h=H_OKA, f=F):
    """Kamera perspektywiczna z oka gry (wysokość h, patrzy poziomo w +Y): kadr W j. ekranu szeroki, od yT do yB j. ekranu pod horyzontem (yT < 0 = nad)."""
    s = bpy.context.scene
    c = bpy.data.cameras.new('kam'); c.type = 'PERSP'; c.sensor_fit = 'HORIZONTAL'; c.sensor_width = 36.0; c.lens = 36.0 * f / W
    c.clip_start = 1.0; c.clip_end = 2e6
    o = bpy.data.objects.new('kam', c); s.collection.objects.link(o); s.camera = o
    o.location = (x_cam, 0, h); o.rotation_euler = (math.radians(90), 0, 0)
    s.render.resolution_x = int(round(W * px)); s.render.resolution_y = int(round((yB - yT) * px)); s.render.resolution_percentage = 100
    # przesunięcie kadru: horyzont (punkt daleko na wysokości oka) w wierszu −yT od góry; liniowe w shift_y, więc dwa pomiary wystarczą
    cel = 1 - (0 - yT) / (yB - yT)   # pozycja horyzontu od dołu kadru (0…1)
    def hor(sy): c.shift_y = sy; bpy.context.view_layer.update(); return world_to_camera_view(s, o, Vector((x_cam, 1e6, h))).y
    a0, a1 = hor(0.0), hor(0.1); c.shift_y = (cel - a0) / ((a1 - a0) / 0.1); bpy.context.view_layer.update()
    return o


def pobierz_teksture(plik):
    """Brak pliku (GitHub Actions ma tylko 1k z render.yml): pobiera ten sam plik 2k z Poly Haven (CC0), jak lokalnie;
    forest_leaves_02 ma tam kolor pod nazwą „diffuse”, nie „diff”. Bez sieci zostaje zastępstwo 1k poniżej."""
    import re, urllib.request
    m = re.match(r'^([a-z0-9_]+?)_(diff|nor_gl)_(1k|2k)\.jpg$', plik)
    if not m or not A.tekstury: return
    n, rodz, roz = m.groups(); zdal = n + '_' + ('diffuse' if (n == 'forest_leaves_02' and rodz == 'diff') else rodz) + '_' + roz + '.jpg'
    try:
        os.makedirs(A.tekstury, exist_ok=True)
        cel = os.path.join(A.tekstury, plik)
        urllib.request.urlretrieve('https://dl.polyhaven.org/file/ph-assets/Textures/jpg/%s/%s/%s' % (roz, n, zdal), cel + '.part'); os.replace(cel + '.part', cel)
        print('TEKSTURA pobrana', plik)
    except Exception as e: print('TEKSTURA brak', plik, e)


def tekstura(nt, plik, wsp, nie_kolor=False):
    sc = os.path.join(A.tekstury, plik)
    if not os.path.exists(sc): pobierz_teksture(plik)
    if not os.path.exists(sc):   # GitHub Actions (render.yml) pobiera tekstury 1k; forest_leaves_02 ma tam inną nazwę pliku (diffuse), więc zastępczo forest_leaves_04
        for z in (plik.replace('_2k', '_1k'), plik.replace('_2k', '_1k').replace('forest_leaves_02', 'forest_leaves_04')):
            if os.path.exists(os.path.join(A.tekstury, z)): print('TEKSTURA zastępcza', plik, '→', z); sc = os.path.join(A.tekstury, z); break
    im = bpy.data.images.load(sc, check_existing=True)
    if nie_kolor: im.colorspace_settings.name = 'Non-Color'
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; t.interpolation = 'Cubic'
    nt.links.new(wsp, t.inputs['Vector']); return t


def mieszaj(nt, fac, a, b):
    m = nt.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'
    nt.links.new(fac, m.inputs[0]) if not isinstance(fac, float) else m.inputs[0].__setattr__('default_value', fac)
    for i, v in ((6, a), (7, b)):
        if isinstance(v, tuple): m.inputs[i].default_value = v
        else: nt.links.new(v, m.inputs[i])
    return m.outputs[2]


def powietrze(nt, shader_out, d0, d1, maks, kolor=MGLA, wyk=1.0, od=0.0, wyjscie='View Distance'):
    """Perspektywa powietrzna: mieszanie powierzchni z barwą mgły (emisja) według odległości od kamery: od przy d0, maks przy d1."""
    cd = nt.nodes.new('ShaderNodeCameraData'); mr = nt.nodes.new('ShaderNodeMapRange'); mr.clamp = True
    mr.inputs['From Min'].default_value = d0; mr.inputs['From Max'].default_value = d1; mr.inputs['To Min'].default_value = od; mr.inputs['To Max'].default_value = maks
    nt.links.new(cd.outputs[wyjscie], mr.inputs['Value'])
    fac = mr.outputs['Result']
    if wyk != 1.0:
        pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = wyk; nt.links.new(mr.outputs['Result'], pw.inputs[0]); fac = pw.outputs[0]
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = ST.srgb(kolor); em.inputs['Strength'].default_value = 1.0
    mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(fac, mx.inputs[0]); nt.links.new(shader_out, mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    return mx.outputs[0]


def render(nazwa, meta_extra=None, px=1.0):
    s = bpy.context.scene; bpy.context.view_layer.update()
    s.render.filepath = os.path.join(A.out, nazwa + '.png'); bpy.ops.render.render(write_still=True)
    meta = {'px': px, 'ax': 0.0, 'ay': 0.0, 'w': s.render.resolution_x, 'h': s.render.resolution_y}
    if meta_extra: meta.update(meta_extra)
    json.dump(meta, open(os.path.join(A.out, nazwa + '.json'), 'w')); print('RENDER', nazwa, meta)


# ---------- niebo ----------
def niebo():
    """Niebo od horyzontu do 45° w górę (w grze: dolna krawędź na horyzoncie, wiersze liniowe w tangensie kąta jak ekran), szerokość 1120 j."""
    s = czysto(przezroczyste=False, samples=16); swiat(niebo_kamery={'sila': SILA_NIEBA, 'aerozol': AEROZOL, 'gradient': GRADIENT_NIEBA})
    # niebo r1: Standard (gradient podaje gotowe kolory sRGB; dawniej 'Khronos PBR Neutral' dla Sky Texture)   # tylko niebo: jasny pas przy horyzoncie przechodzi miękko w biel (Standard ucina kanały i daje turkus)
    px = A.px or 0.4; W = 1120; kamera_gry(W, -F, 0, px)
    render('sc_niebo', {'ax': W * px / 2, 'ay': F * px, 'opis': 'dolna krawędź = horyzont, wysokość F j.'}, px)


# ---------- ziemia ----------
def mat_ziemi(uklad='pion', zdzblo=False):
    """zdzblo=True: materiał źdźbeł łąki (osadzenie 22.11): ta sama barwa ziemi, liczona w punkcie nasady kępki (atrybut instancji 'korzen'),
    ciemna nasada, jasny koniec (UV v: 0 nasada → 1 koniec), bez smug ZDZBLA i bez mapy normalnych zdjęcia."""
    ZDZBLA = ZDZBLA_U[uklad]
    m = bpy.data.materials.new('ziemia'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.95; b.inputs['Specular IOR Level'].default_value = 0.0   # laka-b: bez połysku (przy kącie patrzenia dal łąki bielała, D2); było 0,92 / 0,25
    tc = nt.nodes.new('ShaderNodeNewGeometry')   # pozycja w świecie (płaszczyzna jest przeskalowana, więc nie współrzędne obiektu)
    if zdzblo: ak = nt.nodes.new('ShaderNodeAttribute'); ak.attribute_type = 'INSTANCER'; ak.attribute_name = 'korzen'; P = ak.outputs['Vector']
    else: P = tc.outputs['Position']
    sxyz = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(P, sxyz.inputs['Vector'])
    def mat(op, x, y=None, z=None):   # A3: węzeł Math; argumenty: gniazdo albo liczba
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((x, y, z)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: nt.links.new(v, n.inputs[i])
        return n.outputs[0]
    def odl(a_bl, a_dal):   # A3: wartość a_bl blisko (Y ≤ y_bl) → a_dal daleko (Y ≥ y_dal), liniowo w ln(Y)
        r = nt.nodes.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = math.log(LAKA['y_bl']); r.inputs['From Max'].default_value = math.log(LAKA['y_dal'])
        r.inputs['To Min'].default_value = a_bl; r.inputs['To Max'].default_value = a_dal; nt.links.new(mat('LOGARITHM', mat('MAXIMUM', sxyz.outputs['Y'], 1.0), math.e), r.inputs['Value']); return r.outputs['Result']
    def skala(k, obrot=0.0, przes=(0, 0, 0)):
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / k, 1 / k, 1 / k)
        mp.inputs['Rotation'].default_value = (0, 0, math.radians(obrot)); mp.inputs['Location'].default_value = przes
        nt.links.new(P, mp.inputs['Vector']); return mp.outputs['Vector']
    w1 = skala(150.0); w2 = skala(205.0, 37, (0.31, 0.17, 0))
    mech = tekstura(nt, 'forrest_ground_01_diff_2k.jpg', w1); mech2 = tekstura(nt, 'forest_leaves_02_diff_2k.jpg', w2)
    n1 = tekstura(nt, 'forrest_ground_01_nor_gl_2k.jpg', w1, True); n2 = tekstura(nt, 'forest_leaves_02_nor_gl_2k.jpg', w2, True)
    # plamy: duży szum miesza dwa mchy (bez powtarzalnego wzoru kafla)
    sz = nt.nodes.new('ShaderNodeTexNoise'); sz.inputs['Scale'].default_value = 0.0035; sz.inputs['Detail'].default_value = 3
    nt.links.new(P, sz.inputs['Vector'])
    rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = 0.42; rp.color_ramp.elements[1].position = 0.62
    nt.links.new(sz.outputs['Fac'], rp.inputs['Fac'])
    kol = mieszaj(nt, rp.outputs['Color'], mech.outputs['Color'], mech2.outputs['Color'])
    # stylizacja (szablon projektantki „stylized-realistic”): ze zdjęcia mchu bierzemy tylko jasność (prawdziwy rysunek kępek, gałązek i cieni),
    # barwę daje paleta mchu sceny (ciemna → jasna zieleń, jak wizja głębi 6.11); kontrast drobnych plam ściszony (tło spokojniejsze niż wizje)
    bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(kol, bw.inputs['Color'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.04; mr.inputs['From Max'].default_value = 0.42
    mr.inputs['To Min'].default_value = 0.40; mr.inputs['To Max'].default_value = 0.64; nt.links.new(bw.outputs['Val'], mr.inputs['Value'])   # laka-b: zdjęcie słabiej (0,22–0,78), bo w perspektywie daje poziome smugi (Ł5)
    pal = nt.nodes.new('ShaderNodeValToRGB'); el = pal.color_ramp.elements
    el[0].position = 0.0; el[0].color = ST.srgb(PALETA_MCHU[0]); el[1].position = 1.0; el[1].color = ST.srgb(PALETA_MCHU[2])
    e = el.new(0.5); e.color = ST.srgb(PALETA_MCHU[1])
    nt.links.new(mat('MULTIPLY_ADD', mat('SUBTRACT', mr.outputs['Result'], 0.52), odl(LAKA['kont_bl'], LAKA['kont_dal']), 0.52), pal.inputs['Fac'])   # A3: rysunek mocniej blisko, słabiej daleko
    # duże plamy: trochę cieplejszego (suchszy mech) i ciemniejszego (wilgoć) koloru, żeby ziemia nie była jednolita
    sz2 = nt.nodes.new('ShaderNodeTexNoise'); sz2.inputs['Scale'].default_value = 0.004; sz2.inputs['Detail'].default_value = 4; sz2.inputs['Roughness'].default_value = 0.6; nt.links.new(P, sz2.inputs['Vector'])
    pl = nt.nodes.new('ShaderNodeValToRGB'); pe = pl.color_ramp.elements
    pe[0].position = 0.25; pe[0].color = ST.srgb('#1f5e1e'); pe[1].position = 0.75; pe[1].color = ST.srgb('#86b443')
    nt.links.new(sz2.outputs['Fac'], pl.inputs['Fac'])
    ton = nt.nodes.new('ShaderNodeMix'); ton.data_type = 'RGBA'; ton.blend_type = 'OVERLAY'; ton.inputs[0].default_value = 0.5
    nt.links.new(pal.outputs['Color'], ton.inputs[6]); nt.links.new(pl.outputs['Color'], ton.inputs[7])
    # 10% barwy ze zdjęcia: brązowe gałązki i suche listki zostają (bez nich mech wygląda jak trawnik)
    mech_kol = mieszaj(nt, 0.10, ton.outputs[2], kol)
    # r2 (tor A, 12.11: „ziemia jak trawnik”): w głębi lasu (od ok. 700 j. świata, warstwy 3–5) plamy ściółki pod drzewami: drobna ściółka ze zdjęcia
    # forest_leaves_04 w palecie brązowo-oliwkowej, przemieszana z mchem szumem; polana i poziom konewki zostają mchem (czytelność rzeczy do stuknięcia)
    w3 = skala(110.0, 71, (0.13, 0.57, 0)); sc = tekstura(nt, 'forest_leaves_04_diff_2k.jpg', w3)
    bw2 = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(sc.outputs['Color'], bw2.inputs['Color'])
    pal2 = nt.nodes.new('ShaderNodeValToRGB'); e2 = pal2.color_ramp.elements; e2[0].position = 0.05; e2[0].color = ST.srgb('#3a3418'); e2[1].position = 0.6; e2[1].color = ST.srgb('#8a7a44')
    nt.links.new(bw2.outputs['Val'], pal2.inputs['Fac'])
    sz3 = nt.nodes.new('ShaderNodeTexNoise'); sz3.inputs['Scale'].default_value = 0.006; sz3.inputs['Detail'].default_value = 4; nt.links.new(P, sz3.inputs['Vector'])
    gl = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(P, gl.inputs['Vector'])
    gm = nt.nodes.new('ShaderNodeMapRange'); gm.inputs['From Min'].default_value = 1150; gm.inputs['From Max'].default_value = 2200; nt.links.new(gl.outputs['Y'], gm.inputs['Value'])   # od warstwy 3–4 na komputerze (984 j.) i 4 na telefonie: brąz ściółki za konewką szarzał jej pierścień (lekcja r1)
    pr = nt.nodes.new('ShaderNodeMapRange'); pr.inputs['From Min'].default_value = 0.47; pr.inputs['From Max'].default_value = 0.62; nt.links.new(sz3.outputs['Fac'], pr.inputs['Value'])
    ml = nt.nodes.new('ShaderNodeMath'); ml.operation = 'MULTIPLY'; nt.links.new(pr.outputs['Result'], ml.inputs[0]); nt.links.new(gm.outputs['Result'], ml.inputs[1])
    ml2 = nt.nodes.new('ShaderNodeMath'); ml2.operation = 'MULTIPLY'; ml2.inputs[1].default_value = LITTER_MAX; nt.links.new(ml.outputs[0], ml2.inputs[0])
    kol_z = mieszaj(nt, ml2.outputs[0], mech_kol, pal2.outputs['Color'])
    # łąka A (20.11): źdźbła trawy w „przestrzeni ekranu”: U = x/w, V = ln(y)·H_OKA/(w·asp), więc kępka ma na ekranie ok. w·F/y szerokości
    # i asp razy tyle wysokości na każdej głębokości (pionowe źdźbła malejące z głębią, Ł4–Ł5); ciemne szczeliny u nasady, jasne końcówki
    sx = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(P, sx.inputs['Vector'])
    # laka-b r3: U = X/w dawało izolinie zbiegające się w punkcie zbiegu (z boku ekranu źdźbła leżały prawie poziomo, Ł5 0,62–0,68 w poziomie).
    # Teraz prawie ekranowo: T = Y^(p−1), U = X·T·k, V = T·H_OKA·k/asp, k = F/(w·Yref^p): na ekranie x ∝ Y^(−p), więc źdźbła są pionowe
    # i maleją w głąb łagodnie (p = 0,3); szerokość w j. ekranu przy Yref = 1000 j. świata
    P_Z, Y_REF = 0.3, 1000.0; kz = F / (ZDZBLA['w'] * Y_REF ** P_Z)
    my = nt.nodes.new('ShaderNodeMath'); my.operation = 'MAXIMUM'; my.inputs[1].default_value = 50.0; nt.links.new(sx.outputs['Y'], my.inputs[0])
    tp = nt.nodes.new('ShaderNodeMath'); tp.operation = 'POWER'; tp.inputs[1].default_value = P_Z - 1.0; nt.links.new(my.outputs[0], tp.inputs[0])
    ux0 = nt.nodes.new('ShaderNodeMath'); ux0.operation = 'MULTIPLY'; nt.links.new(sx.outputs['X'], ux0.inputs[0]); nt.links.new(tp.outputs[0], ux0.inputs[1])
    ux = nt.nodes.new('ShaderNodeMath'); ux.operation = 'MULTIPLY'; ux.inputs[1].default_value = kz; nt.links.new(ux0.outputs[0], ux.inputs[0])
    vy = nt.nodes.new('ShaderNodeMath'); vy.operation = 'MULTIPLY'; vy.inputs[1].default_value = H_OKA * kz / ZDZBLA['asp']; nt.links.new(tp.outputs[0], vy.inputs[0])
    uv = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(ux.outputs[0], uv.inputs[0]); nt.links.new(vy.outputs[0], uv.inputs[1])
    # r2: smugi zamiast komórek: szum wydłużony w pionie (kępki), drobny szum jeszcze węższy (pojedyncze źdźbła), losowa jasność kępki z Voronoi
    def skal(v, sx, sy, przes=0.0):
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (sx, sy, 1); mp.inputs['Location'].default_value = (przes, przes * 0.7, przes * 0.3); nt.links.new(v, mp.inputs['Vector']); return mp.outputs['Vector']
    dz = nt.nodes.new('ShaderNodeTexNoise'); dz.inputs['Scale'].default_value = 0.35; dz.inputs['Detail'].default_value = 2; nt.links.new(uv.outputs[0], dz.inputs['Vector'])
    dm = nt.nodes.new('ShaderNodeVectorMath'); dm.operation = 'MULTIPLY_ADD'; dm.inputs[1].default_value = (0.8, 0.25, 0); nt.links.new(dz.outputs['Color'], dm.inputs[0]); nt.links.new(uv.outputs[0], dm.inputs[2])
    uvd = dm.outputs['Vector']
    vk = nt.nodes.new('ShaderNodeTexVoronoi'); vk.inputs['Scale'].default_value = 1.0; vk.inputs['Randomness'].default_value = 1.0; nt.links.new(skal(uvd, 1.2, 0.8), vk.inputs['Vector'])
    s1 = nt.nodes.new('ShaderNodeTexNoise'); s1.inputs['Scale'].default_value = 1.0; s1.inputs['Detail'].default_value = 1; s1.inputs['Roughness'].default_value = 0.5; nt.links.new(skal(uvd, 2.6, 0.55, 3.1), s1.inputs['Vector'])
    s2 = nt.nodes.new('ShaderNodeTexNoise'); s2.inputs['Scale'].default_value = 1.0; s2.inputs['Detail'].default_value = 0; nt.links.new(skal(uvd, 7.0, 0.9, 7.7), s2.inputs['Vector'])
    sm = nt.nodes.new('ShaderNodeMath'); sm.operation = 'MULTIPLY_ADD'; sm.inputs[1].default_value = ZDZBLA['drobne']; nt.links.new(s2.outputs['Fac'], sm.inputs[0]); nt.links.new(s1.outputs['Fac'], sm.inputs[2])
    sep_c = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(vk.outputs['Color'], sep_c.inputs['Color'])
    sk = nt.nodes.new('ShaderNodeMath'); sk.operation = 'MULTIPLY_ADD'; sk.inputs[1].default_value = 0.45; nt.links.new(sep_c.outputs[0], sk.inputs[0]); nt.links.new(sm.outputs[0], sk.inputs[2])
    zr = nt.nodes.new('ShaderNodeMapRange'); off = (ZDZBLA['drobne'] - 0.6) * 0.5; zr.inputs['From Min'].default_value = 0.55 + off; zr.inputs['From Max'].default_value = 1.25 + off;   # laka-b r5: przesunięcie zakresu o średnią dodatkowego szumu (bez obcięcia jasnych końców)
    zr.inputs['To Min'].default_value = ZDZBLA['ciem']; zr.inputs['To Max'].default_value = ZDZBLA['jasn']
    nt.links.new(sk.outputs[0], zr.inputs['Value'])
    cj = nt.nodes.new('ShaderNodeCombineXYZ'); [nt.links.new(zr.outputs['Result'], cj.inputs[i]) for i in range(3)]
    zm2 = nt.nodes.new('ShaderNodeMix'); zm2.data_type = 'RGBA'; zm2.blend_type = 'MULTIPLY'; zm2.inputs[0].default_value = 1.0
    nt.links.new(kol_z, zm2.inputs[6])
    if zdzblo:   # osadzenie 22.11: źdźbło = barwa ziemi w nasadzie × (nasada ciemna → koniec jasny) × losowa jasność kępki
        uvm = nt.nodes.new('ShaderNodeUVMap'); uvm.uv_map = 'UVMap'; su = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(uvm.outputs['UV'], su.inputs[0])
        pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = LAKA['grad_p']; nt.links.new(su.outputs['Y'], pw.inputs[0])
        gr = nt.nodes.new('ShaderNodeMath'); gr.operation = 'MULTIPLY_ADD'; gr.inputs[1].default_value = LAKA['koniec'] - LAKA['nasada']; gr.inputs[2].default_value = LAKA['nasada']; nt.links.new(pw.outputs[0], gr.inputs[0])
        oi = nt.nodes.new('ShaderNodeObjectInfo'); rj = nt.nodes.new('ShaderNodeMapRange'); rj.inputs['To Min'].default_value = 1 - LAKA['los_jas']; rj.inputs['To Max'].default_value = 1 + LAKA['los_jas']; nt.links.new(oi.outputs['Random'], rj.inputs['Value'])
        gm2 = nt.nodes.new('ShaderNodeMath'); gm2.operation = 'MULTIPLY'; nt.links.new(mat('MULTIPLY_ADD', mat('SUBTRACT', gr.outputs[0], 1.0), odl(1.0, LAKA['zd_dal']), 1.0), gm2.inputs[0]); nt.links.new(rj.outputs['Result'], gm2.inputs[1])   # A3: kontrast źdźbła słabnie w dali
        cz = nt.nodes.new('ShaderNodeCombineXYZ'); [nt.links.new(gm2.outputs[0], cz.inputs[i]) for i in range(3)]; nt.links.new(cz.outputs[0], zm2.inputs[7])
        b.inputs['Roughness'].default_value = LAKA['szorst']
    elif LAKA['wl']:   # pod źdźbłami: smugi ZDZBLA ściszone (LAKA smuga), podłoże ciemniejsze (szczeliny między kępkami)
        sm2 = nt.nodes.new('ShaderNodeMix'); sm2.data_type = 'RGBA'; sm2.inputs[0].default_value = LAKA['smuga']; sm2.inputs[6].default_value = (1, 1, 1, 1); nt.links.new(cj.outputs[0], sm2.inputs[7])
        pd = nt.nodes.new('ShaderNodeMix'); pd.data_type = 'RGBA'; pd.blend_type = 'MULTIPLY'; pd.inputs[0].default_value = 1.0; nt.links.new(sm2.outputs[2], pd.inputs[6]); pd.inputs[7].default_value = (LAKA['podloze'],) * 3 + (1,)
        nt.links.new(pd.outputs[2], zm2.inputs[7])
    else: nt.links.new(cj.outputs[0], zm2.inputs[7])
    if zdzblo and LAKA['zolc'] > 0:   # koniec źdźbła ku żółtej zieleni (jak jasne końce u projektantki): mieszanie z ZOLTY ∝ zolc · v^grad_p
        zf = nt.nodes.new('ShaderNodeMath'); zf.operation = 'MULTIPLY'; zf.inputs[1].default_value = LAKA['zolc']; nt.links.new(pw.outputs[0], zf.inputs[0])
        zm3 = nt.nodes.new('ShaderNodeMix'); zm3.data_type = 'RGBA'; nt.links.new(zf.outputs[0], zm3.inputs[0]); nt.links.new(zm2.outputs[2], zm3.inputs[6])
        zm3.inputs[7].default_value = tuple(LAKA['zolty']) + (1,); kon = zm3.outputs[2]
    else: kon = zm2.outputs[2]
    # A3: plamy cienia (szum w świecie: kępy i nierówności; ten sam w źdźbłach, bo P = nasada) i winieta (promień w przestrzeni obrazu ziemi:
    # u = |X|·F/Y przez W/2, v = F·H_OKA/Y przez DOL); mnożnik barwy: jeden minus cień plamy (w dali ułamek cien_dal) minus winieta
    E_ = EKRAN[uklad]; szc = nt.nodes.new('ShaderNodeTexNoise'); szc.inputs['Scale'].default_value = LAKA['cien_sk']; szc.inputs['Detail'].default_value = 3; szc.inputs['Roughness'].default_value = 0.55; nt.links.new(P, szc.inputs['Vector'])
    pc = nt.nodes.new('ShaderNodeMapRange'); pc.inputs['From Min'].default_value = LAKA['cien_p'] - 0.14; pc.inputs['From Max'].default_value = LAKA['cien_p']; pc.inputs['To Min'].default_value = 1.0; pc.inputs['To Max'].default_value = 0.0; nt.links.new(szc.outputs['Fac'], pc.inputs['Value'])
    pc.interpolation_type = 'SMOOTHSTEP'
    cie = mat('MULTIPLY', mat('MULTIPLY', pc.outputs['Result'], LAKA['cien']), odl(1.0, LAKA['cien_dal']))
    yy = mat('MAXIMUM', sxyz.outputs['Y'], 1.0); u = mat('MULTIPLY', mat('DIVIDE', mat('ABSOLUTE', sxyz.outputs['X']), yy), F / (E_['W'] / 2)); v = mat('DIVIDE', F * H_OKA / E_['DOL'], yy)
    rr = mat('SQRT', mat('ADD', mat('MULTIPLY', u, u), mat('MULTIPLY', v, v)))
    vg = nt.nodes.new('ShaderNodeMapRange'); vg.inputs['From Min'].default_value = LAKA['vin_r']; vg.inputs['From Max'].default_value = 1.25; vg.inputs['To Max'].default_value = LAKA['vin']; vg.interpolation_type = 'SMOOTHSTEP'; nt.links.new(rr, vg.inputs['Value'])
    mn = mat('MAXIMUM', mat('SUBTRACT', mat('SUBTRACT', 1.0, cie), vg.outputs['Result']), 0.0)
    ccn = nt.nodes.new('ShaderNodeCombineXYZ'); [nt.links.new(mn, ccn.inputs[i]) for i in range(3)]
    if LAKA['sucha'] > 0 or LAKA['wilg'] > 0:   # A3b: plamy barwy (ten sam szum w ziemi i źdźbłach, bo P = nasada)
        ssz = nt.nodes.new('ShaderNodeTexNoise'); ssz.inputs['Scale'].default_value = LAKA['sucha_sk']; ssz.inputs['Detail'].default_value = 2; ssz.inputs['Roughness'].default_value = 0.5; nt.links.new(P, ssz.inputs['Vector'])
        def prog(a, b):
            r = nt.nodes.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; r.inputs['From Min'].default_value = a; r.inputs['From Max'].default_value = b; nt.links.new(ssz.outputs['Fac'], r.inputs['Value']); return r.outputs['Result']
        ms = prog(LAKA['sucha_p'], LAKA['sucha_p'] + 0.1); mw = mat('SUBTRACT', 1.0, prog(1 - LAKA['sucha_p'] - 0.1, 1 - LAKA['sucha_p']))
        hs = nt.nodes.new('ShaderNodeHueSaturation'); nt.links.new(kon, hs.inputs['Color'])
        nt.links.new(mat('MULTIPLY_ADD', mw, LAKA['wilg'], mat('MULTIPLY_ADD', ms, -LAKA['sucha'], 0.5)), hs.inputs['Hue'])
        nt.links.new(mat('MULTIPLY_ADD', ms, LAKA['sucha_sat'] - 1.0, 1.0), hs.inputs['Saturation']); kon = hs.outputs['Color']
    fin = nt.nodes.new('ShaderNodeMix'); fin.data_type = 'RGBA'; fin.blend_type = 'MULTIPLY'; fin.inputs[0].default_value = 1.0; nt.links.new(kon, fin.inputs[6]); nt.links.new(ccn.outputs[0], fin.inputs[7])
    nt.links.new(fin.outputs[2], b.inputs['Base Color'])
    if not zdzblo:
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.8
        nt.links.new(mieszaj(nt, rp.outputs['Color'], n1.outputs['Color'], n2.outputs['Color']), nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    out = powietrze(nt, b.outputs[0], 900, 9000, 0.02)   # laka-b: 0,05 → 0,02 (D2)
    #   # łąka A: 0,32 → 0,05 (r4) (dal łąki nasycona jak wzór, D1–D3)
    #   # lekka: mgiełkę warstw dokłada gra (glBarwy), razem nie może zszarzeć ziemi za konewką
    nt.links.new(out, nt.nodes['Material Output'].inputs['Surface'])
    return m


def kepka_proto(nazwa, rng, mat):
    """Jedna kępka (wysokość 1, nasada w (0, 0, 0)): n_zd źdźbeł-wstęg, każde z losowym azymutem, pochyleniem i zgięciem łukiem na zewnątrz,
    zwężone do ostrego końca; UV v = 0 nasada → 1 koniec (gradient barwy w materiale)."""
    import numpy as np
    V, Fc, U = [], [], []; sg = int(LAKA['seg'])
    for b in range(int(LAKA['n_zd'])):
        az = rng.uniform(0, 2 * math.pi); r0 = LAKA['rozrzut'] * math.sqrt(rng.uniform(0, 1)); a0 = rng.uniform(0, 2 * math.pi)
        x0, y0 = r0 * math.cos(a0), r0 * math.sin(a0); th0 = math.radians(LAKA['pochyl']) * math.sqrt(rng.uniform(0, 1)); zg = math.radians(LAKA['zgiecie']) * rng.uniform(0.3, 1.0)
        L = rng.uniform(LAKA['dl_min'], 1.0); w = LAKA['szer'] * rng.uniform(0.7, 1.3); d = (math.cos(az), math.sin(az)); bok = (-d[1], d[0])
        p = [x0, y0, 0.0]; base = len(V); ds = L / sg
        for i in range(sg + 1):
            t = i / sg; th = th0 + zg * t * t; ww = w * (1 - t ** 1.6) * 0.5 if i < sg else 0.0
            V += [(p[0] - bok[0] * ww, p[1] - bok[1] * ww, p[2]), (p[0] + bok[0] * ww, p[1] + bok[1] * ww, p[2])]; U += [(0, t), (1, t)]
            p = [p[0] + d[0] * math.sin(th) * ds, p[1] + d[1] * math.sin(th) * ds, p[2] + math.cos(th) * ds]
        for i in range(sg): k = base + 2 * i; Fc.append((k, k + 1, k + 3, k + 2))
    me = bpy.data.meshes.new(nazwa); me.from_pydata(V, [], Fc); me.update()
    uv = me.uv_layers.new(name='UVMap'); uvd = [U[vi] for f in me.polygons for vi in f.vertices]
    for li, c in zip(range(len(uv.data)), uvd): uv.data[li].uv = c
    me.materials.append(mat); o = bpy.data.objects.new(nazwa, me); return o


def zdzbla(uklad, E):
    """Łąka z prawdziwych źdźbeł (osadzenie 22.11): punkty równo w przestrzeni ekranu (x_s, y_s pod horyzontem), w świecie d = F·H/y_s,
    skala kępki tak, by na ekranie miała h0·(y_s/G_OFF)^p j.; instancje kępek przez Geometry Nodes (atrybut 'korzen' = pozycja nasady dla materiału)."""
    import numpy as np
    rng = random.Random(int(LAKA['ziarno'])); npr = np.random.default_rng(int(LAKA['ziarno']))
    mat = mat_ziemi(uklad, zdzblo=True); kol = bpy.data.collections.new('kepki_laki')
    for i in range(int(LAKA['protos'])): kol.objects.link(kepka_proto(f'kepka_{i}', rng, mat))
    W, G, DOL = E['W'], E['G_OFF'], E['DOL']; h0, p = LAKA['h0'], LAKA['p']
    # gęstość na j.² ekranu ∝ 1/h_s² (pokrycie stałe przy malejących kępkach): liczba w pasach wierszy
    ys_all, xs_all = [], []
    edges = np.geomspace(LAKA['y_min'], DOL + 2 * h0, 160)
    for a, b in zip(edges[:-1], edges[1:]):
        ym = 0.5 * (a + b); hs = h0 * (ym / G) ** p; n = npr.poisson(LAKA['gest'] * (h0 / hs) ** 2 * (W + 4 * hs) * (b - a))
        ys_all.append(npr.uniform(a, b, n)); xs_all.append(npr.uniform(-W / 2 - 2 * hs, W / 2 + 2 * hs, n))
    ys = np.concatenate(ys_all); xs = np.concatenate(xs_all); n = len(ys)
    d = F * H_OKA / ys; X = xs * d / F; hs = h0 * (ys / G) ** p * (1 + LAKA['los_h'] * npr.uniform(-1, 1, n)); sw = hs * H_OKA / ys
    me = bpy.data.meshes.new('punkty_laki'); me.vertices.add(n); co = np.stack([X, d, np.zeros(n)], 1).astype(np.float32); me.vertices.foreach_set('co', co.ravel())
    for nm, typ, val in (('skala', 'FLOAT', sw), ('rot', 'FLOAT', npr.uniform(0, 2 * math.pi, n)), ('proto', 'INT', npr.integers(0, int(LAKA['protos']), n)), ('korzen', 'FLOAT_VECTOR', co)):
        at = me.attributes.new(nm, typ, 'POINT'); at.data.foreach_set('vector' if typ == 'FLOAT_VECTOR' else 'value', np.asarray(val).astype(np.int32 if typ == 'INT' else np.float32).ravel())
    me.update(); ob = bpy.data.objects.new('laka_punkty', me); bpy.context.scene.collection.objects.link(ob)
    ng = bpy.data.node_groups.new('laka', 'GeometryNodeTree'); ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = ng.nodes; Lk = ng.links; gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    ci = N.new('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value = kol; ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
    io = N.new('GeometryNodeInstanceOnPoints'); io.inputs['Pick Instance'].default_value = True
    def atr(nm, typ):
        a = N.new('GeometryNodeInputNamedAttribute'); a.data_type = typ; a.inputs['Name'].default_value = nm; return a.outputs['Attribute']
    cx = N.new('ShaderNodeCombineXYZ'); Lk.new(atr('rot', 'FLOAT'), cx.inputs['Z'])
    Lk.new(gi.outputs[0], io.inputs['Points']); Lk.new(ci.outputs[0], io.inputs['Instance']); Lk.new(atr('proto', 'INT'), io.inputs['Instance Index'])
    Lk.new(cx.outputs[0], io.inputs['Rotation']); Lk.new(atr('skala', 'FLOAT'), io.inputs['Scale']); Lk.new(io.outputs[0], go.inputs[0])
    md = ob.modifiers.new('laka', 'NODES'); md.node_group = ng
    print(f'ŁĄKA {uklad}: kępek {n}, źdźbeł {n * int(LAKA["n_zd"])}')
    return ob


def korony_cien():
    """r2 (tor A, 12.11: „plamy światła”): niewidoczna dla kamery warstwa koron nad ziemią lasu ,
    która w słońcu z biblii rzuca na ziemię plamy cienia i światła (wizje 1–3: słońce przez korony), od ok. 1100 j. świata (telefon: warstwa 4, komputer: 3–4).
    Polana, poziom konewki i ziemia za konewką zostają w pełnym słońcu."""
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 30600, 60)); g = bpy.context.object; g.scale = (80000, 60000, 1); g.name = 'koronny_cien'
    g.visible_camera = False; g.visible_glossy = False; g.visible_transmission = False
    m = bpy.data.materials.new('korony'); m.use_nodes = True; nt = m.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF'])
    tc = nt.nodes.new('ShaderNodeNewGeometry'); vo = nt.nodes.new('ShaderNodeTexNoise'); vo.inputs['Scale'].default_value = 0.022; vo.inputs['Detail'].default_value = 5; vo.inputs['Roughness'].default_value = 0.6
    nt.links.new(tc.outputs['Position'], vo.inputs['Vector'])
    pr = nt.nodes.new('ShaderNodeMapRange'); pr.inputs['From Min'].default_value = 0.44; pr.inputs['From Max'].default_value = 0.56; nt.links.new(vo.outputs['Fac'], pr.inputs['Value'])   # 0 = prześwit, 1 = liście
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Position'], sep.inputs['Vector'])
    gm = nt.nodes.new('ShaderNodeMapRange'); gm.inputs['From Min'].default_value = 1100; gm.inputs['From Max'].default_value = 1700; gm.inputs['To Max'].default_value = KORONY_GESTOSC; nt.links.new(sep.outputs['Y'], gm.inputs['Value'])   # od ok. 1100 j.: na komputerze warstwy 2–3 (811–984 j.) stoją za konewką, cień koron zszarzał jej pierścień (35 → 28); 12.11 wieczorem: to połączenie było połknięte przez komentarz, ziemia r2 wyszła bez cienia koron
    ml = nt.nodes.new('ShaderNodeMath'); ml.operation = 'MULTIPLY'; nt.links.new(pr.outputs['Result'], ml.inputs[0]); nt.links.new(gm.outputs['Result'], ml.inputs[1])
    df = nt.nodes.new('ShaderNodeBsdfDiffuse'); df.inputs['Color'].default_value = ST.srgb('#2f5a22'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(ml.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(df.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes['Material Output'].inputs['Surface']); g.data.materials.append(m); return g


def ziemia(uklad):
    E = EKRAN[uklad]; czysto(przezroczyste=False); swiat(0.6); slonce()
    px = A.px or 2.0
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 25000, 0)); p = bpy.context.object; p.scale = (60000, 50000, 1)
    p.data.materials.append(mat_ziemi(uklad)); korony_cien()
    if LAKA['wl']: zdzbla(uklad, EKRAN[uklad])
    kamera_gry(E['W'], 0, E['DOL'], px)
    render('sc_ziemia_' + uklad, {'ax': E['W'] * px / 2, 'ay': 0.0, 'g_off': E['G_OFF'], 'opis': 'górna krawędź = horyzont, środek = środek polany'}, px)


# ---------- ścieżka ----------
def sciezka():
    """Kafel ścieżki z góry: 96 j. w poprzek (ścieżka ok. 60 j. + brzegi z mchem przechodzące w przezroczystość), 192 j. wzdłuż (powtarzalny)."""
    czysto(przezroczyste=True); swiat(0.6); slonce()
    px = A.px or 4.0; W, Hh = 96.0, 192.0
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0)); p = bpy.context.object; p.scale = (W, Hh, 1)
    m = bpy.data.materials.new('sciezka'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.88; b.inputs['Specular IOR Level'].default_value = 0.3
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (W / 96.0, Hh / 96.0, 1)   # 1 kafel tekstury = 96 j. (powtarzalny wzdłuż: 2 kafle)
    nt.links.new(tc.outputs['UV'], mp.inputs['Vector'])
    lit = tekstura(nt, 'brown_mud_leaves_01_diff_2k.jpg', mp.outputs['Vector']); nlit = tekstura(nt, 'brown_mud_leaves_01_nor_gl_2k.jpg', mp.outputs['Vector'], True)
    # ścieżka A (20.11, karta 5.2): ze zdjęcia ubitej ziemi z liśćmi tylko jasność (rysunek grudek i liści), barwa z palety ciepłej ziemi wzoru
    bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(lit.outputs['Color'], bw.inputs['Color'])
    mr0 = nt.nodes.new('ShaderNodeMapRange'); mr0.inputs['From Min'].default_value = 0.03; mr0.inputs['From Max'].default_value = 0.35; nt.links.new(bw.outputs['Val'], mr0.inputs['Value'])
    pal = nt.nodes.new('ShaderNodeValToRGB'); el = pal.color_ramp.elements; el[0].color = ST.srgb(PALETA_SCIEZKI[0]); el[1].color = ST.srgb(PALETA_SCIEZKI[2]); e = el.new(0.5); e.color = ST.srgb(PALETA_SCIEZKI[1])
    nt.links.new(mr0.outputs['Result'], pal.inputs['Fac'])
    # kamyki 1–3 j.: małe komórki Voronoi, jasne (L* ok. 62–88, C* ≤ 10) z ciemniejszym brzegiem
    vk = nt.nodes.new('ShaderNodeTexVoronoi'); vk.inputs['Scale'].default_value = 15.0; vk.inputs['Randomness'].default_value = 1.0
    mpk = nt.nodes.new('ShaderNodeMapping'); mpk.inputs['Scale'].default_value = (W / 96.0, Hh / 96.0, 1); nt.links.new(tc.outputs['UV'], mpk.inputs['Vector']); nt.links.new(mpk.outputs['Vector'], vk.inputs['Vector'])
    wk = nt.nodes.new('ShaderNodeMath'); wk.operation = 'LESS_THAN'; wk.inputs[1].default_value = 0.16; nt.links.new(vk.outputs['Color'], wk.inputs[0])   # ok. 13% komórek to kamyki
    rk = nt.nodes.new('ShaderNodeMapRange'); rk.inputs['From Min'].default_value = 0.16; rk.inputs['From Max'].default_value = 0.24; rk.inputs['To Min'].default_value = 1.0; rk.inputs['To Max'].default_value = 0.0; nt.links.new(vk.outputs['Distance'], rk.inputs['Value'])
    mk = nt.nodes.new('ShaderNodeMath'); mk.operation = 'MULTIPLY'; nt.links.new(wk.outputs[0], mk.inputs[0]); nt.links.new(rk.outputs['Result'], mk.inputs[1])
    kk = nt.nodes.new('ShaderNodeValToRGB'); ke = kk.color_ramp.elements; ke[0].color = ST.srgb('#9c958b'); ke[1].color = ST.srgb('#e2ddce'); nt.links.new(vk.outputs['Distance'], kk.inputs['Fac'])
    kol = mieszaj(nt, mk.outputs[0], pal.outputs['Color'], kk.outputs['Color'])
    # brzegi A: pas kępek trawy (barwa nowej łąki, Voronoi jak kępki z góry) między ziemią a przezroczystością
    sepb = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['UV'], sepb.inputs['Vector'])
    dub = nt.nodes.new('ShaderNodeMath'); dub.operation = 'SUBTRACT'; dub.inputs[1].default_value = 0.5; nt.links.new(sepb.outputs['X'], dub.inputs[0])
    abb = nt.nodes.new('ShaderNodeMath'); abb.operation = 'ABSOLUTE'; nt.links.new(dub.outputs[0], abb.inputs[0])
    vt = nt.nodes.new('ShaderNodeTexVoronoi'); vt.inputs['Scale'].default_value = 22.0; mpt = nt.nodes.new('ShaderNodeMapping'); mpt.inputs['Scale'].default_value = (W / 96.0, Hh / 96.0, 1); nt.links.new(tc.outputs['UV'], mpt.inputs['Vector']); nt.links.new(mpt.outputs['Vector'], vt.inputs['Vector'])
    tb = nt.nodes.new('ShaderNodeMath'); tb.operation = 'MULTIPLY_ADD'; tb.inputs[1].default_value = 0.10; tb.inputs[2].default_value = 0.0; nt.links.new(vt.outputs['Distance'], tb.inputs[0]); nt.links.new(abb.outputs[0], tb.inputs[2])
    tr0 = nt.nodes.new('ShaderNodeMapRange'); tr0.inputs['From Min'].default_value = 0.35; tr0.inputs['From Max'].default_value = 0.38; nt.links.new(tb.outputs[0], tr0.inputs['Value'])   # 0 = ziemia, 1 = trawa
    tk = nt.nodes.new('ShaderNodeValToRGB'); te = tk.color_ramp.elements; te[0].color = ST.srgb(PALETA_MCHU[0]); te[1].color = ST.srgb(PALETA_MCHU[2]); te[1].position = 0.5; nt.links.new(vt.outputs['Distance'], tk.inputs['Fac'])
    kol2 = mieszaj(nt, tr0.outputs['Result'], kol, tk.outputs['Color'])
    nt.links.new(kol2, b.inputs['Base Color'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.9; nt.links.new(nlit.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    # brzeg: |u − 0,5| z drganiem szumu → przezroczystość (miękki, nieregularny brzeg; mech gry wchodzi na ścieżkę)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['UV'], sep.inputs['Vector'])
    du = nt.nodes.new('ShaderNodeMath'); du.operation = 'SUBTRACT'; du.inputs[1].default_value = 0.5; nt.links.new(sep.outputs['X'], du.inputs[0])
    ab = nt.nodes.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; nt.links.new(du.outputs[0], ab.inputs[0])
    sz2 = nt.nodes.new('ShaderNodeTexNoise'); sz2.inputs['Scale'].default_value = 7.0; sz2.inputs['Detail'].default_value = 6; sz2.inputs['Roughness'].default_value = 0.62
    mp3 = nt.nodes.new('ShaderNodeMapping'); mp3.inputs['Scale'].default_value = (1.0, Hh / W, 1); nt.links.new(tc.outputs['UV'], mp3.inputs['Vector']); nt.links.new(mp3.outputs['Vector'], sz2.inputs['Vector'])
    dr = nt.nodes.new('ShaderNodeMath'); dr.operation = 'MULTIPLY_ADD'; dr.inputs[1].default_value = 0.11; dr.inputs[2].default_value = -0.055; nt.links.new(sz2.outputs['Fac'], dr.inputs[0])
    su = nt.nodes.new('ShaderNodeMath'); su.operation = 'ADD'; nt.links.new(ab.outputs[0], su.inputs[0]); nt.links.new(dr.outputs[0], su.inputs[1])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.34; mr.inputs['From Max'].default_value = 0.48; mr.inputs['To Min'].default_value = 1.0; mr.inputs['To Max'].default_value = 0.0
    nt.links.new(su.outputs[0], mr.inputs['Value'])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(mr.outputs['Result'], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(b.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    p.data.materials.append(m)
    s = bpy.context.scene; c = bpy.data.cameras.new('kam'); c.type = 'ORTHO'; c.ortho_scale = Hh
    o = bpy.data.objects.new('kam', c); s.collection.objects.link(o); s.camera = o; o.location = (0, 0, 300); o.rotation_euler = (0, 0, 0)
    s.render.resolution_x = int(W * px); s.render.resolution_y = int(Hh * px)
    render('sc_sciezka', {'ax': 0.0, 'ay': 0.0, 'kafel': [W, Hh], 'opis': 'z góry, +Y obrazka = w głąb; szerokość ścieżki bez brzegów ok. 0,6–0,9 kafla'}, px)


# ---------- daleki las i wzgórza (słownik brył z rosliny.py) ----------
def mat_lisci(nazwa, kol, kol2, mgla_d=None):
    m = bpy.data.materials.new(nazwa); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.75; b.inputs['Specular IOR Level'].default_value = 0.2
    oi = nt.nodes.new('ShaderNodeObjectInfo'); tx = nt.nodes.new('ShaderNodeTexNoise'); tx.inputs['Scale'].default_value = 0.25; tx.inputs['Detail'].default_value = 4
    tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'], tx.inputs['Vector'])
    ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = 0.45; nt.links.new(oi.outputs['Random'], ad.inputs[0]); nt.links.new(tx.outputs['Fac'], ad.inputs[2])
    rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = ST.srgb(kol); rp.color_ramp.elements[1].color = ST.srgb(kol2)
    rp.color_ramp.elements[0].position = 0.35; rp.color_ramp.elements[1].position = 0.95; nt.links.new(ad.outputs[0], rp.inputs['Fac'])
    nt.links.new(rp.outputs['Color'], b.inputs['Base Color'])
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 0.35; nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
    bm = nt.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.5; nt.links.new(vo.outputs['Distance'], bm.inputs['Height']); nt.links.new(bm.outputs['Normal'], b.inputs['Normal'])
    out = b.outputs[0]
    if mgla_d: out = powietrze(nt, out, *mgla_d)
    nt.links.new(out, nt.nodes['Material Output'].inputs['Surface']); return m


def korona(c, r, m, ziarno, skala=(1, 1, 1)):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=c); o = bpy.context.object; o.data.materials.append(m)
    tx = bpy.data.textures.new('kepki%d' % ziarno, 'VORONOI'); tx.noise_scale = r * 0.02 + 0.1
    d = o.modifiers.new('kepki', 'DISPLACE'); d.texture = tx; d.strength = r * 0.24; d.mid_level = 0.6; o.scale = skala
    for p in o.data.polygons: p.use_smooth = True
    return o


def pien(r, h, m, loc=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=r, depth=h, location=(loc[0], loc[1], loc[2] + h / 2)); o = bpy.context.object; o.data.materials.append(m); return o


def stozki(z0, h, r0, n, m, ziarno):   # świerk: stożki od dołu do góry, każdy węższy (rosliny.py stos_stozkow)
    out = []
    for k in range(n):
        t = k / max(1, n - 1); r = r0 * (1 - 0.82 * t); hz = h / n * 1.9
        bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=r, radius2=r * 0.08, depth=hz, location=(0, 0, z0 + h * t * 0.86 + hz / 2))
        o = bpy.context.object; o.data.materials.append(m)
        tx = bpy.data.textures.new('igly%d_%d' % (ziarno, k), 'VORONOI'); tx.noise_scale = 0.2
        d = o.modifiers.new('igly', 'DISPLACE'); d.texture = tx; d.strength = 1.6; d.mid_level = 0.6; out.append(o)
    return out


def prototypy(mlisc, mszpil, msosna, kora, kora_b):
    """Pięć drzew tła (jednostki ekranu w skali 1): dąb, buk, brzoza, świerk, sosna; każde w osobnej kolekcji poza sceną (tylko do instancji)."""
    zb = []
    random.seed(3)
    for nazwa, typ, h, sz in [('dab', 'lisc', 60, 1.15), ('buk', 'lisc', 66, 0.95), ('brzoza', 'brzoza', 64, 0.75), ('swierk', 'swierk', 72, 1.0), ('sosna', 'sosna', 74, 1.0), ('krzew', 'krzew', 22, 1.0)]:
        obs = []
        if typ in ('lisc', 'brzoza'):
            obs.append(pien(h * 0.035, h * 0.62, kora_b if typ == 'brzoza' else kora))
            for j, (x, z, r) in enumerate([(0, .74, .2), (-.17, .62, .15), (.16, .64, .15), (-.06, .86, .13), (.08, .84, .12)]):
                obs.append(korona((x * h * sz, (j % 2) * 2 - 1, z * h), r * h * sz, mlisc, j + len(zb) * 10))
        elif typ == 'krzew':   # podszyt przed najbliższym rzędem: zasłania pnie (daleki las ma być spokojną ścianą koron, bez pionowych kresek)
            for j, (x, z, r) in enumerate([(0, .45, .55), (-.6, .35, .42), (.6, .38, .45), (.25, .7, .38)]):
                obs.append(korona((x * h, (j % 2) * 2 - 1, z * h), r * h, mlisc, 70 + j))
        elif typ == 'swierk':
            obs.append(pien(h * 0.03, h * 0.3, kora)); obs += stozki(h * 0.08, h * 0.9, h * 0.24, 6, mszpil, len(zb))
        else:
            obs.append(pien(h * 0.028, h * 0.8, kora))
            for j, (x, z, r) in enumerate([(0, .88, .16), (-.13, .8, .11), (.12, .82, .11)]):
                obs.append(korona((x * h, 0, z * h), r * h, msosna, 50 + j, (1.3, 1.0, 0.6)))
        c = bpy.data.collections.new('p_' + nazwa)
        for o in obs:
            for cc in list(o.users_collection): cc.objects.unlink(o)
            c.objects.link(o)
        zb.append(c)
    return zb


def prototypy_z_generatora(mgla):
    """Daleki las z generatora drzew (`zestaw/drzewo.py`, drzewa r1, 12.11): te same gatunki co w lesie gry w wersji tła (spokojniej, większe
    i rzadsze liście), w rozmiarach dawnych prototypów (j. ekranu przy skali 1); mgła z głębi kamery dołożona do każdego materiału."""
    os.environ['DRZEWO_MODUL'] = '1'; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'zestaw'))
    import importlib; DR = importlib.import_module('drzewo'); G = DR.GATUNKI(); zb = []
    for nazwa, baza, h, w, prm in [('dab', 'dab', 60, 52, {}), ('buk', 'klon', 66, 44, dict(kolory=['#5a8a34', '#6a9a3e', '#4e7e2e', '#76a446', '#628e38'], lisc=dict(typ='leszczyna', dl=1.7, sz_k=0.7))),
                                   ('brzoza', 'brzoza', 64, 30, {}), ('swierk', 'swierk_m', 72, 30, {}), ('sosna', 'sosna', 74, 40, {}), ('krzew', 'leszczyna', 22, 40, dict(lisc=dict(typ='leszczyna', dl=2.3, sz_k=0.95, gest=1.1, los_norm=0.35, brzeg_lisc=0.0)))]:   # podszyt: liście leszczyny r1 (sc_las z 12.11 bez zmian)
        Gt = DR.tlo(G[baza], h, w, 'p_' + nazwa, 500 + len(zb), **prm)
        L = Gt['lisc']; Gt['lisc'] = dict(L, gest=L['gest'] * (1.3 if L['typ'] == 'igla' else 2.4), dl=L['dl'] * 1.15)   # daleko: pełniejsze, spokojniejsze korony (ściana koron, nie ażur gałęzi)
        przed = set(bpy.data.objects); DR.zbuduj(nazwa, Gt); nowe = [o for o in bpy.data.objects if o not in przed]
        for m in {m for o in nowe for m in o.data.materials}: mgla(m)
        c = bpy.data.collections.new('p_' + nazwa)
        for o in nowe:
            for cc in list(o.users_collection): cc.objects.unlink(o)
            c.objects.link(o)
        zb.append(c)
    return zb


def daleki_las():
    """Pasek dalekiego lasu (rzut prostokątny, poziomo): 3 rzędy drzew na łagodnie falującej ziemi, każdy dalszy rząd mniejszy, wyżej i bardziej we mgle.
    Jednostki = jednostki ekranu przy skali dalekiego lasu 1 (gra skaluje pasek jak dawne drzewo_* w glDalekiLas)."""
    czysto(przezroczyste=True); swiat(0.6); slonce()
    px = A.px or 2.0; W, H = 1180.0, 130.0   # laka-b: kadr 96 → 130 j. (wyższe drzewa były ucięte płasko górną krawędzią, W4–W5)
    Y0, MG = (300, 900), (0.22, 0.55)   # głębia rzędów → mgła (perspektywa powietrzna liniowo z głębią kamery)
    if not A.las_stary: MG = (float(os.environ.get('LAS_MGLA_OD', 0.04)), float(os.environ.get('LAS_MGLA_DO', 0.16)))   # drzewa z generatora są gęstsze i ciemniejsze od dawnych kul: więcej mgły, żeby las przy horyzoncie był jasny jak dotąd (bramka sceny M2)
    def mg(m):   # mgła na materiale: z głębi kamery (kamera w y = −2000); działa na dowolnym materiale (wejście „Surface” wyjścia materiału)
        nt = m.node_tree; wy = nt.nodes['Material Output'].inputs['Surface']; zr = wy.links[0].from_socket if wy.links else nt.nodes['Principled BSDF'].outputs[0]
        for b in [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED']:   # łąka A (karta 5.3): las bez mgły w renderze nasycony i jaśniejszy (C* 22–32, L* 50–60)
            bc = b.inputs['Base Color']; hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = LAS_NAS[0]; hs.inputs['Value'].default_value = LAS_NAS[1]
            if bc.links: nt.links.new(bc.links[0].from_socket, hs.inputs['Color'])
            else: hs.inputs['Color'].default_value = tuple(bc.default_value)
            nt.links.new(hs.outputs['Color'], bc)
        out = powietrze(nt, zr, 2000 + Y0[0], 2000 + Y0[1], MG[1], od=MG[0], wyjscie='View Z Depth')
        nt.links.new(out, wy); return m
    def prosty(n, k):
        m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = ST.srgb(k); b.inputs['Roughness'].default_value = 0.8; return m
    kora, kora_b = mg(prosty('kora', '#5b4330')), mg(prosty('kora_b', '#d9d4c8'))
    if A.las_stary: zb = prototypy(mg(mat_lisci('l', '#3f7a35', '#6aa54a')), mg(mat_lisci('s', '#25553a', '#3a7048')), mg(mat_lisci('p', '#2f6438', '#4a8147')), kora, kora_b)
    else: zb = prototypy_z_generatora(mg)   # 12.11 (drzewa r1): daleki las z generatora drzew zamiast kul Voronoi
    mz = mg(mat_lisci('g', '#4c8a3a', '#5d9a45'))
    rzedy = [(900, 0.6, 20, 16), (600, 0.75, 10, 13), (300, 0.9, 0, 10)]   # (głębia y, skala, wysokość podstawy z, drzew na 100 j.): gęsta ściana koron, pnie zasłania następny rząd
    random.seed(11); drzewa = zb[:5]; krzew = zb[5]
    for (y, sk, z0, gest) in rzedy + [(230, 0.9, -3, 7)]:   # podszyt: rzadziej i nierówno (r1 wyglądał jak strzyżony żywopłot)
        n = int(W * 1.06 / 100 * gest)
        for k in range(n):
            x = -W * 0.53 + (k + random.uniform(0.1, 0.9)) * W * 1.06 / n
            c = krzew if y < 250 else random.choices(drzewa, weights=[3, 2, 1 if y < 400 else 2, 3, 2])[0]
            e = bpy.data.objects.new('d', None); e.instance_type = 'COLLECTION'; e.instance_collection = c; bpy.context.scene.collection.objects.link(e)
            s = sk * (random.uniform(0.55, 1.35) if c is krzew else random.uniform(0.82, 1.22) * (1.35 if random.random() < 0.25 else 1.0))   # łąka A (karta 5.3): ok. 2 wyższe drzewa na 10 koron, falista linia korony
            e.scale = (s * random.choice((-1, 1)), s, s * (random.uniform(0.7, 1.15) if c is krzew else 1))   # laka-b: w rundzie 3 ta linia była połknięta przez komentarz (las bez skali rzędów)
            e.location = (x + (random.uniform(-14, 14) if c is krzew else 0), y + random.uniform(-40, 40), z0 + 3 * noise.noise(Vector((x * 0.01, y * 0.01, 0))) - (random.uniform(0, 6) if c is krzew else 0))
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, y + 60, z0 - 1)); g = bpy.context.object; g.scale = (W * 1.2, 200, 1)
        g.rotation_euler = (math.radians(10), 0, 0); g.data.materials.append(mz)
    s = bpy.context.scene; cam = bpy.data.cameras.new('kam'); cam.type = 'ORTHO'; cam.ortho_scale = W; cam.clip_end = 1e5
    o = bpy.data.objects.new('kam', cam); s.collection.objects.link(o); s.camera = o; o.location = (0, -2000, H / 2 - 4); o.rotation_euler = (math.radians(90), 0, 0)
    s.render.resolution_x = int(W * px); s.render.resolution_y = int(H * px)
    render('sc_las', {'ax': W * px / 2, 'ay': (H - 4) * px, 'opis': 'kotwica: środek paska na wysokości ziemi najbliższego rzędu (z = 0; kadr od z = −4 do H − 4)'}, px)


def wzgorza():
    """Zalesione wzgórza daleko za lasem (rzut prostokątny): dwa pasma o różnej mgle, faktura lasu z Voronoi (korony), kafel do odbijania."""
    czysto(przezroczyste=True); swiat(0.6); slonce()
    px = A.px or 1.5; W, H = 1000.0, 120.0
    random.seed(5)
    for (y, hmax, mg, kol, kol2, ziarno) in [(1400, 104, 0.40, '#4a7c58', '#6a9a66', 1.0), (700, 64, 0.24, '#3f7a40', '#5c9450', 7.0)]:   # łąka A: mgła 0,46/0,3 → 0,40/0,24 (C* 17 → 18–26); r2: mniej mgły (wzgórza ginęły za lasem)
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=220, y_subdivisions=12, size=1, location=(0, y, 0)); g = bpy.context.object; g.scale = (W * 1.3, 300, 1)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        for v in g.data.vertices:
            x = v.co.x; t = (v.co.y + 150) / 300   # 0 z przodu … 1 z tyłu pasma
            pr = min(1.0, t / 0.6); pr = pr * pr * (3 - 2 * pr)   # zbocze od ziemi z przodu do grzbietu (bez niego pasmo widać dokładnie z boku i znika)
            h = hmax * (0.55 + 0.45 * noise.noise(Vector((x * 0.004 + ziarno + 0.37, ziarno + 0.61, 0.13)))) * pr
            h += 6 * pr * noise.noise(Vector((x * 0.02 + 0.29, ziarno * 3 + 0.41, 1.17)))
            v.co.z = max(0.0, h)   # kafel: gra odbija co drugi, więc brzegi i tak się stykają
        for p in g.data.polygons: p.use_smooth = True
        m = bpy.data.materials.new('w%d' % y); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.85
        tc = nt.nodes.new('ShaderNodeTexCoord'); vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 0.16; nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
        rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = ST.srgb(kol); rp.color_ramp.elements[1].color = ST.srgb(kol2); nt.links.new(vo.outputs['Distance'], rp.inputs['Fac'])
        nt.links.new(rp.outputs['Color'], b.inputs['Base Color'])
        bm = nt.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.8; bm.invert = True; nt.links.new(vo.outputs['Distance'], bm.inputs['Height']); nt.links.new(bm.outputs['Normal'], b.inputs['Normal'])
        em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = ST.srgb(MGLA)
        ms = nt.nodes.new('ShaderNodeMixShader'); ms.inputs[0].default_value = mg; nt.links.new(b.outputs[0], ms.inputs[1]); nt.links.new(em.outputs[0], ms.inputs[2])
        nt.links.new(ms.outputs[0], nt.nodes['Material Output'].inputs['Surface']); g.data.materials.append(m)
    s = bpy.context.scene; cam = bpy.data.cameras.new('kam'); cam.type = 'ORTHO'; cam.ortho_scale = W; cam.clip_end = 1e5
    o = bpy.data.objects.new('kam', cam); s.collection.objects.link(o); s.camera = o; o.location = (0, -2000, H / 2); o.rotation_euler = (math.radians(90), 0, 0)
    s.render.resolution_x = int(W * px); s.render.resolution_y = int(H * px)
    render('sc_wzgorza', {'ax': W * px / 2, 'ay': H * px, 'opis': 'kotwica: środek dolnej krawędzi'}, px)


# ---------- brzeg ścieżki (łąka A, 20.11, karta łąki 5.5): małe sprite'y kępek wzdłuż ścieżki ----------
def mat_prosty(n, k, szorst=0.8, k2=None):
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = szorst
    if k2 is None: b.inputs['Base Color'].default_value = ST.srgb(k); return m
    oi = nt.nodes.new('ShaderNodeObjectInfo'); rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = ST.srgb(k); rp.color_ramp.elements[1].color = ST.srgb(k2)
    nt.links.new(oi.outputs['Random'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], b.inputs['Base Color']); return m


def kepka_trawy(n, szer, h, ziarno, mt):
    """n źdźbeł (wąskie trójkątne stożki, lekko pochylone) w elipsie szer × szer/2."""
    random.seed(ziarno)
    for k in range(n):
        hh = h * random.uniform(0.55, 1.1); x = random.gauss(0, szer / 4); y = random.gauss(0, szer / 8)
        bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=random.uniform(0.18, 0.3), radius2=0.0, depth=hh, location=(x, y, hh / 2))
        o = bpy.context.object; o.data.materials.append(mt); o.scale = (1, 0.35, 1)
        o.rotation_euler = (random.uniform(-0.3, 0.3), random.uniform(-0.45, 0.45) + x * 0.06, random.uniform(0, math.pi))
        o.location = (x + math.sin(o.rotation_euler[1]) * hh / 2, y, hh / 2 * math.cos(o.rotation_euler[1]))


def kwiatek(x, y, h, r, m_pl, m_sr, m_lod, n_pl=10, platki=True):
    bpy.ops.mesh.primitive_cylinder_add(vertices=5, radius=0.07, depth=h, location=(x, y, h / 2)); bpy.context.object.data.materials.append(m_lod)
    if platki:   # głowa kwiatu na pustym obiekcie pochylonym ok. 55° do kamery (kamera z −Y, uniesienie 12°): płatki widać jako koło, nie kreskę
        e = bpy.data.objects.new('glowa', None); bpy.context.scene.collection.objects.link(e); e.location = (x, y, h); e.rotation_euler = (0.95, 0, random.uniform(-0.3, 0.3))
        for k in range(n_pl):   # płatki stokrotki: wąskie elipsy w kole
            a = 2 * math.pi * k / n_pl
            bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=4, radius=1, location=(math.cos(a) * r * 0.55, math.sin(a) * r * 0.55, 0))
            o = bpy.context.object; o.scale = (r * 0.5, r * 0.16, 0.05); o.rotation_euler = (0, 0, a); o.data.materials.append(m_pl); o.parent = e
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=r * 0.26, location=(0, 0, 0.04)); o = bpy.context.object; o.scale = (1, 1, 0.6); o.data.materials.append(m_sr); o.parent = e
    else:   # fioletowe dzwonki: kilka kulek na szczycie łodyżki
        for k in range(4):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=r * random.uniform(0.3, 0.45), location=(x + random.uniform(-r, r) * 0.5, y + random.uniform(-0.2, 0.2), h - k * r * 0.5))
            bpy.context.object.data.materials.append(m_pl)


def brzeg():
    from types import SimpleNamespace
    S = SimpleNamespace(cel=0, out=A.out, tlo=False, szybko=A.szybko, samples=A.samples)
    for nazwa, W_, H_, typ in [('runo_stokrotki', 14, 8, 'st'), ('runo_kwiatki_fiolet', 12, 10, 'fi'), ('runo_kamien', 10, 6, 'ka')]:
        ST.scena(S); bpy.context.scene.cycles.samples = 24 if not A.szybko else 12; ST.swiatla(); ST.cien_pod(W_ * 1.6, W_ * 1.6)
        tr = mat_prosty('trawa', PALETA_MCHU[0], 0.7, PALETA_MCHU[2]); lod = mat_prosty('lod', '#4f7a1c'); random.seed(len(nazwa))
        if typ == 'st':
            kepka_trawy(36, W_ * 0.8, 3.6, 3, tr)
            pl, sr = mat_prosty('pl', '#f6f4ec', 0.6), mat_prosty('sr', '#f2c21c', 0.6)
            for k in range(7): kwiatek(random.uniform(-W_ * 0.36, W_ * 0.36), random.uniform(-1.2, 1.2), random.uniform(1.8, 3.4), random.uniform(1.2, 1.8) / 2, pl, sr, lod)
        elif typ == 'fi':
            kepka_trawy(30, W_ * 0.75, 5.0, 5, tr)
            pl = mat_prosty('fi', '#8f6fd0', 0.6, '#a184dc')
            for k in range(6): kwiatek(random.uniform(-W_ * 0.33, W_ * 0.33), random.uniform(-1, 1), random.uniform(4.5, 7.5), 1.2, pl, None, lod, platki=False)
        else:
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1, location=(0, 0, 1.2)); o = bpy.context.object; o.scale = (W_ * 0.42, W_ * 0.3, 2.6)
            tx = bpy.data.textures.new('kam', 'VORONOI'); tx.noise_scale = 0.6; d = o.modifiers.new('k', 'DISPLACE'); d.texture = tx; d.strength = 0.35
            for f in o.data.polygons: f.use_smooth = True
            m = bpy.data.materials.new('kamien'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.85
            gm = nt.nodes.new('ShaderNodeNewGeometry'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(gm.outputs['Normal'], sp.inputs['Vector'])
            sz = nt.nodes.new('ShaderNodeTexNoise'); sz.inputs['Scale'].default_value = 1.5; nt.links.new(gm.outputs['Position'], sz.inputs['Vector'])
            ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = 0.5; nt.links.new(sz.outputs['Fac'], ad.inputs[0]); nt.links.new(sp.outputs['Z'], ad.inputs[2])
            mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.85; mr.inputs['From Max'].default_value = 1.0; nt.links.new(ad.outputs[0], mr.inputs['Value'])   # mech na wierzchu
            kk = nt.nodes.new('ShaderNodeValToRGB'); kk.color_ramp.elements[0].color = ST.srgb('#6f6b63'); kk.color_ramp.elements[1].color = ST.srgb('#9a958a'); nt.links.new(sz.outputs['Fac'], kk.inputs['Fac'])
            nt.links.new(mieszaj(nt, mr.outputs['Result'], kk.outputs['Color'], ST.srgb(PALETA_MCHU[1])), b.inputs['Base Color'])
            o.data.materials.append(m); kepka_trawy(12, W_ * 1.1, 2.4, 9, tr)
        px = 8.0 if typ == 'st' else 4.0   # 1.12 (krytyk gry r8 luka 3): stokrotki w 2x (126 px zamiast 63), na 1366 rysowane ok. 28-38 px były miękkie
        ST.kamera_bok((0, 0, H_ * 0.42), W_, H_, px, S, uniesienie=12.0)
        ST.render(S, nazwa, (0, 0, 0), px)


ZADANIA = {'niebo': niebo, 'ziemia_pion': lambda: ziemia('pion'), 'ziemia_poziom': lambda: ziemia('poziom'), 'sciezka': sciezka, 'las': daleki_las, 'wzgorza': wzgorza, 'brzeg': brzeg}
for n, f in ZADANIA.items():
    if not A.only or any(n.startswith(x) for x in A.only.split(',')):
        f()
