from pyngrok import ngrok
import subprocess
import time
import webbrowser

# Запускаем наш сервер (если он ещё не запущен)
print("🚀 Запускаем сервер...")
# Проверяем, не запущен ли уже сервер
import socket
sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
result = sock.connect_ex(('127.0.0.1', 8000))
if result != 0:
    # Сервер не запущен - запускаем
    subprocess.Popen([
        "C:\\Users\\VERA\\AppData\\Local\\Programs\\Python\\Python313\\python.exe",
        "-m", "uvicorn", "бэкенд2:app", "--host", "0.0.0.0", "--port", "8000"
    ])
    print("⏳ Ждём 5 секунд запуска сервера...")
    time.sleep(5)
else:
    print("✅ Сервер уже запущен")
sock.close()

# Создаём публичный туннель
print("🔗 Создаём публичный доступ...")
public_url = ngrok.connect(8000)
print(f"\n🌐 Публичный адрес твоего сайта: {public_url}")
print("\n📱 Отправь эту ссылку друзьям!")
print("💡 Ссылка будет работать, пока эта программа запущена")
print("❌ Нажми Ctrl+C для остановки\n")

# Открываем в браузере
webbrowser.open(public_url)

# Держим программу запущенной
try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    print("\n👋 Останавливаем туннель...")
    ngrok.kill()