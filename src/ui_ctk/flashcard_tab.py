"""
Flashcard-Tab für FocusForge
Spaced Repetition Lernkarten mit SM-2 Algorithmus
"""
import customtkinter as ctk
from src.storage import Storage
from src.spaced_repetition import SpacedRepetition
from src.constants import COLORS, RATINGS
from src.ui_ctk.ui_helpers import create_centered_header


class FlashcardTab(ctk.CTkFrame):
    """Tab für das Flashcard-Lernen mit SM-2 Spaced Repetition.

    Wechselt zwischen vier Modi:
        overview: Statistik-Dashboard mit Lernfortschritt
        study:    Interaktiver Lernmodus mit Bewertungsbuttons (Again/Hard/Good/Easy)
        manage:   Kartenübersicht mit Suche, Sortierung und CRUD
        add:      Formular zum Erstellen und Bearbeiten von Karten
    """

    def __init__(self, parent):
        """
        Args:
            parent: Übergeordnetes CTk-Widget (Content-Frame der Hauptapp)
        """
        super().__init__(parent, fg_color=COLORS['bg'])
        self.storage = Storage()
        self.settings = self.storage.load_settings()
        self.sr = SpacedRepetition()
        self.current_card = None
        self.show_answer = False
        self.mode = 'overview'  # 'overview', 'study', 'add'
        self.editing_card_id = None
        self.study_queue = []
        self.page = None
        self.setup_ui()

    def setup_ui(self):
        """Erstellt die UI-Komponenten"""
        # Page-Container begrenzt die maximale Breite im Content-Bereich
        self.page = ctk.CTkFrame(self, fg_color=COLORS['bg'])
        self.page.place(relx=0.5, rely=0.0, anchor="n", relheight=1.0)
        self.bind("<Configure>", self._on_resize)

        # Header
        header_frame, self.header = create_centered_header(self.page, "Flashcards")

        separator = ctk.CTkFrame(self.page, height=1, fg_color=COLORS['border'])
        separator.pack(fill='x', padx=20, pady=(0, 15))

        # Container für verschiedene Ansichten
        self.content_frame = ctk.CTkFrame(self.page, fg_color=COLORS['bg'])
        self.content_frame.pack(fill='both', expand=True, padx=20, pady=10)

        self.show_overview()

    def _on_resize(self, event=None):
        width = self.winfo_width()
        available = max(720, width - 40)
        target = int(width * 0.6)
        target = min(1000, target, available)
        target = max(720, target)
        if self.page:
            self.page.place_configure(width=target)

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

        reviewed_today = self.sr.get_reviewed_today_count(flashcards)

        stats_frame = ctk.CTkFrame(self.content_frame, fg_color=COLORS['bg'])
        stats_frame.pack(pady=(10, 20), fill='x')

        stats_data = [
            ("Gesamt", stats['total'], COLORS['fg']),
            ("Fällig", stats['due'], COLORS['danger']),
            ("Neu", stats['new'], COLORS['primary']),
            ("In Bearbeitung", stats['learning'], COLORS['warning']),
            ("Gemeistert", stats['mastered'], COLORS['success']),
            ("Heute gelernt", reviewed_today, COLORS['success'])
        ]

        # 2-spaltiges Grid; idx // 2 → Zeile, idx % 2 → Spalte
        stats_grid = ctk.CTkFrame(stats_frame, fg_color="transparent")
        stats_grid.pack(fill='x')
        stats_grid.grid_columnconfigure(0, weight=1)
        stats_grid.grid_columnconfigure(1, weight=1)

        for idx, (label, value, color) in enumerate(stats_data):
            card = ctk.CTkFrame(stats_grid, fg_color="#2d2d2d", corner_radius=10)
            card.grid(row=idx // 2, column=idx % 2, padx=8, pady=8, sticky="ew")
            title = ctk.CTkLabel(
                card,
                text=label,
                font=("Helvetica", 12),
                text_color=COLORS['secondary']
            )
            title.pack(anchor='w', padx=12, pady=(10, 0))
            value_label = ctk.CTkLabel(
                card,
                text=str(value),
                font=("Helvetica", 22, "bold"),
                text_color=color  # Farbe kommt aus stats_data und spiegelt den Zustand wider
            )
            value_label.pack(anchor='w', padx=12, pady=(0, 10))

        # Aktionsbuttons: Lernen zeigt die Anzahl fälliger Karten direkt im Label
        button_frame = ctk.CTkFrame(self.content_frame, fg_color=COLORS['bg'])
        button_frame.pack(pady=10)

        study_btn = ctk.CTkButton(
            button_frame,
            text=f"Lernen ({stats['due']})",
            command=self.show_study,
            fg_color=COLORS['primary'],
            width=160,
            height=40,
            font=("Helvetica", 16, "bold")
        )
        study_btn.pack(side='left', padx=8)

        add_btn = ctk.CTkButton(
            button_frame,
            text="Neue Karte",
            command=self.show_add,
            fg_color=COLORS['success'],
            width=140,
            height=40,
            font=("Helvetica", 14)
        )
        add_btn.pack(side='left', padx=8)

        manage_btn = ctk.CTkButton(
            button_frame,
            text="Karten verwalten",
            command=self.show_manage,
            fg_color=COLORS['secondary'],
            width=160,
            height=40,
            font=("Helvetica", 14)
        )
        manage_btn.pack(side='left', padx=8)

    def show_study(self):
        """Zeigt Lernmodus"""
        self.clear_content()
        self.mode = 'study'

        top_bar = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        top_bar.pack(fill='x', pady=(0, 10))

        ctk.CTkLabel(
            top_bar,
            text="Lernmodus",
            font=("Helvetica", 18, "bold"),
            text_color=COLORS['fg']
        ).pack(side='left')

        flashcards = self.storage.load_flashcards()
        due_cards = self.sr.get_due_cards(flashcards)
        new_limit = self.settings.get('flashcards_new_per_day', 10)
        new_cards = self.sr.get_new_cards_for_today(flashcards, new_limit)
        self.study_queue = due_cards + new_cards

        if not self.study_queue:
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

        self.current_card = self.study_queue[0]
        self.show_answer = False
        self.display_card()

    def display_card(self):
        """Zeigt aktuelle Karte"""
        self.clear_content()

        # Fortschrittsanzeige
        remaining = len(self.study_queue) if self.study_queue else 0
        progress = ctk.CTkLabel(
            self.content_frame,
            text=f"Noch {remaining} Karten",
            font=("Helvetica", 12),
            text_color=COLORS['secondary']
        )
        progress.pack(pady=10)

        # Karten-Container
        card_frame = ctk.CTkFrame(
            self.content_frame,
            fg_color="#2d2d2d",
            corner_radius=15,
            width=500,
            height=300
        )
        card_frame.pack(pady=30, padx=20)
        card_frame.pack_propagate(False)

        # Frage
        question_label = ctk.CTkLabel(
            card_frame,
            text=self.current_card.question,
            font=("Helvetica", 18, "bold"),
            text_color=COLORS['fg'],
            wraplength=450
        )
        question_label.pack(pady=20, padx=20)

        if self.show_answer:
            # Separator
            separator = ctk.CTkFrame(card_frame, height=2, fg_color=COLORS['secondary'])
            separator.pack(fill='x', padx=40, pady=10)

            # Antwort
            answer_label = ctk.CTkLabel(
                card_frame,
                text=self.current_card.answer,
                font=("Helvetica", 16),
                text_color=COLORS['fg'],
                wraplength=450
            )
            answer_label.pack(pady=20, padx=20)

            # Bewertungs-Buttons
            rating_frame = ctk.CTkFrame(self.content_frame, fg_color=COLORS['bg'])
            rating_frame.pack(pady=20)

            ratings = [
                ("Again", COLORS['danger'], RATINGS["Again"]),
                ("Hard", COLORS['warning'], RATINGS["Hard"]),
                ("Good", COLORS['success'], RATINGS["Good"]),
                ("Easy", COLORS['primary'], RATINGS["Easy"])
            ]

            for rating, color, quality in ratings:
                label = f"{rating} ({self._format_interval_label(quality)})"
                btn = ctk.CTkButton(
                    rating_frame,
                    text=label,
                    command=lambda r=rating: self.rate_card(RATINGS[r]),
                    fg_color=color,
                    width=110,
                    height=36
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

    def _estimate_interval_days(self, quality):
        """Schätzt das nächste Intervall in Tagen (ohne Speichern)"""
        easiness = self.current_card.easiness
        interval = self.current_card.interval
        repetitions = self.current_card.repetitions

        if quality < 3:
            return 0

        if quality == 4:
            if repetitions == 0:
                return 2
            if repetitions == 1:
                return 8
            return max(1, round(interval * easiness * 1.3))

        if repetitions == 0:
            return 1
        if repetitions == 1:
            return 6
        return max(1, round(interval * easiness))

    def _format_interval_label(self, quality: int) -> str:
        """Formatiert Intervall für Anzeige"""
        if quality < 3:
            return "in 5 min" if quality == 1 else "in 10 min"
        days = self._estimate_interval_days(quality)
        if days <= 1:
            return "morgen"
        if days == 2:
            return "in 2 Tagen"
        return f"in {days} Tagen"

    def toggle_answer(self):
        """Zeigt Antwort an"""
        self.show_answer = True
        self.display_card()

    def rate_card(self, quality):
        """Bewertet Karte und zeigt nächste"""
        updated_card = self.sr.calculate_next_review(self.current_card, quality)
        self.storage.update_flashcard(
            updated_card.id,
            easiness=updated_card.easiness,
            interval=updated_card.interval,
            repetitions=updated_card.repetitions,
            next_review=updated_card.next_review,
            last_reviewed=updated_card.last_reviewed
        )

        self.show_study()

    def show_add(self):
        """Zeigt Formular zum Hinzufügen neuer Karten"""
        self._show_card_form()

    def save_card(self):
        """Speichert neue Karte"""
        question = self.question_text.get("1.0", "end-1c").strip()
        answer = self.answer_text.get("1.0", "end-1c").strip()

        if question and answer:
            if self.editing_card_id is not None:
                self.storage.update_flashcard(self.editing_card_id, question=question, answer=answer)
            else:
                self.storage.add_flashcard(question, answer)
            self.show_overview()

    def show_manage(self):
        """Zeigt Kartenverwaltung"""
        self.clear_content()
        self.mode = 'manage'
        self.editing_card_id = None

        header_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        header_frame.pack(fill='x', pady=(0, 10))
        header_frame.grid_columnconfigure(0, weight=1)
        header_frame.grid_columnconfigure(1, weight=1)
        header_frame.grid_columnconfigure(2, weight=1)

        ctk.CTkLabel(
            header_frame,
            text="Karten verwalten",
            font=("Helvetica", 18, "bold"),
            text_color=COLORS['fg']
        ).grid(row=0, column=0, sticky='w')

        self.sort_var = ctk.StringVar(value="Neueste")
        sort_menu = ctk.CTkOptionMenu(
            header_frame,
            variable=self.sort_var,
            values=["Neueste", "Intervall ↑", "Intervall ↓"],
            width=140,
            height=32
        )
        sort_menu.grid(row=0, column=1)

        self.manage_search_var = ctk.StringVar(value="")
        self.manage_search_entry = ctk.CTkEntry(
            header_frame,
            textvariable=self.manage_search_var,
            placeholder_text="Suche...",
            height=32,
            width=200
        )
        self.manage_search_entry.grid(row=0, column=2, sticky='e')
        self.manage_search_entry.insert(0, "Suche")
        self.manage_search_entry.bind("<FocusIn>", self._clear_manage_search_placeholder)
        self.manage_search_entry.bind("<FocusOut>", self._restore_manage_search_placeholder)
        self.manage_search_entry.bind("<KeyRelease>", lambda e: self.render_manage_cards())
        self.sort_var.trace_add("write", lambda *_: self.render_manage_cards())

        # ScrollableFrame für alle Karten
        self.cards_frame = ctk.CTkScrollableFrame(
            self.content_frame,
            fg_color=COLORS['bg'],
            height=400
        )
        self.cards_frame.pack(fill='both', expand=True, pady=10)
        self.render_manage_cards()

        # Zurück Button
        back_btn = ctk.CTkButton(
            self.content_frame,
            text="Zurück",
            command=self.show_overview,
            fg_color=COLORS['secondary']
        )
        back_btn.pack(pady=10)

    def render_manage_cards(self):
        """Rendert Karten in der Verwaltung (mit Filter)"""
        for widget in self.cards_frame.winfo_children():
            widget.destroy()

        flashcards = self.storage.load_flashcards()
        # Suchbegriff normalisieren
        query = self.manage_search_var.get().strip().lower() if hasattr(self, 'manage_search_var') else ""
        if query == "suche":
            query = ""
        if query:
            flashcards = [
                card for card in flashcards
                if query in card.question.lower()
                or query in card.answer.lower()
            ]

        sort_mode = self.sort_var.get() if hasattr(self, 'sort_var') else "Neueste"
        if sort_mode == "Intervall ↑":
            flashcards.sort(key=lambda card: card.interval)
        elif sort_mode == "Intervall ↓":
            flashcards.sort(key=lambda card: card.interval, reverse=True)

        if not flashcards:
            ctk.CTkLabel(
                self.cards_frame,
                text="Keine Karten gefunden",
                font=("Helvetica", 14),
                text_color=COLORS['secondary']
            ).pack(pady=30)
            return

        for card in flashcards:
            card_container = ctk.CTkFrame(
                self.cards_frame,
                fg_color="#2d2d2d",
                corner_radius=10
            )
            card_container.pack(fill='x', pady=6, padx=6)

            ctk.CTkLabel(
                card_container,
                text=f"F: {card.question}",
                font=("Helvetica", 12, "bold"),
                text_color=COLORS['fg'],
                anchor='w',
                wraplength=620
            ).pack(fill='x', padx=12, pady=(10, 4))

            ctk.CTkLabel(
                card_container,
                text=f"A: {card.answer}",
                font=("Helvetica", 11),
                text_color=COLORS['secondary'],
                anchor='w',
                wraplength=620
            ).pack(fill='x', padx=12, pady=(0, 6))

            last_reviewed = (card.last_reviewed or '')[:10] or '-'
            ctk.CTkLabel(
                card_container,
                text=f"Wiederholungen: {card.repetitions} | Intervall: {card.interval}d | Letztes Review: {last_reviewed}",
                font=("Helvetica", 10),
                text_color=COLORS['secondary'],
                anchor='w'
            ).pack(fill='x', padx=12, pady=(0, 8))

            action_frame = ctk.CTkFrame(card_container, fg_color="transparent")
            action_frame.pack(fill='x', padx=12, pady=(0, 10))

            edit_btn = ctk.CTkButton(
                action_frame,
                text="Bearbeiten",
                command=lambda c=card: self.show_edit(c),
                fg_color=COLORS['primary'],
                width=100,
                height=26
            )
            edit_btn.pack(side='left')

            delete_btn = ctk.CTkButton(
                action_frame,
                text="Löschen",
                command=lambda c=card.id: self.delete_card(c),
                fg_color=COLORS['danger'],
                width=90,
                height=26
            )
            delete_btn.pack(side='right', padx=(0, 4))

    def _clear_manage_search_placeholder(self, event=None):
        if self.manage_search_entry.get().strip().lower() == "suche":
            self.manage_search_entry.delete(0, 'end')

    def _restore_manage_search_placeholder(self, event=None):
        if not self.manage_search_entry.get().strip():
            self.manage_search_entry.insert(0, "Suche")

    def show_edit(self, card):
        """Zeigt Formular zum Bearbeiten einer Karte"""
        self._show_card_form(card)

    def _show_card_form(self, card=None):
        """Gemeinsames Formular für Neu/Bearbeiten"""
        self.clear_content()
        self.mode = 'add'
        self.editing_card_id = card.id if card else None

        form_frame = ctk.CTkFrame(self.content_frame, fg_color=COLORS['bg'])
        form_frame.pack(pady=30, padx=20, fill='both', expand=True)

        ctk.CTkLabel(
            form_frame,
            text="Frage:",
            font=("Helvetica", 14),
            text_color=COLORS['fg']
        ).pack(pady=(10, 5), anchor='w')

        self.question_text = ctk.CTkTextbox(form_frame, height=100)
        self.question_text.pack(fill='x', pady=5)

        ctk.CTkLabel(
            form_frame,
            text="Antwort:",
            font=("Helvetica", 14),
            text_color=COLORS['fg']
        ).pack(pady=(20, 5), anchor='w')

        self.answer_text = ctk.CTkTextbox(form_frame, height=100)
        self.answer_text.pack(fill='x', pady=5)

        if card:
            self.question_text.insert("1.0", card.question)
            self.answer_text.insert("1.0", card.answer)

        button_frame = ctk.CTkFrame(form_frame, fg_color="transparent")
        button_frame.pack(pady=30)

        save_label = "Änderungen speichern" if card else "Speichern"
        save_width = 160 if card else 120
        save_btn = ctk.CTkButton(
            button_frame,
            text=save_label,
            command=self.save_card,
            fg_color=COLORS['success'],
            width=save_width
        )
        save_btn.pack(side='left', padx=10)

        cancel_target = self.show_manage if card else self.show_overview
        cancel_btn = ctk.CTkButton(
            button_frame,
            text="Abbrechen",
            command=cancel_target,
            fg_color=COLORS['secondary'],
            width=120
        )
        cancel_btn.pack(side='left', padx=10)

    def delete_card(self, card_id):
        """Löscht eine Karte"""
        self.storage.delete_flashcard(card_id)
        if self.mode == 'manage':
            self.render_manage_cards()
        else:
            self.show_manage()
