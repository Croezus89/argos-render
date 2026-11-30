# argos-render

Narzędzia renderu Argos Studios i maszyny GitHub Actions do pracy studia: rendery, testy i przeglądarki. Uruchamianie tylko ręczne.

- `narzedzia/`: narzędzia renderu Argos Studios (skrypty generatorów Blendera, pliki parametrów i tekstury CC0 ze
  źródłami w `narzedzia/ZRODLA.md`). Trafiają tu tylko pliki z listy dozwolonych, kopiowane skryptem z kontrolą treści;
  `narzedzia/LISTA.txt` to spis plików z hashami.
- `render.yml`: rendery Blendera na wielu maszynach naraz kodem z `narzedzia/`; obrazki wracają od razu do repo prywatnego.
- `testy.yml`: testy logiki na wielu maszynach naraz (w logu tylko nazwy testów i OK/BŁĄD).
- `safari.yml`: prawdziwe Safari na Macu i Safari w symulatorze iPhone'a (w logu tylko wersje i liczby).

Wszystkie prawa zastrzeżone (bez licencji open source: kod można czytać, ale nie wolno go kopiować ani używać bez zgody).
Tekstury mają licencję CC0 (Poly Haven).
