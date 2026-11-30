# -*- coding: utf-8 -*-
"""rodzina „grzyby” (20.11.2026; karty `studio/krytyk/seed-pilot/<obiekt>-KARTA.md`,
część wspólna i projekt: `studio/krytyk/seed-pilot/grzyby-narz/WSPOLNE.md`, etap A).
Kępa owocników (kapelusz i trzon = bryły obrotowe z profilu, barwa w kolorach wierzchołków: łaty, smugi, blaszki/rurki, kropki,
łuski, krople) na niskim kopczyku mchu z igiełek (jak `poducha.py`). Jednostka: H_g = 10 j. (wysokość głównego owocnika
od szczytu kapelusza do nasady trzonu w mchu). Kamera patrzy w +Y, lewo = −X, słońce z lewej (biblia światła `studio.py`).

Użycie (Blender 5.2):  $BLENDER -b -t 2 -P grzyb.py -- --out <kat> --wariant '{"gat":"borowiki", ...}' [--warianty <plik>] [--szybko]
  plik --warianty: wiersze „nazwa<TAB>{json}”, wszystkie w jednym procesie Blendera.
Wynik: <kat>/r_<gat>.png (wersja _z, kotwica ay ≈ ay_z) + r_<gat>.json (px, px0, ax, ay) dla eksport.py i bramki grzybów."""
import bpy, math, os, sys, json, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import studio as ST

EXTRA = {}
_argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
for k in ('--warianty',):
    if k in _argv:
        i = _argv.index(k); EXTRA[k] = _argv[i + 1]; del _argv[i:i + 2]
sys.argv = sys.argv[:sys.argv.index('--') + 1] + _argv if '--' in sys.argv else sys.argv
A = ST.argumenty()

# ---------- wspólne (każdą wartość można nadpisać w presecie gatunku albo w --wariant) ----------
WSPOLNE = dict(
    gat='borowiki', ziarno=5, el=6.0, ogn=70, probki=48, odszum=1, filtr=1.5, ay_maly=92, ay_z=330, eks=0.0, sw=1.0, nieb=0.15,
    # mech (kopczyk): półosie / szer. kępy (rx), głębia (ry, j.), wysokość (rz, j.)
    m_rx=0.50, m_ry=6.0, m_rz=1.95, m_gest=260.0, m_dl=0.55, m_dl_roz=0.45, m_gr=0.11, m_rozrzut=28.0,
    m_nasada='#0b1000', m_srodek='#4f5a06', m_koniec='#b4b42a', m_mix=0.8, m_jas=0.25, m_ao=0.75, m_cien=0.45, m_wnetrze='#0a0d00',
    m_kepki=14, m_pot=1.0, k_sheen=0.0, t_sheen=0.0, spod_szum=0.0, korekta=None, sciolka=0, sciolka_r=0.45, k_sciolka=['#a08050', '#c4ac6c', '#6a7a20', '#8a5a30', '#d8c890'],          # kępki mchu wyżej przy nasadach trzonów (poszarpany górny brzeg kopczyka)
    # kapelusz
    profil='poduszka', D=1.05, T=0.40, fala_a=0.0, fala_n=7, brzeg_szum=0.02,
    k_kap='#6e2c0c', k_kap2='#8a4518', k_kap_szum=0.22, k_lata='#a8642c', laty=5, lata_r=0.16, k_rana='#e6cf96', rany=2, rana_r=0.07,
    k_brzeg='', brzeg_pas=0.0, brzeg_mi=0.5,   # inna barwa skraju kapelusza (wilgotnica: żółty brzeg), pas w ułamku promienia, miękkość przejścia (ułamek pasa)
    spod='rurki', k_spod='#c4ae3a', k_spod2='#8a7a20', spod_n=60, spod_pas=0.10,   # rurki / blaszki / listewki / krople
    kropki=0, kropki_r=0.05, k_kropki='#f4f0e6',   # muchomor: białe kropki (bryłki)
    luski=0, k_luski='#d8d4cc', k_luski2='#4a4642',   # czernidłak: rzędy dachówek
    luski_pot=1.0, luski_n=14, luski_rel=0.04, luski_jas=0.55, luski_ksz=2.2, luski_pr=3.0, luski_prc=0.5, k_czern='#0d0b0a', czern_z=0.0, czern_pot=1.3, k_szczyt='', szczyt_z=0.08, luski_gap=0.2, luski_ciem=0.5, m_rown=0.0, luski_los=0.0, brzeg_roz=0.0, T_mn=1.0, kap_nphi=200, kap_nprof=90, k_spec=0.4,   # czernidłak 21.11 (s3: szerokość szczelin, cień u nasady łuski, losowa długość łusek, rozszerzenie brzegu, mnożnik wysokości kapeluszy; siatka kapelusza: podziały wokół i wzdłuż profilu): łuski (liczba w rzędzie przy brzegu, wypukłość), czerniejący dół kapelusza od czern_z (ułamek wysokości od szczytu)
    krople=0, krople_dl=0.18, krople_gr=0.025, k_krople='#060505',   # czernidłak 21.11: krople atramentu pod brzegiem (liczba dla R = 5 j., długość i grubość / D)
    polysk=0.55, ugryzienia=2, ugr_gl=0.06, k_srod=0.0, kropki_j=0, trz_luski=0, luska_dl=0.035, luska_gr=0.012, luska_dol=0.35, k_drob=0.12, k_skraj=0.25, k_guzy=0.015, wlokna=0.35, m_klosy=0.08, m_klosy_dl=2.6,
    # trzon
    k_trz='#e2bf82', k_trz2='#a67236', k_trz_dol='#c09a62', smugi=0.45, smugi_n=40, siatka=0.12, trz_szum=0.03,
    pierscien=None, k_pier='#f2eee4', bulwa=0.0, wyg=0.0,
    # kępa: lista owocników [x / szer. kępy, y głębia (j.), H / H_g, D / H (0 = jak D), skręt (st.), pochylenie (st.)]
    dz=0.0, fala_z=0.0, fala_nier=0.0, spod_rel=0.0, spod_jas=0.0, trz_lis=0.0,   # kurki: pionowe płaty brzegu, rzeźba listewek, listewki na trzonie (ułamek od góry)
    kepa=[[0.0, 0.0, 1.0, 0, 0, 0]], kepa_HW=0.548,
    trz_wys=0.56, trz_g=0.34, trz_max=0.52, trz_max_y=0.6, trz_dol=0.46,
)
G = {
    'borowiki': dict(kepa=[[-0.04, 0.0, 1.0, 0, 0, 0], [-0.37, 1.6, 0.68, 0.95, 20, -4], [0.37, 1.4, 0.75, 0.95, -30, 5],
                           [-0.22, -1.6, 0.40, 1.05, 60, -3], [0.21, -1.2, 0.47, 1.05, -10, 3]],
                     el=0.0, m_pot=1.7, trz_g=0.24, trz_max=0.46, m_ry=2.6, m_rz=1.25, m_dl=0.55, m_klosy=0.04, trz_luski=2500, luska_dl=0.05, luska_gr=0.008, luska_dol=0.6, polysk=0.45, k_guzy=0.02, ugryzienia=3,
                     k_drob=0.25, k_srod=0.35, kropki_j=250, m_nasada='#050800', m_ao=0.35, k_skraj=0.1, k_kap='#4c1e04', k_kap2='#9a5010', k_kap_szum=0.3, k_sheen=0.2, t_sheen=0.5,
                     k_trz='#f2c070', k_trz2='#8a5020', k_trz_dol='#d09a50', smugi=0.35, trz_szum=0.05, k_spod='#dcc848', k_spod2='#9c8a30',
                     m_srodek='#3a3e04', m_koniec='#a8a030', m_mix=0.65, spod_szum=0.05, brzeg_szum=0.05,
                     korekta=[1.2, 47, 1.35, 1.15, 1]),  # 20.11: b11/v1, 3 czerwone z 16 (S8 przybliżenie, K3, E1 pc1366)
    'muchomor': dict(kepa=[[0.15, 0.0, 1.0, 0, 0, 0], [-0.17, 1.6, 0.88, 0.95, 40, -6, {'profil': 'poduszka', 'T': 0.6}],
                           [-0.31, -1.6, 0.48, 0.9, 10, -4, {'profil': 'poduszka', 'T': 0.8, 'trz_g': 0.4, 'trz_max': 0.42, 'trz_dol': 0.45, 'pierscien': None}]],
                     kepa_HW=0.497, profil='parasol', D=1.15, T=0.32, m_rz=1.2, m_ry=2.6, m_pot=1.7, m_dl=0.3, m_klosy=0.0, m_ao=0.15, m_cien=0.15, m_nasada='#0c1c02', m_wnetrze='#102404',
                     m_srodek='#2c600c', m_koniec='#6aae1a', m_mix=0.65, sciolka=0,
                     k_kap='#a01206', k_kap2='#d43a10', k_kap_szum=0.3, k_skraj=0.3, laty=0, rany=0, ugryzienia=1, k_drob=0.12, k_srod=0.2, kropki_j=0, k_guzy=0.01,
                     kropki=220, kropki_r=0.03, k_kropki='#f2ece0', polysk=0.35, k_sheen=0.1,
                     spod='blaszki', k_spod='#eee2c4', k_spod2='#c4ae84', spod_n=90, spod_szum=0.04, brzeg_szum=0.03,
                     trz_g=0.24, trz_max=0.27, trz_max_y=0.6, trz_dol=0.30, bulwa=0.32, pierscien=[0.15, 0.12, 1.4], k_pier='#efe6d2',
                     k_trz='#ecdcc0', k_trz2='#a08058', k_trz_dol='#c0a070', smugi=0.2, wlokna=0.1, siatka=0.0, trz_luski=0, t_sheen=0.8,
                     korekta=[1.08, 50, 1.25, 1.1, -2]),  # 20.11: m8/v2, 4 czerwone z 16 (K2, K3 i F1 w przybliżeniu, E1)
    # 22.11 (karta osadzenia 4B): kopczyk kurek i muchomora w kolorze cienia łąki (dół sprite'a ok. rgb 58,88,24), muchomor bez brązowej ściółki
    'kurki': dict(kepa=[[-0.02, 0.0, 1.0, 1.16, 0, 0], [-0.36, 1.5, 0.66, 1.2, 25, -9, {'dz': 1.2, 'trz_g': 0.34, 'trz_max': 0.26, 'trz_dol': 0.18}],
                        [0.24, 1.8, 0.68, 1.2, -35, 7, {'dz': 0.8, 'trz_g': 0.34, 'trz_max': 0.26, 'trz_dol': 0.18}],
                        [-0.20, -1.7, 0.56, 0.92, 50, -5, {'dz': 2.4}], [0.13, -1.3, 0.54, 1.0, -20, 5, {'dz': 2.4}]],
                  kepa_HW=0.538, el=5.0, profil='lejek', D=1.16, T=0.30, fala_a=0.05, fala_n=7, fala_z=0.14, fala_nier=0.6, brzeg_szum=0.03, ugryzienia=1,
                  m_rz=2.9, m_ry=3.0, m_pot=1.7, m_dl=0.25, m_klosy=0.0, m_ao=0.25, m_kepki=18, m_nasada='#0c1c02', m_srodek='#2c600c', m_koniec='#6aae1a', m_mix=0.65, sciolka=0,
                  k_kap='#f4a818', k_kap2='#ffc838', k_kap_szum=0.25, k_skraj=0.0, laty=0, rany=0, k_drob=0.16, k_srod=0.2, kropki_j=0, k_guzy=0.01, polysk=0.5, k_sheen=0.1,
                  spod='listewki', k_spod='#f0a018', k_spod2='#a85c04', spod_n=28, spod_rel=0.03, spod_jas=0.15, trz_lis=0.6, spod_szum=0.0,
                  trz_g=0.40, trz_max=0.34, trz_max_y=0.55, trz_dol=0.24, k_trz='#f0a420', k_trz2='#c07414', k_trz_dol='#ecc878', smugi=0.15, wlokna=0.1, siatka=0.0, trz_szum=0.02, t_sheen=0.2,
                  korekta=[1.15, 35, 0.9, 0.92, 4], m_wnetrze='#102404'),  # 21.11: r9/y, 1 czerwony z 16 (S8 w przybliżeniu: frędzle mchu; reguła stopu)
    # wilgotnica czerwona 21.11 (karta wilgotnica-KARTA.md, sekcja 4): gęsta kępa 14 smukłych owocników na wygiętych trzonach,
    # kapelusz karmin → pomarańczowo-żółty brzeg (miękkie przejście), żółte blaszki, mokry połysk; pozycje i wysokości z panelu LATO
    'wilgotnica': dict(kepa=[[0.02, 0.6, 1.0, 0.88, 0, 0, {'wyg': 0.03}], [-0.29, 1.2, 0.72, 0.77, 20, -4, {'wyg': -0.06}], [-0.11, 2.0, 0.74, 0.66, 0, 0],
                             [-0.08, 1.4, 0.64, 0.814, 40, 3, {'wyg': 0.04}], [0.20, 1.0, 0.72, 0.935, -20, 16, {'wyg': 0.10}], [0.38, 1.6, 0.70, 0.66, 10, 6, {'wyg': -0.05}],
                             [0.12, 0.2, 0.56, 0.814, 30, -3, {'wyg': -0.08}], [-0.39, 0.2, 0.50, 1.1, 0, -8, {'wyg': 0.06}], [-0.19, -0.6, 0.50, 1.32, 15, -5, {'wyg': 0.12}],
                             [0.43, 0.0, 0.45, 0.858, 0, 4, {'wyg': -0.08}], [-0.04, -1.6, 0.34, 1.265, 0, 2, {'wyg': 0.05}], [0.25, -1.4, 0.33, 1.375, 20, 0, {'wyg': -0.06}],
                             [-0.30, -1.5, 0.22, 1.265, 0, -4], [-0.22, 2.4, 0.50, 0.825, 0, -6]],
                       kepa_HW=0.512, el=6.0, profil='wypukly_garb', D=0.8, T=0.40, fala_a=0.0, brzeg_szum=0.03, ugryzienia=1, ugr_gl=0.04,
                       m_rz=2.1, m_ry=3.4, m_rx=0.52, m_pot=1.7, m_dl=0.3, m_klosy=0.0, m_ao=0.25, m_kepki=20, m_nasada='#1a2000', m_srodek='#6a6a10', m_koniec='#d8d040', m_wnetrze='#1a1a04', m_mix=0.65, sciolka=0,
                       k_kap='#a0003c', k_kap2='#e01828', k_kap_szum=0.25, k_brzeg='#f08018', brzeg_pas=0.35, brzeg_mi=1.0, k_skraj=0.0, laty=0, rany=0, k_drob=0.12, k_srod=0.15,
                       kropki_j=130, k_lata='#ff8070', k_guzy=0.01, polysk=0.15, k_sheen=0.0,
                       spod='blaszki', k_spod='#f4b030', k_spod2='#c86a10', spod_n=60, spod_szum=0.02,
                       trz_g=0.16, trz_max=0.18, trz_max_y=0.6, trz_dol=0.17, k_trz='#e03018', k_trz2='#b8300c', k_trz_dol='#f0a028', smugi=0.25, wlokna=0.1, siatka=0.0, trz_szum=0.02, t_sheen=0.0,
                       korekta=[1.0, 46, 0.92, 1.0, 0]),  # 21.11: r5/l, 2 czerwone z 16 (K2 4,8 i F1 0,54, oba tylko pc1366 w przybliżeniu; runda 6 gorsza)
    # lakówka ametystowa 21.11 (karta lakowka-KARTA.md, sekcja 4): gęsta kępa 22 owocników (dwa wysokie w środku-prawej,
    # małe z przodu), fioletowe płaskie kapelusze z falistym brzegiem, rzadkie grube blaszki, szarofioletowe włókniste trzony; pozycje z panelu LATO
    'lakowka': dict(kepa=[[0.16, 1.6, 1.0, 0.672, 0, 4, {'wyg': -0.03}], [0.04, 2.2, 0.763, 0.768, 20, 0, {'wyg': 0.02}], [-0.31, 1.0, 0.781, 0.72, 0, -11, {'wyg': 0.05}], [-0.17, 0.4, 0.725, 0.768, 30, -4, {'wyg': -0.02}],
                          [0.27, 1.2, 0.614, 0.72, -20, 9, {'wyg': 0.04}], [0.37, 0.4, 0.521, 0.768, 10, 7, {'wyg': 0.06}], [0.2, 0.6, 0.484, 0.792, 0, 7], [-0.09, 2.6, 0.484, 0.696, 0, -3],
                          [0.0, 1.8, 0.428, 0.72, 15, 1], [-0.22, 2.0, 0.428, 0.66, 0, -7], [-0.32, 2.4, 0.44, 0.72, 0, -8], [-0.33, -0.6, 0.42, 0.864, 0, -11, {'wyg': 0.04}],
                          [-0.115, -0.4, 0.38, 0.72, 20, -2], [0.25, -0.4, 0.484, 0.792, 0, 8, {'wyg': -0.04}], [0.3, 2.0, 0.42, 0.672, 0, 10], [-0.04, -1.4, 0.32, 0.744, 0, -1],
                          [-0.09, -1.8, 0.25, 0.744, 0, -2], [-0.41, -1.2, 0.25, 0.84, 0, -13], [-0.36, -1.8, 0.19, 0.792, 0, -9], [-0.14, 1.4, 0.36, 0.696, 0, -4],
                          [-0.19, -1.0, 0.3, 0.72, 0, -6], [0.08, -1.6, 0.22, 0.768, 0, 4]],
                    kepa_HW=0.515, el=2.0, profil='parasol', D=0.7, T=0.34, fala_a=0.04, fala_n=6, brzeg_szum=0.03, ugryzienia=1, ugr_gl=0.04,
                    m_rz=2.0, m_ry=3.6, m_rx=0.52, m_pot=1.7, m_dl=0.3, m_klosy=0.0, m_ao=0.3, m_kepki=32, m_nasada='#100c00', m_srodek='#5e5a10', m_koniec='#c8c040', m_wnetrze='#120e02', m_mix=0.65, sciolka=0,
                    k_kap='#5e1a70', k_kap2='#923e9c', k_kap_szum=0.25, k_skraj=0.0, laty=0, rany=0, k_drob=0.25, k_srod=0.15,
                    kropki_j=0, k_guzy=0.01, polysk=0.3, k_sheen=0.1,
                    spod='blaszki', k_spod='#7a3098', k_spod2='#40125a', spod_n=18, spod_szum=0.03,
                    trz_g=0.15, trz_max=0.18, trz_max_y=0.6, trz_dol=0.21, k_trz='#8a6a9a', k_trz2='#2e1438', k_trz_dol='#50304a', smugi=0.7, smugi_n=80, wlokna=0.4, siatka=0.0, trz_szum=0.03, t_sheen=0.1,
                    korekta=[0.9, 34, 0.95, 1.5, 0]),  # 21.11: r5/kC, 2 czerwone z 16 (K2 4,6–5,3; E1 −8,4 tylko w przybliżeniu; reguła 5 rund)
    # czernidłak kołpakowaty 21.11 (karta czernidlak-KARTA.md, sekcja 4): wysoka kępa 8 dzwonków (wys./szer. 0,935) na białych smukłych trzonach,
    # dachówkowate łuski (szare z jasnym brzegiem), czarny rozszerzony brzeg z kroplami atramentu; pozycje z panelu LATO (wzór 662×585, kępa 598×559 px)
    'czernidlak': dict(kepa=[[0.067, 1.8, 1.0, 0.52, 0, 0, {'T': 0.62}], [-0.22, 1.0, 0.86, 0.6, 20, -3, {'T': 0.62}], [0.29, 1.0, 0.72, 0.52, -20, 8, {'T': 0.74}],
                             [0.15, 2.4, 0.53, 0.3, 0, 0, {'T': 1.6, 'krople': 0}], [-0.033, 0.0, 0.575, 0.6, 30, -2, {'T': 0.85}], [0.222, 0.6, 0.46, 0.45, 0, 3, {'T': 1.1, 'trz_g': 0.22, 'trz_max': 0.24, 'trz_dol': 0.26}],
                             [-0.313, -0.6, 0.37, 0.62, 0, -6, {'T': 0.9, 'trz_g': 0.2, 'trz_max': 0.22, 'trz_dol': 0.24}], [0.14, -1.2, 0.42, 0.52, 10, 1, {'T': 1.15, 'trz_g': 0.24, 'trz_max': 0.26, 'trz_dol': 0.28}]],
                       kepa_HW=0.935, el=4.436, ay_z=470, eks=0.5164, profil='dzwon', D=0.52, T=0.62, fala_a=0.03, fala_n=11, brzeg_szum=0.04, ugryzienia=0,
                       m_rz=1.791, m_ry=2.84, m_rx=0.5, m_pot=2.6, m_gest=672, m_dl=0.1709, m_dl_roz=0.3, m_klosy=0.0, m_ao=0.3, m_kepki=19, m_nasada='#0a1000', m_srodek='#56601a', m_koniec='#a8b030', m_wnetrze='#120e02', m_mix=0.65, sciolka=14,
                       k_kap='#2a2522', k_kap2='#3e3632', k_kap_szum=0.2, k_skraj=0.0, laty=0, rany=0, k_drob=0.15, k_srod=0.1, kropki_j=0, k_guzy=0.0, polysk=0.6, k_sheen=0.5646,
                       luski=6, luski_pot=1.0, luski_n=13, luski_rel=0.05, luski_jas=0.8673, luski_ksz=1.5, luski_pr=3.668, luski_prc=0.4773, k_luski='#e6dece', k_luski2='#9a8e80', k_czern='#0d0b0a', czern_z=0.5583, czern_pot=1.076, k_szczyt='#9a7c5c', szczyt_z=0.08,
                       krople=26, krople_dl=0.24, krople_gr=0.022, k_krople='#060505',
                       spod='blaszki', k_spod='#2a2522', k_spod2='#121010', spod_n=60,
                       trz_g=0.15, trz_max=0.17, trz_max_y=0.6, trz_dol=0.19, k_trz='#ece6dc', k_trz2='#b4ac9e', k_trz_dol='#d6cebe', smugi=0.25, smugi_n=50, wlokna=0.15, siatka=0.0, trz_szum=0.02, t_sheen=0.3,
                       T_mn=1.046, brzeg_roz=0.0597, filtr=1.2, luski_gap=0.1213, luski_ciem=0.211, luski_los=0.2558, k_spec=0.2228, kap_nphi=480, kap_nprof=200, m_rown=0.35,
                       korekta=[0.85, 38, 1.6, 0.97, 0]),  # 21.11: runda s3 (r2/c79fce, korekta d, m_rown), etap A: wynik w wyniki-21.11/czernidlak-s3-po.txt
}
WAR = {}


def P(k):
    if k in WAR: return WAR[k]
    g = G.get(WAR.get('gat', WSPOLNE['gat']), {})
    return g[k] if k in g else WSPOLNE[k]
def w(k): return float(P(k))
def s(k): return str(P(k))


def rgb(h):
    h = h.lstrip('#'); c = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)


class Zbior:
    def __init__(self): self.V, self.F, self.C, self.n = [], [], [], 0
    def dodaj(self, V, F, C):
        self.V.append(V); self.F.append(F + self.n); self.C.append(C); self.n += len(V)
    def gotowe(self): return np.concatenate(self.V), np.concatenate(self.F), np.concatenate(self.C)


def szum3(rng, P, n=6, f0=0.6, f1=2.5):
    """Gładki szum 3D (suma sinusów o losowych kierunkach) w przybliżeniu −1…1."""
    out = np.zeros(len(P))
    for _ in range(n):
        d = rng.normal(size=3); d /= np.linalg.norm(d)
        out += np.sin(P @ d * rng.uniform(f0, f1) + rng.uniform(0, 6.3))
    return out / math.sqrt(n / 2) / 1.4


def siatka_obrotowa(r, z, nphi, rphi=None):
    """Bryła obrotowa: profil (r[i], z[i]) i, kąt phi; rphi(phi) (nphi,) mnożnik promienia (fala brzegu). Zwraca V (n,3), F, i, phi."""
    ph = np.linspace(0, 2 * math.pi, nphi, endpoint=False); n1 = len(r)
    I, PH = np.meshgrid(np.arange(n1), ph, indexing='ij')
    R = r[I] * (rphi[None, :] if rphi is not None else 1.0)
    V = np.stack([R * np.cos(PH), R * np.sin(PH), z[I]], -1).reshape(-1, 3)
    F = []
    a = (np.arange(n1 - 1)[:, None] * nphi + np.arange(nphi)[None, :]).ravel(); b = (np.arange(n1 - 1)[:, None] * nphi + (np.arange(nphi)[None, :] + 1) % nphi).ravel()
    F = np.concatenate([np.stack([a, b, b + nphi], 1), np.stack([a, b + nphi, a + nphi], 1)])
    return V, F, I.ravel(), PH.ravel()


def krzywa(pk, n):
    """Wygładzona łamana (Catmull-Rom) przez punkty pk (m,2), n punktów równo po długości."""
    pk = np.asarray(pk, float); Q = [pk[0]]
    pp = np.vstack([pk[0], pk, pk[-1]])
    for i in range(1, len(pp) - 2):
        p0, p1, p2, p3 = pp[i - 1], pp[i], pp[i + 1], pp[i + 2]
        for t in np.linspace(0, 1, 12)[1:]:
            Q.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    Q = np.array(Q); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; t = np.linspace(0, d[-1], n)
    return np.interp(t, d, Q[:, 0]), np.interp(t, d, Q[:, 1])


# profile kapelusza: (r / R, z / T) od szczytu przez brzeg do spodu; ostatni punkt spodu ma r = trzon (podmieniany); 'b' = indeks punktu brzegu
PROFILE = {
    'poduszka': ([(0, 1.0), (0.35, 0.97), (0.65, 0.86), (0.86, 0.66), (0.97, 0.42), (1.0, 0.24)], [(0.97, 0.11), (0.86, 0.04), (0.6, 0.0), (None, 0.03)]),
    'parasol': ([(0, 1.0), (0.4, 0.93), (0.7, 0.75), (0.9, 0.48), (0.99, 0.22), (1.0, 0.1)], [(0.95, 0.03), (0.6, 0.0), (None, 0.0)]),
    'lejek': ([(0, 0.80), (0.3, 0.84), (0.6, 0.93), (0.85, 1.0), (0.97, 0.96), (1.03, 0.8), (1.04, 0.62)], [(0.96, 0.5), (0.75, 0.33), (0.52, 0.12), (None, -0.3)]),   # kurki 21.11: płaski wierzch, gruby podwinięty brzeg, spód jak róg
    'wypukly_garb': ([(0, 1.0), (0.12, 0.98), (0.3, 0.9), (0.6, 0.66), (0.85, 0.36), (1.0, 0.1)], [(0.93, 0.02), (0.6, 0.0), (None, 0.02)]),
    'lejek_plaski': ([(0, 0.72), (0.25, 0.78), (0.65, 0.92), (0.95, 0.92), (1.03, 0.75)], [(0.9, 0.52), (0.6, 0.35), (None, 0.15)]),
    'dzwon': ([(0, 1.0), (0.12, 0.99), (0.3, 0.93), (0.5, 0.8), (0.66, 0.62), (0.8, 0.42), (0.9, 0.22), (0.96, 0.08), (1.0, 0.0)], [(0.9, 0.04), (0.78, 0.22), (None, 0.6)]),   # czernidłak 21.11: wąski dzwon z rozszerzonym brzegiem
}


def kapelusz(Z, ZK, rng, x, y, zb, R, T, rt, rot, pochyl):
    gora, spod = PROFILE[s('profil')]
    pk = [(a * R, b * T) for a, b in gora]; nb = len(pk)
    pk += [((a if a is not None else rt / R) * R, b * T) for a, b in spod]
    r, z = krzywa(pk, int(w('kap_nprof')))
    # indeks brzegu: najdalszy punkt
    ib = int(np.argmax(r)); t_gora = np.zeros(len(r), bool); t_gora[:ib + 1] = True
    nphi = int(w('kap_nphi')); ph = np.linspace(0, 2 * math.pi, nphi, endpoint=False)
    fph = rng.uniform(0, 6.3); fala = np.sin(ph * w('fala_n') + fph)
    if w('fala_nier') > 0:   # nieregularne płaty brzegu (kurki): amplituda i szerokość fal zmienne wokół obwodu
        fala = np.sin(ph * w('fala_n') + fph + w('fala_nier') * np.sin(ph * 2 + rng.uniform(0, 6.3))) * (1 + 0.5 * w('fala_nier') * np.sin(ph * 3 + rng.uniform(0, 6.3)))
    rphi = 1 + w('fala_a') * fala + w('brzeg_szum') * (np.sin(ph * 3 + rng.uniform(0, 6)) * 0.7 + np.sin(ph * 17 + rng.uniform(0, 6)) * 0.3)
    for _ in range(int(w('ugryzienia'))):   # wyszczerbienia brzegu (ślimaki): wcięcie w kształcie łuku
        p0 = rng.uniform(0, 2 * math.pi); sz_ = rng.uniform(0.05, 0.12)
        dd = np.angle(np.exp(1j * (ph - p0))); rphi -= w('ugr_gl') * rng.uniform(0.6, 1.2) * np.sqrt(np.clip(1 - (dd / sz_) ** 2, 0, 1))
    # fala tylko w zewnętrznej części kapelusza
    V, F, I, PH = siatka_obrotowa(r, z, nphi)
    rr = r[I] / R; mn = 1 + (rphi[(np.round(PH / (2 * math.pi) * nphi).astype(int)) % nphi] - 1) * np.clip((rr - 0.4) / 0.6, 0, 1)
    V[:, :2] *= mn[:, None]
    iph = (np.round(PH / (2 * math.pi) * nphi).astype(int)) % nphi
    if w('fala_z') > 0:   # płaty brzegu falują też w pionie (kurki: brzeg pofalowany góra-dół, nie tylko w obrysie)
        V[:, 2] += w('fala_z') * T * fala[iph] * np.clip((rr - 0.45) / 0.55, 0, 1) ** 1.5
    lis = None
    if s('spod') == 'listewki':   # listewki kurek: rozwidlone żeberka (n przy trzonie, 2n przy brzegu), faza 0 = ta sama co na trzonie
        u = np.clip((r[I] / R - rt / R) / max(1e-3, 1 - rt / R), 0, 1); fk = np.clip((u - 0.45) / 0.25, 0, 1)
        lis = (0.5 + 0.5 * np.cos(PH * w('spod_n'))) ** 3 * (1 - fk) + (0.5 + 0.5 * np.cos(PH * w('spod_n') * 2 + math.pi)) ** 3 * fk
        if w('spod_rel') > 0: V[:, :2] *= (1 - w('spod_rel') * lis * (~t_gora[I]))[:, None]
    if w('spod_szum') > 0:   # nierówny, postrzępiony skraj warstwy rurek / blaszek (wzór: rurki wystają nierówno spod brzegu)
        q = np.zeros(len(PH))
        for f_ in (19, 31, 47):
            q += np.sin(PH * f_ + rng.uniform(0, 6.3)) / 3
        V[:, :2] *= (1 + w('spod_szum') * q * (~t_gora[I]) * np.clip((r[I] / R - 0.6) / 0.3, 0, 1))[:, None]
    gb = szum3(rng, V / max(R, 1e-6) * 3.0, 5, 0.8, 2.0) * w('k_guzy') * R * np.clip(z[I] / T, 0, 1)
    V[:, 2] += gb
    # barwy
    Pn = V / max(R, 1e-6)
    gora_m = t_gora[I]
    sz = szum3(rng, Pn * 2.0, 6, 0.8, 2.4)
    k1, k2 = rgb(s('k_kap')), rgb(s('k_kap2'))
    t = np.clip(0.5 + 0.5 * sz * w('k_kap_szum') / 0.22, 0, 1)
    C = k1 * (1 - t[:, None]) + k2 * t[:, None]
    drob = szum3(rng, Pn * 14.0, 8, 0.8, 2.0) * 0.6 + rng.uniform(-1, 1, len(V)) * 0.4
    C = C * (1 + w('k_drob') * drob)[:, None]
    srod = szum3(rng, Pn * 5.0, 8, 0.8, 2.0)   # średnia skala: ciemne zagłębienia i jaśniejsze grzbiety (jak malowany kapelusz)
    C = C * (1 + w('k_srod') * srod)[:, None]
    nk = int(w('kropki_j'))
    if nk:   # drobne jasne kropki (odbłyski wilgoci, piasek) na kapeluszu
        jj = rng.choice(np.nonzero(gora_m)[0], nk); C[jj] = C[jj] * 0.4 + rgb(s('k_lata')) * 0.9
    C = C * (1 - w('k_skraj') * np.clip((rr - 0.8) / 0.2, 0, 1) * gora_m)[:, None]
    if w('laty') > 0:
        for _ in range(int(w('laty'))):
            c = np.array([*(rng.uniform(-0.75, 0.75, 2) * R), 0.0]); c[2] = T * 0.9
            d = np.linalg.norm((V - c)[:, :2], axis=1) / (w('lata_r') * R * rng.uniform(0.6, 1.3)) + 0.3 * sz
            m = np.clip(1.4 - d, 0, 1) * gora_m; C = C * (1 - m[:, None]) + rgb(s('k_lata')) * m[:, None]
    if w('rany') > 0:
        for _ in range(int(w('rany'))):
            a = rng.uniform(0, 2 * math.pi); rr0 = rng.uniform(0.3, 0.85) * R
            c = np.array([rr0 * math.cos(a), rr0 * math.sin(a)])
            d = np.linalg.norm(V[:, :2] - c, axis=1) / (w('rana_r') * R) + 0.25 * sz
            m = (d < 1.0) & gora_m; C[m] = rgb(s('k_rana')) * (0.85 + 0.15 * (d[m])[:, None])
    if s('k_brzeg') and w('brzeg_pas') > 0:
        m = np.clip((rr - (1 - w('brzeg_pas'))) / (w('brzeg_pas') * w('brzeg_mi')), 0, 1) ** 1.5 * gora_m
        C = C * (1 - m[:, None]) + rgb(s('k_brzeg')) * m[:, None]
    if w('luski') > 0:   # czernidłak 21.11: dachówkowate łuski (rzędy od szczytu, co drugi przesunięty o pół łuski), ciemne szczeliny, czerniejący dół
        zf = np.clip(1 - z / T, 0, 1); zfv = zf[I]; nr = w('luski'); pot = w('luski_pot')
        kk = zfv ** pot * nr; ir = np.floor(kk).astype(int); fr = kk - ir
        zc = ((np.arange(int(nr) + 2) + 0.5) / nr) ** (1 / pot); rc = np.interp(zc, zf[:ib + 1], r[:ib + 1] / R)
        ns = np.maximum(3, np.round(w('luski_n') * rc))[np.minimum(ir, int(nr) + 1)]
        jit = rng.uniform(0, 1, int(nr) + 2); tab = rng.uniform(0.75, 1.2, (int(nr) + 2, 64))
        q = PH / (2 * math.pi) * ns + 0.5 * (ir % 2) + jit[np.minimum(ir, int(nr) + 1)]
        j = np.floor(q).astype(int) % 64; u = q - np.floor(q) - 0.5
        hw = 0.5 * np.clip(1 - fr ** w('luski_ksz'), 0.05, 1); d = np.abs(u) / hw   # łuska: szeroka u góry, zaostrzona w dół
        if w('luski_los') > 0:   # s3: losowa długość łusek (przesunięcie dolnego końca), bez regularnej „szyszki”
            fr = np.clip(fr + w('luski_los') * rng.uniform(-1, 1, (int(nr) + 2, 64))[np.minimum(ir, int(nr) + 1), j], 0, 1)
            hw = 0.5 * np.clip(1 - fr ** w('luski_ksz'), 0.05, 1); d = np.abs(u) / hw
        gg = w('luski_gap'); gap = np.clip((d - (1 - gg)) / gg, 0, 1) * (zfv > 0.06)
        ciem = np.clip(1 - fr * 1.6, 0, 1) * w('luski_ciem')   # górna część łuski w cieniu rzędu wyżej
        pr_ = 0.5 + 0.5 * np.cos(u / hw * math.pi * w('luski_pr'))   # podłużne prążki (szare włókna łuski)
        jas = np.clip((fr - 0.1) / 0.35, 0, 1) * (1 - gap) * (1 - w('luski_prc') * pr_)   # jasna, odsłonięta dolna część łuski
        fl = tab[np.minimum(ir, int(nr) + 1), j][:, None]
        Cl = rgb(s('k_luski2')) * fl * (1 - ciem[:, None]) * (1 + 0.25 * drob[:, None])
        Cl = Cl * (1 - w('luski_jas') * jas[:, None]) + rgb(s('k_luski')) * fl * (w('luski_jas') * jas[:, None])
        Cl = Cl * (1 - gap[:, None]) + C * gap[:, None]
        if s('k_szczyt'):
            ms = np.clip(1 - zfv / w('szczyt_z'), 0, 1)[:, None]; Cl = Cl * (1 - ms) + rgb(s('k_szczyt')) * ms
        cz = np.clip((zfv - w('czern_z')) / max(1e-3, 1 - w('czern_z')), 0, 1) ** w('czern_pot')
        Cl = Cl * (1 - cz[:, None]) + rgb(s('k_czern')) * cz[:, None]
        C = np.where(gora_m[:, None], Cl, C)
        V[:, :2] *= (1 + w('luski_rel') * fr * (1 - gap) * (zfv > 0.05) * gora_m)[:, None]
        if w('brzeg_roz') > 0:   # s3: kloszowo rozszerzony brzeg (dolne 30% wysokości, wierzch i spód przy brzegu)
            V[:, :2] *= (1 + w('brzeg_roz') * np.clip((zfv - 0.7) / 0.3, 0, 1) ** 2 * np.clip((rr - 0.7) / 0.3, 0, 1))[:, None]
    # spód: rurki / blaszki / listewki / krople
    sp = ~gora_m; ks, ks2 = rgb(s('k_spod')), rgb(s('k_spod2'))
    styl = s('spod')
    if styl == 'listewki':
        Cs = ks * (1 - lis[:, None]) + ks2 * lis[:, None]
        Cs = Cs * (1 + w('spod_jas') * np.clip((rr - 0.55) / 0.45, 0, 1))[:, None]   # spód jaśnieje ku brzegowi (wzór: jasny skraj lejka)
    elif styl in ('blaszki', 'krople'):
        pas = 0.5 + 0.5 * np.cos(PH * w('spod_n') + 0.3 * sz)
        pas = pas ** (3 if styl != 'krople' else 1)
        Cs = ks * (1 - pas[:, None]) + ks2 * pas[:, None]
    else:
        Cs = ks * (1 - 0.35 * (0.5 + 0.5 * sz))[:, None] + ks2 * (0.35 * (0.5 + 0.5 * sz))[:, None]
    # pas przejścia brzeg → spód
    C = np.where(sp[:, None], Cs, C)
    Z.dodaj(przesun(V, x, y, zb, rot, pochyl), F, C)
    nkr = int(round(w('krople') * R / 5.0))
    if nkr > 0:   # czernidłak 21.11: krople atramentu zwisające z brzegu (wydłużona łza)
        ob = np.nonzero(I == ib)[0]; jj = rng.choice(ob, nkr, replace=False)
        tt = np.array([0, 0.2, 0.45, 0.65, 0.8, 0.9, 0.97, 1.0]); rs0 = np.array([1.0, 0.8, 0.55, 0.5, 0.7, 0.85, 0.6, 0.0])
        for j_ in jj:
            Ld = w('krople_dl') * 2 * R * rng.uniform(0.25, 1.0); rd = w('krople_gr') * 2 * R * rng.uniform(0.7, 1.3)
            Vk, Fk, _, _ = siatka_obrotowa(rs0 * rd, -tt * Ld + rd * 0.5, 8)
            Vk[:, :2] += V[j_, :2] * (1 - rd / R); Vk[:, 2] += V[j_, 2]
            ZK.dodaj(przesun(Vk, x, y, zb, rot, pochyl), Fk, np.tile(rgb(s('k_krople')) * rng.uniform(0.8, 1.3), (len(Vk), 1)))
    nk = int(w('kropki') * (R / 5.0) ** 1.3)   # muchomor: brodawki (spłaszczone bryłki), gęstsze ku brzegowi; liczba dla R = 5 j.
    if nk > 0:
        cand = np.nonzero(gora_m & (rr > 0.05) & (rr < 0.96))[0]; pw = (0.3 + rr[cand]) ** 0.7; pw /= pw.sum()
        jj = rng.choice(cand, nk, p=pw); Vk, Fk = kula(0, 0, 0, 1, 1, 1, 5, 9)
        rk = w('kropki_r') * R * rng.uniform(0.5, 1.3, nk) * (0.8 + 0.4 * rr[jj])
        nq = np.stack([V[jj, 0] / R, V[jj, 1] / R, np.clip(1.2 - rr[jj], 0.2, 1)], 1); nq /= np.linalg.norm(nq, axis=1, keepdims=True)   # przybliżona normalna kopuły
        Vs = (Vk[None] * np.stack([rk, rk, rk * 0.6], 1)[:, None, :] + (V[jj] + nq * 0.15 * rk[:, None])[:, None, :]).reshape(-1, 3)
        Fs = (Fk[None] + (np.arange(nk) * len(Vk))[:, None, None]).reshape(-1, 3)
        Cs_ = np.repeat(rgb(s('k_kropki'))[None] * rng.uniform(0.85, 1.03, (nk, 1)), len(Vk), axis=0)
        ZK.dodaj(przesun(Vs, x, y, zb, rot, pochyl), Fs, Cs_)
    return r, z, ib


def przesun(V, x, y, zb, rot, pochyl):
    a, b = math.radians(rot), math.radians(pochyl)
    Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    Ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    return V @ Rz.T @ Ry.T + np.array([x, y, zb])


def trzon(Z, rng, x, y, zb, Hs, D, rot, pochyl, zakop=1.2):
    rg, rmx, rd = w('trz_g') * D / 2, w('trz_max') * D / 2, w('trz_dol') * D / 2
    ty = 1 - w('trz_max_y')   # od dołu
    pk = [(0, rd * 0.9), (max(0.02, ty * 0.5), (rd + rmx) / 2), (ty, rmx), (0.5 * (ty + 1), (rmx + rg) / 2 + 0.1 * (rmx - rg)), (1.0, rg)]
    t = np.linspace(-zakop / Hs, 1.0, 70)
    rr = np.interp(t, [p[0] for p in pk], [p[1] for p in pk])
    if w('bulwa') > 0: rr = np.maximum(rr, w('bulwa') * D / 2 * np.clip(1 - (t - 0.0) / 0.18, 0, 1) ** 0.5)
    z = t * Hs
    nphi = 160
    V, F, I, PH = siatka_obrotowa(rr, z, nphi)
    tt = t[I]
    rs = 1 + w('trz_szum') * (np.sin(PH * 23 + 3 * np.sin(tt * 7)) * 0.5 + np.sin(PH * 57 + tt * 11) * 0.5)
    V[:, :2] *= rs[:, None]
    tl = w('trz_lis')
    if tl > 0 and s('spod') == 'listewki':   # listewki zbiegają z lejka na górną część trzonu (ta sama faza co pod kapeluszem)
        ft = np.clip((tt - (1 - tl)) / (0.5 * tl), 0, 1)
        lis_t = (0.5 + 0.5 * np.cos(PH * w('spod_n') + 0.25 * np.sin(tt * 9 + PH * 3))) ** 3 * ft
        V[:, :2] *= (1 - w('spod_rel') * lis_t)[:, None]
    else: lis_t = None
    if w('wyg'):   # łuk trzonu
        V[:, 0] += w('wyg') * Hs * (tt ** 2)
    nl = int(w('trz_luski'))
    if nl:   # łuseczki / włókna odstające od trzonu (postrzępiony brzeg jak na wzorze)
        ok = np.nonzero((tt > 0.04) & (tt < 0.9))[0]; idx = rng.choice(ok, nl)
        Pq = V[idx]; Nq = np.stack([np.cos(PH[idx]), np.sin(PH[idx]), np.full(nl, -w('luska_dol'))], 1); Nq /= np.linalg.norm(Nq, axis=1, keepdims=True)
        Tq = np.stack([-np.sin(PH[idx]), np.cos(PH[idx]), np.zeros(nl)], 1)
        Lq = w('luska_dl') * D * rng.uniform(0.5, 1.5, (nl, 1)); g = w('luska_gr') * D * rng.uniform(0.6, 1.4, (nl, 1))
        Vq = np.stack([Pq - Tq * g - Nq * 0.02, Pq + Tq * g - Nq * 0.02, Pq + Nq * Lq + np.array([0, 0, -1.0]) * Lq * 0.6], 1).reshape(-1, 3)
        Fq = np.arange(nl * 3).reshape(-1, 3) + len(V)
        luski_idx = idx
    else: luski_idx = None
    # smugi: pionowe włókna
    sm = np.zeros(len(V))
    for f in (w('smugi_n'), w('smugi_n') * 1.7, w('smugi_n') * 0.6):
        sm += np.sin(PH * round(f) + 1.5 * np.sin(tt * rng.uniform(3, 8) + rng.uniform(0, 6)) + rng.uniform(0, 6))
    sm = np.clip((sm / 2.2 + 0.2), 0, 1) ** 2 * w('smugi') * np.clip(1.2 - tt, 0.2, 1)
    kol = np.random.default_rng(int(rng.integers(1e9))).uniform(-1, 1, (nphi,))
    wl = kol[(np.round(PH / (2 * math.pi) * nphi).astype(int)) % nphi] * (0.6 + 0.4 * np.sin(tt * 13 + PH * 5))
    sm = np.clip(sm + w('wlokna') * np.clip(wl, 0, 1), 0, 1)
    sia = w('siatka') * (0.5 + 0.5 * np.sin(PH * 70) * np.sin(tt * Hs * 9)) * (tt > 0.45)
    k1, k2, k3 = rgb(s('k_trz')), rgb(s('k_trz2')), rgb(s('k_trz_dol'))
    dol = np.clip(1 - tt / 0.45, 0, 1)
    C = k1 * (1 - dol[:, None]) + k3 * dol[:, None]
    m = np.clip(sm + sia, 0, 1)
    C = C * (1 - m[:, None]) + k2 * m[:, None]
    if lis_t is not None:
        C = C * (1 - lis_t[:, None]) + rgb(s('k_spod2')) * lis_t[:, None]
    if luski_idx is not None:
        C = np.concatenate([C, np.repeat(C[luski_idx] * rng.uniform(0.75, 1.1, (len(luski_idx), 1)), 3, axis=0)])
        V = np.concatenate([V, Vq]); F = np.concatenate([F, Fq])
    pr = P('pierscien')
    if pr:   # pierścień-spódniczka: [miejsce od szczytu trzonu (ułamek), długość (ułamek Hs), rozszerzenie (× promień trzonu)]
        p0, dl_, roz = pr; ta = 1 - p0; ra = float(np.interp(ta, t, rr))
        u = np.linspace(0, 1, 9); rp = ra * (1.02 + (roz - 1) * np.sqrt(u)); zp = (ta - dl_ * u) * Hs
        Vp, Fp, Ip, PHp = siatka_obrotowa(rp, zp, nphi)
        post = 1 + 0.12 * u[Ip] * (np.sin(PHp * 13 + rng.uniform(0, 6)) * 0.6 + np.sin(PHp * 29 + rng.uniform(0, 6)) * 0.4)
        Vp[:, :2] *= post[:, None]; Vp[:, 2] -= 0.04 * Hs * u[Ip] * (0.5 + 0.5 * np.sin(PHp * 7 + rng.uniform(0, 6)))
        Cp = rgb(s('k_pier'))[None] * (1 - 0.25 * u[Ip])[:, None] * rng.uniform(0.92, 1.04, (len(Vp), 1))
        F = np.concatenate([F, Fp + len(V)]); V = np.concatenate([V, Vp]); C = np.concatenate([C, Cp])
    Z.dodaj(przesun(V, x, y, zb, rot, pochyl), F, C)
    return rr, z


def igielki(Z, rng, P_, N, wys, kol_mn=1.0):
    n = len(P_)
    if n == 0: return
    R = rng.normal(size=(n, 3)); R -= (R * N).sum(1, keepdims=True) * N; R /= np.linalg.norm(R, axis=1, keepdims=True) + 1e-9
    a = np.radians(w('m_rozrzut')) * np.abs(rng.normal(size=(n, 1)))
    D = N * np.cos(a) + R * np.sin(a)
    L = w('m_dl') * (1 + w('m_dl_roz') * rng.uniform(-1, 1, (n, 1)))
    L = L * np.where(rng.uniform(0, 1, (n, 1)) < w('m_klosy') * wys[:, None], w('m_klosy_dl'), 1.0)
    T1 = np.cross(D, np.array([0.0, 0.0, 1.0])); bad = np.linalg.norm(T1, axis=1) < 1e-3; T1[bad] = np.cross(D[bad], [1.0, 0, 0])
    T1 /= np.linalg.norm(T1, axis=1, keepdims=True); T2 = np.cross(D, T1)
    g = w('m_gr'); P0 = P_ - D * 0.15 * L
    V = np.stack([P0 + g * T1, P0 + g * (-0.5 * T1 + 0.866 * T2), P0 + g * (-0.5 * T1 - 0.866 * T2), P0 + D * L], 1).reshape(-1, 3)
    F = (np.arange(n)[:, None, None] * 4 + np.array([[0, 1, 3], [1, 2, 3], [2, 0, 3]])[None]).reshape(-1, 3)
    j = (1 + w('m_jas') * rng.uniform(-1, 1, (n, 1))) * (1 - w('m_ao') * (1 - wys[:, None]) ** 1.5) * kol_mn
    S = np.array([-0.55, -0.45, 0.70]); S /= np.linalg.norm(S)
    j = j * (1 - w('m_cien') * (1 - np.clip(N @ S * 0.5 + 0.5, 0, 1)) ** 1.5)[:, None]
    kn, ks, kk = rgb(s('m_nasada')), rgb(s('m_srodek')), rgb(s('m_koniec'))
    C = np.stack([kn * j, kn * j, kn * j, (ks * (1 - w('m_mix')) + kk * w('m_mix')) * j], 1).reshape(-1, 3)
    Z.dodaj(V, F, C)


def elipsoida_pkt(rng, cx, cy, z0, rx, ry, hz, n):
    u = rng.uniform(0, 1, n * 3); ph = rng.uniform(0, 2 * math.pi, n * 3)
    ct = 1 - u * 2 * 0.999; st = np.sqrt(1 - ct ** 2)
    P_ = np.stack([cx + rx * st * np.cos(ph), cy + ry * st * np.sin(ph), z0 + hz * ct], 1)
    N = np.stack([st * np.cos(ph) / rx, st * np.sin(ph) / ry, ct / hz], 1); N /= np.linalg.norm(N, axis=1, keepdims=True)
    ok = P_[:, 2] > 0.02; return P_[ok][:n], N[ok][:n]


def kula(cx, cy, z0, rx, ry, rz, n1=20, n2=40):
    th = np.linspace(0, math.pi, n1 + 1); ph = np.linspace(0, 2 * math.pi, n2, endpoint=False)
    T, Pp = np.meshgrid(th, ph, indexing='ij')
    U = np.stack([np.sin(T) * np.cos(Pp), np.sin(T) * np.sin(Pp), np.cos(T)], -1).reshape(-1, 3)
    V = U * np.array([rx, ry, rz]) + np.array([cx, cy, z0])
    a = (np.arange(n1)[:, None] * n2 + np.arange(n2)[None, :]).ravel(); b = (np.arange(n1)[:, None] * n2 + (np.arange(n2)[None, :] + 1) % n2).ravel()
    return V, np.concatenate([np.stack([a, b, b + n2], 1), np.stack([a, b + n2, a + n2], 1)])


def buduj():
    rng = np.random.default_rng(int(w('ziarno')))
    ZK, ZT, ZM, ZW, ZD = Zbior(), Zbior(), Zbior(), Zbior(), Zbior()   # kapelusze, trzony, mech (igiełki), wnętrze mchu, dodatki (kropki, łuski)
    HG = 10.0; Wk = (HG + w('m_rz')) / w('kepa_HW')
    rx, ry, rz = w('m_rx') * Wk, w('m_ry'), w('m_rz')
    kp = w('m_pot')   # > 1: kopczyk o płaskich bokach (wzór: półelipsa z szerokim, płaskim dołem)
    def z_mchu(x, y): u = min(1.0, abs(x / rx)) ** kp; return rz * math.sqrt(max(0.0, 1 - u ** 2 - (y / ry) ** 2))
    def rozciag(Q): Q = Q.copy(); u = np.clip(Q[:, 0] / rx, -1, 1); Q[:, 0] = rx * np.sign(u) * np.abs(u) ** (1 / kp); return Q
    kepa = sorted(P('kepa'), key=lambda q: -q[1])   # od tyłu
    baz = []
    for q in kepa:
        fx, y, hw, dw, rot, poch = (list(q) + [0, 0, 0])[:6]
        nad = q[6] if len(q) > 6 else {}   # 7. pole: nadpisania dla tego owocnika (np. młody, kulisty kapelusz muchomora)
        stare = {k: WAR[k] for k in nad if k in WAR}; WAR.update(nad)
        x = fx * Wk; H = hw * HG; D = (dw or w('D')) * H; T = w('T') * D * w('T_mn')
        zb = z_mchu(x, y) - 0.25 - w('dz')   # dz (j.): owocnik głębiej w mchu (kurki: boczne i małe toną w kopczyku)
        Hs = H - T + T * PROFILE[s('profil')][1][-1][1]   # spód kapelusza przy trzonie (kapelusz od z0 = H − T do H)
        rt = w('trz_g') * D / 2
        trzon(ZT, rng, x, y, zb, Hs, D, rot, poch, zakop=max(0.2, zb))
        z0 = Hs - T * PROFILE[s('profil')][1][-1][1]
        b = math.radians(poch)
        if w('wyg'):   # wygięty trzon (wilgotnica 21.11): kapelusz na przesuniętym szczycie łuku (ten sam obrót co trzon)
            a_ = math.radians(rot); ox = w('wyg') * Hs
            px_, py_ = ox * math.cos(a_), ox * math.sin(a_)
            kapelusz(ZK, ZD, rng, x + px_ * math.cos(b) + z0 * math.sin(b), y + py_, zb - px_ * math.sin(b) + z0 * math.cos(b), D / 2, T, rt, rot, poch)
        else:
            kapelusz(ZK, ZD, rng, x + z0 * math.sin(b), y, zb + z0 * math.cos(b), D / 2, T, rt, rot, poch)
        for k in nad: WAR.pop(k, None)
        WAR.update(stare)
        baz.append((x, y, zb, D))
    # kopczyk mchu
    V, F = kula(0, 0, 0, rx - 0.3, ry - 0.3, rz - 0.25); V[:, 2] = np.maximum(V[:, 2], 0.0); V = rozciag(V)
    ZW.dodaj(V, F, np.tile(rgb(s('m_wnetrze')), (len(V), 1)))
    pole = math.pi * rx * ry * 1.2
    P_, N = elipsoida_pkt(rng, 0, 0, 0, rx, ry, rz, int(pole * w('m_gest') / 10)); P_e = P_; P_ = rozciag(P_)
    if w('m_rown') > 0:   # 21.11 czernidłak: rozciąg |u|^(1/kp) przerzedza igiełki przy x≈0 (ciemna szczerba na środku przodu kopczyka); część igiełek bez rozciągu, z na powierzchni kopczyka
        sel = rng.uniform(0, 1, len(P_)) < w('m_rown'); P_[sel, 0] = P_e[sel, 0]
        P_[sel, 2] = [z_mchu(x, y) for x, y in P_[sel, :2]]
    igielki(ZM, rng, P_, N, np.clip(P_[:, 2] / rz, 0, 1) * 0.7 + 0.3)
    # kępki przy nasadach (z przodu trzonów), żeby mech zachodził na trzony jak na wzorze
    for i in range(int(w('m_kepki'))):
        x, y, zb, D = baz[i % len(baz)]
        cx = x + rng.uniform(-0.6, 0.6) * D * 0.4; cy = y - D * 0.25 - rng.uniform(0, 0.8); r = rng.uniform(0.8, 1.6); h = rng.uniform(0.7, 1.3)
        z0 = z_mchu(cx, cy) - h * 0.5
        P_, N = elipsoida_pkt(rng, cx, cy, z0, r, r * 0.8, h, int(math.pi * r * r * w('m_gest') / 10 * 1.3))
        igielki(ZM, rng, P_, N, np.clip((P_[:, 2] - z0) / h, 0, 1) * 0.6 + 0.4)
    ns = int(w('sciolka'))
    if ns:   # ściółka u podstawy kopczyka (wzór: jasny pas liści i ziemi na dolnym brzegu): płaskie listki-trójkąty wokół obwodu
        ph = rng.uniform(0, 2 * math.pi, ns); rf = rng.uniform(0.9, 1.06, ns)
        c = np.stack([rx * np.cos(ph) * rf, ry * np.sin(ph) * rf, rng.uniform(0, 0.35, ns) * rz], 1); c = rozciag(c)
        c[:, 0] = np.clip(c[:, 0], -rx * 1.03, rx * 1.03)
        sr = w('sciolka_r') * rng.uniform(0.5, 1.4, ns); a0 = rng.uniform(0, 2 * math.pi, ns)
        V = np.concatenate([c + np.stack([np.cos(a0 + k * 2.1) * sr, np.sin(a0 + k * 2.1) * sr * 0.6, np.sin(a0 * 3 + k) * sr * 0.5], 1) for k in range(3)], 0)
        V = V.reshape(3, ns, 3).transpose(1, 0, 2).reshape(-1, 3)
        pal = np.array([rgb(h) for h in P('k_sciolka')]); kc = pal[rng.integers(0, len(pal), ns)] * rng.uniform(0.8, 1.15, (ns, 1))
        ZD.dodaj(V, np.arange(ns * 3).reshape(-1, 3), np.repeat(kc, 3, axis=0))
    return ZK, ZT, ZM, ZW, ZD


def mat(nazwa, szorst, przeswit=0.0, spec=0.3, sheen=0.0):
    m = bpy.data.materials.new(nazwa)
    if not m.node_tree: m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = szorst; b.inputs['Specular IOR Level'].default_value = spec
    if sheen > 0:   # meszek / włókna: jaśniejszy brzeg pod ostrym kątem (zamszowy kapelusz, włóknisty trzon jak na wzorze)
        b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Sheen Roughness'].default_value = 0.4; b.inputs['Sheen Tint'].default_value = (1.0, 0.92, 0.75, 1.0)
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'kol'; nt.links.new(at.outputs['Color'], b.inputs['Base Color'])
    if przeswit > 0:
        tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); nt.links.new(at.outputs['Color'], tr.inputs['Color'])
        mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = przeswit
        nt.links.new(b.outputs['BSDF'], mx.inputs[1]); nt.links.new(tr.outputs['BSDF'], mx.inputs[2])
        nt.links.new(mx.outputs['Shader'], nt.nodes['Material Output'].inputs['Surface'])
    return m


def siatka(nazwa, Z, m, gladko=False):
    if not Z.V: return np.zeros((0, 3))
    V, F, C = Z.gotowe(); me = bpy.data.meshes.new(nazwa); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel())
    me.loops.add(len(F) * 3); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, len(F) * 3, 3, dtype=np.int32)); me.update(); me.validate()
    if gladko: me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.update()
    at = me.attributes.new('kol', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.hstack([np.clip(C, 0, 1), np.ones((len(C), 1))]).astype(np.float32).ravel())
    o = bpy.data.objects.new(nazwa, me); bpy.context.scene.collection.objects.link(o); o.data.materials.append(m); return V


def rzut(pts, sc):
    cam = sc.camera; M = np.array(cam.matrix_world.inverted()); Pp = np.hstack([pts, np.ones((len(pts), 1))]) @ M.T
    f = cam.data.lens / cam.data.sensor_width; rx, ry = sc.render.resolution_x, sc.render.resolution_y
    return (Pp[:, 0] / -Pp[:, 2]) * f * rx + rx / 2, ry / 2 - (Pp[:, 1] / -Pp[:, 2]) * f * rx


def main1():
    t0 = time.time(); A.samples = int(w('probki'))
    ST.scena(A); sc = bpy.context.scene; sc.cycles.filter_width = w('filtr'); sc.cycles.use_denoising = w('odszum') > 0
    sc.cycles.samples = 16 if A.szybko else int(w('probki'))
    ZK, ZT, ZM, ZW, ZD = buduj()
    pts = np.concatenate([siatka('kapelusze', ZK, mat('kapelusz', w('polysk'), spec=w('k_spec'), sheen=w('k_sheen')), True), siatka('trzony', ZT, mat('trzon', 0.7, spec=0.25, sheen=w('t_sheen')), True),
                          siatka('mech', ZM, mat('mech', 0.75, 0.15)), siatka('mech_wnetrze', ZW, mat('mech_wn', 0.9), True),
                          siatka('dodatki', ZD, mat('dodatki', 0.6), True)])
    ST.swiatla(w('sw')); sc.world.node_tree.nodes['Background'].inputs[1].default_value = w('nieb'); sc.view_settings.exposure = w('eks')
    u = math.radians(w('el')); vv = pts[:, 1] * math.sin(u) + pts[:, 2] * math.cos(u)
    x0, x1 = pts[:, 0].min(), pts[:, 0].max(); z0, z1 = vv.min(), vv.max(); W_, H_ = (x1 - x0) * 1.06, (z1 - z0) * 1.06; zc = (z0 + z1) / 2
    A.cel = 1000; ST._kamera(((x0 + x1) / 2, 0, zc / math.cos(u)), (0, math.cos(u), -math.sin(u)), W_, H_, 1.0, A, ogniskowa=w('ogn'))
    bpy.context.view_layer.update(); x, y = rzut(pts, sc)
    sc.render.resolution_x = int(round((x.max() - x.min()) + 16)); sc.render.resolution_y = int(round((y.max() - y.min()) + 16))
    bpy.context.view_layer.update(); x, y = rzut(pts, sc)
    k = (w('ay_z') + 10) / (y.max() - y.min() + 8)
    sc.render.resolution_x = int(round(sc.render.resolution_x * k)); sc.render.resolution_y = int(round(sc.render.resolution_y * k))
    out = os.path.join(A.out, 'r_' + s('gat') + '.png'); sc.render.filepath = out; bpy.ops.render.render(write_still=True)
    kor = P('korekta')
    if kor:  # korekta tonu po renderze (korekta_grzyb.py, systemowy python3 z PIL)
        import subprocess, shutil
        subprocess.run([shutil.which('python3') or 'python3', '-I', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'korekta_grzyb.py'), out] + [str(v) for v in kor], check=True)
    im = bpy.data.images.load(out); Wd, Hd = im.size; px = np.empty(Wd * Hd * 4, np.float32); im.pixels.foreach_get(px)
    a = px.reshape(Hd, Wd, 4)[::-1, :, 3] > 0.5; bpy.data.images.remove(im)
    ys, xs = np.nonzero(a); ay = float(ys.max()) + 1.0; pas = 3 * ay / w('ay_maly'); ax = float(np.median(xs[ys >= ys.max() - pas]))
    pxu = 2.0; meta = {'px': round(pxu * ay / w('ay_maly'), 4), 'px0': pxu, 'ax': round(ax, 2), 'ay': round(ay, 2), 'w': Wd, 'h': Hd}
    json.dump(meta, open(os.path.join(A.out, 'r_' + s('gat') + '.json'), 'w'))
    print('RENDER', s('gat'), meta, f'CZAS {time.time() - t0:.1f} s')


def ustaw(wr):
    WAR.clear()
    if wr.strip().startswith('{'): WAR.update({k: v for k, v in json.loads(wr).items() if not k.startswith('_')})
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
    ustaw(A.wariant); main1()
    if A.wariant: open(os.path.join(A.out, 'wariant.txt'), 'w').write(A.wariant + '\n')   # Actions (render.yml) szuka wariant.txt z kluczem


main()
