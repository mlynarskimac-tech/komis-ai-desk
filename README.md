# Skrzynka zapytań komisu (komis-ai-desk)

REST API dla komisu samochodowego, w którym **AI porządkuje zapytania klientów**:
przypisuje kategorię, ustala priorytet i przygotowuje szkic odpowiedzi po polsku.

## 1. Opis: problem i rozwiązanie

**Problem.** Komis dostaje dziesiątki zapytań dziennie z wielu kanałów: formularz na
stronie, e-mail, mobile.de, Otomoto, telefon. „Czy auto jest dostępne?”, „Jaka jest
historia serwisowa?”, „Czy weźmiecie moje auto w rozliczeniu?”. Wiadomość od klienta,
który „przyjedzie jutro z gotówką”, ginie między pytaniami o godziny otwarcia.

**Rozwiązanie.** Wszystkie zapytania trafiają do jednej skrzynki (API). Dla każdego
zapytania AI:

- przypisuje **kategorię**: `dostepnosc`, `jazda_probna`, `cena_negocjacje`,
  `rozliczenie_zamiana`, `finansowanie`, `dokumenty_historia`, `reklamacja`, `inne`,
- ustala **priorytet**: `niski` / `sredni` / `wysoki`,
- pisze **szkic odpowiedzi**, który pracownik zatwierdza lub poprawia.

Pracownik filtruje skrzynkę, np. „pokaż nowe zapytania o wysokim priorytecie”, i
zaczyna od najważniejszych.

## 2. Funkcje i technologie

| Obszar | Co jest w projekcie |
|---|---|
| API | Django + Django REST Framework, pełny CRUD dla aut i zapytań (ViewSety + router) |
| Baza | SQLite, modele `Vehicle` i `Inquiry` (relacja ForeignKey), migracje |
| Bezpieczeństwo | Logowanie tokenem JWT (`djangorestframework-simplejwt`), dostęp tylko dla zalogowanych, usuwanie tylko dla admina, sekrety w `.env` |
| Walidacja | VIN: dokładnie 17 znaków, bez liter I, O, Q (wpisany małymi literami jest zamieniany na wielkie) |
| AI | Anthropic Claude ze **structured output**: odpowiedź modelu walidowana schematem Pydantic, przy błędzie bezpieczny fallback |
| Tryb bez klucza | Atrapa `FakeLLM` (słowa kluczowe PL/DE), aplikacja działa w pełni bez klucza API |
| Filtrowanie | `?status=`, `?category=`, `?priority=`, `?channel=`, `?vehicle=` (django-filter) |
| Dokumentacja API | Swagger UI pod `/api/docs/` (drf-spectacular) |
| Testy | pytest + pytest-django, testy logiki i API, bez wywołań prawdziwego modelu |
| Jakość | Ruff (lint + formatowanie) |

Struktura projektu:

```
komis-ai-desk/
├── config/                 # ustawienia Django i główne adresy URL
├── desk/                   # aplikacja: skrzynka zapytań
│   ├── models.py           # Vehicle, Inquiry (+ walidacja VIN)
│   ├── serializers.py      # JSON <-> modele
│   ├── views.py            # ViewSety + akcja analyze
│   ├── permissions.py      # usuwać może tylko admin
│   ├── ai/
│   │   ├── schemas.py      # schemat Pydantic odpowiedzi AI + fallback
│   │   ├── llm.py          # AnthropicLLM (Claude), FakeLLM (atrapa), get_llm()
│   │   └── service.py      # walidacja + fallback: API nigdy się nie wywraca
│   ├── management/commands/seed_demo.py   # dane demo
│   └── tests/              # testy pytest
├── docs/                   # zrzuty ekranu
├── .env.example            # wzór pliku z sekretami
├── requirements.txt
└── pyproject.toml          # konfiguracja Ruff i pytest
```

## 3. Uruchomienie krok po kroku (Windows, Git Bash)

Potrzebujesz: **Python 3.12 lub nowszy** i **Git**. Klucz API nie jest potrzebny.

```bash
# 1. Pobierz projekt i wejdź do folderu
git clone <adres-repozytorium> komis-ai-desk
cd komis-ai-desk

# 2. Utwórz i włącz środowisko wirtualne
python -m venv .venv
source .venv/Scripts/activate

# 3. Zainstaluj biblioteki
pip install -r requirements.txt

# 4. Utwórz plik z sekretami na podstawie wzoru
cp .env.example .env

# 5. Utwórz bazę danych i wgraj dane demo
python manage.py migrate
python manage.py seed_demo

# 6. Uruchom serwer
python manage.py runserver
```

Serwer działa pod adresem http://127.0.0.1:8000/. Przydatne adresy:

- http://127.0.0.1:8000/api/docs/ – Swagger (dokumentacja i testowanie API w przeglądarce),
- http://127.0.0.1:8000/admin/ – panel administratora.

**Konta demo** (tworzy je `seed_demo`, tylko do pracy lokalnej):

| Login | Hasło | Rola |
|---|---|---|
| `pracownik` | `Pracownik123!` | pracownik: przegląda, dodaje, edytuje, uruchamia AI |
| `admin` | `Admin123!` | administrator: dodatkowo usuwa i ma dostęp do `/admin/` |

> Jeśli w Git Bash polskie znaki wyświetlają się jako krzaczki, wpisz raz
> `export PYTHONUTF8=1` przed komendami `python`.

## 4. Token i przykładowe wywołania API (curl)

Wszystkie poniższe komendy uruchamiasz w **drugim** oknie Git Bash (w pierwszym działa
serwer), w folderze projektu z włączonym `.venv`.

### Pobranie tokenu JWT

```bash
curl -s -X POST http://127.0.0.1:8000/api/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "pracownik", "password": "Pracownik123!"}'
```

Odpowiedź zawiera dwa tokeny: `access` (ważny 30 minut, dołączasz go do zapytań) i
`refresh` (ważny 1 dzień, służy do pobrania nowego `access`). Wygodnie jest zapisać
token w zmiennej:

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/api/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "pracownik", "password": "Pracownik123!"}' \
  | python -c "import sys, json; print(json.load(sys.stdin)['access'])")
```

Odświeżenie tokenu: `POST /api/token/refresh/` z treścią `{"refresh": "<token refresh>"}`.

### Lista zapytań i filtrowanie

```bash
# wszystkie zapytania (najnowsze na górze)
curl -s http://127.0.0.1:8000/api/inquiries/ -H "Authorization: Bearer $TOKEN"

# tylko nowe, o wysokim priorytecie
curl -s "http://127.0.0.1:8000/api/inquiries/?status=nowe&priority=wysoki" \
  -H "Authorization: Bearer $TOKEN"

# zapytania z kategorii "finansowanie"
curl -s "http://127.0.0.1:8000/api/inquiries/?category=finansowanie" \
  -H "Authorization: Bearer $TOKEN"
```

### Analiza zapytania przez AI

```bash
curl -s -X POST http://127.0.0.1:8000/api/inquiries/7/analyze/ \
  -H "Authorization: Bearer $TOKEN"
```

Przykładowa odpowiedź (tryb atrapy):

```json
{
    "id": 7,
    "customer_name": "Marek",
    "contact": "marek.w@example.com",
    "channel": "email",
    "content": "Przyjadę jutro z gotówką po BMW X5, proszę go dla mnie zatrzymać!",
    "vehicle": 1,
    "vehicle_name": "BMW X5 xDrive30d (2021)",
    "category": "dostepnosc",
    "priority": "wysoki",
    "ai_reply_draft": "Dzień dobry,\nDziękujemy za zainteresowanie. Samochód BMW X5 xDrive30d (2021) jest dostępny. Chętnie odpowiemy na dodatkowe pytania i umówimy oględziny.\n\nPozdrawiamy,\nZespół komisu",
    "status": "nowe",
    "created_at": "2026-12-14T09:37:46.381682+01:00",
    "updated_at": "2026-12-14T09:41:21.259449+01:00",
    "ai_fallback": false
}
```

`ai_fallback: true` oznacza, że AI zawiodło (błąd sieci, zła odpowiedź modelu) i
zapisano bezpieczne wartości: kategoria `inne`, priorytet `sredni`, pusty szkic.
API nie zwraca wtedy błędu 500.

### Nowe zapytanie, poprawka szkicu, zamknięcie

```bash
# dodanie zapytania
curl -s -X POST http://127.0.0.1:8000/api/inquiries/ \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"customer_name": "Ola", "contact": "ola@example.com", "channel": "formularz",
       "content": "Czy Audi A6 ma historię serwisową?", "vehicle": 3}'

# pracownik poprawia szkic AI i zmienia status
curl -s -X PATCH http://127.0.0.1:8000/api/inquiries/13/ \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"ai_reply_draft": "Dzień dobry, tak, auto ma pełną historię w ASO.", "status": "zamkniete"}'
```

### Auta

```bash
# lista dostępnych aut
curl -s "http://127.0.0.1:8000/api/vehicles/?status=dostepne" -H "Authorization: Bearer $TOKEN"

# zła walidacja VIN -> 400
curl -s -X POST http://127.0.0.1:8000/api/vehicles/ \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"make": "Audi", "model": "Q7", "year": 2021, "mileage_km": 90000,
       "price_pln": "199000", "vin": "ABC123"}'
# {"vin":["VIN musi mieć dokładnie 17 znaków: cyfry i wielkie litery bez I, O, Q."]}
```

### Uprawnienia

| Sytuacja | Wynik |
|---|---|
| zapytanie bez tokenu | `401` – `{"detail": "Nie podano danych uwierzytelniających."}` |
| `pracownik` usuwa auto lub zapytanie (`DELETE`) | `403` – `{"detail": "Usuwać może tylko administrator."}` |
| `admin` usuwa auto lub zapytanie | `204` |

### Wszystkie endpointy

| Metoda | Adres | Opis |
|---|---|---|
| POST | `/api/token/` | logowanie, zwraca `access` i `refresh` |
| POST | `/api/token/refresh/` | nowy token `access` |
| GET, POST | `/api/vehicles/` | lista aut / dodanie auta |
| GET, PUT, PATCH, DELETE | `/api/vehicles/{id}/` | szczegóły / edycja / usunięcie (admin) |
| GET, POST | `/api/inquiries/` | lista zapytań (z filtrami) / dodanie |
| GET, PUT, PATCH, DELETE | `/api/inquiries/{id}/` | szczegóły / edycja / usunięcie (admin) |
| POST | `/api/inquiries/{id}/analyze/` | analiza AI: kategoria, priorytet, szkic |
| GET | `/api/docs/` | Swagger UI |

## 5. Tryb AI: atrapa czy prawdziwy model

Aplikacja sama wybiera tryb na podstawie pliku `.env`:

| `ANTHROPIC_API_KEY` w `.env` | Tryb | Jak działa |
|---|---|---|
| pusty (domyślnie) | **atrapa `FakeLLM`** | kategoria i priorytet ze słów kluczowych (PL i DE), szkic z szablonów; bez internetu i bez kosztów |
| wpisany klucz | **Claude (Anthropic)** | model czyta zapytanie i dane auta (cena, przebieg, status) i zwraca JSON zgodny ze schematem Pydantic |

Jak włączyć prawdziwy model:

1. Załóż konto na https://platform.claude.com/ i utwórz klucz API.
2. Wpisz go w pliku `.env`:
   ```
   ANTHROPIC_API_KEY=sk-ant-...twoj-klucz...
   ANTHROPIC_MODEL=claude-opus-5-5
   ```
3. Uruchom serwer ponownie (`Ctrl+C`, potem `python manage.py runserver`).

Jak to działa w kodzie (`desk/ai/`):

- `schemas.py` – schemat `InquiryAnalysis` (Pydantic): `category`, `priority`, `reply_draft`
  z listą dozwolonych wartości.
- `llm.py` – `AnthropicLLM` wywołuje `client.messages.parse(output_format=InquiryAnalysis)`:
  SDK wysyła schemat do API (structured output) i zamienia odpowiedź na obiekt Pydantic.
- `service.py` – każdy wynik jest jeszcze raz walidowany. Wyjątek (sieć, timeout, zły klucz,
  odmowa modelu) albo dane spoza schematu = fallback (`inne` / `sredni` / pusty szkic).

Klucz jest czytany wyłącznie z `.env`, a `.env` jest w `.gitignore`, więc nie trafi do
repozytorium.

## 6. Testy i jakość kodu

```bash
pytest                  # uruchamia wszystkie testy
ruff check .            # lint: błędy i styl
ruff format --check .   # czy kod jest sformatowany
ruff format .           # automatyczne formatowanie
python manage.py check  # kontrola konfiguracji Django
```

Testy **nigdy nie łączą się z prawdziwym modelem**: w testach klucz API jest zawsze pusty,
a klient Claude dostaje „udawane” SDK (`MagicMock`). Testowane są m.in.:

- walidacja VIN (poprawny i 5 rodzajów błędnych),
- CRUD aut i zapytań, filtrowanie po statusie, kategorii i priorytecie,
- logowanie JWT, `401` bez tokenu, `403` przy usuwaniu przez pracownika,
- atrapa AI (10 przykładowych zapytań), wysłanie schematu Pydantic do SDK,
- endpoint `analyze`: ścieżka poprawna oraz fallback przy wyjątku i przy złych danych z modelu.

## 7. Demo (zrzuty ekranu)

Zrzuty ekranu znajdują się w folderze [`docs/`](docs/).

<!-- Wstaw własne zrzuty, np.:
![Swagger – lista endpointów](docs/swagger.png)
![Analiza zapytania przez AI](docs/analyze.png)
![Panel admina – zapytania](docs/admin.png)
-->

| Widok | Plik |
|---|---|
| Swagger: lista endpointów | `docs/swagger.png` |
| Wynik `POST /api/inquiries/{id}/analyze/` | `docs/analyze.png` |
| Panel admina: lista zapytań z filtrami | `docs/admin.png` |

![Swagger: lista endpointów](docs/swagger.png)

![Wynik analizy AI](docs/analyze.png)

![Panel admina](docs/admin.png)

## 8. Możliwe rozszerzenia

- **Redis + RQ (kolejka zadań w tle)** – analiza AI w tle zamiast w trakcie zapytania HTTP;
  automatyczna analiza każdego nowego zapytania od razu po jego dodaniu.
- **Function calling** – model sam sprawdza w bazie dostępność i cenę auta (narzędzie
  `sprawdz_dostepnosc(vin)`) zanim napisze odpowiedź, np. przy pytaniu o auto spoza ogłoszenia.
- **Docker** – `Dockerfile` i `docker-compose.yml` (aplikacja + Redis), uruchomienie jedną komendą.
- Import zapytań wprost z maili i portali (mobile.de, Otomoto), wysyłka zatwierdzonej odpowiedzi.

## 9. O autorze

Projekt końcowy kursu AI Python Engineer (infoShare Academy). Autor: Maciej,
od 15 lat w branży samochodów premium, w tym w handlu i imporcie aut z Niemiec,
Holandii i Belgii. Temat wynika z realnego problemu: komis dostaje dziesiątki zapytań
z różnych kanałów, a najważniejsze giną w tłumie.
