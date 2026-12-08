# STOKITO 2.0 — Smart Stock Assistant

**SWE307 Software Systems Analysis and Design — Term Project**

Istinye University | Computer Engineering | Fall 2026

## 1. Project Overview

STOKITO is an inventory and sales management system designed to support small retail businesses.

The system integrates inventory monitoring, sales operations, supplier management, financial analysis, reporting and demand forecasting into a centralized application.

Its primary objectives are to improve inventory accuracy, reduce manual operations, prevent stock shortages and support data-driven purchasing decisions.

## 2. Functional Modules

The project consists of 14 functional modules:

| No. | Module |
|---|---|
| 1 | Product Management |
| 2 | Inventory Management |
| 3 | Sales Management |
| 4 | Restock Management |
| 5 | Low Stock Alerts |
| 6 | Revenue Calculation |
| 7 | Cost Calculation |
| 8 | Profit Calculation |
| 9 | Report Generation and CSV Export |
| 10 | Database Management |
| 11 | Graphical User Interface |
| 12 | Supplier Management |
| 13 | User Authentication |
| 14 | Demand Forecasting |

## 3. Technologies

- Python 3.10+
- Flask
- Tkinter
- MySQL
- PyMySQL
- HTML, CSS and JavaScript
- Pytest
- Git and GitHub

## 4. Software Architecture

STOKITO follows a layered software architecture that separates user interfaces, business logic and data access.

```text
Presentation Layer (Flask / Tkinter)
              |
Application and API Layer
              |
Service Layer
              |
Repository Layer
              |
In-Memory Storage / MySQL
```

Domain models represent the main business entities and support the service and repository layers.

### Design Patterns

- **Repository Pattern:** Separates data access from business logic.
- **Observer Pattern:** Supports automatic low-stock notifications.
- **Strategy Pattern:** Supports alternative reorder calculation policies.

## 5. Installation

### 5.1 Clone the Repository

```bash
git clone https://github.com/zehra-ipek/Smart-Stock-Assistant.git
cd Smart-Stock-Assistant
```

Alternatively, download the repository as a ZIP file and extract it.

### 5.2 Create a Virtual Environment

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 5.3 Install Dependencies

```bash
python -m pip install -r requirements.txt
```

## 6. Running the Web Application

The web application can run in two modes:

| Mode | Storage | Demo accounts and products | Command |
|---|---|---|---|
| Quick demo | In-Memory | Created automatically at start-up | see 6.1 |
| Persistent (default for `python app.py`) | MySQL | Created automatically on the first start against an empty database | see 6.2 |

### 6.1 Quick Demo (In-Memory, no MySQL required)

macOS / Linux / Windows PowerShell:

```bash
python -m flask --app 'app:create_app(use_memory=True)' run --port 5000
```

Windows Command Prompt (cmd):

```bat
python -m flask --app "app:create_app(use_memory=True)" run --port 5000
```

Open http://127.0.0.1:5000 and log in with a demo account (Section 7).

Data stored in memory is not preserved after the application restarts and is not shared with the desktop application.

### 6.2 Persistent Mode (MySQL)

`python app.py` starts the web application in **MySQL mode** on port 5000. Complete the MySQL setup in Section 8 first (create the database, import `schema.sql` and set `DB_PASSWORD`). On the first start against an empty database, the demo accounts and products are created automatically.

```bash
python app.py
```

Open http://127.0.0.1:5000.

If port 5000 is already in use (for example by AirPlay Receiver on macOS), start the same MySQL mode on port 5001 instead:

```bash
python -m flask --app 'app:create_app(use_memory=False)' run --port 5001
```

and open http://127.0.0.1:5001.

## 7. Demo Accounts and User Roles

| Role | Email | Demo Password |
|---|---|---|
| OWNER | owner@stokito.local | 1234 |
| CASHIER | cashier@stokito.local | 1234 |
| SUPPLIER | supplier@stokito.local | 1234 |

### Role Responsibilities

- **OWNER:** Product, inventory, sales, supplier, order and financial management.
- **CASHIER:** Sales and authorized inventory operations.
- **SUPPLIER:** Assigned supplier order operations.

These accounts are provided for local demonstration and testing only.

The accounts are created automatically: in In-Memory mode at every start, and in MySQL mode the first time the web or desktop application connects to an empty `stokito_v2` database. Existing data is never overwritten.

## 8. MySQL Database Setup

Install and start MySQL Server before using persistent database storage.

Connect to MySQL:

```bash
mysql -h 127.0.0.1 -P 3306 -u root -p
```

Create the database:

```sql
CREATE DATABASE IF NOT EXISTS stokito_v2;
```

Exit the MySQL client and import the schema from the project directory:

```bash
mysql -h 127.0.0.1 -P 3306 -u root -p stokito_v2 < schema.sql
```

If shell input redirection is unavailable, open the MySQL client from the project directory and execute:

```sql
USE stokito_v2;
SOURCE schema.sql;
```

### Database Configuration

Database connection settings are managed through `config.py` and environment variables.

| Variable | Default Value |
|---|---|
| DB_HOST | 127.0.0.1 |
| DB_PORT | 3306 |
| DB_USER | root |
| DB_PASSWORD | Empty |
| DB_NAME | stokito_v2 |

Set the database password according to your local MySQL configuration.

Do not commit real database passwords or production secrets to GitHub.


### Setting the Database Password

The web application reads the MySQL password from the `DB_PASSWORD` environment variable. Set it in the same terminal before starting the web application.

macOS (Zsh):

```bash
read -s "DB_PASSWORD?MySQL password: "
export DB_PASSWORD
```

Windows PowerShell:

```powershell
$env:DB_PASSWORD = Read-Host "MySQL password"
```

No modification to the source code is required.

### 8.1 First Launch

The schema creates empty tables. The first time either the web application (`python app.py`) or the desktop application (`python desktop_app.py`) connects to the new database, it creates the demo accounts and products listed in Section 7. If an owner account already exists, nothing is added or changed.

If MySQL is not running or the password is wrong, the application stops at start-up with a connection error.

### Web and Desktop Integration

Both interfaces can connect to the same `stokito_v2` MySQL database.

Changes made through either interface are persisted in the database and become visible in the other interface after refreshing.

Bidirectional integration was manually verified through sales transactions, inventory updates and CSV report exports.

The In-Memory quick-demo mode (Section 6.1) is intended for quick demonstrations and does not share data with the MySQL-based desktop application.

For persistent storage and integrated demonstrations, use MySQL mode (Section 6.2).


## 9. Running the Desktop Application

Complete the MySQL database setup before launching the desktop application.

```bash
python desktop_app.py
```

Enter the MySQL password when requested. On the first launch against an empty database, the demo accounts and products are created automatically.

The desktop interface supports:

- Management dashboard
- Product and inventory operations
- Sales management
- Financial results
- Demand forecasting
- CSV report export

The web and desktop interfaces provide different workflows and may not expose identical functionality.

## 10. Financial Calculations

### Revenue

Revenue represents the total income generated by recorded sales.

```text
Revenue = Sum of Sales Amounts
```

### Cost of Goods Sold (COGS)

```text
COGS = Sum of (Quantity Sold × Unit Cost at Sale Time)
```

Historical unit costs are used when available.

### Gross Profit

```text
Gross Profit = Revenue - COGS
```

### Gross Profit Margin

```text
Gross Profit Margin (%) = (Gross Profit / Revenue) × 100
```

Gross profit does not include operating expenses, taxes or other indirect business costs.

Financial results that cannot be calculated reliably because of missing cost information are treated as unavailable.

## 11. Demand Forecasting

STOKITO uses a seven-day moving average of historical daily sales quantities to estimate product demand. Sales are aggregated per calendar day for the last seven days (days without sales count as zero) and the total is divided by seven.

If a product has no sales in the last seven days, the web and desktop interfaces show an "insufficient data" message instead of a forecast, and the `MOVING_AVG` strategy falls back to the product's target stock level.

The system supports two reorder strategies:

- `TARGET_GAP`: Stock replenishment based on the target stock level.
- `MOVING_AVG`: Demand-based replenishment using historical sales quantities.

Forecasting results are intended to support purchasing decisions rather than guarantee future demand.

Forecast accuracy depends on the availability and quality of historical sales data.

Insufficient sales history and zero-demand periods require careful interpretation.

## 12. Testing and Validation

Automated testing is performed using Pytest.

Run the test suite from the project root:

```bash
python -m pytest -v
```

The test suite contains 14 automated tests; all 14 pass on the current version of the repository.

Reported test coverage includes:

- Demand forecasting
- Low-stock alerts
- Role-based access control
- Supplier order lifecycle
- CSV export

Manual integration testing and MySQL persistence checks are documented in the project report.

Previously reported results should not be interpreted as verification of every subsequent code revision.

The test suite should be executed again after integration changes.

## 13. Project Structure

```text
Smart-Stock-Assistant/
├── api/
├── domain/
├── repositories/
├── services/
├── web/
│   └── templates/
├── tests/
├── docs/
├── app.py
├── desktop_app.py
├── csv_exporter.py
├── config.py
├── schema.sql
├── requirements.txt
└── README.md
```

## 14. Project Documentation

The academic project documentation covers:

- Executive Summary
- Problem Definition and Project Scope
- Academic Literature Review
- Requirements Analysis
- Software Process Model and Project Management
- Analysis Models
- Software Design
- Technical Architecture
- Alternative Approaches
- Feasibility Analysis
- Value and Benefit Analysis
- Implementation and Testing
- Team Roles and Contributions
- AI Usage Statement
- References

Repository documentation directory: [docs/](docs/)

## 15. Known Limitations

- In-Memory mode does not provide persistent storage.
- Products can be created and edited; product deletion is not provided. Suppliers are deactivated rather than deleted.
- Supplier-endpoint authorization and concurrent or forced-failure transaction rollback have not been verified separately.
- Forecasting accuracy depends on historical sales data.
- Insufficient sales history may limit meaningful demand estimation.
- Web and desktop interfaces may expose different operations.
- Financial calculations represent gross profit rather than net profit.
- Demo credentials and development settings are not suitable for production deployment.
- Additional testing is required before production use.

## 16. Project Team

| Member | Role |
|---|---|
| Zehra İpek | Project Manager |
| Ece Elif Yıldız | Business Analyst |
| İpek Korkmaz | Value / Finance Analyst |
| Sude Naz Özkan | System Architect |
| İrem Tosun | Lead Software Developer |
| Melis Telli | Research and Frontend Developer |
| Nisa Salan | Analysis and Test Engineer |

## 17. Academic Purpose

STOKITO was developed as an academic software engineering project for the SWE307 Software Systems Analysis and Design course at Istinye University.

The project demonstrates requirements analysis, software architecture, design patterns, database integration, implementation, testing and team-based project management.

## Repository

https://github.com/zehra-ipek/Smart-Stock-Assistant
