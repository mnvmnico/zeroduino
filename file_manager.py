"""nuevo, guardar, abrir y eliminar """
import curses
import os
import shutil
from ui_curses import safe_addstr, select_from_menu

SKETCHES_DIR = os.path.join(os.path.expanduser("~"), "ZeroDuino")
CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".config", "ZeroDuino")


def ensure_app_dirs():
    os.makedirs(SKETCHES_DIR, exist_ok=True)
    os.makedirs(CONFIG_DIR, exist_ok=True)


def get_project_path(project_name):
    return os.path.join(SKETCHES_DIR, project_name)


def get_default_template():
    return ["void setup() {", "  ", "}", "", "void loop() {", "  ", "}"]


def prompt_filename(stdscr):
    height, width = stdscr.getmaxyx()
    win_h = min(6, max(5, height - 2))
    win_w = min(38, max(22, width - 2))
    start_y = max(0, (height - win_h) // 2)
    start_x = max(0, (width - win_w) // 2)

    filename = ""
    while True:
        for y in range(start_y, start_y + win_h):
            safe_addstr(stdscr, y, start_x, " " * win_w, curses.A_REVERSE)

        safe_addstr(stdscr, start_y + 1, start_x + 2, "Nombre (ESC cancela):", curses.A_REVERSE | curses.A_BOLD)
        safe_addstr(stdscr, start_y + 3, start_x + 2, f"> {filename[-20:]}.ino", curses.A_REVERSE)

        try:
            curses.curs_set(0)
        except curses.error:
            pass
        stdscr.refresh()

        key = stdscr.getch()
        if key == 27:
            return None
        elif key in (curses.KEY_ENTER, 10, 13):
            if filename.strip():
                return filename.strip()
        elif key in (curses.KEY_BACKSPACE, 127, 8):
            filename = filename[:-1]
        elif (48 <= key <= 57) or (65 <= key <= 90) or (97 <= key <= 122) or key in (45, 95):
            filename += chr(key)


def list_saved_projects():
    ensure_app_dirs()
    projects = []
    for item in os.listdir(SKETCHES_DIR):
        proj_dir = get_project_path(item)
        if os.path.isdir(proj_dir) and not item.startswith("."):
            ino_file = os.path.join(proj_dir, f"{item}.ino")
            if os.path.isfile(ino_file):
                projects.append(item)
    return sorted(projects)


def save_sketch(project_name, text_buffer):
    ensure_app_dirs()
    proj_dir = get_project_path(project_name)
    os.makedirs(proj_dir, exist_ok=True)
    filepath = os.path.join(proj_dir, f"{project_name}.ino")
    with open(filepath, "w", encoding="utf-8") as f:
        f.write("\n".join(text_buffer) + "\n")
    return f"{project_name}.ino"


def load_sketch(project_name):
    filepath = os.path.join(get_project_path(project_name), f"{project_name}.ino")
    with open(filepath, "r", encoding="utf-8") as f:
        lines = f.read().splitlines()
    return lines if lines else [""]


def open_project_menu(stdscr):
    projects = list_saved_projects()
    if not projects:
        return None, " [Sin proyectos en ~/ZeroDuino] "

    idx = select_from_menu(stdscr, "Abrir archivo", [f"{p}.ino" for p in projects])
    if idx is None:
        return None, " [Apertura cancelada] "

    chosen = projects[idx]
    return chosen, f" [Cargado: {chosen}.ino] "


def delete_project_menu(stdscr, current_project):
    projects = list_saved_projects()
    if not projects:
        return current_project, " [No hay archivos para borrar] "

    idx = select_from_menu(stdscr, "Eliminar archivo", [f"{p}.ino" for p in projects])
    if idx is None:
        return current_project, " [Eliminacion cancelada] "

    target = projects[idx]
    confirm = select_from_menu(stdscr, f"Borrar {target}?", ["No, cancelar", "Si, eliminar carpeta"])
    if confirm == 1:
        shutil.rmtree(get_project_path(target), ignore_errors=True)
        new_current = None if current_project == target else current_project
        return new_current, f" [Eliminado: {target}] "

    return current_project, " [Eliminacion cancelada] "