import ctypes
import logging
import os
import socket
import sys
from typing import Optional, TypedDict, cast

import psutil
import win32ts
from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

logging.basicConfig(
    filename=r"C:\Windows\Temp\check_in.log",
    format="[%(levelname)s] %(asctime)s = %(message)s",
    level=logging.INFO,
)

# Disable flask logger, it's not interesting.
log = logging.getLogger("werkzeug")
log.setLevel(logging.ERROR)


class SessionInfo(TypedDict):
    active: bool
    hostname: str


@app.get("/")
def get_system_info():
    client_session_id = session_id_of_client()
    if client_session_id is None:
        return jsonify({"error": "Could not determine client session ID"}), 400
    return jsonify(info_of_session(client_session_id))


def info_of_session(session_id: int) -> SessionInfo:
    session_state = win32ts.WTSQuerySessionInformation(
        win32ts.WTS_CURRENT_SERVER_HANDLE,
        session_id,
        win32ts.WTSConnectState,
    )
    session_client_name = win32ts.WTSQuerySessionInformation(
        win32ts.WTS_CURRENT_SERVER_HANDLE,
        session_id,
        win32ts.WTSClientName,
    )

    active = session_state == win32ts.WTSActive and not is_logonui_running(session_id)
    hostname = (
        socket.gethostname() if not session_client_name else session_client_name.lower()
    )
    return SessionInfo(active=active, hostname=hostname)


def session_id_of_client() -> Optional[int]:
    client_port = cast(int, request.environ.get("REMOTE_PORT"))
    client_pid = process_id_of_local_port(client_port)
    if client_pid is None:
        return None
    return session_id_of_process(client_pid)


def process_id_of_local_port(port: int) -> Optional[int]:
    return next(
        (c.pid for c in psutil.net_connections(kind="tcp") if c.laddr.port == port),
        None,
    )


def session_id_of_process(pid: int) -> int:
    proc_session_id = ctypes.c_ulong()
    ctypes.windll.kernel32.ProcessIdToSessionId(pid, ctypes.byref(proc_session_id))
    return proc_session_id.value


def is_logonui_running(session_id: int) -> bool:
    """If LogonUI.exe is running for the session"""
    return any(
        proc.name() == "LogonUI.exe" and session_id_of_process(proc.pid) == session_id
        for proc in psutil.process_iter()
    )


if __name__ == "__main__":
    # Because of the GPO, the working directory is in the domain sysvol which messes up cmd.exe
    os.chdir(r"C:\Windows\Temp")
    SERVER_HOSTNAME = os.getenv("SERVER_HOSTNAME", "localhost")
    SERVER_PORT = 15176

    # Flask enables some kind of reuseaddr so we check if something is using the port.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex((SERVER_HOSTNAME, SERVER_PORT)) == 0:
            sys.exit(1)

    app.run(host=SERVER_HOSTNAME, port=SERVER_PORT, debug=False)
