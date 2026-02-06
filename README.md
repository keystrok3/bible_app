# Bible App

Desktop-first Flet app for a bilingual Bible study tool (English and Swahili).

## Requirements
- Python 3.12+
- Linux or Windows

## Setup
1. Create a virtual environment and install dependencies:
```bash
python -m venv venv
venv/bin/pip install -r requirements.txt
```

2. Build the SQLite database from the JSON sources:
```bash
venv/bin/python database_manager.py
```

3. Run the app:
```bash
venv/bin/python src/app.py
```

### Windows equivalents
```bash
python -m venv venv
venv\\Scripts\\pip.exe install -r requirements.txt
venv\\Scripts\\python.exe database_manager.py
venv\\Scripts\\python.exe src\\app.py
```

## Notes
- The JSON files (`kjv.json`, `swahili-bible-edition.json`) are required to build the database.
- Search uses SQLite FTS; rebuild the DB if you update the JSON data.
- Projector mode is launched from Reader mode via the header icon.

## Build Executables (PyInstaller)
Linux:
```bash
bash build_linux.sh
```

Windows (PowerShell):
```powershell
.\build_windows.ps1
```

The output will be in `dist/`.
