
import subprocess
import time
import os


def run_git(command):
    try:
        result = subprocess.run(
            ["git"] + command,
            capture_output=True,
            text=True,
            check=True
        )
        return result.stdout.strip()
    except subprocess.CalledProcessError:
        return None


def monitor_branches():
    print("\n========== GIT BRANCH MONITOR ==========\n")

    branches = run_git([
        "branch", "-a",
        "--format=%(refname:short)"
    ])

    if not branches:
        print("Ветки не найдены.")
        return

    for branch in branches.splitlines():

        print("-" * 50)
        print(f"ВЕТКА: {branch}")

        commit = run_git([
            "log", "-1", branch,
            "--format=%h"
        ])

        if not commit:
            continue

        author = run_git([
            "log", "-1", branch,
            "--format=%an"
        ])

        date = run_git([
            "log", "-1", branch,
            "--format=%ci"
        ])

        message = run_git([
            "log", "-1", branch,
            "--format=%s"
        ])

        files = run_git([
            "diff-tree", "--no-commit-id",
            "--name-status", "-r", commit
        ])

        print(f"Последний коммит: {commit}")
        print(f"Автор: {author}")
        print(f"Дата: {date}")
        print(f"Описание: {message}")
        print("\nИзменённые файлы:")

        print(files if files else "Нет изменённых файлов.")

    print("\n========== ОБНОВЛЕНИЕ ЗАВЕРШЕНО ==========")


if __name__ == "__main__":
    try:
        while True:
            os.system("clear")  # Очистка терминала
            print("Время проверки:", time.strftime("%H:%M:%S"))

            monitor_branches()

            print("\nСледующее обновление через 30 секунд...")
            time.sleep(30)

    except KeyboardInterrupt:
        print("\nМониторинг остановлен.")
