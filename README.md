# ProcureAI – AI-Assisted Vendor Comparison and Procurement Assistant

An AI-assisted procurement decision-support prototype built with **Python**, **Streamlit** and the **Google Gemini API**.

ProcureAI helps structure supplier quotation information, compare commercial terms, calculate GST-aware landed costs, evaluate vendors using weighted criteria, and record human review decisions.

> **Academic demonstration project.** Supplier names, registration records and quotation PDFs in this repository are fictional sample data. Do not use the demonstration results for an actual purchasing decision.

## Problem
Manual supplier quotation comparison requires buyers to review prices, freight, packing, GST, delivery schedules, payment terms and supplier credentials across multiple documents. This can be time-consuming and may lead to inconsistent comparisons.

## Key features
- Extract quotation fields from PDF files using Google Gemini
- Review and edit extracted information before evaluation
- Maintain a vendor register and due-diligence fields
- Calculate material value, taxable value, GST, invoice total and comparison cost
- Compare suppliers using a weighted 100-point evaluation model
- Apply technical, commercial and due-diligence eligibility gates
- Generate a rules-based recommendation for eligible suppliers
- Record human approval decisions in a local SQLite database
- Export evaluation and approval-history CSV files

## Evaluation framework

| Criterion | Weight |
|---|---:|
| Cost | 40 |
| Technical compliance | 20 |
| Delivery | 15 |
| Payment terms | 10 |
| Supplier risk | 15 |
| **Total** | **100** |

Technical compliance and due-diligence checks act as eligibility gates. Missing evidence is treated as pending rather than assumed satisfactory.

## Technology stack
- Python
- Streamlit
- Google Gemini API
- Pandas
- SQLite
- python-dotenv

## Repository structure
```text
procureai-vendor-comparison/
├── 01_Project_Documentation/
│   ├── PROJECT_OVERVIEW.md
│   ├── APPLICATION_REQUIREMENTS.md
│   └── RUN_INSTRUCTIONS.md
├── 02_Source_Code/
│   ├── app.py
│   ├── requirements.txt
│   └── .env.example
├── 03_Sample_Data/
│   ├── vendor_registration.csv
│   └── five sample quotation PDFs
└── 04_Screenshots/
    └── application demonstration screenshots
```

## Setup and execution
See [`01_Project_Documentation/RUN_INSTRUCTIONS.md`](01_Project_Documentation/RUN_INSTRUCTIONS.md) for prerequisites, environment setup, Gemini API configuration and launch instructions.

Quick start from `02_Source_Code`:
```bash
pip install -r requirements.txt
streamlit run app.py
```

A valid Gemini API key is required for PDF extraction. Configure it in a local `.env` file. **Never commit your API key or `.env` file.**

## Responsible use and limitations
- Gemini extracts information; it does not authenticate supplier documents.
- Verify all extracted quotation fields against the original PDF.
- Independently verify GSTIN, bank details, supplier credentials and performance history.
- GST and ITC treatment must be reviewed by Finance using the actual invoice and applicable facts.
- The application provides decision support only. It does not issue purchase orders or make autonomous procurement commitments.
- The SQLite database and downloadable reports are generated locally and are not included in this public repository.

## Screenshots

### Gemini quotation extraction
![Gemini extraction](04_Screenshots/01_Gemini_Extraction.png)

### Vendor registration
![Vendor registration](04_Screenshots/02_Vendor_Registration.png)

### GST and landed-cost comparison
![GST landed cost](04_Screenshots/03_GST_Landed_Cost.png)

### Vendor evaluation
![Vendor evaluation](04_Screenshots/04_Vendor_Evaluation.png)

---
*Built as an academic project exploring the application of generative AI and structured financial evaluation in procurement decision support.*
