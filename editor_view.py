import curses
from ui_curses import safe_addstr, safe_move


def _init_line_num_attr():
    """Inicializa el color azul para los números de línea con respaldo seguro."""
    try:
        if curses.has_colors():
            curses.start_color()
            try:
                curses.use_default_colors()
                bg = -1
            except curses.error:
                bg = curses.COLOR_BLACK
            curses.init_pair(1, curses.COLOR_CYAN, bg)
            return curses.color_pair(1) | curses.A_BOLD
    except curses.error:
        pass
    return curses.A_DIM


class CodeEditor:
    """Controla el texto, el cursor, los números de línea y el desplazamiento."""

    def __init__(self, lines=None, cursor_y=0, cursor_x=0):
        self.lines = list(lines) if lines else [""]
        self.cursor_y = 0
        self.cursor_x = 0
        self.scroll_y = 0
        self.scroll_x = 0
        self.line_num_attr = _init_line_num_attr()
        self.set_content(self.lines, cursor_y, cursor_x)

    def set_content(self, lines, cursor_y=0, cursor_x=0):
        self.lines = list(lines) if lines else [""]
        self.cursor_y = max(0, min(cursor_y, len(self.lines) - 1))
        self.cursor_x = max(0, min(cursor_x, len(self.lines[self.cursor_y])))
        self.scroll_y = 0
        self.scroll_x = 0

    def duplicate_line(self):
        self.lines.insert(self.cursor_y + 1, self.lines[self.cursor_y])
        self.cursor_y += 1
        self.cursor_x = 0

    def delete_line(self):
        if len(self.lines) > 1:
            del self.lines[self.cursor_y]
            self.cursor_y = min(self.cursor_y, len(self.lines) - 1)
            self.cursor_x = min(self.cursor_x, len(self.lines[self.cursor_y]))
            return " [Linea borrada] "
        self.lines = [""]
        self.cursor_y = 0
        self.cursor_x = 0
        return " [Linea limpiada] "

    def adjust_scroll(self, view_h, code_w):
        # Desplazamiento vertical
        if self.cursor_y < self.scroll_y:
            self.scroll_y = self.cursor_y
        elif self.cursor_y >= self.scroll_y + view_h:
            self.scroll_y = self.cursor_y - view_h + 1

        # Desplazamiento horizontal respecto al área de código
        if self.cursor_x < self.scroll_x:
            self.scroll_x = self.cursor_x
        elif self.cursor_x >= self.scroll_x + code_w:
            self.scroll_x = self.cursor_x - code_w + 1

    def render(self, stdscr, view_h, view_w):
        num_digits = max(2, len(str(len(self.lines))))
        gutter_w = num_digits + 1  # Ej: " 1 " o "12 "
        code_w = max(1, view_w - gutter_w)

        self.adjust_scroll(view_h, code_w)

        for row in range(view_h):
            line_idx = self.scroll_y + row
            if line_idx < len(self.lines):
                num_str = f"{line_idx + 1:>{num_digits}} "
                safe_addstr(stdscr, row, 0, num_str, self.line_num_attr)

                visible_part = self.lines[line_idx][self.scroll_x : self.scroll_x + code_w]
                safe_addstr(stdscr, row, gutter_w, visible_part)

        try:
            curses.curs_set(1)
        except curses.error:
            pass

        screen_y = self.cursor_y - self.scroll_y
        screen_x = gutter_w + (self.cursor_x - self.scroll_x)
        safe_move(stdscr, screen_y, screen_x)

    def handle_key(self, key, view_h):
        if key == curses.KEY_UP and self.cursor_y > 0:
            self.cursor_y -= 1
            self.cursor_x = min(self.cursor_x, len(self.lines[self.cursor_y]))

        elif key == curses.KEY_DOWN and self.cursor_y < len(self.lines) - 1:
            self.cursor_y += 1
            self.cursor_x = min(self.cursor_x, len(self.lines[self.cursor_y]))

        elif key == curses.KEY_LEFT:
            if self.cursor_x > 0:
                self.cursor_x -= 1
            elif self.cursor_y > 0:
                self.cursor_y -= 1
                self.cursor_x = len(self.lines[self.cursor_y])

        elif key == curses.KEY_RIGHT:
            if self.cursor_x < len(self.lines[self.cursor_y]):
                self.cursor_x += 1
            elif self.cursor_y < len(self.lines) - 1:
                self.cursor_y += 1
                self.cursor_x = 0

        elif key == curses.KEY_HOME:  # fn + K
            self.cursor_x = 0

        elif key == curses.KEY_END:  # fn + N
            self.cursor_x = len(self.lines[self.cursor_y])

        elif key == curses.KEY_PPAGE:  # fn + L (PageUp)
            self.cursor_y = max(0, self.cursor_y - view_h)
            self.cursor_x = min(self.cursor_x, len(self.lines[self.cursor_y]))

        elif key == curses.KEY_NPAGE:  # fn + M (PageDown)
            self.cursor_y = min(len(self.lines) - 1, self.cursor_y + view_h)
            self.cursor_x = min(self.cursor_x, len(self.lines[self.cursor_y]))

        elif key == curses.KEY_DC:  # fn + Backspace (Suprimir a la derecha)
            line = self.lines[self.cursor_y]
            if self.cursor_x < len(line):
                self.lines[self.cursor_y] = line[: self.cursor_x] + line[self.cursor_x + 1 :]
            elif self.cursor_y < len(self.lines) - 1:
                self.lines[self.cursor_y] += self.lines[self.cursor_y + 1]
                del self.lines[self.cursor_y + 1]

        elif key in (curses.KEY_BACKSPACE, 127, 8):
            if self.cursor_x > 0:
                line = self.lines[self.cursor_y]
                self.lines[self.cursor_y] = line[: self.cursor_x - 1] + line[self.cursor_x :]
                self.cursor_x -= 1
            elif self.cursor_y > 0:
                prev_len = len(self.lines[self.cursor_y - 1])
                self.lines[self.cursor_y - 1] += self.lines[self.cursor_y]
                del self.lines[self.cursor_y]
                self.cursor_y -= 1
                self.cursor_x = prev_len

        elif key in (curses.KEY_ENTER, 10, 13):
            line = self.lines[self.cursor_y]
            self.lines.insert(self.cursor_y + 1, line[self.cursor_x :])
            self.lines[self.cursor_y] = line[: self.cursor_x]
            self.cursor_y += 1
            self.cursor_x = 0

        elif key == 9:  # TAB -> 2 espacios
            line = self.lines[self.cursor_y]
            self.lines[self.cursor_y] = line[: self.cursor_x] + "  " + line[self.cursor_x :]
            self.cursor_x += 2

        elif 32 <= key <= 126:
            line = self.lines[self.cursor_y]
            self.lines[self.cursor_y] = line[: self.cursor_x] + chr(key) + line[self.cursor_x :]
            self.cursor_x += 1