## Mortgage Calculator (Streamlit)

A simple Streamlit app to estimate fixed-rate mortgage payments, amortization schedule, and totals with optional PMI, property taxes, insurance, and HOA.

### Features
- Monthly principal & interest (fixed-rate)
- Extra principal payments
- PMI until 80% LTV threshold
- Property tax (rate or fixed monthly), insurance, HOA
- Amortization table, charts, CSV download

### Requirements
- Python 3.9+

### Setup
```bash
python -m venv .venv
".venv\\Scripts\\activate"  # PowerShell on Windows
pip install -r requirements.txt
```

### Run
```bash
streamlit run app.py
```

Then open the local URL that Streamlit prints (typically http://localhost:8501).

### Notes
- This is an estimate only and not financial advice.
- PMI auto-stops when remaining balance reaches 80% LTV of original price.

