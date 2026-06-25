import os
import sys
from pathlib import Path
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))
local_packages = project_root / ".packages"
if local_packages.exists(): sys.path.insert(0, str(local_packages))
from django.core.wsgi import get_wsgi_application
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "cyberclub.settings")
application = get_wsgi_application()
