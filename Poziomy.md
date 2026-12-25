# Poziomy umiejętności w wersji testowej Win64

Każda z 60 umiejętności ma osobny licznik praktyki. Punkt postaci odblokowuje poziom 1. Praktyka nalicza się od odblokowania. Kolejne awanse są automatyczne i nie kosztują punktów postaci.

| Poziom | Praktyka od odblokowania | Żelazny chwyt |
|---|---:|---:|
| 1 | 0 | +4% |
| 2 | 10 | +5% |
| 3 | 30 | +6% |
| 4 | 60 | +7% |
| 5 | 100 | +8% |

Pokonanie wroga daje 10 punktów praktyki odblokowanym umiejętnościom siły. W próbie po wczytaniu gry Żelazny chwyt na poziomie 3 daje 6%, a Ciężar ostrza na poziomie 4 daje 7%. Łączna premia gałęzi wynosi 13% obrażeń w zwarciu.

W starszych obsługiwanych zapisach poznane umiejętności zaczynają na poziomie 1 z dotychczasową premią. Nowe formaty to v9 dla gry solo i v3 dla profili LAN.

## Testy

Kompilacja i próba Win64 z zapisem i wczytaniem postaci są dostępne w [GitHub Actions](https://github.com/sliferek2-cmyk/dzikieziemie-build/actions/runs/51834328794).

Po zastosowaniu 01-Mapa-po-FieldMouse.patch przed lokalnymi testami C++ wykonaj w katalogu źródeł gry polecenie `git apply /ścieżka/do/02-Test-zapisu-v9.patch`. Druga łatka zmienia wyłącznie world_test.cpp. Test sprawdza poprawny nagłówek v9 oraz odrzucenie wersji v10.
