#!/usr/bin/env python3
"""
AI变现观察站 — 稳定启动器
自动杀死旧进程，启动服务，带健康检查和自动重启。
用法: python3 launch.py
"""

import subprocess
import time
import signal
import sys
import os
from pathlib import Path

PORT = 8771
PROJECT_DIR = Path("/home/deng1/projects/ai-monetization-hub")
MAX_RESTARTS = 5
RESTART_WINDOW = 60  # seconds
HEALTH_URL = f"http://127.0.0.1:{PORT}/api/stats"


def kill_on_port(port):
    """Kill any process holding the port."""
    for sig in [signal.SIGTERM, signal.SIGKILL]:
        try:
            subprocess.run(
                ["fuser", "-k", f"{port}/tcp"],
                timeout=5, capture_output=True
            )
        except Exception:
            pass
    # Also kill any known uvicorn/server processes
    try:
        subprocess.run(
            ["pkill", "-f", f"uvicorn.*:{port}"],
            timeout=3, capture_output=True
        )
    except Exception:
        pass
    time.sleep(1.5)


def health_check():
    """Check if server is responding."""
    try:
        r = subprocess.run(
            ["curl", "-sf", HEALTH_URL],
            capture_output=True, timeout=5
        )
        if r.returncode == 0 and "total_entries" in r.stdout.decode():
            return True
    except Exception:
        pass
    return False


def main():
    os.chdir(PROJECT_DIR)
    print(f"[launcher] AI变现观察站 启动器 v1.0")
    print(f"[launcher] 端口: {PORT}")

    # Step 1: Clean up old processes
    print("[launcher] 清理旧进程...")
    kill_on_port(PORT)

    # Step 2: Start server
    print("[launcher] 启动服务...")
    restarts = 0
    window_start = time.time()

    while True:
        if restarts >= MAX_RESTARTS:
            now = time.time()
            if now - window_start < RESTART_WINDOW:
                print(f"[launcher] {RESTART_WINDOW}s内重启{restarts}次，退出")
                sys.exit(1)
            restarts = 0
            window_start = now

        proc = subprocess.Popen(
            [sys.executable, "server.py"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1
        )

        # Wait for startup
        time.sleep(3)
        if health_check():
            print(f"[launcher] 服务启动成功 ✓ (PID: {proc.pid})")
            restarts = 0  # reset counter on successful start
        else:
            print("[launcher] 健康检查失败，等待中...")
            time.sleep(2)
            if not health_check():
                print("[launcher] 启动超时，重启...")
                proc.terminate()
                proc.wait(timeout=5)
                restarts += 1
                continue

        # Monitor the process
        try:
            rc = proc.wait()
            print(f"[launcher] 服务退出 (code={rc})，重启中...")
            restarts += 1
            time.sleep(2)
        except KeyboardInterrupt:
            print("[launcher] 收到中断信号，关闭...")
            proc.terminate()
            proc.wait(timeout=5)
            break


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[launcher] 已退出")


