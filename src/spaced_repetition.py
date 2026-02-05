"""
SM-2 Algorithmus für Spaced Repetition
Implementiert das SuperMemo 2 Verfahren für optimale Lernintervalle
"""
from datetime import datetime, timedelta
from typing import Dict, Any


class SpacedRepetition:
    """Implementiert den SM-2 Algorithmus für Flashcards"""

    @staticmethod
    def calculate_next_review(card: Dict[str, Any], quality: int) -> Dict[str, Any]:
        """
        Berechnet das nächste Wiederholungsdatum basierend auf SM-2

        Args:
            card: Flashcard-Dictionary mit easiness, interval, repetitions
            quality: Bewertung (1=Again, 2=Hard, 3=Good, 4=Easy)

        Returns:
            Aktualisiertes Flashcard-Dictionary
        """
        easiness = card.get('easiness', 2.5)
        interval = card.get('interval', 0)
        repetitions = card.get('repetitions', 0)

        # Berechne neue Easiness
        easiness = max(1.3, easiness + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02)))

        # Berechne neues Interval
        if quality < 3:  # Again oder Hard
            repetitions = 0
            interval = 1
        else:
            if repetitions == 0:
                interval = 1
            elif repetitions == 1:
                interval = 6
            else:
                interval = round(interval * easiness)
            repetitions += 1

        # Berechne nächstes Review-Datum
        next_review = (datetime.now() + timedelta(days=interval)).isoformat()

        # Update card
        card.update({
            'easiness': easiness,
            'interval': interval,
            'repetitions': repetitions,
            'next_review': next_review,
            'last_reviewed': datetime.now().isoformat()
        })

        return card

    @staticmethod
    def get_due_cards(flashcards: list) -> list:
        """
        Gibt alle fälligen Flashcards zurück

        Args:
            flashcards: Liste aller Flashcards

        Returns:
            Liste der fälligen Flashcards
        """
        now = datetime.now()
        due_cards = []

        for card in flashcards:
            next_review = datetime.fromisoformat(card.get('next_review', now.isoformat()))
            if next_review <= now:
                due_cards.append(card)

        return due_cards

    @staticmethod
    def get_stats(flashcards: list) -> Dict[str, int]:
        """
        Berechnet Statistiken über Flashcards

        Args:
            flashcards: Liste aller Flashcards

        Returns:
            Dictionary mit Statistiken
        """
        total = len(flashcards)
        due = len(SpacedRepetition.get_due_cards(flashcards))
        new = len([c for c in flashcards if c.get('repetitions', 0) == 0])
        learning = len([c for c in flashcards if 0 < c.get('repetitions', 0) < 3])
        mastered = len([c for c in flashcards if c.get('repetitions', 0) >= 3])

        return {
            'total': total,
            'due': due,
            'new': new,
            'learning': learning,
            'mastered': mastered
        }
