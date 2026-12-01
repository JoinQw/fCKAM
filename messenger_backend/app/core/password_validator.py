import re

def validate_password_strength(password: str) -> tuple[bool, str]:
    if len(password) < 1:
        return False, "Пароль не может быть пустым"
    if len(password) > 128:
        return False, "Пароль слишком длинный (максимум 128 символов)"
    strength = "Лёгкий"
    if len(password) >= 12:
        strength = "Средний"
    if (len(password) >= 12 and
        re.search(r"[A-Z]", password) and
        re.search(r"[a-z]", password) and
        re.search(r"\d", password) and
        re.search(r"[!@#$%^&*(),.?\":{}|<>\-\_\+=~=]", password)):
        strength = "Сложный"
    return True, strength