# Work.ua Vacancy Skill Analyzer

A console utility in Python for scraping job listings from Work.ua, extracting skill tags, storing them in PostgreSQL, and visualizing top skills.

## Features
- Parallel vacancy scraping using `ThreadPoolExecutor` and `curl_cffi` (`chrome120`).
- PostgreSQL storage (`vacancies` table) with `ON CONFLICT (url) DO NOTHING`.
- Skill frequency analysis and bar/pie charts via `matplotlib`.
- Windows console menu (`msvcrt`).

## Setup
1. Install packages:
   pip install curl_cffi beautifulsoup4 psycopg2-binary matplotlib
2. Create database `Vacancies` and table `vacancies` in PostgreSQL.
3. Replace `"your_password"` with your PostgreSQL password in `DB_CONFIG` inside `findvacancy.py`.
4. Run on Windows:
   python findvacancy.py
