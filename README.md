
# STOKITO 2.0 – Smart Stock Assistant

## Project Overview

STOKITO is an inventory and sales management system designed
for small and medium-sized businesses. It helps businesses
monitor inventory, manage suppliers, record sales, calculate
financial results, and generate demand-based reorder recommendations.

Developed for the SWE307 Software Systems Analysis and Design
course at Istinye University.

## Main Features

- Product Management
- Inventory Management
- Sales Management
- Restock Management
- Low Stock Alerts
- Revenue Calculation
- Cost Calculation
- Profit Calculation
- Report Generation and CSV Export
- Database Management
- Graphical User Interface
- Supplier Management
- User Authentication
- Demand Forecasting

## Technologies

- Python
- Flask
- Tkinter
- MySQL
- PyMySQL
- HTML, CSS and JavaScript
- Pytest

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/zehra-ipek/Smart-Stock-Assistant.git
cd Smart-Stock-Assistant
```

Alternatively, download the repository as a ZIP file
and extract it.

### 2. Create a Virtual Environment

```bash
python3 -m venv .venv
```

macOS / Linux:

```bash
source .venv/bin/activate
```

Windows:

```bash
.venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

## Running the Web Application

```bash
python app.py
```

Open the following address in your browser:

http://127.0.0.1:5000

## MySQL Database Setup

MySQL Server must be installed and running before
using the MySQL-backed desktop application.

Connect to MySQL:

```bash
mysql -h 127.0.0.1 -P 3306 -u root -p
```

Create the database:

```sql
CREATE DATABASE IF NOT EXISTS stokito_v2;
EXIT;
```

Import the database schema from the project directory:

```bash
mysql -h 127.0.0.1 -P 3306 -u root -p stokito_v2 < schema.sql
```

On macOS, if the mysql command is not recognized,
use /usr/local/mysql/bin/mysql instead.

Database connection settings can be configured
through config.py and the supported environment variables.

## Running the Desktop Application

After completing the MySQL database setup:

```bash
python desktop_app.py
```

Enter your MySQL password when requested.

The desktop application provides:

- Management Dashboard
- Products and Stock
- Sales Management
- Financial Results
- Demand Forecasting
- CSV Reports

## Demo Login

Owner account:

- Email: owner@stokito.local
- Password: 1234

These credentials are intended for local demonstration
and testing purposes only.

## User Roles

| Role | Responsibilities |
|---|---|
| OWNER | Inventory, products, sales, suppliers, orders and reports |
| CASHIER | Sales and permitted inventory operations |
| SUPPLIER | Assigned supplier order operations |

## How to Use the System

1. Log in using the demo owner account.
2. Review inventory and low-stock alerts on the dashboard.
3. Add or update products through the Products page.
4. Record sales through the Sales page.
5. Review revenue, cost and gross profit.
6. Manage suppliers through the Supplier Management page.
7. Create and manage supplier orders.
8. Review demand forecasts and reorder recommendations.
9. Export inventory and sales reports using the desktop application.

## Financial Calculations

Revenue = Total sales income

Cost of Goods Sold = Quantity sold × Unit cost at sale time

Gross Profit = Revenue − Cost of Goods Sold

Gross Profit Margin = (Gross Profit / Revenue) × 100

Gross profit does not include operating expenses or taxes.

## Demand Forecasting

STOKITO uses a seven-day moving average of daily sales
quantities to estimate product demand.

The system supports two reorder strategies:

- TARGET_GAP
- MOVING_AVG

## Software Architecture

The application uses a layered architecture:

- Presentation Layer
- API Layer
- Service Layer
- Repository Layer
- Domain Layer
- Database Layer

Design patterns include:

- Observer Pattern
- Strategy Pattern
- Repository Pattern

## Running Automated Tests

```bash
python -m pytest -v
```

The previously executed integrated test suite reported
14 passing tests, covering CSV export, demand forecasting,
role-based access control, low-stock alerts and supplier
order lifecycle operations.

## Project Structure

```text
Smart-Stock-Assistant/
├── api/
├── domain/
├── repositories/
├── services/
├── web/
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

## Project Team

| Member | Role |
|---|---|
| Zehra | Project Manager |
| Ece | Business Analyst |
| Sude | Software Architect |
| Irem | Lead Software Developer |
| Ipek | Financial Analyst |
| Melis | Research and Frontend Developer |
| Nisa | Analysis and Test Engineer |

## Academic Purpose

This project was developed for educational purposes
as part of the SWE307 course.

## Repository

https://github.com/zehra-ipek/Smart-Stock-Assistant
