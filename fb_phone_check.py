from requests import Session
import json
import time
import tkinter as tk
from tkinter import filedialog
import uuid

class FBPhoneChecker:
    def __init__(self):
        self.session = Session()

        # === НАЛАШТУВАННЯ КОРИСТУВАЧА ===
        # Інструкція: Відкрийте Facebook -> сторінка відновлення пароля. https://www.facebook.com/login/identify/
        # Використовуйте DevTools (F12) -> Network -> знайдіть запит до 'graphql'.
        # Скопіюйте наступні значення з заголовків (Headers) та Payload:
        
        self.doc_id = "ВСТАВТЕ_DOC_ID_ТУТ"          # Наприклад: "26118672054485081"
        self.lsd = "ВСТАВТЕ_LSD_ТУТ"                # Наприклад: "AdTDI..."
        self.x_asbd_id = "359341"                   # Зазвичай статичний, але краще перевірити
        
        self.headers = {
            "accept": "*/*",
            "content-type": "application/x-www-form-urlencoded",
            "origin": "https://www.facebook.com",
            "referer": "https://www.facebook.com/login/identify/",
            "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36...",
            "x-fb-lsd": self.lsd,
            "x-asbd-id": self.x_asbd_id,
        }

        self.cookies = {
            "datr": "ВСТАВТЕ_DATR_ТУТ",
            "sb": "ВСТАВТЕ_SB_ТУТ",
            "fr": "ВСТАВТЕ_FR_ТУТ",
        }

    def check_phone(self, phone: str) -> bool:
        url = "https://www.facebook.com/api/graphql/"

        payload = {
            "av": "0",
            "__aaid": "0",
            "__user": "0",
            "__a": "1",
            "dpr": "1",
            "lsd": self.lsd,
            "fb_api_caller_class": "RelayModern",
            "fb_api_req_friendly_name": self.friendly_name,
            "variables": json.dumps({
                "params": {
                    "cipher_text": None,
                    "context": "recover",
                    "event_request_id": str(uuid.uuid4()),
                    "friend_name": "",
                    "search_query": phone,
                    "waterfall_id": str(uuid.uuid4())
                }
            }),
            "doc_id": self.doc_id,
            "server_timestamps": "true"
        }

        try:
            response = self.session.post(url, headers=self.headers, cookies=self.cookies, data=payload, timeout=15)

            if response.status_code != 200:
                return False

            raw = response.text.strip()
            if raw.startswith("for (;;);"):
                raw = raw[9:]

            data = json.loads(raw)

            search_data = data.get("data", {}).get("caa_ar_fb_account_search", {})

            accounts = search_data.get("accounts", [])
            num_results = search_data.get("num_results_shown", 0)

            # Найнадійніша перевірка
            if len(accounts) > 0 or num_results > 0:
                return True

            # Якщо є явна помилка "Обліковий запис не знайдено"
            error_content = search_data.get("error_content", {})
            if error_content and "не знайдено" in str(error_content.get("description", "")).lower():
                return False

            return False

        except Exception:
            return False

def select_input_file():
    root = tk.Tk()
    root.withdraw()
    path = filedialog.askopenfilename(
        title="Обери файл з номерами телефонів",
        filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
    )
    root.destroy()
    return path


def select_output_file(title, default_name):
    root = tk.Tk()
    root.withdraw()
    path = filedialog.asksaveasfilename(
        title=title,
        defaultextension=".txt",
        initialfile=default_name,
        filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
    )
    root.destroy()
    return path


def main():
    print("=== Facebook Phone Checker (GraphQL 2026) ===\n")

    input_file = select_input_file()
    if not input_file:
        print("Файл не обрано. Завершення.")
        return

    # Вихідні файли
    found_file = select_output_file("Зберегти ЗАРЕЄСТРОВАНІ номери", "found_registered.txt")
    not_found_file = select_output_file("Зберегти НЕЗАРЕЄСТРОВАНІ номери", "not_found.txt")

    if not found_file or not not_found_file:
        print("Не обрано вихідні файли. Завершення.")
        return

    # Читання номерів
    with open(input_file, "r", encoding="utf-8") as f:
        numbers = [line.strip() for line in f ]

    total = len(numbers)
    print(f"Знайдено {total} номерів для перевірки.\n")

    checker = FBPhoneChecker()

    found = []
    not_found = []

    for i, number in enumerate(numbers, 1):
        print(f"[{i}/{total}] Перевіряємо {number} ... ", end="", flush=True)

        is_registered = checker.check_phone(number)

        if is_registered:
            print("✓ ЗАРЕЄСТРОВАНО")
            found.append(number)
        else:
            print("✗ не знайдено")
            not_found.append(number)

        # Затримка, щоб не отримати бан
        if i < total:
            wait = 7 if i % 5 == 0 else 5   # кожні 5 номерів — довша пауза
            print(f"    Очікування {wait} сек...")
            time.sleep(wait)

    # Запис у файли
    with open(found_file, "w", encoding="utf-8") as f:
        f.write("\n".join(found) + "\n")

    with open(not_found_file, "w", encoding="utf-8") as f:
        f.write("\n".join(not_found) + "\n")

    print("\n=== ГОТОВО ===")
    print(f"Перевірено: {total}")
    print(f"Зареєстровано: {len(found)}  → {found_file}")
    print(f"Не зареєстровано: {len(not_found)} → {not_found_file}")


if __name__ == "__main__":
    main()
