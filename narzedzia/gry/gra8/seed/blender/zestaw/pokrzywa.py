# -*- coding: utf-8 -*-
"""„Zestaw Seed”: pokrzywa zwyczajna, dorosła kępa (17.11.2026, karta `studio/krytyk/seed-pilot/pokrzywa-KARTA.md`).

Wzór: wzór, obraz „dorosła” (górny środkowy z 6). Z obrazu tylko liczby (sylwetka szersza niż wysoka
0,79–0,80 wys./szer., wąska nasada i najszerzej w połowie wysokości, Lab liści, jaśniejsza góra); w plikach gry nie ma z niego ani piksela.
Bez tekstur z zewnątrz: rysunek liścia (nerw środkowy, nerwy boczne, pofałdowanie między nerwami, jasny brzeg ząbków) liczony w numpy jako obrazek UV.

Budowa (1 j. Blendera = 1 j. gry, kępa stoi na z = 0, kotwica (0, 0, 0) pod środkiem nasady pędów; bez kopczyka, trawy i cienia na ziemi):
  1. pędy: kilka prostych, czworokątnych łodyg z wąskiej nasady w wachlarz (środkowe najwyższe, boczne niższe i bardziej odchylone: kopuła);
  2. liście naprzeciwległe w parach, każda para obrócona o 90° (nakrzyżległe); liście maleją ku górze, dolne opadają, górne wznoszą się;
     blaszka sercowato-jajowata z wyciągniętym ostrym czubkiem, grube ząbki piłkowane na całym brzegu, złożona w V wzdłuż nerwu i wygięta czubkiem w dół;
     blaszka zwrócona do widza i do słońca (jak na wzorze: liście pokazują wierzch);
  3. szczyt pędu: pąk z drobnych, jasnych, żółtozielonych młodych listków;
  4. kolor liścia w wierzchołkach (barwa z rozrzutem, młode jaśniejsze, w głębi kępy ciemniej) × rysunek nerwów z obrazka UV, nerwy jako relief.
Światło i kamera: `studio.py` (biblia światła: słońce z lewej u góry), kamera z boku, lekko z góry.

Użycie: $BLENDER -b -t 2 -P gry/gra8/seed/blender/zestaw/pokrzywa.py -- --out <katalog> --cel 720 [--tlo] [--wariant klucz=wartość,…[;…]]
  (sprite gry: same ustawienia DOMYSLNE, render ok. 1 min na 2 wątkach; obrazki nerwów liczone w numpy lądują w <katalog>/_nerwy, eksport ich nie bierze)
  (kilka wariantów w jednym procesie: --wariant 'a=1;a=2' → <out>/v0, <out>/v1 …; mały sprite: px0 = PX, render --cel → _z)
Bramka: python3 -I studio/krytyk/seed-pilot/rosliny-partia1/bramka.py pokrzywa <out> --out <wyniki> --etap A
Eksport: python3 gry/gra8/seed/blender/eksport.py <out> gry/gra8/seed/index.html
"""
import bpy, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import studio as ST

A = ST.argumenty()
WAR = {}
GORA = np.array([0.0, 0.0, 1.0])
KU_WIDZOWI = np.array([0.0, -1.0, 0.0])   # kamera patrzy w +Y
SLONCE = np.array(ST.kierunek_slonca())


def w(k, d): return float(WAR.get(k, d))


def nrm(v): v = np.asarray(v, float); n = np.linalg.norm(v); return v / n if n > 1e-9 else v


def lin(h, j=0.0): return np.array(ST.srgb(h, j)[:3])


# ---------- liść: szablon (oś X: 0 nasada → 1 czubek; Y w poprzek; Z normalna) ----------
PROFIL_T = [0.0, 0.03, 0.08, 0.16, 0.26, 0.36, 0.46, 0.56, 0.66, 0.76, 0.86, 0.94, 1.0]
PROFIL_W = [0.03, 0.10, 0.17, 0.215, 0.235, 0.235, 0.22, 0.19, 0.15, 0.105, 0.062, 0.028, 0.0]   # sercowato-jajowaty, wyciągnięty czubek (wzór: szer./dł. ok. 0,6)
KOLUMNY = [0.0, 0.3, 0.6, 0.84, 1.0]
# obwiednia sylwetki wzoru (maska bramki bez podłoża, 17.11): największy promień od kotwicy w ułamkach wysokości, w kierunkach co 5° od pionu
# (ujemne = w lewo); liść, który wystaje poza obwiednię w rzucie kamery, jest skracany (sylwetka kępy jak na wzorze, końce liści dalej wystają)
OBW_K = list(range(-85, 90, 5))
OBW_R = [0.161, 0.459, 0.469, 0.484, 0.635, 0.779, 0.8, 0.813, 0.814, 0.95, 0.982, 0.99, 1.045, 1.042, 1.034, 0.98, 0.97, 0.981, 0.98, 1.019,
         1.003, 0.952, 0.933, 0.846, 0.838, 0.797, 0.789, 0.77, 0.572, 0.568, 0.547, 0.388, 0.378, 0.094, 0.093]


def lisc_szablon(n_zab, amp, fold, curl):
    """Siatka liścia 1 × 1: K próbek wzdłuż, kolumny od nerwu do brzegu po obu stronach; brzeg z ząbkami piłkowanymi (czubek ząbka ku czubkowi liścia).
    Zwraca V (n, 3), F (m, 4), UV (n, 2: u wzdłuż 0–1, v w poprzek w długościach liścia), B (n: 0 nerw … 1 brzeg)."""
    t0, t1 = 0.05, 0.94; fazy = [0.0, 0.22, 0.44, 0.64, 0.82, 0.93]; off = [0.0, 0.2, 0.42, 0.64, 0.86, 1.0]   # ząbek: łagodnie na zewnątrz, ostro z powrotem
    T, O = [0.0, 0.025], [0.0, 0.0]
    for z in range(n_zab):
        for f, o in zip(fazy, off): T.append(t0 + (z + f) * (t1 - t0) / n_zab); O.append(o)
    T += [t1, 0.97, 1.0]; O += [0.0, 0.0, 0.0]
    T = np.array(T); O = np.array(O); w0 = np.interp(T, PROFIL_T, PROFIL_W)
    a = amp * np.clip(w0 / 0.16, 0.25, 1.0)   # ząbki mniejsze przy nasadzie i czubku
    kraw = w0 + O * a
    K = len(T); C = len(KOLUMNY); V, UV, B = [], [], []
    for s in (1, -1):
        for i in range(K):
            for c, f in enumerate(KOLUMNY):
                y = s * (f * w0[i] if c < C - 1 else kraw[i]); r = abs(y) / 0.31
                z = fold * abs(y) - curl * r * r   # złożenie w V wzdłuż nerwu, brzegi lekko w dół
                V.append([T[i], y, z]); UV.append([T[i], y]); B.append(f if c < C - 1 else 1.0)
    V = np.array(V); UV = np.array(UV); B = np.array(B); F = []
    for h, s in enumerate((1, -1)):
        b0 = h * K * C
        for i in range(K - 1):
            for c in range(C - 1):
                q = [b0 + i * C + c, b0 + (i + 1) * C + c, b0 + (i + 1) * C + c + 1, b0 + i * C + c + 1]
                F.append(q if s > 0 else q[::-1])
    return V, np.array(F), UV, B


def obraz_nerwow(n_nerw, kat, ziarno):
    """Rysunek liścia w UV (u 0–1 wzdłuż, v −0,36…0,36 w poprzek): nerw środkowy i nerwy boczne (jaśniejsze, wklęsłe), pola między nerwami
    wypukłe (pofałdowanie), jasna obwódka ząbków. Zwraca (kolor: mnożnik jasności, wysokość) jako obrazy Blendera."""
    Wd, Hd = 1024, 512; u = (np.arange(Wd) + 0.5) / Wd; v = ((np.arange(Hd) + 0.5) / Hd - 0.5) * 0.72
    U, Vv = np.meshgrid(u, v); av = np.abs(Vv); rng = np.random.default_rng(ziarno)
    w0 = np.interp(U, PROFIL_T, PROFIL_W) + 1e-4; rel = np.clip(av / w0, 0, 1.5)
    srod = np.exp(-(av / (w('nerw_szer', 0.008) * (0.9 + 0.9 * (1 - U)))) ** 2)   # nerw środkowy, cieńszy ku czubkowi
    # nerwy boczne: od nerwu ku brzegowi i do przodu (łuk), co 1/n_nerw długości
    s = U * n_nerw - (av ** 0.85) * n_nerw * kat
    d = np.abs((s + 0.5) % 1.0 - 0.5) / n_nerw   # odległość (w długościach liścia) od najbliższego nerwu
    bok = np.exp(-(d / (w('nerw_szer', 0.008) * (0.6 + 0.6 * (1 - rel)))) ** 2) * (rel < 0.92) * (U > 0.03) * (U < 0.9)
    # drobna sieć (siateczka) między nerwami: szum z kilku sinusów
    fi = rng.uniform(0, 6.3, 6); siec = 0.0
    for k, (fu, fv) in enumerate([(55, 23), (37, -51), (71, 64)]):
        siec = siec + np.abs(np.sin(U * fu + Vv * fv * 9 + fi[k]))
    siec = np.clip(1 - siec / 3, 0, 1) ** 6 * (rel < 0.9)
    nerwy = np.clip(np.maximum(srod, bok * 0.9) + 0.25 * siec, 0, 1)
    # pole między nerwami wypukłe: najwyżej w środku pola (d duże), niżej przy nerwach
    pole = np.clip(d * n_nerw * 2, 0, 1) ** 0.7 * np.clip(1 - rel, 0, 1) ** 0.3
    wys = 0.55 * pole - 0.6 * nerwy
    brzeg = np.clip((rel - 0.78) / 0.22, 0, 1) ** 1.5
    kol = (1 + w('nerw_jasn', 0.32) * nerwy) * (1 - w('pole_ciem', 0.25) + w('pole_ciem', 0.25) * pole) * (1 + w('brzeg_jasn', 0.22) * brzeg)
    ims = []
    for nazwa, a in (('nerwy_kol', kol / 1.6), ('nerwy_wys', np.clip(wys * 0.5 + 0.5, 0, 1))):
        im = bpy.data.images.new(nazwa, Wd, Hd, alpha=False, float_buffer=True)
        px = np.ones((Hd, Wd, 4), np.float32); px[..., 0] = px[..., 1] = px[..., 2] = a; im.pixels.foreach_set(px.ravel())
        # obraz z pikselami z numpy trzeba zapisać i wczytać z pliku (obraz „generated” Cycles renderuje jako czarny, także po pack())
        kat = os.path.join(A.out, '_nerwy'); os.makedirs(kat, exist_ok=True); pl = os.path.join(kat, nazwa + '.exr')
        im.filepath_raw = pl; im.file_format = 'OPEN_EXR'; im.save(); bpy.data.images.remove(im)
        im = bpy.data.images.load(pl); im.colorspace_settings.name = 'Non-Color'; ims.append(im)
    return ims


def mat_lisc(im_kol, im_wys):
    m = bpy.data.materials.new('pokrzywa_lisc')
    if not m.node_tree: m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = w('szorst', 0.48); b.inputs['Specular IOR Level'].default_value = w('polysk', 0.3)
    b.inputs['Sheen Weight'].default_value = w('sheen', 0.15)   # włoski parzące: lekki meszek na brzegu
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'kol'
    uvm = nt.nodes.new('ShaderNodeUVMap'); uvm.uv_map = 'UVMap'
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 1 / 0.72, 1.0); mp.inputs['Location'].default_value = (0.0, 0.5, 0.0)
    nt.links.new(uvm.outputs['UV'], mp.inputs['Vector'])
    tk = nt.nodes.new('ShaderNodeTexImage'); tk.image = im_kol; tk.extension = 'EXTEND'; nt.links.new(mp.outputs['Vector'], tk.inputs['Vector'])
    tw = nt.nodes.new('ShaderNodeTexImage'); tw.image = im_wys; tw.extension = 'EXTEND'; nt.links.new(mp.outputs['Vector'], tw.inputs['Vector'])
    mu = nt.nodes.new('ShaderNodeVectorMath'); mu.operation = 'MULTIPLY'; nt.links.new(at.outputs['Color'], mu.inputs[0])
    sk = nt.nodes.new('ShaderNodeVectorMath'); sk.operation = 'SCALE'; sk.inputs['Scale'].default_value = 1.6; nt.links.new(tk.outputs['Color'], sk.inputs[0]); nt.links.new(sk.outputs['Vector'], mu.inputs[1])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = w('relief', 0.6); bp.inputs['Distance'].default_value = 0.08
    sz = nt.nodes.new('ShaderNodeTexNoise'); sz.inputs['Scale'].default_value = w('szum_skala', 60.0); sz.inputs['Detail'].default_value = 3.0; sz.inputs['Roughness'].default_value = 0.55
    nt.links.new(uvm.outputs['UV'], sz.inputs['Vector'])
    dod = nt.nodes.new('ShaderNodeMath'); dod.operation = 'MULTIPLY_ADD'; dod.inputs[1].default_value = w('szum_wys', 0.35); nt.links.new(sz.outputs['Fac'], dod.inputs[0]); nt.links.new(tw.outputs['Color'], dod.inputs[2])
    nt.links.new(dod.outputs[0], bp.inputs['Height'])
    sj = nt.nodes.new('ShaderNodeMapRange'); sj.inputs['To Min'].default_value = 1 - w('szum_kol', 0.18); sj.inputs['To Max'].default_value = 1 + w('szum_kol', 0.18); nt.links.new(sz.outputs['Fac'], sj.inputs['Value'])
    mk = nt.nodes.new('ShaderNodeVectorMath'); mk.operation = 'SCALE'; nt.links.new(mu.outputs['Vector'], mk.inputs[0]); nt.links.new(sj.outputs['Result'], mk.inputs['Scale'])
    ns = nt.nodes.new('ShaderNodeHueSaturation'); ns.inputs['Saturation'].default_value = w('nasyc', 1.0); nt.links.new(mk.outputs['Vector'], ns.inputs['Color'])
    nt.links.new(ns.outputs['Color'], b.inputs['Base Color'])
    if WAR.get('dbg') != 'bez_bump': nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 1.15; hs.inputs['Value'].default_value = 1.0
    nt.links.new(mu.outputs['Vector'], hs.inputs['Color']); nt.links.new(hs.outputs['Color'], tr.inputs['Color'])
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = w('przeswit', 0.25)
    nt.links.new(b.outputs['BSDF'], mx.inputs[1]); nt.links.new(tr.outputs['BSDF'], mx.inputs[2])
    nt.links.new(mx.outputs['Shader'], nt.nodes['Material Output'].inputs['Surface'])
    return m


def mat_lodyga():
    m = bpy.data.materials.new('pokrzywa_lodyga')
    if not m.node_tree: m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.55; b.inputs['Sheen Weight'].default_value = 0.3
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'kol'; nt.links.new(at.outputs['Color'], b.inputs['Base Color'])
    return m


def siatka(nazwa, V, F, m, UV=None, kol=None, gladko=True):
    me = bpy.data.meshes.new(nazwa); me.from_pydata(np.asarray(V).tolist(), [], np.asarray(F).tolist()); me.update()
    if UV is not None:
        uv = me.uv_layers.new(name='UVMap'); lo = np.zeros(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', lo)
        uv.data.foreach_set('uv', np.asarray(UV)[lo].astype(np.float32).ravel())
    if kol is not None:
        at = me.attributes.new('kol', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.hstack([np.clip(kol, 0, 1), np.ones((len(kol), 1))]).astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', np.full(len(me.polygons), gladko, bool))
    o = bpy.data.objects.new(nazwa, me); bpy.context.scene.collection.objects.link(o); o.data.materials.append(m); return o


# ---------- kępa ----------
def obw_r(P, H):
    """Punkty P (…, 3) → promień w rzucie kamery (z boku, uniesienie el) jako ułamek dozwolonego promienia obwiedni wzoru w tym kierunku (> 1: poza)."""
    u = math.radians(w('el', 8.0)); R = np.array(OBW_R); k = int(w('obw_wygl', 1))
    if k: R = np.array([R[max(0, i - k):i + k + 1].max() for i in range(len(R))])
    x = P[..., 0]; zz = P[..., 2] * math.cos(u) + P[..., 1] * math.sin(u); th = np.degrees(np.arctan2(x, zz)); r = np.hypot(x, zz) / (H * w('obw_h', 1.0))
    q = r / np.maximum(np.interp(th, OBW_K, R, left=0.0, right=0.0) * w('obw_zapas', 1.0), 0.003)   # pod poziomem kotwicy nic (P3)
    dm = w('dol_marg', 0.03) * H   # tuż nad ziemią tylko nasady pędów (najniższe piksele pod kotwicą: P3), liście wyżej
    return np.where((zz < dm) & (np.abs(x) > 0.08 * H), np.maximum(q, 1 + (dm - zz) / dm * 3), q)


def kepa():
    rng = np.random.default_rng(int(w('ziarno', 7)))
    H = w('H', 40.0); n_ped = int(w('pedy', 9)); n_zab = int(w('zeby', 11))
    Vt, Ft, UVt, Bt = lisc_szablon(n_zab, w('amp', 0.05), w('fold', 0.32), w('curl', 0.05)); nvt = len(Vt)
    PAL = [lin('#' + h) for h in WAR.get('pal', '6c9e2a|5e9224|78aa30|649a28|548a20').split('|')]
    MLODY = lin('#' + WAR.get('mlody', 'a8cc4a')); GLAB = lin('#' + WAR.get('glab', '28461a'))
    LO, LA, LN, LS, LK, LM = [], [], [], [], [], []   # liście: początek, oś, normalna, skala (dł.), kolor, młodość (0–1)
    LV = []   # łodygi: łamane (punkty, promień)
    # pędy: nasady w wąskim kole, kierunek w wachlarz; środkowe najwyższe (kopuła), boczne niżej i bardziej odchylone
    sp = np.linspace(-1, 1, n_ped); sp = np.sign(sp) * np.abs(sp) ** w('skupienie', 1.3) + rng.uniform(-0.06, 0.06, n_ped); rng.shuffle(sp)
    for i in range(n_ped):
        s = sp[i]; g = rng.uniform(-1, 1)   # s: strona (−1 lewo … 1 prawo), g: głębia (przód/tył)
        p0 = np.array([s * w('nasada', 1.2), g * 2.0, 0.0]); p0[2] = max(0.0, -p0[1] * math.tan(math.radians(w('el', 8.0)))) + w('r_lod', 0.42) * w('unies', 0.3)   # nasada z przodu lekko wyżej: w rzucie kamery nic pod kotwicą (P3)
        wys = H * (w('wys_srodek', 0.93) - w('wys_bok', 0.30) * abs(s) ** 1.6) * rng.uniform(0.94, 1.04)
        roz = w('rozchyl', 0.42) * s + rng.normal() * 0.05   # odchylenie od pionu (tangens)
        kier = nrm(np.array([roz, g * 0.12, 1.0])); n_seg = 12
        pts = []
        for k in range(n_seg + 1):
            f = k / n_seg; luk = w('luk', 0.18) * s * f * f   # boczne pędy łukiem na zewnątrz
            pts.append(p0 + kier * wys * f / kier[2] + np.array([luk * wys * 0.35, 0, 0]))
        pts = np.array(pts)
        if w('obw', 1) > 0:   # pęd mieści się w obwiedni wzoru (z zapasem na liście i pąk na szczycie)
            q = (obw_r(pts[None], H) / w('obw_ped', 0.85)).max()
            if q > 1: pts = p0 + (pts - p0) / q
        LV.append((pts, w('r_lod', 0.42)))
        # węzły z parami liści (od ok. 14% wysokości); kąt pary nakrzyżległy
        n_wez = int(w('wezly', 7)); fi0 = rng.uniform(0, math.pi)
        for j in range(n_wez):
            f = w('od', 0.16) + (1 - w('od', 0.16) - 0.06) * (j / (n_wez - 1)) ** w('wez_pot', 0.85)
            q = f * n_seg; k0 = min(n_seg - 1, int(q)); p = pts[k0] + (pts[k0 + 1] - pts[k0]) * (q - k0)
            t = nrm(pts[min(n_seg, int(f * n_seg) + 1)] - pts[max(0, int(f * n_seg) - 1)])
            fi = fi0 + j * math.pi / 2 + rng.normal() * 0.15
            fz = p[2] / H   # wysokość węzła w kępie (0 ziemia … 1 szczyt): liście największe w połowie, małe u dołu i u góry
            dl = H * w('lisc_dl', 0.31) * (1 - w('maleje', 0.62) * f ** 1.6) * min(1.0, w('dol_min', 0.55) + (1 - w('dol_min', 0.55)) * fz / w('dol_do', 0.3)) * rng.uniform(0.88, 1.1)
            mlod = np.clip((f - 0.62) / 0.38, 0, 1)
            for zn in (1, -1):
                az = np.array([math.cos(fi) * zn, math.sin(fi) * zn, 0.0])
                ow = nrm(np.array([p[0] + az[0] * 2.0, 0.35 * p[1], 0.0]) + 1e-6)   # na zewnątrz kępy (głównie w bok): liście promieniście jak na wzorze
                az = nrm(az + ow * w('na_zew', 0.8))
                if az[1] > w('tyl_max', 0.5): az = nrm(az * np.array([1, 0.4, 1]) + np.array([0, -0.2, 0]))   # liście skierowane do tyłu: na boki (zza kępy wystają końce)
                el = math.radians(w('el_dol', -12) + (w('el_gora', 55) - w('el_dol', -12)) * fz ** w('el_pot', 1.2) + rng.normal() * 8)
                ax = nrm(az * math.cos(el) + GORA * math.sin(el))
                # blaszka zwrócona do widza i ku górze (jak na wzorze: wierzch liści widoczny)
                no0 = nrm(GORA * w('n_gora', 0.55) + KU_WIDZOWI * w('n_widz', 0.75) + SLONCE * 0.15 + rng.normal(size=3) * w('n_los', 0.3))
                no = no0 - ax * np.dot(no0, ax)
                if np.linalg.norm(no) < 1e-3: no = np.cross(ax, np.array([1.0, 0, 0]))
                no = nrm(no)
                LO.append(p + ax * dl * 0.06 + t * 0.2); LA.append(ax); LN.append(no); LS.append(dl * rng.uniform(0.93, 1.07))
                LK.append(PAL[rng.integers(len(PAL))] * rng.uniform(0.88, 1.12)); LM.append(mlod)
        # pąk na szczycie: drobne młode listki w górę
        top = pts[-1]; tt = nrm(pts[-1] - pts[-3])
        for q in range(int(w('pak', 6))):
            a = rng.uniform(0, math.tau); ax = nrm(tt * 1.0 + np.array([math.cos(a), math.sin(a) * 0.5, 0]) * rng.uniform(0.25, 0.6))
            no = nrm(KU_WIDZOWI + GORA * 0.3 + rng.normal(size=3) * 0.3); no = nrm(no - ax * np.dot(no, ax))
            LO.append(top - tt * rng.uniform(0, 1.2)); LA.append(ax); LN.append(no); LS.append(H * w('pak_dl', 0.075) * rng.uniform(0.7, 1.2))
            LK.append(PAL[rng.integers(len(PAL))]); LM.append(1.0)
    # spódnica: kilka dużych liści tuż nad ziemią, z przodu i po bokach, w dół i do widza (zasłaniają nasady pędów jak na wzorze)
    for q in range(int(w('spodnica', 0))):
        a = -math.pi / 2 + (q / max(1, int(w('spodnica', 0)) - 1) - 0.5) * math.radians(w('spod_kat', 150)) + rng.normal() * 0.1   # kierunek w poziomie (−π/2 = do widza)
        az = np.array([math.cos(a), math.sin(a), 0.0]); p = np.array([az[0] * 1.0, az[1] * 1.0, H * rng.uniform(w('spod_z0', 0.12), w('spod_z1', 0.2))])
        ax = nrm(az * math.cos(math.radians(w('spod_el', -5))) + GORA * math.sin(math.radians(w('spod_el', -5))))
        no = nrm(GORA * 0.6 + KU_WIDZOWI * 0.8 + rng.normal(size=3) * 0.3); no = nrm(no - ax * np.dot(no, ax))
        LO.append(p); LA.append(ax); LN.append(no); LS.append(H * w('spod_dl', 0.3) * rng.uniform(0.9, 1.1)); LK.append(PAL[rng.integers(len(PAL))] * 0.9); LM.append(0.0)
    LO, LA, LN, LS, LM = map(np.array, (LO, LA, LN, LS, LM)); LK = np.array(LK)
    BY = np.cross(LN, LA); nl = len(LO)
    loc = Vt[None] * LS[:, None, None]
    V = LO[:, None, :] + loc[..., 0:1] * LA[:, None, :] + loc[..., 1:2] * BY[:, None, :] + loc[..., 2:3] * LN[:, None, :]
    V = V - GORA * (w('wyg', 0.22) * LS[:, None] * Vt[None, :, 0] ** 2 * (1 - 0.6 * np.clip(LA[:, 2:3], 0, 1)))[..., None]   # czubek liścia w dół (poziome i opadające bardziej niż wzniesione)
    if w('obw', 1) > 0:   # liście wystające poza obwiednię wzoru (w rzucie kamery) skracane względem nasady liścia
        for _ in range(3):
            q = obw_r(V, H).max(1); kk = np.where(q > 1, 1 / q, 1.0); V = LO[:, None, :] + (V - LO[:, None, :]) * kk[:, None, None]; LS = LS * kk
    # kolor: barwa liścia, młode jaśniejsze i żółtsze, w głębi kępy (blisko osi i z tyłu) ciemniej
    c = LK + (MLODY - LK) * (LM[:, None] * w('mlody_sila', 0.75))
    srod = np.array([0.0, 0.0, H * 0.45]); rr = np.linalg.norm((LO - srod) * np.array([1 / (H * 0.62), 1 / (H * 0.45), 1 / (H * 0.5)]), axis=1)
    glab = np.clip((0.8 - rr) / 0.8, 0, 1) * w('glab_sila', 0.55) + np.clip(LO[:, 1] / 6, 0, 1) * 0.25
    c = c + (GLAB - c) * np.clip(glab, 0, 0.85)[:, None]
    C = np.repeat(c, nvt, axis=0)
    F = (Ft[None] + (np.arange(nl) * nvt)[:, None, None]).reshape(-1, 4)
    UV = np.tile(UVt, (nl, 1))
    im_k, im_w = obraz_nerwow(int(w('nerwy', 7)), w('nerw_kat', 1.5), 3)
    siatka('liscie', V.reshape(-1, 3), F, mat_lisc(im_k, im_w), UV=UV, kol=C)
    # łodygi: rury czworokątne (4 boki), zielone, u dołu z fioletowym odcieniem
    VV, FF, CC = [], [], []; zielen, fiolet = lin('#' + WAR.get('lod_kol', '5a8a2a')), lin('#' + WAR.get('lod_dol', '3e5a1e'))
    for pts, r in LV:
        base = len(VV); n = len(pts)
        for k, p in enumerate(pts):
            t = nrm(pts[min(n - 1, k + 1)] - pts[max(0, k - 1)]); a = nrm(np.cross(t, np.array([0, 1.0, 0]))); b = np.cross(t, a); rk = r * (1 - 0.55 * k / (n - 1))
            for q in range(4):
                fi = q * math.pi / 2 + math.pi / 4; VV.append(p + (a * math.cos(fi) + b * math.sin(fi)) * rk)
                CC.append(fiolet + (zielen - fiolet) * min(1.0, k / (n * 0.3)))
        for k in range(n - 1):
            for q in range(4): FF.append([base + k * 4 + q, base + k * 4 + (q + 1) % 4, base + (k + 1) * 4 + (q + 1) % 4, base + (k + 1) * 4 + q])
    siatka('lodygi', np.array(VV), np.array(FF), mat_lodyga(), kol=np.array(CC))
    print(f'POKRZYWA: pędów {n_ped}, liści {nl}, wierzchołków liści {len(V.reshape(-1, 3))}')
    return np.concatenate([V.reshape(-1, 3), np.array(VV)])


def main1():
    ST.scena(A); s = bpy.context.scene
    s.cycles.max_bounces = 8; s.cycles.transparent_max_bounces = 8; s.render.threads = int(w('watki', 2))
    s.cycles.filter_width = w('filtr', 0.75)
    s.cycles.use_denoising = w('odszum', 1) > 0
    if 'probki' in WAR: s.cycles.samples = int(w('probki', 64))
    pts = kepa()
    ST.swiatla(w('sw', 1.25))
    s.world.node_tree.nodes['Background'].inputs[1].default_value = w('nieb', 0.55)
    s.view_settings.exposure = w('eks', 0.0)
    x0, x1 = pts[:, 0].min(), pts[:, 0].max(); z1 = pts[:, 2].max(); z0 = min(-0.5, pts[:, 2].min())
    u = math.radians(w('el', 8.0)); px = w('px', 3.7)
    ST._kamera(((x0 + x1) / 2, 0, (z0 + z1) / 2), (0, math.cos(u), -math.sin(u)), (x1 - x0) * 1.03, (z1 - z0) * 1.03, px, A, ogniskowa=w('ogn', 70))
    if A.tlo: ST.cien_pod(80, 40)
    ST.render(A, 'r_pokrzywy', kotwica=(0, 0, 0), px=px)


# ustawienia sprite'a w grze (etap A, 17.11: 23 rundy strojenia na bramce partii 1, wariant p22/v0); --wariant nadpisuje pojedyncze klucze
DOMYSLNE = ('pak=3,luk=0.3,na_zew=1.0,amp=0.08,zeby=8,skupienie=1.6,dol_min=0.7,wys_srodek=0.97,wys_bok=0.25,maleje=0.45,el_gora=40,od=0.05,el_dol=-25,'
            'relief=1.2,lisc_dl=0.32,pedy=15,wezly=6,szum_wys=0.6,obw_ped=0.92,pak_dl=0.1,filtr=0.5,nieb=0.15,glab_sila=1.4,mlody_sila=0.2,brzeg_jasn=0.8,'
            'nerw_szer=0.011,n_los=0.6,fold=0.5,szum_kol=0.4,szum_skala=150,sw=1.15,pal=7cb80a|70ac08|86c010|78b40a|6aa806,glab=2c4010,nasyc=1.3,sheen=0,'
            'polysk=0.35,odszum=0,probki=64,lod_dol=24360e,lod_kol=5a8a22,nerw_jasn=1.5,pole_ciem=0.5,rozchyl=0.7,spodnica=6')
# bez odszumiania: odszumianie (OIDN) zmywało rysunek nerwów i pofałdowania (bramka F1 w przybliżeniu 0,49 → 0,77 bez niego, 64 próbki)


def ustaw(wr):
    WAR.clear(); WAR.update(dict((p.split('=') + [''])[:2] for p in DOMYSLNE.split(',') if p)); WAR.update(dict((p.split('=') + [''])[:2] for p in wr.split(',') if p))


def main():
    if ';' in A.wariant:   # kilka wariantów w jednym procesie Blendera: --wariant 'a=1;a=2' → <out>/v0, <out>/v1 …
        baza = A.out
        for k, wr in enumerate(A.wariant.split(';')):
            ustaw(wr); A.out = os.path.join(baza, 'v%d' % k); os.makedirs(A.out, exist_ok=True)
            open(os.path.join(A.out, 'wariant.txt'), 'w').write(wr + '\n'); main1()
        return
    ustaw(A.wariant); main1()


main()
