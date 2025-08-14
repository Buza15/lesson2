#!/usr/bin/env python3

import getpass
from datetime import datetime
from pathlib import Path
from typing import List, Tuple, Optional

from netmiko import ConnectHandler

# Basic settings. Edit these or leave defaults and you'll be prompted at runtime.
HOST = "CHANGE_ME"
USERNAME = "CHANGE_ME"
DEVICE_TYPE = "cisco_xe"  # "cisco_xe" for IOS-XE (e.g., ASR1000), "cisco_xr" for IOS-XR (e.g., ASR9000)
PORT = 22

# <<< Put your show commands here (one per string). Example:
# "show version",
# "show running-config",
USER_COMMANDS: List[str] = [
    # Add your commands here, e.g.:
    # "show version",
    # "show running-config",
]


def build_connection(host: str, username: str, password: str, device_type: str, port: int, secret: Optional[str]):
    return ConnectHandler(
        device_type=device_type,
        host=host,
        username=username,
        password=password,
        port=port,
        secret=secret or "",
        fast_cli=False,
    )


def disable_paging(connection, device_type: str) -> None:
    # Works for most IOS-XE and IOS-XR
    for cmd in ("terminal length 0", "terminal width 0"):
        try:
            connection.send_command(cmd)
        except Exception:
            # Ignore if device does not support the command
            pass


def run_commands(connection, commands: List[str]) -> List[Tuple[str, str]]:
    results: List[Tuple[str, str]] = []
    for cmd in commands:
        output = connection.send_command(cmd, use_textfsm=False)
        results.append((cmd, output))
    return results


def write_backup_file(host: str, results: List[Tuple[str, str]]) -> str:
    backup_dir = Path(__file__).resolve().parent / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = backup_dir / f"{host}_{timestamp}.txt"

    with out_path.open("w", encoding="utf-8") as f:
        f.write(f"# Backup from {host} at {timestamp}\n")
        for cmd, output in results:
            f.write(f"\n\n## COMMAND: {cmd}\n")
            f.write(output)
            f.write("\n")

    return str(out_path)


def main() -> None:
    if not USER_COMMANDS:
        print("USER_COMMANDS is empty. Edit the script and add your show commands under USER_COMMANDS.")
        return

    host = HOST if HOST != "CHANGE_ME" else input("Device IP/hostname: ").strip()
    username = USERNAME if USERNAME != "CHANGE_ME" else input("Username: ").strip()
    device_type = DEVICE_TYPE

    if not host:
        print("No host provided. Exiting.")
        return
    if not username:
        print("No username provided. Exiting.")
        return

    password = getpass.getpass(f"Password for {username}@{host}: ")
    enable_secret_input = getpass.getpass("Enable password (press Enter to skip): ")
    secret = enable_secret_input if enable_secret_input.strip() else None

    connection = None
    try:
        connection = build_connection(host, username, password, device_type, PORT, secret)
        disable_paging(connection, device_type)
        if secret:
            try:
                connection.enable()
            except Exception:
                pass
        results = run_commands(connection, USER_COMMANDS)
        out_path = write_backup_file(host, results)
        print(f"Backup saved to: {out_path}")
    finally:
        if connection is not None:
            try:
                connection.disconnect()
            except Exception:
                pass


if __name__ == "__main__":
    main()