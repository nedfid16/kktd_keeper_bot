from services.database import Database

def init_test_data():
    db = Database()
    
    # Добавляем преподавателей
    db.add_teacher("Иван", "Иванов", "Иванович", tutor=True)
    db.add_teacher("Петр", "Петров", "Петрович", tutor=False)
    
    # Добавляем группы
    db.add_group("09.02.07-1П", 1)  # tutor_id = 1 (Иванов И.И.)
    db.add_group("ИТ-22", 1)
    
    # Добавляем студентов
    # Группа ИТ-21
    db.add_student("Каргин", "Данила", "Денисович", True, 1051345505, 1)  # Староста
    
    # Группа ИТ-22  
    db.add_student("Ольга", "Новикова", "Андреевна", True, 987654321, 2)  # Староста
    db.add_student("Сергей", "Волков", "Дмитриевич", False, None, 2)

if __name__ == "__main__":
    init_test_data()
    print("✅ Тестовые данные добавлены в базу")