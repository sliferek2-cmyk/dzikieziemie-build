# Dzikie Ziemie — wytyczne graficzne całego interfejsu

Wzorcem wizualnym wszystkich ekranów gry jest graficzne drzewko umiejętności „Księga Ocalałego”. Utrzymuj klimat mrocznego survivalu. Gracz ma rozpoznawać te same materiały, symbole i sygnały interakcji od pierwszego menu po rozgrywkę LAN.

## Materiały i światło

- Tło dużych paneli przypomina ciemny atrament (#0A1113). W głębi widać warstwy zamglonego lasu, chłodny księżyc i subtelną poświatę ognia. Zostaw spokojne, ciemne pole pod tekstem.
- Stosuj cienkie obramowania ze starego mosiądzu (#8E7048), przetarte złoto (#E0B065), jasny odcień kości dla tekstu i przygaszoną szarą zieleń dla informacji pomocniczych. Wartości sRGB pochodzą z grafiki atlasu. Kolory rysowane przez silnik dobieraj według stałych w SurvivalTreeView.h.
- Ikony mają wyraźny kontur ryciny i prostą sylwetkę czytelną w małej skali. Używaj medalionów, cienkich łączników i oszczędnych okuć. Unikaj neonów, plastikowych przycisków i dużych efektów zasłaniających grę.
- Georgia dla tytułów, nazw i krótkich opisów fabularnych. Segoe UI dla kosztów, liczb, skrótów i komunikatów. Zachowuj polskie znaki i rozróżniaj punkty postaci, pasywne i praktykę.

## Zachowanie elementów

| Stan | Sygnał |
| --- | --- |
| Dostępny | Zielona patyna, widoczny koszt i nazwa czynności |
| Wybrany lub pod kursorem | Jasny obrys, delikatna poświata, wskazanie i opis efektu |
| Poznany lub wyposażony | Złota krawędź i znacznik potwierdzenia |
| Zablokowany | Wygaszony metal i konkretna informacja, czego brakuje |
| Niebezpieczeństwo | Rdzawy akcent z ikoną ostrzeżenia i krótkim tekstem |

Najazd tylko pokazuje informacje. Kliknięcie wykonuje opisaną akcję. Klawiatura ma pokazywać ten sam stan i koszt. Po zakupie aktualizuj saldo i oznaczenie węzła. Nie opieraj informacji wyłącznie na kolorze.

## Zastosowanie

- Menu główne, tworzenie postaci, ustawienia, zapis i LAN korzystają ze wspólnej ramy, hierarchii nagłówków i stanów przycisków.
- Ekwipunek, rzemiosło, handel i budowanie używają rycin przedmiotów. Obok wyboru pokaż wymagania, efekt i koszt. Brakujące składniki wyróżnij także liczbą.
- Księga, mapa, zadania i dialogi mogą pokazać pełną ilustrację. Zachowaj czytelny podział na wybór, opis i pasek sterowania.
- HUD, pasek szybkiego dostępu i komunikaty w świecie korzystają z tych samych ikon oraz barw. Ogranicz powierzchnię paneli, zachowaj widoczność celu i przeciwników. Przy niskiej wytrzymałości lub zagrożeniu pokaż zwięzłe ostrzeżenie.

## Kontrola przed wydaniem

Porównaj zrzut z uruchomionej gry z drzewkiem. Sprawdź 1280×720, 1920×1080 i ekran panoramiczny, jasną i nocną scenę, długie polskie nazwy, trafianie kursorem po skalowaniu oraz obsługę klawiaturą. Przetestuj wszystkie stany z tabeli, również po wczytaniu i jako klient LAN.

Punkty odniesienia w projekcie Unreal to Tools/SkillArt.cs, SurvivalTreeView.h, SurvivalTreeChoice.h oraz SurvivalHUD.cpp. Projekt drzewka używa przestrzeni 1600×900. Pozycje rysowania i obszary kliknięć muszą korzystać z tego samego przeliczenia.
