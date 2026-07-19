# Task Platform

Local-first Windows desktop task management platform built with Python and PySide6.

## Run

Create a Python 3.11+ virtual environment, install the project, then start it:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
task-platform
```

By default, application data is stored in `%LOCALAPPDATA%\TaskPlatform`. Use
`task-platform --data-dir C:\path\to\data` to use a different location.
# Task Platform

The desktop UI is a PySide6 implementation of the approved Task Platform
prototype. The dashboard, navigation, tables, dialogs, and settings screens
are live widgets backed by the existing MVVM view models and services.

## Run

```powershell
python -m pip install -e .
task-platform
```
