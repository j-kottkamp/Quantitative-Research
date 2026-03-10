import os
import runpy
from main.scripts.open_gui import main

cwd = os.getcwd()

os.chdir("main")

try:
    main()
finally:
    os.chdir(cwd)
