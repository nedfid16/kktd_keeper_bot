from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from datetime import date, datetime, timedelta
import calendar
from typing import Set

class Calendar:
    def __init__(self):
        self.selected_dates: Set[date] = set()
    
    def create_calendar(self, year: int = None, month: int = None) -> InlineKeyboardMarkup:
        today = date.today()
        if year is None:
            year = today.year
        if month is None:
            month = today.month
        
        keyboard = []
        
        # Header with month and year navigation
        header = [
            InlineKeyboardButton(text="◀️", callback_data=f"calendar_prev_{year}_{month}"),
            InlineKeyboardButton(text=f"{calendar.month_name[month]} {year}", callback_data="ignore"),
            InlineKeyboardButton(text="▶️", callback_data=f"calendar_next_{year}_{month}")
        ]
        keyboard.append(header)
        
        # Week days header
        week_days = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
        keyboard.append([InlineKeyboardButton(text=day, callback_data="ignore") for day in week_days])
        
        # Get month calendar
        month_calendar = calendar.monthcalendar(year, month)
        
        # Create days buttons
        for week in month_calendar:
            week_buttons = []
            for day in week:
                if day == 0:
                    week_buttons.append(InlineKeyboardButton(text=" ", callback_data="ignore"))
                else:
                    current_date = date(year, month, day)
                    is_selected = current_date in self.selected_dates
                    is_today = current_date == today
                    
                    # Format button text
                    if is_today and is_selected:
                        button_text = f"✅{day}✅"
                    elif is_today:
                        button_text = f"📅{day}"
                    elif is_selected:
                        button_text = f"✅{day}"
                    else:
                        button_text = str(day)
                    
                    week_buttons.append(
                        InlineKeyboardButton(
                            text=button_text,
                            callback_data=f"calendar_day_{year}_{month}_{day}"
                        )
                    )
            keyboard.append(week_buttons)
        
        # Action buttons
        action_buttons = []
        if self.selected_dates:
            action_buttons.append(InlineKeyboardButton(text="✅ Выбрать", callback_data="calendar_done"))
        action_buttons.append(InlineKeyboardButton(text="❌ Очистить", callback_data="calendar_clear"))
        keyboard.append(action_buttons)
        
        # Navigation and cancel
        keyboard.append([
            InlineKeyboardButton(text="◀️ Назад", callback_data="calendar_back"),
            InlineKeyboardButton(text="❌ Отмена", callback_data="cancel")
        ])
        
        return InlineKeyboardMarkup(inline_keyboard=keyboard)
    
    def toggle_date(self, selected_date: date) -> None:
        if selected_date in self.selected_dates:
            self.selected_dates.remove(selected_date)
        else:
            self.selected_dates.add(selected_date)
    
    def clear_dates(self) -> None:
        self.selected_dates.clear()
    
    def get_selected_dates_iso(self) -> list[str]:
        return [d.isoformat() for d in sorted(self.selected_dates)]
    
    def get_selected_dates_formatted(self) -> list[str]:
        return [d.strftime('%d.%m.%Y') for d in sorted(self.selected_dates)]

# Global calendar instance
calendar_instance = Calendar()