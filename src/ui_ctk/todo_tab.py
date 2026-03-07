"""
ToDo-Tab für FocusForge
Aufgabenverwaltung mit Prioritäten und Datumsfiltern
"""
import customtkinter as ctk
from datetime import datetime, timedelta
from src.storage import Storage
from src.constants import COLORS, PRIORITIES
from src.ui_ctk.ui_helpers import Tooltip, create_centered_header


class TodoTab(ctk.CTkFrame):
    """Tab für die ToDo-Verwaltung.

    Unterstützt Erstellen, Abschließen, Priorisieren (Sterne), Archivieren
    und Wiederherstellen von Aufgaben. Wiederkehrende Aufgaben werden
    automatisch auf das nächste gültige Datum vorgerückt.
    """

    def __init__(self, parent):
        """
        Args:
            parent: Übergeordnetes CTk-Widget (Content-Frame der Hauptapp)
        """
        super().__init__(parent, fg_color=COLORS['bg'])
        self.storage = Storage()
        self.show_archive = False
        self.page = None
        self.setup_ui()
        self.load_todos()

    def setup_ui(self):
        """Erstellt die UI-Komponenten"""
        # Page-Container begrenzt die maximale Breite im Content-Bereich
        self.page = ctk.CTkFrame(self, fg_color=COLORS['bg'])
        self.page.place(relx=0.5, rely=0.0, anchor="n", relheight=1.0)
        self.bind("<Configure>", self._on_resize)

        # Header
        header_frame, _ = create_centered_header(self.page, "ToDo-Liste")

        separator = ctk.CTkFrame(self.page, height=1, fg_color=COLORS['border'])
        separator.pack(fill='x', padx=20, pady=(0, 15))

        # Eingabebereich
        input_frame = ctk.CTkFrame(self.page, fg_color=COLORS['bg'])
        input_frame.pack(fill='x', padx=20, pady=10)

        # Aufgabentitel
        self.task_entry = ctk.CTkEntry(
            input_frame,
            placeholder_text="Neue Aufgabe...",
            width=300,
            height=35
        )
        self.task_entry.pack(side='left', padx=(0, 10))
        self.task_entry.bind("<Return>", lambda e: self.add_todo())

        # Priorität
        self.priority_var = ctk.StringVar(value=PRIORITIES[1])
        priority_menu = ctk.CTkOptionMenu(
            input_frame,
            variable=self.priority_var,
            values=PRIORITIES,
            width=120
        )
        priority_menu.pack(side='left', padx=(0, 10))

        # Datum
        self.date_entry = ctk.CTkEntry(
            input_frame,
            placeholder_text="YYYY-MM-DD",
            width=120
        )
        self.date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.date_entry.pack(side='left', padx=(0, 10))

        # Wiederholung
        self.repeat_var = ctk.StringVar(value="Keine")
        repeat_menu = ctk.CTkOptionMenu(
            input_frame,
            variable=self.repeat_var,
            values=["Keine", "Täglich", "Wöchentlich"],
            width=120
        )
        repeat_menu.pack(side='left', padx=(0, 10))

        # Hinzufügen-Button
        add_btn = ctk.CTkButton(
            input_frame,
            text="Hinzufügen",
            command=self.add_todo,
            fg_color=COLORS['primary'],
            width=100
        )
        add_btn.pack(side='left')

        # Tab-Buttons für Aktiv/Archiv
        tab_frame = ctk.CTkFrame(self.page, fg_color=COLORS['bg'])
        tab_frame.pack(fill='x', padx=20, pady=(15, 5))

        self.active_btn = ctk.CTkButton(
            tab_frame,
            text="Aktiv",
            command=self.show_active_todos,
            fg_color=COLORS['primary'],
            hover_color=COLORS['secondary'],
            width=100,
            height=32,
            corner_radius=6
        )
        self.active_btn.pack(side='left', padx=(0, 5))

        self.archive_btn = ctk.CTkButton(
            tab_frame,
            text="Archiv",
            command=self.show_archived_todos,
            fg_color="transparent",
            hover_color=COLORS['secondary'],
            width=100,
            height=32,
            corner_radius=6
        )
        self.archive_btn.pack(side='left')

        # Suchfeld
        search_frame = ctk.CTkFrame(self.page, fg_color=COLORS['bg'])
        search_frame.pack(fill='x', padx=20, pady=(5, 10))

        self.search_var = ctk.StringVar(value="")
        self.search_entry = ctk.CTkEntry(
            search_frame,
            textvariable=self.search_var,
            placeholder_text="Suche nach Titel, Priorität oder Datum...",
            height=32
        )
        self.search_entry.pack(fill='x')
        self.search_entry.insert(0, "Suche")
        self.search_entry.bind("<FocusIn>", self._clear_search_placeholder)
        self.search_entry.bind("<FocusOut>", self._restore_search_placeholder)
        self.search_entry.bind("<KeyRelease>", lambda e: self.load_todos())

        # ScrollableFrame für ToDos
        self.todos_frame = ctk.CTkScrollableFrame(
            self.page,
            fg_color=COLORS['bg'],
            height=400
        )
        self.todos_frame.pack(fill='both', expand=True, padx=20, pady=10)

    def _on_resize(self, event=None):
        width = self.winfo_width()
        available = max(720, width - 40)
        target = int(width * 0.6)
        target = min(1000, target, available)
        target = max(720, target)
        if self.page:
            self.page.place_configure(width=target)

    def add_todo(self):
        """Fügt neues ToDo hinzu"""
        title = self.task_entry.get().strip()
        if not title:
            return

        priority = self.priority_var.get()
        date = self.date_entry.get()
        repeat_map = {"Keine": None, "Täglich": "daily", "Wöchentlich": "weekly"}
        repeat = repeat_map.get(self.repeat_var.get(), None)

        self.storage.add_todo(title, priority, date, repeat=repeat)
        self.task_entry.delete(0, 'end')
        self.load_todos()

    def show_active_todos(self):
        """Zeigt aktive ToDos"""
        self.show_archive = False
        self.active_btn.configure(fg_color=COLORS['primary'])
        self.archive_btn.configure(fg_color="transparent")
        self.load_todos()

    def show_archived_todos(self):
        """Zeigt archivierte ToDos"""
        self.show_archive = True
        self.active_btn.configure(fg_color="transparent")
        self.archive_btn.configure(fg_color=COLORS['primary'])
        self.load_todos()

    def get_starred_count(self):
        """Gibt die Anzahl der markierten Todos zurück"""
        todos = self.storage.load_todos()
        return len([todo for todo in todos if todo.starred])

    def load_todos(self):
        """Lädt und zeigt alle ToDos an"""
        # Clear existing
        for widget in self.todos_frame.winfo_children():
            widget.destroy()

        # Suchbegriff normalisieren
        query = self.search_var.get().strip().lower() if hasattr(self, 'search_var') else ""
        if query == "suche":
            query = ""

        if self.show_archive:
            todos = self.storage.load_archived_todos()
            if query:
                todos = [
                    todo for todo in todos
                    if query in todo.title.lower()
                    or query in todo.priority.lower()
                    or query in todo.date
                ]
            # Sortiere nach Archivierungsdatum (neueste zuerst)
            todos.sort(key=lambda x: x.archived_at or '', reverse=True)
            for todo in todos:
                self.create_archived_todo_widget(todo)

            if not todos:
                empty_label = ctk.CTkLabel(
                    self.todos_frame,
                    text="Keine archivierten Aufgaben",
                    font=("Helvetica", 14),
                    text_color=COLORS['secondary']
                )
                empty_label.pack(pady=40)
        else:
            todos = self.storage.load_todos()
            todos = self._normalize_recurring_todos(todos)
            if query:
                todos = [
                    todo for todo in todos
                    if query in todo.title.lower()
                    or query in todo.priority.lower()
                    or query in todo.date
                ]
            priority_order = {'Hoch': 0, 'Mittel': 1, 'Niedrig': 2}

            # Trenne in starred und normale Todos
            starred_todos = [todo for todo in todos if todo.starred]
            normal_todos = [todo for todo in todos if not todo.starred]

            # Sortiere beide Listen direkt über _get_effective_priority
            starred_todos.sort(key=lambda x: (x.date, priority_order.get(self._get_effective_priority(x), 3)))
            normal_todos.sort(key=lambda x: (x.date, priority_order.get(self._get_effective_priority(x), 3)))

            # Priorisierte Todos in eigenem Bereich (wenn vorhanden)
            if starred_todos:
                # Prio-Header
                prio_header_frame = ctk.CTkFrame(self.todos_frame, fg_color="#2d2d2d", corner_radius=8)
                prio_header_frame.pack(fill='x', pady=(0, 8), padx=5)

                prio_inner = ctk.CTkFrame(prio_header_frame, fg_color="transparent")
                prio_inner.pack(fill='x', padx=12, pady=8)

                star_icon = ctk.CTkLabel(
                    prio_inner,
                    text="★",
                    font=("Helvetica", 16),
                    text_color=COLORS['warning']
                )
                star_icon.pack(side='left', padx=(0, 8))

                prio_label = ctk.CTkLabel(
                    prio_inner,
                    text="Priorisiert",
                    font=("Helvetica", 14, "bold"),
                    text_color=COLORS['fg']
                )
                prio_label.pack(side='left')

                prio_count = ctk.CTkLabel(
                    prio_inner,
                    text=f"{len(starred_todos)}/3",
                    font=("Helvetica", 12),
                    text_color=COLORS['secondary']
                )
                prio_count.pack(side='right')

                # Starred Todos
                for todo in starred_todos:
                    self.create_todo_widget(todo, is_starred_section=True)

                # Trennlinie wenn normale Todos vorhanden
                if normal_todos:
                    separator = ctk.CTkFrame(self.todos_frame, height=1, fg_color=COLORS['secondary'])
                    separator.pack(fill='x', pady=15, padx=20)

            # Normale Todos
            if normal_todos:
                if starred_todos:
                    # Header für normale Todos nur wenn Prio-Bereich existiert
                    normal_header = ctk.CTkLabel(
                        self.todos_frame,
                        text="Weitere Aufgaben",
                        font=("Helvetica", 12),
                        text_color=COLORS['secondary']
                    )
                    normal_header.pack(anchor='w', padx=10, pady=(0, 8))

                for todo in normal_todos:
                    self.create_todo_widget(todo)

            # Leere Nachricht wenn keine Todos
            if not starred_todos and not normal_todos:
                empty_label = ctk.CTkLabel(
                    self.todos_frame,
                    text="Keine Aufgaben vorhanden",
                    font=("Helvetica", 14),
                    text_color=COLORS['secondary']
                )
                empty_label.pack(pady=40)

    def _clear_search_placeholder(self, event=None):
        if self.search_entry.get().strip().lower() == "suche":
            self.search_entry.delete(0, 'end')

    def _restore_search_placeholder(self, event=None):
        if not self.search_entry.get().strip():
            self.search_entry.insert(0, "Suche")

    def create_todo_widget(self, todo, is_starred_section=False):
        """Erstellt Widget für einzelnes ToDo"""
        completed = todo.completed
        starred = todo.starred
        effective_priority = self._get_effective_priority(todo)
        priority_color = COLORS.get(effective_priority.lower(), COLORS['secondary'])

        # Leicht andere Hintergrundfarbe für priorisierte Todos
        bg_color = "#363636" if is_starred_section else "#2d2d2d"

        todo_frame = ctk.CTkFrame(
            self.todos_frame,
            fg_color=bg_color,
            corner_radius=8,
            height=60
        )
        todo_frame.pack(fill='x', pady=4, padx=5)
        todo_frame.pack_propagate(False)

        # Innerer Container für Padding
        inner_frame = ctk.CTkFrame(todo_frame, fg_color="transparent")
        inner_frame.pack(fill='both', expand=True, padx=12, pady=10)

        # Linke Seite: Checkbox + Stern + Priorität + Text
        left_frame = ctk.CTkFrame(inner_frame, fg_color="transparent")
        left_frame.pack(side='left', fill='both', expand=True)

        # Checkbox
        checkbox = ctk.CTkCheckBox(
            left_frame,
            text="",
            command=lambda tid=todo.id: self.toggle_todo(tid),
            width=24,
            height=24,
            checkbox_width=20,
            checkbox_height=20,
            corner_radius=4
        )
        if completed:
            checkbox.select()
        checkbox.pack(side='left', padx=(0, 8))

        # Stern-Button (Priorisierung)
        star_btn = ctk.CTkButton(
            left_frame,
            text="★" if starred else "☆",
            command=lambda tid=todo.id: self.toggle_star(tid),
            width=24,
            height=24,
            corner_radius=4,
            fg_color="transparent",
            hover_color="#3d3d3d",
            text_color=COLORS['warning'] if starred else COLORS['secondary'],
            font=("Helvetica", 16)
        )
        star_btn.pack(side='left', padx=(0, 8))

        # Priorität-Indikator (vertikale Linie)
        priority_bar = ctk.CTkFrame(
            left_frame,
            width=3,
            height=35,
            fg_color=priority_color if not completed else COLORS['secondary'],
            corner_radius=2
        )
        priority_bar.pack(side='left', padx=(0, 12))

        # Titel und Datum
        text_frame = ctk.CTkFrame(left_frame, fg_color="transparent")
        text_frame.pack(side='left', fill='both', expand=True)

        # Durchgestrichener Text wenn erledigt
        if completed:
            title_label = ctk.CTkLabel(
                text_frame,
                text=todo.title,
                font=("Helvetica", 14, "overstrike"),
                text_color=COLORS['secondary'],
                anchor='w'
            )
        else:
            title_label = ctk.CTkLabel(
                text_frame,
                text=todo.title,
                font=("Helvetica", 14, "bold"),
                text_color=COLORS['fg'],
                anchor='w'
            )
        title_label.pack(anchor='w')

        date_label = ctk.CTkLabel(
            text_frame,
            text=f"{todo.date} · {effective_priority}",
            font=("Helvetica", 11),
            text_color=COLORS['secondary'],
            anchor='w'
        )
        date_label.pack(anchor='w')

        # Buttons rechts
        btn_frame = ctk.CTkFrame(inner_frame, fg_color="transparent")
        btn_frame.pack(side='right')

        # Archiv-Button (nur wenn erledigt)
        if completed:
            archive_btn = ctk.CTkButton(
                btn_frame,
                text="📦",
                command=lambda tid=todo.id: self.archive_completed_todo(tid),
                width=30,
                height=30,
                corner_radius=6,
                fg_color="transparent",
                hover_color=COLORS['success'],
                font=("Helvetica", 14)
            )
            archive_btn.pack(side='left', padx=2)
            Tooltip(archive_btn, "Archivieren")

        # Löschen-Button
        delete_btn = ctk.CTkButton(
            btn_frame,
            text="✕",
            command=lambda tid=todo.id: self.delete_todo(tid),
            width=30,
            height=30,
            corner_radius=6,
            fg_color="transparent",
            hover_color=COLORS['danger'],
            text_color=COLORS['secondary']
        )
        delete_btn.pack(side='left', padx=2)

    def create_archived_todo_widget(self, todo):
        """Erstellt Widget für archiviertes ToDo"""
        priority_color = COLORS.get(todo.priority.lower(), COLORS['secondary'])

        todo_frame = ctk.CTkFrame(
            self.todos_frame,
            fg_color="#252525",
            corner_radius=8,
            height=60
        )
        todo_frame.pack(fill='x', pady=4, padx=5)
        todo_frame.pack_propagate(False)

        inner_frame = ctk.CTkFrame(todo_frame, fg_color="transparent")
        inner_frame.pack(fill='both', expand=True, padx=12, pady=10)

        left_frame = ctk.CTkFrame(inner_frame, fg_color="transparent")
        left_frame.pack(side='left', fill='both', expand=True)

        # Archiv-Icon
        archive_icon = ctk.CTkLabel(
            left_frame,
            text="📦",
            font=("Helvetica", 16),
            width=30
        )
        archive_icon.pack(side='left', padx=(0, 10))

        # Priorität-Indikator
        priority_bar = ctk.CTkFrame(
            left_frame,
            width=3,
            height=35,
            fg_color=priority_color,
            corner_radius=2
        )
        priority_bar.pack(side='left', padx=(0, 12))

        # Titel und Datum
        text_frame = ctk.CTkFrame(left_frame, fg_color="transparent")
        text_frame.pack(side='left', fill='both', expand=True)

        title_label = ctk.CTkLabel(
            text_frame,
            text=todo.title,
            font=("Helvetica", 14),
            text_color=COLORS['secondary'],
            anchor='w'
        )
        title_label.pack(anchor='w')

        archived_at = (todo.archived_at or '')[:10]
        date_label = ctk.CTkLabel(
            text_frame,
            text=f"Erledigt: {todo.date} · Archiviert: {archived_at}",
            font=("Helvetica", 11),
            text_color=COLORS['secondary'],
            anchor='w'
        )
        date_label.pack(anchor='w')

        # Buttons
        btn_frame = ctk.CTkFrame(inner_frame, fg_color="transparent")
        btn_frame.pack(side='right')

        # Wiederherstellen-Button
        restore_btn = ctk.CTkButton(
            btn_frame,
            text="↩",
            command=lambda: self.restore_todo(todo.id),
            width=30,
            height=30,
            corner_radius=6,
            fg_color="transparent",
            hover_color=COLORS['success'],
            text_color=COLORS['secondary']
        )
        restore_btn.pack(side='left', padx=2)

        # Löschen-Button
        delete_btn = ctk.CTkButton(
            btn_frame,
            text="✕",
            command=lambda: self.delete_archived_todo(todo.id),
            width=30,
            height=30,
            corner_radius=6,
            fg_color="transparent",
            hover_color=COLORS['danger'],
            text_color=COLORS['secondary']
        )
        delete_btn.pack(side='left', padx=2)

    def toggle_todo(self, todo_id):
        """Markiert ToDo als erledigt/unerledigt"""
        todos = self.storage.load_todos()
        for todo in todos:
            if todo.id == todo_id:
                todo.completed = not todo.completed
                # Wiederkehrende Aufgabe: beim Abschließen direkt den nächsten Termin anlegen
                if todo.completed and todo.repeat in ('daily', 'weekly'):
                    next_date = self._get_next_repeat_date(todo.date, todo.repeat)
                    self.storage.add_todo(
                        todo.title,
                        todo.priority,
                        next_date,
                        repeat=todo.repeat,
                        auto_priority=todo.auto_priority
                    )
                break
        self.storage.save_todos(todos)
        self.load_todos()

    def _get_effective_priority(self, todo):
        """Berechnet eine automatische Priorität anhand des Datums"""
        if not todo.auto_priority or todo.completed:
            return todo.priority
        try:
            due_date = datetime.strptime(todo.date, "%Y-%m-%d").date()
        except ValueError:
            return todo.priority
        today = datetime.now().date()
        days = (due_date - today).days
        if days <= 0:
            return 'Hoch'
        if days <= 3:
            return 'Mittel'
        return 'Niedrig'

    def _get_next_repeat_date(self, date_str, repeat):
        """Berechnet das nächste Datum für wiederkehrende Aufgaben"""
        try:
            current = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            current = datetime.now().date()
        if repeat == 'weekly':
            current = current + timedelta(days=7)
        else:
            current = current + timedelta(days=1)
        return current.strftime("%Y-%m-%d")

    def _normalize_recurring_todos(self, todos):
        """Zieht wiederkehrende Aufgaben auf das nächste gültige Datum"""
        changed = False
        today = datetime.now().date()
        for todo in todos:
            if todo.repeat in ('daily', 'weekly') and not todo.completed:
                try:
                    due = datetime.strptime(todo.date, "%Y-%m-%d").date()
                except ValueError:
                    continue
                step = timedelta(days=7) if todo.repeat == 'weekly' else timedelta(days=1)
                todo_changed = False
                # Mehrfach überfällige Termine schrittweise vorziehen (z.B. nach App-Pause)
                while due < today:
                    due += step
                    changed = True
                    todo_changed = True
                if todo_changed:
                    todo.date = due.strftime("%Y-%m-%d")
        if changed:
            self.storage.save_todos(todos)
        return todos

    def toggle_star(self, todo_id):
        """Markiert ToDo mit Stern (max 3)"""
        todos = self.storage.load_todos()
        starred_count = len([todo for todo in todos if todo.starred])

        for todo in todos:
            if todo.id == todo_id:
                if todo.starred:
                    todo.starred = False
                elif starred_count < 3:  # Stern nur setzen wenn Limit nicht erreicht
                    todo.starred = True
                break
        self.storage.save_todos(todos)
        self.load_todos()

    def archive_completed_todo(self, todo_id):
        """Archiviert ein erledigtes ToDo"""
        self.storage.archive_todo(todo_id)
        self.load_todos()

    def delete_todo(self, todo_id):
        """Löscht ToDo"""
        self.storage.delete_todo(todo_id)
        self.load_todos()

    def restore_todo(self, todo_id):
        """Stellt archiviertes ToDo wieder her"""
        self.storage.restore_todo(todo_id)
        self.load_todos()

    def delete_archived_todo(self, todo_id):
        """Löscht archiviertes ToDo permanent"""
        self.storage.delete_archived_todo(todo_id)
        self.load_todos()
