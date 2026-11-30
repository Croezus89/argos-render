# -*- coding: utf-8 -*-
"""„Zestaw Seed”: KWIAT PAPROCI (kwitnąca paproć, 18.11.2026; karta `studio/krytyk/seed-pilot/paproc-kwitnaca-KARTA.md`, sekcje 4–5).
Krzak to wspólny `r_paproc` (zestaw/pierzasty.py); tu dwa sprite'y na tej samej kotwicy (nasada szypułki kwiatu, 0,344 h nad nasadą paproci):
  r_kwiat_paproci      opalizująca lilia: 6 płatków (3 zewnętrzne, 3 wewnętrzne) w lejek, końce wywinięte na zewnątrz i w dół; złota gardziel,
                       5 długich + 2 krótkie pręciki ze świecącymi końcami (emisja); 7 pąków z liliowymi czubkami; 2–4 ciemnozielone liście lilii;
  r_kwiat_paproci_pak  stan po kwitnieniu: wrzecionowaty pąk 0,22 h × 0,07 h (zielonożółty, liliowy czubek, dwie działki) + 2–3 małe pąki.
Liczby z wzoru 13.11 (karta, sekcja 5; obraz z generatora to tylko wzór, w plikach gry nie ma z niego ani piksela). Bez tekstur: kolor w wierzchołkach.
Jednostki: H = wysokość kępy paproci (37 j., jak pierzasty.py); x w prawo, z w górę od kotwicy kwiatu; kamera z przodu, lekko z góry.
Parametry na zewnątrz jak w pierzasty.py: DOMYSLNE ← --ustawienia <json> ← --wariant k=v; --warianty <plik> (wiersz „nazwa<TAB>k=v,…”) → <out>/<nazwa>/.
Użycie: $BLENDER -b -t 2 -P gry/gra8/seed/blender/zestaw/kwiat_paproci.py -- --out <kat> [--ustawienia <json>] [--wariant tryb=pak]
  (tryb=oba: kwiat i pąk w jednym przebiegu; tryb=kwiat: sam kwiat, strojenie)
Bramka: python3 -I studio/krytyk/seed-pilot/rosliny-partia1/bramka.py paproc_kw <kat z r_paproc i r_kwiat_paproci> --out <wyniki> --etap A
"""
import bpy, math, os, sys, json, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import studio as ST

_argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
EXTRA = {}
for k in ('--ustawienia', '--warianty'):
    if k in _argv:
        i = _argv.index(k); EXTRA[k] = _argv[i + 1]; del _argv[i:i + 2]
sys.argv = sys.argv[:sys.argv.index('--') + 1] + _argv if '--' in sys.argv else sys.argv
A = ST.argumenty()
WAR = {}

DOMYSLNE = dict(
    tryb='oba', H=37.0, el=8.0, px=8.0, probki=48, odszum=1, filtr=0.75, ogn=70, ziarno=3,
    # kwiat (ułamki H, względem kotwicy kwiatu = nasada szypułki 0,34 H nad nasadą paproci)
    kx=0.09, kz_dno=0.17, pl_dl=0.40, pl_szer=0.5, pl_kat0=35, pl_kat1=140, pl_pot=1.8, pl_wew=0.9, pl_obrot=15, pl_miska=0.25,
    pochyl=28, kz_skala=1.0,
    precik_dl=0.40, precik_rozrzut=0.18, precik_kula=0.012, precik_em=1.5, gardziel_em=0.6,
    # barwy (sRGB) płatka: złota gardziel → biel → fiolet ku końcom i brzegom
    kol_zloto='f2c95a', kol_biel='f4eef6', kol_fiolet='a678c8', kol_fiolet2='8d5fbf', zloto_do=0.22, biel_do=0.5, brzeg_fiolet=0.55,
    opal=0.35, opal_kol='b9c8ff', przeswit=0.25, szorst=0.35,
    # pąki i liście
    paki=7, pak_dl=0.075, pak_szer=0.032, pak_kol='b9cf55', pak_czub='b58ad6', lisc_n=3, lisc_dl=0.26, lisc_kol='2f5a12',
    # pąk po kwitnieniu (r_kwiat_paproci_pak)
    pp_dl=0.22, pp_szer=0.07, pp_male=3,
    sw=1.15, nieb=0.45, eks=0.0,
)


def w(k): return float(WAR.get(k, DOMYSLNE[k]))


def s(k): return str(WAR.get(k, DOMYSLNE[k]))


def nrm(v):
    v = np.asarray(v, float); n = np.linalg.norm(v, axis=-1, keepdims=True); return v / np.maximum(n, 1e-9)


def lin(h): return np.array(ST.srgb('#' + h.lstrip('#'))[:3])


def obrot_x(P, a):   # obrót wokół osi X (pochylenie kwiatu ku widzowi: góra osi w −Y)
    c, sn = math.cos(a), math.sin(a); R = np.array([[1, 0, 0], [0, c, -sn], [0, sn, c]]); return P @ R.T


MESZE = []   # (nazwa, V, F, kolor, emisja)


def dodaj(nazwa, V, F, kol, em=None):
    MESZE.append((nazwa, np.asarray(V, float), np.asarray(F, int), np.asarray(kol, float), None if em is None else np.asarray(em, float)))


def rura(P, r, kol, n=6, em=None):
    V, F, C, E = [], [], [], []; T = nrm(np.gradient(P, axis=0)); b0 = 0
    for k in range(len(P)):
        a = nrm(np.cross(T[k], np.array([0.31, 0.17, 1.0]))); b = np.cross(T[k], a); rk = r[k] if np.ndim(r) else r
        for q in range(n): fi = q * math.tau / n; V.append(P[k] + (a * math.cos(fi) + b * math.sin(fi)) * rk); C.append(kol[k] if np.ndim(kol) == 2 else kol); E.append(0.0 if em is None else em)
    for k in range(len(P) - 1):
        for q in range(n): F.append([k * n + q, k * n + (q + 1) % n, (k + 1) * n + (q + 1) % n, (k + 1) * n + q])
    return V, F, C, E


def kula(c, r, kol, em, n=8):
    V, F = [], []
    for i in range(n + 1):
        th = math.pi * i / n
        for j in range(n): fi = math.tau * j / n; V.append(c + r * np.array([math.sin(th) * math.cos(fi), math.sin(th) * math.sin(fi), math.cos(th)]))
    for i in range(n):
        for j in range(n): F.append([i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j])
    return V, F, [kol] * len(V), [em] * len(V)


def wrzeciono(p0, os_, dl, sz, kol_d, kol_g, czub, n_l=14, n_o=8, dzialki=True):
    """Pąk: wrzecionowaty, ostry czubek; dolne (1 − czub) zielonożółte, górny czub liliowy."""
    os_ = nrm(os_); a = nrm(np.cross(os_, np.array([0.2, 0.9, 0.1]))); b = np.cross(os_, a); V, F, C = [], [], []
    for i in range(n_l + 1):
        t = i / n_l; r = sz / 2 * math.sin(math.pi * min(1.0, t * 1.08)) ** 0.75 * (1 - 0.15 * t)
        kol = kol_d if t < 1 - czub else kol_d + (kol_g - kol_d) * min(1.0, (t - (1 - czub)) / (czub * 0.5))
        for j in range(n_o): fi = math.tau * j / n_o; V.append(p0 + os_ * dl * t + (a * math.cos(fi) + b * math.sin(fi)) * r); C.append(kol)
    for i in range(n_l):
        for j in range(n_o): F.append([i * n_o + j, i * n_o + (j + 1) % n_o, (i + 1) * n_o + (j + 1) % n_o, (i + 1) * n_o + j])
    if dzialki:   # dwie działki u nasady
        for sg in (1, -1):
            b0 = len(V); d = nrm(os_ + a * sg * 0.9)
            for i in range(5):
                t = i / 4; ww = sz * 0.28 * math.sin(math.pi * min(1, t * 1.1 + 0.05))
                c = p0 + d * dl * 0.42 * t + os_ * dl * 0.05; V += [c - b * ww, c + b * ww]; C += [kol_d * 0.8] * 2
            for i in range(4): F.append([b0 + 2 * i, b0 + 2 * i + 1, b0 + 2 * i + 3, b0 + 2 * i + 2])
    return V, F, C


def lisc_lilii(p0, kier, dl, kol):
    kier = nrm(kier); bok = nrm(np.cross(kier, np.array([0, -1.0, 0.25]))); V, F, C = [], [], []
    for i in range(9):
        t = i / 8; ww = dl * 0.12 * math.sin(math.pi * min(1, t * 1.05 + 0.04)) ** 0.8
        c = p0 + kier * dl * t - np.array([0, 0, 1.0]) * dl * 0.25 * t * t
        V += [c - bok * ww, c + bok * ww]; C += [kol * (0.75 + 0.4 * t)] * 2
    for i in range(8): F.append([2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2])
    return V, F, C


def platek(H, fi, wew, zloto, biel, fiolet, fiolet2):
    """Płatek w lejek: oś kwiatu +Z, nasada na pierścieniu dna lejka, kąt od osi rośnie ku końcowi (wywinięcie na zewnątrz i w dół)."""
    L = w('pl_dl') * H * (w('pl_wew') if wew else 1.0); W = w('pl_szer') * L * (0.85 if wew else 1.0); n_s, n_v = 16, 9
    rad = np.array([math.cos(fi), math.sin(fi), 0.0]); bok = np.array([-math.sin(fi), math.cos(fi), 0.0])
    p = np.array([0.0, 0, 0]) + rad * 0.02 * H; pts = [p.copy()]
    for i in range(1, n_s + 1):
        t = i / n_s; th = math.radians(w('pl_kat0') + (w('pl_kat1') - w('pl_kat0')) * t ** w('pl_pot'))
        d = np.array([0, 0, 1.0]) * math.cos(th) + rad * math.sin(th); p = p + d * L / n_s; pts.append(p.copy())
    pts = np.array(pts); T = nrm(np.gradient(pts, axis=0)); V, C = [], []
    for i in range(n_s + 1):
        t = i / n_s; ww = W / 2 * (math.sin(math.pi * min(1.0, 0.12 + t * 0.95)) ** 0.7) * (0.35 + 0.65 * min(1.0, t / 0.35))
        nn = nrm(np.cross(bok, T[i]))   # normalna płatka (do wnętrza lejka)
        for j in range(n_v):
            v = -1 + 2 * j / (n_v - 1); pp = pts[i] + bok * v * ww + nn * w('pl_miska') * ww * (v * v - 0.3)   # miska: brzegi płatka do środka
            # barwa: złota gardziel → biel → fiolet ku końcowi i brzegom
            if t < zloto_do(): c = zloto
            elif t < biel_do(): c = zloto + (biel - zloto) * min(1, (t - zloto_do()) / 0.08)
            else: c = biel + (fiolet - biel) * min(1.0, (t - biel_do()) / 0.25)
            fb = w('brzeg_fiolet') * max(0.0, abs(v) - 0.45) / 0.55 * min(1.0, t / 0.3); c = c + (fiolet2 - c) * fb
            V.append(pp); C.append(c)
    F = [[i * n_v + j, (i + 1) * n_v + j, (i + 1) * n_v + j + 1, i * n_v + j + 1] for i in range(n_s) for j in range(n_v - 1)]
    em = [w('gardziel_em') * max(0.0, 1 - (i // n_v) / n_s / zloto_do()) for i in range(len(V))]
    return V, F, C, em


def zloto_do(): return w('zloto_do')


def biel_do(): return w('biel_do')


def kwiat(H, rng):
    zl, bi, fio, fio2 = lin(s('kol_zloto')), lin(s('kol_biel')), lin(s('kol_fiolet')), lin(s('kol_fiolet2'))
    dno = np.array([w('kx') * H, 0.0, w('kz_dno') * H]); a = -math.radians(w('pochyl'))   # oś kwiatu pochylona ku widzowi (otwarta gardziel)
    sk = w('kz_skala')
    for i in range(6):
        fi = math.radians(90 + w('pl_obrot') + i * 60) + rng.normal() * 0.05
        V, F, C, E = platek(H * sk, fi, i % 2 == 1, zl, bi, fio, fio2)
        dodaj(f'platek{i}', obrot_x(np.array(V), a) + dno, F, C, E)
    # pręciki: z gardzieli w górę, końce kule ze świeceniem
    for i in range(7):
        dl = w('precik_dl') * H * sk * (1.0 if i < 5 else 0.6) * rng.uniform(0.92, 1.05); ang = (i - 2) / 2.5 * w('precik_rozrzut') if i < 5 else rng.uniform(-1, 1) * 0.25
        n = 10; t = np.linspace(0, 1, n)[:, None]
        P = np.hstack([np.sin(ang) * dl * t + 0.03 * dl * np.sin(t * 3), 0 * t, dl * t * np.cos(ang)])
        P = obrot_x(P, a * 0.6) + dno + np.array([0, 0, 0.03 * H])
        V, F, C, E = rura(P, 0.004 * H, zl * 1.05, 5); dodaj(f'precik{i}', V, F, C, E)
        V, F, C, E = kula(P[-1], w('precik_kula') * H, zl * 1.1, w('precik_em')); dodaj(f'pylnik{i}', V, F, C, E)
    # szypułka: od kotwicy do dna lejka
    P = np.array([[0, 0, 0], [0.02 * H, 0, 0.06 * H], [dno[0] * 0.9, 0, dno[2] * 0.75], dno])
    V, F, C, E = rura(P, 0.012 * H, lin('5f8a1e')); dodaj('szypulka', V, F, C, E)
    # pąki (karta: x, y nad nasadą paproci → z nad kotwicą kwiatu = y − 0,34)
    POZ = [(-0.22, 0.79), (-0.16, 0.69), (-0.22, 0.64), (-0.08, 0.60), (0.21, 0.65), (0.28, 0.63), (0.40, 0.77)]
    for i, (x, y) in enumerate(POZ[:int(w('paki'))]):
        top = np.array([x * H, -0.03 * H, (y - 0.34) * H]); dl = w('pak_dl') * H * rng.uniform(0.9, 1.15)
        os_ = nrm(np.array([x * 0.6 + rng.normal() * 0.1, -0.15, 1.0])); p0 = top - os_ * dl * 0.5
        V, F, C = wrzeciono(p0, os_, dl, w('pak_szer') * H, lin(s('pak_kol')), lin(s('pak_czub')), 0.35); dodaj(f'pak{i}', V, F, C)
        Pq = np.array([p0, p0 + (dno * 0.6 - p0) * 0.5 + np.array([0, 0, -0.02 * H]), dno * 0.55])   # krótka szypułka pąka do łodygi
        V, F, C, E = rura(Pq, 0.004 * H, lin('6f9a26'), 4); dodaj(f'pak_szyp{i}', V, F, C, E)
    for i in range(int(w('lisc_n'))):   # liście lilii: lancetowate, ciemne, pod kwiatem
        sg = -1 if i % 2 == 0 else 1; p0 = np.array([0.01 * H, -0.01 * H, (0.05 + 0.04 * i) * H])
        V, F, C = lisc_lilii(p0, np.array([sg * 0.8, -0.3, 0.9 - 0.15 * i]), w('lisc_dl') * H * rng.uniform(0.85, 1.1), lin(s('lisc_kol'))); dodaj(f'lisc{i}', V, F, C)


def pak_po(H, rng):
    """Stan po kwitnieniu: duży wrzecionowaty pąk na kotwicy kwiatu + 2–3 małe obok."""
    kd, kg = lin(s('pak_kol')), lin(s('pak_czub'))
    dl = w('pp_dl') * H; V, F, C = wrzeciono(np.array([0.0, 0, 0.02 * H]), np.array([0.05, -0.1, 1.0]), dl, w('pp_szer') * H, kd, kg, 0.35); dodaj('pak_duzy', V, F, C)
    for i in range(int(w('pp_male'))):
        sg = -1 if i % 2 == 0 else 1; p0 = np.array([sg * (0.05 + 0.03 * i) * H, -0.02 * H, (0.02 + 0.03 * i) * H])
        V, F, C = wrzeciono(p0, np.array([sg * 0.45, -0.1, 1.0]), dl * 0.38, w('pp_szer') * H * 0.5, kd, kg, 0.35, dzialki=False); dodaj(f'pak_maly{i}', V, F, C)
    for i in range(2):
        sg = -1 if i == 0 else 1; V, F, C = lisc_lilii(np.array([0.0, -0.01 * H, 0.02 * H]), np.array([sg * 0.9, -0.3, 0.6]), w('lisc_dl') * H * 0.7, lin(s('lisc_kol'))); dodaj(f'pp_lisc{i}', V, F, C)


def material():
    m = bpy.data.materials.new('kwiat')
    if not m.node_tree: m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = w('szorst')
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'kol'; nt.links.new(at.outputs['Color'], b.inputs['Base Color'])
    ae = nt.nodes.new('ShaderNodeAttribute'); ae.attribute_name = 'em'
    nt.links.new(at.outputs['Color'], b.inputs['Emission Color']); nt.links.new(ae.outputs['Fac'], b.inputs['Emission Strength'])
    b.inputs['Sheen Weight'].default_value = w('opal'); b.inputs['Sheen Tint'].default_value = (*lin(s('opal_kol')), 1.0)   # opalizacja: chłodny połysk pod kątem
    tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); nt.links.new(at.outputs['Color'], tr.inputs['Color'])
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = w('przeswit')
    nt.links.new(b.outputs['BSDF'], mx.inputs[1]); nt.links.new(tr.outputs['BSDF'], mx.inputs[2]); nt.links.new(mx.outputs['Shader'], nt.nodes['Material Output'].inputs['Surface'])
    return m


def zbuduj():
    m = material(); allV = []
    for nazwa, V, F, C, E in MESZE:
        me = bpy.data.meshes.new(nazwa); me.from_pydata(V.tolist(), [], F.tolist()); me.update()
        at = me.attributes.new('kol', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.hstack([np.clip(C, 0, 1), np.ones((len(C), 1))]).astype(np.float32).ravel())
        ae = me.attributes.new('em', 'FLOAT', 'POINT'); ae.data.foreach_set('value', (np.zeros(len(V)) if E is None else E).astype(np.float32))
        me.polygons.foreach_set('use_smooth', np.full(len(me.polygons), True, bool))
        o = bpy.data.objects.new(nazwa, me); bpy.context.scene.collection.objects.link(o); o.data.materials.append(m); allV.append(V)
    return np.concatenate(allV)


def render1(klucz, budowa):
    t0 = time.time(); MESZE.clear()
    ST.scena(A); sc = bpy.context.scene   # wątki: -t z wiersza poleceń (lokalnie 2, Actions 0 = wszystkie rdzenie)
    sc.cycles.filter_width = w('filtr'); sc.cycles.use_denoising = w('odszum') > 0; sc.cycles.samples = int(w('probki'))
    budowa(w('H'), np.random.default_rng(int(w('ziarno')))); pts = zbuduj()
    ST.swiatla(w('sw')); sc.world.node_tree.nodes['Background'].inputs[1].default_value = w('nieb'); sc.view_settings.exposure = w('eks')
    x0, x1 = pts[:, 0].min(), pts[:, 0].max(); z1 = pts[:, 2].max(); z0 = min(-0.3, pts[:, 2].min())
    u = math.radians(w('el')); px = w('px')
    ST._kamera(((x0 + x1) / 2, 0, (z0 + z1) / 2), (0, math.cos(u), -math.sin(u)), (x1 - x0) * 1.03, (z1 - z0) * 1.03, px, A, ogniskowa=w('ogn'))
    ST.render(A, klucz, kotwica=(0, 0, 0), px=px); print(f'CZAS {klucz} {time.time() - t0:.1f} s')


def main1():
    if s('tryb') in ('oba', 'kwiat'): render1('r_kwiat_paproci', kwiat)
    if s('tryb') in ('oba', 'pak'): render1('r_kwiat_paproci_pak', pak_po)


def ustaw(wr):
    WAR.clear()
    if EXTRA.get('--ustawienia'): WAR.update(json.load(open(EXTRA['--ustawienia'])))
    if wr.strip().startswith('{'): WAR.update({k: v for k, v in json.loads(wr).items() if not k.startswith('_')})   # --wariant '<json>' (maszyny Actions, strojenie.py)
    else: WAR.update(dict((p.split('=') + [''])[:2] for p in wr.split(',') if p))


def main():
    if EXTRA.get('--warianty'):
        baza = A.out
        for wiersz in open(EXTRA['--warianty']).read().splitlines():
            if not wiersz.strip(): continue
            nazwa, wr = (wiersz.split('\t') + [''])[:2]
            ustaw(wr); A.out = os.path.join(baza, nazwa); os.makedirs(A.out, exist_ok=True)
            open(os.path.join(A.out, 'wariant.txt'), 'w').write(wr + '\n'); main1()
        return
    ustaw(A.wariant); open(os.path.join(A.out, 'wariant.txt'), 'w').write(A.wariant + '\n'); main1()


main()
