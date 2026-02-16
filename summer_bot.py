import telebot
from telebot import types
import data
from datetime import datetime, time as dt_time
import json
import schedule
import threading
import time
import os

TOKEN = data.TOKEN
bot = telebot.TeleBot(TOKEN)


USERS_FILE = 'users.json'


def load_users():
    """Загрузка списка пользователей из файла"""
    if os.path.exists(USERS_FILE):
        try:
            with open(USERS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"Ошибка при загрузке пользователей: {e}")
            return []
    return []

def save_users(users):
    """Сохранение списка пользователей в файл"""
    try:
        with open(USERS_FILE, 'w', encoding='utf-8') as f:
            json.dump(users, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Ошибка при сохранении пользователей: {e}")

def add_user(chat_id):
    """Добавление пользователя в базу"""
    users = load_users()
    if chat_id not in users:
        users.append(chat_id)
        save_users(users)
        return True
    return False

def remove_user(chat_id):
    """Удаление пользователя из базы"""
    users = load_users()
    if chat_id in users:
        users.remove(chat_id)
        save_users(users)
        return True
    return False

def get_days_until_summer():
    """Подсчет дней до лета"""
    now = datetime.now()
    current_year = now.year
    summer_start = datetime(current_year, 6, 1)
    
    if now >= summer_start:
        summer_start = datetime(current_year + 1, 6, 1)
    
    days_until_summer = (summer_start - now).days
    return days_until_summer, summer_start.year

def format_days_message(days):
    """Форматирование сообщения с правильным склонением слова 'день'"""
    if days % 10 == 1 and days % 100 != 11:
        return f"До лета осталось {days} день! 🌞"
    elif 2 <= days % 10 <= 4 and (days % 100 < 10 or days % 100 >= 20):
        return f"До лета осталось {days} дня! 🌞"
    else:
        return f"До лета осталось {days} дней! 🌞"

@bot.message_handler(commands=['start'])
def start(message):
    """Команда /start - регистрация пользователя"""
    chat_id = message.chat.id
    is_new = add_user(chat_id)
    
    days, year = get_days_until_summer()
    days_message = format_days_message(days)
    
    if is_new:
        welcome_text = (
            f"Привет! 👋\n\n"
            f"Я бот, который считает дни до лета!\n\n"
            f"🔔 Я буду присылать тебе ежедневные напоминания в 9:00 утра о том, "
            f"сколько дней осталось до лета (1 июня {year}).\n\n"
            f"📊 {days_message}\n\n"
            f"Команды:\n"
            f"/days - узнать сколько дней осталось прямо сейчас\n"
            f"/stop - отписаться от ежедневных уведомлений\n"
            f"/start - снова подписаться"
        )
    else:
        welcome_text = (
            f"С возвращением! 👋\n\n"
            f"Ты уже подписан на ежедневные уведомления.\n\n"
            f"📊 {days_message}\n\n"
            f"Команды:\n"
            f"/days - узнать сколько дней осталось\n"
            f"/stop - отписаться от уведомлений"
        )
    
    bot.send_message(chat_id, welcome_text)

@bot.message_handler(commands=['days'])
def days_command(message):
    """Команда /days - показать количество дней до лета"""
    days, year = get_days_until_summer()
    message_text = format_days_message(days)
    
    if days > 180:
        motivation = "Впереди еще много времени, но каждый день приближает нас к лету! ❄️"
    elif days > 90:
        motivation = "Уже меньше полугода! Время летит! ⏰"
    elif days > 30:
        motivation = "Совсем скоро! Пора готовиться! 🏖️"
    elif days > 7:
        motivation = "Лето на пороге! 🎉"
    elif days > 0:
        motivation = "Считанные дни! Лето почти здесь! 🔥"
    else:
        motivation = "Лето уже началось! Наслаждайся! ☀️🌴"
    
    bot.send_message(message.chat.id, f"{message_text}\n\n{motivation}")

@bot.message_handler(commands=['stop'])
def stop(message):
    """Команда /stop - отписка от уведомлений"""
    chat_id = message.chat.id
    removed = remove_user(chat_id)
    
    if removed:
        bot.send_message(
            chat_id, 
            "Ты отписался от ежедневных уведомлений 😢\n\n"
            "Если передумаешь, просто напиши /start"
        )
    else:
        bot.send_message(
            chat_id,
            "Ты и так не подписан на уведомления.\n"
            "Чтобы подписаться, напиши /start"
        )

@bot.message_handler(commands=['stats'])
def stats(message):
    """Команда /stats - статистика (для админа)"""
    users = load_users()
    bot.send_message(
        message.chat.id,
        f"📊 Статистика бота:\n"
        f"Всего подписчиков: {len(users)}"
    )

@bot.message_handler(func=lambda message: True)
def echo_all(message):
    """Обработка всех остальных сообщений"""
    bot.send_message(
        message.chat.id, 
        "Я не понимаю эту команду 🤔\n\n"
        "Доступные команды:\n"
        "/start - начать получать уведомления\n"
        "/days - узнать сколько дней до лета\n"
        "/stop - отписаться от уведомлений"
    )

# Функция ежедневной рассылки
def send_daily_reminder():
    """Отправка ежедневных напоминаний всем пользователям"""
    users = load_users()
    days, year = get_days_until_summer()
    message_text = format_days_message(days)
    
    print(f"Отправка ежедневных уведомлений {len(users)} пользователям...")
    
    success_count = 0
    failed_users = []
    
    for chat_id in users:
        try:
            bot.send_message(chat_id, f"🌅 Доброе утро!\n\n{message_text}")
            success_count += 1
            time.sleep(0.05)  # Небольшая задержка между сообщениями
        except Exception as e:
            print(f"Ошибка при отправке пользователю {chat_id}: {e}")
            failed_users.append(chat_id)
    
    # Удаляем пользователей, которым не удалось отправить (заблокировали бота)
    if failed_users:
        users = [u for u in users if u not in failed_users]
        save_users(users)
        print(f"Удалено {len(failed_users)} неактивных пользователей")
    
    print(f"Отправлено {success_count} из {len(users) + len(failed_users)} сообщений")

# Планировщик задач
def schedule_checker():
    """Проверка и выполнение запланированных задач"""
    while True:
        schedule.run_pending()
        time.sleep(60)  # Проверяем каждую минуту

# Настройка расписания
schedule.every().day.at("09:00").do(send_daily_reminder)

# Запуск планировщика в отдельном потоке
scheduler_thread = threading.Thread(target=schedule_checker, daemon=True)
scheduler_thread.start()

print("Бот запущен! Ежедневные уведомления будут отправляться в 9:00")
print(f"Текущее количество подписчиков: {len(load_users())}")

# Запуск бота
if __name__ == "__main__":
    try:
        bot.polling(none_stop=True, interval=0)
    except Exception as e:
        print(f"Ошибка при работе бота: {e}")
        time.sleep(5)
        bot.polling(none_stop=True, interval=0)
