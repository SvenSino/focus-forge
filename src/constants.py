"""
Konfigurationskonstanten für FocusForge
"""

# Farben (Dark Mode)
COLORS = {
    'bg': '#1a1a1a',
    'fg': '#ffffff',
    'muted': '#7f8b99',
    'surface': '#242424',
    'surface_alt': '#2d2d2d',
    'border': '#2f2f2f',
    'primary': '#2563eb',
    'secondary': '#64748b',
    'success': '#10b981',
    'warning': '#f59e0b',
    'danger': '#ef4444',
    'low': '#10b981',
    'medium': '#f59e0b',
    'high': '#ef4444'
}

# Pomodoro-Einstellungen (in Sekunden)
POMODORO_SETTINGS = {
    'focus_time': 25 * 60,  # 25 Minuten
    'short_break': 5 * 60,   # 5 Minuten
    'long_break': 15 * 60    # 15 Minuten
}

# Pfade
DATA_DIR = 'data'
TODOS_FILE = f'{DATA_DIR}/todos.json'
TODOS_ARCHIVE_FILE = f'{DATA_DIR}/todos_archive.json'
FLASHCARDS_FILE = f'{DATA_DIR}/flashcards.json'
POMODORO_STATS_FILE = f'{DATA_DIR}/pomodoro_stats.json'
SETTINGS_FILE = f'{DATA_DIR}/settings.json'

# Default Settings
SETTINGS_DEFAULTS = {
    'window_geometry': '1000x700',
    'last_tab': 'todo',
    'pomodoro_minutes': {
        'focus': 25,
        'short_break': 5,
        'long_break': 15
    },
    'auto_start': False,
    'flashcards_new_per_day': 10
}

# Prioritäten
PRIORITIES = ['Niedrig', 'Mittel', 'Hoch']

# Flashcard Bewertungen
RATINGS = {
    'Again': 1,
    'Hard': 2,
    'Good': 3,
    'Easy': 4
}
