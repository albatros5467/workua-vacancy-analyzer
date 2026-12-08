import os
import msvcrt
import urllib.parse
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import matplotlib.pyplot as plt
import psycopg2
from bs4 import BeautifulSoup
from curl_cffi import requests

def parse_single_vacancy(item):

    title, relative_link = item
    full_url = f"https://www.work.ua{relative_link}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    }

    try:
        job_response = requests.get(full_url, headers=headers, impersonate="chrome120", timeout=5)
        if job_response.status_code == 200:
            job_soup = BeautifulSoup(job_response.text, "html.parser")

            # Находим плашки навыков по классу label-skill (как на твоем скриншоте)
            skill_items = job_soup.find_all("li", class_=re.compile(r'label-skill|label'))
            skills = [item.text.strip() for item in skill_items if item.text.strip()]

            return {
                "title": title,
                "url": full_url,
                "skills": skills
            }
    except Exception as e:
        print(f"Error {full_url}: {e}")

    return None

def clearDatabase():
    DB_CONFIG = {
        "dbname": "Vacancies",
        "user": "postgres",
        "password": "your_password",
        "host": "localhost",
        "port": "5432"
    }
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        cursor.execute("TRUNCATE TABLE vacancies;")
        conn.commit()
        print("База даних очищена.")
    except Exception as e:
        print(f"Помилка при очищені БД: {e}")
    finally:
        if 'conn' in locals() and conn:
            conn.close()

def findJob(job, max_pages=3):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    }

    for page in range(1, max_pages + 1):
        url = f"https://www.work.ua/jobs-{job}/?page={page}"
        print(f"\n--- ОБРАБОТКА СТОРІНКИ {page} ---")

        response = requests.get(url, headers=headers, impersonate="chrome120")
        if response.status_code != 200:
            print(f"Помилка доступу до сторінки: {response.status_code}")
            break

        soup = BeautifulSoup(response.text, "html.parser")
        h2_tags = soup.find_all("h2")

        tasks = []
        for h2 in h2_tags:
            link_tag = h2.find("a")
            if link_tag and 'href' in link_tag.attrs:
                rel = link_tag['href']
                if rel.startswith('/jobs/'):
                    tasks.append((link_tag.text.strip(), rel))

        if not tasks:
            print("Вакансії закінчились на цій сторінці.")
            break

        print(f"Знайдено {len(tasks)} вакансій. Завантажуємо паралельно в 15 потоків...")

        page_data = []
        with ThreadPoolExecutor(max_workers=15) as executor:
            results = executor.map(parse_single_vacancy, tasks)
            for res in results:
                if res:
                    page_data.append(res)

        if page_data:
            saveToSQL(page_data, job)

def saveToSQL(vacancies_list, profession_name):
    DB_CONFIG = {
        "dbname": "Vacancies",
        "user": "postgres",
        "password": "your_password",
        "host": "localhost",
        "port": "5432"
    }

    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()

        insert_query = """
            INSERT INTO vacancies (profession, title, url, skills)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (url) DO NOTHING;
        """

        for item in vacancies_list:
            title = item['title']
            url = item['url']
            skills_str = ", ".join(item['skills']) if item['skills'] else ""

            cursor.execute(insert_query, (profession_name, title, url, skills_str))

        conn.commit()
        print(f" Успешно записано в SQL: {len(vacancies_list)} вакансий.")

    except Exception as e:
        print(f" Помилка при роботі в PostgreSQL: {e}")
        if conn:
            conn.rollback()

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

def SQLanalis(profession_name):
    DB_CONFIG = {
        "dbname": "Vacancies",
        "user": "postgres",
        "password": "your_password",
        "host": "localhost",
        "port": "5432"
    }

    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()

        query = "SELECT skills FROM vacancies WHERE profession = %s;"
        cursor.execute(query, (profession_name,))
        rows = cursor.fetchall()

        all_skills = []
        for row in rows:
            skills_str = row[0]
            if skills_str:
                skills_list = [s.strip() for s in skills_str.split(",")]
                all_skills.extend(skills_list)

        skills_counter = Counter(all_skills)
        top_skills = skills_counter.most_common(10)

        return top_skills

    except Exception as e:
        print(f"Помилка при аналізі: {e}")
        return []
    finally:
        if 'conn' in locals() and conn:
            conn.close()

def makeGrafic(top_skills, profession_name):
    if not top_skills:
        print("Немає даних для графіка.")
        return

    skills, counts = zip(*top_skills)

    plt.figure(figsize=(10, 6))
    plt.barh(skills, counts, color='skyblue')
    plt.xlabel('Кількість згадувань в вакансіях')
    plt.title(f'Топ-10 навичок для {profession_name.upper()}')
    plt.gca().invert_yaxis()
    plt.tight_layout()
    plt.show()

def makeDiadram(top_skills, profession_name):
    if not top_skills:
        print("немає даних для построєння діаграми.")
        return

    skills, counts = zip(*top_skills)

    plt.figure(figsize=(8, 8))
    plt.pie(counts, labels=skills, autopct='%1.1f%%', startangle=140)
    plt.title(f'Долі навичок для професії: {profession_name.upper()}')
    plt.tight_layout()
    plt.show()

def menu():
    menu_items = [
        "Ввести професію для пошуку",
        "Запустити парсинг Work.ua",
        "Подивитись збережену аналітику",
        "Вихід"
    ]

    selected = 0
    in_menu = True
    current_job = "python"

    while in_menu:
        os.system('cls')
        print("=== АНАЛІТИК ВАКАНСІЙ WORK.UA ===\n")

        for i, item in enumerate(menu_items):
            if i == selected:
                print(f">> {item}")
            else:
                print(f"   {item}")

        print("\nW/S, Enter")

        key = msvcrt.getch()

        if key in (b'\xe0', b'\x00'):
            key = msvcrt.getch()

        if key in (b'w', b'W', b'H'):
            if selected > 0:
                selected -= 1
        elif key in (b's', b'S', b'P'):
            if selected < len(menu_items) - 1:
                selected += 1
        elif key in (b'\r', b' '):
            os.system('cls')

            if selected == 0:
                temp = input("Enter profession: ")
                formatted_query = urllib.parse.quote_plus(temp.lower())
                current_job = formatted_query
                print(f"Пошук налаштован на: {current_job}")
                input("\nНатисніть Enter,щоб повернутися в меню...")

            elif selected == 1:
                clearDatabase()
                print(f"Запуск парсинга для: {current_job}...")
                findJob(current_job, max_pages=3)
                input("\nНатисніть Enter,щоб повернутися в меню...")

            elif selected == 2:
                print(f"Аналітика для професії: {current_job}\n")
                top_skills = SQLanalis(current_job)

                if top_skills:
                    print("ТОП-НАВИЧОК:")
                    for skill, count in top_skills:
                        print(f"- {skill}: {count}")

                    print("\n1. Показати горизонтальний графік")
                    print("2. показати кругову діаграму")
                    choice = input("Виберіть варіант (1 или 2): ")

                    if choice == '2':
                        makeDiadram(top_skills, current_job)
                    else:
                        makeGrafic(top_skills, current_job)
                else:
                    print("В базі немає даних. запустіть спочатку парсинг")

                input("\nНатисніть Enter,щоб повернутися в меню...")

            elif selected == 3:
                in_menu = False
                print("Вихід з програми")

if __name__ == "__main__":
    menu()