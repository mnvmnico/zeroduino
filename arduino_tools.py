"""compilar, subir, placa y puerto"""
import curses
import json
import os
import subprocess
from file_manager import get_project_path
from ui_curses import safe_addstr, select_from_menu, show_scrollable_text

COMMON_BOARDS = [
    ("Arduino Uno", "arduino:avr:uno"),
    ("Arduino Nano", "arduino:avr:nano"),
    ("Arduino Mega", "arduino:avr:mega"),
    ("ESP32 Dev", "esp32:esp32:esp32"),
]


def get_cli_cmd():
    """Usa el arduino-cli empaquetado en bin/ si existe; si no, el del sistema."""
    app_dir = os.path.dirname(os.path.abspath(__file__))
    local_cli = os.path.join(app_dir, "bin", "arduino-cli")
    if os.path.isfile(local_cli) and os.access(local_cli, os.X_OK):
        return local_cli
    return "arduino-cli"


def get_clean_env():
    """Garantiza un TMPDIR valido en Linux aunque se ejecute desde ADB."""
    env = os.environ.copy()
    tmpdir = env.get("TMPDIR", "")
    if not tmpdir or not os.path.isdir(tmpdir):
        env["TMPDIR"] = "/tmp"
    return env


def show_console_output(stdscr, title, output_text):
    show_scrollable_text(stdscr, title, output_text)


def ensure_core_installed(stdscr, fqbn):
    """Verifica si el nucleo de la placa esta instalado y lo descarga automaticamente si falta."""
    cli = get_cli_cmd()
    env = get_clean_env()
    parts = fqbn.split(":")
    if len(parts) < 2:
        return True, ""
    core_id = f"{parts[0]}:{parts[1]}"

    try:
        res = subprocess.run([cli, "core", "list"], capture_output=True, text=True, env=env)
        if res.returncode == 0 and core_id in res.stdout:
            return True, ""
    except FileNotFoundError:
        return False, "No se encontro 'arduino-cli' en la aplicacion ni en el sistema."
    except Exception as exc:
        return False, str(exc)

    height, _ = stdscr.getmaxyx()
    safe_addstr(stdscr, height - 1, 0, f" [Descargando {core_id}...] ", curses.A_REVERSE)
    stdscr.refresh()

    try:
        upd = subprocess.run([cli, "core", "update-index"], capture_output=True, text=True, env=env)
        if upd.returncode != 0:
            return False, (
                f"No se pudo actualizar el indice de placas.\n"
                f"Verifica tu conexion Wi-Fi.\n\n{upd.stderr or upd.stdout}"
            )

        inst = subprocess.run([cli, "core", "install", core_id], capture_output=True, text=True, env=env)
        if inst.returncode != 0:
            return False, (
                f"No se pudo instalar el nucleo '{core_id}'.\n"
                f"Verifica tu Wi-Fi.\n\n{inst.stderr or inst.stdout}"
            )
        return True, ""
    except Exception as exc:
        return False, str(exc)


def detect_serial_ports():
    ports = []
    try:
        res = subprocess.run(
            [get_cli_cmd(), "board", "list", "--format", "json"],
            capture_output=True,
            text=True,
            env=get_clean_env(),
        )
        if res.returncode == 0 and res.stdout:
            data = json.loads(res.stdout)
            for item in data.get("detected_ports", []):
                addr = item.get("port", {}).get("address")
                if addr:
                    ports.append(addr)
    except Exception:
        pass
    return ports


def select_board_menu(stdscr, current_fqbn):
    labels = [f"{name}" for name, _ in COMMON_BOARDS]
    idx = select_from_menu(stdscr, "Placa", labels)
    if idx is None:
        return current_fqbn, " [Placa sin cambios] "
    chosen_name, chosen_fqbn = COMMON_BOARDS[idx]
    return chosen_fqbn, f" [Placa: {chosen_name}] "


def select_port_menu(stdscr, current_port):
    ports = detect_serial_ports()
    if not ports:
        show_console_output(
            stdscr,
            "PUERTOS USB",
            "No se detectaron puertos.\nRevisa el cable y pon USB-SW en Host.",
        )
        return current_port, " [Sin puertos] "

    idx = select_from_menu(stdscr, "Puerto", ports)
    if idx is None:
        return current_port, " [Puerto sin cambios] "
    return ports[idx], f" [Puerto: {ports[idx]}] "


def compile_sketch(stdscr, project_name, fqbn):
    ok, err = ensure_core_installed(stdscr, fqbn)
    if not ok:
        show_console_output(stdscr, "CONFIGURACION", err)
        return

    height, _ = stdscr.getmaxyx()
    safe_addstr(stdscr, height - 1, 0, " [Compilando...] ", curses.A_REVERSE)
    stdscr.refresh()

    sketch_dir = get_project_path(project_name)
    try:
        res = subprocess.run(
            [get_cli_cmd(), "compile", "--fqbn", fqbn, sketch_dir],
            capture_output=True,
            text=True,
            env=get_clean_env(),
        )
        if res.returncode == 0:
            show_console_output(stdscr, "COMPILACION OK", res.stdout or "Sin errores.")
        else:
            show_console_output(stdscr, "ERROR COMPILAR", res.stderr or res.stdout)
    except FileNotFoundError:
        show_console_output(
            stdscr,
            "SIN ARDUINO-CLI",
            "No se encontro 'arduino-cli' en este sistema.",
        )
    except Exception as exc:
        show_console_output(stdscr, "ERROR INTERNO", str(exc))


def upload_sketch(stdscr, project_name, fqbn, port):
    ok, err = ensure_core_installed(stdscr, fqbn)
    if not ok:
        show_console_output(stdscr, "CONFIGURACION", err)
        return

    height, _ = stdscr.getmaxyx()
    safe_addstr(stdscr, height - 1, 0, " [Compilando y subiendo...] ", curses.A_REVERSE)
    stdscr.refresh()

    target_port = port
    if not target_port:
        detected = detect_serial_ports()
        target_port = detected[0] if detected else None

    if not target_port:
        show_console_output(
            stdscr,
            "SIN PLACA USB",
            "No se detecto placa.\nRevisa el cable y pon USB-SW en Host.",
        )
        return

    sketch_dir = get_project_path(project_name)
    try:
        res = subprocess.run(
            [
                get_cli_cmd(),
                "compile",
                "--upload",
                "-p",
                target_port,
                "--fqbn",
                fqbn,
                sketch_dir,
            ],
            capture_output=True,
            text=True,
            env=get_clean_env(),
        )
        if res.returncode == 0:
            show_console_output(stdscr, f"SUBIDO ({target_port})", res.stdout or "Carga completa.")
        else:
            show_console_output(stdscr, f"FALLO ({target_port})", res.stderr or res.stdout)
    except Exception as exc:
        show_console_output(stdscr, "ERROR AL SUBIR", str(exc))