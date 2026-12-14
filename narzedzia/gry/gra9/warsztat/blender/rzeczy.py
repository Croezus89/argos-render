# Gra 9: 8 naprawianych rzeczy z Blendera (Cycles na procesorze).
# Kształty i położenia części biorą się z KSZTALT w index.html (przestrzeń 256 × 256, „NU”),
# żeby ruch po naprawie (ZYWE: wahadło dzwonka, para z czajnika, światło latarki, kartka maszyny)
# dalej trafiał w te same miejsca. 1 px NU = 0,01 BU; kamera ortograficzna, lekko z góry (TILT),
# żeby obręcze i blaty miały elipsy jak w rysunku kodem.
# Uruchomienie: blender -b -P rzeczy.py -- [--only bell,lock] [--szybko] [--probki 128] [--out <katalog>] [--hdri <plik .hdr>] [--watki N]
#   [--warstwy czysta,dirt,rust,dull | wszystkie] [--wariant '{"rz": "bell", "w": "wszystkie"}']
# Wynik: <out>/<id>.png (czysta) i <out>/<id>_<warstwa>.png, 512 × 512 RGBA; eksport do gry: blender/eksport.py.
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix

U = 0.01
TILT = math.radians(9)
TAU = math.tau


HDRI_URL = 'https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/1k/carpentry_shop_01_1k.hdr'   # Poly Haven, Greg Zaal, CC0


def pobierz_hdri():
    # na Actions nie ma pliku z sesji: pobranie z Poly Haven; bez sieci render idzie bez HDRI (tylko 3 światła)
    import tempfile, urllib.request
    cel = os.path.join(tempfile.gettempdir(), 'carpentry_shop_01_1k.hdr')
    if os.path.exists(cel) and os.path.getsize(cel) > 100000: return cel
    try:
        urllib.request.urlretrieve(HDRI_URL, cel)
        print('HDRI pobrane', os.path.getsize(cel)); return cel
    except Exception as e:
        print('HDRI: brak (' + type(e).__name__ + '), render bez HDRI'); return None


def _warstwy(s):
    # „czysta,dirt,rust,dull”; „wszystkie” = czysta + warstwy tej rzeczy; None w liście = render czysty
    s = [x.strip() for x in str(s).split(',') if x.strip()]
    if s == ['wszystkie']: return [None, 'dirt', 'rust', 'dull']
    zle = [x for x in s if x not in ('czysta', 'dirt', 'rust', 'dull')]
    if zle: sys.exit('BŁĄD --warstwy: ' + ','.join(zle))
    return [None if x == 'czysta' else x for x in s]


# krytyk r2 (10.12), luka 6: Standard z ekspozycją −0,1 przepalał mosiądz i miedź do bieli (dzwonek 10,9% prawie białych);
# vt = view transform, look, ek = ekspozycja, hdri_s = siła HDRI, mr = najmniejsza chropowatość czystego mosiądzu i miedzi
# domyślne = wariant E renderu 3 (10.12): najlepszy pomiar na 8 rzeczach (białe 0,8–8,6%, brud/rdza pokrywa 59–94%, matowa ciemniejsza);
# do r2 było: AgX, ek −0,5, hdri 0,7, mr 0, dm 0,72, dn 0,82, lg/lk 1, pod 0, wmin 0,65, dr 0,5, kz 0, bs/bj 1
OPRAWA = {'vt': 'Standard', 'look': 'None', 'ek': -0.6, 'hdri_s': 0.6, 'mr': 0.3, 'dm': 0.65, 'dn': 0.65,   # dm/dn: barwa matowej wersji (metal / reszta)
          'lg': 0.45, 'lk': 0.7,   # mnożnik mocy lampy głównej i kontry (luka 6: mniej przepaleń bez gaszenia całej sceny)
          'pod': 1.0, 'wmin': 0.8,   # pod: ile gasić połysk materiału POD brudem i rdzą (0–1, luka 1); wmin: najcieńsza warstwa
          'dr': 0.4, 'kz': 1,
          'bs': 0.5, 'bj': 0.65,   # r4 H: bj 0,65
          'kj': 0.40, 'kp': 0.12,   # r4 (decyzja 1): kj > 0 = jasny szary kurz (albedo kj) zamiast błota na ciemnych materiałach (jasność bazy < kp) rzeczy z KURZ_RZ
          'ms': 0.7, 'mn': 1,      # r4 (decyzja 2): matowa: nasycenie nalotu (ms < 1 = wyblakła) i mn 1 = nalot metalu neutralnie szary zamiast brązowego
          'cr': 0.06,
          'bm': 0.85, 'bsm': 0.2,   # r5 M   # r5: brud na mosiądzu i miedzi (MOSIADZ_RZ): mnożnik jasności i nasycenie (pokrycie ≥ 85%)
          'rj': 0.8, 'rsm': 1.3,   # r5 M   # r5: rdza na RDZA_RZ: mnożnik jasności i nasycenie (rdza ≈ barwa miedzi, pokrycie ≥ 70%)
          'km': 1,   # r5 M                 # r5: 1 = na KURZ_RZ jasny kurz także na metalu (stal, chrom), żeby brud nie znosił się z kurzem (|dL|)
          'bb': 0.15, 'bwm': 0.85,   # r6 W   # r6: rozkład brudu na mosiądzu (MOSIADZ_RZ, metal): bb dodane do bazy maski (więcej pełnych plam), bwm > 0 = dolna gęstość cienkiej warstwy zamiast wmin
          'bcm': 0.75,   # r6 W   # r6: brud na mosiądzu: jasność w zakamarkach (To Min cienia AO); wyżej = brud nie zlewa się z ciemnym odbiciem dołu miedzi
          'rbl': 0.1,   # r6 W   # r6: rdza kłódki: dodatek do bazy maski rdzy (tylko lock)
          'kpr': 0.2,   # r6 W   # r6: > 0 = próg jasności bazy kurzu (kp) tylko dla robota (czerwony 0,17 i niebieski 0,16 < kpr: jasny kurz zamiast błota)
          'fsk': 1.0, 'fsr': 0.16,   # r6: stal korpusu latarki (radełko): mnożnik barwy i chropowatość (białe przepalenia ≤ 4%)
          'pb': 1,   # r6 W      # r6: 1 = budzik (clock) też w POLYSK_RZ (ciemniejsze odbicia)
          'hc': 0.7, 'hk': 1.0, 'lc': 0.3, 'hf': 0.0,   # hf (r3c-16): podłoga jasności odbić POLYSK_RZ, ciemne odbicia chromu nie zlewają się z brudem
          'btx': 1.0, 'bro': 0.96, 'bwy': 0.9,   # r3b (gra9 14.12): brud: kontrast tekstury błota (0 = płaska barwa średnia), chropowatość, wypukłość
          'rtx': 1.0, 'rtn': 0.45, 'rro': 0.93, 'rwy': 1.0,
          'bme': 0.5, 'bmg': 1.3, 'bmr': 0.4, 'rme': 0.3, 'rmg': 1.6, 'rmr': 0.45,
          'bba': 0.0, 'rba': 0.0, 'bbk': 4.0, 'rbk': 3.0,
          'dk': 0.0, 'dkf': 0.5, 'kzn': 0,   # kzn 1 (14.12): kurz matowej w zakamarkach neutralnie szary (latarka: nasycenie matowej ≤ 90% czystej)
          'pzk': 0.0, 'dkr': 0.0, 'dnl': 0.75, 'dnh': 1.15, 'dbz': 0.0}   # r3c-14 (14.12): dbz: dopłata do bazy maski brudu tej rzeczy (latarka: brud kładł się na 62% czarnego chromu)
            # r3c-11 (14.12): pzk: stal pod brudem/rdzą ciemnieje do barwy matowej (0,36·dm) o gęstość·pod·pzk (robot: chropowata jasna stal pod plamami świeciła jak biały filc, kor 0,55); dkr: cętki szarzenia lakieru (udział dkf ± dkr z szumu); dnl/dnh: zakres plam nalotu metalu w dull   # r3c-8 (14.12): na niemetalach udział barwy bazy × odcień warstwy (bba brud, rba rdza; 0 = jak dotąd), bbk/rbk: wzmocnienie odcienia, żeby zostały różnice jasności części (korelacja z dull)   # r3c (gra9 14.12): cienka warstwa brudu/rdzy na metalu: udział odbicia jak matowy metal (bme/rme), jasność (bmg/rmg), chropowatość (bmr/rmr); próba PIL na render r3b: bme 0,5 kor 0,94, rme 0,3 kor 0,72   # r3b: rdza: kontrast tekstury, dolny ton dwutonu (wyżej = mniej plam), chropowatość, wypukłość   # r5 M   # r5: tylko POLYSK_RZ: HDRI w promieniach odbitych × hc, przycięte do hk (0 = bez), lampy w odbiciach × lc              # r4 (decyzja 5): najmniejsza chropowatość chromu (mniej białych przepaleń czajnika i latarki)   # brud: nasycenie i jasność (r2: ciepły brud = barwa mosiądzu, 27% sylwetki bez zmiany)   # matowa: chropowatość metalu; kz 1 = kurz tylko w zakamarkach (AO), ciemny, bez kremowego nalotu

# 14.12 render 4: strojenie tylko dla jednej rzeczy (reszta zostaje na OPRAWA, bez ponownego renderu)
# czajnik: wariant 2 (rdza kor 0,66 zakres 49%, brud kor 0,82 zakres 38%; bazowe OPRAWA: rdza kor 0,56 BŁĄD)
# dzwonek: render 6 wariant 4 (brud kor 0,84 zakres 41%, sylwetka 0,00%; bazowe OPRAWA: zakres 24% BŁĄD; render 5: bcm i btx bez wpływu)
OPRAWA_RZ = {'kettle': {'mr': 0.4, 'bme': 1.0, 'bmg': 1.7, 'rme': 1.0, 'rmr': 0.4, 'rmg': 2.2},
             'bell': {'bme': 0.95, 'bmg': 1.6, 'bmr': 0.3},
             # r3c (14.12), zwycięzcy bramki warstwy-r3.py: robot render 11 v0, maszyna render 12 v2, zamek render 13 v5, radio i zegar render 9
             'robot': {'kj': 0, 'bba': 0.9, 'rba': 0.9, 'bme': 1.0, 'bmg': 0.9, 'rme': 1.0, 'rmg': 1.1, 'rmr': 0.4, 'pzk': 1.0},
             'typewriter': {'kj': 0, 'bba': 0.9, 'dk': 0.25, 'dkf': 0.55, 'dkr': 0.45, 'dn': 0.9},
             'lock': {'bme': 1.0, 'bmg': 1.7, 'rme': 1.0, 'rmr': 0.4, 'rmg': 2.6, 'mr': 0.6, 'rbl': 0.2, 'dm': 0.9},
             'radio': {'bba': 0.9, 'rba': 0.9},
             'clock': {'bba': 0.9, 'rba': 0.9},
             # latarka render 18 v3: hf (podłoga odbić chromu) podnosi pokrycie brudu 71% → 98%, dm 0.45 matowienie 90%; render 22 v1: dm 0.6 i kzn 1 (szary kurz) = nasycenie matowej 0,107 wobec progu 0,111 (90% czystej); ms 0,3–0,7 i szary nalot (render 20–21) nie ruszały nasycenia, bo dawała je ciemność i ciepłe światło
             'flashlight': {'bba': 0.9, 'rba': 0.9, 'bme': 0.3, 'bmg': 1.7, 'rme': 1.0, 'rmr': 0.4, 'rmg': 2.2, 'fsk': 0.6, 'fsr': 0.12,
                            'pzk': 1.0, 'kj': 0, 'dnl': 0.5, 'dnh': 1.3, 'hc': 2.0, 'hk': 0.4, 'hf': 0.4, 'dm': 0.6, 'kzn': 1}}


def argumenty():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    o = {'only': None, 'szybko': False, 'probki': 128, 'out': '/tmp/g9-rzeczy', 'hdri': None, 'watki': 0, 'warstwy': None, 'jawne': set()}
    o.update(OPRAWA)
    i = 0
    while i < len(a):
        k = a[i]
        if k == '--only': o['only'] = a[i + 1].split(','); i += 1
        elif k == '--szybko': o['szybko'] = True
        elif k == '--probki': o['probki'] = int(a[i + 1]); i += 1
        elif k == '--out': o['out'] = a[i + 1]; i += 1
        elif k == '--hdri': o['hdri'] = a[i + 1]; i += 1
        elif k == '--watki': o['watki'] = int(a[i + 1]); i += 1
        elif k == '--warstwy': o['warstwy'] = _warstwy(a[i + 1]); i += 1
        elif k == '--wariant':   # render.yml (repo renderów): wariant JSON, np. {"rz": "bell", "w": "czysta,dirt"} = jedna rzecz na maszynę
            import json
            w = json.loads(a[i + 1] or '{}'); i += 1
            if w.get('rz'): o['only'] = str(w['rz']).split(',')
            if w.get('w'): o['warstwy'] = _warstwy(w['w'])
            for k in OPRAWA:   # strojenie (krytyk r2, luki 1 i 6): klucze OPRAWA
                if k in w: o[k] = w[k]; o['jawne'].add(k)
        i += 1
    return o


# --- współrzędne: gx, gy z rysunku (y w dół) → świat (x w prawo, z w górę, y w głąb) ---
def wx(gx): return (gx - 128) * U


def wz(gy, y=0.0):
    # punkt w głębi y widać przesunięty o y·sin(TILT); poprawka trzyma go na tej samej wysokości obrazu co w rysunku
    return ((128 - gy) * U - y * math.sin(TILT)) / math.cos(TILT)


def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def daj(ob, mat):
    ob.data.materials.clear(); ob.data.materials.append(mat)
    return ob


def gladko(ob, kat=40):
    if ob.type != 'MESH': return ob
    for p in ob.data.polygons: p.use_smooth = True
    try:
        m = ob.modifiers.new('gladko', 'NODES')
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        bpy.ops.object.shade_auto_smooth(angle=math.radians(kat))
        ob.modifiers.remove(m)
    except Exception:
        pass
    return ob


# --- kształty 2D w pikselach rysunku ---
def bez3(p0, p1, p2, p3, n=24, start=True):
    out = []
    for i in range(0 if start else 1, n + 1):
        t = i / n; u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out


def bez2(p0, p1, p2, n=16, start=True):
    out = []
    for i in range(0 if start else 1, n + 1):
        t = i / n; u = 1 - t
        out.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0], u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
    return out


def rrect(x, y, w, h, r, n=8):
    r = min(r, w / 2, h / 2); pts = []
    for cx, cy, a0 in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def elipsa(cx, cy, rx, ry, n=64):
    return [(cx + rx * math.cos(TAU * i / n), cy + ry * math.sin(TAU * i / n)) for i in range(n)]


def plyta(nazwa, petle, gl, y, mat, faza=0.02, ruch=None):
    """Kształt 2D z rysunku wyciągnięty w głąb na gl BU (środek w głębi y), z zaokrągloną krawędzią faza."""
    cu = bpy.data.curves.new(nazwa, 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'
    faza = min(faza, gl / 2 - 0.002)
    cu.extrude = max(gl / 2 - faza, 0.0005); cu.bevel_depth = faza; cu.bevel_resolution = 5; cu.offset = -faza
    for p in petle:
        sp = cu.splines.new('POLY'); sp.points.add(len(p) - 1)
        for i, (gx, gy) in enumerate(p):
            if ruch: gx, gy = ruch(gx, gy)
            sp.points[i].co = (wx(gx), (128 - gy) * U, 0, 1)
        sp.use_cyclic_u = True; sp.use_smooth = True
    ob = link(bpy.data.objects.new(nazwa, cu))
    ob.rotation_euler = (math.pi / 2, 0, 0)
    ob.location = (0, y, wz(128, y))
    return daj(ob, mat)


def rurka(nazwa, pkt, r, mat, y=0.0, promienie=None, kon=True):
    """Rurka (rączka, pałąk, antena) wzdłuż punktów (gx, gy) w głębi y; promienie: grubość w punktach (mnożnik)."""
    cu = bpy.data.curves.new(nazwa, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 8
    cu.use_fill_caps = kon
    sp = cu.splines.new('POLY'); sp.points.add(len(pkt) - 1)
    for i, p in enumerate(pkt):
        gx, gy = p[0], p[1]; yy = p[2] if len(p) > 2 else y
        sp.points[i].co = (wx(gx), yy, wz(gy, yy), 1)
        if promienie: sp.points[i].radius = promienie[i]
    sp.use_smooth = True
    return daj(link(bpy.data.objects.new(nazwa, cu)), mat)


def toczony(nazwa, profil, mat, os='Z', seg=96, kat=40):
    """Bryła obrotowa z profilu [(r w px, wzdłuż osi w px)], oś przez (0,0,0) obiektu.
    os 'Z': wzdłuż = gy rysunku (w dół); os 'X': wzdłuż w prawo; os 'Y': wzdłuż w głąb (px)."""
    bm = bmesh.new(); pier = []
    for r, a in profil:
        ring = []
        for k in range(seg):
            t = TAU * k / seg; c, s = math.cos(t) * r * U, math.sin(t) * r * U
            if os == 'Z': v = (c, s, -a * U)
            elif os == 'X': v = (a * U, s, c)
            else: v = (c, a * U, s)
            ring.append(bm.verts.new(v))
        pier.append(ring)
    for j in range(len(pier) - 1):
        A, B = pier[j], pier[j + 1]
        for k in range(seg):
            q = [A[k], A[(k + 1) % seg], B[(k + 1) % seg], B[k]]
            try: bm.faces.new(q)
            except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(nazwa); bm.to_mesh(me); bm.free()
    ob = link(bpy.data.objects.new(nazwa, me))
    daj(ob, mat); gladko(ob, kat)
    return ob


def postaw(ob, gx, gy, y=0.0, kat=0.0, os='Y'):
    """Środek obiektu w punkcie rysunku (gx, gy) w głębi y; kat = obrót jak c.rotate() w rysunku."""
    ob.location = (wx(gx), y, wz(gy, y))
    if kat:
        if os == 'Y': ob.rotation_euler = (0, kat, 0)
    return ob


def walec(nazwa, gx, gy, r, gl, y, mat, faza=0.01, seg=64):
    """Walec zwrócony do kamery (pokrętło, nit, głośnik): promień r px, grubość gl BU, środek w głębi y."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=seg, radius=r * U, depth=gl, location=(wx(gx), y, wz(gy, y)), rotation=(math.pi / 2, 0, 0))
    ob = bpy.context.active_object; ob.name = nazwa
    if faza > 0:
        b = ob.modifiers.new('faza', 'BEVEL'); b.width = min(faza, gl / 2 - 0.001, r * U * 0.5); b.segments = 4
    daj(ob, mat); gladko(ob, 35)
    return ob


def kula(nazwa, gx, gy, r, y, mat, sy=1.0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=r * U, location=(wx(gx), y, wz(gy, y)))
    ob = bpy.context.active_object; ob.name = nazwa; ob.scale = (1, sy, 1)
    for p in ob.data.polygons: p.use_smooth = True
    return daj(ob, mat)


def klocek(nazwa, gx0, gy0, gx1, gy1, y0, y1, mat, faza=0.01, kat=0.0, piwot=None):
    """Prostopadłościan od (gx0, gy0) do (gx1, gy1) w rysunku i od y0 do y1 w głąb."""
    cx, cy = (gx0 + gx1) / 2, (gy0 + gy1) / 2; yc = (y0 + y1) / 2
    bpy.ops.mesh.primitive_cube_add(size=1, location=(wx(cx), yc, wz(cy, yc)))
    ob = bpy.context.active_object; ob.name = nazwa
    ob.scale = (abs(gx1 - gx0) * U, abs(y1 - y0), abs(gy1 - gy0) * U)
    bpy.ops.object.transform_apply(scale=True)
    if faza > 0:
        b = ob.modifiers.new('faza', 'BEVEL'); b.width = faza; b.segments = 3
    if kat:
        px, py = piwot if piwot else (cx, cy)
        P = Vector((wx(px), yc, wz(py, yc)))
        M = Matrix.Translation(P) @ Matrix.Rotation(kat, 4, 'Y') @ Matrix.Translation(-P)
        ob.matrix_world = M @ ob.matrix_world
    return daj(ob, mat)


# --- materiały ---
def _bsdf(nazwa):
    m = bpy.data.materials.new(nazwa)
    try: m.use_nodes = True
    except Exception: pass
    return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes['Principled BSDF']


def _wej(b, *nazwy):
    for n in nazwy:
        if n in b.inputs: return b.inputs[n]
    return None


def mat(nazwa, kolor, rough=0.4, metal=0.0, coat=0.0, coat_rough=0.05, emis=None, es=0.0, szum=0.0, skala=6.0, wypuklosc=0.0):
    m, N, L, b = _bsdf(nazwa)
    b.inputs['Base Color'].default_value = (*kolor, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    w = _wej(b, 'Coat Weight', 'Coat')
    if w is not None: w.default_value = coat
    w = _wej(b, 'Coat Roughness')
    if w is not None: w.default_value = coat_rough
    if emis:
        _wej(b, 'Emission Color', 'Emission').default_value = (*emis, 1)
        _wej(b, 'Emission Strength').default_value = es
    if szum > 0 or wypuklosc > 0:
        tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = skala; nz.inputs['Detail'].default_value = 8.0
        L.new(tc.outputs['Object'], nz.inputs['Vector'])
        if szum > 0:
            mr = N.new('ShaderNodeMapRange')
            mr.inputs['To Min'].default_value = max(0.02, rough - szum); mr.inputs['To Max'].default_value = rough + szum
            L.new(nz.outputs['Fac'], mr.inputs['Value']); L.new(mr.outputs['Result'], b.inputs['Roughness'])
        if wypuklosc > 0:
            bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = wypuklosc; bp.inputs['Distance'].default_value = 0.002
            L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def mat_drewno(nazwa, jasny=(0.22, 0.09, 0.035), ciemny=(0.07, 0.03, 0.012)):
    m, N, L, b = _bsdf(nazwa)
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.0, 1.0, 0.12)
    # słoje wzdłuż trzonka (pasy zmienne w poprzek osi Z), nie słoje z przekroju
    wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'
    wv.inputs['Scale'].default_value = 7.0; wv.inputs['Distortion'].default_value = 9.0; wv.inputs['Detail'].default_value = 4.0
    cr = N.new('ShaderNodeValToRGB')
    cr.color_ramp.elements[0].color = (*ciemny, 1); cr.color_ramp.elements[1].color = (*jasny, 1)
    L.new(tc.outputs['Object'], mp.inputs['Vector']); L.new(mp.outputs['Vector'], wv.inputs['Vector'])
    L.new(wv.outputs['Fac'], cr.inputs['Fac']); L.new(cr.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.42
    w = _wej(b, 'Coat Weight', 'Coat')
    if w is not None: w.default_value = 0.6
    return m


def materialy():
    M = {}
    rm = lambda x: max(x, OPRAWA['mr'])   # wariant „mr”: chropowatość czystego mosiądzu, miedzi i złota (luka 6)
    M['mosiadz'] = mat('mosiadz', (0.86, 0.60, 0.24), rough=rm(0.22), metal=1.0, szum=0.08, skala=8, wypuklosc=0.04)
    M['mosiadz_c'] = mat('mosiadz_c', (0.42, 0.28, 0.08), rough=0.4, metal=1.0, szum=0.08)
    M['stal'] = mat('stal', (0.80, 0.82, 0.86), rough=0.16, metal=1.0, szum=0.05, skala=10)
    M['stal_c'] = mat('stal_c', (0.30, 0.32, 0.35), rough=0.3, metal=1.0)
    M['chrom'] = mat('chrom', (0.92, 0.93, 0.95), rough=max(0.06, OPRAWA['cr']), metal=1.0)
    M['miedz'] = mat('miedz', (0.93, 0.48, 0.30), rough=rm(0.2), metal=1.0, szum=0.08, skala=7, wypuklosc=0.03)
    M['czerwony'] = mat('czerwony', (0.62, 0.05, 0.035), rough=0.32, coat=1.0, coat_rough=0.04)
    M['czerwony_g'] = mat('czerwony_g', (0.45, 0.03, 0.02), rough=0.6)
    M['krem'] = mat('krem', (0.85, 0.72, 0.50), rough=0.35, coat=0.5)
    M['czerwony_r'] = mat('czerwony_r', (0.45, 0.03, 0.02), rough=0.3, coat=1.0, coat_rough=0.04)
    M['mosiadz_g'] = mat('mosiadz_g', (0.84, 0.60, 0.26), rough=rm(0.18), metal=1.0, szum=0.03, skala=4, wypuklosc=0.015)
    M['bakelit'] = mat('bakelit', (0.025, 0.02, 0.018), rough=0.25, coat=0.8)
    M['brazowy'] = mat('brazowy', (0.09, 0.045, 0.02), rough=0.3, coat=0.6)
    M['skora'] = mat('skora', (0.20, 0.08, 0.03), rough=0.55, szum=0.1, skala=30, wypuklosc=0.08)
    M['niebieski'] = mat('niebieski', (0.06, 0.15, 0.48), rough=0.3, coat=1.0)
    M['ciemny'] = mat('ciemny', (0.015, 0.016, 0.018), rough=0.5)
    M['guma'] = mat('guma', (0.03, 0.03, 0.032), rough=0.7)
    M['emalia'] = mat('emalia', (0.035, 0.04, 0.048), rough=0.28, coat=1.0, coat_rough=0.06)
    M['tarcza'] = mat('tarcza', (0.92, 0.88, 0.78), rough=0.4)
    M['zolty_sw'] = mat('zolty_sw', (1.0, 0.78, 0.2), rough=0.2, emis=(1.0, 0.75, 0.2), es=1.2)
    M['szybka'] = mat('szybka', (0.95, 0.83, 0.5), rough=0.12, emis=(1.0, 0.8, 0.45), es=0.35)
    M['szklo_l'] = mat('szklo_l', (0.96, 0.94, 0.80), rough=0.04, coat=1.0, emis=(1.0, 0.95, 0.75), es=0.25)
    M['kulka'] = mat('kulka', (1.0, 0.72, 0.08), rough=0.18, coat=1.0)
    M['drewno'] = mat_drewno('drewno')
    M['zloto'] = mat('zloto', (0.95, 0.72, 0.30), rough=rm(0.2), metal=1.0)
    M['tkanina'] = mat('tkanina', (0.10, 0.07, 0.05), rough=0.9, szum=0.05, skala=140, wypuklosc=0.25)
    for k, kol in (('l_zolty', (1.0, 0.8, 0.2)), ('l_zielony', (0.4, 0.9, 0.35)), ('l_niebieski', (0.25, 0.6, 1.0))):
        M[k] = mat(k, kol, rough=0.15, emis=kol, es=1.5)
    return M


# --- warstwy do szorowania (krytyk oprawy r1, luka 1: brud z kodu był płaski, bez światła) ---
# Ten sam model, kamera, HDRI i lampy; każdy materiał dostaje na wierzch warstwę z prawdziwej tekstury CC0
# (Poly Haven: brown_mud_02, rust_coarse_01), gęstszą w zakamarkach (AO) i plamami (szum). Wynik <id>_<warstwa>.png
# to „brudna wersja rzeczy”; gra kładzie ją na czysty render i zdziera maską szorowania (WARSTWY w index.html).
WARSTWY_RZ = {'bell': ['dirt', 'dull']}   # 14.12 r3: dzwonek bez rdzy (ITEMS: dirt, dull; etap 0 §11: brud i połysk), reszta: dirt, rust, dull
TEX_URL = 'https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/{n}/{n}_{m}_1k.jpg'


def warstwy_rzeczy(rid): return WARSTWY_RZ.get(rid, ['dirt', 'rust', 'dull'])


def tekstura_plik(n, m):
    """diff / nor_gl z Poly Haven: najpierw katalog z render.yml (DRZEWO_TEKSTURY), potem tekstury/ gry (tylko diff), potem pobranie."""
    import tempfile, urllib.request
    kand = []
    if os.environ.get('DRZEWO_TEKSTURY'): kand.append(os.path.join(os.environ['DRZEWO_TEKSTURY'], f'{n}_{m}_1k.jpg'))
    if m == 'diff': kand.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tekstury', n + '.jpg'))
    cel = os.path.join(tempfile.gettempdir(), f'{n}_{m}_1k.jpg'); kand.append(cel)
    for k in kand:
        if os.path.exists(k) and os.path.getsize(k) > 10000: return k
    try:
        urllib.request.urlretrieve(TEX_URL.format(n=n, m=m), cel); return cel
    except Exception as e:
        print('TEKSTURA: brak', n, m, type(e).__name__); return None


def _obraz(N, n, m, skala, nie_kolor=False):
    p = tekstura_plik(n, m)
    if not p: return None
    t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p, check_existing=True)
    if nie_kolor: t.image.colorspace_settings.name = 'Non-Color'
    t.projection = 'BOX'; t.projection_blend = 0.35
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (skala, skala, skala)
    N.id_data.links.new(tc.outputs['Object'], mp.inputs['Vector']); N.id_data.links.new(mp.outputs['Vector'], t.inputs['Vector'])
    return t


def _wypuklosc(N, L, t, b, sila):
    # wypukłość z jasności zdjęcia (Bump), nie z mapy normalnych: toczone bryły nie mają UV, a mapa normalnych w przestrzeni
    # stycznej dawała szew i lustrzane smugi (podgląd 9.12)
    if not t: return
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = sila; bp.inputs['Distance'].default_value = 0.01
    L.new(t.outputs['Color'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])


def _mix_rgb(N, L, a, b, tryb='MULTIPLY', fac=1.0):
    x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = tryb; x.inputs[0].default_value = fac
    for wej, z in ((x.inputs[6], a), (x.inputs[7], b)):
        if isinstance(z, tuple): wej.default_value = (*z, 1) if len(z) == 3 else z
        else: L.new(z, wej)
    return x.outputs[2]


def _maska(N, L, baza, ao_waga, szum_waga, skala_szumu, lo, hi, od=0.0, do=1.0):
    """Gęstość warstwy: baza + ao_waga·(1 − AO) + szum_waga·(szum − 0,5); przedział [od, do] przechodzi w [lo, hi] (węższy = ostrzejsze plamy)."""
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.18; ao.samples = 16
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = skala_szumu; nz.inputs['Detail'].default_value = 6.0
    nz.inputs['Roughness'].default_value = 0.62
    tc = N.new('ShaderNodeTexCoord'); L.new(tc.outputs['Object'], nz.inputs['Vector'])
    m1 = N.new('ShaderNodeMath'); m1.operation = 'MULTIPLY_ADD'   # (1 − AO)·w + baza
    inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; L.new(ao.outputs['AO'], inv.inputs[1])
    L.new(inv.outputs[0], m1.inputs[0]); m1.inputs[1].default_value = ao_waga; m1.inputs[2].default_value = baza
    m2 = N.new('ShaderNodeMath'); m2.operation = 'MULTIPLY_ADD'   # (szum − 0,5)·w + poprzednie
    s = N.new('ShaderNodeMath'); s.operation = 'SUBTRACT'; L.new(nz.outputs['Fac'], s.inputs[0]); s.inputs[1].default_value = 0.5
    L.new(s.outputs[0], m2.inputs[0]); m2.inputs[1].default_value = szum_waga; L.new(m1.outputs[0], m2.inputs[2])
    mr = N.new('ShaderNodeMapRange'); mr.clamp = True
    mr.inputs['From Min'].default_value = od; mr.inputs['From Max'].default_value = do
    mr.inputs['To Min'].default_value = lo; mr.inputs['To Max'].default_value = hi
    L.new(m2.outputs[0], mr.inputs['Value'])
    return mr.outputs['Result'], ao


def _naloz(m, shader_fn, maska_fn, pod=0.0):
    """Warstwa na wierzch materiału m: Mix Shader(oryginał, warstwa, gęstość)."""
    nt = m.node_tree; N, L = nt.nodes, nt.links
    out = next((n for n in N if n.type == 'OUTPUT_MATERIAL'), None)
    if out is None or not out.inputs['Surface'].links: return
    zr = out.inputs['Surface'].links[0].from_socket
    stare = [n for n in N if n.type == 'BSDF_PRINCIPLED']
    wars = shader_fn(N, L); fac = maska_fn(N, L)
    if pod > 0: _zgas_pod(N, L, stare, fac, pod)
    mx = N.new('ShaderNodeMixShader')
    L.new(fac, mx.inputs[0]); L.new(zr, mx.inputs[1]); L.new(wars, mx.inputs[2]); L.new(mx.outputs[0], out.inputs['Surface'])


def _zgas_pod(N, L, bsdfy, fac, ile):
    """Luka 1 (r2): brud mieszany Mix Shaderem zostawiał 35% mokrego połysku metalu spod spodu; tu sam materiał pod warstwą
    traci połysk w miejscu warstwy: chropowatość → 0,9, specular → WARSTWA_SPEC, lakier → 0 (o ile = gęstość · ile)."""
    k = N.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; L.new(fac, k.inputs[0]); k.inputs[1].default_value = ile
    for b in bsdfy:
        for nazwy, cel in ((('Roughness',), 0.9), (('Specular IOR Level', 'Specular'), WARSTWA_SPEC), (('Coat Weight', 'Coat'), 0.0)):
            w = _wej(b, *nazwy)
            if w is None: continue
            x = N.new('ShaderNodeMix'); x.data_type = 'FLOAT'; L.new(k.outputs[0], x.inputs[0])
            if w.links:
                zr = w.links[0].from_socket; L.remove(w.links[0]); L.new(zr, x.inputs[2])
            else: x.inputs[2].default_value = w.default_value
            x.inputs[3].default_value = cel; L.new(x.outputs[0], w)
        if OPRAWA['pzk'] > 0 and b.inputs['Metallic'].default_value > 0.5 and not b.inputs['Metallic'].links:   # r3c-11
            g = 0.36 * OPRAWA['dm']; bc = b.inputs['Base Color']
            kp = N.new('ShaderNodeMath'); kp.operation = 'MULTIPLY'; L.new(k.outputs[0], kp.inputs[0]); kp.inputs[1].default_value = OPRAWA['pzk']
            zr = bc.links[0].from_socket if bc.links else tuple(bc.default_value)[:3]
            if bc.links: L.remove(bc.links[0])
            ciem = _mix_rgb(N, L, zr, (g / 0.82, g / 0.82, g / 0.82))
            x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MIX'; L.new(kp.outputs[0], x.inputs[0])
            if isinstance(zr, tuple): x.inputs[6].default_value = (*zr, 1)
            else: L.new(zr, x.inputs[6])
            L.new(ciem, x.inputs[7]); L.new(x.outputs[2], bc)


# 9.12 (test oprawa.cjs sekcja 8, rozpiętość jasności 47% i 42% < 50% czystej): na kłódce i maszynie do pisania brud
# siadał na najjaśniejszych, odsłoniętych miejscach (chromowany pałąk, białe klawisze) i spłaszczał rzecz; prawdziwy brud
# zbiera się w zakamarkach, a miejsca dotykane są wytarte, więc tu mniej brudu poza zakamarkami (AO zostaje bez zmian)
DIRT_BAZA = {'lock': -0.05, 'typewriter': -0.05}
# krytyk r2 (10.12), luka 1: plamy na gołym metalu (gęstość 0–1) zostawiały 35–56% sylwetki prawie czystej, a „przed” lśniło;
# teraz cała rzecz pod cienką warstwą (gęstość od WARSTWA_MIN), plamy i zakamarki grubsze; brud bez połysku i ciemniejszy
WARSTWA_MIN = 0.65   # domyślna; wariant „wmin” w OPRAWA
WARSTWA_SPEC = 0.15          # Specular IOR Level brudu i rdzy (domyślnie 0,5)
BRUD_KOL = (0.70, 0.56, 0.40)   # było (0,95; 0,80; 0,60): brud dzwonka ciemniejszy od czystego tylko o 0,043 L
BIEZACA = {'rz': None}
KURZ_RZ = {'typewriter', 'flashlight', 'robot'}
MOSIADZ_RZ = {'bell', 'lock', 'kettle'}   # r5: brud na mosiądzu i miedzi ciemniejszy (bm) i szarszy (bsm)
RDZA_RZ = {'lock', 'kettle'}              # r5: rdza ciemniejsza (rj) i nasycona inaczej (rsm) niż miedź pod nią
POLYSK_RZ = {'kettle', 'flashlight'}      # r5: osobne, ciemniejsze HDRI i lampy w odbiciach (białe przepalenia miedzi i chromu)


def _polysk():   # r6: POLYSK_RZ + budzik przy pb = 1
    return BIEZACA['rz'] in POLYSK_RZ or (OPRAWA.get('pb') and BIEZACA['rz'] == 'clock')


def _metal(m):
    return any(b.inputs['Metallic'].default_value > 0.5 and not b.inputs['Metallic'].links for b in m.node_tree.nodes if b.type == 'BSDF_PRINCIPLED')   # r4: ciemne rzeczy, na których brud to jasny szary kurz (ciemniejszy brud nie daje różnicy > 25/255)


def _jasnosc_bazy(m):
    """Jasność (liniowa) koloru bazowego materiału; None, gdy kolor idzie z tekstury."""
    for b in [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']:
        bc = b.inputs['Base Color']
        if bc.links: return None
        c = bc.default_value; return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    return None


def _film(N, L, b, fac, gain, rough):
    # r3c: brud i rdza na metalu jako cienka warstwa: część odbicia jak matowy metal (barwa warstwy), żeby trzymały cieniowanie bryły
    # (krytyk r2: płaski szary filc, korelacja z dull 0,47; mieszanka w PIL na render r3b: udział 0,5 daje 0,94)
    if fac <= 0: return b.outputs[0]
    mt = N.new('ShaderNodeBsdfPrincipled'); mt.inputs['Metallic'].default_value = 1.0; mt.inputs['Roughness'].default_value = rough
    bc = b.inputs['Base Color']; hv = N.new('ShaderNodeHueSaturation'); hv.inputs['Value'].default_value = gain
    if bc.links: L.new(bc.links[0].from_socket, hv.inputs['Color'])
    else: hv.inputs['Color'].default_value = bc.default_value
    L.new(hv.outputs['Color'], mt.inputs['Base Color'])
    if b.inputs['Normal'].links: L.new(b.inputs['Normal'].links[0].from_socket, mt.inputs['Normal'])
    ms = N.new('ShaderNodeMixShader'); ms.inputs[0].default_value = fac
    L.new(b.outputs[0], ms.inputs[1]); L.new(mt.outputs[0], ms.inputs[2])
    return ms.outputs[0]


def _baza_warstwy(N, L, m, wy, udzial, wzm):
    # r3c-8: niemetal: barwa warstwy = MIX(warstwa, baza × warstwa × wzm, udzial); trzyma różnice jasności części jak dull
    if udzial <= 0 or _metal(m): return wy
    org = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED' and not n.get('warstwa')), None)
    if org is None: return wy
    bc = org.inputs['Base Color']
    bz = bc.links[0].from_socket if bc.links else tuple(bc.default_value)[:3]
    od = _mix_rgb(N, L, wy, (wzm, wzm, wzm), 'MULTIPLY')
    od = _mix_rgb(N, L, od, bz, 'MULTIPLY')
    return _mix_rgb(N, L, wy, od, 'MIX', udzial)


def warstwa_dirt(m):
    def shader(N, L):
        b = N.new('ShaderNodeBsdfPrincipled'); b['warstwa'] = 1
        t = _obraz(N, 'brown_mud_02', 'diff', 1.6)
        ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.12; ao.samples = 16
        # zakamarki ciemniejsze (błoto zbite i wilgotne), wypukłości jaśniejsze (zaschnięty kurz)
        cien = N.new('ShaderNodeMapRange'); cien.inputs['To Min'].default_value = 0.45; cien.inputs['To Max'].default_value = 1.08
        L.new(ao.outputs['AO'], cien.inputs['Value'])
        kol = t.outputs['Color'] if t else (0.16, 0.10, 0.06)
        if t and OPRAWA['btx'] != 1.0: kol = _mix_rgb(N, L, (0.076, 0.059, 0.038), kol, 'MIX', OPRAWA['btx'])   # r3b: średnia barwa brown_mud_02 (liniowo)
        k1 = _mix_rgb(N, L, kol, BRUD_KOL)   # błoto Poly Haven jest szarawe; cieplej, żeby czytało się jak brud, nie kamień
        k2 = N.new('ShaderNodeMix'); k2.data_type = 'RGBA'; k2.blend_type = 'MULTIPLY'; k2.inputs[0].default_value = 1.0
        L.new(k1, k2.inputs[6]); L.new(cien.outputs['Result'], k2.inputs[7])
        hs = N.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = OPRAWA['bs']; hs.inputs['Value'].default_value = OPRAWA['bj']
        jb = _jasnosc_bazy(m)
        if BIEZACA['rz'] in MOSIADZ_RZ and _metal(m):   # r5: brud na mosiądzu i miedzi
            cien.inputs['To Min'].default_value = OPRAWA['bcm']   # r6
            hs.inputs['Saturation'].default_value = OPRAWA['bsm']; hs.inputs['Value'].default_value = OPRAWA['bj'] * OPRAWA['bm']
        if OPRAWA['kj'] > 0 and BIEZACA['rz'] in KURZ_RZ and jb is not None and (jb < (OPRAWA['kpr'] if (OPRAWA['kpr'] > 0 and BIEZACA['rz'] == 'robot') else OPRAWA['kp']) or (OPRAWA['km'] and _metal(m))):
            # r4 (decyzja 1): jasny szary kurz: szary o albedo kj, z ziarnem błota (25%) i cieniem zakamarków; prawie bez barwy
            kk = N.new('ShaderNodeMix'); kk.data_type = 'RGBA'; kk.blend_type = 'MIX'; kk.inputs[0].default_value = 0.25
            kk.inputs[6].default_value = (OPRAWA['kj'], OPRAWA['kj'], OPRAWA['kj'] * 0.95, 1); L.new(kol, kk.inputs[7]) if t else None
            k2.inputs[6].default_value = (1, 1, 1, 1)
            for l in list(k2.inputs[6].links): L.remove(l)
            L.new(kk.outputs[2], k2.inputs[6])
            hs.inputs['Saturation'].default_value = 0.35; hs.inputs['Value'].default_value = 1.0
        L.new(k2.outputs[2], hs.inputs['Color']); L.new(_baza_warstwy(N, L, m, hs.outputs['Color'], OPRAWA['bba'], OPRAWA['bbk']), b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = OPRAWA['bro']; b.inputs['Metallic'].default_value = 0.0
        _wej(b, 'Specular IOR Level', 'Specular').default_value = WARSTWA_SPEC
        _wypuklosc(N, L, t, b, OPRAWA['bwy'])
        return _film(N, L, b, OPRAWA['bme'] if _metal(m) else 0.0, OPRAWA['bmg'], OPRAWA['bmr'])
    mos = BIEZACA['rz'] in MOSIADZ_RZ and _metal(m)   # r6: rozkład brudu na mosiądzu (bb, bwm)
    _naloz(m, shader, lambda N, L: _maska(N, L, 0.62 + DIRT_BAZA.get(BIEZACA['rz'], 0.0) + OPRAWA['dbz'] + (OPRAWA['bb'] if mos else 0.0), 0.8, 1.6, 5.0, OPRAWA['bwm'] if (mos and OPRAWA['bwm'] > 0) else OPRAWA['wmin'], 1.0, od=0.55, do=0.7)[0], OPRAWA['pod'])   # 9.12: plamy z ostrą krawędzią (pełny brud albo czysto); pełne pokrycie robiło z rzeczy błotny posąg bez kolorów, a ułamki dawały prześwitujący połysk mosiądzu


def warstwa_rust(m):
    def shader(N, L):
        b = N.new('ShaderNodeBsdfPrincipled'); b['warstwa'] = 1
        t = _obraz(N, 'rust_coarse_01', 'diff', 1.3)
        kol = t.outputs['Color'] if t else (0.32, 0.12, 0.04)
        if t and OPRAWA['rtx'] != 1.0: kol = _mix_rgb(N, L, (0.128, 0.039, 0.011), kol, 'MIX', OPRAWA['rtx'])   # r3b: średnia barwa rust_coarse_01
        # rdza w dwóch tonach: ciemna łuska i jaśniejszy nalot (szum dużej skali), żeby nie wyglądała jak gładka miedź
        nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 4.0; nz.inputs['Detail'].default_value = 8.0
        tc = N.new('ShaderNodeTexCoord'); L.new(tc.outputs['Object'], nz.inputs['Vector'])
        ton = N.new('ShaderNodeMapRange'); ton.inputs['From Min'].default_value = 0.35; ton.inputs['From Max'].default_value = 0.65
        ton.inputs['To Min'].default_value = OPRAWA['rtn']; ton.inputs['To Max'].default_value = 1.1; L.new(nz.outputs['Fac'], ton.inputs['Value'])
        k = N.new('ShaderNodeMix'); k.data_type = 'RGBA'; k.blend_type = 'MULTIPLY'; k.inputs[0].default_value = 1.0
        if isinstance(kol, tuple): k.inputs[6].default_value = (*kol, 1)
        else: L.new(kol, k.inputs[6])
        L.new(ton.outputs['Result'], k.inputs[7]); wy = k.outputs[2]
        if BIEZACA['rz'] in RDZA_RZ and (OPRAWA['rj'] != 1.0 or OPRAWA['rsm'] != 1.0):   # r5
            hr = N.new('ShaderNodeHueSaturation'); hr.inputs['Saturation'].default_value = OPRAWA['rsm']; hr.inputs['Value'].default_value = OPRAWA['rj']
            L.new(wy, hr.inputs['Color']); wy = hr.outputs['Color']
        L.new(_baza_warstwy(N, L, m, wy, OPRAWA['rba'], OPRAWA['rbk']), b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = OPRAWA['rro']; b.inputs['Metallic'].default_value = 0.0
        _wej(b, 'Specular IOR Level', 'Specular').default_value = WARSTWA_SPEC
        _wypuklosc(N, L, t, b, OPRAWA['rwy'])
        return _film(N, L, b, OPRAWA['rme'] if _metal(m) else 0.0, OPRAWA['rmg'], OPRAWA['rmr'])
    # rdza w plamach: szum o większej skali decyduje bardziej niż zakamarki
    _naloz(m, shader, lambda N, L: _maska(N, L, 0.65 + (OPRAWA['rbl'] if BIEZACA['rz'] == 'lock' else 0.0), 0.6, 2.0, 3.2, OPRAWA['wmin'], 1.0, od=0.66, do=0.74)[0], OPRAWA['pod'])   # 9.12: plamy z ostrą krawędzią jak brud (ułamki dawały „miedź”), mniej niż połowa powierzchni


def warstwa_dull(m):
    """Matowość: ten sam materiał bez połysku i lakieru, ciemniejszy, z cienkim kurzem na górnych płaszczyznach."""
    nt = m.node_tree; N, L = nt.nodes, nt.links
    for b in [n for n in N if n.type == 'BSDF_PRINCIPLED']:
        # metal przy dużej chropowatości rozprasza prawie całe światło i robił się jasny jak kremowy plastik (podgląd 9.12):
        # metal dostaje nalot (ciemniej, bardziej brązowo, plamami), reszta tylko traci połysk
        metal = b.inputs['Metallic'].default_value > 0.5 and not b.inputs['Metallic'].links
        jd = None if b.inputs['Base Color'].links else (lambda c: 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2])(b.inputs['Base Color'].default_value)
        r = b.inputs['Roughness']
        for l in list(r.links): L.remove(l)
        r.default_value = max(OPRAWA['dr'] if metal else 0.62, r.default_value)   # dr ≤ 0,4: przy 0,5+ metal rozpraszał HDRI i jaśniał (r1)
        w = _wej(b, 'Coat Weight', 'Coat')
        if w is not None:
            for l in list(w.links): L.remove(l)
            w.default_value = 0.0
        bc = b.inputs['Base Color']
        # krytyk r2 (10.12): matowa wersja ma być ciemniejsza od czystej (szorowanie odsłania jaśniejszy metal) i różna na ≥ 70% sylwetki
        f = tuple(x * OPRAWA['dm'] for x in ((0.36, 0.36, 0.36) if OPRAWA['mn'] else (0.40, 0.36, 0.30))) if metal else tuple(x * OPRAWA['dn'] for x in (0.74, 0.72, 0.70))
        if bc.links:
            zr = bc.links[0].from_socket; L.remove(bc.links[0])
        else:
            c = bc.default_value; zr = (c[0], c[1], c[2])
        k = _mix_rgb(N, L, zr, f)
        if not metal and OPRAWA['dk'] > 0 and (jd is not None and jd < OPRAWA['kp']):   # r3c-10 (14.12): ciemny lakier po zmatowieniu szarzeje (kreda), mnożenie zostawiało czerń i pokrycie maszyny 24%
            if OPRAWA['dkr'] > 0:   # r3c-11: cętki (zakres dull maszyny 44% < 50% przy równym szarzeniu)
                nd = N.new('ShaderNodeTexNoise'); nd.inputs['Scale'].default_value = 4.0; nd.inputs['Detail'].default_value = 6.0
                td = N.new('ShaderNodeTexCoord'); L.new(td.outputs['Object'], nd.inputs['Vector'])
                md = N.new('ShaderNodeMapRange'); md.inputs['From Min'].default_value = 0.35; md.inputs['From Max'].default_value = 0.65
                md.inputs['To Min'].default_value = max(0.0, OPRAWA['dkf'] - OPRAWA['dkr']); md.inputs['To Max'].default_value = min(1.0, OPRAWA['dkf'] + OPRAWA['dkr'])
                L.new(nd.outputs['Fac'], md.inputs['Value'])
                x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MIX'; L.new(md.outputs['Result'], x.inputs[0])
                L.new(k, x.inputs[6]); x.inputs[7].default_value = (OPRAWA['dk'], OPRAWA['dk'], OPRAWA['dk'] * 0.97, 1); k = x.outputs[2]
            else:
                k = _mix_rgb(N, L, k, (OPRAWA['dk'], OPRAWA['dk'], OPRAWA['dk'] * 0.97), tryb='MIX', fac=OPRAWA['dkf'])
        if metal:   # plamy nalotu: szum dużej skali, 0,75–1,15 jasności
            nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.5; nz.inputs['Detail'].default_value = 5.0
            tc = N.new('ShaderNodeTexCoord'); L.new(tc.outputs['Object'], nz.inputs['Vector'])
            pl = N.new('ShaderNodeMapRange'); pl.inputs['From Min'].default_value = 0.3; pl.inputs['From Max'].default_value = 0.7
            pl.inputs['To Min'].default_value = OPRAWA['dnl']; pl.inputs['To Max'].default_value = OPRAWA['dnh']; L.new(nz.outputs['Fac'], pl.inputs['Value'])
            k = _mix_rgb(N, L, k, pl.outputs['Result'])
        if OPRAWA['ms'] < 1.0:   # r4 (decyzja 2): wyblakła matowa: nasycenie ≤ 90% czystej
            hm = N.new('ShaderNodeHueSaturation'); hm.inputs['Saturation'].default_value = OPRAWA['ms']
            L.new(k, hm.inputs['Color']); k = hm.outputs['Color']
        L.new(k, bc)
        e = _wej(b, 'Emission Strength')
        if e is not None: e.default_value *= 0.35
    def kurz(N, L):
        d = N.new('ShaderNodeBsdfPrincipled'); d.inputs['Base Color'].default_value = (0.42, 0.40, 0.37, 1)
        d.inputs['Roughness'].default_value = 1.0
        return d.outputs[0]
    def kurz_z(N, L):   # kz 1: ciemny szarobrązowy kurz (nie kremowy), matowy
        d = N.new('ShaderNodeBsdfPrincipled'); d.inputs['Base Color'].default_value = (0.12, 0.12, 0.12, 1) if OPRAWA['kzn'] else (0.13, 0.115, 0.095, 1)
        d.inputs['Roughness'].default_value = 1.0; _wej(d, 'Specular IOR Level', 'Specular').default_value = WARSTWA_SPEC
        return d.outputs[0]
    def gestosc_z(N, L):   # kz 1: kurz tylko w zakamarkach (1 − AO), bez górnych płaszczyzn
        f, _ = _maska(N, L, -0.15, 1.4, 0.3, 9.0, 0.0, 0.75, od=0.05, do=0.5)
        return f
    if OPRAWA['kz']:
        _naloz(m, kurz_z, gestosc_z); return
    def gestosc(N, L):
        g = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Normal'], sep.inputs[0])
        f, _ = _maska(N, L, 0.1, 0.25, 0.35, 9.0, 0.0, 0.6)
        up = N.new('ShaderNodeMath'); up.operation = 'MULTIPLY_ADD'   # góra rzeczy: z normalnej Z
        L.new(sep.outputs['Z'], up.inputs[0]); up.inputs[1].default_value = 0.3; L.new(f, up.inputs[2])
        cl = N.new('ShaderNodeClamp'); L.new(up.outputs[0], cl.inputs['Value'])
        return cl.outputs[0]
    _naloz(m, kurz, gestosc)


def naloz_warstwe(w):
    fn = {'dirt': warstwa_dirt, 'rust': warstwa_rust, 'dull': warstwa_dull}[w]
    for m in list(bpy.data.materials):
        if m.users and m.node_tree: fn(m)


# --- scena ---
def scena(o):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    sc.cycles.samples = 24 if o['szybko'] else o['probki']
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.01
    sc.cycles.use_denoising = True
    try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    sc.cycles.max_bounces = 8; sc.cycles.filter_width = 1.1
    if o['watki'] > 0: sc.render.threads_mode = 'FIXED'; sc.render.threads = o['watki']   # lokalnie 2 Blendery po 2 wątki
    else: sc.render.threads_mode = 'AUTO'   # Actions: wszystkie rdzenie maszyny
    sc.render.resolution_x = sc.render.resolution_y = 512; sc.render.resolution_percentage = 100
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
    sc.render.image_settings.color_depth = '8'
    sc.view_settings.view_transform = o['vt']
    try: sc.view_settings.look = o['look']
    except Exception as e: print('LOOK: brak', o['look'], [x.name for x in sc.view_settings.bl_rna.properties['look'].enum_items][:12])
    sc.view_settings.exposure = o['ek']
    print('OPRAWA', o['vt'], sc.view_settings.look, o['ek'], o['hdri_s'], o['mr'], flush=True)
    # świat: zdjęcie warsztatu (HDRI Poly Haven CC0) tylko do odbić i miękkiego światła
    wo = bpy.data.worlds.new('warsztat'); sc.world = wo
    try: wo.use_nodes = True
    except Exception: pass
    N, L = wo.node_tree.nodes, wo.node_tree.links; bg = N['Background']
    if not (o['hdri'] and os.path.exists(o['hdri'])):
        o['hdri'] = pobierz_hdri()
    if o['hdri'] and os.path.exists(o['hdri']):
        env = N.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(o['hdri'])
        mp = N.new('ShaderNodeMapping'); tc = N.new('ShaderNodeTexCoord')
        mp.inputs['Rotation'].default_value = (0, 0, math.radians(110))
        L.new(tc.outputs['Generated'], mp.inputs['Vector']); L.new(mp.outputs['Vector'], env.inputs['Vector'])
        L.new(env.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = o['hdri_s']
        if _polysk() and (OPRAWA['hc'] != 1.0 or OPRAWA['hk'] > 0 or OPRAWA['hf'] > 0):   # r3c-15: z OPRAWA, żeby działało OPRAWA_RZ
            # r5: osobne, ciemniejsze HDRI tylko w odbiciach (promienie po odbiciu lustrzanym) rzeczy z POLYSK_RZ
            lp = N.new('ShaderNodeLightPath'); kol = env.outputs['Color']
            if OPRAWA['hk'] > 0:
                mn = N.new('ShaderNodeVectorMath'); mn.operation = 'MINIMUM'; mn.inputs[1].default_value = (OPRAWA['hk'],) * 3
                L.new(kol, mn.inputs[0]); kol = mn.outputs['Vector']
            sk = N.new('ShaderNodeVectorMath'); sk.operation = 'SCALE'; sk.inputs['Scale'].default_value = OPRAWA['hc']; L.new(kol, sk.inputs[0])
            if OPRAWA['hf'] > 0:
                ad = N.new('ShaderNodeVectorMath'); ad.operation = 'ADD'; ad.inputs[1].default_value = (OPRAWA['hf'],) * 3
                L.new(sk.outputs['Vector'], ad.inputs[0]); sk = ad
            mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MIX'
            L.new(lp.outputs['Is Glossy Ray'], mx.inputs[0]); L.new(env.outputs['Color'], mx.inputs[6]); L.new(sk.outputs['Vector'], mx.inputs[7])
            L.new(mx.outputs[2], bg.inputs['Color'])
    else:
        bg.inputs['Color'].default_value = (0.25, 0.22, 0.2, 1); bg.inputs['Strength'].default_value = 0.6
    # kamera: ortograficzna, 256 px rysunku = cały kadr, lekko z góry
    cd = bpy.data.cameras.new('kamera'); cd.type = 'ORTHO'; cd.ortho_scale = 256 * U; cd.clip_start = 0.1; cd.clip_end = 100
    cam = link(bpy.data.objects.new('kamera', cd))
    cam.location = (0, -30 * math.cos(TILT), 30 * math.sin(TILT)); cam.rotation_euler = (math.pi / 2 - TILT, 0, 0); sc.camera = cam
    # światła: miękkie główne z lewej góry z przodu, wypełnienie z prawej, kontra z tyłu (obrys)
    def lampa(nazwa, poz, moc, rozm, kolor):
        ld = bpy.data.lights.new(nazwa, 'AREA'); ld.energy = moc; ld.size = rozm; ld.color = kolor
        if _polysk() and OPRAWA['lc'] != 1.0:   # r5: lampa słabsza tylko w odbiciach lustrzanych
            ld.use_nodes = True; T = ld.node_tree; em = next(n for n in T.nodes if n.type == 'EMISSION')
            lp = T.nodes.new('ShaderNodeLightPath'); mr = T.nodes.new('ShaderNodeMapRange')
            mr.inputs['To Min'].default_value = 1.0; mr.inputs['To Max'].default_value = OPRAWA['lc']
            T.links.new(lp.outputs['Is Glossy Ray'], mr.inputs['Value']); T.links.new(mr.outputs['Result'], em.inputs['Strength'])
        ob = link(bpy.data.objects.new(nazwa, ld)); ob.location = poz
        d = -Vector(poz); ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        return ob
    lampa('glowne', (-4.0, -5.0, 5.0), 900 * o['lg'], 4.0, (1.0, 0.95, 0.88))
    lampa('wypelnienie', (5.5, -4.0, 0.5), 260, 5.0, (0.85, 0.9, 1.0))
    lampa('kontra', (2.5, 5.0, 4.0), 700 * o['lk'], 2.5, (1.0, 0.92, 0.8))
    return sc


# --- 8 rzeczy (współrzędne z KSZTALT) ---
def bell(M):
    # rączka z drewna: gałka (128,24) + trzon 112..144 × 22..94
    toczony('raczka', [(0, 8), (8, 9), (14, 12), (19, 17), (21, 24), (19, 31), (14, 36), (13, 42), (14, 60), (15.5, 80), (16, 92), (14, 95), (0, 95)], M['drewno'])
    toczony('kolnierz', [(0, 86), (20, 86), (25, 88), (26, 91), (26, 101), (25, 104), (22, 106), (0, 106)], M['mosiadz'], kat=35)
    # kielich: zewnętrze z krzywej rysunku (156,104)…(222,204), obręcz (128,206,96,16), wnętrze 6 px cieńsze
    zew = [(x - 128, y) for x, y in bez3((156, 104), (182, 118), (186, 168), (222, 204), 40)]
    prof = [(0, 102), (14, 102)] + zew + [(95, 206), (96, 209), (94, 212), (90, 212)]
    wew = [(max(r - 7, 0), y + 4) for r, y in reversed(zew)]
    prof += wew + [(0, 108)]
    toczony('kielich', prof, M['mosiadz'], kat=50)
    for o in bpy.data.objects:
        if o.name in ('raczka', 'kolnierz', 'kielich'): postaw(o, 128, 0, 0); o.location.z = wz(0)
    rurka('pret', [(128, 196), (128, 220)], 0.03, M['mosiadz_c'])
    kula('serce', 128, 226, 11, 0.0, M['mosiadz_c'])


def lock(M):
    luk = [(128 + 56 * math.cos(math.pi + math.pi * i / 48), 102 + 56 * math.sin(math.pi + math.pi * i / 48)) for i in range(49)]
    rurka('palak', [(72, 150)] + luk + [(184, 150)], 0.12, M['stal'], y=0.0)
    gl = 0.7
    plyta('korpus', [rrect(50, 124, 156, 114, 20, 10)], gl, 0.0, M['mosiadz_g'], faza=0.07)
    yf = -gl / 2
    dziurka = elipsa(128, 176, 13, 13, 40)[10:31]   # dolny łuk pominięty: od prawej przez górę do lewej
    dziurka = [(128 + 13 * math.cos(a), 176 + 13 * math.sin(a)) for a in [math.radians(60 - 300 * i / 40) for i in range(41)]]
    otwor = dziurka + [(117, 212), (139, 212)]
    plyta('szyld', [[(128 + (x - 128) * 1.45, 186 + (y - 186) * 1.3) for x, y in otwor]], 0.04, yf - 0.005, M['mosiadz_c'], faza=0.012)
    plyta('dziurka', [otwor], 0.02, yf - 0.03, M['ciemny'], faza=0.004)
    for x, y in ((66, 140), (190, 140), (66, 222), (190, 222)):
        kula('nit', x, y, 6, yf + 0.01, M['mosiadz_c'], sy=0.6)
    # wyżłobienie pod górną krawędzią (jak pas światła w rysunku)
    plyta('listwa', [rrect(60, 146, 136, 5, 2.5)], 0.02, yf - 0.004, M['mosiadz_c'], faza=0.006)


def kettle(M):
    # brzuch z krzywej (42,208)…(128,98): r = 128 − x
    zew = [(128 - x, y) for x, y in bez3((42, 208), (30, 150), (68, 100), (128, 98), 48)]
    prof = [(0, 214), (82, 214), (86, 211)] + zew[1:]
    b = toczony('brzuch', prof, M['miedz'], kat=50)
    pod = toczony('podstawa', [(0, 205), (86, 205), (89, 208), (89, 213), (86, 216), (0, 216)], M['miedz'], kat=35)
    lid = toczony('pokrywka', [(0, 91), (24, 92), (40, 96), (46, 100), (46, 103), (43, 105), (0, 104)], M['miedz'], kat=40)
    gal = toczony('galka', [(0, 66), (9, 67), (15, 70), (17, 75), (15, 80), (8, 83), (6, 85), (6, 96), (9, 98), (0, 98)], M['bakelit'], kat=50)
    for o in (b, pod, lid, gal): postaw(o, 128, 0, 0)
    # rączka: łuk nad pokrywką (78,112)…(178,112)
    rurka('raczka', bez3((78, 112), (74, 34), (182, 34), (178, 112), 40), 0.075, M['brazowy'])
    for x in (78, 178):
        kula('ucho', x, 114, 8, 0.0, M['miedz'])
    # dziobek: zwężająca się rurka od brzucha do (243,102)
    pk = [(196, 182), (212, 166), (224, 146), (233, 126), (240, 110), (244, 101)]
    rurka('dziobek', pk, 0.2, M['miedz'], y=0.0, promienie=[1.0, 0.82, 0.62, 0.48, 0.42, 0.42])
    toczony('wylot', [(0, -2), (7, -2), (9, 0), (9, 4), (6, 5), (0, 5)], M['miedz'])
    w = bpy.data.objects['wylot']; postaw(w, 245, 99, 0); w.rotation_euler = (0, math.radians(-25), 0)


def flashlight(M):
    piw = bpy.data.objects.new('latarka', None); link(piw)
    piw.location = (wx(126), 0, wz(136)); piw.rotation_euler = (0, -0.42, 0)
    prof = [(0, -116), (14, -116), (19, -114), (20, -110), (20, -97), (23, -96), (24, -94)]
    for i in range(10):   # radełko -64..24
        a = -64 + i * 9
        prof += [(24, a), (22.5, a + 2), (22.5, a + 5), (24, a + 7)]
    prof += [(24, 34), (25, 36), (34, 46), (46, 62), (50, 70), (56, 71), (57, 74), (57, 88), (55, 90), (50, 90), (0, 90)]
    st = M['stal'] if (OPRAWA['fsk'] == 1.0 and OPRAWA['fsr'] == 0.16) else mat('stal_f', tuple(x * OPRAWA['fsk'] for x in (0.80, 0.82, 0.86)), rough=OPRAWA['fsr'], metal=1.0, szum=0.05, skala=10)   # r6: fsk/fsr
    t = toczony('rura', prof, st, os='X', kat=35); t.parent = piw
    s = toczony('szklo', [(0, 87), (50, 87), (50, 88.5), (0, 89.5)], M['szklo_l'], os='X'); s.parent = piw
    r = toczony('odblysk', [(10, 76), (48, 86), (48, 86.5), (10, 76.5)], M['chrom'], os='X'); r.parent = piw
    # przełącznik: czerwony guzik na górze tulei (-40..-10)
    bpy.ops.mesh.primitive_cube_add(size=1); k = bpy.context.active_object; k.name = 'przelacznik'
    k.scale = (0.3, 0.22, 0.14); bpy.ops.object.transform_apply(scale=True)
    bv = k.modifiers.new('faza', 'BEVEL'); bv.width = 0.05; bv.segments = 4
    daj(k, M['czerwony_g']); gladko(k, 40); k.parent = piw; k.location = (-0.25, 0, 0.255)


def radio(M):
    gl = 0.8; yf = -gl / 2
    plyta('korpus', [rrect(30, 72, 196, 152, 24, 10)], gl, 0.0, M['czerwony_r'], faza=0.06)
    plyta('front', [rrect(44, 96, 168, 114, 16, 8)], 0.05, yf - 0.01, M['krem'], faza=0.015)
    walec('glosnik', 100, 153, 44, 0.03, yf - 0.03, M['tkanina'], faza=0.004)
    toczony('ramka_g', [(40, -0.0), (46, -1), (48, -4), (46, -6), (42, -6), (40, -4)], M['chrom'], os='Y')
    rg = bpy.data.objects['ramka_g']; rg.location = (wx(100), yf - 0.03, wz(153, yf - 0.03))
    for i, dy in enumerate((-28, -14, 0, 14, 28)):   # listwy maskownicy
        h = math.sqrt(max(0, 42 ** 2 - dy ** 2))
        klocek('listwa%d' % i, 100 - h, 153 + dy - 2.2, 100 + h, 153 + dy + 2.2, yf - 0.075, yf - 0.045, M['chrom'], faza=0.008)
    plyta('okno_r', [rrect(150, 108, 52, 76, 9, 6)], 0.04, yf - 0.03, M['chrom'], faza=0.01)
    plyta('skala', [rrect(155, 113, 42, 66, 6, 6)], 0.02, yf - 0.05, M['szybka'], faza=0.004)
    for i in range(9):
        y = 120 + i * 6.5; w = 10 if i % 2 == 0 else 6
        klocek('kreska%d' % i, 162, y - 0.8, 162 + w, y + 0.8, yf - 0.07, yf - 0.06, M['ciemny'], faza=0)
    klocek('wskazowka', 175, 116, 177.5, 176, yf - 0.075, yf - 0.065, M['czerwony_g'], faza=0)
    for x in (166, 192):
        walec('pokretlo', x, 196, 10, 0.12, yf - 0.06, M['bakelit'], faza=0.025)
        walec('nasadka', x, 196, 5, 0.03, yf - 0.125, M['chrom'], faza=0.008)
    for x0 in (50, 172):
        plyta('nozka', [rrect(x0, 214, 34, 18, 7, 5)], 0.6, 0.0, M['guma'], faza=0.04)
    rurka('pasek', bez3((64, 82), (64, 38), (150, 38), (150, 82), 32), 0.06, M['skora'])
    for x in (64, 150):
        walec('uchwyt', x, 84, 9, 0.16, 0.0, M['chrom'], faza=0.02)
    rurka('antena', [(188, 76), (232, 16)], 0.03, M['chrom'], y=0.1)
    kula('kulka_a', 232, 15, 7, 0.1, M['chrom'])
    walec('podst_a', 188, 76, 8, 0.12, 0.1, M['chrom'], faza=0.02)


def robot(M):
    rurka('antenka', [(128, 28), (128, 12)], 0.035, M['stal'])
    kula('kulka', 128, 9, 7.5, 0.0, M['kulka'])
    plyta('glowa', [rrect(84, 22, 88, 62, 12, 8)], 0.7, 0.0, M['stal'], faza=0.06)
    yg = -0.35
    for x in (108, 148):
        walec('oczodol', x, 48, 11, 0.04, yg - 0.01, M['ciemny'], faza=0.008)
        kula('oko', x, 48, 6.5, yg - 0.03, M['zolty_sw'], sy=0.6)
    plyta('usta', [rrect(106, 64, 44, 10, 3, 4)], 0.03, yg - 0.005, M['ciemny'], faza=0.006)
    for i, x in enumerate(range(112, 148, 7)):
        klocek('zab%d' % i, x, 65.5, x + 2.4, 72.5, yg - 0.04, yg - 0.02, M['stal'], faza=0)
    plyta('szyja', [rrect(110, 80, 36, 12, 2, 3)], 0.4, 0.0, M['stal_c'], faza=0.02)
    for x0 in (40, 190):
        plyta('reka', [rrect(x0, 96, 26, 70, 11, 8)], 0.34, 0.0, M['czerwony'], faza=0.1)
    gl = 0.75; yt = -gl / 2
    plyta('tulow', [rrect(66, 88, 124, 88, 14, 8)], gl, 0.0, M['czerwony'], faza=0.07)
    for x0 in (88, 138):
        plyta('noga', [rrect(x0, 172, 30, 48, 6, 5)], 0.36, 0.0, M['niebieski'], faza=0.05)
        plyta('stopa', [rrect(x0 - 10, 214, 46, 18, 7, 5)], 0.5, -0.06, M['emalia'], faza=0.05)
    plyta('panel', [rrect(96, 104, 64, 44, 6, 5)], 0.03, yt - 0.005, M['emalia'], faza=0.008)
    for x, k in ((110, 'l_zolty'), (128, 'l_zielony'), (146, 'l_niebieski')):
        kula('lampka', x, 118, 5, yt - 0.03, M[k], sy=0.7)
    klocek('pasek1', 104, 130, 152, 134, yt - 0.04, yt - 0.02, M['stal'], faza=0.004)
    klocek('pasek2', 104, 138, 136, 142, yt - 0.04, yt - 0.02, M['stal'], faza=0.004)
    for x, y in ((74, 100), (182, 100), (74, 168), (182, 168)):
        kula('nit', x, y, 3.8, yt + 0.01, M['stal'], sy=0.6)


def clock(M):
    # dzwonki z mosiądzu: półkule r32 w (70,72) i (186,72), obrócone jak w rysunku; z tyłu koperty
    for nazwa, x, a in (('dz_l', 70, -0.5), ('dz_p', 186, 0.5)):
        prof = [(0, -33)] + [(32 * math.sin(math.radians(t)), -32 * math.cos(math.radians(t)) - 1) for t in range(6, 91, 6)] + [(32, 1), (29, 1), (29, 0)]
        prof += [(29 * math.sin(math.radians(t)), -29 * math.cos(math.radians(t))) for t in range(84, 0, -12)] + [(0, -29)]
        d = toczony(nazwa, prof, M['mosiadz'], kat=50)
        postaw(d, x, 72, 0.12); d.rotation_euler = (0, a, 0)
        kx, ky = x + 34 * math.sin(a), 72 - 34 * math.cos(a)
        kula(nazwa + '_g', kx, ky, 6, 0.12, M['mosiadz'])
    klocek('slupek', 124, 42, 132, 74, 0.08, 0.16, M['stal'], faza=0.015)
    klocek('mlotek', 108, 34, 148, 44, 0.07, 0.17, M['stal'], faza=0.02)
    for x, a in ((88, 0.5), (168, -0.5)):
        ex, ey = x - 30 * math.sin(a), 204 + 30 * math.cos(a)
        rurka('noga', [(x, 204), (ex, ey)], 0.06, M['stal'], y=0.0)
        kula('stopka', ex, ey + 2, 8, 0.0, M['stal'], sy=1.0)
    # koperta: walec do kamery z wypukłym tyłem i bransoletą
    prof = [(0, 30), (40, 29), (62, 26), (74, 21), (79, 14), (80, 6), (80, -14), (79, -19), (76, -23), (70, -25), (67, -24), (66, -20), (0, -20)]
    k = toczony('koperta', prof, M['stal'], os='Y', kat=40)
    k.location = (wx(128), 0, wz(142, 0))
    yd = -0.205
    walec('tarcza', 128, 142, 66, 0.01, yd, M['tarcza'], faza=0)
    for i in range(12):
        a = i * TAU / 12; gl = i % 3 == 0
        r0 = 46 if gl else 54; ry = (r0 + 61) / 2
        x, y = 128 + math.cos(a) * ry, 142 + math.sin(a) * ry
        dl, sz = 61 - r0, (5 if gl else 2.6)
        kk = klocek('kreska', x - sz / 2, y - dl / 2, x + sz / 2, y + dl / 2, yd - 0.012, yd - 0.006, M['ciemny'], faza=0)
        P = Vector((wx(x), kk.location.y, kk.location.z))
        kk.matrix_world = Matrix.Translation(P) @ Matrix.Rotation(-(a + math.pi / 2), 4, 'Y') @ Matrix.Translation(-P) @ kk.matrix_world
    for nazwa, ang, dl, sz, y in (('godz', -2.55, 32, 7, yd - 0.02), ('min', -0.52, 48, 5, yd - 0.03)):
        kk = klocek(nazwa, 128 - sz / 2, 142 - dl, 128 + sz / 2, 142 + 6, y - 0.005, y + 0.005, M['emalia'], faza=0.004)
        P = Vector((wx(128), kk.location.y, wz(142, kk.location.y)))
        kk.matrix_world = Matrix.Translation(P) @ Matrix.Rotation(-(ang + math.pi / 2), 4, 'Y') @ Matrix.Translation(-P) @ kk.matrix_world
    kula('os', 128, 142, 6, yd - 0.04, M['czerwony'], sy=0.6)


def typewriter(M):
    walec_x = lambda nazwa, x0, x1, gy, r, y, m: toczony(nazwa, [(0, x0), (r - 2, x0), (r, x0 + 2), (r, x1 - 2), (r - 2, x1), (0, x1)], m, os='X', kat=40)
    w = walec_x('walek', 36, 220, 89, 15, 0.12, M['guma']); w.location = (wx(0), 0.12, wz(89, 0.12))
    for x0, x1 in ((16, 38), (218, 240)):
        p = walec_x('pokretlo', x0, x1, 89, 11, 0.12, M['bakelit']); p.location = (wx(0), 0.12, wz(89, 0.12))
    rurka('dzwignia', [(40, 80), (14, 54)], 0.035, M['chrom'], y=0.0)
    kula('dzw_g', 14, 54, 5.5, 0.0, M['chrom'])
    body = [(46, 100), (210, 100), (236, 214)] + bez2((236, 214), (238, 230), (222, 230), 8, start=False) + [(34, 230)] + bez2((34, 230), (18, 230), (20, 214), 8, start=False)
    gl = 0.9; yf = -gl / 2
    plyta('korpus', [body], gl, 0.0, M['emalia'], faza=0.05)
    plyta('koszyk', [[(128 + 46 * math.cos(math.pi + math.pi * i / 32), 120 + 13 * math.sin(math.pi + math.pi * i / 32)) for i in range(33)]], 0.02, yf - 0.002, M['ciemny'], faza=0.004)
    for i in range(-6, 7):
        rurka('czcionka', [(128 + i * 6, 119, yf - 0.02), (128 + i * 3, 109, yf - 0.02)], 0.009, M['chrom'])
    klocek('etykieta', 108, 124, 148, 130, yf - 0.02, yf + 0.01, M['zloto'], faza=0.006)
    for r in range(3):
        y = 146 + r * 22; n = 10 - r; x0 = 128 - (n - 1) * 9
        for i in range(n):
            x = x0 + i * 18
            walec('obr', x, y, 8, 0.03, yf - 0.012, M['chrom'], faza=0.006)
            walec('klawisz', x, y - 0.5, 6.4, 0.04, yf - 0.04, M['krem'], faza=0.012)
    plyta('spacja', [rrect(80, 208, 96, 12, 6, 6)], 0.07, yf - 0.03, M['chrom'], faza=0.02)


RZECZY = ['bell', 'lock', 'kettle', 'flashlight', 'radio', 'robot', 'clock', 'typewriter']


def main():
    o = argumenty()
    baza = {k: o[k] for k in OPRAWA}
    os.makedirs(o['out'], exist_ok=True)
    for rid in (o['only'] or RZECZY):
        ws = [None] if o['warstwy'] is None else [w for w in o['warstwy'] if w is None or w in warstwy_rzeczy(rid)]
        for w in ws:   # każda warstwa na świeżej scenie: materiały zmieniane w miejscu
            BIEZACA['rz'] = rid   # r5: przed sceną (POLYSK_RZ w świecie i lampach)
            OPRAWA.clear(); OPRAWA.update(baza)   # 14.12: strojenie jednej rzeczy (OPRAWA_RZ), klucz podany w wariancie wygrywa
            OPRAWA.update({k: v for k, v in OPRAWA_RZ.get(rid, {}).items() if k not in o['jawne']})
            sc = scena(o)
            M = materialy()
            globals()[rid](M)
            if w: naloz_warstwe(w)
            sc.render.filepath = os.path.join(o['out'], rid + ('_' + w if w else '') + '.png')
            bpy.ops.render.render(write_still=True)
            print('ZROBIONE', rid, w or 'czysta', sc.render.filepath, flush=True)
        alfa_z_czystej(o['out'], rid, [w for w in ws if w in ('dirt', 'rust')] if None in ws else [])


def alfa_z_czystej(out, rid, ws):
    """14.12: dirt i rust biorą alfę z czystej. Warstwa leży w grze na tej samej sylwetce, a próbkowanie adaptacyjne Cycles
    kończy brzeg przy innej liczbie próbek (alfa 126 zamiast 128 w 1–2 pikselach brzegu, bramka „sylwetka 0,01%”)."""
    if not ws: return
    import numpy as np
    def wczytaj(f):
        im = bpy.data.images.load(f); a = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(a); return im, a
    ic, c = wczytaj(os.path.join(out, rid + '.png'))
    for w in ws:
        f = os.path.join(out, rid + '_' + w + '.png'); iw, a = wczytaj(f)
        n = int((np.abs(a[3::4] - c[3::4]) > 0.5 / 255).sum())
        a[3::4] = c[3::4]; iw.pixels.foreach_set(a); iw.filepath_raw = f; iw.file_format = 'PNG'; iw.save()
        print('ALFA Z CZYSTEJ', rid, w, f'{n} pikseli alfy poprawionych', flush=True); bpy.data.images.remove(iw)
    bpy.data.images.remove(ic)


main()
