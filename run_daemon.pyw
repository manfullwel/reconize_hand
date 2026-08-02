"""
Headless background launcher for Auto CmdCam Daemon (No Console Window).
"""
import sys
import os

# Ensure src is on Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.main import run_daemon

if __name__ == "__main__":
    run_daemon()
