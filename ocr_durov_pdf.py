import os
import sys
import sqlite3
import re
import csv
import shutil
from tqdm import tqdm
import pandas as pd
from pathlib import Path

# ================= НАСТРОЙКИ =================
# Путь к Tesseract (раскомментируй и укажи свой путь, если нужно)
TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# Путь к твоему PDF (укажи правильное имя файла)
PDF_PATH = "slovar_durov.pdf"  # или "2011_20220313.pdf", "Дуров.pdf"

# Временная папка для изображений (используем папку в Temp, чтобы избежать проблем с правами)
TEMP_IMG_DIR = os.path.join(os.environ.get('TEMP', 'C:\\temp'), 'pomor_ocr_pages')

# Язык распознавания (rus + возможно eng для цифр)
OCR_LANG = 'rus'

# Режим распознавания Tesseract
# --psm 6 = единый текстовый блок, --psm 3 = автоматический
TESSERACT_CONFIG = '--psm 6'

# Минимальная длина слова (короткие пропускаем)
MIN_WORD_LENGTH = 2

# ================= ПРОВЕРКА ЗАВИСИМОСТЕЙ =================
def check_dependencies():
    """Проверяет, установлены ли все необходимые библиотеки"""
    missing = []
    try:
        import pytesseract
    except ImportError:
        missing.append('pytesseract')
    
    try:
        from pdf2image import convert_from_path
    except ImportError:
        missing.append('pdf2image')
    
    try:
        import PIL
    except ImportError:
        missing.append('Pillow')
    
    try:
        import tqdm
    except ImportError:
        missing.append('tqdm')
    
    try:
        import pandas
    except ImportError:
        missing.append('pandas')
    
    if missing:
        print("❌ Отсутствуют необходимые библиотеки:")
        for lib in missing:
            print(f"   - {lib}")
        print("\nУстанови их командой:")
        print(f'"{sys.executable}" -m pip install ' + ' '.join(missing))
        return False
    return True

# ================= НАСТРОЙКА TESSERACT =================
def setup_tesseract():
    """Настраивает путь к Tesseract"""
    try:
        import pytesseract
        
        # Если указан явный путь, используем его
        if os.path.exists(TESSERACT_PATH):
            pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH
            print(f"✅ Tesseract найден по пути: {TESSERACT_PATH}")
            return True
        
        # Ищем в стандартных местах
        possible_paths = [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
            r"C:\Tesseract-OCR\tesseract.exe"
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                pytesseract.pytesseract.tesseract_cmd = path
                print(f"✅ Tesseract найден по пути: {path}")
                return True
        
        # Проверяем, доступен ли tesseract через PATH
        try:
            import subprocess
            result = subprocess.run(['tesseract', '--version'], 
                                   capture_output=True, text=True)
            if result.returncode == 0:
                print("✅ Tesseract доступен через PATH")
                return True
        except:
            pass
        
        print("❌ Tesseract не найден!")
        print("   Установи Tesseract с UB Mannheim:")
        print("   https://github.com/UB-Mannheim/tesseract/wiki")
        print("   ИЛИ укажи правильный путь в TESSERACT_PATH")
        return False
        
    except Exception as e:
        print(f"❌ Ошибка при настройке Tesseract: {e}")
        return False

# ================= ПРОВЕРКА PDF =================
def find_pdf():
    """Ищет PDF-файл с возможными именами"""
    possible_names = [
        "slovar_durov.pdf",
        "Дуров.pdf",
        "durov.pdf", 
        "2011_20220313.pdf",
        "Словарь Дурова.pdf"
    ]
    
    for name in possible_names:
        if os.path.exists(name):
            print(f"✅ Найден файл: {name}")
            return name
    
    print("❌ PDF-файл не найден!")
    print("   Искал:")
    for name in possible_names:
        print(f"   - {name}")
    print("\n   Положи файл в папку и перезапусти.")
    return None

# ================= ОСНОВНЫЕ ФУНКЦИИ =================
def setup_environment():
    """Создаёт временную папку с правильными правами"""
    try:
        if os.path.exists(TEMP_IMG_DIR):
            shutil.rmtree(TEMP_IMG_DIR, ignore_errors=True)
        os.makedirs(TEMP_IMG_DIR, exist_ok=True)
        print(f"✅ Временная папка: {TEMP_IMG_DIR}")
        
        # Проверяем, можем ли писать в папку
        test_file = os.path.join(TEMP_IMG_DIR, 'test.txt')
        with open(test_file, 'w') as f:
            f.write('test')
        os.remove(test_file)
        print("✅ Права на запись есть")
        return True
    except Exception as e:
        print(f"❌ Не удалось создать временную папку: {e}")
        print("   Попробуй указать другой путь в TEMP_IMG_DIR")
        return False

def pdf_to_images(pdf_path):
    from pdf2image import convert_from_path
    images = convert_from_path(
        pdf_path, 
        dpi=300,
        fmt='jpeg',
        output_folder=TEMP_IMG_DIR,
        grayscale=True,
        poppler_path=r"C:\poppler\bin"   # ← ЭТО КЛЮЧЕВАЯ СТРОКА
    )
    return images

def extract_text_from_image(image, page_num):
    """Извлекает текст из одного изображения"""
    import pytesseract
    from PIL import Image
    
    try:
        # Увеличиваем резкость для лучшего распознавания
        from PIL import ImageEnhance
        enhancer = ImageEnhance.Contrast(image)
        image = enhancer.enhance(2.0)
        
        # Распознаём текст
        text = pytesseract.image_to_string(
            image, 
            lang=OCR_LANG,
            config=TESSERACT_CONFIG
        )
        return text
    except Exception as e:
        print(f"⚠️ Ошибка на странице {page_num}: {e}")
        return ""

def parse_dictionary_entries(text):
    """
    Парсит распознанный текст в словарные статьи
    """
    entries = []
    
    # Разбиваем на строки
    lines = text.split('\n')
    
    for line in lines:
        line = line.strip()
        if not line or len(line) < 3:
            continue
        
        # Пропускаем явный мусор
        if re.match(r'^\d+$', line):  # номера страниц
            continue
        if re.match(r'^Стр\.?\s*\d+', line, re.IGNORECASE):
            continue
        if len(line) > 200:  # слишком длинные строки (не словарная статья)
            continue
        
        # Ищем паттерн "слово – значение" с разными типами тире
        patterns = [
            r'^([А-ЯЁа-яё]+(?:[-\s][А-ЯЁа-яё]+)?)\s*[–—-]\s*(.+)',
            r'^([А-ЯЁа-яё]+(?:[-\s][А-ЯЁа-яё]+)?)\s*[:]\s*(.+)',
            r'^([А-ЯЁа-яё]+(?:[-\s][А-ЯЁа-яё]+)?)\s*[|]\s*(.+)'
        ]
        
        for pattern in patterns:
            match = re.match(pattern, line)
            if match:
                word = match.group(1).strip().lower()
                definition = match.group(2).strip()
                
                # Очищаем от лишних символов
                word = re.sub(r'[^\w\s-]', '', word)
                definition = re.sub(r'[^\w\s.,!?:;-]', '', definition)
                
                # Проверяем, что слово нормальной длины
                if word and definition and len(word) >= MIN_WORD_LENGTH:
                    entries.append((word, definition, "", "Дуров (OCR)"))
                break
    
    return entries

def save_to_database(entries):
    """Сохраняет слова в базу данных"""
    if not entries:
        print("⚠️ Нет слов для сохранения")
        return 0, 0
    
    conn = sqlite3.connect('pomorskiy.db')
    cursor = conn.cursor()
    
    added = 0
    skipped = 0
    
    print(f"\n💾 Сохраняю {len(entries)} слов в базу...")
    
    # Используем executemany для скорости
    for i in range(0, len(entries), 1000):  # по 1000 записей
        batch = entries[i:i+1000]
        for word in tqdm(batch, desc=f"Пакет {i//1000 + 1}"):
            try:
                cursor.execute(
                    "INSERT OR IGNORE INTO words (pomor_word, translation, example, source) VALUES (?, ?, ?, ?)",
                    word
                )
                if cursor.rowcount > 0:
                    added += 1
                else:
                    skipped += 1
            except Exception as e:
                skipped += 1
        
        conn.commit()
    
    conn.close()
    return added, skipped

# ================= ОСНОВНАЯ ФУНКЦИЯ =================
def main():
    print("=" * 60)
    print("📚 OCR СЛОВАРЯ ДУРОВА")
    print("=" * 60)
    
    # Проверяем зависимости
    if not check_dependencies():
        input("\nНажми Enter для выхода...")
        return
    
    # Настраиваем Tesseract
    if not setup_tesseract():
        input("\nНажми Enter для выхода...")
        return
    
    # Ищем PDF
    pdf_file = find_pdf()
    if not pdf_file:
        input("\nНажми Enter для выхода...")
        return
    
    # Создаём временную папку
    if not setup_environment():
        input("\nНажми Enter для выхода...")
        return
    
    try:
        # Конвертируем PDF в изображения
        images = pdf_to_images(pdf_file)
        if not images:
            return
        
        all_entries = []
        
        # Обрабатываем каждую страницу
        print("\n🔍 Распознаю текст на страницах...")
        print("   (Это займёт 30-60 минут)")
        
        for i, image in enumerate(tqdm(images, desc="Страницы")):
            text = extract_text_from_image(image, i+1)
            
            # Парсим словарные статьи
            entries = parse_dictionary_entries(text)
            all_entries.extend(entries)
            
            # Показываем прогресс каждые 50 страниц
            if (i+1) % 50 == 0:
                print(f"\n📊 На странице {i+1} найдено {len(entries)} слов")
                print(f"   Всего найдено: {len(all_entries)}")
                
                # Сохраняем промежуточные результаты
                df = pd.DataFrame(all_entries, 
                                 columns=['pomor_word', 'translation', 'example', 'source'])
                df.to_csv('ocr_progress.csv', index=False, encoding='utf-8-sig')
        
        print(f"\n🎉 Всего найдено словарных статей: {len(all_entries)}")
        
        if all_entries:
            # Сохраняем полный результат в CSV
            csv_file = 'durov_ocr_full.csv'
            df = pd.DataFrame(all_entries, 
                             columns=['pomor_word', 'translation', 'example', 'source'])
            df.to_csv(csv_file, index=False, encoding='utf-8-sig')
            print(f"📄 Результат сохранён в {csv_file}")
            
            # Сохраняем в базу данных
            added, skipped = save_to_database(all_entries)
            print(f"\n📊 База данных:")
            print(f"   ✅ Добавлено новых: {added}")
            print(f"   ⏭️  Уже были: {skipped}")
            
            # Показываем примеры
            print("\n📝 Примеры распознанных слов:")
            unique_words = list(set([w[0] for w in all_entries]))
            for i in range(min(20, len(unique_words))):
                word = unique_words[i]
                trans = next(w[1] for w in all_entries if w[0] == word)
                print(f"   {word} → {trans[:50]}...")
        else:
            print("❌ Не найдено ни одного слова. Возможно, проблемы с распознаванием.")
        
    except KeyboardInterrupt:
        print("\n\n⚠️ Прервано пользователем")
    except Exception as e:
        print(f"\n❌ Неожиданная ошибка: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Спрашиваем, удалять ли временные файлы
        print("\n" + "=" * 60)
        answer = input("🧹 Удалить временные изображения? (да/нет): ").strip().lower()
        if answer in ['да', 'yes', 'y', 'д', 'l']:
            try:
                shutil.rmtree(TEMP_IMG_DIR, ignore_errors=True)
                print("✅ Временные файлы удалены")
            except:
                print("⚠️ Не удалось удалить временные файлы")
        
        input("\nНажми Enter для выхода...")

if __name__ == "__main__":
    main()