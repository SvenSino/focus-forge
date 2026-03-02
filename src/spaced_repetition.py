"""
SM-2 Algorithmus für Spaced Repetition
Implementiert das SuperMemo 2 Verfahren für optimale Lernintervalle.

Das SM-2-Verfahren passt das Wiederholungsintervall einer Karte dynamisch
an die individuelle Lernschwierigkeit an: einfache Karten werden seltener
gezeigt, schwierige häufiger.
"""
from datetime import datetime, timedelta
import random
from typing import Dict, List
from src.models import Flashcard


class SpacedRepetition:
    """Implementiert den SM-2 Algorithmus für Flashcard-basiertes Lernen.

    Alle Methoden sind als @staticmethod definiert, da die Klasse keinen
    eigenen Zustand hält – sie operiert ausschließlich auf übergebenen
    Flashcard-Objekten.

    SM-2-Kernkonzepte:
        easiness:    Leichtigkeitsfaktor; steigt bei guten, sinkt bei
                     schlechten Bewertungen (min. 1.3)
        interval:    Tage bis zur nächsten Wiederholung
        repetitions: Anzahl erfolgreicher Bewertungen in Folge;
                     bei Misserfolg auf 0 zurückgesetzt
    """

    @staticmethod
    def calculate_next_review(card: Flashcard, quality: int) -> Flashcard:
        """Berechnet das nächste Wiederholungsdatum und aktualisiert SM-2-Parameter.

        Passt easiness, interval und repetitions anhand der Nutzerbewertung an
        und setzt next_review sowie last_reviewed auf den aktuellen Zeitpunkt.

        Bewertungsskala (1–4) und ihre Auswirkungen:
            1 (Again): Karte komplett vergessen – Intervall und Streak auf 0,
                       nächste Wiederholung in 5 Minuten
            2 (Hard):  Karte mit Mühe erinnert – Streak -1, Intervall -30%,
                       nächste Wiederholung in 10 Minuten
            3 (Good):  Karte korrekt erinnert – Intervall wächst normal (×EF),
                       nächste Wiederholung in interval Tagen
            4 (Easy):  Karte mühelos erinnert – Intervall wächst aggressiver
                       (×EF×1.3), easiness steigt um 0.1

        Hinweis zur Skalierung: Die originale SM-2-Formel ist für eine 0–5-Skala
        ausgelegt. Die 1–4-Skala wird auf 1/2/4/5 remappt, damit Easy den
        Leichtigkeitsfaktor tatsächlich erhöht (statt nur konstant zu halten).

        Args:
            card:    Die zu bewertende Flashcard (wird direkt modifiziert)
            quality: Nutzerbewertung als Integer (1=Again, 2=Hard, 3=Good, 4=Easy)

        Returns:
            Die modifizierte Flashcard mit aktualisierten SM-2-Parametern
        """
        easiness = card.easiness
        interval = card.interval
        repetitions = card.repetitions

        # Berechne neue Easiness
        # SM-2 ist für 0-5 ausgelegt, daher 1-4 remappen: 1→1, 2→2, 3→4, 4→5
        q_mapped = {1: 1, 2: 2, 3: 4, 4: 5}[quality]
        easiness = max(1.3, easiness + (0.1 - (5 - q_mapped) * (0.08 + (5 - q_mapped) * 0.02)))

        # Intervall-Berechnung nach Bewertung
        if quality < 3:  # Again oder Hard: kurze Wiederholung innerhalb der Session
            if quality == 1:
                # Komplett vergessen: kompletter Reset
                repetitions = 0
                interval = 0
            else:
                # Mit Mühe erinnert: Streak reduzieren, Intervall um 30% kürzen
                repetitions = max(0, repetitions - 1)
                interval = max(0, round(interval * 0.7))
        else:
            # Good/Easy: klassische SM-2-Intervalle
            if quality == 4:  # Easy: aggressivere Intervallstufen
                if repetitions == 0:
                    interval = 2          # Erste Wiederholung: übermorgen
                elif repetitions == 1:
                    interval = 8          # Zweite Wiederholung: in 8 Tagen
                else:
                    interval = round(interval * easiness * 1.3)
            else:  # Good: Standard-SM-2-Stufen
                if repetitions == 0:
                    interval = 1          # Erste Wiederholung: morgen
                elif repetitions == 1:
                    interval = 6          # Zweite Wiederholung: in 6 Tagen
                else:
                    interval = round(interval * easiness)
            repetitions += 1

        # Nächstes Review-Datum berechnen
        # Again/Hard: Minuten-Intervall für noch-heute-Wiederholung
        # Good/Easy:  Tage-Intervall für langfristiges Lernen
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
        """Gibt alle Karten zurück, deren Wiederholungsdatum erreicht oder überschritten ist.

        Die Ergebnisliste wird zufällig gemischt, um Lernmuster zu durchbrechen
        und die Erinnerungsleistung zu verbessern.

        Args:
            flashcards: Vollständige Liste aller Lernkarten

        Returns:
            Zufällig sortierte Liste der fälligen Karten (kann leer sein)
        """
        now = datetime.now()
        due_cards = []

        for card in flashcards:
            next_review = datetime.fromisoformat(card.next_review)
            if next_review <= now:
                due_cards.append(card)

        # Bewusst mischen, damit keine starre Reihenfolge entsteht
        random.shuffle(due_cards)
        return due_cards

    @staticmethod
    def get_new_cards_for_today(flashcards: List[Flashcard], limit: int) -> List[Flashcard]:
        """Gibt neue (noch nie gelernte) Karten für die heutige Session zurück.

        Begrenzt die täglich neu eingeführten Karten, um eine Überlastung zu
        vermeiden. Zählt dafür, wie viele Karten heute erstmals bewertet wurden,
        und gibt entsprechend viele ungesehene Karten zurück.

        Args:
            flashcards: Vollständige Liste aller Lernkarten
            limit:      Maximale Anzahl neuer Karten pro Tag (aus den Settings)

        Returns:
            Zufällig sortierte Liste neuer Karten (repetitions == 0),
            maximal so viele wie noch ins Tageslimit passen.
        """
        today = datetime.now().strftime('%Y-%m-%d')

        # Heute bereits eingeführte neue Karten zählen (erstellt heute + schon bewertet)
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
        """Berechnet eine Übersicht über den aktuellen Lernfortschritt.

        Kategorisiert alle Karten nach ihrem Lernstatus und zählt fällige
        Karten für die Anzeige im Übersichts-Dashboard.

        Args:
            flashcards: Vollständige Liste aller Lernkarten

        Returns:
            Dictionary mit folgenden Schlüsseln:
                total:    Gesamtanzahl aller Karten
                due:      Anzahl heute fälliger Karten
                new:      Karten die noch nie gelernt wurden (repetitions == 0)
                learning: Karten im Lernprozess (1 <= repetitions < 3)
                mastered: Karten als beherrscht eingestuft (repetitions >= 3)
        """
        total = len(flashcards)
        due = len(SpacedRepetition.get_due_cards(flashcards))
        new = len([card for card in flashcards if card.repetitions == 0])
        learning = len([card for card in flashcards if 0 < card.repetitions < 3])
        mastered = len([card for card in flashcards if card.repetitions >= 3])

        return {
            'total': total,
            'due': due,
            'new': new,
            'learning': learning,
            'mastered': mastered
        }

    @staticmethod
    def get_reviewed_today_count(flashcards: List[Flashcard]) -> int:
        """Zählt die Anzahl der heute bewerteten Karten.

        Wird im Dashboard unter "Heute gelernt" angezeigt, um dem Nutzer
        eine Rückmeldung über den Tagesfortschritt zu geben.

        Args:
            flashcards: Vollständige Liste aller Lernkarten

        Returns:
            Anzahl der Karten, bei denen last_reviewed auf heute zeigt
        """
        today = datetime.now().strftime('%Y-%m-%d')
        count = 0
        for card in flashcards:
            if card.last_reviewed and card.last_reviewed[:10] == today:
                count += 1
        return count
