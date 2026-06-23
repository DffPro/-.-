#!/usr/bin/env python3
"""
Скрипт запуска складской системы — Windows
Запуск: python start_windows.py
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

BASE_DIR = Path(__file__).parent
VENV_DIR = BASE_DIR / "venv"
VENV_PYTHON = VENV_DIR / "Scripts" / "python.exe"
MANAGE = BASE_DIR / "manage.py"


def run(cmd, check=True, capture=False):
    return subprocess.run(cmd, check=check, capture_output=capture, cwd=BASE_DIR)


def pip(args):
    """Запускаю pip через python -m pip, а не через pip.exe."""
    return run([str(VENV_PYTHON), "-m", "pip"] + args)


def step(msg):
    print(f"\n{'='*52}")
    print(f"  {msg}")
    print('='*52)


def check_python():
    step("Проверка Python")
    v = sys.version_info
    print(f"  Python {v.major}.{v.minor}.{v.micro}")
    if v.major < 3 or (v.major == 3 and v.minor < 10):
        print("  ОШИБКА: нужен Python 3.10+")
        print("  Скачай: https://www.python.org/downloads/")
        sys.exit(1)
    print("  OK")


def create_venv():
    step("Виртуальное окружение")
    # Если venv повреждён (python.exe отсутствует) — удаляю и пересоздаю
    if VENV_DIR.exists() and not VENV_PYTHON.exists():
        print("  Обнаружен повреждённый venv, удаляю...")
        shutil.rmtree(VENV_DIR)

    if VENV_DIR.exists():
        print("  Уже существует, OK")
    else:
        print("  Создаю venv...")
        run([sys.executable, "-m", "venv", str(VENV_DIR)])
        print("  OK")


def install_deps():
    step("Установка зависимостей")
    req = BASE_DIR / "requirements.txt"
    if not req.exists():
        print("  ОШИБКА: requirements.txt не найден!")
        sys.exit(1)

    print("  Обновляю pip...")
    pip(["install", "--upgrade", "pip", "-q"])

    print("  Устанавливаю пакеты (1-2 минуты)...")
    pip(["install", "-r", str(req), "-q"])
    print("  OK")


def migrate():
    step("База данных")
    print("  Применяю миграции...")
    run([str(VENV_PYTHON), str(MANAGE), "migrate", "--run-syncdb"])
    print("  OK")


def create_superuser():
    step("Администратор системы")
    script = (
        "from apps.users.models import User\n"
        "if not User.objects.filter(username='admin').exists():\n"
        "    User.objects.create_superuser('admin','admin@warehouse.local','admin123',role='admin')\n"
        "    print('CREATED')\n"
        "else:\n"
        "    print('EXISTS')\n"
    )
    result = run([str(VENV_PYTHON), str(MANAGE), "shell", "-c", script], capture=True)
    out = result.stdout.decode(errors="ignore").strip()
    if "CREATED" in out:
        print("  Создан: admin / admin123")
    else:
        print("  Уже существует")


def collect_static():
    step("Статические файлы")
    run([str(VENV_PYTHON), str(MANAGE), "collectstatic", "--noinput", "-v", "0"])
    print("  OK")


def start_server():
    step("Запуск сервера")
    print()
    print("  +------------------------------------------+")
    print("  |  Система запущена!                       |")
    print("  |                                          |")
    print("  |  http://127.0.0.1:8000                   |")
    print("  |  Логин: admin   Пароль: admin123         |")
    print("  |                                          |")
    print("  |  Остановить: Ctrl+C                      |")
    print("  +------------------------------------------+")
    print()

    try:
        import threading, time, webbrowser
        def _open():
            time.sleep(2)
            webbrowser.open("http://127.0.0.1:8000")
        threading.Thread(target=_open, daemon=True).start()
    except Exception:
        pass

    run([str(VENV_PYTHON), str(MANAGE), "runserver", "127.0.0.1:8000"])


def main():
    print()
    print("  ==========================================")
    print("    СКЛАДСКАЯ СИСТЕМА — ЗАПУСК (Windows)  ")
    print("  ==========================================")
    check_python()
    create_venv()
    install_deps()
    migrate()
    create_superuser()
    collect_static()
    start_server()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n  Сервер остановлен.")
    except subprocess.CalledProcessError as e:
        print(f"\n  Ошибка: {e}")
        print("\n  Подробности — в GUIDE.md, раздел «Частые проблемы».")
        sys.exit(1)
