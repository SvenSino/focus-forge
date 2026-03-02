# FocusForge

Eine moderne Lern-Produktivitäts-App mit FLET.

## Features

### 📋 ToDo-Liste
- Aufgaben mit Prioritäten (Niedrig, Mittel, Hoch)
- Datumsbasierte Organisation
- Farbcodierte Prioritäten
- Aufgaben als erledigt markieren

### ⏱️ Pomodoro-Timer
- Fokus- und Pausenphasen
- Anpassbare Zeiteinstellungen
- Start, Pause und Reset-Funktionen
- Automatischer Phasenwechsel

### 🎴 Flashcards
- Spaced Repetition mit SM-2 Algorithmus
- Fälligkeitsverwaltung
- Bewertungssystem (Again, Hard, Good, Easy)
- Lernmodus mit Kartenverwaltung

## Installation

1. Virtuelle Umgebung aktivieren:
```bash
source .venv/bin/activate  # macOS/Linux
# oder
.venv\Scripts\activate  # Windows
```

2. Dependencies installieren:
```bash
pip install customtkinter
```

## Nutzung

Starte die App mit:
```bash
python app.py
```

## Projektstruktur

```
focus-forge/
├── app.py                 # Hauptanwendung
├── data/                 # JSON-Datenspeicher
│   ├── todos.json
│   └── flashcards.json
└── src/
    ├── constants.py      # Konfiguration
    ├── storage.py        # Datenverwaltung
    ├── spaced_repetition.py  # SM-2 Algorithmus
    └── ui_ctk/          # CustomTkinter UI
        ├── todo_tab.py
        ├── pomodoro_tab.py
        └── flashcard_tab.py
```

## Layout
- Links eine Sidebar bei der zwischen den Anwendungen gewechselt werden kann


## Technologien

- **Flet 0.28.3**: Moderne UI-Bibliothek für Python
- **JSON**: Datenspeicherung
- **SM-2 Algorithmus**: Intelligente Flashcard-Wiederholung

## Entwicklung

Die App wurde von Flet auf CustomTkinter migriert für:
- Bessere Stabilität
- Einfacheres Debugging
- Moderne UI
- Bessere Performance
