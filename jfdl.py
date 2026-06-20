import os
import time
import requests

# --- НАСТРОЙКИ ---
# Ссылка на постоянно обновляемый текстовый файл со списком треков
ALL_TXT_URL = "https://music.1014.org/.all.txt"

BASE_URL = "https://music.1014.org/" # Базовый URL для скачивания музыки
OUTPUT_DIR = "music_downloads"       # Главная папка для сохранения на ПК
LOG_FILE = "download_history.txt"    # Файл лога
CRAWL_DELAY = 10                     # Задержка 10 секунд (вежливый режим из robots.txt)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

# Известные префиксы для правильной сортировки по папкам на ПК
CATEGORIES = ["Alone", "Jams", "Consume", "Songs"]

def log_message(message):
    """Вывод в консоль и запись в файл лога."""
    print(message)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as log:
            log.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} - {message}\n")
    except Exception:
        pass

def parse_and_download():
    log_message(f"[+] Получение свежего списка файлов из {ALL_TXT_URL}...")
    
    # 1. СКАЧИВАЕМ АКТУАЛЬНЫЙ .all.txt С СЕРВЕРА
    try:
        response = requests.get(ALL_TXT_URL, headers=HEADERS, timeout=20)
        response.raise_for_status()
        # Разбиваем полученный текст на строки
        lines = response.text.splitlines()
    except requests.RequestException as e:
        log_message(f"[-] КРИТИЧЕСКАЯ ОШИБКА: Не удалось загрузить список треков: {e}")
        return

    log_message(f"[+] Список успешно загружен. Строк для анализа: {len(lines)}")
    downloaded_count = 0
    skipped_count = 0

    # 2. АНАЛИЗИРУЕМ СТРОКИ И СКАЧИВАЕМ МУЗЫКУ
    for index, line in enumerate(lines):
        line = line.strip()
        if not line:
            continue
            
        # Разбиваем строку по знакам табуляции или пробелам
        parts = line.split('\t') if '\t' in line else line.split()
        
        file_path = None
        # Ищем блок, который заканчивается на аудио-расширение
        for part in parts:
            part_clean = part.strip()
            if part_clean.lower().endswith(('.mp3', '.wav', '.ogg')):
                file_path = part_clean
                break
        
        if not file_path:
            continue

        # Определяем папку для красивой сортировки на вашем ПК
        category_folder = "Other"  # Папка по умолчанию
        for cat in CATEGORIES:
            if file_path.startswith(cat):
                category_folder = cat
                break
        
        # Формируем конечную локальную папку на диске (например: music_downloads/Alone)
        target_dir = os.path.join(OUTPUT_DIR, category_folder)
        if not os.path.exists(target_dir):
            os.makedirs(target_dir)

        # Строим правильную ссылку для сервера (чистая склейка без дублирования)
        clean_base = BASE_URL.rstrip('/')
        clean_file = file_path.lstrip('/')
        full_url = f"{clean_base}/{clean_file}"
        
        # Путь для сохранения файла на вашем компьютере
        file_name = os.path.basename(file_path)
        local_save_path = os.path.join(target_dir, file_name)
        
        # 3. ПРОВЕРКА НА ДОКАЧКУ (УЖЕ СКАЧЕН ИЛИ НЕТ)
        # Если файл физически существует в папке категории и его размер больше нуля — пропускаем
        if os.path.exists(local_save_path) and os.path.getsize(local_save_path) > 0:
            skipped_count += 1
            # Чтобы не спамить в консоль тысячами строк, выводим только каждый сотый пропуск
            if skipped_count % 100 == 0 or index < 5: 
                print(f"[{index + 1}] Уже скачан (пропуск): [{category_folder}] -> {file_name}")
            continue

        log_message(f"[{index + 1}] Скачивание: {file_name} -> локально в паку: {category_folder}")
        
        try:
            # Скачиваем сам аудиофайл
            with requests.get(full_url, headers=HEADERS, stream=True, timeout=20) as audio_response:
                audio_response.raise_for_status()
                
                with open(local_save_path, "wb") as music_file:
                    for chunk in audio_response.iter_content(chunk_size=8192):
                        if chunk:
                            music_file.write(chunk)
                            
            log_message(f"[V] Успешно сохранен: {local_save_path}")
            downloaded_count += 1
            
            # Вежливое ожидание в 10 секунд перед следующим файлом
            print(f"Ожидание {CRAWL_DELAY} сек...")
            time.sleep(CRAWL_DELAY)
            
        except requests.RequestException as e:
            log_message(f"[X] Ошибка при скачивании {file_name} (URL: {full_url}): {e}")
            continue

    log_message(f"\n[+] Сессия завершена. Скачано новых файлов: {downloaded_count}, Обнаружено и пропущено старых: {skipped_count}")

if __name__ == "__main__":
    parse_and_download()