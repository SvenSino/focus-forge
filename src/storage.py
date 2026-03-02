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

    Kapselt alle Lese- und Schreiboperationen auf die JSON-Dateien im data/-Verzeichnis.
    Jede Entität (Todo, Flashcard, Pomodoro-Statistik, Settings) hat eigene
    load/save/add/update/delete-Methoden, damit UI-Schichten niemals direkt
    auf das Dateisystem zugreifen müssen.

    Datenhaltung:
        todos.json          – aktive Aufgaben
        todos_archive.json  – erledigte und archivierte Aufgaben
        flashcards.json     – Lernkarten mit SM-2-Parametern
        pomodoro_stats.json – abgeschlossene Pomodoro-Einheiten
        settings.json       – App-Einstellungen (Fenstergeometrie, Zeiten, …)
    """

    def __init__(self):
        """Erstellt das data/-Verzeichnis und initialisiert fehlende JSON-Dateien."""
        os.makedirs(DATA_DIR, exist_ok=True)
        self._init_files()

    def _init_files(self):
        """Legt leere JSON-Dateien an, falls sie noch nicht existieren.

        Wird nur beim ersten App-Start oder nach manuellem Löschen aufgerufen.
        Settings werden mit SETTINGS_DEFAULTS vorbelegt, alle Listen-Dateien
        mit einem leeren Array.
        """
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
        """Schreibt beliebige Daten als formatiertes JSON in eine Datei.

        Args:
            filepath: Absoluter oder relativer Pfad zur Zieldatei
            data:     Beliebiges JSON-serialisierbares Objekt (Liste, Dict, …)

        Raises:
            RuntimeError: Wenn die Datei nicht geschrieben werden kann
                          (z.B. fehlende Schreibrechte oder volles Dateisystem)
        """
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except OSError as e:
            raise RuntimeError(f"Fehler beim Speichern von '{filepath}': {e}") from e

    def _load_json(self, filepath: str) -> Any:
        """Liest und parst eine JSON-Datei.

        Args:
            filepath: Pfad zur zu lesenden Datei

        Returns:
            Den deserialisierten Inhalt der Datei (typischerweise eine Liste).
            Bei nicht vorhandener Datei oder ungültigem JSON wird eine leere
            Liste zurückgegeben, damit die App weiter funktioniert.
        """
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    def _merge_settings(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Führt geladene Settings mit den Standardwerten zusammen.

        Stellt sicher, dass neu hinzugekommene Settings-Keys auch in älteren
        gespeicherten Dateien vorhanden sind, ohne bestehende Nutzerwerte zu
        überschreiben. Pomodoro-Minuten werden gesondert gemergt, da sie ein
        verschachteltes Dict bilden. Ungültige oder zu kleine Zeitwerte werden
        auf mindestens 1 Minute korrigiert.

        Args:
            data: Rohe Settings aus der JSON-Datei (kann unvollständig sein)

        Returns:
            Vollständiges Settings-Dictionary mit allen erforderlichen Keys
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

    # ------------------------------------------------------------------ #
    # Settings                                                             #
    # ------------------------------------------------------------------ #

    def load_settings(self) -> Dict[str, Any]:
        """Lädt die App-Einstellungen aus der JSON-Datei.

        Returns:
            Vollständiges Settings-Dictionary. Fehlende Keys werden mit
            SETTINGS_DEFAULTS aufgefüllt. Bei korrupter Datei werden die
            reinen Standardwerte zurückgegeben.
        """
        data = self._load_json(SETTINGS_FILE)
        if isinstance(data, dict):
            return self._merge_settings(data)
        return SETTINGS_DEFAULTS.copy()

    def save_settings(self, settings: Dict[str, Any]):
        """Speichert die App-Einstellungen.

        Führt vor dem Speichern einen Merge mit den Defaults durch, um
        sicherzustellen, dass die Datei immer vollständig ist.

        Args:
            settings: Das zu speichernde Settings-Dictionary
        """
        self._save_json(SETTINGS_FILE, self._merge_settings(settings))

    # ------------------------------------------------------------------ #
    # ToDos                                                                #
    # ------------------------------------------------------------------ #

    def load_todos(self) -> List[Todo]:
        """Lädt alle aktiven (nicht archivierten) Aufgaben.

        Returns:
            Liste von Todo-Objekten, sortiert nach Einfügereihenfolge.
            Leere Liste wenn keine Aufgaben vorhanden oder Datei fehlerhaft.
        """
        return [Todo.from_dict(todo) for todo in self._load_json(TODOS_FILE)]

    def save_todos(self, todos: List[Todo]):
        """Überschreibt die gespeicherte Aufgabenliste vollständig.

        Args:
            todos: Die vollständige, zu persistierende Liste von Todo-Objekten
        """
        self._save_json(TODOS_FILE, [todo.to_dict() for todo in todos])

    def add_todo(self, title: str, priority: str, date: str,
                 repeat: str = None, auto_priority: bool = True) -> Todo:
        """Erstellt eine neue Aufgabe und speichert sie.

        Die ID wird als max(vorhandene IDs) + 1 vergeben, um Kollisionen
        auch nach Löschungen zu vermeiden.

        Args:
            title:         Aufgabentitel (darf nicht leer sein)
            priority:      Prioritätsstufe ('Niedrig', 'Mittel', 'Hoch')
            date:          Fälligkeitsdatum im Format YYYY-MM-DD
            repeat:        Wiederholungsintervall ('daily', 'weekly') oder None
            auto_priority: Wenn True, wird die Priorität basierend auf dem
                           Fälligkeitsdatum automatisch angepasst

        Returns:
            Das neu erstellte Todo-Objekt mit gesetzter ID und Zeitstempel
        """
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
        """Löscht ein Todo dauerhaft aus der aktiven Liste.

        Args:
            todo_id: ID des zu löschenden Todos
        """
        todos = self.load_todos()
        todos = [todo for todo in todos if todo.id != todo_id]
        self.save_todos(todos)

    # ------------------------------------------------------------------ #
    # Archiv                                                               #
    # ------------------------------------------------------------------ #

    def load_archived_todos(self) -> List[Todo]:
        """Lädt alle archivierten Aufgaben.

        Returns:
            Liste von Todo-Objekten aus dem Archiv, jeweils mit gesetztem
            archived_at-Zeitstempel.
        """
        return [Todo.from_dict(todo) for todo in self._load_json(TODOS_ARCHIVE_FILE)]

    def save_archived_todos(self, todos: List[Todo]):
        """Überschreibt die gespeicherte Archivliste vollständig.

        Args:
            todos: Die vollständige, zu persistierende Liste archivierter Todos
        """
        self._save_json(TODOS_ARCHIVE_FILE, [todo.to_dict() for todo in todos])

    def archive_todo(self, todo_id: int):
        """Verschiebt ein Todo aus der aktiven Liste ins Archiv.

        Setzt archived_at auf den aktuellen Zeitstempel und entfernt das Todo
        aus todos.json. Das Todo bleibt vollständig erhalten und kann
        wiederhergestellt werden.

        Args:
            todo_id: ID des zu archivierenden Todos
        """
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
        """Stellt ein archiviertes Todo in die aktive Liste zurück.

        Löscht archived_at und setzt completed auf False, damit das Todo
        wieder als offene Aufgabe erscheint.

        Args:
            todo_id: ID des wiederherzustellenden Todos
        """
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
        """Löscht ein archiviertes Todo dauerhaft (nicht wiederherstellbar).

        Args:
            todo_id: ID des zu löschenden archivierten Todos
        """
        archived = self.load_archived_todos()
        archived = [todo for todo in archived if todo.id != todo_id]
        self.save_archived_todos(archived)

    # ------------------------------------------------------------------ #
    # Flashcards                                                           #
    # ------------------------------------------------------------------ #

    def load_flashcards(self) -> List[Flashcard]:
        """Lädt alle Lernkarten inklusive ihrer SM-2-Parameter.

        Returns:
            Liste von Flashcard-Objekten. Leere Liste bei fehlender oder
            fehlerhafter Datei.
        """
        return [Flashcard.from_dict(card) for card in self._load_json(FLASHCARDS_FILE)]

    def save_flashcards(self, flashcards: List[Flashcard]):
        """Überschreibt die gespeicherte Kartenliste vollständig.

        Args:
            flashcards: Die vollständige, zu persistierende Liste von Flashcard-Objekten
        """
        self._save_json(FLASHCARDS_FILE, [card.to_dict() for card in flashcards])

    def add_flashcard(self, question: str, answer: str) -> Flashcard:
        """Erstellt eine neue Lernkarte mit SM-2-Startwerten und speichert sie.

        Neue Karten erhalten easiness=2.5, interval=0 und repetitions=0,
        sodass sie beim nächsten Lernstart als "neu" erkannt werden.

        Args:
            question: Fragetext der Karte
            answer:   Antworttext der Karte

        Returns:
            Das neu erstellte Flashcard-Objekt mit gesetzter ID und Zeitstempeln
        """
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
        """Aktualisiert einzelne Felder einer bestehenden Lernkarte.

        Wird nach jeder Bewertung aufgerufen, um die SM-2-Parameter
        (easiness, interval, repetitions, next_review, last_reviewed)
        zu persistieren.

        Args:
            card_id:  ID der zu aktualisierenden Karte
            **kwargs: Beliebige Flashcard-Felder als Schlüssel-Wert-Paare
        """
        flashcards = self.load_flashcards()
        for card in flashcards:
            if card.id == card_id:
                for key, value in kwargs.items():
                    setattr(card, key, value)
                break
        self.save_flashcards(flashcards)

    def delete_flashcard(self, card_id: int):
        """Löscht eine Lernkarte dauerhaft.

        Args:
            card_id: ID der zu löschenden Karte
        """
        flashcards = self.load_flashcards()
        flashcards = [card for card in flashcards if card.id != card_id]
        self.save_flashcards(flashcards)

    # ------------------------------------------------------------------ #
    # Pomodoro-Statistiken                                                 #
    # ------------------------------------------------------------------ #

    def load_pomodoro_stats(self) -> List[Dict[str, Any]]:
        """Lädt alle gespeicherten Pomodoro-Einträge.

        Returns:
            Liste von Dictionaries mit den Feldern 'id', 'date' (YYYY-MM-DD)
            und 'completed_at' (ISO-Zeitstempel).
        """
        return self._load_json(POMODORO_STATS_FILE)

    def save_pomodoro_stats(self, stats: List[Dict[str, Any]]):
        """Überschreibt die gespeicherte Statistikliste vollständig.

        Args:
            stats: Die vollständige, zu persistierende Liste von Pomodoro-Einträgen
        """
        self._save_json(POMODORO_STATS_FILE, stats)

    def add_pomodoro_stat(self) -> Dict[str, Any]:
        """Speichert einen neu abgeschlossenen Pomodoro.

        Wird vom PomodoroTab am Ende jeder Fokusphase aufgerufen.

        Returns:
            Das neu erstellte Statistik-Dictionary mit id, date und completed_at
        """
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
        """Gibt die Anzahl abgeschlossener Pomodoros für einen bestimmten Tag zurück.

        Args:
            date: Datum im Format YYYY-MM-DD

        Returns:
            Anzahl der Pomodoros an diesem Tag
        """
        stats = self.load_pomodoro_stats()
        return len([stat for stat in stats if stat['date'] == date])

    def get_pomodoros_for_period(self, days: int) -> Dict[str, int]:
        """Gibt die täglichen Pomodoro-Anzahlen für die letzten n Tage zurück.

        Args:
            days: Anzahl der zurückliegenden Tage (inkl. heute)

        Returns:
            Dictionary mit Datum (YYYY-MM-DD) als Key und Anzahl als Value.
            Tage ohne Pomodoros sind mit 0 enthalten, damit Lücken im
            Statistik-Chart sichtbar werden.
        """
        stats = self.load_pomodoro_stats()
        result = {}
        for i in range(days):
            date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
            result[date] = len([stat for stat in stats if stat['date'] == date])
        return result

    def get_pomodoro_streak(self) -> int:
        """Berechnet die aktuelle Streak (aufeinanderfolgende Tage mit Pomodoros).

        Zählt von heute rückwärts, wie viele aufeinanderfolgende Tage mindestens
        ein Pomodoro abgeschlossen wurde. Bricht ab, sobald ein Tag ohne Eintrag
        gefunden wird.

        Returns:
            Anzahl der aufeinanderfolgenden Tage mit mindestens einem Pomodoro.
            0 wenn heute kein Pomodoro abgeschlossen wurde.
        """
        stats = self.load_pomodoro_stats()
        # Alle Tage mit mindestens einem Pomodoro als Set für O(1)-Lookup
        dates = {stat.get('date') for stat in stats if stat.get('date')}
        streak = 0
        day = datetime.now().date()
        while day.strftime('%Y-%m-%d') in dates:
            streak += 1
            day = day - timedelta(days=1)
        return streak
