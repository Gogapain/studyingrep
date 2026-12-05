
import subprocess
import time
import os
import json
from datetime import datetime


# НАСТРОЙКИ
REPO_PATH = "/home/gogaaa/git/studyingrep"
UPDATE_INTERVAL = 30

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(SCRIPT_DIR, "git_monitor_state.json")
HISTORY_FILE = os.path.join(SCRIPT_DIR, "git_history.log")


def run_git(command):
    try:
        result = subprocess.run(
            ["git"] + command,
            cwd=REPO_PATH,
            capture_output=True,
            text=True,
            check=True
        )
        return result.stdout.strip()

    except subprocess.CalledProcessError as error:
        print(f"Ошибка Git: {error.stderr.strip()}")
        return None


def load_state():
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as file:
                return json.load(file)
        except (json.JSONDecodeError, OSError):
            print("Не удалось прочитать файл состояния.")

    return None


def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as file:
        json.dump(state, file, indent=4, ensure_ascii=False)


def write_history(message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    entry = f"[{timestamp}] {message}"

    print(entry)

    with open(HISTORY_FILE, "a", encoding="utf-8") as file:
        file.write(entry + "\n")


def get_branches():
    result = run_git([
        "for-each-ref",
        "--format=%(refname:short)\t%(objectname)",
        "refs/heads",
        "refs/remotes"
    ])

    branches = {}

    if result:
        for line in result.splitlines():
            if "\t" in line:
                name, commit = line.split("\t", 1)

                # Исключаем служебную ссылку origin/HEAD
                if name.endswith("/HEAD"):
                    continue

                branches[name] = commit

    return branches


def show_commit(branch, commit):
    info = run_git([
        "show", "-s",
        "--format=%h%x1f%an%x1f%ci%x1f%s",
        commit
    ])

    if not info:
        return

    parts = info.split("\x1f", 3)

    if len(parts) != 4:
        return

    commit_hash, author, date, message = parts

    write_history(f"НОВЫЙ КОММИТ в {branch}")
    print(f"  Хеш: {commit_hash}")
    print(f"  Автор: {author}")
    print(f"  Дата: {date}")
    print(f"  Описание: {message}")

    files = run_git([
        "diff-tree",
        "--root",
        "--no-commit-id",
        "--name-status",
        "-r",
        commit
    ])

    print("  Изменённые файлы:")

    if files:
        for file in files.splitlines():
            print(f"    {file}")
    else:
        print("    Список файлов недоступен.")

    print("-" * 60)


def check_changes(previous, current):

    if previous is None:
        write_history("Первый запуск. Сохранение начального состояния.")

        for branch, commit in current.items():
            write_history(f"Обнаружена ветка: {branch} ({commit[:7]})")

        return

    old_branches = previous.get("branches", {})

    # Новые ветки
    for branch in current:
        if branch not in old_branches:
            write_history(f"НОВАЯ ВЕТКА: {branch}")

            print(f"  Последний коммит: {current[branch][:7]}")
            print("-" * 60)

    # Удалённые ветки
    for branch in old_branches:
        if branch not in current:
            write_history(f"ВЕТКА УДАЛЕНА: {branch}")

    # Проверка изменений в существующих ветках
    for branch, new_commit in current.items():

        old_commit = old_branches.get(branch)

        if not old_commit or old_commit == new_commit:
            continue

        write_history(f"ИЗМЕНЕНИЯ В ВЕТКЕ: {branch}")

        # Проверяем, сохранилась ли прежняя история
        ancestor = subprocess.run(
            ["git", "merge-base", "--is-ancestor",
             old_commit, new_commit],
            cwd=REPO_PATH,
            capture_output=True
        )

        if ancestor.returncode == 1:
            write_history(
                f"ВНИМАНИЕ: история ветки {branch} была переписана!"
            )
        elif ancestor.returncode != 0:
            write_history(
                f"Не удалось сравнить историю ветки {branch}."
            )
            continue

        commits = run_git([
            "rev-list",
            "--reverse",
            f"{old_commit}..{new_commit}"
        ])

        if commits is None:
            continue

        if not commits:
            write_history("Новые коммиты не обнаружены.")
            continue

        for commit in commits.splitlines():
            show_commit(branch, commit)


def main():

    while True:

        os.system("clear")

        print("=" * 60)
        print("             GIT MONITOR")
        print("=" * 60)

        print("Репозиторий:", REPO_PATH)
        print("Время:", datetime.now().strftime("%H:%M:%S"))

        # Проверка и получение удалённых изменений
        print("\nСинхронизация с удалённым репозиторием...")

        fetch = run_git(["fetch", "--all", "--prune"])

        if fetch is None:
            print("Не удалось обновить удалённые данные.")
            print("Проверь подключение и авторизацию Git.")
        else:
            print("Синхронизация завершена.")

        # Получаем актуальные ветки
        current = get_branches()

        if current is None or not current:
            print("Не удалось получить список веток.")
        else:
            previous = load_state()

            print("\nИСТОРИЯ ИЗМЕНЕНИЙ")
            print("-" * 60)

            check_changes(previous, current)

            save_state({
                "branches": current
            })

            print("\nТЕКУЩИЕ ВЕТКИ:")

            for branch, commit in current.items():
                print(f"{branch}: {commit[:7]}")

        print("\n" + "=" * 60)
        print(f"Следующая проверка через {UPDATE_INTERVAL} секунд.")
        print("Остановка: CTRL+C")

        time.sleep(UPDATE_INTERVAL)


if __name__ == "__main__":

    try:
        main()

    except KeyboardInterrupt:
        print("\nМониторинг остановлен.")
