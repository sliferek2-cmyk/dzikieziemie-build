# Dzikie Ziemie — interfejs walki w Win64

25 grudnia 2026 · Unreal Engine 5.9 · Win64 Development · DirectX 11

[Próba przed poprawką](https://github.com/sliferek2-cmyk/dzikieziemie-build/actions/runs/51826554407) pokazała, że podczas pojedynku z ostatnim strażnikiem ostrzeżenie o ataku przykrywało zdrowie celu. Komunikaty o łupach wchodziły na pasek przedmiotów. Atlas czcionki zastępował znaki kierunku i mnożenia pytajnikami.

[Poprawka i kompilacja](https://github.com/sliferek2-cmyk/dzikieziemie-build/actions/runs/51827201903) rozdziela nazwę celu, zdrowie i ostrzeżenie. Trzy komunikaty o pancerzu układają się nad podpowiedziami. Kierunek ciosu jest podany słownie, a panel swobodnej gry mieści się obok wskazówek mapy. Logika obrażeń, fizyka i format zapisów pozostały bez zmian.

## Sprawdzenie w spakowanej grze

[Powtórka po poprawce](https://github.com/sliferek2-cmyk/dzikieziemie-build/actions/runs/51829046013) korzystała z oddzielnych kopii testowych bez zapisów gracza.

- Dolina w 1280 × 720. Bohater pokonał trzech orków i zachował 86 HP. Przed poprawką i po niej zgadzały się wszystkie 6 trafień, 11 zdarzeń głosowych i cała ścieżka PCM. Zarejestrowano 239 klatek w 9,56 s przy stałym kroku 25 klatek/s. Dźwięk obejmuje głosy i uderzenia w pancerz.
- Mapa w 1600 × 900. Nowa gra i odczyt przeszły próby myszy, klawiatury oraz jednoczesnego wyświetlenia celu i tropu surowca.
- LAN. Dwa lokalne procesy połączyły się przez 127.0.0.1. Po powrocie gościa i ponownym uruchomieniu obu procesów gospodarz miał 10 PD i poziom 2, a gość 20 PD i poziom 3. Obie postacie zachowały rozwinięcia. Próba nie obejmowała dwóch komputerów.
- Przejazd. Po zejściu z konia gra przywróciła 1534 przypisania materiałów. Cztery maski, dwie grupy roślinności, 306 koron i zmiany wiatru przeszły kontrolę. Pojawiły się efekty deszczu, śniegu i wiatru. W dolnym pasku pozostały angielskie podpowiedzi jazdy i pogody w `SurvivalCharacter.cpp`.

### Dziewięć prób na arenie

Każdy wiersz odpowiada jednej próbie przy stałym kroku 60 klatek/s. Broń określa ostatnie trafienie. Licznik kontaktów z przeszkodą obejmuje wiele kroków fizyki. Odległość mierzy zmianę położenia bloku na płaszczyźnie około 2,3 s od rozpoczęcia upadku.

| Próba | Cel | Broń | Przeszkoda | Klatka trafienia | Kontakty | Przesunięcie |
|---:|---|---|---|---:|---:|---:|
| 0 | Pająk | Miecz | Pochylnia | 372 | 890 | stała |
| 1 | Wilkołak | Miecz | Pochylnia | 318 | 1572 | stała |
| 2 | Rogaty demon | Miecz | Schody | 535 | 1462 | stała |
| 3 | Widmo | Miecz | Ściana | 445 | 105 | stała |
| 4 | Wilkołak | Łuk | Pochylnia | 350 | 1592 | stała |
| 5 | Rogaty demon | Łuk | Schody | 574 | 2234 | stała |
| 6 | Widmo | Łuk | Ściana | 484 | 242 | stała |
| 7 | Rogaty demon | Łuk | 8 kg | 574 | 17 | 171,62 cm |
| 8 | Rogaty demon | Łuk | 120 kg | 574 | 301 | 18,74 cm |

### Materiał z gry

W artefaktach GitHub Actions ustawiono 7 dni przechowywania. Materiał pochodzi z uruchomionej gry sterowanej przez skrypt testowy. Stały krok symulacji nie mierzy wydajności komputera.

- `DZ-valley` zawiera klatki z gry i `OrcVoices.pcm` w formacie stereo S16LE 48 kHz. Porównaj `valley00000.jpg` dla licznika, `valley00066.jpg` dla łupu oraz `valley00193.jpg` dla ostrzeżenia przy 20 HP celu.
- `DZ-arena` i `DZ-arena1` zawierają 594 klatki w 960 × 540. W każdym przypadku zapisano co trzecią klatkę. Odtwarzaj z szybkością 20 klatek/s. Próby 7 i 8 dotyczą ruchomych bloków.
- `DZ-ride` zawiera cztery kadry przejazdu i wybrane zdarzenia. `DZ-lan` zawiera ekrany gospodarza. `DZ-Mapa-Win64` w zadaniu kompilacji zawiera sześć widoków mapy.

## Źródła i testy

- Baza lokalna po FieldMouse `b6dd79179bcf4c890f8e1223903f9139d332a9bd`.
- Kompilacja w repozytorium testowym `603fdf2a4531361de80c9c97bd8058ad1402fa9e`.
- SHA-256 zbiorczej poprawki [01-Mapa-po-FieldMouse.patch](01-Mapa-po-FieldMouse.patch) wynosi `785dbd7bcec97cdbccd91302176cf4a4723410590e6e0d2427915a7b178acbec`.
- SHA-256 właściwego pliku gry Win64 wynosi `8cc3b634ebd2fbadf5b9283e1f4fccac44b3a42d33a749d16be81ce2bee6cc53`.
- Testy spakowanej gry uruchomiono z rewizji `6d700cc5e6a9544c9d01fe5c1725a7fd954bbaf9`. Skrypt sprawdza konkretny lokalny katalog kompilacji, sumy raportu, poprawki i walidatora. Kolejna kompilacja wymaga wskazania własnych sprawdzonych danych oraz odświeżenia sumy skryptu w zadaniu testowym.
- Lokalnie przeszły 62 programy C++ i 28 testów Pythona w `tests/portable`. Dwa z nich korzystały z wpisów przejazdu wybranych z logu po sprawdzeniu błędów silnika. Przeszły też testy integracji bohatera, rejestru interfejsu oraz cztery testy skryptu runnera.
- W katalogu repozytorium budowania polecenie `python -B tests/CombatHUD.py KATALOG_ZRODEL` sprawdza znaki komunikatów i 112 wariantów położenia panelu. Wskaż zaufane źródła z nałożoną poprawką. Test wymaga g++ z C++20 i UBSan. Sprawdza współrzędne na zastępczym płótnie. Właściwe kadry Win64 są w artefaktach powyżej.

Wynik pozostaje na gałęzi testowej. Instalacja gracza, wydanie stabilne i kanał aktualizacji pozostały bez zmian.
