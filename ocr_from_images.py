import os
import sqlite3
import pytesseract
import re
from PIL import Image
from tqdm import tqdm

# Путь к Tesseract (если не в PATH)
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# Папка с изображениями
IMAGE_FOLDER = "pages"

# Подключение к базе
conn = sqlite3.connect('pomorskiy.db')
cursor = conn.cursor()

# Создаём таблицу, если нет
cursor.execute('''
CREATE TABLE IF NOT EXISTS words (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pomor_word TEXT NOT NULL UNIQUE,
    translation TEXT NOT NULL,
    example TEXT,
    source TEXT
)
''')

def parse_entries(text):
    entries = []
    lines = text.split('\n')
    for line in lines:
        line = line.strip()
        if not line or len(line) < 3:
            continue
        match = re.match(r'^([А-ЯЁа-яё]+(?:[-\s][А-ЯЁа-яё]+)?)\s*[–—-]\s*(.+)', line)
        if match:
            word = match.group(1).strip().lower()
            definition = match.group(2).strip()
            word = re.sub(r'[^\w\s-]', '', word)
            definition = re.sub(r'[^\w\s.,!?:;-]', '', definition)
            if word and definition and len(word) > 1:
                entries.append((word, definition, "", "Дуров (OCR)"))
    return entries

# Получаем список файлов
images = sorted([f for f in os.listdir(IMAGE_FOLDER) if f.endswith('.jpg')])

print(f"📸 Найдено {len(images)} изображений")

if len(images) == 0:
    print("❌ Нет изображений в папке pages!")
    exit()

all_entries = []

for i, img_file in enumerate(tqdm(images, desc="Распознавание")):
    img_path = os.path.join(IMAGE_FOLDER, img_file)
    image = Image.open(img_path)
    text = pytesseract.image_to_string(image, lang='rus', config='--psm 6')
    entries = parse_entries(text)
    all_entries.extend(entries)

print(f"\n🎉 Найдено словарных статей: {len(all_entries)}")

# Сохраняем в базу
added = 0
skipped = 0
for word in tqdm(all_entries, desc="Сохранение"):
    try:
        cursor.execute(
            "INSERT OR IGNORE INTO words (pomor_word, translation, example, source) VALUES (?, ?, ?, ?)",
            word
        )
        if cursor.rowcount > 0:
            added += 1
        else:
            skipped += 1
    except:
        skipped += 1

conn.commit()
conn.close()

print(f"\n✅ Добавлено новых: {added}")
print(f"⏭️  Пропущено (дубликаты): {skipped}")