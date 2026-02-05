"""
Flashcard-Tab für FocusForge
Spaced Repetition Lernkarten mit SM-2 Algorithmus
"""
import customtkinter as ctk
from src.storage import Storage
from src.spaced_repetition import SpacedRepetition
from src.constants import COLORS, RATINGS


class FlashcardTab(ctk.CTkFrame):
    """Flashcard Tab mit Spaced Repetition"""

    def __init__(self, parent):
        super().__init__(parent, fg_color=COLORS['bg'])
        self.storage = Storage()
        self.sr = SpacedRepetition()
        self.current_card = None
        self.show_answer = False
        self.mode = 'overview'  # 'overview', 'study', 'add'
        self.setup_ui()

    def setup_ui(self):
        """Erstellt die UI-Komponenten"""
        # Header
        self.header = ctk.CTkLabel(
            self,
            text="Flashcards",
            font=("Helvetica", 24, "bold"),
            text_color=COLORS['fg']
        )
        self.header.pack(pady=20)

        # Container für verschiedene Ansichten
        self.content_frame = ctk.CTkFrame(self, fg_color=COLORS['bg'])
        self.content_frame.pack(fill='both', expand=True, padx=20, pady=10)

        self.show_overview()

    def clear_content(self):
        """Löscht den Content-Frame"""
        for widget in self.content_frame.winfo_children():
            widget.destroy()

    def show_overview(self):
        """Zeigt Übersicht mit Statistiken"""
        self.clear_content()
        self.mode = 'overview'

        # Statistiken
        flashcards = self.storage.load_flashcards()
        stats = self.sr.get_stats(flashcards)

        stats_frame = ctk.CTkFrame(self.content_frame, fg_color=COLORS['bg'])
        stats_frame.pack(pady=20)

        stats_data = [
            ("Gesamt", stats['total'], COLORS['fg']),
            ("Fällig", stats['due'], COLORS['danger']),
            ("Neu", stats['new'], COLORS['primary']),
            ("In Bearbeitung", stats['learning'], COLORS['warning']),
            ("Gemeistert", stats['mastered'], COLORS['success'])
        ]

        for label, value, color in stats_data:
            stat_box = ctk.CTkFrame(stats_frame, fg_color="transparent")
            stat_box.pack(pady=5)
            ctk.CTkLabel(
                stat_box,
                text=f"{label}:",
                font=("Helvetica", 14),
                text_color=COLORS['secondary'],
                width=150,
                anchor='w'
            ).pack(side='left')
            ctk.CTkLabel(
                stat_box,
                text=str(value),
                font=("Helvetica", 14, "bold"),
                text_color=color
            ).pack(side='left')

        # Buttons
        button_frame = ctk.CTkFrame(self.content_frame, fg_color=COLORS['bg'])
        button_frame.pack(pady=30)

        study_btn = ctk.CTkButton(
            button_frame,
            text=f"Lernen ({stats['due']})",
            command=self.show_study,
            fg_color=COLORS['primary'],
            width=150,
            height=40,
            font=("Helvetica", 16)
        )
        study_btn.pack(pady=10)

        add_btn = ctk.CTkButton(
            button_frame,
            text="Neue Karte",
            command=self.show_add,
            fg_color=COLORS['success'],
            width=150,
            height=40,
            font=("Helvetica", 16)
        )
        add_btn.pack(pady=10)

        manage_btn = ctk.CTkButton(
            button_frame,
            text="Karten verwalten",
            command=self.show_manage,
            fg_color=COLORS['secondary'],
            width=150,
            height=40,
            font=("Helvetica", 16)
        )
        manage_btn.pack(pady=10)

    def show_study(self):
        """Zeigt Lernmodus"""
        self.clear_content()
        self.mode = 'study'

        flashcards = self.storage.load_flashcards()
        due_cards = self.sr.get_due_cards(flashcards)

        if not due_cards:
            ctk.CTkLabel(
                self.content_frame,
                text="Keine fälligen Karten!",
                font=("Helvetica", 18),
                text_color=COLORS['success']
            ).pack(pady=50)

            back_btn = ctk.CTkButton(
                self.content_frame,
                text="Zurück",
                command=self.show_overview,
                fg_color=COLORS['secondary']
            )
            back_btn.pack(pady=20)
            return

        self.current_card = due_cards[0]
        self.show_answer = False
        self.display_card()

    def display_card(self):
        """Zeigt aktuelle Karte"""
        self.clear_content()

        # Fortschrittsanzeige
        flashcards = self.storage.load_flashcards()
        due_cards = self.sr.get_due_cards(flashcards)
        progress = ctk.CTkLabel(
            self.content_frame,
            text=f"Noch {len(due_cards)} Karten",
            font=("Helvetica", 12),
            text_color=COLORS['secondary']
        )
        progress.pack(pady=10)

        # Karten-Container
        card_frame = ctk.CTkFrame(
            self.content_frame,
            fg_color=COLORS['primary'],
            corner_radius=15,
            width=500,
            height=300
        )
        card_frame.pack(pady=30, padx=20)
        card_frame.pack_propagate(False)

        # Frage
        question_label = ctk.CTkLabel(
            card_frame,
            text=self.current_card['question'],
            font=("Helvetica", 18, "bold"),
            text_color=COLORS['fg'],
            wraplength=450
        )
        question_label.pack(pady=20, padx=20)

        if self.show_answer:
            # Separator
            separator = ctk.CTkFrame(card_frame, height=2, fg_color=COLORS['fg'])
            separator.pack(fill='x', padx=40, pady=10)

            # Antwort
            answer_label = ctk.CTkLabel(
                card_frame,
                text=self.current_card['answer'],
                font=("Helvetica", 16),
                text_color=COLORS['fg'],
                wraplength=450
            )
            answer_label.pack(pady=20, padx=20)

            # Bewertungs-Buttons
            rating_frame = ctk.CTkFrame(self.content_frame, fg_color=COLORS['bg'])
            rating_frame.pack(pady=20)

            ratings = [
                ("Again", COLORS['danger']),
                ("Hard", COLORS['warning']),
                ("Good", COLORS['success']),
                ("Easy", COLORS['primary'])
            ]

            for rating, color in ratings:
                btn = ctk.CTkButton(
                    rating_frame,
                    text=rating,
                    command=lambda r=rating: self.rate_card(RATINGS[r]),
                    fg_color=color,
                    width=100
                )
                btn.pack(side='left', padx=5)
        else:
            # Antwort zeigen Button
            show_btn = ctk.CTkButton(
                self.content_frame,
                text="Antwort zeigen",
                command=self.toggle_answer,
                fg_color=COLORS['success'],
                width=150,
                height=40
            )
            show_btn.pack(pady=20)

        # Zurück Button
        back_btn = ctk.CTkButton(
            self.content_frame,
            text="Zurück zur Übersicht",
            command=self.show_overview,
            fg_color=COLORS['secondary']
        )
        back_btn.pack(pady=10)

    def toggle_answer(self):
        """Zeigt Antwort an"""
        self.show_answer = True
        self.display_card()

    def rate_card(self, quality):
        """Bewertet Karte und zeigt nächste"""
        updated_card = self.sr.calculate_next_review(self.current_card, quality)
        self.storage.update_flashcard(
            updated_card['id'],
            easiness=updated_card['easiness'],
            interval=updated_card['interval'],
            repetitions=updated_card['repetitions'],
            next_review=updated_card['next_review']
        )

        self.show_study()

    def show_add(self):
        """Zeigt Formular zum Hinzufügen neuer Karten"""
        self.clear_content()
        self.mode = 'add'

        form_frame = ctk.CTkFrame(self.content_frame, fg_color=COLORS['bg'])
        form_frame.pack(pady=30, padx=20, fill='both', expand=True)

        # Frage
        ctk.CTkLabel(
            form_frame,
            text="Frage:",
            font=("Helvetica", 14),
            text_color=COLORS['fg']
        ).pack(pady=(10, 5), anchor='w')

        self.question_text = ctk.CTkTextbox(form_frame, height=100)
        self.question_text.pack(fill='x', pady=5)

        # Antwort
        ctk.CTkLabel(
            form_frame,
            text="Antwort:",
            font=("Helvetica", 14),
            text_color=COLORS['fg']
        ).pack(pady=(20, 5), anchor='w')

        self.answer_text = ctk.CTkTextbox(form_frame, height=100)
        self.answer_text.pack(fill='x', pady=5)

        # Buttons
        button_frame = ctk.CTkFrame(form_frame, fg_color="transparent")
        button_frame.pack(pady=30)

        save_btn = ctk.CTkButton(
            button_frame,
            text="Speichern",
            command=self.save_card,
            fg_color=COLORS['success'],
            width=120
        )
        save_btn.pack(side='left', padx=10)

        cancel_btn = ctk.CTkButton(
            button_frame,
            text="Abbrechen",
            command=self.show_overview,
            fg_color=COLORS['secondary'],
            width=120
        )
        cancel_btn.pack(side='left', padx=10)

    def save_card(self):
        """Speichert neue Karte"""
        question = self.question_text.get("1.0", "end-1c").strip()
        answer = self.answer_text.get("1.0", "end-1c").strip()

        if question and answer:
            self.storage.add_flashcard(question, answer)
            self.show_overview()

    def show_manage(self):
        """Zeigt Kartenverwaltung"""
        self.clear_content()
        self.mode = 'manage'

        # ScrollableFrame für alle Karten
        cards_frame = ctk.CTkScrollableFrame(
            self.content_frame,
            fg_color=COLORS['bg'],
            height=400
        )
        cards_frame.pack(fill='both', expand=True, pady=10)

        flashcards = self.storage.load_flashcards()

        for card in flashcards:
            card_container = ctk.CTkFrame(
                cards_frame,
                fg_color=COLORS['bg'],
                border_width=1,
                border_color=COLORS['secondary']
            )
            card_container.pack(fill='x', pady=5, padx=5)

            # Frage
            ctk.CTkLabel(
                card_container,
                text=f"F: {card['question']}",
                font=("Helvetica", 12, "bold"),
                text_color=COLORS['fg'],
                anchor='w'
            ).pack(fill='x', padx=10, pady=(10, 5))

            # Antwort
            ctk.CTkLabel(
                card_container,
                text=f"A: {card['answer']}",
                font=("Helvetica", 11),
                text_color=COLORS['secondary'],
                anchor='w'
            ).pack(fill='x', padx=10, pady=(0, 5))

            # Statistik
            ctk.CTkLabel(
                card_container,
                text=f"Wiederholungen: {card['repetitions']} | Leichtigkeit: {card['easiness']:.1f}",
                font=("Helvetica", 10),
                text_color=COLORS['secondary'],
                anchor='w'
            ).pack(fill='x', padx=10, pady=(0, 5))

            # Löschen Button
            delete_btn = ctk.CTkButton(
                card_container,
                text="Löschen",
                command=lambda c=card['id']: self.delete_card(c),
                fg_color=COLORS['danger'],
                width=80,
                height=25
            )
            delete_btn.pack(pady=5)

        # Zurück Button
        back_btn = ctk.CTkButton(
            self.content_frame,
            text="Zurück",
            command=self.show_overview,
            fg_color=COLORS['secondary']
        )
        back_btn.pack(pady=10)

    def delete_card(self, card_id):
        """Löscht eine Karte"""
        self.storage.delete_flashcard(card_id)
        self.show_manage()
