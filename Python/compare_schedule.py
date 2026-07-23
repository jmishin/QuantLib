import pandas as pd

# 1. Чтение данных из Excel файлов
# Если таблицы начинаются не с первой строки, добавьте параметр skiprows=...
df1 = pd.read_excel('out/all_bonds_cf.xlsx')  
df2 = pd.read_excel('data/coupons.xlsx')  

# 2. Очистка и переименование полей Файла 1 (Системный)
df1_clean = df1[[
    'deal_id', 'accrual_start', 'accrual_end', 'rate', 'amount'
]].rename(columns={
    'deal_id': 'isin',
    'accrual_start': 'start_date',
    'accrual_end': 'end_date',
    'rate': 'coupon_rate',
    'amount': 'coupon_value'
})

# 3. Очистка и переименование полей Файла 2 (Биржевой)
df2_clean = df2[[
    'isin', 'startdate', 'coupondate', 'valueprc', 'value'
]].rename(columns={
    'startdate': 'start_date',
    'coupondate': 'end_date',
    'valueprc': 'coupon_rate',
    'value': 'coupon_value'
})

# 4. Нормализация типов данных
for df in [df1_clean, df2_clean]:
    # Удаляем лишние пробелы из ISIN
    df['isin'] = df['isin'].astype(str).str.strip().str.upper()
    
    # Приводим даты к единому типу (только дата, без времени)
    df['start_date'] = pd.to_datetime(df['start_date']).dt.date
    df['end_date'] = pd.to_datetime(df['end_date']).dt.date
    
    # Заменяем запятые на точки для текстовых чисел и переводим во float
    df['coupon_rate'] = pd.to_numeric(df['coupon_rate'].astype(str).str.replace(',', '.'), errors='coerce')
    df['coupon_value'] = pd.to_numeric(df['coupon_value'].astype(str).str.replace(',', '.'), errors='coerce')
    
    # Округляем суммы до 2 знаков во избежание проблем с точностью float
    df['coupon_value'] = df['coupon_value'].round(2)
    df['coupon_rate'] = df['coupon_rate'].round(4)

# 5. Соединение таблиц по ключам: ISIN + Дата начала купона
merged = pd.merge(
    df1_clean, df2_clean, 
    on=['isin', 'start_date'], 
    suffixes=('_file1', '_file2'), 
    how='outer'
)

# 6. Фильтрация строк с расхождениями
# Проверяем несовпадение дат окончания, ставок, сумм или отсутствие купона в одном из файлов
discrepancies = merged[
    (merged['end_date_file1'] != merged['end_date_file2']) |
    (merged['coupon_rate_file1'] != merged['coupon_rate_file2']) |
    (merged['coupon_value_file1'] != merged['coupon_value_file2']) |
    merged['end_date_file1'].isna() | 
    merged['end_date_file2'].isna()
].copy()

# 7. Добавление маркера ошибки для удобства анализа в Excel
def identify_error(row):
    if pd.isna(row['end_date_file1']):
        return 'Отсутствует в Файле 1'
    if pd.isna(row['end_date_file2']):
        return 'Отсутствует в Файле 2'
    errors = []
    if row['end_date_file1'] != row['end_date_file2']:
        errors.append('Разная дата окончания')
    if row['coupon_rate_file1'] != row['coupon_rate_file2']:
        errors.append('Разная ставка')
    if row['coupon_value_file1'] != row['coupon_value_file2']:
        errors.append('Разная сумма купона')
    return ', '.join(errors)

if not discrepancies.empty:
    discrepancies['error_type'] = discrepancies.apply(identify_error, axis=1)

# 8. Сохранение финального отчета обратно в Excel
output_filename = 'out/сверка_купонов_результат.xlsx'
discrepancies.to_excel(output_filename, index=False)
print(f"Сверка завершена. Найдено расхождений: {len(discrepancies)}. Результат сохранен в {output_filename}")
