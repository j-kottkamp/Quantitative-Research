import os

cwd = os.getcwd()
os.chdir('main')
print(os.getcwd())


try:
    from main.scripts.open_gui import main
    main()
finally:
    os.chdir(cwd)
