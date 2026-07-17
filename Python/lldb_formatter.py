#import lldb
import datetime

def QuantLibDate_Summary(valobj, internal_dict):
    # 1. Извлекаем поле serial_ из класса QuantLib::Date
    serial_field = valobj.GetChildMemberWithName('serialNumber_')
    
    if not serial_field.IsValid():
        return "Не найдено поле serialNumber_"
        
    # 2. Получаем числовое значение дня
    serial_number = serial_field.GetValueAsUnsigned(0)
    
    # 0 в QuantLib соответствует 31 декабря 1899 года
    if serial_number == 0:
        return "Null Date"
        
    try:
        # 3. Рассчитываем дату относительно базы QuantLib (31.12.1899)
        base_date = datetime.date(1899, 12, 31)
        actual_date = base_date + datetime.timedelta(days=int(serial_number))
        
        # Возвращаем в удобном текстовом виде
        return actual_date.strftime('%Y-%m-%d') # Например: 2026-Jul-17
    except Exception as e:
        return f"Ошибка парсинга даты ({serial_number})"
