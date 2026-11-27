"""base estable para menús y dibujo"""
import curses


def safe_addstr(win, y, x, text, attr=0):
    try:
        h, w = win.getmaxyx()
        if y < 0 or y >= h or x < 0 or x >= w:
            return
        max_len = w - x - 1
        if max_len <= 0:
            return
        win.addstr(y, x, str(text)[:max_len], attr)
    except curses.error:
        pass


def safe_move(win, y, x):
    try:
        h, w = win.getmaxyx()
        cy = max(0, min(y, h - 1))
        cx = max(0, min(x, w - 1))
        win.move(cy, cx)
    except curses.error:
        pass


def select_from_menu(stdscr, title, options):
    """Menú compacto adaptable a pantalla pequeña con scroll por flechas o F/X."""
    if not options:
        return None

    selected = 0
    scroll = 0

    while True:
        h, w = stdscr.getmaxyx()
        use_footer = h >= 5
        reserved = 2 if use_footer else 1
        max_visible = max(1, min(len(options), h - reserved))
        win_h = max_visible + reserved
        win_w = w if w <= 44 else min(44, w - 2)
        start_y = max(0, (h - win_h) // 2)
        start_x = max(0, (w - win_w) // 2)

        if selected < scroll:
            scroll = selected
        elif selected >= scroll + max_visible:
            scroll = selected - max_visible + 1

        for y in range(start_y, min(h, start_y + win_h)):
            safe_addstr(stdscr, y, start_x, " " * (win_w - 1), curses.A_REVERSE)

        up_mark = "^" if scroll > 0 else " "
        dn_mark = "v" if scroll + max_visible < len(options) else " "
        header = f"{title} ({selected + 1}/{len(options)}) {up_mark}{dn_mark}"
        safe_addstr(stdscr, start_y, start_x + 1, header[: max(1, win_w - 3)], curses.A_REVERSE | curses.A_BOLD)

        for i in range(max_visible):
            idx = scroll + i
            if idx < len(options):
                label = str(options[idx])[: max(1, win_w - 5)]
                if idx == selected:
                    safe_addstr(stdscr, start_y + 1 + i, start_x + 1, f">{label}", curses.A_BOLD)
                else:
                    safe_addstr(stdscr, start_y + 1 + i, start_x + 1, f" {label}", curses.A_REVERSE)

        if use_footer:
            footer = "F/X:Mover OK:Ir ESC:Salir"
            safe_addstr(stdscr, start_y + win_h - 1, start_x + 1, footer[: max(1, win_w - 3)], curses.A_REVERSE)

        try:
            curses.curs_set(0)
        except curses.error:
            pass
        stdscr.refresh()

        key = stdscr.getch()
        if key == curses.KEY_RESIZE:
            continue
        elif key == 27:
            return None
        elif key in (curses.KEY_UP, ord("f"), ord("F")) and selected > 0:
            selected -= 1
        elif key in (curses.KEY_DOWN, ord("x"), ord("X")) and selected < len(options) - 1:
            selected += 1
        elif key in (curses.KEY_ENTER, 10, 13):
            return selected


def show_scrollable_text(stdscr, title, output_text):
    """Ventana de texto compacto con desplazamiento vertical para consola y ayuda."""
    scroll = 0

    while True:
        h, w = stdscr.getmaxyx()
        use_footer = h >= 5
        reserved = 2 if use_footer else 1
        win_h = max(3, h)
        win_w = w if w <= 48 else min(48, w - 2)
        start_y = max(0, (h - win_h) // 2)
        start_x = max(0, (w - win_w) // 2)

        max_line_w = max(8, win_w - 3)
        raw_lines = output_text.splitlines() if output_text else ["Sin salida."]
        lines = []
        for r_line in raw_lines:
            if not r_line:
                lines.append("")
                continue
            while len(r_line) > max_line_w:
                lines.append(r_line[:max_line_w])
                r_line = r_line[max_line_w:]
            if r_line:
                lines.append(r_line)

        max_visible = max(1, win_h - reserved)
        max_scroll = max(0, len(lines) - max_visible)
        scroll = min(scroll, max_scroll)

        for y in range(start_y, min(h, start_y + win_h)):
            safe_addstr(stdscr, y, start_x, " " * (win_w - 1), curses.A_REVERSE)

        up_mark = "^" if scroll > 0 else " "
        dn_mark = "v" if scroll < max_scroll else " "
        header = f"{title} {up_mark}{dn_mark}"
        safe_addstr(stdscr, start_y, start_x + 1, header[: max(1, win_w - 3)], curses.A_REVERSE | curses.A_BOLD)

        for i in range(max_visible):
            idx = scroll + i
            if idx < len(lines):
                safe_addstr(stdscr, start_y + 1 + i, start_x + 1, lines[idx], curses.A_REVERSE)

        if use_footer:
            footer = "F/X:Subir/Bajar OK/ESC:Cerrar"
            safe_addstr(stdscr, start_y + win_h - 1, start_x + 1, footer[: max(1, win_w - 3)], curses.A_REVERSE)

        try:
            curses.curs_set(0)
        except curses.error:
            pass
        stdscr.refresh()

        key = stdscr.getch()
        if key == curses.KEY_RESIZE:
            continue
        elif key in (27, curses.KEY_ENTER, 10, 13):
            break
        elif key in (curses.KEY_UP, ord("f"), ord("F")) and scroll > 0:
            scroll -= 1
        elif key in (curses.KEY_DOWN, ord("x"), ord("X")) and scroll < max_scroll:
            scroll += 1
            
def draw_bottom_bar(stdscr):
    """Dibuja la barra inferior ocupando todo el ancho de la pantalla, alineada a las teclas 4~8."""
    height, width = stdscr.getmaxyx()
    usable_w = max(1, width - 1)

    full_items = ["F4:Archivo", "F5:Editar", "F6:Programa", "F7:Herramientas", "F8:Ayuda"]
    med_items = ["F4:Archivo", "F5:Editar", "F6:Programa", "F7:Herram.", "F8:Ayuda"]
    short_items = ["4:Archivo", "5:Editar", "6:Prog", "7:Herr", "8:Ayuda"]
    mini_items = ["4:Arch", "5:Edit", "6:Prog", "7:Herr", "8:Ayud"]

    chosen = mini_items
    for candidate in (full_items, med_items, short_items, mini_items):
        if sum(len(item) for item in candidate) + (len(candidate) - 1) <= usable_w:
            chosen = candidate
            break

    # Repartir el espacio sobrante entre las 5 etiquetas para llenar todo el ancho
    total_chars = sum(len(item) for item in chosen)
    extra = max(0, usable_w - total_chars)
    gaps = len(chosen) - 1
    base_gap = extra // gaps if gaps > 0 else 0
    rem = extra % gaps if gaps > 0 else 0

    parts = []
    for i, item in enumerate(chosen):
        parts.append(item)
        if i < gaps:
            parts.append(" " * (base_gap + (1 if i < rem else 0)))

    bar_text = "".join(parts).ljust(usable_w)[:usable_w]
    safe_addstr(stdscr, height - 1, 0, bar_text, curses.A_REVERSE | curses.A_BOLD)