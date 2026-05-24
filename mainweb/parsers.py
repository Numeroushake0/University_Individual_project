import cloudscraper
from bs4 import BeautifulSoup
import json
import os
from google import genai
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

client = genai.Client(api_key=GEMINI_API_KEY)

def parse_product_data(url):
    try:
        print(f"DEBUG: Починаємо парсинг URL: {url}")
        
        scraper = cloudscraper.create_scraper() 
        response = scraper.get(url, timeout=15)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, 'html.parser')
        text_content = soup.get_text(separator=' ', strip=True)
        text_content = text_content[:25000]

        prompt = f"""
        Ти - експерт з комп'ютерного "заліза". Я дам тобі текст зі сторінки інтернет-магазину.
        Твоя задача - витягнути з нього характеристики товару і повернути ВИКЛЮЧНО у форматі JSON.
        Не пиши ніякого текста до або після JSON.

        Ось ключі, які мають бути в JSON:
        - "name": повна офіційна назва товару (як на сторінці)
        - "price": число (ціна товару, шукай біля слів "грн", "₴" або "Купити". Поверни ТІЛЬКИ цифри без пробілів, наприклад 32649) або null
        - "desc": короткий технічний опис товару (до 300 символів, українською)
        - "socket": рядок (наприклад "AM5", "LGA1700") або null
        - "power_w": число (потужність або споживання у Ватах, тільки цифри, наприклад 750, 115) або null
        - "color": рядок (вибери одне з: "Black", "White", "Silver", "RGB") або null

        Текст сторінки:
        {text_content}
        """

        print("DEBUG: Відправляємо запит до Gemini...")
        ai_response = client.models.generate_content(
            model='gemini-2.5-flash-lite',
            contents=prompt
        )

        result_text = ai_response.text.strip()
        
        if result_text.startswith('```json'):
            result_text = result_text[7:-3].strip()
        elif result_text.startswith('```'):
            result_text = result_text[3:-3].strip()

        parsed_data = json.loads(result_text)
        print(f"DEBUG: Gemini успішно повернув дані: {parsed_data}")
        
        return parsed_data

    except Exception as e:
        print(f"DEBUG: Помилка парсингу: {e}")
        return {}

def generate_build_review(build_parts, total_price):
    try:
        print("DEBUG: Формуємо запит до ШІ для аналізу збірки...")
        
        parts_text = ""
        for cat, item in build_parts.items():
            parts_text += f"- {cat}: {item.name} ({item.price} ₴)\n"
            
        prompt = f"""
        Ти - професійний та доброзичливий експерт-консультант з підбору комп'ютерного заліза.
        Наша sistema автоматично підібрала для користувача такий комп'ютер:
        
        {parts_text}
        Загальна вартість всієї збірки: {total_price} ₴
        
        Напиши короткий, але ємний експертний огляд цієї збірки українською мовою (рівно 4-5 речень). 
        Похвали вдалі рішення (баланс, вибір сокета чи запас БЖ), поясни для яких задач цей ПК підійде найкраще, та дай одну корисну пораду.
        Пиши єдиним текстовим абзацом, без списків.
        """

        ai_response = client.models.generate_content(
            model='gemini-2.5-flash-lite',
            contents=prompt
        )
        return ai_response.text.strip()
        
    except Exception as e:
        print(f"DEBUG: Помилка ШІ-консультанта: {e}")
        return "Не вдалося завантажити автоматичний аналіз ШІ для цієї збірки."