import streamlit as st
import google.generativeai as genai
import pandas as pd
from PIL import Image
import hashlib
import io
import json
import os
from datetime import datetime

# --- CONFIGURATION ---
DB_FILE = "master_invoice_database.xlsx"
# Path to your approved vendors file
VENDOR_FILE = r"C:\Users\nt397\Downloads\approved_vendors.xlsx"

st.set_page_config(page_title="Invoice AI Auditor", layout="wide")

# Securely set your API Key
API_KEY = "your_api_key"
genai.configure(api_key=API_KEY)

def initialize_model():
    try:
        available_models = [m.name for m in genai.list_models() if 'generateContent' in m.supported_generation_methods]
        priority_list = ['models/gemini-3-flash', 'models/gemini-1.5-flash']
        for model_path in priority_list:
            if model_path in available_models:
                return genai.GenerativeModel(model_path), model_path
        return genai.GenerativeModel(available_models[0]), available_models[0]
    except Exception:
        return genai.GenerativeModel('gemini-1.5-flash'), 'gemini-1.5-flash'

model, active_model_name = initialize_model()

# --- NEW: VENDOR WHITELIST UTILITY ---
def get_approved_vendors():
    """Reads the vendor list from your local Excel file."""
    try:
        if os.path.exists(VENDOR_FILE):
            df = pd.read_excel(VENDOR_FILE)
            # Taking the first column as vendor names
            vendors = df.iloc[:, 0].dropna().unique().tolist()
            return ", ".join([str(v) for v in vendors])
        return "No whitelist found at path."
    except Exception as e:
        return f"Error loading vendors: {str(e)}"

# --- PERSISTENT FILE UTILITIES ---

def load_master_data():
    """Safely loads data and ensures correct column structure."""
    default_cols = ['file_name', 'invoice_id', 'date', 'store_name', 'gst_sst_id', 'total_amount', 'status', 'explanation']
    if os.path.exists(DB_FILE):
        try:
            df = pd.read_excel(DB_FILE)
            if df.empty:
                return pd.DataFrame(columns=default_cols)
            if 'invoice_id' in df.columns:
                df['invoice_id'] = df['invoice_id'].astype(str).str.strip()
            else:
                for col in default_cols:
                    if col not in df.columns:
                        df[col] = None
            return df
        except Exception:
            return pd.DataFrame(columns=default_cols)
    return pd.DataFrame(columns=default_cols)

def save_to_master(new_results_list):
    """Clean data types and append only non-duplicate records."""
    new_df = pd.DataFrame(new_results_list)
    if not new_df.empty:
        new_df['invoice_id'] = new_df['invoice_id'].astype(str).str.strip()
        new_df['total_amount'] = pd.to_numeric(new_df['total_amount'], errors='coerce').fillna(0.0)
        new_df['date'] = pd.to_datetime(new_df['date'], dayfirst=True, errors='coerce').dt.strftime('%d/%m/%Y')

    existing_df = load_master_data()

    if 'invoice_id' in existing_df.columns and not existing_df.empty:
        existing_ids = existing_df['invoice_id'].tolist()
        new_filtered_df = new_df[~new_df['invoice_id'].isin(existing_ids)]
        if not new_filtered_df.empty:
            combined_df = pd.concat([existing_df, new_filtered_df], ignore_index=True)
            combined_df.to_excel(DB_FILE, index=False)
            return len(new_filtered_df), len(new_df) - len(new_filtered_df)
        else:
            return 0, len(new_df)
    else:
        new_df.to_excel(DB_FILE, index=False)
        return len(new_df), 0

# --- CORE UTILITIES (SMARTER VERSION) ---

def process_invoice(image):
    # Get current date and vendor list for the AI context
    today = datetime.now().strftime('%d/%m/%Y')
    vendor_list = get_approved_vendors()
    
    prompt = f"""
    Return ONLY a JSON object with: 
    - invoice_id: (String)
    - date: (DD/MM/YYYY)
    - store_name: (String)
    - gst_sst_id: (12-digit registration number)
    - total_amount: (Float)
    - status: Use only: '✅ Verified', '⚠️ Needs Review', '❌ Error'
    - explanation: A clear one-sentence reason for the status.

    Today's Date: {today}
    Approved Vendors: {vendor_list}

    Smart Audit Logic:
    1. Set status to '⚠️ Needs Review' if:
       - Date Anomaly: The invoice date is in the future or older than 1 year from {today}.
       - Vendor Verification: The 'store_name' is NOT found in the Approved Vendors list.
       - Amount Threshold: The 'total_amount' is greater than 1000.
       - Logo Consistency: The visually identified logo/branding does NOT match the 'store_name' text.
       - Mathematical Mismatch: The line items/subtotals do not sum correctly to the total.
       - Missing ID: The GST/SST ID is missing or not 12 digits.

    2. Set status to '❌ Error' if the image is unreadable or not an invoice.

    3. Set status to '✅ Verified' only if all audit checks pass.
    """
    try:
        response = model.generate_content([prompt, image])
        text_content = response.text.strip()
        if "```json" in text_content:
            text_content = text_content.split("```json")[1].split("```")[0].strip()
        elif "```" in text_content:
            text_content = text_content.split("```")[1].split("```")[0].strip()
            
        return json.loads(text_content)
    except Exception as e:
        return {"error": str(e)}

# --- INTERFACE ---

st.title("🧾 Smart Invoice AI Auditor")
st.markdown("### Advanced Fraud Detection & Archiving")

# Sidebar info
with st.sidebar:
    st.info(f"**Audit Mode:** Smarter Fraud Detection Enabled")
    st.write(f"**Reference Date:** {datetime.now().strftime('%d/%m/%Y')}")
    if st.button("🗑️ Reset Database"):
        if os.path.exists(DB_FILE):
            os.remove(DB_FILE)
            st.rerun()

uploaded_files = st.file_uploader("Upload Invoices", accept_multiple_files=True, type=['jpg', 'png', 'jpeg'])

if uploaded_files:
    if st.button("🚀 Start Audit"):
        newly_processed = []
        for uploaded_file in uploaded_files:
            with st.spinner(f"Analyzing {uploaded_file.name}..."):
                img = Image.open(io.BytesIO(uploaded_file.getvalue()))
                result = process_invoice(img)
                
                if "error" not in result:
                    result['file_name'] = uploaded_file.name
                    newly_processed.append(result)
                else:
                    st.error(f"Error processing {uploaded_file.name}: {result['error']}")
        
        if newly_processed:
            added, skipped = save_to_master(newly_processed)
            if added > 0:
                st.success(f"Successfully added {added} new records!")
            if skipped > 0:
                st.warning(f"Skipped {skipped} duplicate records already in database.")

# --- DISPLAY MASTER RECORD ---

st.divider()
master_df = load_master_data()

if not master_df.empty:
    st.subheader("📊 Master Audit Database")
    
    st.dataframe(
        master_df,
        column_config={
            "invoice_id": st.column_config.TextColumn("Invoice ID"),
            "total_amount": st.column_config.NumberColumn("Total", format="RM %.2f"),
        },
        use_container_width=True,
        hide_index=True
    )
    
    with open(DB_FILE, "rb") as file:
        st.download_button(
            label="📥 Download Master Excel",
            data=file,
            file_name=DB_FILE,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
else:
    st.info("The database is currently empty.")