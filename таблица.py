import sqlite3
import csv


conn = sqlite3.connect('pomorskiy.db')
cursor = conn.cursor()


cursor.execute('''
CREATE TABLE IF NOT EXISTS words (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pomor_word TEXT NOT NULL UNIQUE,
    translation TEXT NOT NULL,
    example TEXT,
    source TEXT
)
''')


with open('moseev_dict.csv', 'r', encoding='utf-8') as file:
    reader = csv.reader(file, delimiter=';')
    next(reader) 
    for row in reader:
        try:
            cursor.execute(
                "INSERT INTO words (pomor_word, translation) VALUES (?, ?)",
                (row[0], row[1])
            )
        except sqlite3.IntegrityError:
            print(f"Слово {row[0]} уже есть в базе")

conn.commit()
conn.close()
print("База готова!")
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import sqlite3
from typing import Optional, List

app = FastAPI(title="Поморский словарь API")

# Разрешаем запросы с фронтенда
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Модель ответа
class WordResponse(BaseModel):
    pomor_word: str
    translation: str
    example: Optional[str] = None
    source: Optional[str] = None

# Функция для работы с базой
def get_db():
    conn = sqlite3.connect('pomorskiy.db')
    conn.row_factory = sqlite3.Row
    return conn

@app.get("/")
def root():
    return {"message": "Поморский словарь API. Используй /search?word=..."}

@app.get("/search", response_model=List[WordResponse])
def search(word: str):
    """
    Поиск слова в поморском словаре
    """
    conn = get_db()
    cursor = conn.cursor()
    
    # Ищем точное совпадение или начало слова
    cursor.execute(
        "SELECT pomor_word, translation, example, source FROM words WHERE pomor_word LIKE ?",
        (f'{word}%',)
    )
    
    results = cursor.fetchall()
    conn.close()
    
    if not results:
        raise HTTPException(status_code=404, detail="Слово не найдено")
    
    return [dict(row) for row in results]

@app.get("/random")
def random_word():
    """
    Случайное поморское слово
    """
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT pomor_word, translation FROM words ORDER BY RANDOM() LIMIT 1")
    result = cursor.fetchone()
    conn.close()
    
    if not result:
        raise HTTPException(status_code=404, detail="Нет слов в базе")
    
    return dict(result)

# Для запуска: uvicorn main:app --reload
