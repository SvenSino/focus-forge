"""
Datenverwaltung für FocusForge
Speichert und lädt ToDos und Flashcards aus JSON-Dateien
"""
import json
import os
from datetime import datetime, timedelta
from typing import List, Dict, Any
from src.constants import (
    TODOS_FILE,
    TODOS_ARCHIVE_FILE,
    FLASHCARDS_FILE,
    POMODORO_STATS_FILE,
    SETTINGS_FILE,
    SETTINGS_DEFAULTS,
    DATA_DIR
)


class Storage:
    """Verwaltet das Speichern und Laden von Daten"""

    def __init__(self):
        """Initialisiert Storage und erstellt data-Verzeichnis falls nötig"""
        os.makedirs(DATA_DIR, exist_ok=True)
        self._init_files()

    def _init_files(self):
        """Erstellt leere JSON-Dateien falls sie nicht existieren"""
        if not os.path.exists(TODOS_FILE):
            self._save_json(TODOS_FILE, [])
        if not os.path.exists(TODOS_ARCHIVE_FILE):
            self._save_json(TODOS_ARCHIVE_FILE, [])
        if not os.path.exists(FLASHCARDS_FILE):
            self._save_json(FLASHCARDS_FILE, [])
        if not os.path.exists(POMODORO_STATS_FILE):
            self._save_json(POMODORO_STATS_FILE, [])
        if not os.path.exists(SETTINGS_FILE):
            self._save_json(SETTINGS_FILE, SETTINGS_DEFAULTS)

    def _save_json(self, filepath: str, data: Any):
        """Speichert Daten als JSON"""
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def _load_json(self, filepath: str) -> Any:
        """Lädt Daten aus JSON-Datei"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    def _merge_settings(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Mergt geladene Settings mit Defaults"""
        merged = SETTINGS_DEFAULTS.copy()
        merged.update(data or {})
        pomodoro_defaults = SETTINGS_DEFAULTS.get('pomodoro_minutes', {})
        pomodoro_data = (data or {}).get('pomodoro_minutes', {})
        merged['pomodoro_minutes'] = {**pomodoro_defaults, **pomodoro_data}
        return merged

    # Settings-Methoden
    def load_settings(self) -> Dict[str, Any]:
        """Lädt App-Settings"""
        data = self._load_json(SETTINGS_FILE)
        if isinstance(data, dict):
            return self._merge_settings(data)
        return SETTINGS_DEFAULTS.copy()

    def save_settings(self, settings: Dict[str, Any]):
        """Speichert App-Settings"""
        self._save_json(SETTINGS_FILE, self._merge_settings(settings))

    # ToDo-Methoden
    def load_todos(self) -> List[Dict[str, Any]]:
        """Lädt alle ToDos"""
        return self._load_json(TODOS_FILE)

    def save_todos(self, todos: List[Dict[str, Any]]):
        """Speichert alle ToDos"""
        self._save_json(TODOS_FILE, todos)

    def add_todo(self, title: str, priority: str, date: str) -> Dict[str, Any]:
        """Fügt neues ToDo hinzu"""
        todos = self.load_todos()
        todo = {
            'id': len(todos) + 1,
            'title': title,
            'priority': priority,
            'date': date,
            'completed': False,
            'created_at': datetime.now().isoformat()
        }
        todos.append(todo)
        self.save_todos(todos)
        return todo

    def update_todo(self, todo_id: int, **kwargs):
        """Aktualisiert ein ToDo"""
        todos = self.load_todos()
        for todo in todos:
            if todo['id'] == todo_id:
                todo.update(kwargs)
                break
        self.save_todos(todos)

    def delete_todo(self, todo_id: int):
        """Löscht ein ToDo"""
        todos = self.load_todos()
        todos = [t for t in todos if t['id'] != todo_id]
        self.save_todos(todos)

    # Archiv-Methoden
    def load_archived_todos(self) -> List[Dict[str, Any]]:
        """Lädt alle archivierten ToDos"""
        return self._load_json(TODOS_ARCHIVE_FILE)

    def save_archived_todos(self, todos: List[Dict[str, Any]]):
        """Speichert alle archivierten ToDos"""
        self._save_json(TODOS_ARCHIVE_FILE, todos)

    def archive_todo(self, todo_id: int):
        """Archiviert ein erledigtes ToDo"""
        todos = self.load_todos()
        archived = self.load_archived_todos()

        for todo in todos:
            if todo['id'] == todo_id:
                todo['archived_at'] = datetime.now().isoformat()
                archived.append(todo)
                break

        todos = [t for t in todos if t['id'] != todo_id]
        self.save_todos(todos)
        self.save_archived_todos(archived)

    def restore_todo(self, todo_id: int):
        """Stellt ein archiviertes ToDo wieder her"""
        todos = self.load_todos()
        archived = self.load_archived_todos()

        for todo in archived:
            if todo['id'] == todo_id:
                todo.pop('archived_at', None)
                todo['completed'] = False
                todos.append(todo)
                break

        archived = [t for t in archived if t['id'] != todo_id]
        self.save_todos(todos)
        self.save_archived_todos(archived)

    def delete_archived_todo(self, todo_id: int):
        """Löscht ein archiviertes ToDo permanent"""
        archived = self.load_archived_todos()
        archived = [t for t in archived if t['id'] != todo_id]
        self.save_archived_todos(archived)

    # Flashcard-Methoden
    def load_flashcards(self) -> List[Dict[str, Any]]:
        """Lädt alle Flashcards"""
        return self._load_json(FLASHCARDS_FILE)

    def save_flashcards(self, flashcards: List[Dict[str, Any]]):
        """Speichert alle Flashcards"""
        self._save_json(FLASHCARDS_FILE, flashcards)

    def add_flashcard(self, question: str, answer: str) -> Dict[str, Any]:
        """Fügt neue Flashcard hinzu"""
        flashcards = self.load_flashcards()
        flashcard = {
            'id': len(flashcards) + 1,
            'question': question,
            'answer': answer,
            'easiness': 2.5,
            'interval': 0,
            'repetitions': 0,
            'next_review': datetime.now().isoformat(),
            'created_at': datetime.now().isoformat()
        }
        flashcards.append(flashcard)
        self.save_flashcards(flashcards)
        return flashcard

    def update_flashcard(self, card_id: int, **kwargs):
        """Aktualisiert eine Flashcard"""
        flashcards = self.load_flashcards()
        for card in flashcards:
            if card['id'] == card_id:
                card.update(kwargs)
                break
        self.save_flashcards(flashcards)

    def delete_flashcard(self, card_id: int):
        """Löscht eine Flashcard"""
        flashcards = self.load_flashcards()
        flashcards = [c for c in flashcards if c['id'] != card_id]
        self.save_flashcards(flashcards)

    # Pomodoro-Statistik-Methoden
    def load_pomodoro_stats(self) -> List[Dict[str, Any]]:
        """Lädt alle Pomodoro-Statistiken"""
        return self._load_json(POMODORO_STATS_FILE)

    def save_pomodoro_stats(self, stats: List[Dict[str, Any]]):
        """Speichert alle Pomodoro-Statistiken"""
        self._save_json(POMODORO_STATS_FILE, stats)

    def add_pomodoro_stat(self) -> Dict[str, Any]:
        """Fügt einen abgeschlossenen Pomodoro hinzu"""
        stats = self.load_pomodoro_stats()
        stat = {
            'id': len(stats) + 1,
            'date': datetime.now().strftime('%Y-%m-%d'),
            'completed_at': datetime.now().isoformat()
        }
        stats.append(stat)
        self.save_pomodoro_stats(stats)
        return stat

    def get_pomodoros_by_date(self, date: str) -> int:
        """Gibt die Anzahl der Pomodoros für ein bestimmtes Datum zurück"""
        stats = self.load_pomodoro_stats()
        return len([s for s in stats if s['date'] == date])

    def get_pomodoros_for_period(self, days: int) -> Dict[str, int]:
        """Gibt Pomodoros für die letzten n Tage zurück"""
        stats = self.load_pomodoro_stats()
        result = {}
        for i in range(days):
            date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
            result[date] = len([s for s in stats if s['date'] == date])
        return result
