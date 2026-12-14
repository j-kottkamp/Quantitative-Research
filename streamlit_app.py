import os
import sys

# Make the "main" package importable no matter which directory streamlit is started from
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from main.scripts.open_gui import main

main()
