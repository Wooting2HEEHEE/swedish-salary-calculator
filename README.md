# Swedish Salary Calculator (Löneapp)

A desktop app for calculating gross pay for Swedish shift workers. Enter your schedule, hourly rate, and breaks — the app computes base pay, OB (unsocial hours) supplements, and semesterersättning (holiday pay) minute by minute.

Built for two real-world employers with different collective agreement rules:

| Employer | Role | Agreement |
|----------|------|-----------|
| **NAKD** | Lagermedarbetare (warehouse worker) | Handels kollektivavtal |
| **Oatly** | Maskinoperatör inom mejeri (dairy machine operator) | Mejeriavtalet |

> **Disclaimer:** This is a personal tool for estimating pay. Always verify against your payslip and current collective agreement. Rules and rates may change.

---

## Features

- **Two employer profiles** — switch between NAKD and Oatly; each uses its own OB and SEM rules
- **Minute-level calculation** — handles overnight shifts (e.g. 22:30–06:45), day transitions, and unpaid breaks
- **Shift types** — Arbete, Semester, Sjuk, VAB
- **Red days** — checkbox for public holidays with correct OB handling per employer
- **Break management** — add breaks with correct date handling for night shifts
- **Save & load schedules** — export/import JSON schemas in `scheman/`
- **Session persistence** — work is auto-saved locally (`session.json`, not committed to git)
- **Detailed breakdown** — per-shift pay split (base, OB, SEM, overnight premium)
- **Employer summary** — totals grouped by NAKD vs Oatly
- **CSV export** — export your schedule and pay data
- **Copy summary** — copy totals to clipboard
- **Built-in tests** — verify calculation logic from the GUI or command line

---

## Employer rules

### NAKD (Handels — lagermedarbetare)

Uses **percentage-based OB** on top of your hourly rate:

| Period | OB |
|--------|-----|
| Mon 00:00–06:00 | +70% |
| Mon–Fri 06:00–07:00 | +40% |
| Mon–Fri 18:00–23:00 | +40% |
| Mon–Fri 23:00–06:00 | +70% |
| Sat 00:00–06:00 | +70% |
| Sat 06:00–23:00 | +40% |
| Sat 23:00–00:00 | +70% |
| Sun 00:00–24:00 | +100% |
| Red days | +100% |

- **SEM:** 12% of base pay
- **Sick pay:** 80% of hourly rate (configurable in GUI)

### Oatly (Mejeri — maskinoperatör)

Uses **flat-rate OB in SEK/hour** plus a shift premium:

| Day | Time | OB (kr/h) |
|-----|------|-----------|
| Monday | 18:00–24:00, 00:00–06:00 | 105.50 |
| Tue–Fri | 18:00–24:00, 00:00–06:00 | 40.30 |
| Saturday | 00:00–18:00 | 61.65 |
| Saturday | 18:00–24:00 | 105.50 |
| Sunday / red days | 00:00–24:00 | 105.50 |

- **Shift premium:** +13.96% of base pay on all shifts
- **SEM:** 12.5% of base pay
- Overnight shifts crossing midnight use the correct weekday band per minute

---

## Getting started

### Requirements

- Python 3.10+
- Windows (primary target; tkinter-based GUI)

### Install

```bash
git clone https://github.com/Wooting2HEEHEE/swedish-salary-calculator.git
cd swedish-salary-calculator
pip install -r requirements.txt
```

### Run

```bash
python pylon.py
```

### Build executable (optional)

```bash
pip install pyinstaller
pyinstaller OATNAKD.spec
```

Or use the included batch scripts: `MAKE_EXE.bat`, `build_salarycalc.bat`.

---

## How to use

1. **Pick employer** — NAKD or Oatly in the dropdown
2. **Enter shift** — date, day, start/end time, hourly rate, type
3. **Add breaks** — unpaid break periods (important for night shifts; use "Nästa dag" for breaks after midnight)
4. **Add shift** — repeat for your full schedule
5. **Review** — check totals, open "Visa detaljer" or "Företag" for breakdowns
6. **Save** — use Spara/Öppna to store schedules as JSON in `scheman/`

### Programmatic use

```python
from pylon import calculate_shift

shift = {
    "date": "2025-10-07",
    "day": "Tisdag",
    "start": "18:00",
    "end": "23:00",
    "hourly": 168.0,
    "type": "Arbete",
    "breaks": [],
    "is_red": False,
    "employer": "NAKD",
}

total, ob, sem = calculate_shift(shift)
print(f"Brutto: {total} kr, OB: {ob} kr, SEM: {sem} kr")
```

Employer rules live in `employer_rules.py`; NAKD OB percentages are in `pylon.py` (`OB_RULES`).

---

## Project structure

```
├── pylon.py              # Main GUI app and calculation engine
├── employer_rules.py     # Oatly & NAKD employer-specific rules
├── test_calculations.py  # Manual calculation tests
├── tests/                # Pytest unit tests
├── scheman/              # Saved schedules (local, gitignored)
├── requirements.txt
└── *.spec                # PyInstaller build configs
```

---

## Testing

```bash
python test_calculations.py
pytest tests/ -v
```

Or click **Testa** in the app GUI.

---

## License

Personal project — use at your own risk. Not affiliated with NAKD, Oatly, or Handels.
