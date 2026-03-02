"""
Datenmodelle für FocusForge
Typsichere Dataclasses für Todo und Flashcard
"""
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional, Dict, Any


@dataclass
class Todo:
    """Repräsentiert eine Aufgabe in der ToDo-Liste.

    Felder:
        id:            Eindeutige Integer-ID (auto-generiert via max+1)
        title:         Aufgabentitel
        priority:      Prioritätsstufe ('Niedrig', 'Mittel', 'Hoch')
        date:          Fälligkeitsdatum im Format YYYY-MM-DD
        completed:     True wenn die Aufgabe erledigt ist
        starred:       True wenn die Aufgabe priorisiert ist (max. 3 gleichzeitig)
        repeat:        Wiederholungsintervall ('daily', 'weekly') oder None
        auto_priority: Wenn True, wird die Priorität automatisch anhand des Fälligkeitsdatums erhöht
        created_at:    ISO-Zeitstempel der Erstellung
        archived_at:   ISO-Zeitstempel der Archivierung, oder None
    """
    id: int
    title: str
    priority: str
    date: str
    completed: bool = False
    starred: bool = False
    repeat: Optional[str] = None
    auto_priority: bool = True
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    archived_at: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Todo':
        """Erstellt ein Todo-Objekt aus einem Dictionary"""
        return cls(
            id=data['id'],
            title=data['title'],
            priority=data['priority'],
            date=data['date'],
            completed=data.get('completed', False),
            starred=data.get('starred', False),
            repeat=data.get('repeat'),
            auto_priority=data.get('auto_priority', True),
            created_at=data.get('created_at', datetime.now().isoformat()),
            archived_at=data.get('archived_at'),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Konvertiert das Todo-Objekt in ein Dictionary (None-Felder werden weggelassen)"""
        return {field_name: field_value for field_name, field_value in asdict(self).items() if field_value is not None}


@dataclass
class Flashcard:
    """Repräsentiert eine Lernkarte mit SM-2 Spaced-Repetition-Parametern.

    Felder:
        id:            Eindeutige Integer-ID (auto-generiert via max+1)
        question:      Fragetext
        answer:        Antworttext
        easiness:      SM-2 Leichtigkeitsfaktor (Startwert 2.5, min. 1.3); steigt bei Easy-Bewertungen
        interval:      Aktuelles Wiederholungsintervall in Tagen
        repetitions:   Anzahl erfolgreicher Wiederholungen in Folge
        next_review:   ISO-Zeitstempel des nächsten fälligen Reviews
        created_at:    ISO-Zeitstempel der Erstellung
        last_reviewed: ISO-Zeitstempel des letzten Reviews, oder None
    """
    id: int
    question: str
    answer: str
    easiness: float = 2.5
    interval: int = 0
    repetitions: int = 0
    next_review: str = field(default_factory=lambda: datetime.now().isoformat())
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    last_reviewed: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Flashcard':
        """Erstellt ein Flashcard-Objekt aus einem Dictionary"""
        return cls(
            id=data['id'],
            question=data['question'],
            answer=data['answer'],
            easiness=data.get('easiness', 2.5),
            interval=data.get('interval', 0),
            repetitions=data.get('repetitions', 0),
            next_review=data.get('next_review', datetime.now().isoformat()),
            created_at=data.get('created_at', datetime.now().isoformat()),
            last_reviewed=data.get('last_reviewed'),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Konvertiert das Flashcard-Objekt in ein Dictionary (None-Felder werden weggelassen)"""
        return {field_name: field_value for field_name, field_value in asdict(self).items() if field_value is not None}
