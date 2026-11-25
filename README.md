# AgriTrack CLI

A menu-driven Python program for a grain cooperative. The storekeeper records deliveries, sees which grain is about to spoil, and calculates a fair price. The admin also manages staff and base prices. Records are stored in PostgreSQL.

## MVC layout (beginner)

```
main.py                 -> starts the app
models/                 -> MODEL  (data + PostgreSQL)
  database.py
  user.py
  farmer.py
  crop.py
  price.py
views/                  -> VIEW   (what the user sees and types)
  menu_view.py
controllers/            -> CONTROLLER (connects menus to models)
  app_controller.py
```

| Part | File | Class | Owner |
| --- | --- | --- | --- |
| Model | `models/user.py` | `User` | Eden Niyiduhumugisha (`@neden-debug`) |
| Model | `models/farmer.py` | `Farmer` | Mireille Umutoni (`@mumutoni2-cyber`) |
| Model | `models/crop.py` | `CropBatch` | Dickson Mukunzi Ruyumbu (`@dmukunzi`) |
| Model | `models/price.py` | `CropPrice`, `PriceQuote` | Regis Ndizihiwe (`@rrexxxxxxxxx`) |
| Model | `models/database.py` | `Database` | Divine Ingabire (`@Divine-Ings`) |
| View | `views/menu_view.py` | `MenuView` | Hyguette Murinda Imfura (`@hyguette-alu`) |
| Controller | `controllers/app_controller.py` | `AgriTrackApp` | Hyguette Murinda Imfura (`@hyguette-alu`) |

Simple rule:

- **Model** saves and loads data.
- **View** prints menus and asks questions.
- **Controller** hears the menu number and calls the right model.

## Demo logins

| Username | Password | Role |
| --- | --- | --- |
| `admin` | `Admin#2026` | admin |
| `clerk` | `Clerk#2026` | storekeeper |

## Run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

If PostgreSQL needs a password, copy `.env.example` to `.env` and edit it. On presentation morning, reload the sample so the expiry flags match that day:

```bash
python -m models.database
```

Type `RESET`. After that, `BTH-1` is Jean Bosco's 500 kg of maize with 2 days left. Price it with transport `50` and margin `10` to get **330.00 RWF/kg** and **165,000.00 RWF**.

```
fair price per kg = (base cost + transport per kg) x (1 + margin / 100)
```

Days left are calculated in the `SELECT` at the top of `models/crop.py`. The formula is `PriceQuote.calculate` in `models/price.py`.
