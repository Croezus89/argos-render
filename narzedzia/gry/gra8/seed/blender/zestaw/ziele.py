# -*- coding: utf-8 -*-
"""„Zestaw Seed”: generator rodziny ZIELE NISKIE (18.11.2026; `GRAFIKA-PLAN.md` §3.2): rozeta liści na ogonkach + drobne kwiaty.
Gatunki (preset `gatunek`): fiołki leśne (`fiolki`, blaszka sercowata, 5 płatków z ostrogą na zgiętej szypułce), zawilce (`zawilce`, liść dłoniasto
wcinany w okółku na łodydze, 6–8 białych listków okwiatu z żółtymi pręcikami), koniczyna leśna (`koniczyna`, liście trójlistkowe na pędach, różowa
kulista główka z drobnych kwiatków). Wzory projektantki 14.11 (wzór,zawilce-pory,koniczyna-lesna-etapy}.jpg`);
z obrazu tylko liczby (karty `studio/krytyk/seed-pilot/{fiolki,zawilce,koniczyna}-KARTA.md`), w plikach gry nie ma z niego ani piksela.
Bez tekstur z zewnątrz: kontur blaszki i płatka z liczb (biegunowo), kolor w wierzchołkach.

Budowa (1 j. Blendera = 1 j. gry; kępa stoi na z = 0, kotwica (0, 0, 0) pod środkiem kępy; kamera z przodu, lekko z góry, patrzy w +Y):
  1. kępa = n_roslin roślin w elipsie szer × gleb (kopuła: rośliny przy brzegach niższe);
  2. roślina = rozeta n_lisci liści na ogonkach (łuk z nasady w bok i w górę, blaszka na końcu zwrócona do widza i ku górze) + n_pedow pędów
     (szypułka albo łodyga) zakończonych kwiatem (albo pąkiem, udział `paki`); na pędzie `wezly` węzłów po `wezel_n` liści (okółek zawilca,
     naprzemianległe liście koniczyny), pod główką koniczyny para liści (`pod_glowka`);
  3. blaszka (gwiazda wokół środka: pierścienie od środka do konturu): `serce` (sercowata, karbowana, zatoka u nasady), `dlon` (dłoniasta: n_klap
     klap z nasady, wcięcia do `wciecie`, ząbki na klapach), `trojlist` (3 jajowate listki z jaśniejszą plamą); złożenie w V wzdłuż nerwów, koniec w dół;
  4. kwiat: `fiolek` (2 górne, 2 boczne z białą bródką, dolny z ciemnymi żyłkami, ostroga z tyłu, pomarańczowe oczko), `zawilec` (n_platkow listków
     okwiatu w miseczce, żółte pręciki wokół zielonkawego słupka), `glowka` (kula z n_kwiatkow drobnych rurek: jasne nasady, różowe końce, ciemny rdzeń).
Światło i kamera: `studio.py` (biblia światła: słońce z lewej u góry).

PARAMETRY są na zewnątrz (strojenie bez edycji skryptu, `studio/narzedzia/strojenie.py`): WSPOLNE ← PRESETY[gatunek] ← `--ustawienia <plik.json>` ←
`--wariant k=v,k=v` (albo JSON, klucze od „_” pomijane: maszyny Actions). Barwy: hex sRGB + liczby do strojenia (`l_jas`, `l_nasyc`, `l_odc`,
`kw_jas`, `kw_nasyc`, `kw_odc`: jasność ×, nasycenie ×, odcień ± stopni). Wiele wariantów w jednym procesie: `--warianty <plik>` (wiersz
`nazwa<TAB>k=v,k=v`) → `<out>/<nazwa>/r_<gatunek>.png + .json`.

Użycie:
  $BLENDER -b -t 2 -P gry/gra8/seed/blender/zestaw/ziele.py -- --out <kat> --wariant gatunek=fiolki [--ustawienia <json>] [--warianty <plik>] [--cel 700] [--tlo]
    bez --cel: render w rozmiarze gry (mały sprite, px = px0); --cel N: pełny render (_z, najdłuższy bok N px) i mały przez eksport (px0)
Bramka: python3 -I studio/krytyk/seed-pilot/rosliny-partia1/bramka.py <fiolki|zawilce|koniczyna> <kat> --out <wyniki> --etap A
Eksport: python3 gry/gra8/seed/blender/eksport.py <kat> gry/gra8/seed/index.html
"""
import bpy, math, os, sys, json, time, colorsys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import studio as ST

# własne argumenty (studio.argumenty() zna tylko --out --samples --cel --tlo --wariant --szybko --only)
_argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
EXTRA = {}
for k in ('--ustawienia', '--warianty'):
    if k in _argv:
        i = _argv.index(k); EXTRA[k] = _argv[i + 1]; del _argv[i:i + 2]
sys.argv = sys.argv[:sys.argv.index('--') + 1] + _argv if '--' in sys.argv else sys.argv
A = ST.argumenty(); CEL0 = A.cel
WAR = {}
GORA = np.array([0.0, 0.0, 1.0]); KU_WIDZOWI = np.array([0.0, -1.0, 0.0])

WSPOLNE = dict(
    gatunek='fiolki', ziarno=7, H=20.0, el=14.0, px=5.0, probki=64, odszum=0, filtr=0.75, ogn=70, marg=1.04, dol_0=0.012, dol_marg=0.04, ay_maly=0, ay_z=0,
    # kępa (długości w H, kąty w stopniach)
    n_roslin=9, szer=1.05, gleb=0.35, kopula=0.35, los_h=0.12, nasada_r=0.0,
    # uklad=1 (18.11, fiołki): kępa WARSTWAMI zamiast losowo w elipsie, żeby bramka nie zależała od ziarna: u_pier pierścieni elipsy (środek 1 roślina,
    # brzeg najwięcej, w równych odstępach kątowych z drganiem u_drg), wysokość 1 − u_kop·r²; na brzegu u_brzeg_n × więcej liści, u_brzeg_b × mniejszych,
    # wachlarzem u_wach° na zewnątrz; kwiaty na brzegu u_brzeg_kw × mniejsze, ich liczba u_kw_n ×, pochylenie pędów u_ped_r (środek) → 1 (brzeg);
    # u_kop_kw ≥ 0: osobne obniżenie pędów brzegu (kwiaty kopułą nad liśćmi, jak wzór; −1 = jak u_kop); liczby liści, pędów i pąków zaokrąglane z rozproszeniem błędu (suma w kępie stała). uklad=0: dawny układ losowy (bez zmian dla innych roślin)
    uklad=0, u_pier=3, u_kop=0.35, u_drg=0.25, u_brzeg_n=1.5, u_brzeg_b=0.75, u_wach=80, u_brzeg_kw=0.85, u_kw_n=1.0, u_ped_r=0.3, u_kop_kw=-1.0,
    # rozeta: ogonki i blaszki
    n_lisci=6, og_dl=0.5, og_los=0.25, og_kat0=30, og_kat1=70, og_luk=0.25, og_r=0.0055, og_tyl=0.5,
    blaszka=0.26, b_los=0.2, b_kat=30, b_gora=0.65, b_widz=0.75, b_los_n=0.35, b_fald=0.12, b_opad=0.12, b_obrot=25,
    ksztalt='serce', b_szer=0.95, zatoka=0.32, plat=0.12, ostr=0.25, n_zab=16, zab_gl=0.05,
    n_klap=5, klapa_w=1.0, klapa_p=1.3, klapa_bok=0.3, wciecie=0.28, rozpiet=150, n_pod=1, pod_gl=0.0,
    list_kat=72, list_bok=0.9, list_szer=0.62, list_og=0.05,
    # barwa liścia (sRGB) i rozrzut
    l_nas='2a4a0c', l_sr='4c8420', l_kon='86b83c', l_pot=1.0, nerw=0.12, l_plama=0.0, l_jas=1.0, l_nasyc=1.0, l_odc=0.0,
    glab_tyl=0.3, glab_nas=0.35, los_kol=0.08, l_zolte=0.0, l_brzeg=0.0, kw_brzeg=0.0, og_kol='5c7a26', og_nas='4a3020',
    # pędy (szypułki, łodygi) i węzły z liśćmi
    n_pedow=3, ped_h=0.85, ped_los=0.15, ped_rozch=14, ped_luk=0.1, ped_r=0.0045, ped_kol='6a7a30', ped_nas='5a3a28',
    kw_zgiecie=100, kw_luk=0.12, wezly=0, wezel_n=3, wezel_poz=0.6, wezel_og=0.06, wezel_b=0.85, wezel_kat=35, pod_glowka=0, paki=0.15,
    # kwiat
    kwiat='fiolek', kw_r=0.075, kw_los=0.12, kw_widz=0.7, kw_gora=0.25, kw_bok=0.3, kw_kubek=0.25,
    kw_kol='8a34b6', kw_ciemny='3c0a62', kw_jasny='b884e0', kw_srodek='f4eef0', kw_oko='e8a030', kw_jas=1.0, kw_nasyc=1.0, kw_odc=0.0,
    n_platkow=6, platek_szer=0.5, platek_los=0.12, n_precik=22, ostroga=0.5, precik_r0=0.14, precik_r1=0.26, precik_gr=0.045,   # pierścień pręcików zawilca i promień główki pręcika (× R; zawilce-KARTA §5)
    pkt='', pkt_sk=1.0, pkt_los=0.0,   # koniczyna: końce pędów w punktach 'x:y;x:y' (× H od kotwicy; karta koniczyny §5), skala i rozrzut
    n_kwiatkow=90, glowka_wydl=1.12, kw_wznies=0.35, kwiatek_dl=0.5, kwiatek_szer=0.13, kwiatek_nas=0.55, kwiatek_jas=0.3,
    # światło i materiał
    z_skala=7.0, z_gr=0.07, z_prom=4.0, z_gr2=0.1, z_jas=0.0, z_cien=0.0,   # nerwacja w materiale (0 = wyłączona)
    sw=1.1, nieb=0.35, eks=0.0, szorst=0.45, polysk=0.35, przeswit=0.18, przeswit_kw=0.3, nasyc=1.0,
)
# Presety gatunków: liczby wyjściowe z wzorów 14.11 (pomiar barw: mediana pikseli wzoru; reszta z karty), dalej strojenie
PRESETY = {
    'fiolki': dict(   # Woodland violets (karta fiolki-KARTA.md §5, 18.11): kępa 0,478, nasady w środkowej połowie szerokości, ok. 25 liści sercowatych
        # (12 dużych w pierścieniu + mniejsze w głębi, karbowane 10–14 ząbków na stronę, jaśniejsza siateczka nerwów), 22–25 kwiatów + ok. 10 pąków
        # na szypułkach zgiętych w hak, środki kwiatów 0,45–0,81 H; barwy z pikseli wzoru (liście 101,118,15; w świetle 155,179,60; cień 43,50,1)
        ay_maly=115, ay_z=450,   # rozdzielczość z karty (spec obiekty.py)
        n_roslin=11, szer=0.6, gleb=0.35, kopula=0.35, n_lisci=2, og_dl=0.28, og_los=0.45, og_kat0=20, og_kat1=60, ksztalt='serce', blaszka=0.22, b_los=0.3,
        b_kat=40, b_widz=0.9, b_szer=0.95, zatoka=0.3, n_zab=24, zab_gl=0.05,
        l_nas='2b3201', l_sr='657610', l_kon='9bb33c', nerw=0.12, z_skala=8.0, z_gr=0.06, z_prom=3.0, z_gr2=0.08, z_jas=0.3, z_cien=0.15,
        n_pedow=3, ped_h=0.56, ped_los=0.28, ped_rozch=25, kwiat='fiolek', kw_r=0.11, kw_widz=0.88, kw_zgiecie=105, kw_luk=0.1, wezly=0, paki=0.3,
        kw_kol='7426a6', kw_ciemny='32084e', kw_jasny='9a54cc'),
    'zawilce': dict(   # Wood anemones: szeroka kopuła, liście 3-dzielne (klapy z podklapami i ząbkami) w okółku na łodydze, białe kwiaty nad liśćmi
        ay_maly=115, ay_z=450,
        n_roslin=12, szer=1.0, gleb=0.35, kopula=0.4, n_lisci=2, og_dl=0.35, og_kat0=20, og_kat1=60, ksztalt='dlon', blaszka=0.3, b_kat=35, b_fald=0.06,
        n_klap=3, klapa_w=1.1, klapa_p=2.4, klapa_bok=0.12, wciecie=0.22, rozpiet=210, n_pod=2, pod_gl=0.35, n_zab=8, zab_gl=0.12,
        n_pedow=2, ped_h=0.92, ped_rozch=12, wezly=1, wezel_n=3, wezel_poz=0.42, wezel_og=0.05, wezel_b=1.0, wezel_kat=15,
        kwiat='zawilec', kw_r=0.11, kw_zgiecie=0, kw_widz=0.85, kw_gora=0.45, paki=0.12, n_platkow=6, platek_szer=0.6, kw_kubek=0.3,
        kw_kol='f2eee2', kw_ciemny='d8c8b8', kw_jasny='fffdf4', kw_srodek='c8d070', kw_oko='e8c040', przeswit_kw=0.35,
        l_nas='1e3c06', l_sr='3e7a16', l_kon='7cb034', nerw=0.25),
    'koniczyna': dict(   # Woodland clover: krzaczek z wąskiej nasady (wys./szer. ok. 1,18), liście trójlistkowe na pędach, ok. 7 różowych jajowatych główek u góry
        ay_maly=105, ay_z=480,   # karta koniczyny 19.11 (P1 wzoru przy 105 najwyżej 0,87)
        n_roslin=1, szer=0.03, gleb=0.03, kopula=0.0, n_lisci=3, og_dl=0.3, ksztalt='trojlist', blaszka=0.3, b_fald=0.1, zatoka=0.0, ostr=0.2, list_szer=0.56,
        n_zab=0, zab_gl=0.0, n_pedow=7, ped_h=0.85, ped_los=0.15, ped_rozch=30, ped_luk=0.12, ped_r=0.011, wezly=2, wezel_n=1, wezel_poz=0.5,
        wezel_og=0.1, wezel_b=1.0, wezel_kat=35, pod_glowka=1, kwiat='glowka', kw_r=0.095, kw_zgiecie=0, paki=0.1,
        n_kwiatkow=150, glowka_wydl=1.2, kw_wznies=1.1, kwiatek_dl=0.38, kwiatek_szer=0.2, kwiatek_nas=0.35, kwiatek_jas=0.15, przeswit_kw=0.12, kw_jas=0.85, kw_nasyc=1.15,
        kw_kol='c81e78', kw_ciemny='6a0a3c', kw_jasny='ff9ccc', kw_srodek='f8e8f0', l_nas='2e5a04', l_sr='5e9a10', l_kon='a8d040', l_plama=0.35,
        ped_kol='7a9a2a', ped_nas='5e6a20', og_kol='7a9a2a'),
}


def gat(): return str(WAR.get('gatunek', WSPOLNE['gatunek']))


def _v(k):
    if k in WAR: return WAR[k]
    p = PRESETY.get(gat(), {})
    return p[k] if k in p else WSPOLNE[k]


def w(k): return float(_v(k))


def s(k): return str(_v(k))


def nrm(v):
    v = np.asarray(v, float); n = np.linalg.norm(v, axis=-1, keepdims=True); return v / np.maximum(n, 1e-9)


def kolor(h, jas=1.0, nasyc=1.0, odc=0.0):
    """hex sRGB → liniowe RGB, po zmianie jasności (×), nasycenia (×) i odcienia (± stopni) w HSV (strojenie barwy liczbami)."""
    h = h.lstrip('#'); r, g, b = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    hh, ss, vv = colorsys.rgb_to_hsv(r, g, b); hh = (hh + odc / 360) % 1; ss = min(1.0, ss * nasyc); vv = min(1.0, vv * jas)
    c = colorsys.hsv_to_rgb(hh, ss, vv)
    return np.array([((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c])


def lk(k): return kolor(s(k), w('l_jas'), w('l_nasyc'), w('l_odc'))


def kk(k): return kolor(s(k), w('kw_jas'), w('kw_nasyc'), w('kw_odc'))


def mix(a, b, t): return a + (b - a) * t


# ---------- siatki zbierane według materiału ----------
class Zbior:
    def __init__(self): self.V, self.F, self.C, self.U, self.n = [], [], [], [], 0

    def dodaj(self, V, F, C, U=None):
        """U: współrzędne blaszki (u wzdłuż osi 0 → 1, v w poprzek) dla nerwacji w materiale; bez U zera."""
        V = np.asarray(V, float); C = np.asarray(C, float)
        if C.ndim == 1: C = np.repeat(C[None], len(V), 0)
        self.V.append(V); self.C.append(C); self.U.append(np.zeros((len(V), 2)) if U is None else np.asarray(U, float))
        self.F.extend([[i + self.n for i in f] for f in F]); self.n += len(V)

    def gotowe(self): return (np.concatenate(self.V), self.F, np.concatenate(self.C), np.concatenate(self.U)) if self.V else None


# ---------- kontur 2D (gwiazda wokół środka: pierścienie od środka do konturu) ----------
RINGI = (0.3, 0.62, 0.86, 1.0)
RINGI_B = (0.3, 0.62, 0.86, 0.95, 1.0)   # z wąskim pasem brzegu (l_brzeg > 0)


def gwiazda(c, O, ringi=RINGI):
    N = len(O); V = [np.asarray(c, float)]; rr = [0.0]; jj = [-1]
    for f in ringi: V.extend(c + f * (O - c)); rr += [f] * N; jj += list(range(N))
    F = [[0, 1 + j, 1 + (j + 1) % N] for j in range(N)]
    for k in range(len(ringi) - 1):
        a = 1 + k * N; b = 1 + (k + 1) * N
        F += [[a + j, b + j, b + (j + 1) % N, a + (j + 1) % N] for j in range(N)]
    return np.array(V), F, np.array(rr), np.array(jj)


def zabki(t0, n, gl, ostre=0.5):
    """Mnożnik promienia: n zaokrąglonych ząbków (karby) na odcinku fazy t0 ∈ [0, 1), ostre wcięcia między nimi."""
    if n <= 0 or gl <= 0: return np.ones_like(t0)
    q = (t0 * n) % 1.0; return 1 - gl * (1 - np.sin(np.pi * q) ** ostre)


def ksztalt_serce(N=96):
    """Blaszka sercowata (fiołek): elipsa, ostry koniec, zaokrąglone płaty u nasady, zatoka przy ogonku, brzeg karbowany. u: 0 zatoka → 1 koniec."""
    t = np.linspace(-np.pi, np.pi, N, endpoint=False); a = 0.5; b = 0.5 * w('b_szer')
    r = 1 / np.sqrt((np.cos(t) / a) ** 2 + (np.sin(t) / b) ** 2)
    r *= 1 + w('ostr') * np.maximum(0, np.cos(t)) ** 6
    sn = np.pi - np.abs(t)
    r *= 1 + w('plat') * np.exp(-((sn - 0.75) / 0.45) ** 2)
    r *= 1 - w('zatoka') * np.exp(-(sn / 0.3) ** 2)
    r *= zabki((t + np.pi) / (2 * np.pi), int(round(w('n_zab'))), w('zab_gl'))
    O = np.stack([np.cos(t) * r, np.sin(t) * r], 1); u0 = O[0, 0]; O[:, 0] -= u0; c = np.array([-u0, 0.0])
    L = O[:, 0].max(); return [(c / L, O / L, [(np.zeros(2), 0.0)])]


def ksztalt_dlon(N=200):
    """Blaszka dłoniasta (zawilec): n_klap klinowatych klap z nasady w rozpiętości `rozpiet`, wcięcia do `wciecie`, ząbki na klapach. Środek = nasada."""
    S = math.radians(w('rozpiet')) / 2; n = max(1, int(round(w('n_klap')))); t = np.linspace(-np.pi, np.pi, N, endpoint=False)
    th = -S + (np.arange(n) + 0.5) * 2 * S / n; wd = S / n * w('klapa_w'); r = np.zeros_like(t)
    for i, q in enumerate(th):
        x = (t - q) / wd; L = 1 - w('klapa_bok') * (q / S) ** 2
        ph = np.clip((x + 1) / 2, 0, 0.999)   # faza wzdłuż brzegu klapy: podklapy (n_pod, głębokie wcięcia) i ząbki (n_zab)
        pr = np.clip(1 - np.abs(x) ** w('klapa_p'), 0, 1) * L * zabki(ph, int(round(w('n_pod'))), w('pod_gl'), 0.8) * zabki(ph, int(round(w('n_zab'))), w('zab_gl'), 0.7)
        r = np.maximum(r, pr)
    r = np.where(np.abs(t) <= S + 0.5 * wd, np.maximum(r, w('wciecie')), np.maximum(r, 0.035))
    O = np.stack([np.cos(t) * r, np.sin(t) * r], 1); L = O[:, 0].max()
    return [(np.zeros(2), O / L, [(np.zeros(2), q) for q in th])]


def ksztalt_trojlist(N=56):
    """Liść trójlistkowy (koniczyna): środkowy listek wzdłuż osi, boczne pod ±list_kat; listki jajowate, każdy osobną gwiazdą."""
    out = []; k = math.radians(w('list_kat'))
    for phi, Ll in ((0.0, 1.0), (k, w('list_bok')), (-k, w('list_bok'))):
        a = Ll * 0.5; b = a * w('list_szer'); t = np.linspace(-np.pi, np.pi, N, endpoint=False)
        r = 1 / np.sqrt((np.cos(t) / a) ** 2 + (np.sin(t) / b) ** 2)
        r *= 1 + w('ostr') * np.maximum(0, np.cos(t)) ** 6
        r *= 1 - 0.35 * np.exp(-((np.pi - np.abs(t)) / 0.5) ** 2)   # klinowata nasada listka
        r *= 1 - w('zatoka') * np.exp(-(t / 0.18) ** 2)   # wycięty koniec (u koniczyny zwykle 0)
        r *= zabki((t + np.pi) / (2 * np.pi), int(round(w('n_zab'))), w('zab_gl'))
        d = np.array([math.cos(phi), math.sin(phi)]); p = np.array([-d[1], d[0]]); c = d * (w('list_og') + a * 0.95)
        O = c + np.cos(t)[:, None] * r[:, None] * d + np.sin(t)[:, None] * r[:, None] * p
        out.append((c, O, [(np.zeros(2), phi)]))
    L = max(o[1][:, 0].max() for o in out)
    return [(c / L, O / L, [(o, f) for o, f in ns]) for c, O, ns in out]


KSZTALTY = {'serce': ksztalt_serce, 'dlon': ksztalt_dlon, 'trojlist': ksztalt_trojlist}


def blaszka(Z, P, Ax, Nx, Lb, kol0, rng, wzor):
    """Blaszka liścia: P punkt nasady, Ax oś (ku końcowi), Nx normalna (do widza i w górę), Lb długość, kol0 barwa liścia (z rozrzutem)."""
    Ax = nrm(Ax); Nx = nrm(Nx - Ax * (Nx @ Ax)); Vx = np.cross(Nx, Ax)
    KN, KS, KK = lk('l_nas'), lk('l_sr'), lk('l_kon')
    for (c, O, nerwy) in wzor:
        V2, F, rr, jj = gwiazda(c, O, RINGI_B if w('l_brzeg') > 0 else RINGI)
        # odległość od najbliższego nerwu (prosta przez o pod kątem fi) → złożenie w V i jaśniejszy nerw
        d = np.full(len(V2), 9.0)
        for (o, fi) in nerwy:
            e = np.array([math.cos(fi), math.sin(fi)]); q = V2 - o; d = np.minimum(d, np.abs(q[:, 0] * e[1] - q[:, 1] * e[0]))
        u = V2[:, 0]; z = w('b_fald') * d - w('b_opad') * np.clip(u, 0, None) ** 2
        X = P + Lb * (u[:, None] * Ax + V2[:, 1:2] * Vx + z[:, None] * Nx)
        q = np.clip(u, 0, 1) ** w('l_pot')
        C = np.where((q < 0.5)[:, None], KN + (KS - KN) * np.minimum(1, 2 * q)[:, None], KS + (KK - KS) * (2 * q - 1)[:, None])
        C = C * (kol0 / np.maximum(KS, 1e-4))[None]
        C *= (1 + w('nerw') * np.exp(-(d / 0.02) ** 2))[:, None]
        if w('l_brzeg') > 0: C *= (1 + w('l_brzeg') * np.clip((rr - 0.9) / 0.1, 0, 1))[:, None]   # jaśniejszy brzeg blaszki (E2, F1: jasne liście na zewnątrz kępy)
        if w('l_plama') > 0:   # jaśniejsza plama listka (koniczyna): pas w połowie promienia od środka, po stronie końca
            kat = np.arctan2(V2[:, 1] - c[1], V2[:, 0] - c[0]); cfi = np.cos(kat - math.atan2(c[1], c[0]))
            C *= (1 + w('l_plama') * np.exp(-((rr - 0.62) / 0.16) ** 2) * (cfi > -0.2))[:, None]
        Z.dodaj(X, F, C, V2)


# ---------- łodyga: rura sześciokątna wzdłuż punktów ----------
def rura(Z, P, r0, k0, k1, zw=0.5):
    P = np.asarray(P, float); n = len(P); T = nrm(np.gradient(P, axis=0)); u = np.linspace(0, 1, n); V, C, F = [], [], []
    for i in range(n):
        a = nrm(np.cross(T[i], np.array([0.3, 0.2, 1.0]))); b = np.cross(T[i], a); rk = r0 * (1 - zw * u[i]); c = mix(k0, k1, min(1.0, u[i] / 0.25))
        for q in range(6):
            fi = q * math.pi / 3; V.append(P[i] + (a * math.cos(fi) + b * math.sin(fi)) * rk); C.append(c)
    for i in range(n - 1):
        for q in range(6): F.append([i * 6 + q, i * 6 + (q + 1) % 6, (i + 1) * 6 + (q + 1) % 6, (i + 1) * 6 + q])
    Z.dodaj(np.array(V), F, np.array(C))


def bezier(P, n):
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * P[0] + 3 * (1 - t) ** 2 * t * P[1] + 3 * (1 - t) * t ** 2 * P[2] + t ** 3 * P[3]


def luk(P0, T0, T1, L, n=12):
    """Łuk długości L od P0, kierunek obraca się od T0 do T1 (zgięcie szypułki fiołka)."""
    out = [P0]; p = np.array(P0, float)
    for i in range(1, n + 1):
        d = nrm(mix(T0, T1, i / n)); p = p + d * L / n; out.append(p.copy())
    return np.array(out)


# ---------- kwiaty ----------
def sfera(Z, O, ax, r, wydl, kol, n1=8, n2=12):
    """Elipsoida (pąk, rdzeń główki): oś ax, promień r, wydłużenie wzdłuż osi."""
    ax = nrm(ax); a = nrm(np.cross(ax, np.array([0.3, 0.2, 1.0]))); b = np.cross(ax, a); V, F = [], []
    for i in range(n1 + 1):
        th = math.pi * i / n1
        for j in range(n2):
            fi = 2 * math.pi * j / n2; V.append(O + ax * math.cos(th) * r * wydl + (a * math.cos(fi) + b * math.sin(fi)) * math.sin(th) * r)
    for i in range(n1):
        for j in range(n2): F.append([i * n2 + j, i * n2 + (j + 1) % n2, (i + 1) * n2 + (j + 1) % n2, (i + 1) * n2 + j])
    V = np.array(V); C = kol(V) if callable(kol) else np.repeat(np.asarray(kol)[None], len(V), 0); Z.dodaj(V, F, C)


def platek(Z, O, pd, Fn, L, szer, kubek, kol_fn, N=28, nasada=0.12):
    """Płatek: owal od środka kwiatu (u 0 → 1) w kierunku pd w płaszczyźnie kwiatu, miseczka ku normalnej Fn; kol_fn(u, v, rr) → barwa."""
    pd = nrm(pd - Fn * (pd @ Fn)); pv = np.cross(Fn, pd); t = np.linspace(-np.pi, np.pi, N, endpoint=False); a = 0.5; b = 0.5 * szer
    r = 1 / np.sqrt((np.cos(t) / a) ** 2 + (np.sin(t) / b) ** 2); r *= 1 - 0.45 * np.exp(-((np.pi - np.abs(t)) / 0.6) ** 2)   # zwężona nasada (paznokieć)
    O2 = np.stack([0.5 + np.cos(t) * r, np.sin(t) * r], 1); c = np.array([0.5, 0.0])
    V2, F, rr, jj = gwiazda(c, O2, (0.35, 0.7, 0.9, 1.0) if w('kw_brzeg') > 0 else (0.35, 0.7, 1.0)); u = V2[:, 0]; v = V2[:, 1]
    z = kubek * u ** 2 + 0.15 * kubek * (v / max(b, 1e-3)) ** 2
    X = O + L * ((nasada + u * (1 - nasada))[:, None] * pd + v[:, None] * pv + z[:, None] * Fn)
    Z.dodaj(X, F, kol_fn(u, v / max(b, 1e-3), rr))


def kwiat_fiolek(ZP, ZS, O, Fn, Up, R, rng):
    """Fiołek: 2 górne płatki, 2 boczne (biała bródka), dolny szerszy z ciemnymi żyłkami, ostroga z tyłu, oczko."""
    Fn = nrm(Fn); Up = nrm(Up - Fn * (Up @ Fn)); Rt = np.cross(Up, Fn)
    K, Kc, Kj, Ks = kk('kw_kol'), kk('kw_ciemny'), kk('kw_jasny'), kk('kw_srodek')

    def kol(baza, zylki):
        def f(u, v, rr):
            c = mix(Kc, K, np.clip(u / 0.35, 0, 1)[:, None]); c = mix(c, Kj, (np.clip((u - 0.55) / 0.45, 0, 1) * 0.6)[:, None])
            if baza: c = mix(c, Ks, (np.exp(-(u / 0.22) ** 2) * baza)[:, None])
            if zylki: c = c * (1 - zylki * (np.abs(np.sin(v * 7.5)) < 0.35) * (u < 0.55))[:, None]
            if w('kw_brzeg') > 0: c = mix(c, Kj, (w('kw_brzeg') * np.clip((rr - 0.9) / 0.1, 0, 1))[:, None])   # jaśniejszy brzeg płatka (karta §5: L* ok. 57)
            return c
        return f
    for (kat, L, sz, z0, baza, zyl) in ((-24, 1.0, 0.62, -0.06, 0, 0), (24, 1.0, 0.62, -0.06, 0, 0), (-98, 0.86, 0.52, -0.02, 0.8, 0),
                                       (98, 0.86, 0.52, -0.02, 0.8, 0), (180, 0.92, 0.74, 0.02, 0.9, 0.55)):
        a = math.radians(kat + rng.normal() * 5); pd = Up * math.cos(a) + Rt * math.sin(a)
        platek(ZP, O + Fn * z0 * R, pd, Fn, R * L * rng.uniform(0.93, 1.07), sz, w('kw_kubek'), kol(baza, zyl))
    # ostroga: z tyłu kwiatu, lekko w górę (pąk w tym samym kolorze)
    sfera(ZP, O - Fn * R * 0.35 * w('ostroga') + Up * R * 0.05, -Fn + Up * 0.3, R * 0.14, 2.2 * w('ostroga') + 0.4, mix(K, Kc, 0.3), 6, 8)
    sfera(ZS, O + Fn * 0.05 * R - Up * 0.05 * R, Fn, R * 0.11, 0.6, kk('kw_oko'), 5, 8)


def kwiat_zawilec(ZP, ZS, O, Fn, R, rng):
    """Zawilec: n_platkow listków okwiatu w miseczce, pręciki (żółte), słupek (zielonkawy)."""
    Fn = nrm(Fn); a0 = nrm(np.cross(Fn, np.array([0.3, 0.2, 1.0]))); b0 = np.cross(Fn, a0); n = max(3, int(round(w('n_platkow'))))
    K, Kc, Kj = kk('kw_kol'), kk('kw_ciemny'), kk('kw_jasny')

    def kol(u, v, rr):
        c = mix(Kc, K, np.clip(u / 0.4, 0, 1)[:, None]); return mix(c, Kj, (np.clip((u - 0.5) / 0.5, 0, 1) * 0.7)[:, None])
    f0 = rng.uniform(0, 2 * math.pi)
    for i in range(n):
        fi = f0 + 2 * math.pi * i / n + rng.normal() * 0.12; pd = a0 * math.cos(fi) + b0 * math.sin(fi)
        platek(ZP, O + Fn * (0.01 * (i % 2)) * R, pd, Fn, R * rng.uniform(1 - w('platek_los'), 1 + w('platek_los')), w('platek_szer') * rng.uniform(0.9, 1.1), w('kw_kubek'), kol, nasada=0.05)
    Ko = kk('kw_oko'); m = max(0, int(round(w('n_precik'))))
    for i in range(m):   # pręciki: drobne kulki na pierścieniu, uniesione ku normalnej
        fi = 2 * math.pi * i / max(1, m) + rng.normal() * 0.1; rp = R * rng.uniform(w('precik_r0'), w('precik_r1'))
        sfera(ZS, O + (a0 * math.cos(fi) + b0 * math.sin(fi)) * rp + Fn * R * rng.uniform(0.1, 0.18), Fn, R * w('precik_gr'), 1.0, Ko * rng.uniform(0.9, 1.1), 3, 5)
    sfera(ZS, O + Fn * R * 0.08, Fn, R * 0.11, 0.8, kk('kw_srodek'), 5, 8)


def glowka(ZP, ZS, O, ax, R, rng, pak=False):
    """Główka koniczyny: rdzeń + n_kwiatkow rurek (piramidki) po elipsoidzie, jasne nasady, różowe końce; pąk: mniejsza, zielonkawa."""
    ax = nrm(ax); a0 = nrm(np.cross(ax, np.array([0.3, 0.2, 1.0]))); b0 = np.cross(ax, a0); wy = w('glowka_wydl')
    K, Kc, Kj, Ks = kk('kw_kol'), kk('kw_ciemny'), kk('kw_jasny'), kk('kw_srodek')
    if pak: K = mix(K, lk('l_kon'), 0.55); Kj = mix(Kj, lk('l_kon'), 0.4)
    sfera(ZS, O, ax, R * 0.8, wy, Kc * 0.8, 6, 10)
    n = max(8, int(round(w('n_kwiatkow') * (0.6 if pak else 1.0)))); g = math.pi * (3 - math.sqrt(5)); V, F, C = [], [], []
    for i in range(n):
        cz = 1 - 1.75 * (i + 0.5) / n   # od czubka (1) do −0,75 (spód główki bez rurek)
        rs = math.sqrt(max(0.0, 1 - cz * cz)); fi = i * g; nn = ax * cz + (a0 * math.cos(fi) + b0 * math.sin(fi)) * rs
        p = O + R * 0.78 * (ax * cz * wy + (nn - ax * cz)); d = nrm(nn + ax * w('kw_wznies')); L = R * w('kwiatek_dl') * rng.uniform(0.8, 1.2)
        e1 = nrm(np.cross(d, np.array([0.3, 0.2, 1.0]))); e2 = np.cross(d, e1); sz = R * w('kwiatek_szer'); b0i = len(V)
        for q in range(4): fq = q * math.pi / 2 + rng.uniform(0, 0.5); V.append(p + (e1 * math.cos(fq) + e2 * math.sin(fq)) * sz)
        V.append(p + d * L)
        mlody = max(0.0, cz)   # młodsze kwiatki u czubka: końce jaśniejsze
        cn = mix(K, Ks, w('kwiatek_nas')); ct = mix(K, Kj, w('kwiatek_jas') * mlody) * rng.uniform(0.9, 1.1)
        C += [cn] * 4 + [ct]
        for q in range(4): F.append([b0i + q, b0i + (q + 1) % 4, b0i + 4])
    ZP.dodaj(np.array(V), F, np.array(C))


# ---------- kępa ----------
def uklad_warstwy(rng, n, H):
    """uklad=1: nasady roślin na u_pier pierścieniach elipsy szer × gleb (środek (0, gleb·H)); r = 0 środek (1 roślina), r = 1 brzeg; liczba roślin
    na pierścieniu ∝ r (obwód), kąty w równych odstępach + drganie u_drg odstępu; pierwsza roślina brzegu dokładnie w kotwicy (0, 0) (P3: przód kępy)."""
    K = max(2, int(round(w('u_pier')))); a = w('szer') * H; b = w('gleb') * H; rk = np.arange(K) / (K - 1)
    cs = np.floor(np.cumsum(rk[1:] / rk[1:].sum()) * (n - 1) + 0.5).astype(int); m = [1] + list(np.diff(np.concatenate([[0], cs])))
    xs, ys, rr, th = [], [], [], []
    for k in range(K):
        mk = int(m[k]); brzeg = k == K - 1
        if mk <= 0: continue
        f0 = -math.pi / 2 if brzeg else rng.uniform(0, 2 * math.pi)
        for q in range(mk):
            staly = brzeg and q == 0
            t = f0 + 2 * math.pi * q / mk + (0.0 if staly else rng.uniform(-0.5, 0.5) * w('u_drg') * 2 * math.pi / mk)
            r = rk[k] if staly else min(1.0, rk[k] * (1 + rng.uniform(-0.5, 0.5) * w('u_drg') / (K - 1)))
            xs.append(a * r * math.cos(t)); ys.append(b + b * r * math.sin(t)); rr.append(r); th.append(t)
    return np.array(xs), np.array(ys), np.array(rr), np.array(th)


def kepa():
    rng = np.random.default_rng(int(w('ziarno'))); H = w('H'); el = math.radians(w('el'))
    ZL, ZO, ZP, ZS = Zbior(), Zbior(), Zbior(), Zbior()   # liście, łodygi, płatki, środki
    wzor = KSZTALTY[s('ksztalt')](); KS = lk('l_sr'); kwt = s('kwiat')
    n = max(1, int(round(w('n_roslin')))); xs = (-1 + (np.arange(n) + 0.5) * 2 / n + rng.uniform(-0.35, 0.35, n) / n) * w('szer') * H
    rng.shuffle(xs); ex = np.clip(xs / max(1e-6, w('szer') * H), -1, 1)
    # podstawa kępy: elipsa szer × gleb, przednim punktem w (0, 0) (kotwica); roślina najbliżej środka stoi na przodzie (P3: najniższe piksele pod kotwicą)
    ys = w('gleb') * H * (1 - np.sqrt(1 - ex ** 2) * rng.uniform(-1, 1, n)); i0 = int(np.argmin(np.abs(xs))); xs[i0] = 0.0; ys[i0] = 0.0   # P3: nasada przedniej rośliny dokładnie w kotwicy
    if n == 1: xs[:] = 0; ys[:] = 0
    WARSTWY = int(round(w('uklad'))) == 1 and n > 1
    if WARSTWY: xs, ys, rr, th = uklad_warstwy(rng, n, H)
    ogk, ogn = lk('og_kol'), lk('og_nas'); pk, pn = lk('ped_kol'), lk('ped_nas')
    acc = {k: (rng.uniform(0, 1) if WARSTWY else 0.0) for k in ('lisc', 'ped', 'pak')}   # fazy zaokrągleń z rozproszeniem błędu (tylko uklad=1)

    def ile(k, x):   # liczba całkowita z x: suma po kępie = suma x (± 1), niezależnie od ziarna
        a0 = acc[k]; acc[k] = a0 + x; return int(math.floor(acc[k]) - math.floor(a0))

    def czy_pak():
        return rng.random() < w('paki') if not WARSTWY else ile('pak', w('paki')) > 0

    def kol_lisc(zw, gl, wys):
        c = KS * rng.uniform(1 - w('los_kol'), 1 + w('los_kol'))
        if rng.random() < w('l_zolte'): c = mix(c, lk('l_kon'), 0.5)
        return c * (1 - w('glab_tyl') * gl) * (1 - w('glab_nas') * max(0.0, 1 - wys))

    def lisc_na(P0, d_h, L_og, kat_og, Lb, gl, wys):
        """Ogonek z P0 w kierunku poziomym d_h (kąt cięciwy kat_og nad poziomem), łuk, blaszka na końcu."""
        a = math.radians(kat_og); E = P0 + L_og * (math.cos(a) * d_h + math.sin(a) * GORA)
        Pc = [P0, P0 + GORA * L_og * 0.45 + d_h * L_og * 0.08, E - (math.cos(a) * d_h + math.sin(a) * GORA) * L_og * 0.3 + GORA * L_og * w('og_luk') * 0.4, E]
        pts = bezier(Pc, 16); rura(ZO, pts, w('og_r') * H, ogn, ogk)
        b = math.radians(w('b_kat') + rng.normal() * 12); Ax = math.cos(b) * d_h + math.sin(b) * GORA
        Nx = GORA * w('b_gora') + KU_WIDZOWI * w('b_widz') + rng.normal(size=3) * w('b_los_n')
        ob = math.radians(rng.normal() * w('b_obrot')); Ax = nrm(Ax); Nx = nrm(Nx - Ax * (Nx @ Ax)); Nx = Nx * math.cos(ob) + np.cross(Ax, Nx) * math.sin(ob)
        blaszka(ZL, pts[-1] - Ax * Lb * 0.02, Ax, Nx, Lb, kol_lisc(0, gl, wys), rng, wzor)

    PKT = [tuple(float(t) for t in q.split(':')) for q in s('pkt').split(';') if q.strip()] if s('pkt') else []
    for i in range(n):
        x0, y0 = xs[i], ys[i]; kop = 1 - w('kopula') * (x0 / max(1e-6, w('szer') * H)) ** 2
        if WARSTWY:   # warstwy: wysokość z promienia pierścienia, kierunek „na zewnątrz” = normalna elipsy w punkcie nasady
            r = float(rr[i]); kop = 1 - w('u_kop') * r * r
            fn = math.atan2(math.sin(th[i]) / max(1e-6, w('gleb')), math.cos(th[i]) / max(1e-6, w('szer'))); f0 = rng.uniform(0, 2 * math.pi)
        hs = kop * rng.uniform(1 - w('los_h'), 1 + w('los_h'))
        gl = float(np.clip(0.5 * y0 / max(1e-6, w('gleb') * H), 0, 1))
        nl = ile('lisc', w('n_lisci') * (1 + (w('u_brzeg_n') - 1) * r)) if WARSTWY else int(round(w('n_lisci')))
        for j in range(nl):   # rozeta
            if WARSTWY:
                q = (j + 0.5) / max(1, nl); dr = rng.uniform(-0.5, 0.5) * w('u_drg')
                fi = fn + math.radians(w('u_wach')) * (q - 0.5 + dr / max(1, nl)) if r > 0.25 else f0 + 2 * math.pi * (q + dr / max(1, nl))
                d_h = np.array([math.cos(fi), math.sin(fi), 0.0])
                if r <= 0.75 and d_h[1] > 0 and w('og_tyl') >= 0.5: d_h[1] *= -1   # środek: liście w tył odbite do przodu (deterministycznie)
            else:
                fi = rng.uniform(0, 2 * math.pi); d_h = np.array([math.cos(fi), math.sin(fi), 0.0])
                if d_h[1] > 0 and rng.random() < w('og_tyl'): d_h[1] *= -1   # mniej liści w tył (z tyłu kępy i tak zasłonięte)
            P0 = np.array([x0, y0, 0.0]) + d_h * rng.uniform(0, w('nasada_r')) * H
            L_og = w('og_dl') * H * hs * rng.uniform(1 - w('og_los'), 1 + w('og_los')); kat = rng.uniform(w('og_kat0'), w('og_kat1'))
            Lb = w('blaszka') * H * rng.uniform(1 - w('b_los'), 1 + w('b_los')) * (0.85 + 0.15 * kop)
            if WARSTWY: Lb *= 1 - (1 - w('u_brzeg_b')) * r
            lisc_na(P0, d_h, L_og, kat, Lb, gl, (L_og * math.sin(math.radians(kat)) / H) / max(1e-6, w('og_dl')))
        npd = ile('ped', w('n_pedow') * (1 + (w('u_kw_n') - 1) * r)) if WARSTWY else int(round(w('n_pedow')))
        for j in range(npd):   # pędy z kwiatem
            if WARSTWY:
                q = (j + 0.5) / max(1, npd); dr = rng.uniform(-0.5, 0.5) * w('u_drg') / max(1, npd)
                fi = fn + math.radians(w('u_wach')) * (q - 0.5 + dr) if r > 0.25 else f0 + 1.3 + 2 * math.pi * (q + dr)
                d_h = nrm(np.array([math.cos(fi), math.sin(fi) * 0.6, 0.0]))
                lam = math.radians(w('ped_rozch') * (w('u_ped_r') + (1 - w('u_ped_r')) * r) * rng.uniform(0.85, 1.15))
                hp = w('ped_h') * H * hs * rng.uniform(1 - w('ped_los'), 1 + w('ped_los'))
                if w('u_kop_kw') >= 0: hp *= (1 - w('u_kop_kw') * r * r) / max(1e-6, kop)
            else:
                fi = rng.uniform(0, 2 * math.pi); d_h = np.array([math.cos(fi), math.sin(fi) * 0.6, 0.0]); d_h = nrm(d_h)
                lam = math.radians(rng.uniform(0.3, 1.0) * w('ped_rozch')); hp = w('ped_h') * H * hs * rng.uniform(1 - w('ped_los'), 1 + w('ped_los'))
            if n == 1:   # krzaczek z wąskiej nasady: pędy wachlarzem w płaszczyźnie obrazu (jak na wzorze koniczyny), wyższe w środku
                u = (j + 0.5) / max(1, w('n_pedow')) * 2 - 1; fi = math.atan2(rng.uniform(-0.35, 0.35), u); d_h = nrm(np.array([math.cos(fi), math.sin(fi), 0.0]))
                lam = math.radians(abs(u) * w('ped_rozch') * rng.uniform(0.8, 1.2) + 3); hp *= 1 - 0.25 * u * u
            P0 = np.array([x0, y0, 0.0]) + d_h * rng.uniform(0, max(w('nasada_r'), 0.01)) * H
            T = P0 + hp * (math.sin(lam) * d_h + math.cos(lam) * GORA)
            if n == 1 and PKT and j < len(PKT):   # koniczyna (karta §5, L2): koniec pędu w zadanym punkcie (x/H, y/H od kotwicy), grona 2/3/2
                px_, pz_ = PKT[j]; T = np.array([px_ * H * w('pkt_sk'), rng.normal() * 0.02 * H - 0.03 * H, pz_ * H * w('pkt_sk')])
                T[0] += rng.normal() * w('pkt_los') * H; T[2] += rng.normal() * w('pkt_los') * H
                d_h = nrm(np.array([T[0] - P0[0] + 1e-6, T[1] - P0[1], 0.0])); hp = float(np.linalg.norm(T - P0)); lam = math.atan2(abs(T[0] - P0[0]), max(1e-6, T[2]))
            Pc = [P0, P0 + GORA * hp * 0.4 + d_h * hp * math.sin(lam) * 0.15, T - (math.sin(lam * 1.4) * d_h + math.cos(lam * 1.4) * GORA) * hp * 0.35 + d_h * hp * w('ped_luk'), T]
            pts = bezier(Pc, 24); pak = czy_pak(); R = w('kw_r') * H * rng.uniform(1 - w('kw_los'), 1 + w('kw_los')) * (0.7 if pak else 1.0)
            if WARSTWY: R *= 1 - (1 - w('u_brzeg_kw')) * r
            for k in range(int(round(w('wezly')))):   # węzły z liśćmi (okółek zawilca, liście koniczyny)
                fz = w('wezel_poz') + (k - (w('wezly') - 1) / 2) * 0.22 + rng.normal() * 0.04; Pz = pts[int(np.clip(fz, 0.05, 0.95) * (len(pts) - 1))]
                m = max(1, int(round(w('wezel_n')))); f0 = rng.uniform(0, 2 * math.pi) + k * 2.4
                for q in range(m):
                    fq = f0 + 2 * math.pi * q / m; dq = nrm(np.array([math.cos(fq), math.sin(fq) * 0.8, 0.0]))
                    if n == 1: dq = nrm(dq * 0.5 + d_h)   # koniczyna: liście na zewnątrz wachlarza
                    lisc_na(Pz, dq, w('wezel_og') * H * rng.uniform(0.8, 1.2), w('wezel_kat') + rng.normal() * 10, w('blaszka') * w('wezel_b') * H * rng.uniform(1 - w('b_los'), 1 + w('b_los')), gl * 0.6, 0.5 + 0.5 * fz)
            if kwt == 'fiolek' or (kwt == 'zawilec' and pak):   # szypułka zgięta u szczytu: kwiat patrzy w bok (fiołek), pąk zwisa
                Fn = nrm(d_h * (1 - w('kw_widz')) * w('kw_bok') + KU_WIDZOWI * w('kw_widz') + GORA * w('kw_gora') + rng.normal(size=3) * 0.15)
                zg = math.radians(w('kw_zgiecie') if not pak else 150); Fh = nrm(Fn - GORA * (Fn @ GORA))
                T1 = nrm(GORA * math.cos(zg) + Fh * math.sin(zg)); ark = luk(pts[-1], nrm(pts[-1] - pts[-2]), T1, w('kw_luk') * H * hs)
                pts = np.concatenate([pts, ark[1:]])
            rura(ZO, pts, w('ped_r') * H, pn, pk, 0.3)
            Tk = nrm(pts[-1] - pts[-3])
            if kwt == 'fiolek':
                if pak: sfera(ZP, pts[-1] + Tk * R * 0.5, Tk, R * 0.3, 1.9, mix(kk('kw_kol'), kk('kw_ciemny'), 0.5))
                else: kwiat_fiolek(ZP, ZS, pts[-1] + Tk * R * 0.25 + Fn * R * 0.15, Fn, GORA, R, rng)
            elif kwt == 'zawilec':
                if pak: sfera(ZP, pts[-1] + Tk * R * 0.45, Tk, R * 0.33, 1.5, mix(kk('kw_kol'), kk('kw_ciemny'), 0.4))
                else:
                    Fn = nrm(GORA * w('kw_gora') + KU_WIDZOWI * w('kw_widz') + d_h * w('kw_bok') * 0.5 + rng.normal(size=3) * 0.18)
                    kwiat_zawilec(ZP, ZS, pts[-1] + Tk * R * 0.05, Fn, R, rng)
            else:
                if w('pod_glowka') > 0:   # para liści tuż pod główką
                    for q in (-1, 1):
                        dq = nrm(np.cross(Tk, GORA) * q + d_h * 0.4 + KU_WIDZOWI * 0.2)
                        if not np.isfinite(dq).all() or np.linalg.norm(dq) < 0.5: dq = np.array([q * 1.0, 0.0, 0.0])
                        lisc_na(pts[-4], dq, w('wezel_og') * H * 0.5, 20 + rng.normal() * 8, w('blaszka') * 0.8 * H, gl * 0.4, 1.0)
                glowka(ZP, ZS, pts[-1] + Tk * R * 0.55, Tk + GORA, R, rng, pak)
    return ZL, ZO, ZP, ZS


def mat(nazwa, przeswit, szorst=None, polysk=None, zylki=False):
    m = bpy.data.materials.new(nazwa)
    if not m.node_tree: m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = w('szorst') if szorst is None else szorst; b.inputs['Specular IOR Level'].default_value = w('polysk') if polysk is None else polysk
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'kol'
    hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = w('nasyc'); nt.links.new(at.outputs['Color'], hs.inputs['Color'])
    kol = hs.outputs['Color']
    if zylki and (w('z_jas') > 0 or w('z_cien') > 0): kol = nerwacja(nt, kol)
    nt.links.new(kol, b.inputs['Base Color'])
    if przeswit > 0:   # liście i płatki przepuszczają światło
        tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); nt.links.new(kol, tr.inputs['Color'])
        mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = przeswit
        nt.links.new(b.outputs['BSDF'], mx.inputs[1]); nt.links.new(tr.outputs['BSDF'], mx.inputs[2])
        nt.links.new(mx.outputs['Shader'], nt.nodes['Material Output'].inputs['Surface'])
    return m


def nerwacja(nt, kol):
    """Nerwacja blaszki w rozdzielczości renderu (siatka blaszki ma 4 pierścienie, barwa wierzchołków jej nie uniesie): współrzędne blaszki
    'uvl' → siateczka (Voronoi, odległość do krawędzi komórki, z_skala komórek na długość, grubość z_gr) + nerwy główne promieniście od nasady
    (z_prom, grubość z_gr2); barwa × (1 − z_cien + (z_jas + z_cien) · nerw): jaśniejsze nerwy, ciemniejsze pola między nimi (rysunek 0–2 px, F1)."""
    N = nt.nodes; L = nt.links.new
    uv = N.new('ShaderNodeAttribute'); uv.attribute_name = 'uvl'
    vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = w('z_skala'); L(uv.outputs['Vector'], vo.inputs['Vector'])
    def zakres(x, a, b0, c, d):
        m = N.new('ShaderNodeMapRange'); m.inputs['From Min'].default_value = a; m.inputs['From Max'].default_value = b0
        m.inputs['To Min'].default_value = c; m.inputs['To Max'].default_value = d; L(x, m.inputs['Value']); return m.outputs['Result']
    def op(o, a, b0=None, v=None):
        m = N.new('ShaderNodeMath'); m.operation = o; L(a, m.inputs[0])
        if b0 is not None: L(b0, m.inputs[1])
        if v is not None: m.inputs[1].default_value = v
        return m.outputs['Value']
    siec = zakres(vo.outputs['Distance'], 0.0, w('z_gr'), 1.0, 0.0)
    sp = N.new('ShaderNodeSeparateXYZ'); L(uv.outputs['Vector'], sp.inputs['Vector'])
    th = op('ARCTAN2', sp.outputs['Y'], sp.outputs['X']); pr = op('ABSOLUTE', op('SINE', op('MULTIPLY', th, v=w('z_prom'))))
    prom = zakres(pr, 0.0, w('z_gr2'), 1.0, 0.0); nerw = op('MAXIMUM', siec, prom)
    f = N.new('ShaderNodeMath'); f.operation = 'MULTIPLY_ADD'; L(nerw, f.inputs[0]); f.inputs[1].default_value = w('z_jas') + w('z_cien'); f.inputs[2].default_value = 1 - w('z_cien')
    sc = N.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; L(kol, sc.inputs[0]); L(f.outputs['Value'], sc.inputs['Scale']); return sc.outputs['Vector']


def kadr(pts):
    """Kadr kamery (jak w main1): środek, szerokość, wysokość w rzucie (pion kamery vv = y sin el + z cos el), środek pionu zc."""
    u = math.radians(w('el')); vv = pts[:, 1] * math.sin(u) + pts[:, 2] * math.cos(u)
    x0, x1 = float(pts[:, 0].min()), float(pts[:, 0].max()); z1 = float(vv.max()); z0 = min(-0.5, float(vv.min())); zc = (z0 + z1) / 2
    return (x0 + x1) / 2, (x1 - x0) * w('marg'), (z1 - z0) * w('marg'), zc


def podnies(V, d0, k):
    """P3 (kotwica): w obrazie z kamery perspektywicznej (kadr k) siatka nie niżej niż d0 H nad kotwicą, po bokach linia w górę (dol_marg · |x|),
    jak dol_marg w pierzasty.py; liście i płatki d0 = dol_0, łodygi d0 = 0: najniżej zostają nasady pędów przedniej rośliny w kotwicy.
    Bliższe kamerze punkty wypadają w obrazie niżej (kamera nad kotwicą), stąd warunek w rzucie, nie w samym vv."""
    u = math.radians(w('el')); H = w('H'); cx, W_, H_, zc = k; fov = 2 * math.atan(18.0 / w('ogn')); odl = (W_ * 1.12 / 2) / math.tan(fov / 2)
    d = np.array([0.0, math.cos(u), -math.sin(u)]); up = np.array([0.0, math.sin(u), math.cos(u)]); C = np.array([cx, 0.0, zc / math.cos(u)]) - d * odl
    dep0 = float((-C) @ d); a0 = float((-C) @ up) / dep0
    kk_ = a0 + (d0 * H + w('dol_marg') * np.abs(V[:, 0])) / dep0; q = (V - C) @ up; dep = (V - C) @ d
    V = V.copy(); V[:, 2] += np.maximum(0.0, (dep * kk_ - q) / (math.cos(u) + kk_ * math.sin(u))); return V


def siatka(nazwa, V, F, kol, U, m):
    me = bpy.data.meshes.new(nazwa); me.from_pydata(V.tolist(), [], F); me.update()
    at = me.attributes.new('kol', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.hstack([np.clip(kol, 0, 1), np.ones((len(kol), 1))]).astype(np.float32).ravel())
    au = me.attributes.new('uvl', 'FLOAT_VECTOR', 'POINT'); au.data.foreach_set('vector', np.hstack([U, np.zeros((len(U), 1))]).astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', np.full(len(me.polygons), True, bool))
    o = bpy.data.objects.new(nazwa, me); bpy.context.scene.collection.objects.link(o); o.data.materials.append(m)


def main1():
    t0 = time.time()
    ST.scena(A); sc = bpy.context.scene
    sc.cycles.max_bounces = 8; sc.cycles.transparent_max_bounces = 8   # wątki: -t z wiersza poleceń (lokalnie 2, Actions 0 = wszystkie rdzenie)
    sc.cycles.filter_width = w('filtr'); sc.cycles.use_denoising = w('odszum') > 0; sc.cycles.samples = int(w('probki'))
    ZL, ZO, ZP, ZS = kepa()
    G = [(nm, Z.gotowe(), mf, 0.0 if nm == 'lodygi' else w('dol_0')) for nm, Z, mf in (
        ('liscie', ZL, lambda: mat('ziele_lisc', w('przeswit'), zylki=True)), ('lodygi', ZO, lambda: mat('ziele_lodyga', 0.0, 0.6, 0.2)),
        ('platki', ZP, lambda: mat('ziele_platek', w('przeswit_kw'), 0.5, 0.25)), ('srodki', ZS, lambda: mat('ziele_srodek', 0.0, 0.6, 0.2)))]
    G = [(nm, list(g), mf, d0) for nm, g, mf, d0 in G if g is not None]
    for _ in range(2):   # kadr z obecnej siatki → podniesienie → kadr się nieco zmienia → drugi raz (zbieżne)
        k = kadr(np.concatenate([g[0] for _, g, _, _ in G]))
        for nm, g, mf, d0 in G: g[0] = podnies(g[0], d0, k)
    for nm, g, mf, d0 in G: siatka(nm, g[0], g[1], g[2], g[3], mf())
    pts = np.concatenate([g[0] for _, g, _, _ in G])
    print(f"ZIELE {gat()}: wierzchołków {len(pts)} (liście {ZL.n}, łodygi {ZO.n}, płatki {ZP.n}, środki {ZS.n})")
    ST.swiatla(w('sw')); sc.world.node_tree.nodes['Background'].inputs[1].default_value = w('nieb'); sc.view_settings.exposure = w('eks')
    u = math.radians(w('el')); px = w('px'); cx, W_, H_, zc = kadr(pts); ay_j = zc + H_ * 1.12 / 2   # kotwica od górnej krawędzi kadru (j. gry)
    if w('ay_maly') > 0: px = float(w('ay_maly') / ay_j)   # rozdzielczość z karty (spec ay_maly): ten sam rozmiar sprite'a przy każdym wariancie strojenia
    A.cel = int(round(w('ay_z') * max(W_, H_) / ay_j)) if (CEL0 and w('ay_z') > 0) else CEL0   # _z: ay ≈ spec ay_z
    ST._kamera((cx, 0, zc / math.cos(u)), (0, math.cos(u), -math.sin(u)), W_, H_, px, A, ogniskowa=w('ogn'))
    if A.tlo: ST.cien_pod(80, 40)
    ST.render(A, 'r_' + gat(), kotwica=(0, 0, 0), px=px); kotwica_nasada('r_' + gat())
    print(f'CZAS {time.time() - t0:.1f} s')


def kotwica_nasada(klucz):
    """P3: ax = środek nasady w obrazie (mediana x kryjących pikseli w 3 dolnych rzędach małego sprite'a, jak bramka), bo w kępie wielu roślin
    najniższe piksele (nasady pędów przedniej rośliny, ogonki w perspektywie) nie leżą dokładnie nad punktem (0, 0, 0). ay bez zmian (linia ziemi)."""
    pj = os.path.join(A.out, klucz + '.json'); m = json.load(open(pj)); im = bpy.data.images.load(os.path.join(A.out, klucz + '.png'))
    W, H = im.size; px = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(px); a = px.reshape(H, W, 4)[::-1, :, 3] > 0.5; bpy.data.images.remove(im)
    ys, xs = np.nonzero(a)
    if not len(ys): return
    pas = 3 * m['px'] / m['px0']; xb = float(np.median(xs[ys >= ys.max() - pas])); m['ax_0'] = m['ax']; m['ax'] = round(xb, 2)
    json.dump(m, open(pj, 'w')); print('KOTWICA', klucz, m['ax_0'], '→', m['ax'])


def ustaw(wr):
    WAR.clear()
    if EXTRA.get('--ustawienia'): WAR.update({k: v for k, v in json.load(open(EXTRA['--ustawienia'])).items()})
    if wr.strip().startswith('{'): WAR.update({k: v for k, v in json.loads(wr).items() if not k.startswith('_')})   # --wariant '<json>' (maszyny Actions, strojenie.py)
    else: WAR.update(dict((p.split('=') + [''])[:2] for p in wr.split(',') if p))


def main():
    if EXTRA.get('--warianty'):   # wiele wariantów w jednym procesie: wiersz „nazwa<TAB>k=v,…” → <out>/<nazwa>/
        baza = A.out
        for wiersz in open(EXTRA['--warianty']).read().splitlines():
            if not wiersz.strip(): continue
            nazwa, wr = (wiersz.split('\t') + [''])[:2]
            ustaw(wr); A.out = os.path.join(baza, nazwa); os.makedirs(A.out, exist_ok=True)
            open(os.path.join(A.out, 'wariant.txt'), 'w').write(wr + '\n'); main1()
        return
    ustaw(A.wariant); open(os.path.join(A.out, 'wariant.txt'), 'w').write(A.wariant + '\n'); main1()


main()
