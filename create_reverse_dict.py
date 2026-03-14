import sqlite3
import re

def create_reverse_index():
    """Создаёт обратный индекс: русские слова → поморские"""
    
    conn = sqlite3.connect('pomorskiy.db')
    cursor = conn.cursor()
    
    # Создаём новую таблицу для обратного индекса
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS reverse_dict (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        russian_word TEXT NOT NULL,
        pomor_word TEXT NOT NULL,
        translation TEXT NOT NULL,
        source TEXT
    )
    ''')
    
    # Индекс для быстрого поиска
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_russian ON reverse_dict(russian_word)')
    
    # Очищаем таблицу перед заполнением
    cursor.execute('DELETE FROM reverse_dict')
    
    # Получаем все поморские слова с переводами
    cursor.execute('SELECT pomor_word, translation, source FROM words')
    rows = cursor.fetchall()
    
    added = 0
    skipped = 0
    
    print(f"📚 Обрабатываю {len(rows)} поморских слов...")
    
    for pomor_word, translation, source in rows:
        # Разбиваем русский перевод на отдельные слова
        # Убираем знаки препинания и разбиваем по пробелам
        russian_words = re.findall(r'[а-яё]+', translation.lower())
        
        for russian_word in russian_words:
            if len(russian_word) < 3:  # пропускаем короткие слова
                continue
                
            try:
                cursor.execute(
                    "INSERT INTO reverse_dict (russian_word, pomor_word, translation, source) VALUES (?, ?, ?, ?)",
                    (russian_word, pomor_word, translation, source)
                )
                added += 1
            except sqlite3.IntegrityError:
                # Проверяем, может такое сочетание уже есть?
                cursor.execute(
                    "SELECT id FROM reverse_dict WHERE russian_word = ? AND pomor_word = ?",
                    (russian_word, pomor_word)
                )
                if not cursor.fetchone():
                    # Если нет, вставляем
                    try:
                        cursor.execute(
                            "INSERT INTO reverse_dict (russian_word, pomor_word, translation, source) VALUES (?, ?, ?, ?)",
                            (russian_word, pomor_word, translation, source)
                        )
                        added += 1
                    except:
                        skipped += 1
                else:
                    skipped += 1
    
    conn.commit()
    conn.close()
    
    print(f"\n✅ Готово!")
    print(f"   Добавлено связей: {added}")
    print(f"   Пропущено (дубликаты): {skipped}")
    
    # Покажем примеры
    print("\n📝 Примеры (русское → поморское):")
    conn = sqlite3.connect('pomorskiy.db')
    cursor = conn.cursor()
    cursor.execute('''
        SELECT russian_word, pomor_word, translation 
        FROM reverse_dict 
        GROUP BY russian_word 
        ORDER BY random() 
        LIMIT 10
    ''')
    for row in cursor.fetchall():
        print(f"   {row[0]} → {row[1]} ({row[2]})")
    conn.close()

if __name__ == "__main__":
    create_reverse_index()