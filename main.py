import curses
import traceback
from ui_curses import safe_addstr, select_from_menu, draw_bottom_bar
from editor_view import CodeEditor
from file_manager import (
    get_default_template,
    prompt_filename,
    save_sketch,
    open_project_menu,
    delete_project_menu,
    load_sketch,
)
from arduino_tools import (
    COMMON_BOARDS,
    show_console_output,
    compile_sketch,
    upload_sketch,
    select_board_menu,
    select_port_menu,
)


def insert_blink_template():
    return [
        "void setup() {",
        "  pinMode(13, OUTPUT);",
        "}",
        "",
        "void loop() {",
        "  digitalWrite(13, HIGH);",
        "  delay(1000);",
        "  digitalWrite(13, LOW);",
        "  delay(1000);",
        "}",
    ]


def show_help_dialog(stdscr):
    help_lines = [
        "Fn+4 (F4) : Archivo",
        "Fn+5 (F5) : Editar",
        "Fn+6 (F6) : Programa (F3/Ctrl+P en CLI)",
        "Fn+7 (F7) : Herramientas",
        "Fn+8 (F8) : Esta ayuda",
        "Fn+K / N  : Inicio / Fin de linea",
        "Fn+L / M  : Pagina arriba / abajo",
        "Menus: Flechas o F/X, OK=Elegir",
        "Salir: Ctrl+Q",
    ]
    show_console_output(stdscr, "AYUDA", "\n".join(help_lines))


def handle_file_menu(stdscr, editor, current_project):
    idx = select_from_menu(
        stdscr,
        "Archivo",
        ["Nuevo archivo", "Guardar archivo", "Abrir archivo", "Eliminar archivo"],
    )
    if idx is None:
        return current_project, " [Cancelado] "

    if idx == 0:
        editor.set_content(get_default_template(), cursor_y=1, cursor_x=2)
        return None, " [Nuevo proyecto] "

    if idx == 1:
        proj = current_project
        if proj is None:
            proj = prompt_filename(stdscr)
        if proj:
            saved = save_sketch(proj, editor.lines)
            return proj, f" [Guardado: {saved}] "
        return current_project, " [Cancelado] "

    if idx == 2:
        chosen, msg = open_project_menu(stdscr)
        if chosen:
            editor.set_content(load_sketch(chosen), cursor_y=0, cursor_x=0)
            return chosen, msg
        return current_project, msg

    if idx == 3:
        new_proj, msg = delete_project_menu(stdscr, current_project)
        if new_proj is None and current_project is not None:
            editor.set_content(get_default_template(), cursor_y=1, cursor_x=2)
            return None, msg
        return new_proj, msg

    return current_project, ""


def handle_edit_menu(stdscr, editor):
    idx = select_from_menu(
        stdscr,
        "Editar",
        ["Duplicar linea", "Borrar linea", "Plantilla Blink"],
    )
    if idx is None:
        return " [Cancelado] "

    if idx == 0:
        editor.duplicate_line()
        return " [Linea duplicada] "

    if idx == 1:
        return editor.delete_line()

    if idx == 2:
        editor.set_content(insert_blink_template(), cursor_y=1, cursor_x=2)
        return " [Blink insertado] "

    return ""


def ensure_saved_before_build(stdscr, editor, current_project):
    proj = current_project
    if proj is None:
        proj = prompt_filename(stdscr)
    if not proj:
        return None, " [Guarda primero] "
    save_sketch(proj, editor.lines)
    return proj, ""


def handle_program_menu(stdscr, editor, current_project, fqbn, port):
    idx = select_from_menu(stdscr, "Programa", ["Compilar", "Subir a placa"])
    if idx is None:
        return current_project, " [Cancelado] "

    proj, err_msg = ensure_saved_before_build(stdscr, editor, current_project)
    if not proj:
        return current_project, err_msg

    if idx == 0:
        compile_sketch(stdscr, proj, fqbn)
        return proj, f" [Compilado: {proj}] "

    if idx == 1:
        upload_sketch(stdscr, proj, fqbn, port)
        return proj, f" [Subida: {proj}] "

    return current_project, ""


def handle_tools_menu(stdscr, fqbn, port):
    idx = select_from_menu(stdscr, "Herramientas", ["Seleccionar placa", "Seleccionar puerto"])
    if idx is None:
        return fqbn, port, " [Cancelado] "

    if idx == 0:
        new_fqbn, msg = select_board_menu(stdscr, fqbn)
        return new_fqbn, port, msg

    if idx == 1:
        new_port, msg = select_port_menu(stdscr, port)
        return fqbn, new_port, msg

    return fqbn, port, ""


def main(stdscr):
    stdscr.keypad(True)
    editor = CodeEditor(get_default_template(), cursor_y=1, cursor_x=2)
    current_project = None
    fqbn = COMMON_BOARDS[0][1]
    port = None
    status_msg = ""

    while True:
        try:
            stdscr.erase()
        except curses.error:
            pass

        height, width = stdscr.getmaxyx()
        view_h = max(1, height - 2)
        view_w = max(1, width - 1)

        if status_msg and height >= 3:
            safe_addstr(stdscr, height - 2, 0, status_msg, curses.A_REVERSE)

        draw_bottom_bar(stdscr)
        editor.render(stdscr, view_h, view_w)

        try:
            stdscr.refresh()
        except curses.error:
            pass

        key = stdscr.getch()
        if key == curses.KEY_RESIZE:
            continue

        status_msg = ""

        if key == 17:  # Ctrl + Q
            break
        elif key == curses.KEY_F4:
            current_project, status_msg = handle_file_menu(stdscr, editor, current_project)
        elif key == curses.KEY_F5:
            status_msg = handle_edit_menu(stdscr, editor)
        elif key in (curses.KEY_F6, curses.KEY_F3, 16):  # Fn+6 nativo (F3/Ctrl+P respaldo en CLI)
            current_project, status_msg = handle_program_menu(
                stdscr, editor, current_project, fqbn, port
            )
        elif key == curses.KEY_F7:
            fqbn, port, status_msg = handle_tools_menu(stdscr, fqbn, port)
        elif key == curses.KEY_F8:
            show_help_dialog(stdscr)
        else:
            editor.handle_key(key, view_h)


if __name__ == "__main__":
    try:
        curses.wrapper(main)
    except Exception:
        err = traceback.format_exc()
        with open("error.log", "w", encoding="utf-8") as f:
            f.write(err)
        print("Error inesperado (guardado en error.log):")
        print(err)