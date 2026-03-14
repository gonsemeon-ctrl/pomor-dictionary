from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse  
from pydantic import BaseModel
import sqlite3
from typing import Optional, List

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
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

# ✅ ГЛАВНАЯ СТРАНИЦА (это должно быть)
@app.get("/", response_class=HTMLResponse)
async def read_root():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()

@app.get("/search", response_model=List[WordResponse])
def search(word: str):
    conn = get_db()
    cursor = conn.cursor()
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
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT pomor_word, translation FROM words ORDER BY RANDOM() LIMIT 1")
    result = cursor.fetchone()
    conn.close()
    if not result:
        raise HTTPException(status_code=404, detail="Нет слов в базе")
    return dict(result)


# Новый эндпоинт для перевода с русского
@app.get("/translate", response_model=List[dict])
def translate_from_russian(word: str = Query(..., description="Русское слово")):
    """
    Перевод с русского на поморский
    """
    conn = get_db()
    cursor = conn.cursor()
    
    # Ищем точное совпадение или начало слова
    cursor.execute('''
        SELECT pomor_word, translation, source 
        FROM reverse_dict 
        WHERE russian_word LIKE ? 
        GROUP BY pomor_word
        ORDER BY 
            CASE 
                WHEN russian_word = ? THEN 0 
                ELSE 1 
            END,
            length(pomor_word)
        LIMIT 20
    ''', (f'{word}%', word))
    
    results = cursor.fetchall()
    conn.close()
    
    if not results:
        raise HTTPException(status_code=404, detail="Слово не найдено")
    
    return [
        {"pomor_word": r[0], "translation": r[1], "source": r[2]} 
        for r in results
    ]

# Новый эндпоинт для случайного русского слова
@app.get("/random-russian")
def random_russian_word():
    """
    Случайное русское слово для перевода
    """
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT russian_word, pomor_word, translation 
        FROM reverse_dict 
        GROUP BY russian_word 
        ORDER BY RANDOM() 
        LIMIT 1
    ''')
    result = cursor.fetchone()
    conn.close()
    
    if not result:
        raise HTTPException(status_code=404, detail="Нет слов в базе")
    
    return {
        "russian_word": result[0], 
        "pomor_word": result[1], 
        "translation": result[2]
    }

# Для запуска: uvicorn бэкенд2:app --reload

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)