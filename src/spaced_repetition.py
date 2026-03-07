"""
SM-2 Algorithmus für Spaced Repetition
Implementiert das SuperMemo 2 Verfahren für optimale Lernintervalle.
"""
from datetime import datetime, timedelta
import random
from typing import Dict, List
from src.models import Flashcard


class SpacedRepetition:
    """Implementiert den SM-2 Algorithmus für Flashcard-basiertes Lernen.

    Alle Methoden sind @staticmethod, da die Klasse keinen eigenen Zustand hält.
    """

    @staticmethod
    def calculate_next_review(card: Flashcard, quality: int) -> Flashcard:
        """Berechnet das nächste Wiederholungsdatum und aktualisiert SM-2-Parameter.

        Bewertungsskala (1–4):
            1 (Again): Reset auf 0, Wiederholung in 5 min
            2 (Hard):  Streak -1, Intervall -30%, Wiederholung in 10 min
            3 (Good):  Intervall wächst normal (×EF)
            4 (Easy):  Intervall wächst aggressiver (×EF×1.3)

        Die 1–4-Skala wird auf 1/2/4/5 remappt, damit Easy den EF tatsächlich
        erhöht (SM-2 ist für 0–5 ausgelegt).
        """
        easiness = card.easiness
        interval = card.interval
        repetitions = card.repetitions

        # SM-2 ist für 0-5 ausgelegt, daher 1-4 remappen: 1→1, 2→2, 3→4, 4→5
        q_mapped = {1: 1, 2: 2, 3: 4, 4: 5}[quality]
        easiness = max(1.3, easiness + (0.1 - (5 - q_mapped) * (0.08 + (5 - q_mapped) * 0.02)))

        if quality < 3:  # Again oder Hard: kurze Wiederholung innerhalb der Session
            if quality == 1:
                repetitions = 0
                interval = 0
            else:
                repetitions = max(0, repetitions - 1)
                interval = max(0, round(interval * 0.7))
        else:
            if quality == 4:  # Easy: aggressivere Intervallstufen
                if repetitions == 0:
                    interval = 2
                elif repetitions == 1:
                    interval = 8
                else:
                    interval = round(interval * easiness * 1.3)
            else:  # Good: Standard-SM-2-Stufen
                if repetitions == 0:
                    interval = 1
                elif repetitions == 1:
                    interval = 6
                else:
                    interval = round(interval * easiness)
            repetitions += 1

        # Again/Hard → Minuten, Good/Easy → Tage
        if quality < 3:
            minutes = 5 if quality == 1 else 10
            next_review = (datetime.now() + timedelta(minutes=minutes)).isoformat()
        else:
            next_review = (datetime.now() + timedelta(days=interval)).isoformat()

        card.easiness = easiness
        card.interval = interval
        card.repetitions = repetitions
        card.next_review = next_review
        card.last_reviewed = datetime.now().isoformat()

        return card

    @staticmethod
    def get_due_cards(flashcards: List[Flashcard]) -> List[Flashcard]:
        """Gibt alle fälligen Karten zurück, zufällig gemischt um Lernmuster zu vermeiden."""
        now = datetime.now()
        due_cards = [
            card for card in flashcards
            if datetime.fromisoformat(card.next_review) <= now
        ]
        random.shuffle(due_cards)
        return due_cards

    @staticmethod
    def get_new_cards_for_today(flashcards: List[Flashcard], limit: int) -> List[Flashcard]:
        """Gibt neue Karten für heute zurück, begrenzt auf das Tageslimit.

        Nur Karten die heute erstmals bewertet wurden zählen als 'eingeführt'
        (created_at == heute AND last_reviewed gesetzt).
        """
        today = datetime.now().strftime('%Y-%m-%d')
        already_introduced = len([
            card for card in flashcards
            if card.created_at[:10] == today and card.last_reviewed
        ])
        remaining = max(0, limit - already_introduced)
        if remaining == 0:
            return []

        new_cards = [card for card in flashcards if card.repetitions == 0]
        random.shuffle(new_cards)
        return new_cards[:remaining]

    @staticmethod
    def get_stats(flashcards: List[Flashcard]) -> Dict[str, int]:
        """Gibt Lernfortschritt-Statistiken zurück (total, due, new, learning, mastered)."""
        now = datetime.now()
        return {
            'total': len(flashcards),
            'due': len([card for card in flashcards if datetime.fromisoformat(card.next_review) <= now]),
            'new': len([card for card in flashcards if card.repetitions == 0]),
            'learning': len([card for card in flashcards if 0 < card.repetitions < 3]),
            'mastered': len([card for card in flashcards if card.repetitions >= 3]),
        }

    @staticmethod
    def get_reviewed_today_count(flashcards: List[Flashcard]) -> int:
        """Zählt die heute bewerteten Karten anhand von last_reviewed."""
        today = datetime.now().strftime('%Y-%m-%d')
        return sum(1 for card in flashcards
                   if card.last_reviewed and card.last_reviewed[:10] == today)
