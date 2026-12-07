import os, json, sqlite3, tempfile
from pathlib import Path
from datetime import datetime
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from google import genai

HERE = Path(__file__).resolve().parent
load_dotenv(HERE / ".env")
DB = HERE / "procureai_approvals.db"
DATA = HERE.parent / "03_Sample_Data" / "vendor_registration.csv"
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

st.set_page_config(page_title="ProcureAI V2", page_icon="⚙️", layout="wide")
st.title("⚙️ ProcureAI V2 | Procurement Decision Support")
st.caption("Gemini quotation extraction • GST-aware landed cost • Due diligence • Permanent approval log")

def connect_db():
    con = sqlite3.connect(DB)
    con.execute("""CREATE TABLE IF NOT EXISTS approval_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp TEXT, pr_ref TEXT, material TEXT,
        quantity INTEGER, vendor_code TEXT, vendor_name TEXT, score REAL,
        decision TEXT, reviewer TEXT, rationale TEXT, cost_basis TEXT)""")
    con.commit()
    return con

def gemini_extract(pdf):
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY missing from .env")
    client = genai.Client(api_key=key)
    local = None
    remote = None
    prompt = """Extract facts from this supplier quotation. Return ONLY valid JSON. Never guess;
use null for missing or unclear values. Numeric values must be numbers.
Keys: supplier_name, quotation_number, item_description, quantity, unit_rate_inr,
freight_inr, packing_inr, gst_rate_percent, payment_days, payment_terms_text,
delivery_days, warranty_months, technical_specification, technical_compliance,
gstin, source_evidence, extraction_notes.
Required item is Deep Groove Ball Bearing 6309-2RS-C3. technical_compliance is Yes only
if 6309, 2RS and C3 are all clearly confirmed; No if clearly different; otherwise Needs review.
Do not infer bank verification, GSTIN validity, quality history or delivery history."""
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as f:
            f.write(pdf.getvalue())
            local = f.name
        remote = client.files.upload(file=local)
        response = client.models.generate_content(model=MODEL, contents=[prompt, remote])
        raw = (response.text or "").strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[-1].removesuffix("```").strip()
        obj = json.loads(raw)
        obj["_file"] = pdf.name
        return obj
    finally:
        if remote:
            try: client.files.delete(name=remote.name)
            except Exception: pass
        if local and os.path.exists(local): os.remove(local)

def init_data():
    if DATA.exists():
        try: return pd.read_csv(DATA)
        except Exception: pass
    return pd.DataFrame(columns=[
        "code","name","quote","rate","freight","packing","gst","payment_days",
        "delivery_days","warranty_months","compliant","bank_verified","docs",
        "past_otd","quality_ppm","gstin","remarks"
    ])

def make_extracted(records):
    rows=[]
    for i,x in enumerate(records,1):
        tc=x.get("technical_compliance") or "Needs review"
        if tc not in ["Yes","No"]: tc="Needs review"
        rows.append({
            "code":f"PDF{i:03d}", "name":x.get("supplier_name") or "Not extracted",
            "quote":x.get("quotation_number"), "quantity_in_quote":x.get("quantity"),
            "rate":x.get("unit_rate_inr"), "freight":x.get("freight_inr"),
            "packing":x.get("packing_inr"), "gst":x.get("gst_rate_percent"),
            "payment_days":x.get("payment_days"), "delivery_days":x.get("delivery_days"),
            "warranty_months":x.get("warranty_months"), "compliant":tc,
            "technical_specification":x.get("technical_specification"),
            "payment_terms_text":x.get("payment_terms_text"), "gstin":x.get("gstin"),
            "source_evidence":x.get("source_evidence"),
            "bank_verified":"Pending", "docs":"Pending", "past_otd":None,
            "quality_ppm":None, "remarks":f"{x.get('_file','')}: {x.get('extraction_notes') or ''}"
        })
    return pd.DataFrame(rows)

if "vendors" not in st.session_state:
    st.session_state.vendors = init_data()
if "pdf_records" not in st.session_state:
    st.session_state.pdf_records = []

st.sidebar.header("Procurement requirement")
pr_ref=st.sidebar.text_input("PR reference","PR-2026-001")
material=st.sidebar.text_input("Material","Deep Groove Ball Bearing 6309-2RS-C3")
qty=st.sidebar.number_input("Required quantity",1,100000,50)
delivery_req=st.sidebar.number_input("Required delivery (days)",1,365,10)
gst_default=st.sidebar.number_input("GST assumption if omitted (%)",0.0,40.0,18.0)
itc=st.sidebar.radio("GST / ITC treatment",[
    "ITC eligible – exclude recoverable GST",
    "ITC not eligible – include GST in cost"
])
cost_basis="Ex-GST (ITC assumed eligible)" if itc.startswith("ITC eligible") else "GST-inclusive (ITC not eligible)"

st.header("1. Gemini quotation PDF extraction")
pdfs=st.file_uploader("Upload supplier quotation PDFs",type=["pdf"],accept_multiple_files=True)
if pdfs and st.button("Extract with Gemini",type="primary"):
    records=[]; bar=st.progress(0); msg=st.empty()
    for i,pdf in enumerate(pdfs,1):
        msg.write(f"Extracting {pdf.name} ({i}/{len(pdfs)})")
        try: records.append(gemini_extract(pdf))
        except Exception as e: records.append({"_file":pdf.name,"extraction_notes":str(e)})
        bar.progress(i/len(pdfs))
    st.session_state.pdf_records=records
    msg.success("Extraction attempt finished. Verify every field against the PDF.")

if st.session_state.pdf_records:
    st.header("2. Review extracted fields")
    extracted=make_extracted(st.session_state.pdf_records)
    cols=[c for c in ["code","name","quote","quantity_in_quote","rate","freight","packing","gst",
        "payment_days","payment_terms_text","delivery_days","warranty_months","compliant",
        "technical_specification","gstin","source_evidence","remarks"] if c in extracted]
    st.warning("Gemini does not verify GSTIN, bank accounts or supplier history. Check source PDFs manually.")
    edited=st.data_editor(extracted[cols],use_container_width=True,hide_index=True,num_rows="dynamic")
    if st.button("Load reviewed quotations into vendor register"):
        for c,v in {"bank_verified":"Pending","docs":"Pending","past_otd":None,"quality_ppm":None}.items():
            edited[c]=v
        st.session_state.vendors=edited
        st.success("Reviewed quotations loaded. Complete due diligence below.")

st.header("3. Vendor register and due diligence")
df=st.session_state.vendors.copy()
if df.empty:
    st.warning("No vendor data found. Upload PDFs or check ../03_Sample_Data/vendor_registration.csv.")
else:
    for c,default in {"bank_verified":"Pending","docs":"Pending","past_otd":None,"quality_ppm":None,
                      "compliant":"Needs review"}.items():
        if c not in df: df[c]=default
    visible=[c for c in ["code","name","quote","rate","freight","packing","gst","payment_days",
        "delivery_days","warranty_months","compliant","gstin","bank_verified","docs",
        "past_otd","quality_ppm","remarks"] if c in df]
    st.caption("Enter due-diligence values only from independently verified company records.")
    df=st.data_editor(df[visible],use_container_width=True,hide_index=True,num_rows="dynamic",key="vendor_register")
    st.session_state.vendors=df.copy()

    st.header("4. GST and landed-cost comparison")
    for c in ["rate","freight","packing","gst","payment_days","delivery_days","past_otd","quality_ppm"]:
        df[c]=pd.to_numeric(df[c],errors="coerce") if c in df else None
    df["material_value"]=qty*df["rate"]
    df["freight_value"]=df["freight"].fillna(0)
    df["packing_value"]=df["packing"].fillna(0)
    df["taxable_value"]=df["material_value"]+df["freight_value"]+df["packing_value"]
    df["gst_rate_used"]=df["gst"].fillna(gst_default)
    df["gst_amount"]=df["taxable_value"]*df["gst_rate_used"]/100
    df["invoice_total"]=df["taxable_value"]+df["gst_amount"]
    df["comparison_cost"]=df["taxable_value"] if itc.startswith("ITC eligible") else df["invoice_total"]
    cost=df[["code","name","material_value","freight_value","packing_value","taxable_value",
             "gst_rate_used","gst_amount","invoice_total","comparison_cost"]].rename(columns={
        "code":"Vendor","name":"Supplier","material_value":"Material value","freight_value":"Freight",
        "packing_value":"Packing","taxable_value":"Taxable value","gst_rate_used":"GST rate %",
        "gst_amount":"GST amount","invoice_total":"Invoice total","comparison_cost":"Cost used for comparison"})
    st.dataframe(cost.style.format({c:"₹{:,.2f}" for c in ["Material value","Freight","Packing","Taxable value","GST amount","Invoice total","Cost used for comparison"]}|{"GST rate %":"{:.2f}%"}),use_container_width=True,hide_index=True)
    st.caption(f"Cost basis: {cost_basis}. Simplified calculation applies the same GST rate to taxable value; verify freight/packing tax treatment from the actual invoice.")

    st.header("5. Revised vendor evaluation")
    st.write("Weights: Cost 40 | Technical 20 | Delivery 15 | Payment 10 | Risk 15")
    df["commercial_ok"]=df[["rate","payment_days","delivery_days"]].notna().all(axis=1)&df["comparison_cost"].gt(0)
    df["technical_ok"]=df["compliant"].astype(str).str.lower().eq("yes")
    df["cost_score"] = 0.0
    priced = df["commercial_ok"] & df["technical_ok"]

    if priced.any():
       low = df.loc[priced, "comparison_cost"].min()
       df.loc[priced, "cost_score"] = (
           low / df.loc[priced, "comparison_cost"] * 40
       ).clip(upper=40)
    df["technical_score"]=df["technical_ok"].astype(float)*20
    dvalid=df["delivery_days"].notna()&df["delivery_days"].gt(0)
    df["delivery_score"]=0.0
    df.loc[dvalid,"delivery_score"]=(delivery_req/df.loc[dvalid,"delivery_days"]*15).clip(upper=15)
    df["payment_score"]=(df["payment_days"].fillna(0).clip(lower=0)/60*10).clip(upper=10)

    def risk_score(r):
        bank=str(r.get("bank_verified","")).lower()
        docs=str(r.get("docs","")).lower()
        otd=r.get("past_otd"); ppm=r.get("quality_ppm")
        bank_known=bank in ["yes","verified","no","not verified"]
        docs_known=docs in ["complete","verified","yes","incomplete","no"]
        if not (bank_known and docs_known and pd.notna(otd) and pd.notna(ppm)): return None
        return (4 if bank in ["yes","verified"] else 0)+(3 if docs in ["complete","verified","yes"] else 0)+(4 if otd>=98 else 3 if otd>=95 else 2 if otd>=90 else 0)+(4 if ppm<=200 else 3 if ppm<=500 else 2 if ppm<=1000 else 0)

    df["risk_score"]=df.apply(risk_score,axis=1)
    df["risk_complete"]=df["risk_score"].notna()
    df["total_score"]=df[["cost_score","technical_score","delivery_score","payment_score"]].sum(axis=1)+df["risk_score"].fillna(0)
    df["due_diligence_ok"]=df["risk_complete"]&df["bank_verified"].astype(str).str.lower().isin(["yes","verified"])&df["docs"].astype(str).str.lower().isin(["complete","verified","yes"])
    df["eligible"]=df["technical_ok"]&df["commercial_ok"]&df["due_diligence_ok"]
    df["eligibility_status"]=df.apply(lambda r:"Eligible" if r["eligible"] else "Technical review" if not r["technical_ok"] else "Commercial data pending" if not r["commercial_ok"] else "Due diligence pending",axis=1)
    df["rank"]=pd.NA
    if df["eligible"].any():
        df.loc[df["eligible"],"rank"]=df.loc[df["eligible"],"total_score"].rank(method="min",ascending=False)
    ev=df[["code","name","cost_score","technical_score","delivery_score","payment_score","risk_score","total_score","eligibility_status","rank"]].rename(columns={
        "code":"Vendor","name":"Supplier","cost_score":"Cost /40","technical_score":"Technical /20",
        "delivery_score":"Delivery /15","payment_score":"Payment /10","risk_score":"Risk /15",
        "total_score":"Total /100","eligibility_status":"Eligibility","rank":"Rank"})
    st.dataframe(ev,use_container_width=True,hide_index=True)
    st.info("Risk score is Pending until bank status, document status, on-time delivery history and quality PPM are entered. Ranking requires all due-diligence gates.")

    st.header("6. Rules-based recommendation")
    ranked=df[df["eligible"]].sort_values("total_score",ascending=False)
    if ranked.empty:
        st.warning("No vendor is currently eligible for final recommendation. Complete technical, commercial and due-diligence checks.")
    else:
        best=ranked.iloc[0]
        st.success(f"Highest-scoring eligible supplier: {best['name']} — {best['total_score']:.2f}/100")
        st.write(f"Comparison cost ₹{best['comparison_cost']:,.2f}; delivery {best['delivery_days']} days; payment credit {best['payment_days']} days.")

    st.header("7. Human approval – permanent SQLite register")
    options=["No vendor selected"]+[f"{r['code']} | {r['name']}" for _,r in df.iterrows()]
    chosen=st.selectbox("Vendor under review",options)
    selected_row=None; selected_code=None; selected_name=None; selected_score=None
    if chosen!="No vendor selected":
        selected_code,selected_name=chosen.split(" | ",1)
        selected_row=df[df["code"].astype(str)==selected_code].iloc[0]
        selected_score=float(selected_row["total_score"])
        st.write(f"Eligibility: **{selected_row['eligibility_status']}** | Score: **{selected_score:.2f}/100**")
    reviewer=st.text_input("Reviewer name / designation")
    decision=st.selectbox("Decision",["Pending","Approved","Rejected","Returned for clarification"])
    reason=st.text_area("Decision rationale (mandatory)")
    if st.button("Save decision permanently",type="primary"):
        if not reviewer.strip() or not reason.strip():
            st.error("Reviewer and rationale are mandatory.")
        elif decision=="Approved" and (selected_row is None or not bool(selected_row["eligible"])):
            st.error("Approval blocked: select a vendor that has passed technical, commercial and due-diligence gates.")
        else:
            con=connect_db()
            con.execute("""INSERT INTO approval_log(timestamp,pr_ref,material,quantity,vendor_code,vendor_name,score,decision,reviewer,rationale,cost_basis)
                VALUES(?,?,?,?,?,?,?,?,?,?,?)""",(
                datetime.now().astimezone().isoformat(timespec="seconds"),pr_ref,material,int(qty),
                selected_code,selected_name,selected_score,decision,reviewer.strip(),reason.strip(),cost_basis))
            con.commit(); con.close()
            st.success("Saved permanently to procureai_approvals.db")

    st.subheader("Permanent approval history")
    con=connect_db()
    history=pd.read_sql_query("SELECT * FROM approval_log ORDER BY id DESC",con)
    con.close()
    if history.empty: st.caption("No approval records saved yet.")
    else:
        st.dataframe(history,use_container_width=True,hide_index=True)
        st.download_button("Download approval history CSV",history.to_csv(index=False).encode("utf-8"),"procureai_approval_history.csv","text/csv")

    st.header("8. Export evaluation")
    export=[c for c in ["code","name","quote","rate","freight","packing","gst","material_value","taxable_value","gst_amount","invoice_total","comparison_cost","cost_score","technical_score","delivery_score","payment_score","risk_score","total_score","eligibility_status","rank"] if c in df]
    st.download_button("Download vendor evaluation CSV",df[export].to_csv(index=False).encode("utf-8"),"procureai_vendor_evaluation.csv","text/csv")

with st.expander("Scoring rules and limitations"):
    st.markdown("""
**Weights:** Cost 40; technical 20; delivery 15; payment 10; risk 15.
**Risk:** Bank verification 4, documents 3, on-time delivery 4, quality PPM 4.
Missing evidence is Pending, not assumed satisfactory. Vendors are not ranked for recommendation until all gates pass.
Gemini extracts quotation data but does not authenticate supplier documents, GSTIN, bank accounts or performance history.
Confirm ITC eligibility and GST treatment with Finance. This prototype does not issue purchase orders.
""")
