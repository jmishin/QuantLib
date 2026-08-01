import os
import re
import zipfile
import shutil

def total_clean_unlock(input_file, output_file):
    temp_dir = "temp_excel_final"
    
    if not os.path.exists(input_file):
        print(f"Ошибка: Файл '{input_file}' не найден.")
        return

    try:
        with zipfile.ZipFile(input_file, 'r') as zip_ref:
            zip_ref.extractall(temp_dir)
        
        # Регулярные выражения для полного удаления тегов защиты
        sheet_protect_re = re.compile(r'<sheetProtection[^>]*?/>|<sheetProtection[^>]*?>.*?</sheetProtection>', re.DOTALL)
        wb_protect_re = re.compile(r'<workbookProtection[^>]*?/>|<workbookProtection[^>]*?>.*?</workbookProtection>', re.DOTALL)
        
        # Регулярные выражения для очистки флагов блокировки внутри других тегов
        # (удаляем lockStructure="1", lockWindows="1", protected="1" и т.д.)
        lock_attr_re = re.compile(r'\s(lockStructure|lockWindows|lockRevision|protected|shwProtection)=\"[01]|true|false\"', re.IGNORECASE)

        # 1. Чистим файлы листов
        ws_dir = os.path.join(temp_dir, 'xl', 'worksheets')
        if os.path.exists(ws_dir):
            for filename in os.listdir(ws_dir):
                if filename.endswith('.xml'):
                    file_path = os.path.join(ws_dir, filename)
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                    
                    # Удаляем тег защиты и любые атрибуты блокировки
                    content = sheet_protect_re.sub('', content)
                    content = lock_attr_re.sub('', content)
                    
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(content)
            print("Базовая защита листов полностью удалена.")

        # 2. Чистим глобальную структуру книги (workbook.xml) — именно здесь сидит триггер возврата защиты
        workbook_path = os.path.join(temp_dir, 'xl', 'workbook.xml')
        if os.path.exists(workbook_path):
            with open(workbook_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            content = wb_protect_re.sub('', content)
            content = lock_attr_re.sub('', content)
            
            # Дополнительно ищем теги <workbookView>, которые могут принудительно включать защиту при фокусе
            content = re.sub(r'<workbookView([^>]*?)>', lambda m: '<workbookView' + lock_attr_re.sub('', m.group(1)) + '>', content)
            
            with open(workbook_path, 'w', encoding='utf-8') as f:
                f.write(content)
            print("Глобальные триггеры активации защиты в книге зачищены.")

        # 3. Собираем архив обратно
        with zipfile.ZipFile(output_file, 'w', compression=zipfile.ZIP_DEFLATED) as zip_out:
            for root_dir, _, files in os.walk(temp_dir):
                for file in files:
                    full_path = os.path.join(root_dir, file)
                    arc_name = os.path.relpath(full_path, temp_dir)
                    zip_out.write(full_path, arc_name)
                    
        print(f"\nВсе готово! Проверьте файл: {output_file}")

    except Exception as e:
        print(f"Ошибка: {e}")
    finally:
        if os.path.exists(temp_dir):
            shutil.rmtree(temp_dir)

if __name__ == "__main__":

    # Example Usage
    total_clean_unlock(r"/Users/tom/Documents/interest-rate-swap-pricer-v10/swap-pricer-v10-o365.xlsm", "../swap-pricer-v10-o365.xlsm")
