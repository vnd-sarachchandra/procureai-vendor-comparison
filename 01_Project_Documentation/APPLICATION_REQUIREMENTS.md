# ProcureAI – Application Requirements

## Purpose
Decision-support prototype for comparing five fictional supplier quotations for electrical and mechanical spares.

## User roles
- Procurement user: enters requirements and reviews quotations.
- Procurement manager: reviews the comparison and records a decision.
- Finance reviewer: checks GST, ITC assumptions, landed cost and payment terms.

## Functional requirements
1. Capture material, quantity, specification and required delivery date.
2. Accept standardised quotation data and support PDF quotation extraction as an extension.
3. Extract supplier, quote number, item description, quantity, rate, freight, packing, GST, payment terms, delivery, warranty and validity.
4. Display source evidence and flag missing/ambiguous fields.
5. Calculate material value, taxable value, GST, invoice total and landed cost ex-GST.
6. Compare payment and delivery conditions.
7. Score suppliers using configurable weights: price 40, technical 20, delivery 15, payment 10, risk 15.
8. Apply a technical compliance gate before ranking.
9. Generate an explainable recommendation.
10. Require human approval; no PO generation or autonomous commitment.
11. Export the comparison as CSV.

## Non-functional requirements
- INR currency and configurable GST assumptions.
- Transparent, reproducible formulas.
- No fabricated values for missing quotation fields.
- Audit-friendly record of reviewer and decision.
- Data minimisation; use anonymised or synthetic information.
- Display clear prototype limitations.

## AI integration contract
Expected extraction output is structured JSON with one object per quotation. Each field should include value, source page/section and confidence where available. If a field is absent, return null and flag it; do not infer it.

## Suggested JSON schema fields
supplier_name, quotation_number, quotation_date, item_description, quantity, unit_rate, freight, packing, gst_rate, payment_days, delivery_days, warranty_months, validity_days, technical_specification, technical_compliance, gstin, bank_verification_status, source_page, extraction_confidence.

## Controls
- Validate arithmetic independently in Python.
- Require user confirmation of extracted data.
- GST and ITC treatment must be reviewed by Finance.
- Technical compliance must be reviewed by Engineering / Maintenance.
- Vendor bank details and master changes require independent verification.
- AI recommendation is advisory; authorised human makes final decision.
