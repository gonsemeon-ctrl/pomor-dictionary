import sqlite3

# Подключаемся к базе (если её нет - создастся автоматически)
conn = sqlite3.connect('pomorskiy.db')
cursor = conn.cursor()

# Создаём таблицу
cursor.execute('''
CREATE TABLE IF NOT EXISTS words (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pomor_word TEXT NOT NULL UNIQUE,
    translation TEXT NOT NULL,
    example TEXT,
    source TEXT
)
''')

# Наши первые слова (взял из словаря Мосеева)
words = [
    ("вадить", "настойчиво добиваться", "", "Мосеев"),
    ("кажет", "кажется", "", "Мосеев"),
    ("малтать", "понимать", "", "Мосеев"),
    ("дородно", "хорошо, довольно", "", "Мосеев"),
    ("пошто", "почему", "", "Мосеев"),
    ("бажоный", "уважаемый человек", "", "Мосеев"),
    ("белеюшко", "ласковое обращение (дорогой)", "", "Мосеев"),
    ("ладом", "по-хорошему, качественно", "", "Мосеев"),
    ("жадоба", "желание", "", "Мосеев"),
    ("выпорок", "непослушный ребенок", "", "Мосеев"),
]

# Добавляем слова в базу
for word in words:
    try:
        cursor.execute(
            "INSERT INTO words (pomor_word, translation, example, source) VALUES (?, ?, ?, ?)",
            word
        )
        print(f"Добавлено: {word[0]}")
    except sqlite3.IntegrityError:
        print(f"Слово {word[0]} уже есть в базе")

# Сохраняем изменения и закрываем
conn.commit()
conn.close()

print("База данных создана! Добавлено слов:", len(words))
input("Нажми Enter для выхода...")