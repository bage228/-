#!/usr/bin/env python
import os
import sys
from pathlib import Path

project_root = Path(__file__).resolve().parent
sys.path.insert(0, str(project_root))
local_packages = project_root / ".packages"
if local_packages.exists():
    sys.path.insert(0, str(local_packages))

if __name__ == "__main__":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "cyberclub.settings")
    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)
