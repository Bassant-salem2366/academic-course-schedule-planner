# CourseCompass: Academic Course & Schedule Planner

## Project Description
A web-based academic course and schedule planning application built with Python (Flask), HTML/CSS, and Microsoft SQL Server following the Model–View–Controller (MVC) architecture. Students can log in, manage academic records, calculate GPAs, browse/search courses, validate schedule conflicts and credit limits, and register for sections, while administrators manage users, courses, and sections.

## Team Members
- **Bassant Salem** (202507533) — Team Representative (`s-bassant.meselhy@zewailcity.edu.eg`)
- **Habiba Emam Fathi** (202510585)
- **Rahma Mohsen** (202507049)

## Repository Structure
- `docs/` – Project documentation ([SRS](docs/CSAI203_SRS_Team00-202507533update.pdf), [Design Document](docs/CSAI203_Design_Team000-202507533.docx), and Phase 4 Report)
- `src/` – Flask MVC source code (`models/`, `controllers/`, `views/`, `templates/`, `static/`, `app.py`)
- `tests/` – Functional and database test scripts
- `deployment/` – Database schema and seed scripts (`deployment/script.sql`, `deployment/database/`)

## Setup and Run
1. **Database Setup (SSMS / SQL Server LocalDB):**
   - Start LocalDB (`sqllocaldb start MSSQLLocalDB`) and open SSMS.
   - Run `deployment/script.sql`, `deployment/database/catalog_schema.sql`, `deployment/database/catalog_seed.sql`, `sql/schema.sql`, and `sql/seed.sql` on `CourseCompassDB`.
2. **Install Python Dependencies:**
   ```bash
   pip install flask pyodbc