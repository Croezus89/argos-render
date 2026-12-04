# -*- coding: utf-8 -*-
"""„Zestaw Seed” (12.11.2026, tor C pełnej oprawy): generator rodziny „drzewo” (`GRAFIKA-PLAN.md` §3.2).

Jeden generator dla wszystkich drzew gry: dorosłe (brzoza, młoda sosna, jarzębina, klon, stary dąb, leszczyna jako krzew wielopniowy), młode
(brzoza, dąb, świerk: ten sam gatunek z parametrem „wiek”) i drzewa tła `drzewo_0..14` (spokojniejsze: mniej gałązek, większe kępy).
Wzór stylu: szablon projektantki („premium stylized-realistic 3D game asset”, widok z boku, miękkie słońce z lewej u góry, okluzja); wzór gatunku tylko
dla brzozy (wzór: profil korony z maski wzoru, `studio/krytyk/seed-pilot/drzewa-r1/brzoza-profil.json`);
pozostałe gatunki: anatomia ze zdjęć CC0 (źródła w `sprites/ZRODLA.md`) i z wizji lasu projektantki. Z wzoru nie ma w grze ani piksela.

Budowa (wszystko kodem, 1 j. Blendera = 1 j. gry, drzewo stoi na z = 0, kotwica = nasada pnia):
  1. szkielet: pień (albo kilka pni, albo pień rozwidlony w konary) i 3 rzędy gałęzi jako łamane rosnące krok po kroku (fototropizm, opadanie
     pod ciężarem rosnące ku końcowi, drżenie), gałęzie w filotaksji 137,5° albo w okółkach (sosna, świerk), długość do obrysu korony (profil
     wysokość → szerokość w lewo i w prawo, przekrój eliptyczny, nieregularne guzy = kępy z prześwitami);
  2. kora: rury z pierścieni (transport równoległy, UV wzdłuż gałęzi) w jednej siatce; tekstura kory CC0 z Poly Haven (kolor × barwa gatunku,
     mapa normalnych); brzoza: biała kora z poziomymi przetchlinkami, ciemne spękania u nasady, brązowe gałązki (atrybut „bialy”);
  3. liście: karty z geometrii (profil liścia wzdłuż nerwu, złożenie w V, wygięcie; dłoniasty klon jako gwiazda; jarzębina pierzasta; igły w pędzlach)
     w jednej siatce z kolorem w atrybucie: barwa gatunku, rozrzut, „malarskie” rozjaśnienie i ocieplenie od strony słońca na brzegu korony,
     chłodniej i ciemniej w głębi (cień wewnątrz korony robi też Cycles: okluzja i światło przez liście);
  4. owoce: jarzębina (baldachogrona), leszczyna (orzechy w okrywach).
Światło i kamera: `studio.py` (biblia światła), kamera z boku na połowie wysokości, lekko z góry.

Użycie: $BLENDER -b -t 2 -P gry/gra8/seed/blender/zestaw/drzewo.py -- --out <katalog> --only brzoza[,sosna,…] [--cel 800] [--samples 64] [--tlo]
        [--wariant klucz=wartość,… | --wariant '{"klucz": wartość, "_klucz": …}' | --warianty <plik>]
        --warianty: wiele wariantów w jednym procesie Blendera (strojenie lokalne, studio/narzedzia/strojenie.py): w pliku wiersz
        „nazwa<TAB>k=v,…” albo „nazwa<TAB>{JSON}” → <out>/<nazwa>/ z wariant.txt; JSON w --wariant zapisuje wariant.txt (Actions)
        (TEKSTURY: katalog z plikami Poly Haven <nazwa>_diff_1k.jpg i <nazwa>_nor_gl_1k.jpg, podkatalog kora/)
Bramka (brzoza): python3 -I gry/gra8/seed/blender/porownaj.py WZOR <out>/r_brzoza.png --maska-wzoru MASKA (maska: drzewa-r1/maska.py)
Eksport: python3 gry/gra8/seed/blender/eksport.py <out> gry/gra8/seed/index.html (render --cel → <nazwa>_z i mała wersja px 2)
"""
import bpy, math, os, sys, json
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import studio as ST

MODUL = os.environ.get('DRZEWO_MODUL') == '1'   # import z innego skryptu (scena.py: daleki las z tych samych drzew), bez argumentów i bez renderu
_WIELE = None   # --warianty <plik> (strojenie lokalne, 21.11): wiersz „nazwa<TAB>k=v,…” albo JSON → <out>/<nazwa>/
if not MODUL and '--warianty' in sys.argv:
    _i = sys.argv.index('--warianty'); _WIELE = sys.argv[_i + 1]; del sys.argv[_i:_i + 2]
A = None if MODUL else ST.argumenty()


def war_z(w):   # 21.11: wariant „k=v,k=v” albo JSON (maszyny GitHub Actions, strojenie.py; klucze od „_” pomijane)
    if w.strip().startswith('{'): return {k: str(v) for k, v in json.loads(w).items() if not k.startswith('_')}
    return dict((p.split('=') + [''])[:2] for p in w.split(',') if p)


WAR = {} if MODUL else war_z(A.wariant if A.wariant.strip().startswith('{') else A.wariant.split(';')[0])
TEKSTURY = os.environ.get('DRZEWO_TEKSTURY', os.environ.get('TEKSTURY', '/tmp/seed-tekstury'))
TU = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(TU, '..', '..', '..', '..', '..'))
GORA = np.array([0.0, 0.0, 1.0])
SLONCE = np.array(ST.kierunek_slonca())


def nrm(v):
    n = np.linalg.norm(v, axis=-1, keepdims=True); return v / np.maximum(n, 1e-9)


def bok_pierzasty(t, ku_widzowi=0.0):
    """Kierunek „w bok” dla gałązek i igieł ułożonych piórem w płaszczyźnie pędu t (świerki, 17.11): płaszczyzna pozioma (normalna w górę),
    obrócona wokół pędu o ku_widzowi stopni tak, że jej normalna patrzy do kamery (−Y): pióro widać z boku, a nie krawędzią (styl wzoru)."""
    up = GORA - t * float(np.dot(GORA, t)); up = nrm(up) if np.linalg.norm(up) > 0.15 else prostopadly(t)
    v = np.array([0.0, -1.0, 0.0]); v = v - t * float(np.dot(v, t)); v = v - up * float(np.dot(v, up))
    n = up if np.linalg.norm(v) < 0.15 else nrm(up * math.cos(math.radians(ku_widzowi)) + nrm(v) * math.sin(math.radians(ku_widzowi)))
    return nrm(np.cross(n, t))


def obroc(v, o, kat):   # obrót wektora v wokół osi o o kąt (Rodrigues)
    k = o / max(1e-9, np.linalg.norm(o)); c, s = math.cos(kat), math.sin(kat)
    return v * c + np.cross(k, v) * s + k * np.dot(k, v) * (1 - c)


def prostopadly(t):
    a = np.array([1.0, 0, 0]) if abs(t[0]) < 0.9 else np.array([0, 1.0, 0])
    return nrm(np.cross(t, a))


def lin(h, j=0.0):   # hex sRGB → liniowy RGB (j: zmiana jasności w sRGB)
    return np.array(ST.srgb(h, j)[:3])


# ---------- obrys korony ----------
class Obrys:
    """Profil korony: z (j.) → półszerokość w lewo (−X) i w prawo (+X); przekrój eliptyczny (głębia w Y = średnia × gl); guzy = kępy i wcięcia."""
    def __init__(s, prof, H, gl=1.0, guzy=0, amp=0.0, rng=None, kx=1.0):
        p = np.array(sorted(prof)); s.z = p[:, 0] * H; s.l = np.maximum(p[:, 1] * H * kx, 0.3); s.r = np.maximum(p[:, 2] * H * kx, 0.3)   # kx: obrys 3D szerszy niż sylwetka (rzadkie gałęzie nie dochodzą do brzegu w każdym kierunku)
        s.z0, s.z1, s.gl = s.z.min(), s.z.max(), gl
        s.guzy = [(nrm(rng.normal(size=3) * np.array([1, 1, 0.6])), rng.uniform(-amp, amp), rng.uniform(4, 9)) for _ in range(guzy)] if guzy else []
        s.c = np.array([0, 0, (s.z0 + s.z1) / 2])

    def szer(s, z):
        return np.interp(z, s.z, s.l), np.interp(z, s.z, s.r)

    def rho(s, p):
        if p[2] > s.z1 or p[2] < s.z0 - 2: return 9.0
        l, r = s.szer(p[2]); rx = l if p[0] < 0 else r; ry = (l + r) / 2 * s.gl
        q = math.hypot(p[0] / rx, p[1] / ry)
        if s.guzy:
            d = nrm(p - s.c); f = 1.0
            for g, a, k in s.guzy: f += a * max(0.0, float(np.dot(d, g))) ** k
            q /= max(0.3, f)
        return q


# ---------- szkielet ----------
class Gal:
    __slots__ = ('P', 'R', 'poz', 'S', 'bialy')
    def __init__(s, P, R, poz, bialy=0.0):
        s.P, s.R, s.poz, s.bialy = P, R, poz, bialy
        s.S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    def L(s): return float(s.S[-1])
    def w(s, sd):   # punkt, styczna i promień w odległości sd od nasady
        i = int(np.clip(np.searchsorted(s.S, sd) - 1, 0, len(s.P) - 2)); f = (sd - s.S[i]) / max(1e-9, s.S[i + 1] - s.S[i])
        p = s.P[i] + (s.P[i + 1] - s.P[i]) * f; t = nrm(s.P[i + 1] - s.P[i]); r = s.R[i] + (s.R[i + 1] - s.R[i]) * f
        return p, t, r


def rosnij(p0, d0, dl, r0, r1, poz, G, rng, ob, stop=1.0, wyk=0.85, gmul=1.0):
    """Gałąź z p0 w kierunku d0, długość dl (krótsza, gdy wyjdzie poza obrys × stop); promień r0 → r1 (wykładnik wyk)."""
    kr = G['seg'][poz]; n = max(2, int(math.ceil(dl / kr))); kr = dl / n
    P = [np.array(p0, float)]; d = nrm(np.array(d0, float))
    for i in range(n):
        t = (i + 1) / n
        d = nrm(d + GORA * G['foto'][poz] * kr - GORA * G['grav'][poz] * gmul * (t ** G.get('grav_wyk', 1.5)) * kr + rng.normal(size=3) * G['wob'][poz] * math.sqrt(kr))
        p = P[-1] + d * kr
        if ob is not None and i >= 1 and ob.rho(p) > stop: break
        if p[2] < 0.5 and (poz > 0 or i > 3): break   # pędy krzewów łukiem do ziemi: koniec przy ziemi
        P.append(p)
    P = np.array(P)
    if len(P) < 2: return None
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); u = s / max(1e-9, s[-1])
    return P, r0 + (r1 - r0) * u ** wyk


def szkielet(G, rng, ob):
    H = G['H']; gal = []
    # pnie: (kierunek, długość, promień nasady) — jeden pień albo kilka (leszczyna)
    PN = list(G['pnie'](rng)); sp = G.get('splot')
    for k, (d, dl, r0) in enumerate(PN):
        P, R = rosnij((0, 0, 0), d, dl, r0, r0 * G['pien_koniec'], 0, G, rng, None, wyk=G.get('pien_wyk', 0.9))
        if sp:   # drzewo mądrości (25.11 r3): kilka pni splecionych spiralą (sp = (obroty, promień spirali)), u nasady rozchylone jak korzenie
            zr = P[:, 2] / max(1e-6, P[-1, 2]); kat = math.tau * k / len(PN) + sp[0] * math.tau * zr; rs = sp[1] * (1 + 0.8 * np.exp(-P[:, 2] / 5.0))
            P[:, 0] += rs * np.cos(kat); P[:, 1] += rs * np.sin(kat)
        zf = P[:, 2] / H; dryf = np.clip((zf - G.get('prosty_do', 0.0)) / 0.3, 0, 1) ** 2 if G.get('prosty_do') else 1.0   # dolny pień prosto nad nasadą (dzięcioł szuka kory w osi nasady)
        P[:, 0] += dryf * (G.get('pochyl', 0.0) * np.clip(zf, 0, None) ** 1.6 * H + G.get('esowate', 0.0) * H * np.sin(zf * math.pi * 1.6))
        rozsz = G.get('rozszerzenie', 0.5); R = R * (1 + rozsz * np.exp(-P[:, 2] / max(1.0, G.get('rozszerzenie_h', 2.5))))   # nasada szersza (korzenie)
        gal.append(Gal(P, R, 0, 1.0))
    pnie = list(gal)
    # rząd 1: konary i gałęzie główne na pniach
    for pn in pnie:
        for grp in G['g1']:
            n = int(round(grp['n'] * pn.L() / H)) if grp.get('na_dl') else grp['n']
            okolki = grp.get('okolki', 0)
            if grp.get('pietra'):   # świerki (17.11): piętra na wysokościach końców pięter wzoru (lewa i prawa strona osobno) + gałęzie do widza i od widza
                pl, pp_, bl, po = grp['pietra'][0], grp['pietra'][1], grp.get('boki_los', 0.3), grp.get('przod_od', 0.0)
                lst = [(z, math.pi + rng.uniform(-bl, bl)) for z in pl] + [(z, rng.uniform(-bl, bl)) for z in pp_]
                for z, strona in sorted([(z, -1) for z in pl] + [(z, 1) for z in pp_]):
                    zb, ab = z + rng.uniform(-0.01, 0.01), math.pi / 2 + rng.uniform(-0.6, 0.6)
                    if grp.get('tyl', True): lst.append((zb, ab))   # gałąź od widza (tył piętra)
                    if z >= po: lst.append((z + rng.uniform(-0.01, 0.01), -math.pi / 2 + rng.uniform(-0.6, 0.6)))
                    for a0 in grp.get('ukosne', []):   # gałęzie ukośne (do widza i od widza pod kątem) po stronie tego piętra: pełniejsze piętro bez dodatkowych zębów brzegu
                        if (grp.get('ukosne_obie') or math.cos(a0) * strona > 0) and (math.sin(a0) >= 0 or z >= po): lst.append((z + rng.uniform(-0.012, 0.012), a0 + rng.uniform(-0.3, 0.3)))
                    for a0 in grp.get('ukosne2', []):   # ukośne po obu stronach (wypełniają wcięcia między zębami drugiej strony)
                        if math.sin(a0) >= 0 or z >= po: lst.append((z + rng.uniform(-0.012, 0.012), a0 + rng.uniform(-0.3, 0.3)))
                n = len(lst)
            for i in range(n):
                if grp.get('pietra'):
                    zt, az = lst[i]
                    if grp.get('pietra_dz'):   # nasada gałęzi wyżej o spadek gałęzi (kąt × półszerokość obrysu): koniec piętra wypada na wysokości końca piętra wzoru
                        l_, r_ = ob.szer(zt * H); kz = np.interp(zt, grp['kat_z'], grp['kat']) - 90.0
                        zt = zt + grp['pietra_dz'] * (l_ if math.cos(az) < 0 else r_) * abs(math.cos(az)) * math.tan(math.radians(kz)) / H
                    sd = min(zt * H, pn.L() * 0.995); p, t, r = pn.w(sd); f = None
                elif okolki:   # okółki (sosna, świerk): kilka gałęzi na jednej wysokości
                    k_ok, j = divmod(i, okolki); n_ok = max(1, n // okolki); f = (k_ok + rng.uniform(-0.12, 0.12)) / max(1, n_ok - 1) if n_ok > 1 else 0.5
                    az = (j / okolki + k_ok * 0.37) * math.tau + rng.uniform(-0.35, 0.35)
                else:
                    f = (i + rng.uniform(0.15, 0.85)) / n; az = i * math.radians(137.5) + rng.uniform(-0.5, 0.5)
                    if rng.uniform() < G.get('naprzemian', 0.0): az = (i % 2) * math.pi + rng.uniform(-0.45, 0.45)   # część konarów w lewo i w prawo (sylwetka jak na wzorze)
                    if grp.get('strony'): az = (i % 2) * math.pi + rng.uniform(-grp['strony'], grp['strony'])   # lipa (21.11): niskie konary na przemian w lewo i w prawo (dół korony z obu stron pnia)
                if f is not None: sd = (grp['od'] + (grp['do'] - grp['od']) * f) * pn.L(); p, t, r = pn.w(sd)
                zf = p[2] / H
                kat = math.radians(np.interp(zf, grp['kat_z'], grp['kat']) + rng.uniform(-grp.get('kat_los', 8), grp.get('kat_los', 8)))
                hz = np.array([math.cos(az), math.sin(az) * G.get('plaski', 1.0), 0.0]); hz -= t * np.dot(hz, t); hz = nrm(hz)
                d = nrm(t * math.cos(kat) + hz * math.sin(kat))
                dl = H * np.interp(zf, grp['dl_z'], grp['dl']) * rng.uniform(0.8, 1.15); stop1 = grp.get('stop', 1.02)
                if grp.get('pietra_dl') and grp.get('pietra') and abs(math.cos(az)) > 0.85:   # gałąź boczna piętra: długość = szerokość wzoru na wysokości piętra (koniec zęba jak na wzorze), bez cięcia obrysem w dół
                    l_, r_ = ob.szer(p[2]); dl = grp['pietra_dl'] * (l_ if math.cos(az) < 0 else r_) / max(0.3, math.sin(kat)); stop1 = 9.0
                r0 = min(r * grp['rr'], grp.get('rmax', 99)); pp = p - t * r * 0.3
                w = rosnij(pp, d, dl, r0, G['rtip'][1], 1, G, rng, ob, stop=stop1, gmul=grp.get('gmul', 1.0))
                if w is not None: gal.append(Gal(w[0], w[1], 1, G.get('bialy1', 0.0)))
    # rzędy 2 i 3 (po rzędzie 2: dopełnienie korony, żeby kępy wypełniały cały obrys, a nie tylko okolice przypadkowych konarów)
    for poz in (2, 3):
        if poz == 3 and G.get('dopelnij'): dopelnij(G, gal, rng, ob)
        rodzice = [g for g in gal if g.poz == poz - 1]
        prm = G['g%d' % poz]
        for gp in rodzice:
            Lp = gp.L()
            if Lp < 1.0: continue
            reg = prm.get('regularnie')   # świerki (17.11): gałązki równo co 1/gest wzdłuż gałęzi, na przemian w lewo i w prawo (pióro, nie kępy)
            n = max(1, int(round(prm['gest'] * Lp * (1 - prm['od'])))) if reg else int(rng.poisson(prm['gest'] * Lp))
            for i in range(n):
                sd = Lp * (prm['od'] + (prm.get('do', 1.0) - prm['od']) * (i + rng.uniform(0.35, 0.65)) / n) if reg else Lp * rng.uniform(prm['od'], 1.0)
                p, t, r = gp.w(sd)
                pz = G.get('pusto')   # pod koroną przy pniu pusto (wzór brzozy: prześwit pod koroną, widać pień i nasady konarów)
                if pz and p[2] < pz[0] * G['H'] and math.hypot(p[0], p[1]) < pz[1]: continue
                if prm.get('pierzasto') and rng.uniform() < prm['pierzasto']:   # świerki (17.11): gałązki w płaszczyźnie gałęzi (w lewo i w prawo od niej, „pióro”), zwisające firankami (zwis)
                    bok = bok_pierzasty(t, prm.get('ku_widzowi', 0.0)) * ((1.0 if i % 2 == 0 else -1.0) if reg else (1.0 if rng.uniform() < 0.5 else -1.0))
                    dol = -GORA - t * float(np.dot(-GORA, t)); dol = nrm(dol) if np.linalg.norm(dol) > 1e-3 else -GORA
                    pr = nrm(bok + dol * prm.get('zwis', 0.0) + rng.normal(size=3) * prm.get('los', 0.15)); pr = nrm(pr - t * float(np.dot(pr, t)))
                else:
                    az = rng.uniform(0, math.tau); pr = obroc(prostopadly(t), t, az)
                kat = math.radians(rng.uniform(*prm['kat']))
                d = nrm(t * math.cos(kat) + pr * math.sin(kat) + GORA * prm.get('w_gore', 0.0) + nrm(np.array([p[0], p[1], 0.0])) * prm.get('na_zewn', 0.0))
                dl = min(prm['dl_max'], prm['dl'] * (Lp - sd + prm.get('dl_min', 2.0))) * (rng.uniform(1 - prm.get('dl_los', 0.2), 1 + prm.get('dl_los', 0.2)) if reg else rng.uniform(0.6, 1.2))
                if prm.get('dl_wyk'): dl = dl * min(1.0, (Lp - sd + prm.get('dl_min', 2.0)) / max(1.0, prm['dl_max'] / prm['dl'])) ** (prm['dl_wyk'] - 1.0)   # świerki: pióro zwęża się szybciej ku końcowi (cieńszy, dłuższy ząb piętra)
                r0 = min(r * prm['rr'], prm.get('rmax', 99))
                w = rosnij(p - t * r * 0.3, d, dl, r0, G['rtip'][poz], poz, G, rng, ob, stop=prm.get('stop', 1.05))
                if w is not None: gal.append(Gal(w[0], w[1], poz, 0.0))
    if G.get('luk') or G.get('dziury'):   # jakaranda (21.11): pod koroną i w prześwitach bez gołych gałązek (wzór: czyste konary, niebo w prześwitach)
        n0 = len(gal); gal = [g for g in gal if g.poz < 2 or not w_dziurze(G, ob, np.array([g.P[-1], g.P[len(g.P) // 2]])).any()]
        print('gałązki w łuku i prześwitach: usunięto', n0 - len(gal))
    return gal


def dopelnij(G, gal, rng, ob):
    """Uproszczona kolonizacja przestrzeni: losowe cele w powłoce obrysu (rho 0,55–0,97, głębia spłaszczona jak konary); cel bez końca gałęzi
    w promieniu D dostaje nową gałąź rzędu 2 z najbliższego punktu konaru (rząd ≤ 1) w stronę celu. Kępy wypełniają obrys równo, z prześwitami."""
    D = G['dopelnij']['D']; N = G['dopelnij']['n']
    z_pien = ob.z0 + 4
    if G['dopelnij'].get('pien_nad_konarami'): z_pien = max(z_pien, min(g.P[0, 2] for g in gal if g.poz == 1))   # drzewa tła: bez kęp na gołym pniu pod koroną
    zrod = np.concatenate([g.P for g in gal if g.poz == 1] + [g.P[g.P[:, 2] > z_pien] for g in gal if g.poz == 0])
    konce = [g.P[-1] for g in gal if g.poz >= 1] + [g.P[len(g.P) // 2] for g in gal if g.poz == 2]
    konce = np.array(konce); prm = G['g2']; dodane = 0
    for _ in range(N):
        z = rng.uniform(ob.z0 + G['dopelnij'].get('od', 0.0) * (ob.z1 - ob.z0), ob.z1); l, r = ob.szer(z); a = rng.uniform(0, math.tau); q = math.sqrt(rng.uniform(G['dopelnij'].get('q0', 0.3), 0.94))
        x = q * math.cos(a) * (l if math.cos(a) < 0 else r); y = q * math.sin(a) * (l + r) / 2 * ob.gl * G.get('plaski', 1.0)
        c = np.array([x, y, z])
        if ob.rho(c) > 0.97 or np.min(np.linalg.norm(konce - c, axis=1)) < D: continue
        dd = np.linalg.norm(zrod - c, axis=1); dd[zrod[:, 2] > c[2] + 2] += 1e3   # gałąź rośnie z dołu albo z boku (nie w dół od wyższego konaru)
        p = zrod[int(np.argmin(dd))]; dl = float(np.linalg.norm(c - p))
        if dl < 2: continue
        pz = G.get('pusto')
        if pz and p[2] < pz[0] * G['H'] and math.hypot(p[0], p[1]) < pz[1]: continue
        d = nrm(c - p + GORA * dl * 0.15)
        w = rosnij(p, d, dl * 1.05, prm.get('rmax', 0.4) * 0.8, G['rtip'][2], 2, G, rng, ob, stop=prm.get('stop', 1.05))
        if w is not None: gal.append(Gal(w[0], w[1], 2, 0.0)); konce = np.vstack([konce, w[0][-1], w[0][len(w[0]) // 2]]); dodane += 1
    print('dopełnienie korony: dodano', dodane, 'gałęzi rzędu 2')


# ---------- kora: rury ----------
def rury(gal, tile=6.0):
    V, F, UV, BI, WY, PO = [], [], [], [], [], []; nv = 0
    for g in gal:
        P, R = g.P, g.R; n = len(P)
        k = int(np.clip(round(3 + R[0] * 3.2), 3, 16))
        T = np.zeros_like(P); T[1:-1] = P[2:] - P[:-2]; T[0] = P[1] - P[0]; T[-1] = P[-1] - P[-2]; T = nrm(T)
        N = prostopadly(T[0]); Ns = []
        for i in range(n):   # transport równoległy (bez skrętu)
            if i: N = N - T[i] * np.dot(N, T[i]); N = nrm(N)
            Ns.append(N)
        Ns = np.array(Ns); B = np.cross(T, Ns)
        a = np.linspace(0, math.tau, k + 1)   # k + 1: szew UV
        ring = P[:, None, :] + R[:, None, None] * (np.cos(a)[None, :, None] * Ns[:, None, :] + np.sin(a)[None, :, None] * B[:, None, :])
        V.append(ring.reshape(-1, 3))
        nu = max(1, round(math.tau * R[0] / tile))
        uu = np.repeat((a / math.tau * nu)[None, :], n, 0); vv = np.repeat((g.S / tile)[:, None], k + 1, 1)
        UV.append(np.stack([uu, vv], -1).reshape(-1, 2))
        i0 = np.arange(n - 1)[:, None] * (k + 1) + np.arange(k)[None, :] + nv
        F.append(np.stack([i0, i0 + 1, i0 + k + 2, i0 + k + 1], -1).reshape(-1, 4))
        s = g.S / max(1e-9, g.S[-1])
        bi = np.clip(g.bialy * (1.0 - s / 0.45), 0, 1) if g.poz == 1 else np.full(n, g.bialy)
        BI.append(np.repeat(bi, k + 1)); WY.append(np.repeat(P[:, 2], k + 1)); PO.append(np.full(n * (k + 1), float(g.poz)))
        nv += n * (k + 1)
    return np.concatenate(V), np.concatenate(F), np.concatenate(UV), np.concatenate(BI), np.concatenate(WY), np.concatenate(PO)


def siatka(nazwa, V, F, m, UV=None, atr=None, gladko=True):
    me = bpy.data.meshes.new(nazwa); me.from_pydata(V.tolist(), [], F.tolist()); me.update()
    if UV is not None:
        uv = me.uv_layers.new(name='UVMap'); lo = np.zeros(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', lo)
        uv.data.foreach_set('uv', UV[lo].astype(np.float32).ravel())
    for nz, (typ, dane) in (atr or {}).items():
        at = me.attributes.new(nz, typ, 'POINT')
        if typ == 'FLOAT': at.data.foreach_set('value', np.asarray(dane, np.float32))
        else: at.data.foreach_set('color', np.clip(np.asarray(dane, np.float32), 0, 1).ravel())
    sm = np.full(len(me.polygons), gladko, bool); me.polygons.foreach_set('use_smooth', sm)
    o = bpy.data.objects.new(nazwa, me); bpy.context.scene.collection.objects.link(o); o.data.materials.append(m); return o


# ---------- liście: szablony ----------
def profil_lisc(t, w, fold=0.18):
    """Liść wzdłuż osi X (0 = nasada, 1 = czubek), półszerokość w(t); nerw w środku, złożenie w V (z = fold·|y|). Zwraca (V, F) dla liścia 1 × 1."""
    t, w = np.asarray(t, float), np.asarray(w, float); M = len(t)
    mid = np.stack([t, np.zeros(M), np.zeros(M)], -1); pr = np.stack([t, w, fold * w], -1); lw = np.stack([t, -w, fold * w], -1)
    V = np.concatenate([mid, pr, lw]); F = []
    for i in range(M - 1):
        F.append([i, i + 1, M + i + 1, M + i]); F.append([i, 2 * M + i, 2 * M + i + 1, i + 1])
    return V, np.array(F)


def gwiazda_lisc(laty=5, n=41, glebia=0.42, fold=0.1):
    """Liść dłoniasty (klon): wachlarz ze środka blaszki, promień r(θ) z klapami; oś X = główna klapa; ściany: czworokąty (środek + 3 punkty brzegu)."""
    th = np.linspace(-math.pi * 0.92, math.pi * 0.92, n); c = np.array([0.42, 0, 0])
    kl = np.abs(np.cos(th * laty / 2 / 0.92)) ** 0.7
    r = 0.58 * (1 - glebia + glebia * kl) * (1 - 0.35 * (np.abs(th) / math.pi) ** 2)
    rim = np.stack([c[0] + r * np.cos(th), r * np.sin(th), fold * np.abs(r * np.sin(th))], -1)
    V = np.concatenate([[c], rim]); F = [[0, 1 + i, 2 + i, 3 + i] for i in range(0, n - 2, 2)]
    return V, np.array(F)


def igla():
    V = np.array([[0, -0.5, 0], [0, 0.5, 0], [0.55, 0.42, 0.03], [0.55, -0.42, 0.03], [1, 0.06, 0.0], [1, -0.06, 0.0]], float)
    return V, np.array([[0, 1, 2, 3], [3, 2, 4, 5]])


LISCIE = {
    'brzoza': lambda: profil_lisc([0, .1, .25, .42, .6, .78, .92, 1], [.1, .38, .5, .47, .36, .22, .09, 0], 0.22),   # trójkątnie jajowaty, ostro zakończony
    'dab': lambda: profil_lisc(np.linspace(0, 1, 15), [.08, .2, .34, .18, .4, .24, .46, .28, .46, .26, .4, .2, .3, .14, 0], 0.12),   # zatokowo klapowany
    'klon': lambda: gwiazda_lisc(5, 44, 0.45),
    'kasztan': lambda: gwiazda_lisc(7, 44, 0.8),   # kasztanowiec (21.11): dłoniasty, 7 listków z głębokimi wcięciami
    'leszczyna': lambda: profil_lisc([0, .08, .2, .38, .55, .72, .86, .95, 1], [.18, .38, .5, .55, .53, .44, .28, .1, 0], 0.15),   # okrągławy z ostrym czubkiem (buk i podszyt tła)
    'leszczyna2': lambda: profil_lisc([0, .06, .18, .34, .5, .64, .76, .86, .93, 1], [.2, .4, .5, .52, .5, .42, .3, .17, .08, 0], float(WAR.get('lf', 0.28))),   # leszczyna r2: sercowata nasada, wyciągnięty czubek, mocniej złożony (nie „monety”)
    'jarzebina': lambda: profil_lisc([0, .12, .3, .5, .7, .86, 1], [.06, .2, .26, .26, .2, .11, 0], 0.18),   # listek (lancetowaty) liścia pierzastego
    'igla': igla,
    'roza': lambda: profil_lisc([0, .12, .3, .5, .7, .86, 1], [.08, .26, .36, .36, .28, .15, 0], 0.16),   # listek róży (eliptyczny, piłkowany brzeg z daleka niewidoczny)
    'jezyna': lambda: profil_lisc([0, .1, .28, .48, .68, .85, 1], [.12, .34, .46, .46, .36, .2, 0], 0.18),   # listek jeżyny (szeroko jajowaty, zaostrzony)
    'bez': lambda: profil_lisc([0, .1, .3, .5, .7, .88, 1], [.06, .2, .28, .28, .22, .11, 0], 0.16),   # listek bzu (lancetowaty)
}


def liscie(G, gal, rng, ob):
    """Liście (albo igły) na gałązkach rzędu 3 i końcach rzędu 2: (V, F, kolor wierzchołków)."""
    L = G['lisc']; Vt, Ft = LISCIE[L['typ']](); nvt = len(Vt)
    O, AX, NO, SC, KO = [], [], [], [], []; TP = []   # TP: młody przyrost na końcu pędu (świerki: jaśniejsze końce gałązek)
    kol = [lin(h) for h in L['kolory']]; ciem, jas = lin(L['cien']), lin(L['swiatlo'])
    for g in gal:
        if g.poz == 0 and L.get('czubek'):   # przewodnik (czubek pnia) też ma igły albo liście
            Lg = g.L(); od = 1 - L['czubek']
        elif g.poz < L.get('od_poz', 3) or (g.poz == 2 and g.L() < 1): continue
        else: Lg = g.L(); od = L['od'] if g.poz >= 3 else (L['od1'] if g.poz == 1 and 'od1' in L else L.get('od2', 0.6))
        n = max(1, int(rng.poisson(L['gest'] * Lg * (1 - od)))) + (1 if L.get('szczyt', True) else 0)
        for i in range(n):
            sd = Lg if i == n - 1 and L.get('szczyt', True) else Lg * rng.uniform(od, 1.0)
            if L.get('grzebien') and not (i == n - 1 and L.get('szczyt', True)): sd = Lg * (od + (1 - od) * (i + 0.5) / n)   # grzebień: igły równo wzdłuż pędu
            p, t, _ = g.w(sd)
            pw = G.get('pien_widoczny')   # pień widoczny przed koroną do pw[0]·H (wzór brzozy; dzięcioł siada na korze w osi nasady): bez liści przed pniem
            if pw and p[2] < pw[0] * G['H'] and abs(p[0]) < pw[1] and p[1] < 1.0: continue
            if L['typ'] == 'igla':   # pędzel igieł: wiele igieł z jednego punktu, w stożku wokół gałązki; jeden odcień na pędzel (kępy czytelne z daleka)
                ko_p = rng.integers(len(kol)); tp = float(np.clip(1 - (Lg - sd) / min(L['przyrost'], 0.35 * Lg), 0, 1)) if L.get('przyrost') and g.poz >= L.get('przyrost_poz', 2) else 0.0
                if L.get('grzebien'):   # świerki (17.11): igły grzebieniem w lewo i w prawo od pędu (płaska gałązka jak pióro, czysty brzeg piętra), lekko w dół
                    bok = bok_pierzasty(t, L.get('ku_widzowi', 0.0))
                pm = L.get('pompon')   # sosna (22.11): kępa jako pompon: pełny rdzeń z szerokich krótkich igieł promieniście + krótki obrąbek igieł
                if pm:   # (pędzel długich pojedynczych igieł dawał drobne kolce widoczne dopiero w _z: S3 zbliżenie/las ≥ 1,6, wzór ma gładkie kępy)
                    R = L['dl'] * pm['r']; c0 = p + t * R * pm.get('przod', 0.5)
                    for q in range(int(pm['n']) + L['w_pedzlu']):
                        rd = q < int(pm['n'])
                        ax = nrm(rng.normal(size=3) + t * pm.get('b', 0.5) + GORA * pm.get('gora', 0.2)); a = prostopadly(ax); a = obroc(a, ax, rng.uniform(0, math.tau)); no = nrm(np.cross(ax, a))
                        O.append(c0); AX.append(ax); NO.append(no); KO.append(ko_p if L.get('pedzel_jeden') else rng.integers(len(kol))); TP.append(tp)
                        SC.append([R * rng.uniform(0.75, 1.0), L['sz'] * pm['w'], 1.0] if rd else [R * (1 + pm['f']) * rng.uniform(0.85, 1.15), L['sz'], 1.0])
                    continue
                for q in range(L['w_pedzlu']):
                    if L.get('grzebien'):
                        a = nrm(bok * (1.0 if q % 2 == 0 else -1.0) - GORA * L['grzebien'] + rng.normal(size=3) * 0.15); a = nrm(a - t * float(np.dot(a, t))); kat = math.radians(rng.uniform(*L['kat']))
                        if L.get('czubek_dl'): kat = kat * (L.get('czubek_k', 0.35) + (1 - L.get('czubek_k', 0.35)) * min(1.0, (Lg - sd) / L['czubek_dl']))   # przy końcu pędu igły do przodu: czysty, pojedynczy czubek
                    else: a = obroc(prostopadly(t), t, rng.uniform(0, math.tau)); kat = math.radians(rng.uniform(*L['kat']))
                    ax = nrm(t * math.cos(kat) + a * math.sin(kat) - GORA * L.get('opad', 0.0)); no = nrm(np.cross(ax, a))
                    O.append(p + ax * rng.uniform(0, 0.3)); AX.append(ax); NO.append(no)
                    SC.append([L['dl'] * rng.uniform(0.75, 1.2), L['sz'], 1.0]); KO.append(ko_p if L.get('pedzel_jeden') else rng.integers(len(kol))); TP.append(tp)
                continue
            boczny = obroc(prostopadly(t), t, rng.uniform(0, math.tau))
            kat = math.radians(rng.uniform(*L['kat']))
            ax = nrm(t * math.cos(kat) + boczny * math.sin(kat) - GORA * L['opad'] * rng.uniform(0.5, 1.3))
            zew = nrm(np.array([p[0], p[1] - 0.0, 0.0]) + 1e-6); ks = L.get('ku_swiatlu', 0.0)   # ks: blaszki zwrócone ku słońcu i widzowi (malarskie, równe światło korony jak na wzorze)
            no0 = nrm((GORA * 0.75 + zew * 0.55) * (1 - ks) + (SLONCE * 0.7 + np.array([0, -0.7, 0.2])) * ks + rng.normal(size=3) * L.get('los_norm', 0.35))
            no = no0 - ax * np.dot(no0, ax)
            if np.linalg.norm(no) < 1e-3: no = prostopadly(ax)
            no = nrm(no)
            s = L['dl'] * rng.uniform(0.75, 1.2)
            pk = G.get('pien_kolumna')   # blaszka (od nasady do czubka, z listkami bocznymi) nie zasłania pnia w osi nasady poniżej pk[0]·H
            if pk and p[2] < pk[0] * G['H']:
                e = p + ax * s * (1.05 if L.get('pierzasty') else 1.0); szer = s * (0.45 if L.get('pierzasty') else 0.5 * L['sz_k'])
                if min(p[1], e[1]) < 1.0 and min(p[0], e[0]) - szer < pk[1] and max(p[0], e[0]) + szer > -pk[1]: continue
            if L.get('pierzasty'):   # jarzębina: osadka z parami listków
                pary = L['pierzasty']; boc = np.cross(no, ax)
                for j in range(pary):
                    f = (j + 0.6) / pary; c = p + ax * s * f * 1.0
                    for sg in (-1, 1):
                        lax = nrm(ax * 0.35 + boc * sg * 0.94 - GORA * 0.12)
                        O.append(c); AX.append(lax); NO.append(nrm(no - lax * np.dot(no, lax))); SC.append([s * 0.42, s * 0.42 * L['sz_k'], s * 0.42]); KO.append(rng.integers(len(kol)))
                O.append(p + ax * s * 1.02); AX.append(ax); NO.append(no); SC.append([s * 0.42, s * 0.42 * L['sz_k'], s * 0.42]); KO.append(rng.integers(len(kol)))
                continue
            O.append(p + ax * L.get('ogonek', 0.25)); AX.append(ax); NO.append(no); SC.append([s, s * L['sz_k'], s]); KO.append(rng.integers(len(kol)))
    O, AX, NO, SC = map(np.array, (O, AX, NO, SC)); KO = np.array(KO)
    pz = L.get('przytnij')   # stary dąb (20.11, luka 6 karty: sylwetka): liście, których środek albo czubek wychodzi w widoku z boku poza profil wzoru, odpadają
    if pz and len(O):
        prf = np.array(sorted(pz[0])); Hs = G['H'] * pz[1]; tip = O + AX * SC[:, 0:1]
        szum = L.get('przytnij_szum')   # (amp, n węzłów, ziarno, potęga) albo None
        if szum:
            rs = np.random.default_rng(int(szum[2])); zw = np.linspace(0, 1, int(szum[1]) + 1)
            sl, sr = (1 - szum[0] * rs.uniform(0, 1, len(zw)) ** szum[3] for _ in range(2))   # tylko wcięcia (korona i tak dochodzi do profilu); potęga > 1: wąskie wcięcia, szerokie kępy
        def wewn(P):
            zf = np.clip(P[:, 2] / Hs, 0, 1); l = np.interp(zf, prf[:, 0], prf[:, 1]) * Hs; r = np.interp(zf, prf[:, 0], prf[:, 2]) * Hs
            if szum:   # lipa (21.11, S3 karty: poszarpany brzeg z kęp): profil mnożony przez zygzak (losowe węzły co 1/n wysokości, osobno lewa i prawa strona)
                l = l * np.interp(zf, zw, sl); r = r * np.interp(zf, zw, sr)
            return (P[:, 0] >= -l) & (P[:, 0] <= r) & (P[:, 2] <= Hs * 1.005)
        zost = wewn(O) & (wewn(tip) if L.get('przytnij_czubek', True) else True)   # lipa (21.11): bez sprawdzania czubka liście wystają poza profil (poszarpany brzeg)
        O, AX, NO, SC, KO = O[zost], AX[zost], NO[zost], SC[zost], KO[zost]; TP = list(np.array(TP)[zost]) if len(TP) == len(zost) else TP
        print('przycięcie do profilu wzoru: zostało', int(zost.sum()), 'z', len(zost))
    if (G.get('dziury') or G.get('luk')) and len(O):   # jakaranda (21.11): prześwity na wylot i łuk pod koroną (wzór: niebo między gronami, pień i konary widoczne)
        zost = ~w_dziurze(G, ob, O)
        O, AX, NO, SC, KO = O[zost], AX[zost], NO[zost], SC[zost], KO[zost]; TP = list(np.array(TP)[zost]) if len(TP) == len(zost) else TP
        print('prześwity i łuk: zostało', int(zost.sum()), 'z', len(zost))
    kp = L.get('kepy'); KP = None
    if kp and len(O):   # stary dąb (20.11, karta dębu luka 3 i 5): liście w kępach (komórki Woronoja wokół środków co ok. 2R), przerwy cienia między kępami,
        # w kępie wierzch od słońca jasny, spód ciemny (wzór: czytelne kępy z jasnymi wierzchołkami i ciemnym wnętrzem)
        R = kp['r']; cent = []
        for i in rng.permutation(len(O)):
            if not cent or np.min(np.linalg.norm(np.array(cent) - O[i], axis=1)) > 2 * R * kp.get('odstep', 0.85): cent.append(O[i])
        cent = np.array(cent); dd = np.linalg.norm(O[:, None, :] - cent[None, :, :], axis=2); ki = np.argmin(dd, axis=1)
        dl_ = (O - cent[ki]) / R; zost = np.linalg.norm(dl_ * np.array([1, 1, 1.25]), axis=1) < kp.get('wyc', 9.0)
        O, AX, NO, SC, KO = O[zost], AX[zost], NO[zost], SC[zost], KO[zost]; TP = list(np.array(TP)[zost]) if len(TP) == len(zost) else TP; dl_ = dl_[zost]
        kier = nrm(SLONCE * kp.get('slonce', 0.5) + GORA); KP = np.clip(dl_ @ kier * 0.5 + 0.5, 0, 1)   # 0 = spód kępy, 1 = wierzch od słońca
        print('kępy liści:', len(cent), 'środków, liści', int(zost.sum()), 'z', len(zost))
    BY = np.cross(NO, AX)
    loc = Vt[None, :, :] * SC[:, None, :]
    V = O[:, None, :] + loc[..., 0:1] * AX[:, None, :] + loc[..., 1:2] * BY[:, None, :] + loc[..., 2:3] * NO[:, None, :]
    # wygięcie liścia (czubek w dół)
    if L['typ'] != 'igla': V = V - GORA * (L.get('wygiecie', 0.15) * SC[:, 0:1] * Vt[None, :, 0] ** 2)[..., None]
    nl = len(O); F = (Ft[None, :, :] + (np.arange(nl) * nvt)[:, None, None]).reshape(-1, 4)
    # kolor: barwa gatunku + malarskie światło: brzeg korony od słońca jaśniej i żółciej, w głębi ciemniej i chłodniej
    rz = L.get('rozrzut', 0.13); rho0 = np.clip(np.array([ob.rho(o) if ob is not None else 1.0 for o in O]), 0, 1.1)
    rzb = rz + L.get('rozrzut_brzeg', 0.0) * np.clip((rho0 - 0.75) / 0.3, 0, 1)   # brzeg korony: listki bardziej różne (wzór: pojedyncze liście czytelne na brzegu)
    mn = 1 + rzb[:, None] * rng.uniform(-1, 0.9, size=(nl, 1)); base = np.array(kol)[KO] * mn
    if L.get('grupy'):   # drzewo mądrości (projekt 3.12): każdy listek losowo w jednej z grup barw (osobny generator: kształt i układ jak bez grup)
        LG = L['grupy']; gi = np.random.default_rng(L.get('grupy_ziarno', 11)).integers(len(LG), size=nl)
        kolG = np.array([[lin(h) for h in g['kolory']] for g in LG]); base = kolG[gi, KO % kolG.shape[1]] * mn
        ciem = np.array([lin(g.get('cien', L['cien'])) for g in LG])[gi]; jas = np.array([lin(g.get('swiatlo', L['swiatlo'])) for g in LG])[gi]
    rho = np.array([ob.rho(o) if ob is not None else 1.0 for o in O]); rho = np.clip(rho, 0, 1.1)
    sl = np.clip(nrm(O - ob.c) @ SLONCE if ob is not None else np.zeros(nl), -1, 1)
    sw = np.clip(L.get('sw_brzeg', 0.5) * (rho - 0.55) / 0.45 * (0.5 + 0.5 * sl) + L.get('sw_slonce', 0.25) * sl, -1, 1)
    c = np.where(sw[:, None] > 0, base + (jas - base) * sw[:, None], base + (ciem - base) * (-sw[:, None]))
    gl = np.clip((0.75 - rho) / 0.75, 0, 1) * L.get('cien_glab', 0.5); c = c + (ciem - c) * gl[:, None]
    if KP is not None:   # kępy: spód ciemny (do barwy cienia), wierzch jasny (do barwy światła); wyżej w koronie jaśniej (słońce z góry)
        zf = np.clip((O[:, 2] - ob.z0) / max(1.0, ob.z1 - ob.z0), 0, 1) if ob is not None else np.full(nl, 0.5)
        ws = np.clip(kp.get('sw', 0.5) * KP ** 2 + kp.get('gora', 0.0) * (zf - 0.5), 0, 1); wc = np.clip(kp.get('cien', 0.5) * (1 - KP) ** 1.5 - kp.get('gora', 0.0) * 0.5 * (zf - 0.5), 0, 1)
        c = c + (jas - c) * ws[:, None]; c = c + (ciem - c) * wc[:, None]
    if L.get('przyrost') and len(TP) == nl:   # młody przyrost: końce pędów w jaśniejszej barwie (świerk: jasnozielone końce gałązek na ciemnej koronie)
        tp = np.array(TP)[:, None] * L.get('przyrost_sila', 0.6); c = c + (lin(L['przyrost_kol']) - c) * tp
    C = np.repeat(c, nvt, axis=0)
    gi = L.get('igla_grad', 0.0)
    if gi and L['typ'] == 'igla': C = C * np.tile(1 + gi * (Vt[:, 0] - 0.55), nl)[:, None]   # igła: nasada ciemna, koniec jasny (pędzel ma głębię)
    if L.get('mnoz'): C = C * np.array(L['mnoz'])[None, :]   # świerki (17.11): mnożnik barwy igieł w liniowym RGB (wartość z taniego testu na gotowym renderze)
    g = L.get('brzeg_lisc', 0.0)
    if g and L['typ'] in ('brzoza', 'dab', 'leszczyna', 'leszczyna2', 'jarzebina', 'roza', 'jezyna', 'bez'):   # jaśniejszy brzeg blaszki, ciemniejszy nerw (styl: listki czytelne pojedynczo)
        M = nvt // 3; f = np.concatenate([np.full(M, 1 - g * 0.6), np.full(2 * M, 1 + g)]); C = C * np.tile(f, nl)[:, None]
    return V.reshape(-1, 3), F, C


# ---------- materiały ----------
def tex(nt, nazwa, kol=True):
    p = os.path.join(TEKSTURY, 'kora', nazwa)
    if not os.path.exists(p): return None
    im = bpy.data.images.load(p); im.colorspace_settings.name = 'sRGB' if kol else 'Non-Color'
    n = nt.nodes.new('ShaderNodeTexImage'); n.image = im; return n


def mat_kora(K):
    m = bpy.data.materials.new('kora'); nt = m.node_tree if m.node_tree else None
    if nt is None: m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.85
    if 'spec' in K: b.inputs['Specular IOR Level'].default_value = K['spec']   # sosna 21.11: słabszy odblask nieba na ciemnej korze (niebieskawy nalot zjadał b* rudej kory)
    uvm = nt.nodes.new('ShaderNodeUVMap'); uvm.uv_map = 'UVMap'
    td = tex(nt, K['tex'] + '_diff_1k.jpg'); tn = tex(nt, K['tex'] + '_nor_gl_1k.jpg', False)
    hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = K.get('nasyc', 1.0); hs.inputs['Value'].default_value = K.get('jasn', 1.0)
    if td and K.get('kontrast'):   # mocniejszy rysunek kory (płaty i spękania widoczne w rozmiarze z gry)
        bc = nt.nodes.new('ShaderNodeBrightContrast'); bc.inputs['Contrast'].default_value = K['kontrast']; nt.links.new(td.outputs['Color'], bc.inputs['Color']); td_wyj = bc.outputs['Color']
    else: td_wyj = td.outputs['Color'] if td else None
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = K.get('barwa_sila', 1.0)
    mul.inputs[7].default_value = ST.srgb(K['barwa'])
    if td:
        nt.links.new(uvm.outputs['UV'], td.inputs['Vector']); nt.links.new(td_wyj, hs.inputs['Color'])
    nt.links.new(hs.outputs['Color'], mul.inputs[6])
    kol = mul.outputs[2]
    # gałązki (rząd ≥ 2) w barwie młodej kory
    po = nt.nodes.new('ShaderNodeAttribute'); po.attribute_name = 'poz'
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = K.get('gal_od', 1.2); mr.inputs['From Max'].default_value = K.get('gal_do', 2.6); nt.links.new(po.outputs['Fac'], mr.inputs['Value'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(mr.outputs['Result'], mx.inputs['Factor']); nt.links.new(kol, mx.inputs[6])
    mx.inputs[7].default_value = ST.srgb(K['galazki']); kol = mx.outputs[2]
    if K.get('brzoza'):   # biała kora: kremowa biel, poziome ciemne przetchlinki (UV: u dookoła, v wzdłuż), ciemne spękania u nasady
        bi = nt.nodes.new('ShaderNodeAttribute'); bi.attribute_name = 'bialy'
        sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(uvm.outputs['UV'], sep.inputs['Vector'])
        cmb = nt.nodes.new('ShaderNodeCombineXYZ'); mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = K.get('przet_u', 0.8)
        mv = nt.nodes.new('ShaderNodeMath'); mv.operation = 'MULTIPLY'; mv.inputs[1].default_value = K.get('przet_v', 4.0)
        nt.links.new(sep.outputs['X'], mu.inputs[0]); nt.links.new(sep.outputs['Y'], mv.inputs[0]); nt.links.new(mu.outputs[0], cmb.inputs['X']); nt.links.new(mv.outputs[0], cmb.inputs['Y'])
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.6; nz.inputs['Detail'].default_value = 2; nt.links.new(cmb.outputs['Vector'], nz.inputs['Vector'])
        pt = K.get('przet', 0.40); rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = pt; rp.color_ramp.elements[0].color = ST.srgb(K.get('przet_kol', '#2b2522')); rp.color_ramp.elements[1].position = pt + 0.03; rp.color_ramp.elements[1].color = ST.srgb(K['biel'])
        nt.links.new(nz.outputs['Fac'], rp.inputs['Fac'])
        # ciepły róż i szarość w bieli (wzór: biel z różowawym połyskiem i szarymi plamami)
        nz2 = nt.nodes.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 0.35; nt.links.new(cmb.outputs['Vector'], nz2.inputs['Vector'])
        rp2 = nt.nodes.new('ShaderNodeValToRGB'); rp2.color_ramp.elements[0].color = ST.srgb('#d9c9bd'); rp2.color_ramp.elements[1].color = (1, 1, 1, 1); nt.links.new(nz2.outputs['Fac'], rp2.inputs['Fac'])
        bm = nt.nodes.new('ShaderNodeMix'); bm.data_type = 'RGBA'; bm.blend_type = 'MULTIPLY'; bm.inputs['Factor'].default_value = 1.0
        nt.links.new(rp.outputs['Color'], bm.inputs[6]); nt.links.new(rp2.outputs['Color'], bm.inputs[7]); bkol = bm.outputs[2]
        if K.get('plamy'):   # ciemne nieregularne plamy i „trójkąty” pod nasadami gałęzi (wzór: czarne znaki na bieli widoczne z daleka)
            cmb3 = nt.nodes.new('ShaderNodeCombineXYZ'); mu3 = nt.nodes.new('ShaderNodeMath'); mu3.operation = 'MULTIPLY'; mu3.inputs[1].default_value = 0.6
            mv3 = nt.nodes.new('ShaderNodeMath'); mv3.operation = 'MULTIPLY'; mv3.inputs[1].default_value = 1.4
            nt.links.new(sep.outputs['X'], mu3.inputs[0]); nt.links.new(sep.outputs['Y'], mv3.inputs[0]); nt.links.new(mu3.outputs[0], cmb3.inputs['X']); nt.links.new(mv3.outputs[0], cmb3.inputs['Y'])
            nz3 = nt.nodes.new('ShaderNodeTexNoise'); nz3.inputs['Scale'].default_value = 1.1; nz3.inputs['Detail'].default_value = 4; nz3.inputs['Roughness'].default_value = 0.6; nt.links.new(cmb3.outputs['Vector'], nz3.inputs['Vector'])
            rp3 = nt.nodes.new('ShaderNodeValToRGB'); rp3.color_ramp.elements[0].position = K['plamy']; rp3.color_ramp.elements[0].color = (1, 1, 1, 1)
            rp3.color_ramp.elements[1].position = K['plamy'] + 0.025; rp3.color_ramp.elements[1].color = ST.srgb('#34302c'); nt.links.new(nz3.outputs['Fac'], rp3.inputs['Fac'])
            bm3 = nt.nodes.new('ShaderNodeMix'); bm3.data_type = 'RGBA'; bm3.blend_type = 'MULTIPLY'; bm3.inputs['Factor'].default_value = 1.0
            nt.links.new(bkol, bm3.inputs[6]); nt.links.new(rp3.outputs['Color'], bm3.inputs[7]); bkol = bm3.outputs[2]
        # nasada: spękana ciemna kora do wysokości K['nasada'] (atrybut wys)
        wy = nt.nodes.new('ShaderNodeAttribute'); wy.attribute_name = 'wys'
        mw = nt.nodes.new('ShaderNodeMapRange'); mw.inputs['From Min'].default_value = K['nasada']; mw.inputs['From Max'].default_value = K['nasada'] * 0.2; nt.links.new(wy.outputs['Fac'], mw.inputs['Value'])
        cmb2 = nt.nodes.new('ShaderNodeCombineXYZ'); mu2 = nt.nodes.new('ShaderNodeMath'); mu2.operation = 'MULTIPLY'; mu2.inputs[1].default_value = 3.0
        nt.links.new(sep.outputs['X'], mu2.inputs[0]); nt.links.new(mu2.outputs[0], cmb2.inputs['X']); mv2 = nt.nodes.new('ShaderNodeMath'); mv2.operation = 'MULTIPLY'; mv2.inputs[1].default_value = 0.8
        nt.links.new(sep.outputs['Y'], mv2.inputs[0]); nt.links.new(mv2.outputs[0], cmb2.inputs['Y'])
        sz = nt.nodes.new('ShaderNodeTexNoise'); sz.inputs['Scale'].default_value = 2.5; sz.inputs['Detail'].default_value = 6; nt.links.new(cmb2.outputs['Vector'], sz.inputs['Vector'])
        ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'ADD'; nt.links.new(mw.outputs['Result'], ad.inputs[0]); nt.links.new(sz.outputs['Fac'], ad.inputs[1]); ad.inputs[1].default_value = 0
        prog = nt.nodes.new('ShaderNodeMath'); prog.operation = 'GREATER_THAN'; prog.inputs[1].default_value = 0.98
        sp = nt.nodes.new('ShaderNodeMath'); sp.operation = 'MULTIPLY_ADD'; sp.inputs[1].default_value = 0.6; sp.inputs[2].default_value = 0.0
        nt.links.new(sz.outputs['Fac'], sp.inputs[0]); ad2 = nt.nodes.new('ShaderNodeMath'); ad2.operation = 'MULTIPLY_ADD'; nt.links.new(mw.outputs['Result'], ad2.inputs[0]); ad2.inputs[1].default_value = 0.7; nt.links.new(sp.outputs[0], ad2.inputs[2])
        nt.links.new(ad2.outputs[0], prog.inputs[0])
        cz = nt.nodes.new('ShaderNodeMix'); cz.data_type = 'RGBA'; nt.links.new(prog.outputs[0], cz.inputs['Factor']); nt.links.new(bkol, cz.inputs[6]); cz.inputs[7].default_value = ST.srgb('#3a302a')
        bkol = cz.outputs[2]
        wm = nt.nodes.new('ShaderNodeMix'); wm.data_type = 'RGBA'; nt.links.new(bi.outputs['Fac'], wm.inputs['Factor']); nt.links.new(kol, wm.inputs[6]); nt.links.new(bkol, wm.inputs[7]); kol = wm.outputs[2]
        b.inputs['Roughness'].default_value = 0.6
    nt.links.new(kol, b.inputs['Base Color'])
    if tn:
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = K.get('relief', 0.9); nt.links.new(uvm.outputs['UV'], tn.inputs['Vector'])
        nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m


def mat_lisc(L):
    m = bpy.data.materials.new('liscie'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'kol'
    b.inputs['Roughness'].default_value = L.get('szorstkosc', 0.5); b.inputs['Specular IOR Level'].default_value = L.get('polysk', 0.35)
    if L.get('sheen'): b.inputs['Sheen Weight'].default_value = L['sheen']
    nt.links.new(at.outputs['Color'], b.inputs['Base Color'])
    tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = L.get('przeswit_nasyc', 1.0); hs.inputs['Value'].default_value = 1.1
    nt.links.new(at.outputs['Color'], hs.inputs['Color']); nt.links.new(hs.outputs['Color'], tr.inputs['Color'])
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = L.get('przeswit', 0.28)
    nt.links.new(b.outputs['BSDF'], mx.inputs[1]); nt.links.new(tr.outputs['BSDF'], mx.inputs[2])
    out = nt.nodes['Material Output']; nt.links.new(mx.outputs['Shader'], out.inputs['Surface'])
    return m


def mat_prosty(nazwa, kolor, szorstkosc=0.4, sheen=0.0):
    m = bpy.data.materials.new(nazwa); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = ST.srgb(kolor); b.inputs['Roughness'].default_value = szorstkosc
    if sheen: b.inputs['Sheen Weight'].default_value = sheen
    return m


def kule(srodki, promienie, kolory, m, nazwa='owoce', seg=8, pier=6):
    """Wiele małych kul w jednej siatce z kolorem w atrybucie (owoce)."""
    th = np.linspace(0, math.pi, pier + 1); ph = np.linspace(0, math.tau, seg, endpoint=False)
    U = np.array([[math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a)] for a in th for b in ph])
    Fq = []
    for i in range(pier):
        for j in range(seg): a0 = i * seg + j; a1 = i * seg + (j + 1) % seg; Fq.append([a0, a1, a1 + seg, a0 + seg])
    Fq = np.array(Fq); nu = len(U)
    V = (np.asarray(srodki)[:, None, :] + np.asarray(promienie)[:, None, None] * U[None]).reshape(-1, 3)
    F = (Fq[None] + (np.arange(len(srodki)) * nu)[:, None, None]).reshape(-1, 4)
    C = np.repeat(np.asarray(kolory), nu, axis=0)
    return siatka(nazwa, V, F, m, atr={'kol': ('FLOAT_COLOR', np.concatenate([C, np.ones((len(C), 1))], 1))})


def mat_atr_kol(nazwa, szorstkosc=0.35, sss=0.0):
    m = bpy.data.materials.new(nazwa); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'kol'; nt.links.new(at.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = szorstkosc
    if sss: b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Scale'].default_value = 0.2
    return m


PLATEK = profil_lisc([0, .15, .35, .6, .8, .93, 1], [.12, .36, .5, .55, .5, .34, 0], 0.08)   # płatek (zaokrąglony, lekko wklęsły)


def w_dziurze(G, ob, P):
    """Jakaranda (21.11, karta §3 S3 i wzór panel 4): punkty P (N×3) w prześwicie na wylot albo w łuku pod koroną. Prześwit = walec wzdłuż osi kamery
    wokół losowego (x, z) w obrysie (dziury=(n, r_min, r_max) w ułamkach H; osobne ziarno, główny los bez zmian); łuk = parabola nad nasadą
    (luk=(z w osi, z na brzegu, półszerokość), ułamki H; wąski pas pnia zostaje)."""
    H = G['H']; P = np.asarray(P); x, z = P[:, 0], P[:, 2]; w = np.zeros(len(P), bool)
    lk = G.get('luk')
    if lk:
        xf, zf = np.abs(x) / H, z / H; w |= (xf < lk[2]) & (zf < lk[0] - (lk[0] - lk[1]) * np.clip(xf / lk[2], 0, 1) ** 2)
    dz = G.get('dziury')
    if dz:
        if '_dziury' not in G:
            r2 = np.random.default_rng(G['ziarno'] + 997); C = []
            while len(C) < int(dz[0]):
                zc = r2.uniform(ob.z0 + 0.12 * (ob.z1 - ob.z0), ob.z1); l, r = ob.szer(zc); xc = r2.uniform(-l, r) * 0.98
                C.append((xc, zc, r2.uniform(dz[1], dz[2]) * H))
            G['_dziury'] = np.array(C)
        for xc, zc, rc in G['_dziury']: w |= (x - xc) ** 2 + (z - zc) ** 2 < rc * rc
    return w


def swiece(G, K, konce, rng, ob):
    """Kasztanowiec (21.11, karta §5.3): stojące stożkowe kwiatostany („świece”) z drobnych kremowych kulek na końcach pędów z przodu korony,
    w pasie wysokości z0–z1 (ułamki H), osobno (odstęp w płaszczyźnie widoku ≥ odstep·H); oś pionowa z odchyleniem ≤ ok. 20°, wysunięta nad liście."""
    H = G['H']; L, rb = K['dl'] * H, K['szer'] * H / 2; wyb = []
    for g in konce:
        p = g.P[-1]
        if not (K['z0'] * H <= p[2] <= K['z1'] * H) or p[1] > 0 or abs(p[0]) > K.get('x_max', 9) * H: continue
        if all((p[0] - q[0]) ** 2 + (p[2] - q[2]) ** 2 >= (K['odstep'] * H) ** 2 for q in wyb): wyb.append(p)
        if len(wyb) >= K['n']: break
    kol = [lin(h) for h in K['kolory']]; S, R, KK = [], [], []
    for p in wyb:
        os_ = nrm(GORA + np.array([rng.uniform(-0.3, 0.3) + p[0] / H * 0.25, rng.uniform(-0.2, 0.0), 0.0])); u = prostopadly(os_); v = np.cross(os_, u)
        b = p + os_ * K.get('wysun', 0.3) * L * 0.5 + np.array([0, -K.get('przod', 0.0) * H, 0]); dl = L * rng.uniform(0.88, 1.12)
        for j in range(K['kulek']):
            t = rng.uniform() ** 0.8; rc = rb * (1 - t) ** 0.85; a = rng.uniform(0, math.tau)
            S.append(b + os_ * t * dl + (u * math.cos(a) + v * math.sin(a)) * rc * math.sqrt(rng.uniform(0.3, 1.0)))
            R.append(K['r_kw'] * rng.uniform(0.75, 1.2) * (1 - 0.45 * t)); KK.append(kol[rng.integers(len(kol))] * rng.uniform(0.95, 1.03))
        for j in range(int(K.get('rdzen', 0))):   # rdzeń: gęsty rząd kul w osi (świeca jedną plamą, bez szpar między kulkami)
            t = j / K['rdzen'] * 0.9; S.append(b + os_ * t * dl); R.append(max(K['r_kw'], rb * (1 - t) ** 0.85 * 0.8)); KK.append(kol[0] * 0.97)
    print(f'SWIECE: {len(wyb)} z {len(konce)} końców pędów')
    if not S: return
    m = mat_atr_kol('swiece', K.get('szorstkosc', 0.5), K.get('sss', 0.15))
    if K.get('emisja'):   # świecenie własne (21.11, AK6): cień między kulkami nie dzieli świecy na wiele plam w przybliżeniu
        nt = m.node_tree; bs = nt.nodes['Principled BSDF']; at = [n for n in nt.nodes if n.type == 'ATTRIBUTE'][0]
        nt.links.new(at.outputs['Color'], bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = K['emisja']
    kule(np.array(S), np.array(R), np.array(KK), m, nazwa='swiece')


def kwiaty(G, gal, rng, ob):
    """Kwiaty na końcach pędów (róża: 5 płatków od jaśniejszej nasady do różu i żółty środek; bez: płaskie baldachy z drobnych kremowych kwiatków;
    pąki): płatki jako karty z kolorem w wierzchołkach (materiał liści), środki i baldachy jako kulki."""
    K = G.get('kwiaty')
    if not K: return
    konce = [g for g in gal if g.poz == K.get('poz', 3) and g.L() > 1.5]; rng.shuffle(konce)
    if K.get('zewn'):   # jakaranda (21.11): grona tylko na końcach pędów w zewnętrznej powłoce korony i z przodu (widoczne z kamery, nie w środku)
        def zewn(p): l, r = ob.szer(p[2]); return max(ob.rho(p), -p[1] / max(1e-6, (l + r) / 2 * ob.gl * G.get('plaski', 1.0)))
        konce = [g for g in konce if zewn(g.P[-1]) > K['zewn'] and g.P[-1][2] > K.get('z_min', 0.0) * G['H']]   # z_min: dolny brzeg korony w zieleni liści (wzór)
    if G.get('dziury') or G.get('luk'): konce = [g for g, w in zip(konce, w_dziurze(G, ob, np.array([g.P[-1] for g in konce]).reshape(-1, 3))) if not w]
    if K.get('baldach') and K.get('odstep'):   # jarzębina (22.11, karta §5.5): kiście osobno (odstęp środków w płaszczyźnie widoku ≥ odstep·H), nie wyżej niż z_max·H,
        H = G['H']; wyb = []                     # tylko z przodu (y ≤ y_max·H) i |x| ≤ x_max·H; bez odstep (jakaranda, bez) wybór jak dotąd
        for g in konce:
            p = g.P[-1]
            if p[2] > K.get('z_max', 9) * H or p[1] > K.get('y_max', 9) * H or abs(p[0]) > K.get('x_max', 9) * H: continue
            if all((p[0] - q.P[-1][0]) ** 2 + (p[2] - q.P[-1][2]) ** 2 >= (K['odstep'] * H) ** 2 for q in wyb): wyb.append(g)
            if len(wyb) >= K['n']: break
        konce = wyb; print(f'KISCIE: {len(wyb)}')
    if K.get('swieca'): return swiece(G, K, konce, rng, ob)
    Vt, Ft = PLATEK; nvt = len(Vt); V, F, C = [], [], []; S, R, KK = [], [], []
    baza, czubek = lin(K.get('nasada', K['kolory'][0])), [lin(h) for h in K['kolory']]; srod = lin(K.get('srodek', '#e8c040'))
    # drzewo mądrości (projekt 3.12): grupy barw kwiatów (np. 1/3 fiolet jakarandy, 1/3 niebieski, 1/3 turkus), losowane osobnym generatorem, żeby
    # kształt i układ kwiatów zostały jak w jakarandzie; grupy_na: 'baldach' (całe grono w jednej barwie) albo 'kwiat' (każdy kwiatek osobno)
    KG = [[lin(h) for h in g] for g in K['grupy']] if K.get('grupy') else None; rg = np.random.default_rng(K.get('grupy_ziarno', 7)); na_kw = K.get('grupy_na', 'baldach') == 'kwiat'
    for i, g in enumerate(konce[:K['n']]):
        p, t, _ = g.w(g.L()); zew = nrm(np.array([p[0], p[1], 0.0]) + 1e-6)
        n = nrm(zew * 0.55 + np.array([0, -K.get('ku_widzowi', 0.65), 0]) + GORA * 0.45 + rng.normal(size=3) * 0.25)
        if K.get('baldach'):   # baldach: płaski talerz drobnych kwiatków skierowany w górę i do widza
            n = nrm(GORA * 0.8 + np.array([0, -0.4, 0]) + rng.normal(size=3) * 0.15); u = prostopadly(n); v = np.cross(n, u); p = p + zew * K.get('wysun', 0.0) + GORA * K.get('wysun', 0.0) * 0.5
            jasn = 1.0
            if K.get('brzeg'):   # jakaranda (21.11, E1): jaśniejsze grona na brzegu sylwetki (wzór: jasny lawendowy obrys); wokół prześwitów nie pomagało (r11: brzeg prześwitów L 37 → 38)
                jasn = 1.0 + K['brzeg'] * float(np.clip((ob.rho(np.array([p[0], 0.0, p[2]])) - 0.8) / 0.2, 0, 1))
            gb = KG[rg.integers(len(KG))] if KG else czubek
            for q in range(K['baldach']):
                a = rng.uniform(0, math.tau); r = K['r'] * math.sqrt(rng.uniform(0, 1)); c = p + n * 0.4 + (u * math.cos(a) + v * math.sin(a)) * r - n * 0.12 * (r / K['r']) ** 2
                pal = KG[rg.integers(len(KG))] if KG and na_kw else gb
                S.append(c); R.append(K.get('r_kw', 0.32) * rng.uniform(0.8, 1.2)); KK.append(pal[rng.integers(len(czubek)) % len(pal)] * rng.uniform(0.92, 1.05) * jasn)
            continue
        if rng.uniform() < K.get('paki', 0.0):   # pąk: wydłużona kulka w barwie płatka
            S.append(p + t * 0.5); R.append(K['dl'] * 0.32); KK.append(czubek[0] * 0.8); continue
        p = p + n * K.get('wysun', 0.0)   # kwiat nad liśćmi (nie zasłonięty)
        u = prostopadly(n); v = np.cross(n, u); dl = K['dl'] * rng.uniform(0.85, 1.15); kol = czubek[rng.integers(len(czubek))]; o0 = rng.uniform(0, math.tau)
        for j in range(K.get('platki', 5)):
            a = o0 + j / K.get('platki', 5) * math.tau; ax = nrm((u * math.cos(a) + v * math.sin(a)) * math.cos(0.35) + n * math.sin(0.35)); no = nrm(n - ax * np.dot(n, ax)); by = np.cross(no, ax)
            loc = Vt * np.array([dl, dl, dl]); P = p + n * 0.15 + loc[:, 0:1] * ax + loc[:, 1:2] * by + loc[:, 2:3] * no
            F.append(Ft + len(V) * nvt); V.append(P)
            C.append(np.array([baza + (kol - baza) * min(1.0, tt / 0.55) for tt in Vt[:, 0]]))
        S.append(p + n * 0.25); R.append(dl * K.get('r_srodka', 0.26)); KK.append(srod)
    if V:
        V = np.concatenate(V); F = np.concatenate(F); C = np.concatenate(C)
        siatka('platki', V, F, mat_lisc(dict(G['lisc'], przeswit=K.get('przeswit', 0.35), polysk=0.3, szorstkosc=0.5, sheen=0.25)), atr={'kol': ('FLOAT_COLOR', np.concatenate([C, np.ones((len(C), 1))], 1))}, gladko=False)
    if S: kule(np.array(S), np.array(R), np.array(KK), mat_atr_kol('srodki', 0.5, 0.1), nazwa='srodki')


def owoce(G, gal, rng):
    O = G.get('owoce')
    if not O: return
    konce = [g for g in gal if g.poz == O.get('poz', 2) and g.L() > 2]
    rng.shuffle(konce); S, Rr, K = [], [], []
    kol = [lin(h) for h in O['kolory']]
    for g in konce[:O['n']]:
        p, t, _ = g.w(g.L() * rng.uniform(0.7, 0.95))
        c = p + np.array([0, -0.6, -O.get('nizej', 1.0)])
        for q in range(O['w_gronie']):
            off = rng.normal(size=3) * np.array([O['rozrzut'], O['rozrzut'] * 0.7, O['rozrzut'] * 0.6]); S.append(c + off)
            Rr.append(O['r'] * rng.uniform(0.85, 1.1)); K.append(kol[rng.integers(len(kol))] * rng.uniform(0.85, 1.1))
    if S: kule(np.array(S), np.array(Rr), np.array(K), mat_atr_kol('owoce', O.get('szorstkosc', 0.3), O.get('sss', 0.1)))


# ---------- gatunki ----------
def profil_wzoru(nazwa):
    d = json.load(open(os.path.join(REPO, 'studio', 'krytyk', 'seed-pilot', *(nazwa.split('/') if '/' in nazwa else ('drzewa-r1', nazwa)))))   # 'kat/plik.json': względem seed-pilot
    pr = np.array(d['profil_z_lewy_prawy']); k = 5   # wygładzenie (średnia ruchoma), żeby kępy robiły guzy obrysu, a nie szum maski
    pz = pr[:, 0]; pl = np.convolve(np.pad(pr[:, 1], k // 2, mode='edge'), np.ones(k) / k, 'valid'); pp = np.convolve(np.pad(pr[:, 2], k // 2, mode='edge'), np.ones(k) / k, 'valid')
    return [(z, l, r) for z, l, r in zip(pz, pl, pp)]


def profil_partia1(nazwa, okno=0.035, kx=1.0, wygl=3, os_pnia=0.0, sym=False):
    """Obrys z profilu wzoru partii 1 (`studio/krytyk/seed-pilot/rosliny-partia1/profil-<gatunek>.json`, 17.11): półszerokość w lewo i w prawo
    względem środka pnia (os_pnia: przesunięcie środka pnia od osi profilu w ułamku H; oś profilu to kotwica maski, nie pień), obwiednia końców pięter
    (maksimum w oknie ±okno wysokości), lekko wygładzona; zęby pięter robią gałęzie na wysokościach pięter (`pietra_partia1`), nie obrys."""
    d = json.load(open(os.path.join(REPO, 'studio', 'krytyk', 'seed-pilot', 'rosliny-partia1', nazwa)))
    pr = np.array(sorted(d['profil_z_lewy_prawy'])); z = pr[:, 0]; l = pr[:, 1] + os_pnia; r = pr[:, 2] - os_pnia
    if sym: l = r = (l + r) / 2
    def obw(h):
        e = np.array([np.clip(h, 0.003, None)[np.abs(z - zi) <= okno].max() for zi in z])
        return np.convolve(np.pad(e, wygl // 2, mode='edge'), np.ones(wygl) / wygl, 'valid')
    el, er = obw(l), obw(r)
    return [(float(a), float(b) * kx, float(c) * kx) for a, b, c in zip(z, el, er)]


def pietra_partia1(nazwa):
    """Wysokości końców pięter wzoru (z/H) po lewej i po prawej (`profil-<gatunek>.json`: pietra_lewe_z, pietra_prawe_z)."""
    d = json.load(open(os.path.join(REPO, 'studio', 'krytyk', 'seed-pilot', 'rosliny-partia1', nazwa)))
    return list(d['pietra_lewe_z']), list(d['pietra_prawe_z'])


def pien_jeden(H, r0, pochyl=0.0):
    return lambda rng: [(np.array([pochyl, 0, 1.0]), H, r0)]


def GATUNKI():
    G = {}
    # --- brzoza brodawkowata (Betula pendula): wzór 10.11; smukły biały pień do czubka, gałęzie łukami w górę i na zewnątrz, gałązki zwisające
    G['brzoza'] = dict(
        prosty_do=float(WAR.get('pd', 0.22)), pien_widoczny=(float(WAR.get('pwz', 0.85)), float(WAR.get('pwx', 5.0))),   # 12.11 (test rdzen, dzięcioł): pień czytelny w osi nasady
        H=146, plik='r_brzoza', ziarno=7, obrys=lambda H, rng: Obrys(profil_wzoru(WAR.get('prof', 'brzoza-narz/profil-brzoza13.json')), H, gl=0.7, guzy=14, amp=float(WAR.get('amp', 0.2)), rng=rng, kx=float(WAR.get('kx', 1.08))),
        pnie=pien_jeden(146 * 0.97, float(WAR.get('r0', 3.2)), -0.03), pien_koniec=float(WAR.get('pkon', 0.08)), pien_wyk=float(WAR.get('pwyk', 1.1)), rozszerzenie=float(WAR.get('roz', 0.7)), rozszerzenie_h=float(WAR.get('rozh', 4.0)), pochyl=-0.03, esowate=0.02,
        seg=[6, 3.0, 2.0, 1.2], foto=[0.004, 0.004, 0.0, 0.0], grav=[0.0, 0.1, 0.28, 0.6], wob=[0.012, 0.07, 0.12, 0.16], rtip=[0.3, 0.12, 0.07, 0.04], grav_wyk=1.6,
        g1=[dict(n=28, od=float(WAR.get('g1od', 0.27)), do=0.93, kat_z=[0.2, 0.5, 0.95], kat=[72, 54, float(WAR.get('katg', 40))], kat_los=10, dl_z=[0.2, 0.4, 0.6, 0.8, 0.97], dl=[0.44, 0.44, 0.4, float(WAR.get('dl8', 0.32)), 0.12], rr=0.42, rmax=1.15, stop=1.0),
            ],
        bialy1=float(WAR.get('b1', 0.0)), pusto=(float(WAR.get('pz', 0.36)), float(WAR.get('pr', 9.0))), plaski=float(WAR.get('plaski', 0.4)), naprzemian=float(WAR.get('napr', 0.35)), dopelnij=dict(D=float(WAR.get('dopD', 4.0)), n=int(WAR.get('dopN', 1500)), od=float(WAR.get('dopOd', 0.3)), q0=float(WAR.get('q0', 0.55))),
        g2=dict(gest=0.6, od=float(WAR.get('g2od', 0.2)), kat=(35, 60), dl=0.5, dl_max=18, rr=0.55, rmax=0.38, stop=1.04, w_gore=0.0),
        g3=dict(gest=0.95, od=0.12, kat=(25, 50), dl=0.45, dl_max=5.5, dl_min=2.5, rr=0.6, rmax=float(WAR.get('g3r', 0.14)), stop=1.07),
        lisc=dict(typ='brzoza', dl=float(WAR.get('ldl', 2.05)), sz_k=0.95, gest=float(WAR.get('lgest', 1.05)), od=0.1, od2=0.45, od_poz=2, kat=(35, 70), opad=0.6, wygiecie=0.18, ogonek=0.4,
                  kolory=WAR.get('kol', '#4e7a00/#5e9000/#6ea600/#82bc06/#96d014').split('/'), cien=WAR.get('cien', '#2a4806'), swiatlo=WAR.get('swiatlo', '#c4d860'), sw_brzeg=float(WAR.get('swb', 0.55)), sw_slonce=0.3, cien_glab=0.2, rozrzut=float(WAR.get('rozrzut', 0.03)), rozrzut_brzeg=float(WAR.get('rzb', 0.0)), brzeg_lisc=float(WAR.get('bl', 0.0)), ku_swiatlu=float(WAR.get('ks', 0.0)), los_norm=float(WAR.get('ln', 0.35)),
                  przeswit=float(WAR.get('przeswit', 0.68)), polysk=float(WAR.get('polysk', 0.3)), szorstkosc=float(WAR.get('szorst', 0.4)), sheen=float(WAR.get('sheen', 0.1))),
        kora=dict(tex='bark_willow_02', barwa='#8a8580', galazki='#6e5446', brzoza=True, biel=WAR.get('biel', '#f6efdd'), nasada=float(WAR.get('nas', 70.0)), relief=0.6, przet=float(WAR.get('przet', 0.47)), plamy=float(WAR.get('plamy', 0.55)), przet_kol=WAR.get('pk', '#4e463f'), przet_u=float(WAR.get('pu', 1.1)), przet_v=float(WAR.get('pv', 2.8))),
        eks=float(WAR.get('eks', 0.32)), nieb=float(WAR.get('nieb', 1.6)), sw=float(WAR.get('sw', 0.85)),
    )
    # --- sosna zwyczajna, młoda (Pinus sylvestris ok. 20 lat; w grze „Young pine”): prosty pień, rudy w górze, okółki 5 gałęzi, końce gałęzi
    # wygięte w górę, igły w gęstych pędzlach na końcach pędów (kępy z prześwitami), korona stożkowo-zaokrąglona, niebieskawa zieleń
    # Sosna 21.11 (karta krytyka studio/krytyk/seed-pilot/sosna-KARTA.md): dzisiejszy przepis zostaje jako sos0 (liczby zamiast WAR.get)
    # i idzie do tlo_z: drzewo_2 („sosna-parasol”, tlo_drzewa) i p_sosna (scena.py) budują się przez tlo(), które bierze tlo_z, więc się nie zmienią.
    sos0 = dict(
        prosty_do=0.22, pien_widoczny=(0.45, 3.5),
        H=108, plik='r_sosna', ziarno=11, obrys=lambda H, rng: Obrys([(0, .03, .03), (0.16, .05, .05), (0.22, .3, .3), (0.36, .36, .36), (0.55, .31, .31), (0.74, .22, .22), (0.9, .11, .11), (1.0, .02, .02)], H, gl=0.8, guzy=12, amp=0.3, rng=rng),
        pnie=pien_jeden(108 * 0.98, 2.3), pien_koniec=0.1, pien_wyk=1.0, rozszerzenie=0.4, rozszerzenie_h=3.0, pochyl=0.01, esowate=0.008,
        seg=[6, 2.5, 1.6, 1.0], foto=[0.004, 0.022, 0.03, 0.04], grav=[0.0, 0.04, 0.05, 0.05], wob=[0.01, 0.06, 0.12, 0.15], rtip=[0.3, 0.14, 0.08, 0.05], grav_wyk=1.2,
        g1=[dict(n=40, okolki=5, od=0.2, do=0.95, kat_z=[0.2, 0.6, 0.95], kat=[84, 68, 38], kat_los=8, dl_z=[0.2, 0.45, 0.7, 0.95], dl=[0.42, 0.38, 0.26, 0.08], rr=0.38, rmax=0.85, stop=1.0)],
        plaski=0.6,
        g2=dict(gest=0.42, od=0.3, kat=(35, 65), dl=0.45, dl_max=11, rr=0.6, rmax=0.3, stop=1.03, w_gore=0.15),
        g3=dict(gest=0.55, od=0.35, kat=(25, 50), dl=0.5, dl_max=3.5, dl_min=1.5, rr=0.65, rmax=0.1, stop=1.06, w_gore=0.25),
        dopelnij=dict(D=4.5, n=900, od=0.25, q0=0.5),
        lisc=dict(typ='igla', dl=2.8, sz=0.4, gest=1.1, od=0.35, od2=0.6, od_poz=2, w_pedzlu=10, kat=(18, 62), opad=0.05, pedzel_jeden=True, igla_grad=1.3, czubek=0.1,
                  kolory=['#3e6a46', '#4a784c', '#56824e', '#38623f', '#5e8a52'], cien='#284832', swiatlo='#c8d690', sw_brzeg=0.75, sw_slonce=0.4, cien_glab=0.3, rozrzut=0.1,
                  przeswit=0.3, polysk=0.4, szorstkosc=0.45, sheen=0.15),
        kora=dict(tex='pine_bark', barwa='#e8a878', galazki='#7a5232', relief=1.2, nasyc=1.1, jasn=1.25, kontrast=0.2, tile=4.0),
        eks=0.2, nieb=1.4, sw=0.9,
    )
    Ws = lambda k, d: float(WAR.get(k, d))
    G['sosna'] = dict(sos0, tlo_z=sos0,
        pien_widoczny=(Ws('pwz', 0.7), Ws('pwx', 5.0)), ziarno=int(Ws('zs', 11)),
        obrys=lambda H, rng: Obrys(profil_partia1('profil-sosna.json', okno=Ws('okno', 0.02), kx=Ws('kx', 1.0), os_pnia=Ws('osp', 0.0097)), H,
                                   gl=Ws('gl', 0.8), guzy=int(Ws('guzy', 12)), amp=Ws('amp', 0.3), rng=rng),
        pnie=pien_jeden(108 * 0.98, Ws('pr0', 4.5)), pien_wyk=Ws('spwyk', 1.0), rozszerzenie=Ws('roz', 0.75), rozszerzenie_h=Ws('rozh', 5.0),
        nasada_gl=(Ws('sngl', 0.5), Ws('sngh', 6.0), Ws('sngk', 0.3)),   # 21.11 artysta: przód grubej nasady nie wystaje pod kotwicę (P3), jak dąb i lipa
        g1=[dict(sos0['g1'][0], rr=Ws('grr', 0.38), rmax=Ws('grm', 0.85), kat=[84, Ws('k6', 72), Ws('k95', 50)], dl=[0.42, 0.40, Ws('d7', 0.36), Ws('d95', 0.16)])],
        dopelnij=dict(sos0['dopelnij'], n=int(Ws('dn', 500)), q0=Ws('dq0', 0.6)),
        lisc=dict(sos0['lisc'], dl=Ws('ldl', 2.2), od2=Ws('lod2', 0.6), gest=Ws('lgest', 1.2), w_pedzlu=int(Ws('wp', 16)), kat=(Ws('ik0', 28), Ws('ik1', 72)), igla_grad=Ws('sig', 1.3),
                  pompon=(dict(r=Ws('pmr', 0.55), n=Ws('pmn', 14), w=Ws('pmw', 3.0), f=Ws('pmf', 0.35), b=Ws('pmb', 0.6)) if Ws('pom', 0) else None),
                  kolory=WAR.get('kol', '#35631c/#407020/#4a7921/#305b19/#518123').split('/'), cien=WAR.get('cien', '#203f10'),
                  swiatlo=WAR.get('swiatlo', '#a0b45c'), sw_brzeg=Ws('swb', 0.75), cien_glab=Ws('cglab', 0.45)),
        kora=dict(sos0['kora'], barwa=WAR.get('skb', '#ffcf64'), galazki=WAR.get('kg', '#8b5919'), jasn=Ws('kj', 1.28), nasyc=Ws('skn', 1.1), spec=Ws('ksp', 0.5)),
    )
    # --- dąb szypułkowy, stary (Quercus robur; „Old oak”): krótki gruby pień, w 0,4 wysokości rozwidla się w 4 kręte konary, szeroka kopulasta
    # korona z wyraźnymi kępami, ciemna zieleń, głęboko spękana szarobrązowa kora
    dab0 = dict(
        H=143, plik='r_dab', ziarno=21, obrys=lambda H, rng: Obrys([(0, .05, .05), (0.24, .07, .07), (0.3, .4, .42), (0.44, .54, .55), (0.6, .56, .55), (0.75, .48, .5), (0.88, .33, .35), (0.97, .13, .14), (1.0, .02, .02)], H, gl=0.75, guzy=16, amp=0.32, rng=rng),
        pnie=pien_jeden(143 * 0.42, 5.2, 0.04), pien_koniec=0.62, pien_wyk=1.0, rozszerzenie=0.55, rozszerzenie_h=5.0, pochyl=0.02, esowate=0.01,
        seg=[6, 3.0, 2.0, 1.2], foto=[0.004, 0.012, 0.01, 0.0], grav=[0.0, 0.035, 0.08, 0.15], wob=[0.04, 0.16, 0.2, 0.2], rtip=[2.4, 0.3, 0.1, 0.05], grav_wyk=1.5,
        g1=[dict(n=4, okolki=4, od=0.86, do=1.0, kat_z=[0.0, 1.0], kat=[40, 40], kat_los=10, dl_z=[0.0, 1.0], dl=[0.62, 0.62], rr=0.72, rmax=3.6, stop=0.98),
            dict(n=4, od=0.55, do=0.85, kat_z=[0.0, 1.0], kat=[66, 66], kat_los=10, dl_z=[0.0, 1.0], dl=[0.5, 0.5], rr=0.5, rmax=2.4, stop=1.0)],
        plaski=0.6, naprzemian=0.4,
        g2=dict(gest=0.26, od=0.2, kat=(30, 60), dl=0.55, dl_max=22, rr=0.6, rmax=1.3, stop=1.03, w_gore=0.08),
        g3=dict(gest=0.5, od=0.2, kat=(30, 60), dl=0.45, dl_max=6.0, dl_min=2.5, rr=0.55, rmax=0.22, stop=1.06),
        dopelnij=dict(D=6.0, n=800, od=0.3, q0=0.5),
        lisc=dict(typ='dab', dl=1.7, sz_k=0.62, gest=1.5, od=0.12, od2=0.55, od_poz=2, kat=(35, 75), opad=0.2, wygiecie=0.12, ogonek=0.25,
                  kolory=['#4e7e36', '#5a8a3e', '#446f30', '#669244', '#52823a'], cien='#2e4c22', swiatlo='#b0c872', sw_brzeg=0.6, sw_slonce=0.35, cien_glab=0.25, rozrzut=0.07, brzeg_lisc=0.15,
                  przeswit=0.35, polysk=0.45, szorstkosc=0.45, sheen=0.15),
        kora=dict(tex='bark_willow_02', barwa='#857a6e', galazki='#55432f', relief=1.2, tile=9.0, nasyc=0.55, jasn=0.85, kontrast=0.4),
        eks=0.4, nieb=1.7, sw=0.9,
    )
    # stary dąb według wzoru (20.11, karta `studio/krytyk/seed-pilot/dab-KARTA.md` §5a, etap A): krótki masywny pień z nasadą korzeni (0,17 i 0,25
    # szerokości sylwetki), ciepła brązowa kora, symetryczna kopuła od 0,22 wysokości bez bocznej kępy, duże klapowane liście w kępach z jasnymi wierzchołkami,
    # soczysta żółtawa zieleń. Drzewa tła (`tlo`, scena.py) zostają na dawnym przepisie (tlo_z = dab0), żeby las w głębi się nie zmienił.
    D = lambda k, d: float(WAR.get(k, d)); ds = D('dszer', 0.9)
    G['dab'] = dict(dab0, tlo_z=dab0,
        obrys=(lambda H, rng: Obrys([(z, l * D('dkx', 1.08), r * D('dkx', 1.08)) for z, l, r in profil_wzoru('dab-narz/profil-dab.json')], H, gl=0.75,
                                    guzy=int(D('dguzy', 14)), amp=D('damp', 0.12), rng=rng)) if D('dprof', 1) else
               lambda H, rng: Obrys([(0, .05, .05), (D('dkd', 0.2) - 0.03, .07, .07)] + [(z, l * ds * D('dszl', 1.0), r * ds * D('dszp', 1.0)) for z, l, r in [(D('dkd', 0.2), .12, .08), (0.24, .32, .2), (0.28, .42, .38),
                                    (0.33, .45, .41), (0.4, .48, .42), (0.47, .5, .42), (0.55, .48, .42), (0.65, .46, .36), (0.75, .39, .35), (0.85, .32, .27), (0.92, .26, .18), (0.97, .1, .09)]] + [(1.0, .01, .01)], H, gl=0.75, guzy=int(D('dguzy', 14)), amp=D('damp', 0.12), rng=rng),
        pnie=pien_jeden(143 * D('dpl', 0.36), D('dr0', 10), 0.0), pien_koniec=D('dpk', 0.6), rozszerzenie=D('droz', 0.8), rozszerzenie_h=D('drozh', 4), pochyl=0.0, esowate=0.004,
        rtip=[D('drt', 4.0), 0.4, 0.12, 0.05], wob=[0.0, 0.16, 0.2, 0.2],
        g1=[dict(dab0['g1'][0], rmax=D('dkon', 6.0)), dict(dab0['g1'][1], n=int(D('dn2', 0)), rmax=D('dkon', 6.0) * 0.6)],
        pien_kolumna=(D('dpkz', 0.3), D('dpkx', 9)), nasada_gl=(D('dngl', 0.35), D('dngh', 12.0), D('dngk', 0.3)),
        lisc=dict(dab0['lisc'], dl=D('dl', 6), gest=D('dgest', 0.4), sz_k=0.7, opad=0.15, wygiecie=0.1,
                  kolory=['#5a8800', '#4c7a00', '#689400', '#447000', '#588400'], cien=WAR.get('dcien', '#0e1e00'), swiatlo=WAR.get('dsw', '#c4d838'), polysk=D('dpol', 0.15), sheen=0.0,
                  sw_brzeg=D('dswb', 0.15), sw_slonce=D('dsws', 0.3), cien_glab=D('dglab', 0.3), rozrzut=0.08, brzeg_lisc=0.12,
                  przytnij=(profil_wzoru('dab-narz/profil-dab.json'), D('dprk', 1.0)) if D('dprz', 1) else None, przeswit=D('dprzes', 0.2),
                  kepy=dict(r=D('dkr', 10), odstep=D('dodst', 0.85), wyc=D('dwyc', 0.92), sw=D('dksw', 0.55), cien=D('dkc', 1.0), gora=D('dgora', 0.6), slonce=0.5)),
        kora=dict(dab0['kora'], galazki=WAR.get('dgal', '#3e2f1e'), barwa=WAR.get('dkora', '#b08a3a'), nasyc=D('dkn', 1.3), jasn=D('dkj', 0.8), relief=1.6, kontrast=0.5),
        eks=D('eks', 0.2), nieb=D('nieb', 1.5), sw=D('sw', 0.9),
        korekta=(D('dkk', 1.14), D('dkh', 3.0), D('dkl', 0.1), 45.0),   # 20.11 (K2, T1): korekta zieleni po renderze (korekta_barwy.py); w hex materiału AgX dawał odwrotny skutek
    )
    # --- klon zwyczajny (Acer platanoides): prosty pień do 0,45 wysokości, kilka wznoszących się przewodników, gęsta jajowata korona z kępami,
    # liście dłoniaste pięcioklapowe, soczysta zieleń, szarobrązowa kora z drobnymi podłużnymi spękaniami
    G['klon'] = dict(
        prosty_do=0.22, pien_widoczny=(float(WAR.get('pwz', 0.45)), float(WAR.get('pwx', 3.5))),   # 12.11 (test rdzen, dzięcioł): pień czytelny w osi nasady
        H=140, plik='r_klon', ziarno=31, obrys=lambda H, rng: Obrys([(0, .04, .04), (0.26, .06, .06), (0.31, .32, .33), (0.46, .41, .41), (0.62, .42, .41), (0.78, .35, .34), (0.9, .21, .2), (0.98, .06, .06), (1.0, .01, .01)], H, gl=0.75, guzy=14, amp=0.28, rng=rng),
        pnie=pien_jeden(140 * 0.62, 3.6), pien_koniec=0.3, pien_wyk=1.0, rozszerzenie=0.45, rozszerzenie_h=4.0, pochyl=-0.01, esowate=0.008,
        seg=[6, 3.0, 2.0, 1.2], foto=[0.004, 0.02, 0.01, 0.0], grav=[0.0, 0.03, 0.08, 0.16], wob=[0.015, 0.09, 0.14, 0.16], rtip=[1.0, 0.2, 0.08, 0.05], grav_wyk=1.5,
        g1=[dict(n=4, od=0.82, do=1.0, kat_z=[0.0, 1.0], kat=[26, 26], kat_los=10, dl_z=[0.0, 1.0], dl=[0.5, 0.5], rr=0.7, rmax=2.2, stop=0.98),
            dict(n=12, od=0.5, do=0.85, kat_z=[0.3, 0.6], kat=[62, 52], kat_los=10, dl_z=[0.3, 0.6], dl=[0.42, 0.38], rr=0.45, rmax=1.4, stop=1.0)],
        plaski=0.6, naprzemian=0.3,
        g2=dict(gest=0.42, od=0.2, kat=(30, 58), dl=0.55, dl_max=24, rr=0.55, rmax=0.8, stop=1.03, w_gore=0.08),
        g3=dict(gest=0.6, od=0.15, kat=(30, 55), dl=0.45, dl_max=6.0, dl_min=2.5, rr=0.55, rmax=0.18, stop=1.06),
        dopelnij=dict(D=5.0, n=1100, od=0.3, q0=0.5),
        lisc=dict(typ='klon', dl=2.1, sz_k=1.0, gest=1.25, od=0.12, od2=0.55, od_poz=2, kat=(35, 75), opad=0.15, wygiecie=0.1, ogonek=0.5,
                  kolory=['#5a9a3a', '#66a644', '#4e8e34', '#72ae4c', '#5ea040'], cien='#2c5422', swiatlo='#bcd87c', sw_brzeg=0.6, sw_slonce=0.35, cien_glab=0.3, rozrzut=0.07,
                  przeswit=0.4, polysk=0.45, szorstkosc=0.45, sheen=0.15),
        kora=dict(tex='bark_brown_02', barwa='#a8a094', galazki='#5e4a3a', relief=0.9, nasyc=0.5),
        eks=float(WAR.get('eks', 0.2)), nieb=1.4, sw=0.9,
    )
    # --- lipa drobnolistna (Tilia cordata; w grze „Linden”, karta `studio/krytyk/seed-pilot/lipa-KARTA.md`, etap A 20.11): szkielet klonu (prosty pień,
    # przewodniki do czubka) z gałęziami od 0,14 wysokości, gęsta jajowata kopuła z profilu wzoru (panel 2), sercowate liście w kępach,
    # soczysta średnia zieleń z głębokimi cieniami, ciepła szarooliwkowa kora; mechanizmy nowego dębu (przycięcie do profilu, kępy, korekta po renderze)
    G['lipa'] = dict(G['klon'], H=140, plik='r_lipa', ziarno=int(D('lz', 51)), prosty_do=0.12, pien_widoczny=None,
        obrys=lambda H, rng: Obrys([(z, l * D('lkx', 1.08), r * D('lkx', 1.08)) for z, l, r in profil_wzoru('drzewa2-narz/profil-lipa.json')], H, gl=0.75,
                                   guzy=int(D('lguzy', 14)), amp=D('lamp', 0.12), rng=rng),
        pnie=pien_jeden(140 * D('lpl', 0.62), D('lr0', 4.2)), pien_koniec=D('lpk', 0.3), rozszerzenie=D('lroz', 0.7), rozszerzenie_h=D('lrozh', 4.0), pochyl=0.0, esowate=0.006,
        g1=[dict(G['klon']['g1'][0], rmax=D('lkon1', 2.6)),
            dict(G['klon']['g1'][1], n=int(D('ln2', 20)), od=D('lg1od', 0.14), kat_z=[0.2, 0.6], kat=[D('lkat', 35), 50], dl_z=[0.2, 0.6], dl=[0.44, 0.4], rmax=D('lkon2', 1.8))],
        pien_kolumna=(D('lpkz', 0.1), D('lpkx', 6)), nasada_gl=(D('lngl', 0.5), D('lngh', 8.0), D('lngk', 0.3)),
        lisc=dict(typ='leszczyna2', dl=D('ldl', 3.4), sz_k=0.8, gest=D('lgest', 2.0), od=0.12, od2=0.55, od_poz=2, kat=(35, 75), opad=0.15, wygiecie=0.1, ogonek=0.3, los_norm=0.45,
                  kolory=['#4c7a00', '#406c00', '#5a8600', '#386200', '#4a7600'], cien=WAR.get('lcien', '#1c3400'), swiatlo=WAR.get('lsw', '#b4cc40'), polysk=D('lpol', 0.15), sheen=0.0,
                  sw_brzeg=D('lswb', 0.15), sw_slonce=D('lsws', 0.3), cien_glab=D('lglab', 0.25), rozrzut=0.08, brzeg_lisc=0.12, szorstkosc=0.45,
                  przytnij=(profil_wzoru('drzewa2-narz/profil-lipa.json'), D('lprk', 1.0)) if D('lprz', 1) else None, przeswit=D('lprzes', 0.15),
                  kepy=dict(r=D('lkr', 7), odstep=D('lodst', 0.85), wyc=D('lwyc', 1.3), sw=D('lksw', 0.5), cien=D('lkc', 0.7), gora=D('lgora', 0.5), slonce=0.5)),
        kora=dict(dab0['kora'], galazki=WAR.get('lgal', '#3e3220'), barwa=WAR.get('lkora', '#76664a'), nasyc=D('lkn', 1.15), jasn=D('lkj', 0.5), relief=1.2, kontrast=0.4),
        eks=D('eks', 0.6), nieb=D('nieb', 1.5), sw=D('sw', 0.9),
        korekta=(D('lkk', 1.04), D('lkh', 4.5), D('lkl', -0.2), 45.0),
    )
    # --- topola (Populus; w grze „Poplar”, karta `studio/krytyk/seed-pilot/topola-KARTA.md`, etap A 20.11): przepis lipy z wyższym przewodnikiem, węższym
    # jajem (1,85) z profilu wzoru (panel 2), cienkim ciemnobrązowym pniem, większymi sercowatymi liśćmi i ciemniejszą zielenią
    G['topola'] = dict(G['lipa'], plik='r_topola', ziarno=int(D('tz', 61)), prosty_do=0.14,
        obrys=lambda H, rng: Obrys([(z, l * D('tkx', 1.06), r * D('tkx', 1.06)) for z, l, r in profil_wzoru('drzewa2-narz/profil-topola.json')], H, gl=0.75,
                                   guzy=int(D('tguzy', 14)), amp=D('tamp', 0.12), rng=rng),
        pnie=pien_jeden(140 * D('tpl', 0.8), D('tr0', 2.8)), pien_koniec=D('tpk', 0.25), rozszerzenie=D('troz', 0.45), rozszerzenie_h=3.0,
        g1=[dict(G['klon']['g1'][0], kat=[18, 18], rmax=D('tkon1', 1.6)),
            dict(G['klon']['g1'][1], n=int(D('tn2', 18)), od=D('tg1od', 0.2), kat_z=[0.2, 0.6], kat=[D('tkat', 45), 35], dl_z=[0.2, 0.6], dl=[0.34, 0.3], rmax=D('tkon2', 1.2))],
        pien_kolumna=(D('tpkz', 0.15), D('tpkx', 4)), nasada_gl=(0.6, 6.0, 0.3),
        lisc=dict(G['lipa']['lisc'], typ='leszczyna', dl=D('tdl', 3.8), gest=D('tgest', 2.0),
                  kolory=['#3e6800', '#345c00', '#4a7600', '#2c5200', '#3c6600'], cien=WAR.get('tcien', '#0a1600'), swiatlo=WAR.get('tsw', '#9cba40'),
                  sw_slonce=D('tsws', 0.3), cien_glab=D('tglab', 0.3), sw_brzeg=D('tswb', 0.4),
                  przytnij=(profil_wzoru('drzewa2-narz/profil-topola.json'), 1.0),
                  kepy=dict(G['lipa']['lisc']['kepy'], r=D('tkr', 8), wyc=D('twyc', 1.3), cien=D('tkc', 0.8))),
        kora=dict(G['lipa']['kora'], barwa=WAR.get('tkora', '#5e4a2c'), galazki='#33281a', jasn=D('tkj', 0.4), nasyc=D('tkn', 1.0)),
        korekta=(D('tkk', 1.26), D('tkh', 3.0), D('tkl', 0.1), 45.0),
    )
    # --- jakaranda (Jacaranda mimosifolia; w grze „Jacaranda”, legendarna; karta `studio/krytyk/seed-pilot/jakaranda-KARTA.md`, etap A 21.11): przepis lipy
    # z krótkim grubym pniem rozwidlonym na ok. 0,21 H w 3 konary, szerokim kloszem z profilu wzoru (panel 4, wys./szer. 0,68), pierzastymi listkami
    # w oliwkowej zieleni, ciepłobrązową korą i chmurą niebieskawofioletowych gron (kwiaty() w trybie baldach) na prawie wszystkich końcach pędów
    G['jakaranda'] = dict(G['lipa'], plik='r_jakaranda', ziarno=int(D('jz', 71)), prosty_do=0.1, px=D('jpx', 2.3),   # px 2,3: mała wersja ay ok. 335 (P1: bufor pc1920 ≤ 1,1)
        obrys=lambda H, rng: Obrys([(z, l * D('jkx', 1.04), r * D('jkx', 1.04)) for z, l, r in profil_wzoru('drzewa2-narz/profil-jakaranda.json')], H, gl=0.75,
                                   guzy=int(D('jguzy', 16)), amp=D('jamp', 0.14), rng=rng),
        pnie=pien_jeden(140 * D('jpl', 0.33), D('jr0', 5.6)), pien_koniec=D('jpk', 0.7), rozszerzenie=D('jroz', 0.3), rozszerzenie_h=4.0, pochyl=0.0, esowate=0.004,
        rtip=[D('jrt', 3.6), 0.3, 0.1, 0.05], wob=[0.0, 0.12, 0.16, 0.16],
        g1=[dict(n=int(D('jn1', 3)), od=0.82, do=1.0, kat_z=[0.0, 1.0], kat=[D('jkat', 42), D('jkat', 42)], kat_los=8, dl_z=[0.0, 1.0], dl=[D('jdl1', 0.6), D('jdl1', 0.6)],
                 rr=0.72, rmax=D('jkon1', 4.2), stop=0.98),
            dict(n=int(D('jn2', 6)), od=D('jg2od', 0.75), do=0.95, kat_z=[0.0, 1.0], kat=[D('jkat2', 62), D('jkat2', 62)], kat_los=10, dl_z=[0.0, 1.0], dl=[0.5, 0.5], rr=0.5, rmax=D('jkon2', 2.4), stop=1.0)],
        naprzemian=D('jnap', 0.5), plaski=0.6,
        pien_kolumna=(D('jpkz', 0.36), D('jpkx', 9)), nasada_gl=(0.5, 8.0, 0.3),
        dziury=(D('jdn', 160), D('jdr0', 0.015), D('jdr1', 0.045)) if D('jdn', 160) else None, luk=(D('jlz', 0.40), D('jlb', 0.27), D('jla', 0.45)) if D('jlz', 0.40) else None,
        lisc=dict(G['lipa']['lisc'], typ='jarzebina', dl=D('jldl', 4.6), sz_k=D('jszk', 0.45), gest=D('jgest', 0.15), pierzasty=int(D('jpp', 4)), opad=0.25,
                  kolory=['#6a7a1e', '#5e6e16', '#76862a', '#566612', '#6c7c20'], cien=WAR.get('jcien', '#2a3406'), swiatlo=WAR.get('jsw', '#b4c060'),
                  przytnij=(profil_wzoru('drzewa2-narz/profil-jakaranda.json'), D('jprk', 1.0)),
                  kepy=dict(G['lipa']['lisc']['kepy'], r=D('jlkr', 8))),
        kwiaty=dict(n=int(D('jkn', 6000)), poz=int(D('jkpoz', 3)), zewn=D('jkz', 0.55), z_min=D('jkzmin', 0.3), baldach=int(D('jkb', 28)), r=D('jkr', 3.8), r_kw=D('jkrk', 0.65), wysun=D('jkw', 1.0), brzeg=D('jkbrz', 0.35),
                    kolory=WAR.get('jkol', '#6a2ab2/#8e58d8/#3c2280/#5c24a2/#a888ec').split('/')),
        kora=dict(G['lipa']['kora'], barwa=WAR.get('jkora', '#c88a1c'), galazki='#4a3018', nasyc=D('jkn2', 2.2), jasn=D('jkj', 0.6)),
        eks=D('eks', 0.45), nieb=D('nieb', 0.85), sw=D('sw', 1.6),
        korekta=(D('jkk', 0.85), D('jkh', 5.0), D('jkl', -0.15), 45.0),
    )
    # --- drzewo mądrości (bonus pomocnika „Tree of Wisdom”, pokaz drawDrzewoM; karta `studio/krytyk/seed-pilot/drzewo-madrosci-KARTA.md`, 25.11): przepis jakarandy
    # (krótki gruby pień rozwidlony nisko w konary) z grubszym skręconym pniem, ciepłą korą ze złotymi żyłkami, zieloną kopułą bez kwiatów i zwisającymi pasmami
    # (madrosci()); wartości startowe z bramki (drzewa2-narz/bramka-madrosci.py: wzór szer./wys. ok. 1,09, pasma 0,41/0,37/0,22, L* p10/p50/p90 30/61/91)
    # 25.11 r3 (zmiana metody po r0–r2, przekazanie pkt 2–6): korona z samych pasm (mbl=1) w głębokich barwach (jasne tylko końce listków), splecione pnie
    # (mps pni, spirala mso/msp), grubsze konary (mkon), rury tylko do rzędu mrd (bez plątaniny gałązek), złote żyłki jako świecące linie (zylki_linie),
    # korzenie-rury po ziemi (korzenie), mały ciemny kopczyk z mchem, większe niebieskofioletowe grzybki; wartości domyślne = baza r2 v0 z tymi zmianami
    _ps = max(1, int(D('mps', 3)))
    G['drzewo_madrosci_wierzba'] = dict(G['jakaranda'], plik='drzewo_madrosci_wierzba', ziarno=int(D('mz', 91)), px=D('mpx', 3.4), kwiaty=None, dziury=None, luk=None,
        pnie=(lambda rng, _n=_ps, _L=140 * D('mpl', 0.55), _r=D('mr0', 14) * D('mpr', 0.5): [(np.array([0.0, 0.0, 1.0]), _L, _r)] * _n),
        splot=(D('mso', 1.1), D('msp', 9.0)) if _ps > 1 else None, nasada_gl=None,
        pien_koniec=D('mpk', 0.6), rozszerzenie=D('mroz', 1.6), rozszerzenie_h=6.0, esowate=D('mes', 0.02),
        g1=[dict(g, n=max(1, round(g['n'] * D('mg1', 1.0) / _ps)), rmax=g['rmax'] * D('mkon', 1.7)) for g in G['jakaranda']['g1']],
        rury_do=int(D('mrd', 2)), konary_tnij=D('mkt2', 0.7), podloga=-0.5,
        lisc=dict(G['jakaranda']['lisc'], typ='jarzebina', dl=D('mldl', 3.8), gest=D('mgest', 0.12), kolory={'z': ['#6aa040', '#5c9436', '#78ae4a', '#4f8a30', '#82b850'], 't': ['#4f9e78', '#3f8f86', '#62b08a', '#4a8a6a', '#78c09a'],
                          'n': ['#3f8f96', '#357f92', '#4fa0a8', '#2f7286', '#5cb4b4'],
                          'w': ['#5c9a3a', '#6cae48', '#3f9e86', '#4cb4a8', '#7e9ae0', '#9a8ad8'],
                          'v': ['#8cc850', '#9ad060', '#7cbc44', '#3fb8c8', '#2fa8c0', '#48c0d0', '#7a86e8', '#9a7ce0', '#8a96f0'],
                          'x': ['#4aa820', '#5cb82c', '#3c9818', '#0fa0b0', '#0890a8', '#18b0c0', '#14a4b8', '#5048d8', '#6a3cd0', '#4a5ae0']}[WAR.get('mlk', 'z')],   # v (2.12 r5, uwaga pkt 8): barwy wzoru z bramki (h* zieleni 122, turkusu 200, fioletu 262), 3/3/3; x (2.12 r6): te same odcienie mocniej nasycone (r5 miało medianę nasycenia 0,28 przy 0,58 we wzorze), turkus 4/10 jak udział turkusu we wzorze w (2.12, uwaga pkt 8): kopuła w barwach wzoru: zieleń, turkus, fiolet   # mlk: paleta kopuły (z zieleń, t zielono-turkusowa, n turkusowo-niebieska; 25.11 r1: zielona kopuła zasłaniała pasma)
                  cien=WAR.get('mcien', {'v': '#1e3c4c', 'x': '#0c3040'}.get(WAR.get('mlk', 'z'), '#24461a')), swiatlo=WAR.get('msw', {'z': '#c8ec7a', 't': '#8ee0c0', 'n': '#8ad8e8', 'w': '#b8f0d0', 'v': '#e0f8e8', 'x': '#7ee0c8'}[WAR.get('mlk', 'z')])),
        kora=dict(G['jakaranda']['kora'], barwa=WAR.get('mkora', '#a8743a'), galazki='#4a3018', nasyc=D('mkn', 1.3), jasn=D('mkj', 0.75)),
        zylki=dict(sila=D('mzs', 8.0), prog=D('mzp', 0.85), skala=D('mzsk', 0.35), znieks=D('mzd', 9.0), kolor=WAR.get('mzk', '#ffb43a')) if D('mzy', 0) else None,   # stare żyłki w shaderze (plama, r2), tylko z mzy=1
        zylki_linie=dict(n=int(D('mzn', 5)), r=D('mzr', 0.45), sila=D('mzl', 12.0), skret=D('mzt', 0.6), kolor=WAR.get('mzk', '#ffb43a')) if D('mzn', 5) else None,
        korzenie=dict(n=int(D('mkrn', 7)), dl=(D('mkrl0', 0.2), D('mkrl1', 0.45)), r=D('mkrw', 0.8), h0=D('mkrh', 0.1)) if D('mkrn', 7) else None,
        bez_lisci=D('mbl', 1), madrosci=dict(n=D('mn', 900), srodek=D('msr', 0.22), na_kon=D('mnk', 4), rozrzut=D('mrz', 0.04), krople_r=D('mkrr', 0.006), z_od=D('mzod', 0.42), dl=(D('mdl0', 0.22), D('mdl1', 0.55)), grav=D('mgr', 0.25), luk=D('mluk', 0.85), z_min=D('mzmin', 0.1), lisc=D('mls', 3.0),
                      udzial=(D('muz', 0.34), D('mut', 0.45), D('muf', 0.21)), mieszaj=D('mmx', 0.25), koniec=D('mkon0', 0.4), wys=D('mpz', 1.5), dol_ziel=D('mdz', 0.4),
                      zielen=(WAR.get('mkz0', '#2e6a24'), WAR.get('mkz', '#6fb040')), turkus=(WAR.get('mkt0', '#0c6a7c'), WAR.get('mkt', '#2fb0b8')), fiolet=(WAR.get('mkf0', '#1c4aa0'), WAR.get('mkf', '#4f80e0')),
                      em_sila=D('mem', 0.4), em_kon=D('mek', 1.2), em0=D('me0', 0.05), krople=D('mkr', 0.05), krople_em=D('mkre', 1.5), krople_kol=['#ffc23a', '#ffb02a', '#ffd04a', '#ffc23a', '#5fe4f0'],
                      banki=[(-0.05, 0.86), (-0.28, 0.62), (0.26, 0.66)], banka_r=D('mbr', 0.055), banka_em=D('mbe', 10.0),
                      grzybki=D('mgn', 20), grzybki_kol=['#3a56c8', '#5a3fc0', '#2f70c8', '#4a48c0'], grzybki_em=D('mge', 0.5), grzybki_sk=D('mgs', 1.1), grzybki_kepy=int(D('mgk', 5)), z_los=D('mzl2', 0.15),
                      kopiec_r=D('mkpr', 0.2), kopiec_h=D('mkph', 0.08), kopiec_kol=WAR.get('mkpk', '#33461a'), mech=int(D('mmo', 60))),
        eks=D('eks', 0.3), nieb=D('nieb', 0.6), sw=D('sw', 1.3), korekta=None,
    )
    # --- drzewo mądrości (projekt 3.12, zastępuje wierzbę z pasmami z 25.11–3.12, która zostaje wyżej jako drzewo_madrosci_wierzba): „Wziąć drzewo
    # jakarandy takie jakie jest … Randomowo 1/3 kolor zostaje, 1/3 kolor niebieski i 1/3 kolor turkusowy. Dołożyć krążący oksygen jak mamy w obecnym
    # drzewie”. Kształt, ziarno, liście, kora i układ gron = jakaranda (grupy barw losuje osobny generator); większy px, bo pokaz drawDrzewoM jest na
    # cały ekran. Krążący tlen, poświata i iskry rysuje gra (drawDrzewoM) wokół każdego sprite'a. Niebieski i turkus = paleta fioletu jakarandy
    # z tym samym nasyceniem i jasnością w barwie 220° i 180° (HSV; turkus jasność × 0,9). mgn: 'baldach' (grono w jednej barwie) albo 'kwiat';
    # mlg 1: także listki w 3 grupach (oliwka jakarandy, niebieski, turkus), bo projekt mówi o „listkach”.
    _fio, _nieb, _turk = ('#6a2ab2', '#8e58d8', '#3c2280', '#5c24a2', '#a888ec'), ('#2a59b2', '#5888d8', '#224c80', '#2451a2', '#88b2ec'), ('#26a09e', '#4fc2be', '#1f736a', '#20928f', '#7ad4cc')
    G['drzewo_madrosci'] = dict(G['jakaranda'], plik='drzewo_madrosci', px=D('mpx', 3.4),
        kwiaty=dict(G['jakaranda']['kwiaty'], grupy=[_fio, _nieb, _turk], grupy_na=WAR.get('mgrp', 'baldach')),
        lisc=dict(G['jakaranda']['lisc'], grupy=[dict(kolory=G['jakaranda']['lisc']['kolory']), dict(kolory=list(_nieb), cien='#0c1a40', swiatlo='#a8c4f0'),
                                                  dict(kolory=list(_turk), cien='#06302c', swiatlo='#a0e4dc')]) if D('mlgr', 0) else G['jakaranda']['lisc'],
    )
    # --- kasztanowiec (Aesculus hippocastanum; w grze „Horse chestnut”, legendarny; karta `studio/krytyk/seed-pilot/kasztan-KARTA.md`, etap A 21.11):
    # przepis nowego dębu (gruby krótki pień, rozłożyste konary, gęsta szeroka kopuła z profilu wzoru, panel 2, wys./szer. 0,76), duże dłoniaste
    # liście w nasyconej zieleni z głębokimi cieniami, ciemnobrązowa kora i ok. 10 kremowych stożkowych świec kwiatów w górnej połowie (swiece())
    G['kasztan'] = dict({k: v for k, v in G['dab'].items() if k != 'tlo_z'}, plik='r_kasztan', ziarno=int(D('xz', 81)), px=D('xpx', 2.0),
        obrys=lambda H, rng: Obrys([(z, l * D('xkx', 1.06), r * D('xkx', 1.06)) for z, l, r in profil_wzoru('drzewa2-narz/profil-kasztan.json')], H, gl=0.75,
                                   guzy=int(D('xguzy', 16)), amp=D('xamp', 0.08), rng=rng),
        pnie=pien_jeden(143 * D('xpl', 0.34), D('xr0', 7.5), 0.0), pien_koniec=D('xpk', 0.6), rozszerzenie=D('xroz', 0.8), rozszerzenie_h=D('xrozh', 4),
        rtip=[D('xrt', 3.2), 0.35, 0.12, 0.05],
        g1=[dict(G['dab']['g1'][0], rmax=D('xkon', 4.8)), dict(G['dab']['g1'][1], n=int(D('xn2', 2)), rmax=D('xkon', 4.8) * 0.6)],
        pien_kolumna=(D('xpkz', 0.26), D('xpkx', 8)),
        lisc=dict(G['dab']['lisc'], typ='kasztan', dl=D('xdl', 12.0), sz_k=1.0, gest=D('xgest', 0.15), opad=0.2,
                  kolory=['#4e7e1a', '#40700f', '#5c8c24', '#386612', '#4a7a18'], cien=WAR.get('xcien', '#0a1c00'), swiatlo=WAR.get('xsw', '#9cc85a'),
                  sw_brzeg=D('xswb', 0.9), sw_slonce=D('xsws', 0.3), cien_glab=D('xglab', 0.35),
                  przytnij=(profil_wzoru('drzewa2-narz/profil-kasztan.json'), D('xprk', 1.0)), przeswit=D('xprzes', 0.2),
                  kepy=dict(G['dab']['lisc']['kepy'], r=D('xkr', 10), cien=D('xkc', 1.0))),
        kwiaty=dict(swieca=1, n=int(D('xsn', 10)), poz=int(D('xspoz', 3)), zewn=D('xsz', 0.6), z0=D('xsz0', 0.40), z1=D('xsz1', 0.72), x_max=D('xsx', 0.33), dl=D('xsdl', 0.115), szer=D('xssz', 0.065),
                    odstep=D('xsod', 0.13), wysun=D('xsw2', 0.5), przod=D('xspr', 0.07), emisja=D('xsem', 1.0), kulek=int(D('xsk', 220)), r_kw=D('xsr', 0.9), rdzen=int(D('xsrd', 24)),
                    kolory=WAR.get('xskol', '#b4ac80/#aca272/#bcb48c/#a69a68').split('/')),
        kora=dict(G['dab']['kora'], barwa=WAR.get('xkora', '#a07a30'), galazki='#3a2814', nasyc=D('xkn', 1.6), jasn=D('xkj', 0.75)),
        eks=D('eks', 0.5), nieb=D('nieb', 1.5), sw=D('sw', 0.9),
        korekta=(D('xkk', 1.45), D('xkh', 0.0), D('xkl', -0.35), D('xkl0', 60.0), 62.0),
        brzeg2d=(D('xbp', 0.015), D('xbl', 7.0)) if D('xbl', 7.0) else None,   # 5. liczba: świece bez korekty (korekta_barwy.py)
    )
    # --- jarzębina (Sorbus aucuparia): smukły pień, wznoszące się gałęzie, luźna nieregularna korona, liście pierzaste (6–7 par listków),
    # pomarańczowoczerwone baldachogrona owoców, gładka srebrzystoszara kora
    jarz_stara = dict(   # dawny przepis (do 22.11): zostaje jako baza drzewa tła drzewo_11 (tlo_z), sprite r_jarzebina ma nowy przepis niżej
        prosty_do=0.22, pien_widoczny=(float(WAR.get('pwz', 0.45)), float(WAR.get('pwx', 2.5))), pien_kolumna=(float(WAR.get('pkz', 0.45)), float(WAR.get('pkx', 2.0))),   # 12.11 (test rdzen, dzięcioł): pień czytelny w osi nasady
        H=131, plik='r_jarzebina', ziarno=41, obrys=lambda H, rng: Obrys([(0, .03, .03), (0.3, .05, .05), (0.35, .27, .28), (0.5, .36, .36), (0.68, .35, .34), (0.84, .25, .24), (0.95, .1, .1), (1.0, .01, .01)], H, gl=0.75, guzy=14, amp=0.3, rng=rng),
        pnie=pien_jeden(131 * 0.9, 2.6, 0.02), pien_koniec=0.12, pien_wyk=1.0, rozszerzenie=0.4, rozszerzenie_h=3.0, pochyl=0.02, esowate=0.012,
        seg=[6, 3.0, 2.0, 1.2], foto=[0.004, 0.016, 0.01, 0.0], grav=[0.0, 0.04, 0.12, 0.2], wob=[0.015, 0.09, 0.14, 0.16], rtip=[0.3, 0.14, 0.07, 0.04], grav_wyk=1.5,
        g1=[dict(n=20, od=0.3, do=0.94, kat_z=[0.3, 0.6, 0.95], kat=[62, 46, 28], kat_los=10, dl_z=[0.3, 0.5, 0.75, 0.95], dl=[0.38, 0.4, 0.3, 0.1], rr=0.45, rmax=1.1, stop=1.0)],
        plaski=0.55, naprzemian=0.3,
        g2=dict(gest=0.45, od=0.2, kat=(30, 58), dl=0.5, dl_max=18, rr=0.55, rmax=0.4, stop=1.03),
        g3=dict(gest=0.7, od=0.15, kat=(30, 55), dl=0.45, dl_max=5.5, dl_min=2.5, rr=0.6, rmax=0.14, stop=1.06),
        dopelnij=dict(D=6.0, n=800, od=0.3, q0=0.5),
        lisc=dict(typ='jarzebina', dl=float(WAR.get('ldl', 5.6)), sz_k=float(WAR.get('szk', 0.55)), gest=float(WAR.get('lgest', 0.22)), brzeg_lisc=float(WAR.get('bl', 0.2)), od=0.15, od2=0.5, od_poz=2, kat=(35, 70), opad=0.3, wygiecie=0.1, ogonek=0.3, pierzasty=int(WAR.get('pp', 4)),
                  kolory=['#5c9a46', '#6aa852', '#4e8a3a', '#78b25a', '#5a9844'], cien='#2c5226', swiatlo='#c4dc8c', sw_brzeg=0.7, sw_slonce=0.4, cien_glab=float(WAR.get('cg', 0.45)), rozrzut=float(WAR.get('rozrzut', 0.2)),
                  przeswit=0.4, polysk=0.45, szorstkosc=0.45, sheen=0.15),
        owoce=dict(n=int(WAR.get('on', 80)), poz=3, w_gronie=30, r=0.78, rozrzut=1.7, nizej=0.8, kolory=['#e2481c', '#ec5a1e', '#d23c18', '#f06a24'], szorstkosc=0.25, sss=0.15),
        kora=dict(tex='tree_bark_03', barwa='#b4b0a8', galazki='#6a5a4c', relief=0.6, nasyc=0.25, jasn=0.85),
        eks=float(WAR.get('eks', -0.08)), nieb=1.4, sw=0.9,
    )
    # --- jarzębina (Sorbus aucuparia; w grze „Rowan”, karta `studio/krytyk/seed-pilot/jarzebina-KARTA.md`, etap A 22.11): przepis jakarandy (szkielet lipy,
    # obrys z profilu wzoru, panel 2, wys./szer. 1,54, przycięcie, kępy, łuk pod koroną, korekta po renderze); pień rozwidlony na ok. 0,33 H
    # (przewodnik i 2 boczne konary), pierzaste listki w nasyconej żółtozieleni, ciepła szarobrązowa kora i ok. 19 pomarańczowych kiści (kwiaty() w trybie
    # baldach z odstępem) w zewnętrznej powłoce na 0,42–0,90 H
    G['jarzebina'] = dict(G['lipa'], H=131, plik='r_jarzebina', ziarno=int(D('qz', 41)), prosty_do=0.1, px=D('qpx', 2.0), tlo_z=jarz_stara,
        obrys=lambda H, rng: Obrys([(z, l * D('qkx', 1.008), r * D('qkx', 1.008)) for z, l, r in profil_wzoru('drzewa2-narz/profil-jarzebina.json')], H, gl=0.75,
                                   guzy=int(D('qguzy', 12)), amp=D('qamp', 0.101), rng=rng),
        pnie=pien_jeden(131 * D('qpl', 0.6), D('qr0', 2.553)), pien_koniec=D('qpk', 0.3), rozszerzenie=D('qroz', 0.5), rozszerzenie_h=4.0, pochyl=0.0, esowate=0.004,
        g1=[dict(n=int(D('qn1', 2)), od=D('qg1od', 0.53), do=D('qg1do', 0.6), kat_z=[0.0, 1.0], kat=[D('qkat', 38), D('qkat', 38)], kat_los=5, dl_z=[0.0, 1.0], dl=[D('qdl1', 0.5), D('qdl1', 0.5)],
                 rr=0.7, rmax=D('qkon1', 2.4), stop=1.0, strony=0.3),
            dict(n=int(D('qn2', 10)), od=D('qg2od', 0.62), do=0.97, kat_z=[0.0, 1.0], kat=[D('qkat2', 50), 35], kat_los=10, dl_z=[0.0, 1.0], dl=[D('qdl2', 0.36), 0.22], rr=0.5, rmax=D('qkon2', 1.4), stop=1.0)],
        naprzemian=D('qnap', 0.5), plaski=0.6,
        g2=dict(G['lipa']['g2'], gest=D('qg2', 0.42)), g3=dict(G['lipa']['g3'], gest=D('qg3', 0.2453)), dopelnij=dict(G['lipa']['dopelnij'], n=int(D('qdn', 372))),   # mniej pędów: duże pierzaste liście czytelne pojedynczo (wzór)
        pien_kolumna=(D('qpkz', 0.36), D('qpkx', 5)), nasada_gl=(0.5, 8.0, 0.3),
        dziury=None, luk=(D('qlz', 0.46), D('qlb', 0.31), D('qla', 0.28)) if D('qlz', 0.46) else None,
        lisc=dict(G['lipa']['lisc'], typ='jarzebina', dl=D('qldl', 6.305), sz_k=D('qszk', 0.4), gest=D('qgest', 0.05), pierzasty=int(D('qpp', 5)), opad=0.25,
                  kolory=WAR.get('qkol', '#6a8a10/#5e7e08/#769618/#52720a/#6c8c14').split('/'), cien=WAR.get('qcien', '#263e04'), swiatlo=WAR.get('qsw', '#c4d23e'),
                  sw_slonce=D('qsws', 0.3), cien_glab=D('qglab', 0.4574), sw_brzeg=D('qswb', 0.3),
                  przytnij=(profil_wzoru('drzewa2-narz/profil-jarzebina.json'), D('qprk', 1.0)), przytnij_czubek=D('qprt', 0) >= 0.5,
                  przytnij_szum=(D('qpsa', 0.2931), D('qpsn', 12), D('qpsz', 5), D('qpsp', 2.0)) if D('qpsa', 0.2931) > 0 else None,
                  kepy=dict(G['lipa']['lisc']['kepy'], r=D('qkr', 10.83), odstep=D('qodst', 0.85), wyc=D('qwyc', 1.3))),
        kwiaty=dict(n=int(D('qkn', 20)), poz=int(D('qkpoz', 3)), zewn=D('qkz', 0.6), z_min=D('qkzmin', 0.46), z_max=D('qkzmax', 0.9), odstep=D('qkod', 0.07), y_max=D('qky', 0.0),
                    x_max=D('qkx2', 0.22), baldach=int(D('qkb', 40)), r=D('qkr2', 5.3), r_kw=D('qkrk', 0.85), wysun=D('qkw', 2.5),
                    kolory=WAR.get('qkkol', '#8a4404/#985010/#783a02/#a05a0c/#8e4808').split('/')),
        kora=dict(G['lipa']['kora'], barwa=WAR.get('qkora', '#94805a'), galazki='#3e3220', nasyc=D('qkn2', 1.8), jasn=D('qkj', 1.041)),
        eks=D('eks', 0.5993), nieb=D('nieb', 1.913), sw=D('sw', 0.6854),
        korekta=(D('qkk', 1.0), D('qkh', 4.959), D('qkl', -0.4291), D('qkl0', 60.0), 0.0, D('qok', 1.0), D('qoh', 0.0), D('qol', 0.0)) if D('qkor', 1) else None,
    )
    # --- leszczyna (Corylus avellana; w grze krzew): 8 pni z jednej nasady rozchodzących się wachlarzem i łukiem na zewnątrz, gęsta zaokrąglona
    # korona od ok. 1/4 wysokości, duże okrągławe liście z ostrym czubkiem, orzechy w zielonych okrywach, gładka szarobrązowa lśniąca kora
    def pnie_leszczyny(rng):
        out = []
        for k in range(8):
            az = k / 8 * math.tau + rng.uniform(-0.3, 0.3); kat = math.radians(rng.uniform(6, 26))
            d = np.array([math.sin(kat) * math.cos(az), math.sin(kat) * math.sin(az) * 0.6, math.cos(kat)])
            out.append((d, 98 * rng.uniform(0.6, 0.85), rng.uniform(1.1, 1.6)))
        return out
    G['leszczyna'] = dict(
        H=98, plik='r_leszczyna', ziarno=51, obrys=lambda H, rng: Obrys([(0, .12, .12), (0.18, .28, .28), (0.38, .43, .43), (0.58, .47, .47), (0.76, .41, .4), (0.9, .26, .25), (0.98, .08, .08), (1.0, .01, .01)], H, gl=0.8, guzy=14, amp=0.28, rng=rng),
        pnie=pnie_leszczyny, pien_koniec=0.2, pien_wyk=1.0, rozszerzenie=0.2, rozszerzenie_h=2.0, pochyl=0.0, esowate=0.0,
        seg=[4, 2.5, 1.8, 1.1], foto=[0.0, 0.012, 0.0, 0.0], grav=[0.03, 0.05, 0.12, 0.2], wob=[0.04, 0.09, 0.14, 0.16], rtip=[0.3, 0.12, 0.07, 0.04], grav_wyk=1.4,
        g1=[dict(n=7, na_dl=False, od=0.3, do=0.95, kat_z=[0.2, 0.9], kat=[55, 40], kat_los=12, dl_z=[0.2, 0.9], dl=[0.3, 0.2], rr=0.6, rmax=0.8, stop=1.0)],
        plaski=0.6,
        g2=dict(gest=0.5, od=0.2, kat=(30, 58), dl=0.5, dl_max=14, rr=0.6, rmax=0.35, stop=1.03),
        g3=dict(gest=0.6, od=0.2, kat=(30, 55), dl=0.45, dl_max=4.5, dl_min=2.0, rr=0.6, rmax=0.12, stop=1.06),
        dopelnij=dict(D=4.5, n=1300, od=0.15, q0=0.45),
        lisc=dict(typ='leszczyna2', dl=float(WAR.get('ldl', 2.0)), sz_k=float(WAR.get('szk', 0.82)), gest=float(WAR.get('lgest', 1.4)), los_norm=float(WAR.get('ln', 0.6)), brzeg_lisc=float(WAR.get('bl', 0.15)), od=0.12, od2=0.45, od_poz=2, kat=(40, 80), opad=0.25, wygiecie=0.12, ogonek=0.35,
                  kolory=['#5e9636', '#6aa040', '#548a30', '#76aa48', '#62983a'], cien='#2c4e1c', swiatlo='#c4dc84', sw_brzeg=0.6, sw_slonce=0.35, cien_glab=0.3, rozrzut=0.07,
                  przeswit=0.4, polysk=0.4, szorstkosc=0.45, sheen=0.15),
        owoce=dict(n=16, poz=3, w_gronie=3, r=0.75, rozrzut=0.5, nizej=0.6, kolory=['#a7b45a', '#b8b864', '#9aa84e'], szorstkosc=0.5, sss=0.0),
        kora=dict(tex='trident_maple_bark', barwa='#b8a898', galazki='#6e5844', relief=0.5, nasyc=0.6, jasn=1.1),
        eks=0.05, nieb=1.4, sw=0.9,
    )
    # --- świerk pospolity, młody (Picea abies; „Spruce sapling”): wąski stożek, okółki gałęzi prawie poziomo z lekkim zwisem i podniesionymi końcami,
    # krótkie igły dookoła pędów (szczotki), ciemna zieleń z jaśniejszymi przyrostami na końcach
    G['swierk_m'] = dict(
        H=92, plik='r_swierk_m', ziarno=61, obrys=lambda H, rng: Obrys([(0, .02, .02), (0.04, .2, .2), (0.18, .21, .21), (0.4, .17, .17), (0.6, .12, .12), (0.8, .07, .07), (0.95, .02, .02), (1.0, .005, .005)], H, gl=0.9, guzy=10, amp=0.15, rng=rng),
        pnie=pien_jeden(92 * 0.99, 1.5), pien_koniec=0.08, pien_wyk=1.0, rozszerzenie=0.3, rozszerzenie_h=2.0, pochyl=0.0, esowate=0.004,
        seg=[5, 1.6, 1.0, 0.8], foto=[0.0, 0.005, 0.0, 0.0], grav=[0.0, 0.05, 0.12, 0.1], wob=[0.005, 0.04, 0.08, 0.08], rtip=[0.2, 0.08, 0.05, 0.03], grav_wyk=1.6,
        g1=[dict(n=66, okolki=6, od=0.04, do=0.97, kat_z=[0.0, 0.5, 1.0], kat=[86, 78, 50], kat_los=6, dl_z=[0.0, 0.2, 0.5, 0.8, 1.0], dl=[0.22, 0.22, 0.17, 0.09, 0.02], rr=0.4, rmax=0.45, stop=1.0)],
        plaski=0.8,
        g2=dict(gest=float(WAR.get('g2g', 1.5)), od=0.1, kat=(45, 75), dl=0.5, dl_max=7, rr=0.6, rmax=0.15, stop=1.05),
        g3=dict(gest=float(WAR.get('g3g', 0.5)), od=0.3, kat=(35, 60), dl=0.45, dl_max=2.5, dl_min=1.0, rr=0.6, rmax=0.06, stop=1.06),
        lisc=dict(typ='igla', dl=float(WAR.get('ldl', 1.5)), sz=float(WAR.get('isz', 0.3)), gest=2.2, od=0.05, od2=0.05, od_poz=1, w_pedzlu=6, kat=(45, 85), opad=0.0, pedzel_jeden=True, igla_grad=1.1, czubek=0.08,
                  kolory=['#34623f', '#3c6c48', '#2f5a3a', '#46744c', '#386642'], cien='#22402c', swiatlo='#a4c07a', sw_brzeg=0.7, sw_slonce=0.4, cien_glab=0.25, rozrzut=0.1,
                  przeswit=0.25, polysk=0.4, szorstkosc=0.45, sheen=0.1),
        kora=dict(tex='bark_platanus', barwa='#7a6250', galazki='#5a4232', relief=0.8, jasn=0.85),
        eks=float(WAR.get('eks', 0.62)), nieb=1.7, sw=0.9,
    )
    # --- świerk pospolity, dorosły (Picea abies; „Norway spruce”, 17.11, karta `studio/krytyk/seed-pilot/swierk-KARTA.md`): wzór
    # `2026-11-13-wzor-swierk-etapy.jpg` (dorosły; z wzoru tylko obrys korony, `rosliny-partia1/profil-swierk.json`). Prosty pień do czubka, ostra
    # iglica, ok. 24 okółki gałęzi I rzędu prawie poziomo (końce lekko w górę), gałązki II rzędu w płaszczyźnie gałęzi zwisające firankami, igły
    # w szczotkach na gałązkach; ciemna zieleń w głębi korony i jaśniejsze młode przyrosty na końcach; czerwonobrązowy pień z nasadą widoczny u dołu.
    G['swierk'] = dict(
        H=140, plik='r_swierk', ziarno=int(WAR.get('zs', 67)), pien_widoczny=(float(WAR.get('pwz', 0.14)), float(WAR.get('pwx', 5.0))),
        obrys=lambda H, rng: Obrys(profil_partia1('profil-swierk.json', okno=float(WAR.get('okno', 0.02)), kx=float(WAR.get('kx', 1.0)), os_pnia=0.061), H, gl=float(WAR.get('gl', 0.85)), rng=rng),
        pnie=pien_jeden(140 * 0.985, float(WAR.get('pr0', 2.8))), pien_koniec=0.05, pien_wyk=1.0, rozszerzenie=float(WAR.get('roz', 0.5)), rozszerzenie_h=float(WAR.get('rozh', 1.5)), pochyl=0.0, esowate=0.003,
        seg=[6, 2.0, 1.2, 0.8], foto=[0.0, float(WAR.get('f1', 0.008)), 0.0, 0.0], grav=[0.0, float(WAR.get('gr1', 0.03)), float(WAR.get('gr2', 0.12)), 0.1], wob=[0.004, 0.03, 0.06, 0.08], rtip=[0.2, 0.1, 0.05, 0.03], grav_wyk=1.6,
        g1=[dict(n=0, pietra=pietra_partia1('profil-swierk.json'), boki_los=float(WAR.get('bl', 0.3)), pietra_dz=float(WAR.get('pdz', 0.0)), pietra_dl=float(WAR.get('pdl', 0.0)), ukosne_obie=WAR.get('uko', '0') == '1', tyl=WAR.get('tyl', '1') == '1', przod_od=float(WAR.get('przod', 0.2)), od=0.0, do=1.0, kat_z=[0.0, 0.3, 0.7, 1.0], kat=[float(WAR.get('k0', 110)), float(WAR.get('k3', 102)), float(WAR.get('k7', 92)), 65], kat_los=5, dl_z=[0.0, 1.0], dl=[0.45, 0.45], rr=float(WAR.get('rr1', 0.22)), rmax=float(WAR.get('rm1', 0.5)), stop=1.0,
                ukosne=[float(v) for v in WAR.get('uk', '-0.8/-2.35/0.8/2.35').split('/') if v], ukosne2=[float(v) for v in WAR.get('uk2', '').split('/') if v])],
        plaski=float(WAR.get('plaski', 0.85)),
        g2=dict(gest=float(WAR.get('g2g', 1.0)), od=float(WAR.get('g2od', 0.12)), kat=(float(WAR.get('g2k', 52)), float(WAR.get('g2k', 52)) + 8), regularnie=True, dl_los=0.15, do=float(WAR.get('g2do', 1.0)), dl_wyk=float(WAR.get('g2wyk', 0.0)), dl=float(WAR.get('g2dl', 0.45)), dl_max=float(WAR.get('g2max', 9)), dl_min=float(WAR.get('g2dm', 1.5)), rr=0.5, rmax=0.2, stop=float(WAR.get('st2', 1.04)), pierzasto=1.0, los=0.08, zwis=float(WAR.get('zwis', 0.6)), ku_widzowi=float(WAR.get('ku', 70))),
        g3=dict(gest=float(WAR.get('g3g', 0.0)), od=0.25, kat=(45, 60), regularnie=True, dl_los=0.2, dl=0.45, dl_max=float(WAR.get('g3max', 2.2)), dl_min=1.0, rr=0.6, rmax=0.07, stop=float(WAR.get('st3', 1.06)), pierzasto=1.0, los=0.08, zwis=float(WAR.get('zwis3', 0.3)), ku_widzowi=float(WAR.get('ku', 70))),
        lisc=dict(typ='igla', dl=float(WAR.get('ldl', 1.2)), sz=float(WAR.get('isz', 0.32)), gest=float(WAR.get('lgest', 4.5)), grzebien=float(WAR.get('grz', 0.3)), ku_widzowi=float(WAR.get('ku', 70)), czubek_dl=float(WAR.get('czd', 0.0)), czubek_k=float(WAR.get('czk', 0.35)), od=0.0, od1=float(WAR.get('od1', 0.35)), od2=0.15, od_poz=1, w_pedzlu=int(WAR.get('wp', 2)), kat=(float(WAR.get('ik0', 45)), float(WAR.get('ik1', 65))), opad=0.0, pedzel_jeden=True, igla_grad=float(WAR.get('ig', 1.4)), czubek=0.06,
                  kolory=WAR.get('kol', '#1a4a1e/#1e5222/#18441c/#245a28/#1c4e20').split('/'), cien=WAR.get('cien', '#04100a'), swiatlo=WAR.get('swiatlo', '#7ab048'), sw_brzeg=float(WAR.get('swb', 0.6)), sw_slonce=0.35, cien_glab=float(WAR.get('cg', 0.8)), rozrzut=0.1,
                  przyrost=float(WAR.get('prz', 0.8)), przyrost_kol=WAR.get('przk', '#a8d050'), przyrost_sila=float(WAR.get('przs', 0.5)),
                  mnoz=[float(v) for v in WAR.get('kmn', '0.4/0.6/0.5').split('/')],
                  przeswit=float(WAR.get('prs', 0.25)), polysk=float(WAR.get('pol', 0.1)), szorstkosc=float(WAR.get('szo', 0.7)), sheen=0.0),
        kora=dict(tex='bark_platanus', barwa=WAR.get('skb', '#a86c48'), galazki=WAR.get('sgal', '#5a4030'), gal_od=float(WAR.get('galod', 1.2)), gal_do=float(WAR.get('galdo', 2.6)), relief=0.9, jasn=float(WAR.get('kj', 1.1))),
        eks=float(WAR.get('eks', 0.3)), nieb=float(WAR.get('nieb', 1.0)), sw=float(WAR.get('sw', 0.9)),
    )
    # --- świerk srebrzysty, dorosły (Picea pungens; „Blue spruce”, 17.11, karta `studio/krytyk/seed-pilot/swierk-srebrny-KARTA.md`): wzór
    # `2026-11-13-wzor-swierk-srebrny-etapy.jpg` (dorosły z szyszkami; z wzoru tylko obrys i piętra, `rosliny-partia1/profil-swierk_s.json`). Ten sam
    # generator co świerk pospolity: szerszy stożek (1,48), piętra poziome z końcami lekko w górę (bez firanek), igły sztywne, niebieskoszare
    # z jasnym, srebrnym nalotem na młodych przyrostach, ciemny morski odcień w głębi korony; mocny, szeroki brązowy pień z rozszerzoną nasadą.
    G['swierk_s'] = dict(G['swierk'],
        H=145, plik='r_swierk_s', ziarno=int(WAR.get('zs', 71)), pien_widoczny=(float(WAR.get('pwz', 0.14)), float(WAR.get('pwx', 7.0))),
        obrys=lambda H, rng: Obrys(profil_partia1('profil-swierk_s.json', okno=float(WAR.get('okno', 0.008)), kx=float(WAR.get('kx', 1.03)), os_pnia=-0.005), H, gl=float(WAR.get('gl', 0.85)), rng=rng),
        pnie=pien_jeden(145 * 0.985, float(WAR.get('pr0', 4.0))), pien_koniec=0.04, rozszerzenie=float(WAR.get('roz', 0.6)), rozszerzenie_h=float(WAR.get('rozh', 2.5)),
        foto=[0.0, float(WAR.get('f1', 0.015)), 0.0, 0.0], grav=[0.0, float(WAR.get('gr1', 0.02)), float(WAR.get('gr2', 0.06)), 0.06],
        g1=[dict(G['swierk']['g1'][0], pietra=pietra_partia1('profil-swierk_s.json'), kat=[float(WAR.get('k0', 100)), float(WAR.get('k3', 95)), float(WAR.get('k7', 88)), 62])],
        g2=dict(G['swierk']['g2'], gest=float(WAR.get('g2g', 1.3)), dl=float(WAR.get('g2dl', 0.28)), dl_max=float(WAR.get('g2max', 6)), zwis=float(WAR.get('zwis', 0.25))),
        lisc=dict(G['swierk']['lisc'], dl=float(WAR.get('ldl', 1.2)), kat=(float(WAR.get('ik0', 50)), float(WAR.get('ik1', 75))),
                  kolory=WAR.get('kol', '#4a6e74/#557a80/#42666c/#5e8488/#4e7278').split('/'), cien=WAR.get('cien', '#14262a'), swiatlo=WAR.get('swiatlo', '#c8dcdc'),
                  przyrost_kol=WAR.get('przk', '#d8e8e6'), przyrost_sila=float(WAR.get('przs', 0.6)), mnoz=[float(v) for v in WAR.get('kmn', '1/1/1').split('/')]),
        kora=dict(G['swierk']['kora'], tex='bark_brown_02', barwa=WAR.get('skb', '#8a5a3c'), jasn=float(WAR.get('kj', 1.0))),
    )
    # --- świerk ścięty, leżący (23.11, pkt 3 projektantki: „Bobry: drzewo wykorzystać świerk, obrócić w poziomie”; karta `studio/krytyk/seed-pilot/bobry-KARTA.md`):
    # ten sam generator, gałęzie, igły i barwy co r_swierk (ziarno 67), węższa korona (kx: na wzorze bobrów długość : wysokość ok. 3 : 1, stojący świerk 1,7 : 1),
    # ścięty u nasady (krótki pień z jasnym przekrojem i słojami), położony w Blenderze czubkiem w lewo i oświetlony biblią światła z góry jak leżące drzewo
    # (nie obrócony sprite), szyszki zwisające z gałęzi jak na wzorze. Sprite `scieta_choinka`, kotwica = środek przekroju.
    G['swierk_lezy'] = dict(G['swierk'], plik='scieta_choinka',
        obrys=lambda H, rng: Obrys(profil_partia1('profil-swierk.json', okno=float(WAR.get('okno', 0.02)), kx=float(WAR.get('kx', 0.55)), os_pnia=0.061), H, gl=float(WAR.get('gl', 0.85)), rng=rng),
        lezy=dict(ciecie=float(WAR.get('ciecie', 0.075)), yaw=float(WAR.get('yaw', -28)), szyszek=int(WAR.get('szn', 7)), szyszka=float(WAR.get('szr', 1.6)),
                  drewno=WAR.get('drewno', '#e8c690'), slój=WAR.get('sloj', '#b07a44')),
        el=float(WAR.get('el', 12)), px=float(WAR.get('px', 4.0)))
    # --- krzewy (12.11, zadanie 2): wiele pędów z jednej nasady, łukowato przewieszone; ten sam generator co drzewa
    def pnie_krzewu(n, kat, dl, r, splaszcz=0.6):
        def f(rng):
            out = []
            for k in range(n):
                az = k / n * math.tau + rng.uniform(-0.35, 0.35); a = math.radians(rng.uniform(*kat))
                out.append((np.array([math.sin(a) * math.cos(az), math.sin(a) * math.sin(az) * splaszcz, math.cos(a)]), rng.uniform(*dl), rng.uniform(*r)))
            return out
        return f
    # dzika róża (Rosa canina; wzór 2026-11-10-wzor-roza.jpg tylko jako szablon stylu): łukowate pędy, liście pierzaste 7-listkowe,
    # różowe kwiaty o 5 płatkach z jaśniejszą nasadą i żółtym środkiem, pąki, kilka owoców (szupinki)
    G['roza'] = dict(
        H=56, plik='r_roza', ziarno=71, obrys=lambda H, rng: Obrys([(0, .3, .3), (0.25, .6, .6), (0.55, .68, .68), (0.8, .55, .55), (0.95, .25, .25), (1.0, .05, .05)], H, gl=0.7, guzy=12, amp=0.3, rng=rng),
        pnie=pnie_krzewu(10, (12, 52), (40, 56), (0.55, 0.8)), pien_koniec=0.25, pien_wyk=1.0, rozszerzenie=0.0, pochyl=0.0, esowate=0.0,
        seg=[3.0, 2.0, 1.4, 0.9], foto=[0.0, 0.01, 0.0, 0.0], grav=[0.05, 0.08, 0.12, 0.15], wob=[0.06, 0.1, 0.14, 0.16], rtip=[0.18, 0.1, 0.06, 0.04], grav_wyk=1.6,
        g1=[dict(n=4, na_dl=False, od=0.35, do=0.95, kat_z=[0.0, 1.0], kat=[45, 40], kat_los=12, dl_z=[0.0, 1.0], dl=[0.3, 0.22], rr=0.6, rmax=0.4, stop=1.02)],
        plaski=0.6,
        g2=dict(gest=0.5, od=0.2, kat=(30, 60), dl=0.5, dl_max=8, rr=0.6, rmax=0.18, stop=1.04),
        g3=dict(gest=0.3, od=0.3, kat=(30, 55), dl=0.45, dl_max=3, dl_min=1.2, rr=0.6, rmax=0.08, stop=1.06),
        dopelnij=dict(D=4.0, n=500, od=0.1, q0=0.45),
        lisc=dict(typ='roza', dl=float(WAR.get('ldl', 3.8)), sz_k=0.64, gest=float(WAR.get('lgest', 0.62)), od=0.1, od2=0.3, od_poz=1, kat=(40, 80), opad=0.15, wygiecie=0.08, ogonek=0.2, pierzasty=3, brzeg_lisc=0.15,
                  kolory=['#33602c', '#3c6c34', '#2c5426', '#467838', '#36642e'], cien='#1c381a', swiatlo='#90b062', sw_brzeg=0.6, sw_slonce=0.4, cien_glab=0.3, rozrzut=0.12,
                  przeswit=0.35, polysk=0.5, szorstkosc=0.42, sheen=0.1),
        kwiaty=dict(n=int(WAR.get('kn', 44)), poz=2, dl=float(WAR.get('kdl', 3.0)), r_srodka=0.17, ku_widzowi=0.9, platki=5, nasada='#f2bccc', kolory=['#c83c6c', '#d24a78', '#ba3260', '#d85884'], srodek='#f0c43c', paki=0.25, wysun=float(WAR.get('kw', 1.0)), przeswit=0.15),
        owoce=dict(n=5, poz=2, w_gronie=2, r=0.55, rozrzut=0.6, nizej=0.4, kolory=['#c8301e', '#d44020'], szorstkosc=0.25, sss=0.1),
        kora=dict(tex='trident_maple_bark', barwa='#8a9a6a', galazki='#6a5a3e', relief=0.4, nasyc=0.5, tile=3.0),
        eks=float(WAR.get('eks', 0.32)), nieb=1.5, sw=0.9,
    )
    # jeżyna (Rubus fruticosus): pędy łukami do ziemi, liście trójlistkowe, owoce zbiorcze czarne i czerwone (niedojrzałe)
    G['jezyna'] = dict(
        H=48, plik='r_jezyna', ziarno=81, obrys=lambda H, rng: Obrys([(0, .45, .45), (0.3, .8, .8), (0.6, .78, .78), (0.85, .58, .58), (0.97, .2, .2), (1.0, .05, .05)], H, gl=0.7, guzy=12, amp=0.3, rng=rng),
        pnie=pnie_krzewu(14, (20, 62), (42, 58), (0.5, 0.7)), pien_koniec=0.25, pien_wyk=1.0, rozszerzenie=0.0, pochyl=0.0, esowate=0.0,
        seg=[3.0, 2.0, 1.4, 0.9], foto=[0.0, 0.0, 0.0, 0.0], grav=[0.12, 0.12, 0.14, 0.15], wob=[0.06, 0.1, 0.14, 0.16], rtip=[0.16, 0.1, 0.06, 0.04], grav_wyk=1.4,
        g1=[dict(n=4, na_dl=False, od=0.3, do=0.95, kat_z=[0.0, 1.0], kat=[45, 40], kat_los=12, dl_z=[0.0, 1.0], dl=[0.28, 0.2], rr=0.6, rmax=0.35, stop=1.02)],
        plaski=0.6,
        g2=dict(gest=0.75, od=0.15, kat=(30, 60), dl=0.5, dl_max=7, rr=0.6, rmax=0.16, stop=1.04),
        g3=dict(gest=0.4, od=0.3, kat=(30, 55), dl=0.45, dl_max=2.5, dl_min=1.2, rr=0.6, rmax=0.08, stop=1.06),
        dopelnij=dict(D=4.0, n=500, od=0.1, q0=0.45),
        lisc=dict(typ='jezyna', dl=float(WAR.get('ldl', 3.6)), sz_k=0.72, gest=float(WAR.get('lgest', 1.3)), od=0.1, od2=0.3, od_poz=1, kat=(40, 80), opad=0.15, wygiecie=0.1, ogonek=0.25, pierzasty=1, brzeg_lisc=0.15,
                  kolory=['#365f2e', '#406c36', '#2f5528', '#4a763c', '#3a6432'], cien='#1c381a', swiatlo='#98b868', sw_brzeg=0.6, sw_slonce=0.4, cien_glab=0.3, rozrzut=0.12,
                  przeswit=0.3, polysk=0.55, szorstkosc=0.4, sheen=0.1),
        owoce=dict(n=int(WAR.get('on', 60)), poz=2, w_gronie=16, r=0.72, rozrzut=0.75, nizej=0.2, kolory=['#1d1424', '#24182a', '#1a1220', '#7a1e3a', '#a8283e'], szorstkosc=0.2, sss=0.05),
        kora=dict(tex='trident_maple_bark', barwa='#9a6a62', galazki='#7a4a44', relief=0.4, nasyc=0.6, tile=3.0),
        eks=0.15, nieb=1.4, sw=0.9,
    )
    # czarny bez (Sambucus nigra): kilka prostych pędów z korkowatą korą, łukowate końce, liście pierzaste 5-listkowe, płaskie kremowe baldachy
    G['bez'] = dict(
        H=85, plik='r_bez', ziarno=91, obrys=lambda H, rng: Obrys([(0, .08, .08), (0.22, .3, .3), (0.45, .48, .48), (0.7, .49, .49), (0.88, .34, .34), (0.97, .12, .12), (1.0, .02, .02)], H, gl=0.75, guzy=14, amp=0.28, rng=rng),
        pnie=pnie_krzewu(7, (4, 28), (60, 80), (1.0, 1.5)), pien_koniec=0.2, pien_wyk=1.0, rozszerzenie=0.2, rozszerzenie_h=2.0, pochyl=0.0, esowate=0.0,
        seg=[4.0, 2.5, 1.8, 1.1], foto=[0.0, 0.01, 0.0, 0.0], grav=[0.04, 0.06, 0.12, 0.18], wob=[0.04, 0.09, 0.14, 0.16], rtip=[0.3, 0.12, 0.07, 0.04], grav_wyk=1.4,
        g1=[dict(n=6, na_dl=False, od=0.3, do=0.95, kat_z=[0.2, 0.9], kat=[55, 40], kat_los=12, dl_z=[0.2, 0.9], dl=[0.32, 0.22], rr=0.6, rmax=0.7, stop=1.0)],
        plaski=0.6,
        g2=dict(gest=0.45, od=0.2, kat=(30, 58), dl=0.5, dl_max=12, rr=0.6, rmax=0.3, stop=1.03),
        g3=dict(gest=0.5, od=0.2, kat=(30, 55), dl=0.45, dl_max=4.0, dl_min=1.8, rr=0.6, rmax=0.1, stop=1.06),
        dopelnij=dict(D=4.5, n=900, od=0.15, q0=0.45),
        lisc=dict(typ='bez', dl=float(WAR.get('ldl', 5.4)), sz_k=0.62, gest=float(WAR.get('lgest', 0.32)), od=0.12, od2=0.45, od_poz=2, kat=(40, 80), opad=0.25, wygiecie=0.12, ogonek=0.3, pierzasty=2, brzeg_lisc=0.15,
                  kolory=['#3e7a34', '#48863c', '#36702e', '#549246', '#40803a'], cien='#1e401a', swiatlo='#a8c878', sw_brzeg=0.6, sw_slonce=0.4, cien_glab=0.35, rozrzut=0.12,
                  przeswit=0.4, polysk=0.45, szorstkosc=0.45, sheen=0.12),
        kwiaty=dict(n=int(WAR.get('kn', 30)), poz=2, baldach=int(WAR.get('kb', 160)), r=float(WAR.get('kr', 4.8)), r_kw=0.36, wysun=2.0, kolory=['#f6f2df', '#efe8c8', '#fbf8ea', '#ece2bc']),
        kora=dict(tex='bark_brown_02', barwa='#a49a8a', galazki='#6e6250', relief=0.8, nasyc=0.4),
        eks=0.1, nieb=1.4, sw=0.9,
    )
    # --- młode drzewa z parametru „wiek” (ten sam generator i ten sam gatunek, mniej gałęzi, cieńszy pień, liście tej samej wielkości)
    # młoda brzózka, DA1 cz. 4 (28.11, nastroj.cjs): dawny sprite był blady i rzadki (03-drzewo S 60 V 62,5, 72% pikseli półprzezroczystych);
    # 3 rundy lokalnie (18 wariantów, praca-wt-ew-jasny/brzozka): gęstsza korona z mniejszych liści (gest 1,05 → 2,8, dł. 2,05 → 1,85, dopełnienie ×2), korona od 0,37 H (runda 4: biały pień pod koroną czytelny w grze),
    # węższy obrys (szerokość pliku jak dawniej), biała kora z czarnymi kreskami bez ciemnej nasady do 70 (u młodej do 25), jaśniej (eks −0,25 → 0,12, niebo 2,0; V wycinka w grze ok. 57 w progu 52–60)
    BM = G['brzoza']
    G['brzoza_m'] = wiek(BM, 0.45, H=94, plik='r_brzoza_m', kx=float(WAR.get('mkx', 0.6467)), ziarno=8, eks=float(WAR.get('eks', 0.12)), nieb=float(WAR.get('nieb', 2.0)),
                         lisc=dict(BM['lisc'], gest=float(WAR.get('mlgest', 2.8)), dl=float(WAR.get('mldl', 1.85)), kolory=WAR.get('kol', '#5c7a00/#6f9000/#81a600/#97bc06/#acd014').split('/')), kora=dict(BM['kora'], nasada=float(WAR.get('mnas', 25.0))),
                         dopelnij=dict(BM['dopelnij'], n=int(WAR.get('mdopN', 2175))))
    for g in G['brzoza_m']['g1']: g['od'] = float(WAR.get('mod', 0.37))   # dół korony (ułamek H): wyżej = dłuższy biały pień pod koroną (gatunek czytelny w grze)
    # 28.11 kolor liści młodej brzózki wg wzoru brzozy projektantki (wzór, lato: liście S 82, V 55, odcień 76): dawne kolory przesunięte o 7° ku żółci (odcień 82 → 75)
    G['brzoza_m']['dopelnij']['od'] = float(WAR.get('mdopOd', 0.42))
    # młody dąb = siewka (20.11, karta dębu luka 1): łodyżka + 7 dużych klapowanych liści (wzór: lewy dolny róg arkusza dębów), osobny przepis siewka()
    WF = lambda k, d: float(WAR.get(k, d))
    G['dab_m'] = dict(H=WF('H', 92), plik='r_dab_m', ziarno=int(WAR.get('zm', 23)), eks=WF('eks', 0.05), nieb=WF('nieb', 0.3), sw=WF('sw', 1.2),
        siewka=dict(lodyga=0.6, r0=WF('r0', 0.62), r1=WF('r1', 0.38), wygiecie=0.5, lodyga_dol='#6e4a2a', lodyga_gora='#7d7034', klapy=4,
                    liscie=[(0.38, -16, 0.19, -1, 1.15), (0.385, -12, 0.21, 1, 1.15), (0.46, -2, WF('dlm', 0.345), -1, 1.1), (0.465, -4, WF('dlm', 0.345) * 0.9, 1, 1.15),   # (h, kąt, dł., bok, szer.)
                            (0.54, 32, WF('dlg', 0.33), -1, 1.1), (0.555, 27, WF('dlg', 0.33) * 0.9, 1, 1.1), (0.6, 90, WF('dls', 0.3), 0, 1.1)],   # z maski wzoru (20.11): nasady, kąty, długości (ułamki H); goła łodyżka krótka jak we wzorze nad mchem
                    kolory=[WAR.get('sk1', '#7cb800'), WAR.get('sk2', '#8cc400'), WAR.get('sk3', '#70ac00')], swiatlo=WAR.get('ssw', '#def238'), cien=WAR.get('sc', '#0c2000'),
                    nerw=WAR.get('sn', '#cfe27a'), brzeg=WF('br', 0.7), nasada_cien=0.45, wnetrze=WF('wn', 0.85), dol_pol=WF('dp', 0.68), pion=WF('pion', 1.0), faktura=WF('fk', 0.12), nerw_sila=WF('ns', 0.45), fold=WF('fold', 0.35), miska=0.03, opad=0.08,
                    mat=dict(przeswit=WF('prz', 0.3), polysk=WF('pol', 0.05), szorstkosc=0.6, przeswit_nasyc=1.3)))
    # --- lipa, etap A (21.11, karta §12): nadpisanie PO topoli i jakarandzie (one dziedziczą lipę z 20.11 bez zmian, „nie psuć” 0 px).
    # Ustawienia ze strojenia na Actions (4 rundy po 20 wariantów, studio/narzedzia/strojenie.py, zakresy render/strojenie/lipa.json; zwycięzca 2206c8):
    # dół korony z dopełnienia od niższej wysokości i z dwóch niskich konarów w lewo i w prawo (Z1: zieleń w dolnych 18%, wzór ma liście po obu stronach
    # od 0,11 H), pień w osi wolny od liści i cieńszy (Z6), brzeg z kęp z przerwami (odstęp kęp < zasięg) i liści wystających poza profil (S3),
    # jaśniejsze brzegi liści i głębszy cień w środku (C1/E1). Klucze --wariant jak w definicji lipy wyżej; domyślne = LP (bez klucza: preset 21.11).
    LP = dict(ldod=0.04462, lnn=2, lnod=0.2583, lnkat=60.83, lprt=0, lpsa=0.002957, lamp=0.1025, lr0=3.848, lpkz=0.257, lpkx=4.875, lprk=1.016,
              lkr=7.551, lodst=0.8926, lwyc=1.063, lswb=0.4406, lsws=0.2382, lglab=0.4004, lkj=0.5495, lkn=1.05, lkk=1.06, lkh=4.968, lkl=-0.1211)
    Dp = lambda k: float(WAR.get(k, LP[k]))   # lpsa 0,003: wcięcia profilu ledwie zaczęte, ale ziarno zdejmuje kilka liści brzegu (render zwycięzcy; 0 = inna sylwetka)
    L0 = G['lipa']; prof_l = profil_wzoru('drzewa2-narz/profil-lipa.json')
    G['lipa'] = dict(L0, dopelnij=dict(L0['dopelnij'], od=Dp('ldod')),
        obrys=lambda H, rng: Obrys([(z, l * D('lkx', 1.08), r * D('lkx', 1.08)) for z, l, r in prof_l], H, gl=0.75, guzy=int(D('lguzy', 14)), amp=Dp('lamp'), rng=rng),
        pnie=pien_jeden(140 * D('lpl', 0.62), Dp('lr0')), pien_kolumna=(Dp('lpkz'), Dp('lpkx')),
        g1=L0['g1'] + ([dict(n=int(Dp('lnn')), od=Dp('lnod'), do=D('lndo', 0.36), kat_z=[0.0, 1.0], kat=[Dp('lnkat')] * 2, kat_los=8, dl_z=[0.0, 1.0],
                             dl=[D('lndl', 0.3)] * 2, rr=0.5, rmax=D('lnr', 1.6), stop=1.02, strony=0.35, gmul=D('lngm', 2.0))] if Dp('lnn') >= 1 else []),
        lisc=dict(L0['lisc'], sw_brzeg=Dp('lswb'), sw_slonce=Dp('lsws'), cien_glab=Dp('lglab'),
                  przytnij=(prof_l, Dp('lprk')) if D('lprz', 1) else None, przytnij_czubek=Dp('lprt') >= 0.5,
                  przytnij_szum=(Dp('lpsa'), D('lpsn', 22), D('lpsz', 5), D('lpsp', 1.0)) if Dp('lpsa') > 0 else None,
                  kepy=dict(L0['lisc']['kepy'], r=Dp('lkr'), odstep=Dp('lodst'), wyc=Dp('lwyc'))),
        kora=dict(L0['kora'], nasyc=Dp('lkn'), jasn=Dp('lkj')),
        korekta=(Dp('lkk'), Dp('lkh'), Dp('lkl'), 45.0))
    tlo_drzewa(G)
    return G


def mieszaj_hex(h, h2, m):
    a = [int(h.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)]; b = [int(h2.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)]
    return '#%02x%02x%02x' % tuple(round(x + (y - x) * m) for x, y in zip(a, b))


MGLA = '#cfdfe8'   # barwa powietrza (perspektywa powietrzna drzew tła, jak mgła dalekiego lasu w scenie)


def tlo(G0, H, W, plik, ziarno, kolory=None, cien=None, swiatlo=None, kora=None, lisc=None, obrys=None, mgla=0.15, **inne):
    """Drzewo tła (las w głębi, dawny wygląd gry `?glebia=`): ten sam gatunek z generatora, spokojniej: mniej gałązek, większe i rzadsze liście,
    lekka perspektywa powietrzna (barwy liści i kory zmieszane z barwą powietrza), szerokość W i wysokość H jak dotychczasowy sprite."""
    G0 = G0.get('tlo_z', G0)   # stary dąb 20.11: drzewa tła na dawnym przepisie dębu
    G = {k: (dict(v) if isinstance(v, dict) else v) for k, v in G0.items()}; k = H / G0['H']
    G.update(H=H, plik=plik, ziarno=ziarno)
    p0 = G0['pnie'](np.random.default_rng(0)); G['pnie'] = lambda rng, p0=p0, k=k: [(d, dl * k, r0 * k) for d, dl, r0 in p0]
    if obrys is None:
        o0 = G0['obrys']; ob0 = o0(G0['H'], np.random.default_rng(0)); kx = W / H / max(1e-6, float(((ob0.l + ob0.r) / G0['H']).max()))
        G['obrys'] = lambda HH, rng, o0=o0, kx=kx: (lambda ob: (setattr(ob, 'l', ob.l * kx), setattr(ob, 'r', ob.r * kx), ob)[-1])(o0(HH, rng))
    else:
        G['obrys'] = lambda HH, rng, pr=obrys: Obrys(pr, HH, gl=0.75, guzy=10, amp=0.25, rng=rng)
    G['g3'] = dict(G0['g3'], gest=G0['g3']['gest'] * 0.6)
    if G.get('dopelnij'): G['dopelnij'] = dict(G0['dopelnij'], n=int(G0['dopelnij']['n'] * 0.5), D=G0['dopelnij']['D'] * 1.3, pien_nad_konarami=True)
    L = dict(G0['lisc']); L.update(lisc or {})
    if L['typ'] != 'igla': L['dl'] = L['dl'] * 1.45; L['gest'] = L['gest'] * 0.45
    else: L['dl'] = L['dl'] * 1.2; L['gest'] = L['gest'] * 0.6
    L['kolory'] = [mieszaj_hex(c, MGLA, mgla) for c in (kolory or L['kolory'])]
    L['cien'] = mieszaj_hex(cien or L['cien'], MGLA, mgla * 1.6); L['swiatlo'] = mieszaj_hex(swiatlo or L['swiatlo'], MGLA, mgla * 0.5)
    L['rozrzut'] = 0.05; L.pop('rozrzut_brzeg', None); G['lisc'] = L
    K = dict(G0['kora']); K.update(kora or {}); K['barwa'] = mieszaj_hex(K['barwa'], MGLA, mgla); K['galazki'] = mieszaj_hex(K['galazki'], MGLA, mgla); G['kora'] = K
    if G.get('owoce'): G['owoce'] = dict(G['owoce'], n=G['owoce']['n'] // 2)
    for k in ('pusto', 'prosty_do', 'pien_widoczny', 'pien_kolumna'): G.pop(k, None)
    G['tlo'] = True
    for kk, v in inne.items(): G[kk] = v
    return G


def tlo_drzewa(G):
    """15 drzew tła drzewo_0..14 (gatunki jak w dawnym GAT z rosliny.py, wymiary jak dotychczasowe sprite'y; las w głębi w dawnym wyglądzie gry)."""
    sos_parasol = [(0, .02, .02), (0.56, .03, .03), (0.62, .26, .27), (0.76, .36, .35), (0.9, .28, .27), (0.98, .08, .08), (1.0, .01, .01)]
    sekwoja = [(0, .02, .02), (0.3, .03, .03), (0.34, .13, .13), (0.5, .12, .12), (0.7, .09, .09), (0.88, .05, .05), (1.0, .005, .005)]
    wierzba = [(0, .03, .03), (0.2, .05, .05), (0.24, .3, .3), (0.45, .38, .38), (0.65, .37, .37), (0.82, .3, .3), (0.95, .14, .14), (1.0, .01, .01)]
    T = [
        ('dab', dict(H=135, W=108)),
        ('brzoza', dict(H=138, W=48)),
        ('sosna', dict(H=147, W=76, obrys=sos_parasol, g1=[dict(n=30, okolki=5, od=0.66, do=0.97, kat_z=[0.6, 0.95], kat=[72, 40], kat_los=8, dl_z=[0.6, 0.8, 0.97], dl=[0.3, 0.26, 0.08], rr=0.38, rmax=0.85, stop=1.0)],
                        kora=dict(barwa='#d8905e'))),
        ('klon', dict(H=134, W=91, kolory=['#d2622a', '#e8873a', '#c9541f', '#e0763a', '#d86a2e'], cien='#8a3416', swiatlo='#f4b060')),
        ('klon', dict(H=141, W=70, kolory=['#6a9a3a', '#86b04a', '#7aa642', '#628f36', '#8cb452'], cien='#3a5a20', swiatlo='#c8dc84', lisc=dict(typ='leszczyna', dl=1.7, sz_k=0.7),
                      kora=dict(tex='tree_bark_03', barwa='#9a958c', nasyc=0.2))),
        ('swierk_m', dict(H=153, W=57)),
        ('brzoza', dict(H=134, W=99, obrys=wierzba, kolory=['#8fbf5a', '#a8d06a', '#9ac862', '#86b652', '#b0d470'], cien='#4e7a2c', swiatlo='#dcecaa',
                        lisc=dict(typ='jarzebina', dl=2.2, sz_k=0.32, opad=1.3), grav=[0.0, 0.18, 0.5, 0.9], kora=dict(brzoza=False, tex='bark_willow_02', barwa='#8a7a64', galazki='#7a6a4a'))),
        ('klon', dict(H=132, W=91, kolory=['#f2a7c3', '#fbd3e1', '#f6bcd2', '#ee9cbc', '#f8c8da'], cien='#b06a88', swiatlo='#fff0f6', lisc=dict(typ='leszczyna', dl=1.3, sz_k=0.95),
                      kora=dict(tex='bark_brown_02', barwa='#7a5a52', nasyc=0.8))),
        ('klon', dict(H=142, W=81, kolory=['#8db842', '#a4c95a', '#98c04e', '#82ae3c', '#aed064'], cien='#4a6e22', swiatlo='#dcec9c', lisc=dict(typ='leszczyna', dl=2.0, sz_k=0.95))),
        ('jarzebina', dict(H=133, W=74, kolory=['#5c9b4c', '#77b25e', '#68a654', '#52904a', '#80b866'], owoce=None, kora=dict(tex='tree_bark_03', barwa='#8c887e', nasyc=0.3))),
        ('swierk_m', dict(H=153, W=49, kolory=['#c9a43a', '#dcbb52', '#d2b046', '#be9a34', '#e2c45e'], cien='#7a6020', swiatlo='#f2e09a')),
        ('dab', dict(H=145, W=109, kolory=['#4d8a45', '#62a052', '#58964c', '#46803e', '#6aa85a'], cien='#284a24', swiatlo='#b4d48a', lisc=dict(typ='brzoza', dl=1.7, sz_k=0.6))),
        ('klon', dict(H=135, W=101, kolory=['#3f7a35', '#548f43', '#4a863c', '#38702f', '#5a9648'], cien='#1f401c', swiatlo='#a8c878', lisc=dict(typ='klon', dl=2.6))),
        ('swierk_m', dict(H=189, W=40, obrys=sekwoja, kolory=['#355f35', '#45743f', '#3c683a', '#2e5630', '#4c7a44'], cien='#1a321c', swiatlo='#94b47a',
                          kora=dict(tex='pine_bark', barwa='#c2603a', galazki='#6a3a26'))),
        ('dab', dict(H=141, W=155, kolory=['#3c6e34', '#4f8540', '#467a3a', '#36642e', '#568a46'], cien='#1e3a1a', swiatlo='#9cbc6c')),
    ]
    for i, (baza, prm) in enumerate(T):
        prm = dict(prm); H, W = prm.pop('H'), prm.pop('W')
        G['drzewo_%d' % i] = tlo(G[baza], H, W, 'drzewo_%d' % i, {2: 305}.get(i, 300 + i), **prm)   # sosna-parasol: ziarno z próby 3 wariantów (korona na środku, prosty pień)
        if baza == 'swierk_m' and i == 13: G['drzewo_13']['pnie'] = pien_jeden(H * 0.99, 3.2)
        if baza == 'swierk_m' and i in (5, 10): G['drzewo_%d' % i]['pnie'] = pien_jeden(H * 0.99, 2.0)


def wiek(G0, w, H, plik, kx=1.0, ziarno=0, obrys=None, **inne):
    """Młode drzewo tego samego gatunku: wiek w (0–1) skaluje grubość pnia, liczbę konarów i gałązek; drzewo rozgałęzione (dąb) dostaje
    prosty przewodnik do czubka (młode dęby rosną w górę, konary rozkładają się z wiekiem); liście i kora bez zmian (ta sama skala co dorosłe)."""
    G = {k: (dict(v) if isinstance(v, dict) else v) for k, v in G0.items()}
    G.update(H=H, plik=plik, ziarno=ziarno or G0['ziarno'] + 1)
    k_pien = 0.15 + 0.45 * w
    if obrys is None:
        o0 = G0['obrys']; G['obrys'] = lambda HH, rng, o0=o0, kx=kx: (lambda ob: (setattr(ob, 'l', ob.l * kx), setattr(ob, 'r', ob.r * kx), ob)[-1])(o0(HH, rng))
    else:
        G['obrys'] = lambda HH, rng, pr=obrys: Obrys(pr, HH, gl=0.75, guzy=12, amp=0.25, rng=rng)
    r0 = max(1.2, G0['pnie'](np.random.default_rng(0))[0][2] * k_pien)
    G['pnie'] = pien_jeden(H * 0.96, r0, 0.0); G['pien_koniec'] = 0.12; G['rtip'] = [0.25] + list(G0['rtip'][1:])
    g1 = []
    for grp in G0['g1']:
        g = dict(grp)
        if g['od'] > 0.8: continue   # konary z rozwidlenia: młode drzewo ich nie ma
        g['n'] = max(6, int(round(g['n'] * (0.4 + 0.6 * w)))); g['od'] = min(g['od'], 0.25); g['do'] = 0.95; g['rmax'] = g.get('rmax', 1) * k_pien
        g1.append(g)
    if not g1: g1 = [dict(n=14, od=0.25, do=0.95, kat_z=[0.25, 0.6, 0.95], kat=[64, 50, 30], kat_los=10, dl_z=[0.25, 0.5, 0.75, 0.95], dl=[0.34, 0.36, 0.26, 0.08], rr=0.45, rmax=0.9 * k_pien, stop=1.0)]
    G['g1'] = g1
    G['g2'] = dict(G0['g2'], rmax=G0['g2'].get('rmax', 0.4) * k_pien, dl_max=G0['g2']['dl_max'] * (0.5 + 0.5 * w))
    if G.get('dopelnij'): G['dopelnij'] = dict(G0['dopelnij'], n=int(G0['dopelnij']['n'] * (0.5 + 0.5 * w)))
    for k in ('pusto', 'prosty_do', 'pien_widoczny', 'pien_kolumna'): G.pop(k, None)   # młode drzewa: dzięcioł na nich nie siada (grupa „mlode”)
    for k, v in inne.items(): G[k] = v
    return G


def lisc_debu(n=140, m=14, klapy=5, glebia=None, rng=None):
    """Liść dębu szypułkowego do siewki (20.11, karta dębu luka 1): siatka n (wzdłuż nerwu) × m (od nerwu do brzegu) z każdej strony; oś X = nerw
    (0 = nasada, 1 = czubek), półszerokość = obwiednia odwrotnie jajowata × klapy (zatoki do ~55% szerokości, łuki zaokrąglone, klapy lekko ku czubkowi).
    Zwraca (V, F, s, nerwy): s = odległość od nerwu (0–1), nerwy = 0–1 (jasne nerwy: środkowy i boczne do klap)."""
    glebia = float(WAR.get('zat', 0.38)) if glebia is None else glebia
    t = np.linspace(0, 1, n)
    env = np.interp(t, [0, .06, .18, .32, .5, .66, .78, .88, .96, 1], np.array([.03, .07, .15, .25, .35, .41, .42, .36, .22, 0]) * float(WAR.get('szl', 1.0)))
    rng = rng or np.random.default_rng(int(WAR.get('zl', 5)))
    kl_t = np.append(0.16 + (np.arange(klapy) + 0.5) / klapy * 0.72, 0.97)   # środki klap (wierzchołki nerwów bocznych)
    sk = np.linspace(0, 1, m + 1)
    V, S, N = [], [], []
    for sg in (1, -1):
        przes = 0.0 if sg > 0 else float(WAR.get('asym', 0.045))   # strony liścia przesunięte (klapy naprzemianległe, jak u dębu)
        amp = np.interp(np.arange(klapy), [0, klapy - 1], [0.55, 1.0]) * rng.uniform(0.88, 1.08, klapy)
        ph = (t - 0.16 - przes) / 0.72 * klapy; k_i = np.clip(np.floor(ph), 0, klapy - 1).astype(int)
        x = ph - np.floor(ph); zat = float(WAR.get('zw', 0.2))   # x: położenie w klapie; zatoka zajmuje ułamek zat
        luk = np.sqrt(np.clip(1 - ((x - 0.5 - zat / 2) / (0.5 - zat / 2)) ** 2, 0, 1)) ** float(WAR.get('fw', 0.6))   # klapa półkolista
        fal = np.where(ph <= 0, 0.0, np.where((ph < klapy) & (t < 0.9), np.where(x < zat, 0.0, luk), 1.0))   # przed 1. klapą: wąska klinowata nasada
        w = env * (1 - glebia * (1 - fal * np.where((ph > 0) & (ph < klapy), amp[k_i], 1.0)))
        w[-1] = 0.0
        for i in range(n):
            for j in range(m + 1):
                y = sk[j] * w[i]
                V.append([t[i] + float(WAR.get('przod', 0.03)) * sk[j] ** 2 * w[i] / 0.37, sg * y, 0.0]); S.append(sk[j])   # brzeg klap ku czubkowi
                tv = kl_t + (przes if sg < 0 else 0) - 0.13 * (1 - sk[j])   # nerw boczny: od nerwu środkowego (wcześniej) do środka klapy
                d = np.min(np.abs(t[i] - tv))
                N.append(max(1.0 if sk[j] < 0.06 else 0.0, float(np.clip(1 - d / 0.012, 0, 1)) * (1 - 0.7 * sk[j])))
    V = np.array(V); F = []
    for b, sg in ((0, 1), (n * (m + 1), -1)):
        for i in range(n - 1):
            for j in range(m):
                a = b + i * (m + 1) + j; q = [a, a + m + 1, a + m + 2, a + 1]
                F.append(q if sg > 0 else q[::-1])
    return V, np.array(F), np.array(S), np.array(N)


def siewka(G):
    """Młody dąb = siewka (20.11, karta dębu luka 1, wzór: lewy dolny róg arkusza): cienka prosta łodyżka (brązowa u dołu, zielona u góry) i ok. 7
    dużych klapowanych liści w 3 piętrach (para, para, para, szczytowy pionowo), blaszki zwrócone do widza, bez gałęzi i bez kory. Kotwica = nasada łodyżki."""
    S = G['siewka']; H = G['H']; rng = np.random.default_rng(G['ziarno'] + int(WAR.get('ziarno', 0)))
    # łodyżka: łamana z lekkim wygięciem, rura o promieniu r0 → r1
    zs = np.linspace(0, S['lodyga'] * H, 40); xs = S.get('wygiecie', 0.6) * np.sin(zs / (S['lodyga'] * H) * np.pi * 1.2)
    P = np.stack([xs, np.zeros_like(zs), zs], -1); k = 10
    ang = np.linspace(0, math.tau, k, endpoint=False); V, F, C = [], [], []
    kb, kz = lin(S['lodyga_dol']), lin(S['lodyga_gora'])
    for i, p in enumerate(P):
        f = i / (len(P) - 1); r = S['r0'] + (S['r1'] - S['r0']) * f; c = kb + (kz - kb) * np.clip((f - 0.35) / 0.5, 0, 1)
        for a in ang: V.append(p + np.array([math.cos(a) * r, math.sin(a) * r, 0])); C.append(c)
    for i in range(len(P) - 1):
        for j in range(k): F.append([i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j])
    V, F, C = np.array(V), np.array(F), np.array(C)
    siatka('lodyga', V, F, mat_atr_kol('lodyga', 0.6), atr={'kol': ('FLOAT_COLOR', np.concatenate([C, np.ones((len(C), 1))], 1))})
    def na_lodydze(h):
        i = int(np.clip(h / (S['lodyga'] * H) * (len(P) - 1), 0, len(P) - 1)); return P[i]
    kol = [lin(h) for h in S['kolory']]; jas, ciem, nerw = lin(S['swiatlo']), lin(S['cien']), lin(S['nerw'])
    VV, FF, CC = [], [], []
    for li, sp in enumerate(S['liscie']):
        h, kat, dl, bok = sp[:4]; sz = sp[4] if len(sp) > 4 else 1.0   # h: wys. nasady (ułamek H), kat: stopnie od poziomu (90 = pionowo), dl: długość (ułamek H), bok: −1 lewo, +1 prawo, 0 szczyt
        Vt, Ft, St, Nt = lisc_debu(klapy=S.get('klapy', 4), rng=np.random.default_rng(li * 7 + 3 + int(WAR.get('zl', 0)))); nvt = len(Vt)   # każdy liść inny
        p0 = na_lodydze(h * H); a = math.radians(kat + rng.uniform(-4, 4)); L = dl * H * rng.uniform(0.95, 1.05)
        sx = bok if bok else 1
        ax = nrm(np.array([sx * math.cos(a), -0.12, math.sin(a)]))   # oś liścia (lekko ku widzowi)
        no = nrm(np.array([0.0, -1.0, 0.25]) + np.array([-sx * 0.15, 0, 0]) * (1 if bok else 0) + rng.normal(size=3) * 0.05)
        no = nrm(no - ax * np.dot(no, ax)); by = np.cross(no, ax)
        pet = S.get('ogonek', 0.035) * H; base = p0 + ax * pet
        loc = Vt * L; loc[:, 1] *= sz
        Vl = base + loc[:, 0:1] * ax + loc[:, 1:2] * by
        Vl = Vl + no * (S.get('fold', 0.1) * np.abs(loc[:, 1:2]) - S.get('miska', 0.04) * L * (np.abs(Vt[:, 1:2]) * 2) ** 2)   # V wzdłuż nerwu
        Vl = Vl - GORA * (S.get('opad', 0.08) * L * Vt[:, 0:1] ** 2) * (1 if bok else 0.3)   # czubek lekko w dół
        Vl = Vl + no * (0.01 * L * np.sin(Vt[:, 0:1] * 9 + li * 1.7) * St[:, None])   # lekkie pofalowanie blaszki (okres dłuższy niż klapa)
        b = kol[li % len(kol)] * (1 + rng.uniform(-0.06, 0.06))
        c = b[None, :] * np.ones((nvt, 1))
        rim = 1 - 0.7 * np.clip((St[:, None] - 0.82) / 0.18, 0, 1)   # sam brzeg bez jasnej obwódki (E1)
        c = c + (jas - c) * (S.get('brzeg', 0.35) * St[:, None] ** 1.5 * rim * np.clip(Vt[:, 0:1] / 0.5, 0.3, 1))   # jaśniejsze, żółtsze klapy (wzór)
        c = c + (ciem - c) * (S.get('nasada_cien', 0.35) * np.clip(1 - Vt[:, 0:1] / 0.35, 0, 1))   # nasada ciemniej (okluzja przy łodyżce)
        c = c + (ciem - c) * (S.get('wnetrze', 0.3) * (1 - St[:, None]) ** 2)   # wnętrze blaszki przy nerwie ciemniej
        dol = (np.sign(Vt[:, 1:2]) * np.sign(by[2] if abs(by[2]) > 0.2 else -sx * by[0] + 1e-6)) < 0   # połowa blaszki od dołu (od słońca)
        c = np.where(dol, c * S.get('dol_pol', 0.75), c)
        hz = (Vl[:, 2:3] / H - 0.38) / 0.55; c = c * (1 + S.get('pion', 0.4) * (np.clip(hz, 0, 1) - 0.5))   # słońce z góry: górne liście jaśniejsze (Z4)
        c = c * (1 + S.get('faktura', 0.12) * rng.uniform(-1, 1, (nvt, 1)))   # drobna faktura blaszki (F1)
        c = c + (nerw - c) * (S.get('nerw_sila', 0.55) * Nt[:, None])
        VV.append(Vl); FF.append(Ft); CC.append(c)
        # ogonek liścia
        VV.append(np.array([p0 + by * 0.25, p0 - by * 0.25, base - by * 0.25 + ax * 0.5, base + by * 0.25 + ax * 0.5])); FF.append(np.array([[0, 1, 2, 3]]))
        CC.append(np.repeat(kz[None, :], 4, 0))
    # złożenie (indeksy ogonków liczone na nowo)
    V2, F2, C2, off = [], [], [], 0
    for v, f, c in zip(VV, FF, CC):
        V2.append(v); F2.append(f + off); C2.append(c); off += len(v)
    Vl, Fl, Cl = np.concatenate(V2), np.concatenate(F2), np.concatenate(C2)
    siatka('liscie', Vl, Fl, mat_lisc(S['mat']), atr={'kol': ('FLOAT_COLOR', np.concatenate([np.clip(Cl, 0, 1), np.ones((len(Cl), 1))], 1))}, gladko=True)
    print(f'SIEWKA: liści {len(S["liscie"])}, wierzchołków {len(Vl)}')
    return np.concatenate([V, Vl])


# --- drzewo mądrości (25.11, karta studio/krytyk/seed-pilot/drzewo-madrosci-KARTA.md §3): płacząca wierzba z wzoru. Dodatki do przepisu jakarandy:
# zwisające pasma liści w trzech grupach barw (zieleń, turkus, niebieskawy fiolet; udział i h* z bramki: wzór 0,41/0,37/0,22, h* 123/199/262) z emisją
# końców, kropelki światła, 3 szklane bańki z ciepłym światłem w środku, świecące grzybki i omszały kopczyk u nasady, złote żyłki w korze (emisja).
def mat_emis(nazwa, sila, szorstkosc=0.45):
    """Kolor z atrybutu „kol”, emisja = ten sam kolor × atrybut „em” × sila (w nocy pasma świecą końcami, w dzień nie są płaskim neonem)."""
    m = bpy.data.materials.new(nazwa); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'kol'; nt.links.new(at.outputs['Color'], b.inputs['Base Color']); nt.links.new(at.outputs['Color'], b.inputs['Emission Color'])
    ae = nt.nodes.new('ShaderNodeAttribute'); ae.attribute_name = 'em'; mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = sila
    nt.links.new(ae.outputs['Fac'], mu.inputs[0]); nt.links.new(mu.outputs['Value'], b.inputs['Emission Strength']); b.inputs['Roughness'].default_value = szorstkosc
    return m


def kule2(srodki, rx, rz, kolory, em, m, nazwa, seg=10, pier=7):
    """Elipsoidy (rx w poziomie, rz w pionie) w jednej siatce z kolorem „kol” i emisją „em” w atrybutach (grzybki, kropelki, kopczyk)."""
    th = np.linspace(0, math.pi, pier + 1); ph = np.linspace(0, math.tau, seg, endpoint=False)
    U = np.array([[math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a)] for a in th for b in ph]); nu = len(U)
    Fq = np.array([[i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j] for i in range(pier) for j in range(seg)])
    sk = np.stack([np.asarray(rx, float), np.asarray(rx, float), np.asarray(rz, float)], 1)
    V = (np.asarray(srodki, float)[:, None, :] + sk[:, None, :] * U[None]).reshape(-1, 3); F = (Fq[None] + (np.arange(len(srodki)) * nu)[:, None, None]).reshape(-1, 4)
    C = np.repeat(np.asarray(kolory, float), nu, axis=0); E = np.repeat(np.asarray(em, float), nu)
    siatka(nazwa, V, F, m, atr={'kol': ('FLOAT_COLOR', np.concatenate([C, np.ones((len(C), 1))], 1)), 'em': ('FLOAT', E)}); return V


def zlote_zylki(m, K):
    """Złote żyłki w szczelinach kory: pasma fali (wzdłuż pnia, zniekształcone) → wąski próg → emisja złota, tylko pień i konary (atrybut poz < 1,5)."""
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'; wv.inputs['Scale'].default_value = K.get('skala', 0.35)
    wv.inputs['Distortion'].default_value = K.get('znieks', 9.0); wv.inputs['Detail'].default_value = 3.0
    rp = nt.nodes.new('ShaderNodeValToRGB'); e = rp.color_ramp.elements; e[0].position = K.get('prog', 0.93); e[0].color = (0, 0, 0, 1); e[1].position = min(0.999, K.get('prog', 0.93) + 0.04); e[1].color = (1, 1, 1, 1)
    nt.links.new(wv.outputs['Fac'], rp.inputs['Fac'])
    ap = nt.nodes.new('ShaderNodeAttribute'); ap.attribute_name = 'poz'; lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = 1.5
    nt.links.new(ap.outputs['Fac'], lt.inputs[0]); mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; nt.links.new(rp.outputs['Color'], mu.inputs[0]); nt.links.new(lt.outputs['Value'], mu.inputs[1])
    m2 = nt.nodes.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; m2.inputs[1].default_value = K.get('sila', 4.0); nt.links.new(mu.outputs['Value'], m2.inputs[0])
    b.inputs['Emission Color'].default_value = ST.srgb(K.get('kolor', '#ffb43a')); nt.links.new(m2.outputs['Value'], b.inputs['Emission Strength'])


def korzenie(G, rng):
    """r3: korzenie drzewa mądrości jako rury kory od nasady w dół i na boki po ziemi (wzór: grube korzenie rozchodzą się po ziemi)."""
    K = G['korzenie']; H = G['H']; n = int(K['n']); r0 = G['pnie'](rng)[0][2] * len(G['pnie'](rng)) ** 0.5 * K.get('r', 0.42); out = []
    for k in range(n):
        a = math.pi * 0.85 + (k + 0.5) / n * math.pi * 1.3 + rng.normal() * 0.1; L = H * rng.uniform(*K['dl']); s = np.linspace(0, 1, 16)
        rad = r0 * 1.2 + L * s; fal = np.sin(s * math.pi * 2 + rng.uniform(0, math.tau)) * L * 0.06
        x = np.cos(a) * rad - np.sin(a) * fal; y = np.sin(a) * rad + np.cos(a) * fal
        R = r0 * (1 - 0.85 * s) ** 1.2 + 0.35; z = K.get('h0', 0.07) * H * (1 - s) ** 2.2 + R * 0.3 - 0.25 * R
        Zm = G.get('madrosci') or {}; kr_ = Zm.get('kopiec_r', 0.0) * H; kh_ = Zm.get('kopiec_h', 0.0) * H
        if kr_ > 0: z = np.maximum(z, kh_ * np.sqrt(np.clip(1 - (rad / kr_) ** 2, 0, 1)) + R * 0.35)
        out.append(Gal(np.stack([x, y, z], 1), R, 0, 0.0))
    return out


def zylki_linie(G, gal, rng):
    """r3: złote żyłki jako cienkie świecące rury na powierzchni pni, konarów i korzeni (spirala wzdłuż kory), nie plama w shaderze."""
    K = G['zylki_linie']; Vs, Fs = [], []; nv = 0
    for g in gal:
        if g.poz > 1 or len(g.P) < 4: continue
        n = int(K['n']) if g.poz == 0 else 1
        T = np.zeros_like(g.P); T[1:-1] = g.P[2:] - g.P[:-2]; T[0] = g.P[1] - g.P[0]; T[-1] = g.P[-1] - g.P[-2]; T = nrm(T)
        N = prostopadly(T[0]); Ns = []
        for i in range(len(g.P)):
            if i: N = nrm(N - T[i] * np.dot(N, T[i]))
            Ns.append(N)
        Ns = np.array(Ns); B = np.cross(T, Ns); s = g.S / max(1e-6, g.S[-1])
        for _ in range(n):
            f = rng.uniform(0, math.tau) + K.get('skret', 0.6) * math.tau * s + np.sin(s * 9 + rng.uniform(0, 6)) * 0.25
            P = g.P + (g.R * 0.98)[:, None] * (np.cos(f)[:, None] * Ns + np.sin(f)[:, None] * B)
            kon = rng.uniform(0.45, 1.0); m = s <= kon
            if m.sum() < 3: continue
            Vz, Fz, *_ = rury([Gal(P[m], np.full(m.sum(), K.get('r', 0.32)) * (1 - 0.5 * s[m] / kon), 0)])
            if G.get('podloga') is not None: Vz[:, 2] = np.maximum(Vz[:, 2], G['podloga'] + 0.1)
            Vs.append(Vz); Fs.append(Fz + nv); nv += len(Vz)
    if not Vs: return
    mz = mat_prosty('zylki', K.get('kolor', '#ffb43a'), 0.3); b = mz.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = ST.srgb(K.get('kolor', '#ffb43a')); b.inputs['Emission Strength'].default_value = K.get('sila', 9.0)
    siatka('zylki', np.concatenate(Vs), np.concatenate(Fs), mz)


def madrosci(G, gal, rng):
    """Pasma, kropelki, bańki, grzybki i kopczyk drzewa mądrości; zwraca wierzchołki (do kadru kamery)."""
    Z = G['madrosci']; H = G['H']; pts = []
    konce = [g for g in gal if g.poz >= 2 and g.P[-1][2] > Z.get('z_od', 0.42) * H]; rng.shuffle(konce)
    konce = [g for g in konce for _ in range(max(1, int(Z.get('na_kon', 1))))]   # kilka pasm z jednego końca (gęstsza zasłona jak na wzorze)
    gr = [(Z['zielen'], Z['udzial'][0]), (Z['turkus'], Z['udzial'][1]), (Z['fiolet'], Z['udzial'][2])]
    Vs, Fs, Cs, Es, kr = [], [], [], [], []
    for g in konce[:int(Z.get('n', 170))]:
        p = np.array(g.P[-1], float) + rng.normal(size=3) * Z.get('rozrzut', 0.0) * H
        if abs(p[0]) < Z.get('srodek', 0.0) * H and p[1] < 0: continue   # odsłonięty pień: bez pasm z przodu środka (wzór: pień widać do połowy wysokości)
        bok = np.array([p[0], p[1], 0.0]); bok = bok / max(1e-6, np.linalg.norm(bok))
        d = nrm(bok * Z.get('luk', 0.55) + GORA * 0.25); dl = H * rng.uniform(*Z.get('dl', (0.22, 0.55))); krok = 1.2; n = int(dl / krok)
        dz = (0.7 - p[2] / H) * Z.get('wys', 0.0)   # r3: wyżej mniej zieleni, więcej turkusu i niebieskiego
        wg = [max(0.05, gr[0][1] * (1 + 2.5 * dz)), max(0.05, gr[1][1] * (1 - 1.5 * dz)), max(0.05, gr[2][1] * (1 - 1.5 * dz))]
        u = rng.random() * sum(wg); w = 0.0; kol = None
        for (k, _), ud in zip(gr, wg):
            w += ud
            if u <= w: kol = k; break
        kol = kol or gr[0][0]; Q = [p]; zmin = (Z.get('z_min', 0.1) + rng.random() * Z.get('z_los', 0.0)) * H   # r3: falisty dół kurtyny
        for i in range(n):
            d = nrm(d - GORA * Z.get('grav', 0.35) * krok + rng.normal(size=3) * 0.04); q = Q[-1] + d * krok
            if q[2] < zmin: break
            Q.append(q)
        Q = np.array(Q); m = len(Q)
        if m < 4: continue
        for j in range(1, m):   # listki parami wzdłuż pasma, wąskie, wydłużone, skierowane w dół i na boki
            t = j / (m - 1); zd = min(1.0, max(0.0, (t - 0.5) / 0.5)) * Z.get('dol_ziel', 0.0)   # dół pasma ku zieleni
            k0 = mieszaj_hex(kol[0], Z['zielen'][0], zd); k1 = mieszaj_hex(kol[1], Z['zielen'][1], zd); mx = rng.random() * Z.get('mieszaj', 0.25)
            cb = np.array(lin(mieszaj_hex(k0, k1, mx))); cs = np.array(lin(mieszaj_hex(k0, k1, mx + 0.3 * t))); ct = np.array(lin(mieszaj_hex(k0, k1, Z.get('koniec', 0.25) + 0.6 * t)))
            for s_ in (-1, 1):
                os_ = nrm(Q[j] - Q[j - 1]); bk = nrm(np.cross(os_, np.array([0.0, -1.0, 0.0])) * s_ + rng.normal(size=3) * 0.25)
                l = nrm(os_ * 0.75 + bk * 0.65); ln = Z.get('lisc', 2.2) * rng.uniform(0.8, 1.2); sz = ln * 0.18; nn = nrm(np.cross(l, np.array([0.0, -1.0, 0.0]) + rng.normal(size=3) * 0.3))
                b0 = len(Vs); Vs += [Q[j], Q[j] + l * ln * 0.5 + nn * sz, Q[j] + l * ln, Q[j] + l * ln * 0.5 - nn * sz]; Fs.append([b0, b0 + 1, b0 + 2, b0 + 3])
                Cs += [cb, cs, ct, cs]; Es += [Z.get('em_kon', 1.2) * t ** 2 + Z.get('em0', 0.05)] * 4
            if rng.random() < Z.get('krople', 0.06): kr.append(Q[j] + rng.normal(size=3) * 0.8)
        pts.append(Q)
    siatka('pasma', np.array(Vs), np.array(Fs), mat_emis('pasma', Z.get('em_sila', 2.5)), atr={'kol': ('FLOAT_COLOR', np.concatenate([np.array(Cs), np.ones((len(Cs), 1))], 1)), 'em': ('FLOAT', np.array(Es))}, gladko=False)
    if kr:   # kropelki światła: ciepłe złote i chłodne turkusowe
        kk = [lin(Z['krople_kol'][int(rng.integers(len(Z['krople_kol'])))]) for _ in kr]
        kule2(np.array(kr), np.full(len(kr), H * Z.get('krople_r', 0.004)), np.full(len(kr), H * Z.get('krople_r', 0.004)), kk, np.full(len(kr), 1.0), mat_emis('krople', Z.get('krople_em', 8.0)), 'krople', seg=6, pier=4)
    sz = mat_prosty('banka', '#dff6ff', 0.03); bb = sz.node_tree.nodes['Principled BSDF']; bb.inputs['Transmission Weight'].default_value = 1.0; bb.inputs['IOR'].default_value = 1.25
    bs = [(x * H, -0.25 * H, z * H) for x, z in Z['banki']]; rb = Z.get('banka_r', 0.055) * H
    kule(bs, [rb] * len(bs), [lin('#dff6ff')] * len(bs), sz, nazwa='banki', seg=24, pier=16)
    kule2(np.array(bs), np.full(len(bs), rb * 0.35), np.full(len(bs), rb * 0.35), [lin('#ffd68a')] * len(bs), np.full(len(bs), 1.0), mat_emis('banki_swiatlo', Z.get('banka_em', 10.0)), 'banki_swiatlo')
    ng = int(Z.get('grzybki', 16)); ang = rng.uniform(-1, 1, ng); x = ang * H * 0.32; y = -np.abs(rng.uniform(0.05, 0.22, ng)) * H; zc = rng.uniform(0.9, 1.6, ng)
    nk = int(Z.get('grzybki_kepy', 0))
    if nk:   # r3: grzybki w kępkach przy korzeniach (wzór), nie rozsiane
        ak = math.pi * 0.95 + (np.arange(nk) + 0.5) / nk * math.pi * 1.1 + rng.normal(size=nk) * 0.12; rk = rng.uniform(0.14, 0.28, nk) * H; ki = np.arange(ng) % nk
        x = np.cos(ak[ki]) * rk[ki] + rng.normal(size=ng) * 0.025 * H; y = np.minimum(np.sin(ak[ki]) * rk[ki] * 0.6 + rng.normal(size=ng) * 0.015 * H, -0.02 * H)
    kul = [lin(Z['grzybki_kol'][i % len(Z['grzybki_kol'])]) for i in range(ng)]; zc = zc * Z.get('grzybki_sk', 1.0); hs = H * 0.018 * zc
    kule2(np.stack([x, y, hs], 1), H * 0.005 * zc, hs, [lin('#7c82a8')] * ng, np.full(ng, 0.08), mat_emis('grzybki_nozki', Z.get('grzybki_em', 3.0)), 'grzybki_nozki')
    kule2(np.stack([x, y, hs * 2], 1), H * 0.016 * zc, H * 0.008 * zc, kul, np.full(ng, 1.0), mat_emis('grzybki', Z.get('grzybki_em', 3.0)), 'grzybki')
    Vk = kule2(np.array([[0.0, 0.0, 0.0]]), [Z.get('kopiec_r', 0.36) * H], [Z.get('kopiec_h', 0.045) * H], [lin(Z.get('kopiec_kol', '#4c6e24'))], [0.0], mat_emis('kopiec', 0.0, 0.9), 'kopiec', seg=48, pier=12)
    pts.append(Vk[Vk[:, 2] >= 0])
    nm = int(Z.get('mech', 0))
    if nm:   # r3: kępy mchu wokół nasady i na korzeniach (zamiast płaskiego jasnego owalu)
        am = rng.uniform(0, math.tau, nm); rm = np.sqrt(rng.uniform(0.15, 1.0, nm)) * Z.get('kopiec_r', 0.3) * H * 1.05; rr = rng.uniform(0.025, 0.05, nm) * H
        zm = Z.get('kopiec_h', 0.05) * H * np.sqrt(np.clip(1 - (rm / (Z.get('kopiec_r', 0.3) * H)) ** 2, 0, 1))
        mk = [lin(['#3f6a1e', '#4e7a22', '#5f8c2a', '#35561a'][i % 4]) for i in range(nm)]
        kule2(np.stack([np.cos(am) * rm, np.sin(am) * rm, zm], 1), rr, rr * 0.45, mk, np.zeros(nm), mat_emis('mech', 0.0, 0.95), 'mech', seg=10, pier=6)
    return np.concatenate(pts) if pts else np.zeros((0, 3))


def zbuduj(nazwa, G):
    if G.get('siewka'): return siewka(G)
    rng = np.random.default_rng(G['ziarno'] + int(WAR.get('ziarno', 0)))
    H = G['H']; ob = G['obrys'](H, rng)
    gal = szkielet(G, rng, ob)
    if G.get('lezy'): gal = ogol(G, gal)
    kk = G.get('konary_tnij', 1.0); galr = [(Gal(g.P[:max(3, int(len(g.P) * kk))], g.R[:max(3, int(len(g.P) * kk))], g.poz, g.bialy) if g.poz == 1 and kk < 1 else g)
                                            for g in gal if g.poz < G.get('rury_do', 9)] + (korzenie(G, rng) if G.get('korzenie') else [])   # r3: bez gołych gałązek, korzenie po ziemi   # r3: bez gołych gałązek, korzenie po ziemi
    V, F, UV, BI, WY, PO = rury(galr, tile=G['kora'].get('tile', 6.0))
    if G.get('zylki_linie'): zylki_linie(G, galr, rng)
    if G.get('podloga') is not None: V[:, 2] = np.maximum(V[:, 2], G['podloga'])   # r3: rozchylona nasada splotu nie schodzi pod ziemię (ciemne kliny pod kopczykiem)
    ng = G.get('nasada_gl')   # stary dąb (20.11): nasada spłaszczona w głąb (szeroka w sylwetce, a przód podstawy nie wystaje pod kotwicę w perspektywie kamery)
    if ng:
        m = PO < 0.5; f = np.clip(V[m, 2] / ng[1], 0, 1); V[m, 1] *= ng[0] + (1 - ng[0]) * f
        if len(ng) > 2: V[m, 2] += np.maximum(0.0, -V[m, 1]) * ng[2] * (1 - f)   # przód podstawy w górę o rzut perspektywy (dół pnia równo z kotwicą)
    mk = mat_kora(G['kora'])
    if G.get('zylki'): zlote_zylki(mk, G['zylki'])   # drzewo mądrości (25.11): złote żyłki w korze
    siatka('kora', V, F, mk, UV=UV, atr={'bialy': ('FLOAT', BI), 'wys': ('FLOAT', WY), 'poz': ('FLOAT', PO)})
    Vl, Fl, Cl = liscie(G, gal, rng, ob)
    if not G.get('bez_lisci'): siatka('liscie', Vl, Fl, mat_lisc(G['lisc']), atr={'kol': ('FLOAT_COLOR', np.concatenate([Cl, np.ones((len(Cl), 1))], 1))}, gladko=False)
    owoce(G, gal, rng); kwiaty(G, gal, rng, ob)
    dod = madrosci(G, gal, rng) if G.get('madrosci') else None   # drzewo mądrości (25.11): pasma, bańki, grzybki, kopczyk
    print(f'DRZEWO {nazwa}: gałęzi {len(gal)} (rzędy {[sum(g.poz == k for g in gal) for k in range(4)]}), liści {len(Fl) // max(1, len(LISCIE[G["lisc"]["typ"]]()[1]))}, wierzchołków kory {len(V)}, liści {len(Vl)}')
    alle = np.concatenate([V, Vl] + ([dod] if dod is not None and len(dod) else [])); return alle


def main():
    if _WIELE:   # strojenie lokalne (21.11): wiele wariantów w jednym procesie Blendera
        baza = A.out
        for wiersz in open(_WIELE).read().splitlines():
            if not wiersz.strip(): continue
            nazwa, w = (wiersz.split('\t') + [''])[:2]
            WAR.clear(); WAR.update(war_z(w)); A.out = os.path.join(baza, nazwa); os.makedirs(A.out, exist_ok=True)
            open(os.path.join(A.out, 'wariant.txt'), 'w').write(w + '\n'); main1()
        return
    if A.wariant.strip().startswith('{'):   # JSON jednego wariantu (Actions): wariant.txt z kluczem _klucz, po którym strojenie.py rozpoznaje wynik
        open(os.path.join(A.out, 'wariant.txt'), 'w').write(A.wariant + '\n'); main1(); return
    if ';' in A.wariant:   # kilka wariantów w jednym procesie Blendera (strojenie, 17.11): --wariant 'a=1;a=2' → <out>/v0, <out>/v1 …
        baza = A.out
        for k, w in enumerate(A.wariant.split(';')):
            WAR.clear(); WAR.update(dict((p.split('=') + [''])[:2] for p in w.split(',') if p)); A.out = os.path.join(baza, 'v%d' % k); os.makedirs(A.out, exist_ok=True)
            open(os.path.join(A.out, 'wariant.txt'), 'w').write(w + '\n'); main1()
        return
    main1()


def korekta_w_blenderze(pk, prm):
    """Zapas dla korekta_barwy.py bez PIL (21.11, maszyny Actions): PNG przez bpy (bajty 8-bit bez zmiany przestrzeni barw), koryguj() z numpy,
    zaokrąglenie jak w korekta_barwy.py (×255 + 0,5). Kontrola: na tym samym renderze różnica do wersji z PIL ≤ 1/255."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import korekta_barwy as KB
    im = bpy.data.images.load(pk); im.colorspace_settings.name = 'Non-Color'; w, h = im.size
    a = np.round(np.array(im.pixels[:], dtype=np.float64).reshape(h, w, 4) * 255) / 255
    b = np.floor(np.clip(KB.koryguj(a, *[float(v) for v in prm]), 0, 1) * 255 + .5) / 255
    im.pixels[:] = b.astype(np.float32).ravel(); im.filepath_raw = pk; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)
    print('korekta barwy (Blender, bez PIL):', pk)


def ogol(G, gal):
    """Świerk leżący (23.11): goły kawałek pnia nad przekrojem jak na wzorze (pieniek wystaje za koronę). Bez gałęzi o nasadzie niżej niż gol·H nad cięciem
    i bez tych, które po opadnięciu sięgają za cięcie; razem z nimi znikają ich gałązki (nasada przy usuniętej gałęzi)."""
    from mathutils.kdtree import KDTree
    L = G['lezy']; H = G['H']; zc = L['ciecie'] * H; zg = zc + float(WAR.get('gol', 0.09)) * H; zs = zc + float(WAR.get('golz', 0.03)) * H
    out = [g for g in gal if g.poz == 0]; usun = []
    for poz in (1, 2, 3):
        kd = None
        if usun:
            P = np.concatenate([g.P for g in usun]); kd = KDTree(len(P))
            for k, q in enumerate(P): kd.insert(q, k)
            kd.balance()
        for g in [g for g in gal if g.poz == poz]:
            zle = g.P[0, 2] < zg or g.P[:, 2].min() < zs or (kd is not None and kd.find(g.P[0])[2] < 0.6)
            (usun if zle else out).append(g)
    print(f'LEZY goły pień: usunięto {len(usun)} z {len(gal)} gałęzi (nasada < {zg:.1f} j.)')
    return out


def poloz(G, pts):
    """Świerk leżący (swierk_lezy, 23.11): przecięcie pnia na wysokości ciecie·H (przekrój zamknięty ścianą z materiałem drewna ze słojami), obrót o −90° wokół
    osi widoku (czubek w lewo), odchylenie yaw wokół pionu (przekrój widać z ukosa jak na wzorze), szyszki na stronie od widza. → punkty, kotwica (środek przekroju)."""
    import bmesh
    L = G['lezy']; zc = L['ciecie'] * G['H']
    dr = bpy.data.materials.new('przekroj'); dr.use_nodes = True; nt = dr.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.8
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['UV'], sep.inputs[0])   # UV ściany przekroju = (x, y) przed obrotem: słoje wokół osi pnia
    m1 = nt.nodes.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; nt.links.new(sep.outputs[0], m1.inputs[0]); nt.links.new(sep.outputs[0], m1.inputs[1])
    m2 = nt.nodes.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; nt.links.new(sep.outputs[1], m2.inputs[0]); nt.links.new(sep.outputs[1], m2.inputs[1])
    m3 = nt.nodes.new('ShaderNodeMath'); m3.operation = 'ADD'; nt.links.new(m1.outputs[0], m3.inputs[0]); nt.links.new(m2.outputs[0], m3.inputs[1])
    r = nt.nodes.new('ShaderNodeMath'); r.operation = 'SQRT'; nt.links.new(m3.outputs[0], r.inputs[0])
    ns = nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 0.9; ns.inputs['Detail'].default_value = 3.0; nt.links.new(tc.outputs['Object'], ns.inputs['Vector'])
    rr = nt.nodes.new('ShaderNodeMath'); rr.operation = 'MULTIPLY_ADD'; rr.inputs[2].default_value = 0.0; nt.links.new(ns.outputs['Fac'], rr.inputs[0]); rr.inputs[1].default_value = 0.35
    ra = nt.nodes.new('ShaderNodeMath'); ra.operation = 'ADD'; nt.links.new(r.outputs[0], ra.inputs[0]); nt.links.new(rr.outputs[0], ra.inputs[1])
    sn = nt.nodes.new('ShaderNodeMath'); sn.operation = 'MULTIPLY'; sn.inputs[1].default_value = float(WAR.get('slojy', 5.5)); nt.links.new(ra.outputs[0], sn.inputs[0])
    fr = nt.nodes.new('ShaderNodeMath'); fr.operation = 'PINGPONG'; fr.inputs[1].default_value = 0.5; nt.links.new(sn.outputs[0], fr.inputs[0])
    rp = nt.nodes.new('ShaderNodeValToRGB'); e0, e1 = rp.color_ramp.elements; e0.position, e1.position = float(WAR.get('sr0', 0.12)), float(WAR.get('sr1', 0.42)); e0.color = ST.srgb(L['slój']); e1.color = ST.srgb(L['drewno'])   # sr0, sr1: brzegi słoju (bramka D3 23.11: cienkie ciemne słoje na jasnym przekroju jak na wzorze, nie tarcza)
    nt.links.new(fr.outputs[0], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], b.inputs['Base Color'])
    nt.links.new(rp.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = float(WAR.get('pem', 0.35))   # przekrój od prawej, w cieniu światła z lewej: jasny jak na wzorze
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        bm = bmesh.new(); bm.from_mesh(o.data)
        w = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, zc), plane_no=(0, 0, 1), clear_inner=True)
        if o.name.startswith('kora'):
            kr = [e for e in w['geom_cut'] if isinstance(e, bmesh.types.BMEdge) and all(abs(v.co.x) < 6 and abs(v.co.y) < 6 for v in e.verts)]
            nf = bmesh.ops.contextual_create(bm, geom=kr)['faces']
            print(f'LEZY przekrój: krawędzi {len(kr)}, ścian {len(nf)}')
            o.data.materials.append(dr)
            uv = bm.loops.layers.uv.active or bm.loops.layers.uv.new()
            for f in nf:
                f.material_index = len(o.data.materials) - 1; f.smooth = False
                for lp in f.loops: lp[uv].uv = (lp.vert.co.x, lp.vert.co.y)
        bm.to_mesh(o.data); bm.free()
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:   # przekrój w (0, 0, 0): pień od cięcia
        o.data.transform(Matrix.Translation((0, 0, -zc)))
    rot = Matrix.Rotation(math.radians(L['yaw']), 4, 'Z') @ Matrix.Rotation(math.radians(-90), 4, 'Y') @ Matrix.Rotation(math.radians(float(WAR.get('roll', 180))), 4, 'Z')   # roll: obrót wokół osi pnia przed położeniem (która strona korony na wierzchu)
    for o in [o for o in bpy.data.objects if o.type == 'MESH']: o.data.transform(rot); o.data.update()
    V = np.concatenate([np.array([v.co[:] for v in o.data.vertices]) for o in bpy.data.objects if o.type == 'MESH' and len(o.data.vertices)])
    # szyszki: na liściach od strony widza (najmniejsze y), w środkowej części korony, zwisają w dół (lekko skośnie), nieco przed igłami
    lis = [o for o in bpy.data.objects if o.name.startswith('liscie')]
    if L['szyszek'] and lis:
        Vl = np.array([v.co[:] for v in lis[0].data.vertices]); rng = np.random.default_rng(int(WAR.get('szz', 5)))
        x0, x1 = Vl[:, 0].min(), Vl[:, 0].max(); cm = bpy.data.materials.new('szyszka'); cm.use_nodes = True; n2 = cm.node_tree; bb = n2.nodes['Principled BSDF']
        vo = n2.nodes.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = float(WAR.get('szs', 1.8)); t2 = n2.nodes.new('ShaderNodeTexCoord'); n2.links.new(t2.outputs['Object'], vo.inputs['Vector'])
        r2 = n2.nodes.new('ShaderNodeValToRGB'); a0, a1 = r2.color_ramp.elements; a0.position, a1.position = 0.0, float(WAR.get('lzr', 0.22)); a0.color = ST.srgb(WAR.get('lzc', '#2e1608')); a1.color = ST.srgb(WAR.get('lzk', '#a8642a'))   # 23.11: duże łuski (3–4 rzędy jak na wzorze), jasne z ciemnymi szczelinami; przy szs 4,5 i bez kontrastu szyszki w grze wyglądały jak gładkie fasolki
        n2.links.new(vo.outputs['Distance'], r2.inputs['Fac']); n2.links.new(r2.outputs['Color'], bb.inputs['Base Color']); bb.inputs['Roughness'].default_value = 0.6
        bm2 = n2.nodes.new('ShaderNodeBump'); bm2.inputs['Strength'].default_value = float(WAR.get('lzb', 0.9)); n2.links.new(vo.outputs['Distance'], bm2.inputs['Height']); n2.links.new(bm2.outputs['Normal'], bb.inputs['Normal'])
        wyb = []
        for k in range(L['szyszek']):
            u = (k + 0.5 + rng.uniform(-0.3, 0.3)) / L['szyszek']; xc = x0 + (0.22 + 0.62 * u) * (x1 - x0)
            zt = Vl[np.abs(Vl[:, 0] - xc) < 3.0, 2]
            if not len(zt): continue
            zg = zt.max(); zh = rng.uniform(-0.4, 0.75) * zg   # nad pniem i pod nim (wzór: szyszki w całej koronie), nie na samej osi
            pas = Vl[(np.abs(Vl[:, 0] - xc) < 2.0) & (np.abs(Vl[:, 2] - zh) < 2.0)]
            if not len(pas): continue
            wyb.append(pas[np.argmin(pas[:, 1])] + np.array([0, float(WAR.get('szg', 0.6)), 0]))   # trochę za najbliższymi igłami (częściowo przykryte)
            if rng.random() < 0.45: wyb.append(wyb[-1] + np.array([rng.uniform(1.4, 2.0) * rng.choice([-1, 1]), 0.4, rng.uniform(-0.6, 0.6)]))   # para obok siebie jak na wzorze
        for p in wyb:
            sz = L['szyszka'] * rng.uniform(0.85, 1.1); bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, location=(p[0], p[1], p[2] - 1.4 * sz)); o = bpy.context.object
            o.scale = (0.85 * sz, 0.85 * sz, 2.0 * sz); o.rotation_euler = (math.radians(rng.uniform(-10, 10)), math.radians(rng.uniform(-30, 30)), 0); o.data.materials.append(cm)
            for pp in o.data.polygons: pp.use_smooth = True
        bpy.context.view_layer.update()
        V = np.concatenate([V] + [np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices]) for o in bpy.data.objects if o.name.startswith('Sphere')])
    print(f'LEZY: cięcie {zc:.1f} j., długość {V[:, 0].max() - V[:, 0].min():.1f}, wysokość {V[:, 2].max() - V[:, 2].min():.1f}, szyszek {L["szyszek"]}')
    return V


def main1():
    GAT = GATUNKI()
    lista = [x for x in A.only.split(',') if x] or ['brzoza']
    for nazwa in lista:
        G = GAT[nazwa]; ST.scena(A); s = bpy.context.scene
        s.cycles.max_bounces = 8; s.cycles.transparent_max_bounces = 8; s.render.threads = int(WAR.get('watki', 2))
        s.cycles.use_denoising = WAR.get('odszum', G.get('odszum', '1')) == '1'
        s.cycles.filter_width = float(WAR.get('filtr', G.get('filtr', 0.75)))   # filtr piksela 0,75 (domyślny Blendera 1,5 zmiękczał liście w _z: tor gry brzozy 208 px, brzeg korony 0,80 → 0,94 wzoru)
        G = GAT[nazwa]; pts = zbuduj(nazwa, G)
        if G.get('lezy'): pts = poloz(G, pts)
        ST.swiatla(float(WAR.get('sw', G.get('sw', 1.0))))
        s.world.node_tree.nodes['Background'].inputs[1].default_value = float(WAR.get('nieb', G.get('nieb', 0.55)))
        s.view_settings.exposure = float(WAR.get('eks', G.get('eks', 0.0)))
        x0, x1 = pts[:, 0].min(), pts[:, 0].max(); z1 = pts[:, 2].max(); z0 = pts[:, 2].min() if G.get('lezy') or G.get('madrosci') else -1.0
        u = math.radians(float(WAR.get('el', G.get('el', 4.0))))
        px = G.get('px', 2.0)
        ST._kamera(((x0 + x1) / 2, 0, (z0 + z1) / 2), (0, math.cos(u), -math.sin(u)), (x1 - x0) * 1.03, (z1 - z0) * 1.03, px, A, ogniskowa=float(WAR.get('ogn', 70)))
        ST.render(A, G['plik'], kotwica=(0, 0, 0), px=px)
        if G.get('korekta'):   # zwykły python3 z PIL (Blender nie ma PIL); ta sama transformacja, którą sprawdziła bramka na renderze
            import subprocess; pk = os.path.join(A.out, G['plik'] + '.png')
            r = subprocess.run(['python3', '-P', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'korekta_barwy.py'), pk] + [str(v) for v in G['korekta']], capture_output=True, text=True)
            print(r.stdout.strip())
            if r.returncode != 0:
                if 'PIL' not in r.stderr: raise RuntimeError('korekta_barwy: ' + r.stderr[-400:])
                korekta_w_blenderze(pk, G['korekta'])   # 21.11: maszyna bez PIL (GitHub Actions): ta sama funkcja koryguj() w numpy Blendera
        if G.get('brzeg2d'):   # kasztanowiec (21.11, E1): jasny brzeg korony w 2D na renderze (brzeg_2d.py; lekcja jakarandy: parametrami się nie dało)
            import subprocess; subprocess.run(['python3', '-P', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'brzeg_2d.py'), os.path.join(A.out, G['plik'] + '.png')] + [str(v) for v in G['brzeg2d']], check=True)


if not MODUL: main()
