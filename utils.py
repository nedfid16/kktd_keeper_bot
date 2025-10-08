from datetime import datetime

def format_date(iso_date: str) -> str:
    try:
        date_obj = datetime.strptime(iso_date, '%Y-%m-%d')
        return date_obj.strftime('%d.%m.%Y')
    except ValueError:
        return iso_date

def format_date_for_display(date_str: str) -> str:
    return format_date(date_str)