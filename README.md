# AgriTrack CLI

A menu-driven Python program for a grain cooperative. The storekeeper records deliveries, sees which grain is about to spoil, and calculates a fair price. The admin also manages staff and base prices. Records are stored in PostgreSQL.

The program is six classes:

| File | Class | Owner |
| --- | --- | --- |
| `main.py` | `AgriTrackApp` | Hyguette Murinda Imfura (`@hyguette-alu`) |
| `user.py` | `User` | Eden Niyiduhumugisha (`@neden-debug`) |
| `farmer.py` | `Farmer` | Mireille Umutoni (`@mumutoni2-cyber`) |
| `crop.py` | `CropBatch` | Dickson Mukunzi Ruyumbu (`@dmukunzi`) |
| `price.py` | `CropPrice`, `PriceQuote` | Regis Ndizihiwe (`@rrexxxxxxxxx`) |
| `database.py` | `Database` | Divine Ingabire (`@Divine-Ings`) |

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
python database.py
```

Type `RESET`. After that, `BTH-1` is Jean Bosco's 500 kg of maize with 2 days left. Price it with transport `50` and margin `10` to get **330.00 RWF/kg** and **165,000.00 RWF**.

```
fair price per kg = (base cost + transport per kg) x (1 + margin / 100)
```

Days left are calculated in the `SELECT` at the top of `crop.py`. The formula is `PriceQuote.calculate` in `price.py`.

How the group chose this solution, and the order to push each file, is in [docs/SOLUTION.md](docs/SOLUTION.md).
