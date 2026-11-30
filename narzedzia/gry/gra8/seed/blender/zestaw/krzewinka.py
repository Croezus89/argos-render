# -*- coding: utf-8 -*-
"""„Zestaw Seed”: generator rodziny KRZEWINKA (18.11.2026; `GRAFIKA-PLAN.md` §3.2, „jagoda i owoc”): niska krzewinka z drobnymi
zdrewniałymi pędami, skrętoległymi małymi liśćmi i jagodami. Gatunki (preset `gatunek`): `czarna` = borówka czarna (Bilberry, `r_borowka`),
`czerwona` = borówka czerwona, brusznica (Lingonberry, `r_brusznica`). Później z tej rodziny: żurawina, bażyna, borówka bagienna (inne liczby).
Wzory projektantki: wzór, `…-borowka-czerwona-etapy.jpg` (formę do gry i liczby podaje karta krytyka;
obraz z generatora to tylko wzór, w plikach gry nie ma z niego ani piksela). Bez tekstur z zewnątrz: kontur liścia z liczb, kolor w wierzchołkach.

Budowa (1 j. Blendera = 1 j. gry; krzewinka stoi na z = 0, kotwica (0, 0, 0) pod środkiem nasady pędów; kamera z przodu, lekko z góry, patrzy w +Y):
  1. końce gałązek: `n_gal` punktów w koronie (elipsa nadgórna w rzucie: środek kor_zc, półwysokość kor_hz, półszerokość kor_rw, wykładnik kor_wyk,
     głębia kor_gl; dół korony kor_dol), gęściej przy powierzchni (kor_pow), przód i tył kępy;
  2. pędy: z nasady `n_pni` pni w wachlarz (grupy końców według kierunku, k-średnie), każdy rozwidla się rekurencyjnie aż do końców gałązek;
     grubość z liczby końców nad rozwidleniem (model rur); przekrój `pien_boki` (borówka czarna: 4 = pędy kanciaste); barwa od nasady (pien_nas) ku
     młodym pędom (pien_kol);
  3. liście skrętoległe (kąt 137,5°) na gałązkach od ułamka `l_od` długości: owalne z ostrym albo tępym końcem (l_p, l_q: profil t^p (1−t)^q),
     ząbkowane (l_zeby, l_zab_gl), łódka wzdłuż nerwu (l_lodka), podwinięty brzeg (l_zwin: brusznica), koniec w dół (l_opad); liść odchylony od pędu
     o l_kat, blaszka zwrócona ku górze i widzowi (l_gora, l_widz); barwa: wnętrze i dół ciemniej (kol_nas), środek (kol_sr), zewnętrzne końce w świetle
     (kol_kon); jaśniejszy nerw (l_nerw) i koniec liścia (l_konc); z tyłu kępy ciemniej (glab_tyl); liście na obrysie korony w rzucie (`obr` > 0,
     od obr_rr superelipsy, rampa obr_szer; brusznica 18.11, E1): blaszką do kamery (obr_widz, obr_gora), jaśniej (obr_jas, ku kol_kon), większe (obr_dl),
     bez dodatkowego losowania (reszta kępy ta sama; obr 0 = borówka czarna bez zmian);
  4. jagody: borówka czarna pojedynczo w kątach liści (`j_gron` 1), granatowoczarne z sinym nalotem (j_nalot, j_nalot_kol), z koronką kielicha
     (j_kielich); brusznica w gronkach na końcach pędów (`j_gron` 2–5), czerwone, błyszczące; strefa wysokości j_z0–j_z1, przód kępy (j_przod);
  5. `wiek` 0–1: etapy wzrostu z tego samego generatora (rozmiar, liczba gałązek, jagody od 0,9).
Światło i kamera: `studio.py` (biblia światła: słońce z lewej u góry).

PARAMETRY są na zewnątrz (strojenie bez edycji skryptu, `studio/narzedzia/strojenie.py`): DOMYSLNE ← GATUNKI[gatunek] ← `--ustawienia <plik.json>` ←
`--wariant k=v,k=v` (albo JSON, klucze od „_” pomijane: maszyny Actions). Kilka wariantów w jednym procesie Blendera: `--warianty <plik>`
(wiersz: `nazwa<TAB>k=v,k=v`) → `<out>/<nazwa>/<klucz>.png + .json`.

Użycie:
  $BLENDER -b -t 2 -P gry/gra8/seed/blender/zestaw/krzewinka.py -- --out <kat> [--ustawienia <json>] [--wariant gatunek=czerwona,…] [--warianty <plik>] [--cel 480] [--tlo]
    bez --cel: render w rozmiarze gry (mały sprite, px = px0: strojenie); --cel N: pełny render (_z) i mały przez eksport (px0)
Bramka: python3 -I studio/krytyk/seed-pilot/rosliny-partia1/bramka.py <obiekt> <kat> --out <wyniki> --etap A
Eksport: python3 gry/gra8/seed/blender/eksport.py <kat> gry/gra8/seed/index.html
"""
import bpy, math, os, sys, json, time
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
A = ST.argumenty()
WAR = {}
GORA = np.array([0.0, 0.0, 1.0]); KU_WIDZOWI = np.array([0.0, -1.0, 0.0])

DOMYSLNE = dict(
    gatunek='czarna', ziarno=5, H=36.0, el=8.0, px=3.2,   # H 36 j. (ay/px ok. 37): przybliżenie gry skaluje sprite do ramki Hc (≤ 280 CSS) z limitem ×9, więc roślina niższa niż ok. 31 j. byłaby w przybliżeniu mniejsza niż wzór; px 3,2 → mały sprite ay ok. 120 (karta)
    probki=48, odszum=0, filtr=0.75, ogn=70, wiek=1.0,
    # korona (ułamki H): elipsa w rzucie, głębia jako ułamek półszerokości
    kor_zc=0.55, kor_hz=0.45, kor_rw=0.43, kor_wyk=2.0, kor_gl=0.75, kor_dol=0.18, kor_pow=0.55, kor_asym=0.0, kor_wyst=0.15,
    # pędy
    n_gal=60, n_pni=12, rozstaw=0.08, rozwidl=0.4, pien_r=0.015, gal_r=0.0035, pien_boki=4, pien_drg=0.005, pien_wzn=0.35,
    pien_nas='5a4a22', pien_kol='6f8f22', pien_t=0.45,
    # liście (długość jako ułamek H)
    l_dl=0.115, l_dl_los=0.18, l_szer=0.6, l_p=0.7, l_q=0.8, l_zeby=9, l_zab_gl=0.06, l_lodka=0.18, l_zwin=0.0, l_opad=0.12, l_skret=0.15,
    l_od=0.25, l_gest=45.0, l_kat=55, l_kat_los=14, l_gora=0.5, l_widz=1.0, l_los=0.3, l_pien=0.25, l_mlode=0.7,
    kol_nas='2e5a04', kol_sr='7aa80c', kol_kon='c8e85a', kol_pot=1.0, kol_brzeg=0.45, l_nerw=0.12, l_konc=0.12, glab_tyl=0.35, los_kol=0.10, l_zolte=0.0,
    # liście na obrysie korony w rzucie kamery (18.11, brusznica, E1: jasny brzeg jak u projektantki); obr 0 = wyłączone (borówka czarna bez zmian)
    obr=0.0, obr_rr=0.8, obr_szer=0.15, obr_widz=0.8, obr_gora=0.3, obr_jas=0.5, obr_q=1.0, obr_dl=1.25, obr_plask=0.0, obr_ao=0.0,
    # obrys w pikselach renderu (18.11, sprawdzone PIL-em: tylko CIEMNE piksele pasa obr_px · wys. przy brzegu sylwetki ku jasności percentyla obr_pp rośliny, siła obr_pk;
    # jasnych nie rusza, jagód nie rusza); 0 = wyłączone
    obr_px=0.0, obr_pk=0.6, obr_pp=60.0,
    szorst=0.55, polysk=0.35, przeswit=0.18, nasyc=1.15, ao=0.45, ao_dl=0.08,
    # jagody (promień jako ułamek H)
    n_jag=48, j_r=0.034, j_r_los=0.12, j_gron=1, j_gron_max=1, j_konce=0, j_odst=2.4, j_z0=0.3, j_z1=0.9, j_przod=0.7, j_splasz=0.9, j_szyp=0.6,
    j_kol='16204a', j_nalot=0.45, j_nalot_kol='7a98cc', j_kielich=0.6, j_szorst=0.42, j_polysk=0.5, j_pow=0.85,
    # kwiaty pięciopłatkowe (20.11, dzika róża; karta róży §5): kw=1 zamiast jagód; punkty `kw_pkt` „x:y:śr;…” (x/H od kotwicy, y/H nad nasadą, średnica/H),
    # pąki `kw_paki` (to samo); kwiat z przodu korony (kw_przod: ułamek głębi korony ku widzowi), blaszką do widza (kw_widz) z odchyleniem na boki (kw_bok)
    kw=0, kw_pkt='', kw_paki='', kw_skala=1.0, kw_przod=0.85, kw_widz=0.8, kw_bok=0.55, kw_kol='e93e72', kw_ciemny='b8204e', kw_jasny='f592b0', kw_brzeg=0.35,
    kw_srodek=0.3, kw_kubek=0.12, kw_dz=0.0, kw_zyl=0.0, kw_pak_sz=0.75, kw_pak_ziel='4a6a12', l_zmin=0.0, kw_min_przod=0.0, kw_gora=0.0, ostrz_z=0.0, kw_szew=0.3, kw_wyc=0.18, kw_prec='e8b838', kw_prec_n=14, kw_prec_r=0.32, kw_pak='a8203e', kw_cel=1, kw_szorst=0.5, kw_polysk=0.25,
    # forsycja (21.11, karta `studio/krytyk/seed-pilot/forsycja-KARTA.md`): wazon=1 zamiast korony z końców gałązek: n_pni długich pędów z jednej nasady,
    # kąt od pionu wz_kat0 (środek) … wz_kat1 (boki, wykładnik wz_pot), długość wz_dl·H (boki krócej o wz_dl_bok), końce przewieszone o wz_luk stopni;
    # boczne gałązki wz_gal na H długości pędu od wz_od, długość wz_gal_dl·H, kąt wz_gal_kat; kw=2: kwiaty czterołatkowe wzdłuż pędów (kw_gest na H, od kw_od,
    # promień kw_r·H, barwy kw_kol / kw_jasny / kw_ciemny, odsunięte od pędu o kw_odst · promień, do widza kw_widz, rozrzut kw_los)
    wazon=0, wz_kat0=6.0, wz_kat1=60.0, wz_pot=1.3, wz_dl=1.0, wz_dl_bok=0.3, wz_luk=25.0, wz_od=0.3, wz_gal=5.0, wz_gal_dl=0.16, wz_gal_kat=40.0, wz_glab=0.6,
    wz_obrys='', wz_szer=0.6, wz_marg=0.08, wz_nas=0.5, wz_skraj=1.0, wz_nisko=0, wz_nisko_x=0.8, wz_nisko_z0=0.1, wz_nisko_z1=0.3, wz_nisko_luk=0.6,   # wz_obrys „z;z;…” (ułamki H): końce pędów na obrysie wzoru; wz_nas: start pędu bardziej pionowo (0 = pionowo); wz_skraj: |u| najdalszych pędów
    kw_gest=40.0, kw_od=0.3, kw_r=0.028, kw_odst=0.6, kw_los=0.6, kw_platek=0.36,
    # światło
    sw=1.1, nieb=0.35, eks=0.0, dol_0=0.015, dol_marg=0.05,
)
GATUNKI = {
    'czarna': dict(klucz='r_borowka'),   # borówka czarna: domyślne wyżej (pędy zielone, kanciaste; liście owalne, ząbkowane, matowe; jagody pojedynczo)
    'czerwona': dict(   # brusznica: pędy obłe, czerwonobrązowe; liście skórzaste, błyszczące, tępe, z podwiniętym brzegiem; jagody w gronkach na końcach pędów
        klucz='r_brusznica', pien_boki=6, pien_nas='4a2410', pien_kol='7a3a14', pien_t=0.6,
        l_szer=0.64, l_p=0.6, l_q=0.6, l_zeby=0, l_zab_gl=0.0, l_zwin=0.35, l_lodka=0.12, szorst=0.35, polysk=0.45,
        kol_nas='265006', kol_sr='6c9c0a', kol_kon='bee05a',
        n_jag=44, j_r=0.033, j_gron=2, j_gron_max=5, j_konce=1, j_odst=1.2, j_kol='c0141c', j_nalot=0.0, j_kielich=0.5, j_szorst=0.18, j_polysk=0.8, j_splasz=0.95),
    'roza': dict(   # dzika róża (20.11, karta `studio/krytyk/seed-pilot/roza-KARTA.md`): otwarty krzew na brązowych pędach z jednej nasady, 9 kwiatów + pąki
        klucz='r_roza', H=36.0, px=3.0, kor_zc=0.52, kor_hz=0.46, kor_rw=0.72, kor_dol=0.08, kor_wyk=2.4, kor_gl=0.6, kor_pow=0.45, kor_wyst=0.25,
        n_gal=70, n_pni=6, rozstaw=0.03, pien_wzn=0.55, rozwidl=0.45, pien_r=0.014, gal_r=0.003, pien_boki=6, pien_nas='553610', pien_kol='6a4418', pien_t=0.7,
        l_dl=0.06, l_dl_los=0.2, l_szer=0.62, l_p=0.8, l_q=0.7, l_zeby=7, l_zab_gl=0.08, l_od=0.25, l_gest=70.0, l_pien=0.35, l_opad=0.08,
        kol_nas='1e3804', kol_sr='4e780e', kol_kon='86a828', kol_brzeg=0.4, szorst=0.45, polysk=0.4, n_jag=0, kw=1,
        kw_pkt='0.04:0.44:0.160;-0.08:0.64:0.156;-0.31:0.36:0.144;0.41:0.33:0.142;0.29:0.87:0.122;-0.45:0.88:0.122;0.57:0.78:0.113;-0.63:0.48:0.113;0.66:0.38:0.108',
        kw_paki='0.12:0.73:0.062;-0.01:0.97:0.046;-0.74:0.36:0.035;0.48:0.95:0.04;-0.2:0.98:0.04;0.74:0.6:0.035'),
    'forsycja': dict(   # forsycja (21.11, karta `studio/krytyk/seed-pilot/forsycja-KARTA.md`, etap A): żółty wazon łukowatych brązowych pędów z jednej nasady, gęsto obsypanych kwiatami; końce pędów na górnym obrysie maski wzoru (wz_obrys), niskie przewieszone łuki po bokach (wz_nisko)
        klucz='r_forsycja', H=36.0, px=4.15, wazon=1, n_pni=18, rozstaw=0.05, pien_r=0.009, gal_r=0.003, pien_boki=6, pien_nas='5e4010', pien_kol='8f6715', pien_t=0.6,
        wz_luk=30.0, wz_gal=9.0, wz_gal_dl=0.26, wz_szer=0.5, wz_marg=0.1, wz_nisko=6, wz_nisko_z0=0.08, wz_nisko_z1=0.25,
        wz_obrys='0.42;0.7;0.89;0.91;0.89;0.97;0.9;0.92;1.0;0.9;0.88;0.94;0.89;1.0;0.95;0.85;0.88;0.92;0.95;0.94;0.64',
        l_dl=0.05, l_dl_los=0.2, l_szer=0.5, l_p=0.8, l_q=0.7, l_zeby=0, l_zab_gl=0.0, l_od=0.6, l_gest=20.0, l_pien=0.0, l_opad=0.05,
        kol_nas='3a6a0a', kol_sr='6a9a18', kol_kon='9ac040', n_jag=0, kw=2, kw_gest=40.0, kw_r=0.028, kw_kol='f0d81a', kw_jasny='fceb1c', kw_ciemny='d8a810', kw_polysk=0.1,
        szorst=0.5, polysk=0.3, ao=0.25, nieb=0.5, nasyc=1.05),
}


def w(k):
    v = WAR.get(k, GATUNKI.get(str(WAR.get('gatunek', DOMYSLNE['gatunek'])), {}).get(k, DOMYSLNE.get(k)))
    return float(v)


def s(k): return str(WAR.get(k, GATUNKI.get(str(WAR.get('gatunek', DOMYSLNE['gatunek'])), {}).get(k, DOMYSLNE.get(k))))


def nrm(v):
    v = np.asarray(v, float); n = np.linalg.norm(v, axis=-1, keepdims=True); return v / np.maximum(n, 1e-9)


def lin(h, j=0.0): return np.array(ST.srgb('#' + h.lstrip('#'), j)[:3])


# ---------- szablon liścia (oś X: 0 nasada → 1 koniec; Y w poprzek; Z normalna blaszki) ----------
def lisc_szablon():
    K = 13; T = np.linspace(0, 1, K); p, q = w('l_p'), w('l_q')
    prof = T ** p * (1 - T) ** q; prof /= max(prof.max(), 1e-9); w0 = prof * w('l_szer') / 2
    nz = int(round(w('l_zeby')))
    if nz > 0:   # drobne ząbki na brzegu (borówka czarna): piła od 0,15 do 0,9 długości
        ph = np.clip((T - 0.15) / 0.75, 0, 1) * nz; saw = 1 - (ph - np.floor(ph)); saw = np.where((T > 0.15) & (T < 0.9), saw, 0.0)
        kraw = w0 * (1 - w('l_zab_gl') * saw)
    else: kraw = w0
    KOL = [0.0, 0.35, 0.75, 1.0]; C = len(KOL); V, B, U = [], [], []
    lod, zw, op = w('l_lodka'), w('l_zwin'), w('l_opad')
    for sg in (1, -1):
        for i in range(K):
            for c, f in enumerate(KOL):
                yy = sg * (f * w0[i] if c < C - 1 else kraw[i]); hw = max(w0[i], 1e-6)
                z = lod * abs(yy) * 1.6 - op * T[i] ** 2   # łódka: brzegi w górę; koniec liścia w dół
                if zw > 0 and f > 0.6: z -= zw * hw * ((f - 0.6) / 0.4) ** 2 * 1.4   # podwinięty brzeg (brusznica): pas przy brzegu zagięty w dół
                V.append([T[i], yy, z]); B.append(f); U.append(T[i])
    V = np.array(V); F = []
    for h, sg in enumerate((1, -1)):
        b0 = h * K * C
        for i in range(K - 1):
            for c in range(C - 1):
                qd = [b0 + i * C + c, b0 + (i + 1) * C + c, b0 + (i + 1) * C + c + 1, b0 + i * C + c + 1]
                F.append(qd if sg > 0 else qd[::-1])
    return V, np.array(F), np.array(B), np.array(U)


def kula_szablon(nu=12, nv=8):
    """Kula promienia 1 wzdłuż osi Z (biegun −Z = koronka kielicha na dole jagody, +Z = nasada szypułki). Zwraca V, F, wysokość (−1…1)."""
    V = [[0, 0, -1.0]]
    for j in range(1, nv):
        th = math.pi * j / nv; z = -math.cos(th); r = math.sin(th)
        for i in range(nu): a = i / nu * math.tau; V.append([r * math.cos(a), r * math.sin(a), z])
    V.append([0, 0, 1.0]); V = np.array(V); F = []; top = len(V) - 1
    for i in range(nu): F.append([0, 1 + (i + 1) % nu, 1 + i, 1 + i])
    for j in range(nv - 2):
        for i in range(nu):
            a0 = 1 + j * nu + i; a1 = 1 + j * nu + (i + 1) % nu; F.append([a0, a1, a1 + nu, a0 + nu])
    for i in range(nu): b = 1 + (nv - 2) * nu; F.append([b + i, b + (i + 1) % nu, top, top])
    F = [f if f[2] != f[3] else f[:3] for f in F]
    return V, F, V[:, 2]


# ---------- korona i pędy ----------
def promien_korony(z, H):
    """Półszerokość korony w rzucie na wysokości z (superelipsa)."""
    zc, hz, rw, e = w('kor_zc') * H, w('kor_hz') * H, w('kor_rw') * H, w('kor_wyk')
    u = np.clip(np.abs(z - zc) / hz, 0, 1); return rw * (1 - u ** e) ** (1 / e)


def konce_galazek(rng, H, n):
    zc, hz = w('kor_zc') * H, w('kor_hz') * H; z0 = max(w('kor_dol') * H, zc - hz); out = []
    tries = 0
    while len(out) < n and tries < n * 200:
        tries += 1
        z = rng.uniform(z0, zc + hz * 0.98); R = promien_korony(z, H)
        if R < 0.05 * H: continue
        fi = rng.uniform(0, math.tau); r = R * (1 - (1 - w('kor_pow')) * rng.random() ** 2) * (1 + w('kor_wyst') * rng.random() ** 3)   # gęściej przy powierzchni korony; kor_wyst: część gałązek wystaje poza obrys (poszarpany brzeg jak na wzorze, S3/S8)
        x = r * math.cos(fi) + w('kor_asym') * H * (z / H); y = r * math.sin(fi) * w('kor_gl')
        out.append(np.array([x, y, z]))
    return out


class Pedy:
    def __init__(s): s.odc = []   # (punkty, promienie, poziom, końcowy?)

    def linia(s, P, r, gl, kon): s.odc.append((np.asarray(P, float), np.asarray(r, float), gl, kon))


def bez3(p0, t0, p1, t1, n, krzyw=0.35):
    L = np.linalg.norm(p1 - p0); a = p0 + t0 * L * krzyw; b = p1 - t1 * L * krzyw; u = np.linspace(0, 1, n)[:, None]
    return (1 - u) ** 3 * p0 + 3 * (1 - u) ** 2 * u * a + 3 * (1 - u) * u * u * b + u ** 3 * p1


def grub(n, H): return (w('gal_r') + (w('pien_r') - w('gal_r')) * min(1.0, (n / max(1.0, w('n_gal') / w('n_pni'))) ** 0.6)) * H


def galezie(PD, S, dS, cele, rng, H, gl=0):
    if len(cele) == 1 or gl >= 6:
        for c in cele:
            d = nrm(c - S); dk = nrm(d + np.array([0, 0, 0.25]))
            P = bez3(S, dS, c, dk, 8, 0.35); P[1:-1] += rng.normal(0, w('pien_drg') * H * 0.5, (6, 3))
            r0 = grub(1, H); PD.linia(P, np.linspace(r0 * 1.1, r0 * 0.7, len(P)), gl, True)
        return
    k = int(w('n_pni')) if gl == 0 else (2 if len(cele) < 5 else 3)
    k = max(1, min(k, len(cele)))
    X = np.array([nrm(c - S) for c in cele])
    if gl == 0: X = X * np.array([1.0, 0.6, 0.5])   # pnie w wachlarz: grupy głównie według kierunku w poziomie
    C = X[rng.choice(len(X), k, replace=False)]
    for _ in range(15):
        lab_ = ((X[:, None] - C[None]) ** 2).sum(-1).argmin(1)
        C = np.array([X[lab_ == j].mean(0) if (lab_ == j).any() else C[j] for j in range(k)])
    for j in range(k):
        g = [c for c, l in zip(cele, lab_) if l == j]
        if not g: continue
        if len(g) == 1: galezie(PD, S, dS, g, rng, H, gl + 1); continue
        B = np.mean(g, 0); fr = w('rozwidl') if gl == 0 else rng.uniform(0.3, 0.5)
        if gl == 0:   # pnie wychodzą z nasady w kolejności kierunku (bez krzyżowania): przesunięcie nasady zgodne ze stroną grupy
            kx = float(np.clip(B[0] / max(1e-6, w('kor_rw') * H), -1, 1)); ky = float(np.clip(B[1] / max(1e-6, w('kor_rw') * w('kor_gl') * H), -1, 1))
            S2 = S + np.array([kx + rng.normal() * 0.15, ky * 0.6 + rng.normal() * 0.15, 0]) * w('rozstaw') * H
        else: S2 = S
        F = S2 + (B - S2) * fr; F[2] = max(F[2], (0.22 if gl == 0 else 0.0) * H)
        dF = nrm(nrm(B - S2) * 0.75 + np.array([0, 0, w('pien_wzn')]))
        d0 = nrm(np.array([(F - S2)[0] * 0.5, (F - S2)[1] * 0.5, (F - S2)[2]])) if gl == 0 else dS
        P = bez3(S2, d0, F, dF, 9, 0.35); P[1:-1] += rng.normal(0, w('pien_drg') * H, (7, 3)) * np.array([1, 1, 0.3])
        r = grub(len(g), H); PD.linia(P, np.linspace(r * (1.05 if gl == 0 else 1.0), r * 0.9, len(P)), gl, False)
        galezie(PD, F, dF, g, rng, H, gl + 1)


def pedy_wazon(PD, rng, H):
    """Forsycja: n_pni łukowatych pędów z jednej nasady (wazon): środkowe prawie pionowe, boczne odchylone do wz_kat1 i przewieszone na końcu (wz_luk),
    z bocznymi gałązkami w górnej części (od wz_od) skierowanymi w górę i na zewnątrz. Pęd: poziom 0, gałązka: poziom 1 (końcowa)."""
    def ped(S, d0, E, dE, Ls, krz=0.4):
        P = bez3(S, d0, E, dE, 16, krz); P[1:-1] += rng.normal(0, w('pien_drg') * H, (14, 3)) * np.array([1, 1, 0.3])
        r0 = w('pien_r') * H; PD.linia(P, np.linspace(r0, w('gal_r') * H, len(P)), 0, False)
        sl = dlugosc(P); m = int(round(w('wz_gal') * Ls / H))
        for j in range(m):
            t = w('wz_od') + (1 - w('wz_od')) * (j + rng.uniform(0.2, 0.8)) / max(1, m); p, d, _, _ = punkt(P, sl, t)
            bok = nrm(np.cross(d, nrm(np.array([0, 1.0, 0]) + rng.normal(0, 0.3, 3)))) * (1 if j % 2 else -1)
            a = math.radians(w('wz_gal_kat') + rng.normal() * 8); dg = nrm(d * math.cos(a) + bok * math.sin(a) + GORA * 0.25)
            lg = H * w('wz_gal_dl') * rng.uniform(0.6, 1.2) * (1 - 0.4 * t); Q = bez3(p, d, p + dg * lg, nrm(dg + d * 0.3), 6, 0.3)
            PD.linia(Q, np.linspace(w('gal_r') * H * 1.1, w('gal_r') * H * 0.7, len(Q)), 1, True)
    n = int(w('n_pni')); OB = [float(v) for v in s('wz_obrys').split(';') if v.strip()]
    for i in range(n):
        u = float(np.clip((i + 0.5) / n * 2 - 1 + rng.normal() * 0.06, -1, 1)) * (w('wz_skraj') if OB else 1.0); g = rng.uniform(-1, 1) * w('wz_glab')
        h = nrm(np.array([u if abs(u) > 0.02 else 0.02, g, 0.0])); au = abs(u) ** w('wz_pot')
        th = math.radians(w('wz_kat0') + (w('wz_kat1') - w('wz_kat0')) * au + rng.normal() * 3); lk = math.radians(w('wz_luk')) * (0.3 + 0.7 * au)
        Ls = H * w('wz_dl') * (1 - w('wz_dl_bok') * au) * rng.uniform(0.92, 1.05)
        S = h * w('rozstaw') * H * abs(u); d0 = nrm(h * math.sin(th * 0.5) + GORA * math.cos(th * 0.5))
        E = S + Ls * (h * math.sin(th) + GORA * math.cos(th))
        if OB:   # koniec pędu na obrysie wzoru (górny brzeg maski wzoru w 21 kolumnach, x od −1 do 1 półszerokości wz_szer·H), wz_marg niżej: gałązki i kwiaty dopełniają brzeg
            xe = u * w('wz_szer') * H; ze = float(np.interp(u, np.linspace(-1, 1, len(OB)), OB)) * H * (1 - w('wz_marg')) * rng.uniform(0.94, 1.03)
            E = S + h * abs(xe - S[0]) / max(abs(h[0]), 0.05) + GORA * ze; E[2] = ze
            th = math.atan2(math.hypot(*(E - S)[:2]), (E - S)[2]); lk = math.radians(w('wz_luk')) * (0.3 + 0.7 * au)
            d0 = nrm(h * math.sin(th * w('wz_nas')) + GORA * math.cos(th * w('wz_nas'))); Ls = float(np.linalg.norm(E - S))
        dE = nrm(h * math.sin(th + lk) + GORA * math.cos(th + lk))
        ped(S, d0, E, dE, Ls)
    for k in range(int(w('wz_nisko'))):   # niskie łuki po bokach (wzór: przewieszone pędy z kwiatami nisko, pasy 1–3 szerokości 0,6–0,87)
        u = (1 if k % 2 else -1) * rng.uniform(0.55, 1.0); h = nrm(np.array([u, rng.uniform(-1, 1) * w('wz_glab'), 0.0]))
        xe = abs(u) * w('wz_szer') * H * w('wz_nisko_x'); ze = rng.uniform(w('wz_nisko_z0'), w('wz_nisko_z1')) * H; S = h * w('rozstaw') * H
        E = S + h * xe / max(abs(h[0]), 0.05); E[2] = ze; d0 = nrm(h * 0.5 + GORA); dE = nrm(h - GORA * 0.6)
        ped(S, d0, E, dE, float(np.linalg.norm(E - S)), w('wz_nisko_luk'))


def kwiaty4(rng, PD, H):
    """Kwiaty forsycji: 4 wąskie łatki z ciemniejszej nasady (kw_ciemny) przez żółć (kw_kol) do jasnych końców (kw_jasny), gęsto wzdłuż pędów
    (od kw_od) i gałązek, odsunięte od pędu (kw_odst), blaszką do widza z rozrzutem (kw_los)."""
    V, F, C = [], [], []; K, Kc, Kj = lin(s('kw_kol')), lin(s('kw_ciemny')), lin(s('kw_jasny')); NR, NA = 3, 2
    for P, R_, gl, kon in PD.odc:
        sl = dlugosc(P); L = sl[-1]; t0 = w('kw_od') if gl == 0 else 0.0; n = int(round(w('kw_gest') * (L / H) * (1 - t0)))
        for j in range(n):
            t = t0 + (1 - t0) * (j + rng.uniform(0, 1)) / max(1, n); p, d, _, _ = punkt(P, sl, t)
            R = w('kw_r') * H * rng.uniform(0.8, 1.2); off = nrm(np.cross(d, rng.normal(size=3))); O = p + off * R * w('kw_odst')
            Fn = nrm(KU_WIDZOWI + GORA * 0.25 + rng.normal(size=3) * w('kw_los')); a0 = nrm(np.cross(Fn, rng.normal(size=3))); b0 = np.cross(Fn, a0)
            c0 = rng.uniform(0.9, 1.08)
            for i in range(4):
                fi = math.tau * i / 4 + rng.normal() * 0.12; pd = a0 * math.cos(fi) + b0 * math.sin(fi); pq = np.cross(Fn, pd); b = len(V)
                for r in range(NR + 1):
                    uu = r / NR; szer = w('kw_platek') * math.sin(math.pi * min(1.0, 0.15 + 0.85 * uu)) ** 0.7
                    for k in range(NA + 1):
                        v = k / NA * 2 - 1
                        V.append(O + pd * R * uu + pq * R * v * szer + Fn * R * (0.35 * (1 - uu) - 0.15 * uu * uu))   # dzwonek: nasada wysunięta, końce odgięte
                        c = Kc + (K - Kc) * min(1.0, uu * 2.5) if uu < 0.4 else K + (Kj - K) * (uu - 0.4) / 0.6
                        C.append(np.clip(c * c0, 0, 1))
                for r in range(NR):
                    for k in range(NA): F.append([b + r * (NA + 1) + k, b + r * (NA + 1) + k + 1, b + (r + 1) * (NA + 1) + k + 1, b + (r + 1) * (NA + 1) + k])
    if not V: return np.zeros((0, 3))
    V = np.array(V); podnies(V, H)
    siatka('kwiaty', V, F, mat_pros('kwiat', w('kw_szorst'), w('kw_polysk')), kol=np.clip(np.array(C), 0, 1), gladkie=True)
    print(f'KWIATY4: {len(V) // ((NR + 1) * (NA + 1) * 4)}')
    return V


def dlugosc(P): return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])


def punkt(P, sl, t):
    x = t * sl[-1]; i = int(np.clip(np.searchsorted(sl, x, 'right') - 1, 0, len(P) - 2)); f = (x - sl[i]) / max(1e-9, sl[i + 1] - sl[i])
    return P[i] * (1 - f) + P[i + 1] * f, nrm(P[i + 1] - P[i]), i, f


# ---------- budowa ----------
def krzewinka():
    rng = np.random.default_rng(int(w('ziarno'))); wiek = w('wiek'); H = w('H') * (0.35 + 0.65 * wiek)
    PD = Pedy(); KW = []
    if w('wazon') > 0: pedy_wazon(PD, rng, H)   # forsycja: wazon z długich pędów
    else:
        cele = konce_galazek(rng, H, max(4, int(round(w('n_gal') * (0.3 + 0.7 * wiek)))))
        KW = punkty_kwiatow(H) if w('kw') == 1 and wiek >= 0.9 else []
        if KW and w('kw_cel') > 0: cele = cele + [k[0] - nrm(k[1]) * k[2] * 0.6 for k in KW]   # pęd dochodzi do każdego kwiatu i pąka (kwiat na końcu gałązki)
        galezie(PD, np.zeros(3), np.array([0, 0, 1.0]), cele, rng, H)
    Vt, Ft, Bt, Ut = lisc_szablon(); nvt = len(Vt)
    KN, KS, KK = lin(s('kol_nas')), lin(s('kol_sr')), lin(s('kol_kon'))
    LO, LA, LY, LN, LS, LK, OS, LP, LSO = [], [], [], [], [], [], [], [], []   # liście: nasada, oś, poprzek, normalna, długość, kolor; osie pędów (do jagód)
    zc, hz = w('kor_zc') * H, w('kor_hz') * H; rw = w('kor_rw') * H; fi = rng.uniform(0, math.tau)
    for P, R, gl, kon in PD.odc:
        sl = dlugosc(P); L = sl[-1]
        if L < 1e-6: continue
        if kon: t0, gest = w('l_od'), w('l_gest')
        elif gl >= 1: t0, gest = 0.1, w('l_gest') * w('l_pien')
        else: t0, gest = 0.55, w('l_gest') * w('l_pien') * 0.5   # pnie: nagie u dołu (wzór), pojedyncze liście wyżej
        n = int(round(gest * (L / H) * (1 - t0) * (0.4 + 0.6 * wiek)))
        for j in range(n):
            t = t0 + (1 - t0) * (j + rng.uniform(0.1, 0.9)) / max(1, n); p, d, i, f = punkt(P, sl, t)
            if p[1] * math.sin(math.radians(w('el'))) + p[2] * math.cos(math.radians(w('el'))) < w('l_zmin') * H: continue   # róża (karta, SN): u nasady same gołe pędy, liście od l_zmin H w rzucie kamery
            fi += math.radians(137.5 + rng.normal() * 8)
            e = nrm(np.cross(d, GORA if abs(d[2]) < 0.95 else np.array([1.0, 0, 0]))); f2 = np.cross(d, e)
            rad = e * math.cos(fi) + f2 * math.sin(fi)
            ka = math.radians(w('l_kat') + rng.normal() * w('l_kat_los'))
            ax = nrm(d * math.cos(ka) + rad * math.sin(ka))
            # blaszka zwrócona ku górze i do widza (wzór pokazuje wierzch liści), trochę losowo
            n0 = nrm(GORA * w('l_gora') + KU_WIDZOWI * w('l_widz') + rad * 0.35 + rng.normal(size=3) * w('l_los'))
            nn = nrm(n0 - ax * (ax @ n0)); yd = np.cross(nn, ax)
            sk = rng.normal() * w('l_skret'); yd, nn = nrm(yd * math.cos(sk) + nn * math.sin(sk)), nrm(nn * math.cos(sk) - yd * math.sin(sk))
            mlody = (1 - w('l_mlode') * 0.4 * max(0.0, t - 0.75) / 0.25) if kon else 1.0   # młode liście na końcu pędu mniejsze
            dl = w('l_dl') * H * mlody * (1 + rng.normal() * w('l_dl_los')) * (0.6 + 0.4 * wiek)
            so = 0.0
            if w('obr') > 0:   # liść na obrysie korony w rzucie (superelipsa x–z): blaszką do kamery, większy, jaśniejszy (niżej); bez losowania, więc reszta kępy bez zmian
                eo = w('kor_wyk'); uo = ((abs(p[0]) / max(rw, 1e-6)) ** eo + (abs(p[2] - zc) / max(hz, 1e-6)) ** eo) ** (1 / eo)
                so = w('obr') * float(np.clip((uo - w('obr_rr')) / max(w('obr_szer'), 1e-6), 0, 1))
                if so > 0:
                    a_ = so * w('obr_widz'); ax = nrm(ax - np.array([0.0, ax[1], 0.0]) * a_)   # oś liścia w płaszczyźnie obrazu
                    nn = nrm(nn * (1 - a_) + nrm(KU_WIDZOWI + GORA * w('obr_gora')) * a_); nn = nrm(nn - ax * (ax @ nn)); yd = np.cross(nn, ax)
                    dl = dl * (1 + (w('obr_dl') - 1) * so)
            r_p = R[i] * (1 - f) + R[min(i + 1, len(R) - 1)] * f
            LO.append(p + rad * r_p * 0.8); LA.append(ax); LY.append(yd); LN.append(nn); LS.append(max(0.3 * w('l_dl') * H, dl))
            LP.append(so * w('obr_plask')); LSO.append(so)
            # barwa: wysoko i na zewnątrz korony jaśniej (światło), w środku i u dołu ciemniej; z tyłu ciemniej
            zz = (p[2] - (zc - hz)) / max(1e-6, 2 * hz); rr = math.hypot(p[0] / max(rw, 1e-6), p[1] / max(rw * w('kor_gl'), 1e-6))
            q = float(np.clip((1 - w('kol_brzeg')) * zz + w('kol_brzeg') * min(1.0, rr), 0, 1)) ** w('kol_pot')   # kol_brzeg: waga jasnego brzegu korony (E1)
            c = KN + (KS - KN) * min(1.0, q * 2) if q < 0.5 else KS + (KK - KS) * (q - 0.5) * 2
            tyl = float(np.clip(0.5 + 0.5 * p[1] / max(1e-6, rw * w('kor_gl')), 0, 1))
            c = c * (1 - w('glab_tyl') * tyl) * rng.uniform(1 - w('los_kol'), 1 + w('los_kol'))
            if rng.random() < w('l_zolte'): c = c * np.array([1.25, 1.1, 0.6])
            if so > 0: c = c + np.maximum(0.0, (KS + (KK - KS) * w('obr_q')) - c) * so * w('obr_jas')   # obrys: ciemniejsze kanały w górę ku barwie KS→KK (obr_q), jaśniejszych nie rusza
            LK.append(c); OS.append((p, d, rad, kon, t, gl))
    LO, LA, LY, LN, LS, LK = map(np.array, (LO, LA, LY, LN, LS, LK)); nl = len(LO)
    loc = Vt[None] * LS[:, None, None]
    if w('obr') > 0: loc[..., 2] *= (1 - np.array(LP))[:, None]   # obrys: płaska blaszka (bez łódki i podwiniętego brzegu), równo oświetlona
    V = LO[:, None, :] + loc[..., 0:1] * LA[:, None, :] + loc[..., 1:2] * LY[:, None, :] + loc[..., 2:3] * LN[:, None, :]
    podnies(V, H)
    mn = (1 + w('l_nerw') * (Bt == 0)) * (1 + w('l_konc') * Ut ** 2) * (1 - 0.12 * (1 - Ut) ** 4)
    C = np.clip((LK[:, None, :] * mn[None, :, None]).reshape(-1, 3), 0, 1)
    F = (Ft[None] + (np.arange(nl) * nvt)[:, None, None]).reshape(-1, 4)
    ol = siatka('liscie', V.reshape(-1, 3), F, mat_lisc(), kol=C)
    if w('obr') > 0 and w('obr_ao') > 0:   # obrys: mniej okluzji na liściach brzegu (atrybut „obr”, 0–1 na liść): podnosi cienie, jasnych miejsc nie rozjaśnia
        at = ol.data.attributes.new('obr', 'FLOAT', 'POINT'); at.data.foreach_set('value', np.repeat(np.array(LSO, np.float32), nvt))
    # pędy: graniaste rury (pien_boki ścian), barwa od nasady ku młodym pędom
    VV, FF, CC = [], [], []; kn, ko = lin(s('pien_nas')), lin(s('pien_kol')); nb = max(3, int(w('pien_boki')))
    for P, R, gl, kon in PD.odc:
        Tg = nrm(np.gradient(P, axis=0)); base = len(VV); n = len(P)
        for k in range(n):
            a = nrm(np.cross(Tg[k], np.array([0.3, 0.2, 1.0]))); b = np.cross(Tg[k], a)
            u = float(np.clip(P[k][2] / (w('pien_t') * H), 0, 1)); c = (kn + (ko - kn) * u) * (1 - 0.25 * w('glab_tyl') * float(np.clip(0.5 + 0.5 * P[k][1] / max(1e-6, rw), 0, 1)))
            for qd in range(nb):
                ang = qd * math.tau / nb + math.pi / nb; VV.append(P[k] + (a * math.cos(ang) + b * math.sin(ang)) * R[k]); CC.append(c)
        for k in range(n - 1):
            for qd in range(nb): FF.append([base + k * nb + qd, base + k * nb + (qd + 1) % nb, base + (k + 1) * nb + (qd + 1) % nb, base + (k + 1) * nb + qd])
    VV = np.array(VV); el = math.radians(w('el')); VV[:, 2] += np.maximum(0.0, -(VV[:, 1] * math.sin(el) + VV[:, 2] * math.cos(el))) / math.cos(el)   # P3: nasady pędów nie schodzą pod kotwicę w rzucie kamery
    siatka('pedy', VV, np.array(FF), mat_pros('ped', 0.6, 0.3), kol=np.array(CC), gladkie=nb > 4)
    pts = [V.reshape(-1, 3), VV]
    if wiek >= 0.9 and w('n_jag') > 0: pts.append(jagody(rng, OS, H))
    if KW: pts.append(kwiaty(rng, KW, H))
    if w('kw') >= 2 and wiek >= 0.9: pts.append(kwiaty4(rng, PD, H))
    print(f'KRZEWINKA {s("gatunek")}: pędów {len(PD.odc)}, liści {nl}, wierzchołków {sum(len(p) for p in pts)}')
    return np.concatenate(pts)


def podnies(V, H):
    """P3 (kotwica): nic poniżej nasady w rzucie kamery; liście i jagody co najmniej dol_0 H nad ziemią, po bokach linia w górę (jak pierzasty.py)."""
    el = math.radians(w('el')); vv = V[..., 1] * math.sin(el) + V[..., 2] * math.cos(el); dm = w('dol_0') * H + w('dol_marg') * np.abs(V[..., 0])
    V[..., 2] += np.maximum(0.0, dm - vv) / math.cos(el)


def jagody(rng, OS, H):
    Vk, Fk, Zk = kula_szablon(); nvk = len(Vk); n = int(w('n_jag')); gron0, gron1 = int(w('j_gron')), max(int(w('j_gron')), int(w('j_gron_max')))
    zc, hz, rw = w('kor_zc') * H, w('kor_hz') * H, w('kor_rw') * H
    if w('j_konce') > 0:   # brusznica: gronka na końcach pędów (ostatni liść gałązki wyznacza koniec)
        kand = [o for o in OS if o[3] and o[4] > 0.8]
    else: kand = [o for o in OS if o[5] >= 1]
    kand = [o for o in kand if w('j_z0') * H <= o[0][2] <= w('j_z1') * H] or kand
    if not kand: return np.zeros((0, 3))
    def zewn(q): return np.array([q[0] / max(1e-6, rw), q[1] / max(1e-6, rw * w('kor_gl')), (q[2] - zc) / max(1e-6, hz)])
    # waga: przód kępy (j_przod) i blisko powierzchni korony (j_pow: jagody widoczne między liśćmi jak na wzorze, nie w głębi)
    wg = np.array([math.exp(-w('j_przod') * 3 * o[0][1] / max(1e-6, rw)) * min(1.0, np.linalg.norm(zewn(o[0]))) ** (4 * w('j_pow')) for o in kand]); wg /= wg.sum()
    MV, MF, MC = [], [], []; j_r = w('j_r') * H; zrob = 0; uzyte = set(); srodki = []   # j_odst: najmniejszy odstęp gronek/jagód (× promień): pojedyncze jagody rozsiane po kępie jak na wzorze, nie zbite w grudki
    kb, kn = lin(s('j_kol')), lin(s('j_nalot_kol'))
    while zrob < n and len(uzyte) < len(kand):
        i = int(rng.choice(len(kand), p=wg))
        if i in uzyte: continue
        uzyte.add(i); p, d, rad, kon, t, gl = kand[i]
        if srodki and min(np.linalg.norm(p - c0) for c0 in srodki) < w('j_odst') * j_r: continue
        srodki.append(p)
        g = int(rng.integers(gron0, gron1 + 1)); g = min(g, n - zrob)
        for q in range(g):
            r = j_r * (1 + rng.normal() * w('j_r_los'))
            # szypułka: w dół i trochę na zewnątrz (jagoda wisi pod pędem); w gronku kolejne niżej i obok
            wyj = nrm(nrm(zewn(p) * np.array([1, 1, 0.5])) + rad * 0.4 + np.array([0, -0.5, 0])); off = q - (g - 1) / 2   # na zewnątrz korony i do widza
            c = p + wyj * r * (0.4 + 1.6 * w('j_pow')) + np.array([0, 0, -1.0]) * r * (w('j_szyp') + 0.55 * abs(off)) + nrm(np.cross(d, GORA) + 1e-6) * off * r * 1.5
            c = c + rng.normal(0, 0.15 * r, 3)
            oz = nrm(np.array([0, 0, 1.0]) + rng.normal(0, 0.35, 3) - wyj * 0.4)   # oś jagody (+Z do szypułki), koronka w dół i trochę do widza
            ox = nrm(np.cross(oz, np.array([1.0, 0, 0]) if abs(oz[0]) < 0.9 else np.array([0, 1.0, 0]))); oy = np.cross(oz, ox)
            Vq = Vk * np.array([1, 1, w('j_splasz')]); Vq = c + r * (Vq[:, 0:1] * ox + Vq[:, 1:2] * oy + Vq[:, 2:3] * oz)
            # barwa: kolor jagody, nalot (siny, niebieskawoszary) w plamach, ciemna koronka kielicha na dole
            nal = w('j_nalot') * rng.uniform(0.4, 1.3); kol = kb * rng.uniform(0.85, 1.15)
            cz = np.clip((-Zk - 0.75) / 0.25, 0, 1) * w('j_kielich')   # koronka: biegun −Z
            plama = 0.5 + 0.5 * np.sin(Vk[:, 0] * rng.uniform(2, 4) + Vk[:, 1] * rng.uniform(2, 4) + rng.uniform(0, 6))
            cc = kol[None] * (1 - nal * plama[:, None]) + kn[None] * (nal * plama[:, None]); cc = cc * (1 - 0.75 * cz[:, None])
            MV.append(Vq); MF.extend([[x + zrob * nvk for x in f] for f in Fk]); MC.append(cc); zrob += 1
    if not MV: return np.zeros((0, 3))
    V = np.concatenate(MV); podnies(V, H)
    siatka('jagody', V, MF, mat_pros('jagoda', w('j_szorst'), w('j_polysk')), kol=np.clip(np.concatenate(MC), 0, 1))
    return V


def punkty_kwiatow(H):
    """Kwiaty i pąki z karty: (środek, normalna blaszki, promień, pąk?). Środek z przodu korony (głębia z elipsy korony w tym miejscu), normalna
    do widza z odchyleniem na zewnątrz korony (kwiaty po bokach widać jako owal)."""
    out = []; rw, gl = w('kor_rw') * H, w('kor_gl')
    for pak, txt in ((False, s('kw_pkt')), (True, s('kw_paki'))):
        for q in [t for t in txt.split(';') if t.strip()]:
            x, z, d = [float(v) for v in q.split(':')]; X, Z = x * H, (z + w('kw_dz')) * H; R = d * H / 2 * w('kw_skala') * (1 + w('kw_gora') * max(0.0, z - 0.6) / 0.3)   # kw_gora: kwiaty i pąki u góry większe (KW: wierzch korony różowy jak u projektantki)
            Rk = max(promien_korony(Z, H), abs(X) + 1e-3); gy = max(w('kw_min_przod'), math.sqrt(max(0.0, 1 - (X / Rk) ** 2))) * rw * gl * w('kw_przod')   # kw_min_przod: kwiaty u góry i na bokach też przed liśćmi
            c = np.array([X, -gy, Z]); bok = np.array([X / max(rw, 1e-6), 0, (Z - w('kor_zc') * H) / max(w('kor_hz') * H, 1e-6) * 0.5])
            n_ = nrm(KU_WIDZOWI * w('kw_widz') + bok * w('kw_bok') + GORA * 0.15); out.append((c, n_, R, pak))
    return out


def kwiaty(rng, KW, H):
    """Kwiat dzikiej róży: 5 szerokich płatków z wcięciem (kw_wyc) w lekkiej miseczce (kw_kubek); barwa: jaśniejsza nasada (kw_srodek),
    różowy środek płatka, ciemniejszy brzeg (kw_brzeg); w środku pierścień żółtych pręcików i zielonkawe znamię. Pąk: wydłużona kulka (ciemna róż)."""
    V, F, C = [], [], []; K, Kc, Kj, Kp, Kpak = lin(s('kw_kol')), lin(s('kw_ciemny')), lin(s('kw_jasny')), lin(s('kw_prec')), lin(s('kw_pak'))
    Vk, Fk, Zk = kula_szablon(10, 6)
    def dodaj(Vn, Fn_, Cn):
        b = len(V); V.extend(Vn); F.extend([[i + b for i in f] for f in Fn_]); C.extend(Cn)
    for O, Fn, R, pak in KW:
        a0 = nrm(np.cross(Fn, np.array([0.3, 0.2, 1.0]))); b0 = np.cross(Fn, a0)
        if pak:
            oz = nrm(Fn * 0.3 + GORA); ox = nrm(np.cross(oz, np.array([1.0, 0, 0]))); oy = np.cross(oz, ox); sz = w('kw_pak_sz')
            zz = Vk[:, 2]; zw = (1 - 0.6 * np.clip(zz, 0, 1) ** 2)   # pąk: wydłużony, zwężony ku czubkowi
            Vq = O + R * (Vk[:, 0:1] * sz * zw[:, None] * ox + Vk[:, 1:2] * sz * zw[:, None] * oy + Vk[:, 2:3] * 1.25 * oz)
            Kz = lin(s('kw_pak_ziel'))   # zielone działki kielicha u nasady pąka, róż na czubku
            cc = [Kz + (Kpak - Kz) * float(np.clip((zk + 0.3) / 0.8, 0, 1)) for zk in Zk]; dodaj(list(Vq), Fk, cc); continue
        f0 = rng.uniform(0, math.tau); NR, NA = 6, 9
        for i in range(5):
            fi = f0 + math.tau * i / 5 + rng.normal() * 0.08; pd = a0 * math.cos(fi) + b0 * math.sin(fi); pq = np.cross(Fn, pd)
            Rp = R * rng.uniform(0.92, 1.06); b = len(V)
            for r in range(NR + 1):
                u = r / NR
                for j in range(NA + 1):
                    v = (j / NA) * 2 - 1   # w poprzek płatka −1…1
                    szer = 0.62 * math.sin(math.pi * min(1.0, u * 0.9 + 0.1)) ** 0.6 * (0.35 + 0.65 * u ** 0.5)   # płatek szeroki, zaokrąglony
                    dl = u * (1 - w('kw_wyc') * math.exp(-(v * 3) ** 2) * u ** 4)   # wcięcie na końcu płatka
                    p = O + pd * Rp * dl + pq * Rp * v * szer + Fn * Rp * (w('kw_kubek') * u * u + 0.02 * (i % 2))
                    V.append(p)
                    c = Kj + (K - Kj) * min(1.0, u / max(1e-3, w('kw_srodek')))
                    c = c + (Kc - c) * w('kw_brzeg') * max(0.0, (u - 0.6) / 0.4 + abs(v) * w('kw_szew') - 0.3)   # ciemniejszy brzeg płatka i szew między płatkami
                    if w('kw_zyl') > 0: c = c * (1 - w('kw_zyl') * max(0.0, math.cos(v * math.pi * 3.5)) ** 8 * min(1.0, u * 2) * (1 - u ** 3))   # żyłki płatka (rysunek z bliska)
                    C.append(np.clip(c * rng.uniform(0.96, 1.04), 0, 1))
            for r in range(NR):
                for j in range(NA): F.append([b + r * (NA + 1) + j, b + r * (NA + 1) + j + 1, b + (r + 1) * (NA + 1) + j + 1, b + (r + 1) * (NA + 1) + j])
        m = int(w('kw_prec_n'))
        for i in range(m):   # pręciki: żółte kulki na pierścieniu, uniesione ku widzowi
            fi = math.tau * i / m + rng.normal() * 0.15; rp = R * w('kw_prec_r') * rng.uniform(0.6, 1.1); r_ = R * 0.07
            Vq = O + (a0 * math.cos(fi) + b0 * math.sin(fi)) * rp + Fn * R * 0.12 + r_ * Vk
            dodaj(list(Vq), Fk, [Kp * rng.uniform(0.85, 1.1)] * len(Vk))
        Vq = O + Fn * R * 0.08 + R * 0.13 * Vk * np.array([1, 1, 0.5]); dodaj(list(Vq), Fk, [Kp * 0.75] * len(Vk))
    V = np.array(V); podnies(V, H)
    siatka('kwiaty', V, F, mat_pros('kwiat', w('kw_szorst'), w('kw_polysk')), kol=np.clip(np.array(C), 0, 1), gladkie=True)
    return V


# ---------- materiały i siatki ----------
def _attr(nt, obr=False):
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'kol'
    hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = w('nasyc'); nt.links.new(at.outputs['Color'], hs.inputs['Color'])
    src = hs.outputs['Color']
    if w('ao') > 0:   # okluzja: ciemne wnętrze kępy (cienie między liśćmi), nie czarny obrys
        aon = nt.nodes.new('ShaderNodeAmbientOcclusion'); aon.inputs['Distance'].default_value = w('ao_dl') * w('H'); aon.samples = 8
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 1 - w('ao'); nt.links.new(aon.outputs['AO'], mr.inputs['Value'])
        if obr:   # liście obrysu: okluzja słabsza o obr_ao · obr (atrybut z krzewinka())
            ao_at = nt.nodes.new('ShaderNodeAttribute'); ao_at.attribute_name = 'obr'; ao_at.attribute_type = 'GEOMETRY'
            ml = nt.nodes.new('ShaderNodeMath'); ml.operation = 'MULTIPLY'; ml.inputs[1].default_value = w('obr_ao'); nt.links.new(ao_at.outputs['Fac'], ml.inputs[0])
            mf = nt.nodes.new('ShaderNodeMix'); mf.data_type = 'FLOAT'; nt.links.new(ml.outputs['Value'], mf.inputs['Factor']); nt.links.new(mr.outputs['Result'], mf.inputs[2]); mf.inputs[3].default_value = 1.0
            mr = mf
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
        nt.links.new(src, mx.inputs[6]); nt.links.new(mr.outputs['Result'], mx.inputs[7]); src = mx.outputs[2]
    return src


def mat_lisc():
    m = bpy.data.materials.new('kr_lisc')
    if not m.node_tree: m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; src = _attr(nt, obr=w('obr') > 0 and w('obr_ao') > 0)
    b.inputs['Roughness'].default_value = w('szorst'); b.inputs['Specular IOR Level'].default_value = w('polysk'); nt.links.new(src, b.inputs['Base Color'])
    tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); nt.links.new(src, tr.inputs['Color'])
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = w('przeswit')
    nt.links.new(b.outputs['BSDF'], mx.inputs[1]); nt.links.new(tr.outputs['BSDF'], mx.inputs[2]); nt.links.new(mx.outputs['Shader'], nt.nodes['Material Output'].inputs['Surface'])
    return m


def mat_pros(nazwa, szorst, polysk):
    m = bpy.data.materials.new('kr_' + nazwa)
    if not m.node_tree: m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; src = _attr(nt)
    nt.links.new(src, b.inputs['Base Color']); b.inputs['Roughness'].default_value = szorst; b.inputs['Specular IOR Level'].default_value = polysk
    return m


def siatka(nazwa, V, F, m, kol=None, gladkie=True):
    me = bpy.data.meshes.new(nazwa); me.from_pydata(np.asarray(V).tolist(), [], [list(f) for f in F]); me.update()
    if kol is not None:
        at = me.attributes.new('kol', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.hstack([np.clip(kol, 0, 1), np.ones((len(kol), 1))]).astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', np.full(len(me.polygons), bool(gladkie), bool))
    o = bpy.data.objects.new(nazwa, me); bpy.context.scene.collection.objects.link(o); o.data.materials.append(m); return o


def main1():
    t0 = time.time()
    ST.scena(A); sc = bpy.context.scene
    sc.cycles.max_bounces = 6; sc.cycles.transparent_max_bounces = 8   # wątki: -t z wiersza poleceń (lokalnie 2, Actions 0 = wszystkie rdzenie)
    sc.cycles.filter_width = w('filtr'); sc.cycles.use_denoising = w('odszum') > 0; sc.cycles.samples = int(w('probki'))
    pts = krzewinka()
    ST.swiatla(w('sw')); sc.world.node_tree.nodes['Background'].inputs[1].default_value = w('nieb'); sc.view_settings.exposure = w('eks')
    x0, x1 = pts[:, 0].min(), pts[:, 0].max(); z1 = pts[:, 2].max(); z0 = min(-0.3, pts[:, 2].min())
    u = math.radians(w('el')); px = w('px')
    ST._kamera(((x0 + x1) / 2, 0, (z0 + z1) / 2), (0, math.cos(u), -math.sin(u)), (x1 - x0) * 1.03, (z1 - z0) * 1.03, px, A, ogniskowa=w('ogn'))
    if A.tlo: ST.cien_pod(w('H') * 1.4, w('H') * 0.7)
    ST.render(A, s('klucz'), kotwica=(0, 0, 0), px=px)
    if w('obr_px') > 0: obrys_pikseli(os.path.join(A.out, s('klucz') + '.png'))
    if w('ostrz_z') > 0 and A.cel: ostrz_pikseli(os.path.join(A.out, s('klucz') + '.png'))
    print(f'CZAS {time.time() - t0:.1f} s')


def obrys_pikseli(sc):
    """Jasny brzeg korony jak u projektantki (E1) bez rozjaśniania jasnych liści (T1 p90): w pasie d px od brzegu sylwetki (alfa > 0,5) ciemniejsze piksele
    (luminancja sRGB) mnożone ku jasności percentyla obr_pp rośliny z siłą obr_pk, malejąco od brzegu do d; czerwone jagody bez zmian."""
    im0 = bpy.data.images.load(sc); W_, H_ = im0.size; P = np.array(im0.pixels[:], np.float32).reshape(H_, W_, 4); bpy.data.images.remove(im0)
    P = np.round(P * 255) / 255; m = P[..., 3] > 0.5; d = max(1, int(round(w('obr_px') * H_)))
    def er(x):
        y = x.copy(); y[1:] &= x[:-1]; y[:-1] &= x[1:]; y[:, 1:] &= x[:, :-1]; y[:, :-1] &= x[:, 1:]; return y
    dist = np.full(m.shape, float(d)); cur = m.copy()
    for i in range(d): nxt = er(cur); dist[cur & ~nxt] = i; cur = nxt
    rgb = P[..., :3]; lum = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32); czer = (rgb[..., 0] > rgb[..., 1] * 1.6) & (rgb[..., 0] > 0.25)
    cel = float(np.percentile(lum[m & ~czer], w('obr_pp'))); wg = np.clip(1 - dist / d, 0, 1) * m * ~czer
    f = np.clip(cel / np.maximum(lum, 1e-3), 1, 3); P[..., :3] = np.clip(rgb * (1 + (f - 1) * w('obr_pk') * wg)[..., None], 0, 1)
    im1 = bpy.data.images.new('obrys', W_, H_, alpha=True); im1.pixels.foreach_set(P.ravel()); im1.filepath_raw = sc; im1.file_format = 'PNG'; im1.save(); bpy.data.images.remove(im1)
    print(f'OBRYS pikseli: pas {d} px, cel L {cel:.3f}, zmienione {int((wg > 0).sum())} px')


def ostrz_pikseli(sc):
    """Maska wyostrzająca dużego renderu (róża 20.11, F1 przybliżenia: rysunek 0–1 px jak kreska projektantki): RGB + ostrz_z · (RGB − rozmycie 3×3), alfa bez zmian."""
    im0 = bpy.data.images.load(sc); W_, H_ = im0.size; P = np.array(im0.pixels[:], np.float32).reshape(H_, W_, 4); bpy.data.images.remove(im0)
    rgb = P[..., :3]; pad = np.pad(rgb, ((1, 1), (1, 1), (0, 0)), mode='edge'); bl = sum(pad[i:i + H_, j:j + W_] for i in range(3) for j in range(3)) / 9.0
    P[..., :3] = np.clip(rgb + w('ostrz_z') * (rgb - bl), 0, 1) * (P[..., 3:4] > 0)
    im1 = bpy.data.images.new('ostrz', W_, H_, alpha=True); im1.pixels.foreach_set(P.ravel()); im1.filepath_raw = sc; im1.file_format = 'PNG'; im1.save(); bpy.data.images.remove(im1)
    print(f'OSTRZ pikseli: siła {w("ostrz_z")}')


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
