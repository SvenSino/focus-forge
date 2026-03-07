"""
Datenverwaltung für FocusForge
Speichert und lädt alle App-Daten als JSON-Dateien im data/-Verzeichnis.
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
from src.models import Todo, Flashcard


class Storage:
    """Zentrale Datenschicht von FocusForge.

    Kapselt alle Lese- und Schreiboperationen auf die JSON-Dateien im data/-Verzeichnis,
    damit UI-Schichten niemals direkt auf das Dateisystem zugreifen müssen.
    """

    def __init__(self):
        """Erstellt das data/-Verzeichnis und initialisiert fehlende JSON-Dateien."""
        os.makedirs(DATA_DIR, exist_ok=True)
        self._init_files()

    def _init_files(self):
        """Legt leere JSON-Dateien an, falls sie noch nicht existieren."""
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
        """Schreibt Daten als formatiertes JSON. Wirft RuntimeError bei Schreibfehlern."""
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except OSError as e:
            raise RuntimeError(f"Fehler beim Speichern von '{filepath}': {e}") from e

    def _load_json(self, filepath: str) -> Any:
        """Liest eine JSON-Datei. Gibt leere Liste zurück bei fehlender oder korrupter Datei."""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    def _merge_settings(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Führt geladene Settings mit den Standardwerten zusammen.

        Neu hinzugekommene Keys werden mit ihrem Default aufgefüllt, ohne
        bestehende Nutzerwerte zu überschreiben. Pomodoro-Zeitwerte werden
        auf mindestens 1 Minute geklemmt.
        """
        # Basis: Defaults, darüber die gespeicherten Werte legen
        merged = SETTINGS_DEFAULTS.copy()
        merged.update(data or {})

        # Pomodoro-Minuten separat mergen, da verschachteltes Dict
        pomodoro_defaults = SETTINGS_DEFAULTS.get('pomodoro_minutes', {})
        pomodoro_data = (data or {}).get('pomodoro_minutes', {})
        merged['pomodoro_minutes'] = {**pomodoro_defaults, **pomodoro_data}

        # Sanity-Check: Zeitwerte müssen positive Integer sein
        for key in ('focus', 'short_break', 'long_break'):
            try:
                value = int(merged['pomodoro_minutes'].get(key, pomodoro_defaults[key]))
            except (TypeError, ValueError):
                value = pomodoro_defaults[key]
            merged['pomodoro_minutes'][key] = max(1, value)

        try:
            merged['flashcards_new_per_day'] = max(1, int(merged.get('flashcards_new_per_day', 10)))
        except (TypeError, ValueError):
            merged['flashcards_new_per_day'] = 10

        return merged


    # Settings


    def load_settings(self) -> Dict[str, Any]:
        """Lädt Settings und füllt fehlende Keys mit SETTINGS_DEFAULTS auf."""
        data = self._load_json(SETTINGS_FILE)
        if isinstance(data, dict):
            return self._merge_settings(data)
        return SETTINGS_DEFAULTS.copy()

    def save_settings(self, settings: Dict[str, Any]):
        """Speichert Settings nach einem Merge mit den Defaults."""
        self._save_json(SETTINGS_FILE, self._merge_settings(settings))


    # ToDos


    def load_todos(self) -> List[Todo]:
        """Lädt alle aktiven Aufgaben."""
        return [Todo.from_dict(todo) for todo in self._load_json(TODOS_FILE)]

    def save_todos(self, todos: List[Todo]):
        """Überschreibt die Aufgabenliste vollständig."""
        self._save_json(TODOS_FILE, [todo.to_dict() for todo in todos])

    def add_todo(self, title: str, priority: str, date: str,
                 repeat: str = None, auto_priority: bool = True) -> Todo:
        """Erstellt eine neue Aufgabe mit auto-generierter ID und speichert sie."""
        todos = self.load_todos()
        next_id = max((todo.id for todo in todos), default=0) + 1
        todo = Todo(
            id=next_id,
            title=title,
            priority=priority,
            date=date,
            repeat=repeat,
            auto_priority=auto_priority,
        )
        todos.append(todo)
        self.save_todos(todos)
        return todo

    def update_todo(self, todo_id: int, **kwargs):
        """Aktualisiert einzelne Felder eines bestehenden Todos.

        Args:
            todo_id: ID des zu aktualisierenden Todos
            **kwargs: Beliebige Todo-Felder als Schlüssel-Wert-Paare,
                      z.B. completed=True oder starred=False
        """
        todos = self.load_todos()
        for todo in todos:
            if todo.id == todo_id:
                for key, value in kwargs.items():
                    setattr(todo, key, value)
                break
        self.save_todos(todos)

    def delete_todo(self, todo_id: int):
        """Löscht ein Todo dauerhaft aus der aktiven Liste."""
        todos = self.load_todos()
        todos = [todo for todo in todos if todo.id != todo_id]
        self.save_todos(todos)


    # Archiv


    def load_archived_todos(self) -> List[Todo]:
        """Lädt alle archivierten Aufgaben."""
        return [Todo.from_dict(todo) for todo in self._load_json(TODOS_ARCHIVE_FILE)]

    def save_archived_todos(self, todos: List[Todo]):
        """Überschreibt die Archivliste vollständig."""
        self._save_json(TODOS_ARCHIVE_FILE, [todo.to_dict() for todo in todos])

    def archive_todo(self, todo_id: int):
        """Verschiebt ein Todo in das Archiv und setzt archived_at."""
        todos = self.load_todos()
        archived = self.load_archived_todos()

        for todo in todos:
            if todo.id == todo_id:
                todo.archived_at = datetime.now().isoformat()
                archived.append(todo)
                break

        todos = [todo for todo in todos if todo.id != todo_id]
        self.save_todos(todos)
        self.save_archived_todos(archived)

    def restore_todo(self, todo_id: int):
        """Stellt ein archiviertes Todo wieder her (löscht archived_at, setzt completed=False)."""
        todos = self.load_todos()
        archived = self.load_archived_todos()

        for todo in archived:
            if todo.id == todo_id:
                todo.archived_at = None
                todo.completed = False
                todos.append(todo)
                break

        archived = [todo for todo in archived if todo.id != todo_id]
        self.save_todos(todos)
        self.save_archived_todos(archived)

    def delete_archived_todo(self, todo_id: int):
        """Löscht ein archiviertes Todo dauerhaft (nicht wiederherstellbar)."""
        archived = self.load_archived_todos()
        archived = [todo for todo in archived if todo.id != todo_id]
        self.save_archived_todos(archived)


    # Flashcards


    def load_flashcards(self) -> List[Flashcard]:
        """Lädt alle Lernkarten inklusive ihrer SM-2-Parameter."""
        return [Flashcard.from_dict(card) for card in self._load_json(FLASHCARDS_FILE)]

    def save_flashcards(self, flashcards: List[Flashcard]):
        """Überschreibt die Kartenliste vollständig."""
        self._save_json(FLASHCARDS_FILE, [card.to_dict() for card in flashcards])

    def add_flashcard(self, question: str, answer: str) -> Flashcard:
        """Erstellt eine neue Lernkarte mit SM-2-Startwerten (easiness=2.5, interval=0)."""
        flashcards = self.load_flashcards()
        next_id = max((card.id for card in flashcards), default=0) + 1
        flashcard = Flashcard(
            id=next_id,
            question=question,
            answer=answer,
        )
        flashcards.append(flashcard)
        self.save_flashcards(flashcards)
        return flashcard

    def update_flashcard(self, card_id: int, **kwargs):
        """Aktualisiert einzelne Felder einer Lernkarte per kwargs."""
        flashcards = self.load_flashcards()
        for card in flashcards:
            if card.id == card_id:
                for key, value in kwargs.items():
                    setattr(card, key, value)
                break
        self.save_flashcards(flashcards)

    def delete_flashcard(self, card_id: int):
        """Löscht eine Lernkarte dauerhaft."""
        flashcards = self.load_flashcards()
        flashcards = [card for card in flashcards if card.id != card_id]
        self.save_flashcards(flashcards)


    # Pomodoro-Statistiken


    def load_pomodoro_stats(self) -> List[Dict[str, Any]]:
        """Lädt alle Pomodoro-Einträge (Felder: id, date, completed_at)."""
        return self._load_json(POMODORO_STATS_FILE)

    def save_pomodoro_stats(self, stats: List[Dict[str, Any]]):
        """Überschreibt die Statistikliste vollständig."""
        self._save_json(POMODORO_STATS_FILE, stats)

    def add_pomodoro_stat(self) -> Dict[str, Any]:
        """Speichert einen abgeschlossenen Pomodoro mit Datum und Zeitstempel."""
        stats = self.load_pomodoro_stats()
        next_id = max((stat['id'] for stat in stats), default=0) + 1
        stat = {
            'id': next_id,
            'date': datetime.now().strftime('%Y-%m-%d'),
            'completed_at': datetime.now().isoformat()
        }
        stats.append(stat)
        self.save_pomodoro_stats(stats)
        return stat

    def get_pomodoros_by_date(self, date: str) -> int:
        """Gibt die Anzahl abgeschlossener Pomodoros für einen bestimmten Tag zurück."""
        stats = self.load_pomodoro_stats()
        return len([stat for stat in stats if stat['date'] == date])

    def get_pomodoros_for_period(self, days: int) -> Dict[str, int]:
        """Gibt tägliche Pomodoro-Anzahlen für die letzten n Tage zurück (Tage ohne Einträge = 0)."""
        stats = self.load_pomodoro_stats()
        result = {}
        for i in range(days):
            date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
            result[date] = len([stat for stat in stats if stat['date'] == date])
        return result

    def get_pomodoro_streak(self) -> int:
        """Berechnet die aktuelle Streak (aufeinanderfolgende Tage mit mindestens einem Pomodoro)."""
        stats = self.load_pomodoro_stats()
        dates = {stat.get('date') for stat in stats if stat.get('date')}  # Set für O(1)-Lookup
        streak = 0
        day = datetime.now().date()
        while day.strftime('%Y-%m-%d') in dates:
            streak += 1
            day = day - timedelta(days=1)
        return streak
