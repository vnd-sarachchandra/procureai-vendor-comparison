# ProcureAI – Installation and Run Instructions

## 1. Prerequisites
- Windows 10 or later (or another OS with Python support)
- Python 3.10 or later
- Internet connection
- Google Gemini API key for quotation PDF extraction

## 2. Project structure
Keep the folders in this repository together. The application reads the sample vendor register from `../03_Sample_Data/vendor_registration.csv`.

## 3. Open a terminal
Open the `02_Source_Code` folder in File Explorer. Click the address bar, type `cmd`, and press Enter.

## 4. Create and activate a virtual environment
```bash
py -m venv .venv
.venv\\Scripts\\activate
```

On macOS/Linux:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

## 5. Install dependencies
```bash
pip install -r requirements.txt
```

## 6. Configure Gemini API
Create a file named `.env` in `02_Source_Code`, alongside `app.py`, with:
```env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
```
Replace the placeholder with your own valid key. **Never commit `.env` or share your API key.** The repository includes `.env.example` as a template.

## 7. Launch ProcureAI
From `02_Source_Code`, run:
```bash
streamlit run app.py
```
Open the local URL shown in the terminal, normally `http://localhost:8501`.

## 8. Sample data
The app loads `03_Sample_Data/vendor_registration.csv`. Five fictional supplier quotation PDFs are provided in the same folder for extraction tests.

## 9. Application features
- Gemini-powered supplier quotation PDF extraction
- Vendor registration and due-diligence review
- GST-aware landed-cost calculation
- Weighted vendor evaluation and eligibility checks
- Rules-based supplier recommendation
- Human approval and review recording
- SQLite approval history
- CSV report downloads

## 10. Important limitations and safeguards
- Review and validate all AI-extracted quotation information against the source PDF.
- Supplier details and quotations included here are fictional demonstration data.
- GST calculations use simplified assumptions and require invoice-level verification.
- Gemini does not authenticate GSTINs, bank accounts, supplier credentials or performance history.
- Final procurement decisions must be made by authorised human personnel.
- The SQLite database and downloadable CSV reports are generated locally when the application runs.
- Do not commit `.env`, API keys, live supplier records, confidential quotations or production approval data.
