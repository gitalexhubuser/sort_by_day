import os
import shutil
import time
import sys
import re
from datetime import datetime

# Регулярка для распознавания папок с датами (формат YYYY-MM-DD)
DATE_PATTERN = re.compile(r'^\d{4}-\d{2}-\d{2}$')

def is_date_folder(folder_name):
    """Проверяет, является ли имя папки датой в формате YYYY-MM-DD."""
    return bool(DATE_PATTERN.match(folder_name))

def get_file_date(filepath):
    """Возвращает datetime из даты изменения файла (mtime)."""
    mtime = os.path.getmtime(filepath)
    return datetime.fromtimestamp(mtime)

def get_unique_filename(dest_dir, filename):
    """Генерирует уникальное имя файла, добавляя _1, _2, ... если нужно."""
    base, ext = os.path.splitext(filename)
    counter = 1
    new_name = filename
    while os.path.exists(os.path.join(dest_dir, new_name)):
        new_name = f"{base}_{counter}{ext}"
        counter += 1
    return new_name

def move_file_with_retry(src, dst, max_attempts=3):
    """Пытается переместить файл, повторяя при ошибках доступа."""
    for attempt in range(max_attempts):
        try:
            shutil.move(src, dst)
            return True
        except PermissionError as e:
            print(f"  ⚠️ Ошибка доступа: {e}. Попытка {attempt+1}/{max_attempts} через 1 сек...")
            time.sleep(1)
        except Exception as e:
            print(f"  ❌ Неизвестная ошибка: {e}")
            break
    print(f"  ❌ Не удалось переместить {src} -> {dst}")
    return False

def remove_empty_folders(path):
    """Рекурсивно удаляет все пустые папки внутри path (не удаляет сам path)."""
    if not os.path.isdir(path):
        return
    # Сначала обходим подпапки
    for root, dirs, files in os.walk(path, topdown=False):
        # Проверяем, не является ли корневая папка датированной - её не удаляем
        if root == path:
            continue
        # Удаляем папку, если она пуста
        if not os.listdir(root):
            try:
                os.rmdir(root)
                print(f"  🗑️ Удалена пустая папка: {root}")
            except OSError as e:
                print(f"  ⚠️ Не удалось удалить {root}: {e}")

def main(root_dir):
    if not os.path.isdir(root_dir):
        print(f"❌ Папка {root_dir} не найдена!")
        return

    print(f"📂 Обработка папки: {root_dir}\n")

    # Сначала обходим все файлы, кроме тех, что лежат в уже существующих датированных папках
    files_to_move = []
    for root, dirs, files in os.walk(root_dir):
        # Пропускаем датированные папки (их содержимое уже отсортировано)
        if is_date_folder(os.path.basename(root)):
            continue
        for file in files:
            full_path = os.path.join(root, file)
            if os.path.isfile(full_path):
                files_to_move.append(full_path)

    if not files_to_move:
        print("✅ Нет файлов для обработки (все уже в датированных папках или папка пуста).")
        # Всё равно можно попробовать удалить пустые папки
        remove_empty_folders(root_dir)
        return

    print(f"📄 Найдено файлов для перемещения: {len(files_to_move)}\n")

    for filepath in files_to_move:
        # Определяем дату файла
        try:
            file_date = get_file_date(filepath)
        except Exception as e:
            print(f"⚠️ Не удалось прочитать дату для {filepath}: {e}. Пропускаем.")
            continue

        # Имя целевой папки (в корне)
        folder_name = file_date.strftime("%Y-%m-%d")
        dest_dir = os.path.join(root_dir, folder_name)

        # Создаём папку, если её нет
        os.makedirs(dest_dir, exist_ok=True)

        # Исходное имя файла (без пути)
        filename = os.path.basename(filepath)
        # Генерируем уникальное имя в целевой папке
        new_filename = get_unique_filename(dest_dir, filename)
        dest_path = os.path.join(dest_dir, new_filename)

        print(f"📎 {filename}  ->  {folder_name}/{new_filename}")
        success = move_file_with_retry(filepath, dest_path)
        if success:
            print("  ✅ Готово")
        else:
            print("  ❌ Ошибка")

    # После перемещения удаляем пустые папки (опционально)
    print("\n🧹 Очистка пустых папок...")
    remove_empty_folders(root_dir)
    print("✅ Готово!")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        root = sys.argv[1]
    else:
        root = os.getcwd()
    main(root)
    