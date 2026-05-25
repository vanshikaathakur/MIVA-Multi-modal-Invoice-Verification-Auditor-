# MIVA: Multi-modal Invoice Verification Auditor

MIVA (Multi-modal Invoice Verification Auditor) is an AI-powered system designed to automate, streamline, and audit corporate financial workflows. Built as a college major project, MIVA leverages advanced Multi-modal Large Language Models (LLMs) to perform automated data extraction and real-time fraud/anomaly detection on physical and digital invoices. 

By evaluating visual layout data, text semantics, and mathematical consistency simultaneously, MIVA minimizes human error, detects vendor discrepancies, and provides deep auditing insight instantly.

---

## 🚀 Core Features

* **Multi-modal Intelligent Processing:** Uses Google Gemini vision capabilities to read, parse, and analyze invoice structures directly from images (`PNG`, `JPG`, `JPEG`) without requiring separate OCR pipelines.
* **Smart Audit & Fraud Detection:** Evaluates uploaded invoices against complex financial rules including date anomalies, mathematical subtotals validation, and cross-checking visual branding against text.
* **Dynamic Vendor Whitelisting:** Cross-references invoice metadata against an approved corporate vendor directory stored in an Excel backend to identify unauthorized or rogue spending.
* **Automated Ledger Archiving:** Persists valid records cleanly into a master database while automatically filtering out exact duplicate `invoice_id` submissions to avoid double-reimbursement.
* **Interactive Analytics Dashboard:** Built using Streamlit to offer an intuitive UI for uploading batches of files, viewing real-time audit logs, tracking statuses, and downloading consolidated reports.

---

## 🛠️ Tech Stack & Architecture

* **Frontend & Dashboard:** Streamlit (Python-based web framework)
* **Core AI Engine:** Google Gemini API (`gemini-1.5-flash` / `gemini-3-flash`)
* **Data Processing & Storage:** Pandas & OpenPyXL (Excel-backed storage engine)
* **Image Processing:** Pillow (PIL)

---

## 🧠 Smart Audit Logic Matrix

Every processed invoice is analyzed through an automated multi-point verification checklist. The system dynamically assigns one of three statuses based on these checks:

| Status | Audit Trigger Conditions |
| :--- | :--- |
| **`✅ Verified`** | Passes all verification gates successfully. |
| **`⚠️ Needs Review`** | • **Date Anomaly:** Invoice date is in the future or older than 1 year.<br>• **Vendor Verification:** Vendor name is missing from the Approved Whitelist.<br>• **Amount Threshold:** Total value exceeds a corporate limit (> 1,000).<br>• **Logo Consistency:** Visual branding/logo does not match the text vendor name.<br>• **Mathematical Mismatch:** Line items or subtotals do not equal the grand total.<br>• **Missing ID:** GST/SST identification registration is missing or structurally invalid. |
| **`❌ Error`** | File corruption, unreadable text, or uploaded document is determined not to be an invoice. |

---

## 📂 Project Structure

```text
├── DB_FILE                     # master_invoice_database.xlsx (Auto-generated master ledger)
├── VENDOR_FILE                 # approved_vendors.xlsx (Local lookup whitelist directory)
├── app.py                      # Main Streamlit application and core logic script
└── README.md                   # Project documentation
