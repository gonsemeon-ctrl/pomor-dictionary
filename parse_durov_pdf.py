import sqlite3
import re
import PyPDF2

def extract_words_from_pdf(pdf_path):
    """
    Извлекает словарные статьи из PDF И.М. Дурова
    """
    words = []
    
    print(f"📖 Открываю PDF: {pdf_path}")
    
    with open(pdf_path, 'rb') as file:
        reader = PyPDF2.PdfReader(file)
        total_pages = len(reader.pages)
        
        print(f"📄 Всего страниц: {total_pages}")
        
        for page_num in range(total_pages):
            page = reader.pages[page_num]
            text = page.extract_text()
            
            if page_num % 50 == 0:
                print(f"⏳ Обрабатываю страницу {page_num}/{total_pages}...")
            
            if not text:
                continue
                
            # Разбиваем на строки
            lines = text.split('\n')
            
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                
                # Пропускаем служебные строки
                if re.match(r'^\d+$', line):  # номера страниц
                    continue
                if len(line) < 2:  # слишком короткие
                    continue
                
                # Ищем словарные статьи (обычно слово выделено заглавными или жирным)
                # В PDF это сложно, поэтому используем эвристику
                
                # Вариант 1: слово в начале строки заглавными буквами
                match = re.match(r'^([А-ЯЁ]+(?:[-\s][А-ЯЁ]+)?)\s*[–—\-–]\s*(.+)', line)
                if match:
                    word = match.group(1).strip().lower()
                    definition = match.group(2).strip()
                    words.append((word, definition, "", "Дуров"))
                    continue
                
                # Вариант 2: слово отделено тире
                match = re.match(r'^([а-яё]+(?:[-\s][а-яё]+)?)\s*[–—\-–]\s*(.+)', line, re.IGNORECASE)
                if match:
                    word = match.group(1).strip().lower()
                    definition = match.group(2).strip()
                    words.append((word, definition, "", "Дуров"))
                    continue
                
                # Вариант 3: слово с пометой (обычно в скобках)
                match = re.match(r'^([а-яё]+)\s*\([^)]+\)\s*[–—\-–]\s*(.+)', line, re.IGNORECASE)
                if match:
                    word = match.group(1).strip().lower()
                    definition = match.group(2).strip()
                    words.append((word, definition, "", "Дуров"))
    
    print(f"✅ Найдено {len(words)} словарных статей")
    return words

def save_to_database(words):
    """
    Сохраняет слова в SQLite
    """
    conn = sqlite3.connect('pomorskiy.db')
    cursor = conn.cursor()
    
    added = 0
    skipped = 0
    
    print("\n💾 Сохраняю в базу данных...")
    
    for word in words:
        try:
            cursor.execute(
                "INSERT INTO words (pomor_word, translation, example, source) VALUES (?, ?, ?, ?)",
                word
            )
            added += 1
            if added % 100 == 0:
                print(f"  Добавлено {added} слов...")
        except sqlite3.IntegrityError:
            skipped += 1
    
    conn.commit()
    conn.close()
    
    print(f"\n📊 Результат:")
    print(f"   ✅ Добавлено новых: {added}")
    print(f"   ⏭️  Уже были: {skipped}")
    print(f"   📚 Всего в базе: {added + 50} (примерно)")

def main():
    pdf_file = "slovar_durov.pdf"  # Имя файла, который ты скачал
    
    # Проверяем, есть ли файл
    import os
    if not os.path.exists(pdf_file):
        print(f"❌ Файл {pdf_file} не найден в текущей папке!")
        print("   Текущая папка:", os.getcwd())
        print("\n   Положи файл сюда и перезапусти.")
        return
    
    # Извлекаем слова
    words = extract_words_from_pdf(pdf_file)
    
    if words:
        # Сохраняем в базу
        save_to_database(words)
        
        # Сохраняем также в CSV на всякий случай
        import csv
        with open('durov_dict.csv', 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f, delimiter=';')
            writer.writerow(['pomor_word', 'translation', 'example', 'source'])
            writer.writerows(words)
        print("\n📄 Также сохранено в durov_dict.csv")
    else:
        print("❌ Не удалось извлечь слова. Возможно, другой формат PDF.")
        print("   Попробуем альтернативный способ...")
        
        # Альтернативный способ - просто скопировать текст
        print("\n📝 Открываю PDF для ручного копирования...")
        os.startfile(pdf_file)

if __name__ == "__main__":
    # Устанавливаем нужные библиотеки, если их нет
    import subprocess
    import sys
    
    try:
        import PyPDF2
    except ImportError:
        print("📦 Устанавливаю PyPDF2...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "PyPDF2"])
        import PyPDF2
    
    main()