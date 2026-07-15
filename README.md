# ⚙️ Hamkar Spinghar Institute Management ERP (Fully Offline)

Professional, ultra-lightweight, and high-performance Offline Institute Management ERP System tailor-made for the **Hamkar Spinghar Technical & Vocational Training Center**.

Developed with premium components, corporate aesthetics (Blue and Orange Theme), and built-in offline security mechanics. This system is highly optimized to run smoothly on low-end local computers (4GB–8GB RAM) running Windows 10 or 11 with absolutely no hosting or internet dependencies.

---

## 🛠️ System Technology Stack

- **Backend Framework:** Python Flask + Jinja2 Templates (Structured Blueprint design)
- **Database Engine:** SQLite (Normalized design, indexes optimized for local disk queries)
- **Frontend Architecture:** HTML5, CSS3, Bootstrap 5, Javascript, and jQuery
- **Local Analytics:** Chart.js (Fully offline vector rendering engine)
- **Data Grids:** DataTables with localized filter, search and page splits
- **Reporting & Printing Engines:** 
  - **ReportLab:** Direct on-the-fly binary compilation of PDF certificates, wallet cards, receipts & statements.
  - **OpenPyXL:** Native XML conversion generator for spreadsheet rosters.
  - **QRCode:** Native PIL/Pillow matrix generator for dynamic security offline tracking.

---

## 📂 Project Folder Structure

```text
Institute_ERP/
├── app.py                  # Core application entrypoint & database seeding
├── config.py               # Global workstation and uploads configurations
├── database.py             # SQLite SQL alchemy DB mapping instance
├── models.py               # Normalized Database schema models (20+ entities)
├── routes.py               # Unified blueprint endpoints handlers (All CRUDs)
├── pdf_generator.py        # ReportLab binary PDF canvas template vectors
├── requirements.txt        # Local python environment dependencies
├── README.md               # User deployment, backup, and operating manual
├── instance/               # Main local data directory
│   └── institute_erp.db    # Dynamic Active SQLite Database
├── backups/                # Time-stamped clone backup destination
├── static/                 # Served public files
│   ├── css/
│   │   └── style.css       # Premium corporate stylesheet & Dark Theme Overrides
│   ├── uploads/            # Dynamic photo upload sub-directories
│   │   ├── students/       # Enrolled student profile images
│   │   ├── staff/          # Staff profile images
│   │   ├── repairs/        # Repair invoicing snapshots
│   │   └── logo/           # Organization logos
│   └── js/
└── templates/              # Jinja2 Layout sub-directories
    ├── base.html           # Main dashboard workspace viewport (sidebar & navbar)
    ├── auth/               # Login, profile & master password screens
    ├── students/           # Student directories, adding, and editing
    ├── courses/            # Technical programs and hour settings
    ├── batches/            # Training sessions scheduler
    ├── staff/              # Instructor registers and employee sheets
    ├── attendance/         # Daily roll call grid logs & matrices
    ├── exams/              # Class marks registry
    ├── certificates/       # Course completion security prints
    ├── accounting/         # Fees, Collections, Discounts, Expenses & Ledger
    ├── inventory/          # Technical equipment and stock logs
    ├── library/            # Academic reference loan sheets
    └── mobile_repair/      # Inward customer repairing CRM
```

---

## ⚡ Deployment & Running Guide

Ensure Python 3.9+ is installed on your Windows workstation.

### Step 1: Clone or extract the folder to your local computer
Open standard Command Prompt (`cmd`) or PowerShell in the root project folder.

### Step 2: Install local requirements
Install the lightweight python libraries using pip. It will execute completely locally:
```bash
pip install -r requirements.txt
```

### Step 3: Run the local server
Execute the central flask app entrypoint:
```bash
python app.py
```

### Step 4: Open your browser
The console will verify database tables initialization and launch on:
👉 **[http://127.0.0.1:5000](http://127.0.0.1:5000)**

---

## 🔑 Default Workstation operator Credentials

Pre-seeded operator accounts for each of the four system roles:

| Username | Default Password | Role Access Level | Permissions Group |
| :--- | :--- | :--- | :--- |
| **`admin`** | `admin123` | **Super Admin** | Full master control, User access creation, Database maintenance, audits. |
| **`accountant`** | `accountant123` | **Accountant** | Student Fees, Salary vouchers, Ledger Cashbook, Expenses. |
| **`receptionist`** | `receptionist123` | **Admission Officer** | Student CRUD, admissions print, staff logs, attendance rosters. |
| **`teacher`** | `teacher123` | **Senior Instructor** | Record class marks, take student attendance, issue certificates. |

*To modify your operator names, passwords or profile photos, navigate to the **My Profile** dropdown in the top-right corner of the ERP navigation header.*

---

## 📖 System Operational Manual

### 1. Database Backup Guide
1. Sign in as **Super Admin** (`admin` / `admin123`).
2. Go to **System Settings** in the left sidebar menu.
3. Click the green **📦 BACKUP NOW** button in the Database Maintenance panel.
4. A complete clone copy of your active database will be saved instantly inside the `backups/` folder under the format `erp_backup_YYYYMMDD_HHMMSS.db`.

### 2. Database Restore Guide
1. Go to **System Settings** on your workstation.
2. In the Database Maintenance panel, choose your target historical backup file from the **Choose Restore Backup Point** dropdown.
3. Click the red **🔄 RESTORE ACTIVE DATABASE** button.
4. The system will prompt a confirmation alert. Once confirmed, the database will overwrite and reload your workstation session instantly back to the login screen.

### 3. Password recovery (Forgot Password)
Because this system is 100% offline, there are no internet-dependent email-recovery triggers.
If an operator forgets their password:
1. Click **Forgot Password** on the Login screen.
2. Enter the **System Username** of the target account.
3. Enter the local workstation **Master Security Key**: `hamkar2026`
4. Choose your **New Secure Password** and click **Reset Password**.
5. The password will update instantly with Werkzeug cryptographic hashing.

### 4. Printing & PDF generation Manual
- **ID Cards:** In the Student Directory, click **👁️ View** on a student and download their high-quality wallet ID Card containing active barcodes & QR codes. Print these cards on standard PVC card stock or heavy paper.
- **Course Certificates:** When a student successfully completes a vocational program with a passing marks grade, click **📜 Certificates** in the sidebar, input the details and click ** कंप्यूट Compute & Issue**. Open the print button to generate a horizontal landscape completion sheet suitable for high-grade color printing.
- **Ledger Receipts:** In the Accountant fees module, entering a collection transaction auto-generates a dual-copy receipt on A4 sheet (top half for the Student Copy, bottom half for the Office Copy). Print on local thermal or desk printers.
- **Dark Theme:** Toggle between light and dark themes using the top header moon button to reduce strain during night shifts, optimizing device battery on laptops.

---

Hamkar Spinghar Institute Management ERP — Highly optimized, secure, offline-first production ERP.
