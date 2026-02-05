"""
ToDo-Tab für FocusForge
Aufgabenverwaltung mit Prioritäten und Datumsfiltern
"""
import customtkinter as ctk
from datetime import datetime
from src.storage import Storage
from src.constants import COLORS, PRIORITIES


class TodoTab(ctk.CTkFrame):
    """ToDo-Listen Tab mit Aufgabenverwaltung"""

    def __init__(self, parent):
        super().__init__(parent, fg_color=COLORS['bg'])
        self.storage = Storage()
        self.show_archive = False
        self.setup_ui()
        self.load_todos()

    def setup_ui(self):
        """Erstellt die UI-Komponenten"""
        # Header
        header = ctk.CTkLabel(
            self,
            text="ToDo-Liste",
            font=("Helvetica", 24, "bold"),
            text_color=COLORS['fg']
        )
        header.pack(pady=20)

        # Eingabebereich
        input_frame = ctk.CTkFrame(self, fg_color=COLORS['bg'])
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
        tab_frame = ctk.CTkFrame(self, fg_color=COLORS['bg'])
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
        search_frame = ctk.CTkFrame(self, fg_color=COLORS['bg'])
        search_frame.pack(fill='x', padx=20, pady=(5, 10))

        self.search_var = ctk.StringVar(value="")
        self.search_entry = ctk.CTkEntry(
            search_frame,
            textvariable=self.search_var,
            placeholder_text="Suche nach Titel, Priorität oder Datum...",
            height=32
        )
        self.search_entry.pack(fill='x')
        self.search_entry.bind("<KeyRelease>", lambda e: self.load_todos())

        # ScrollableFrame für ToDos
        self.todos_frame = ctk.CTkScrollableFrame(
            self,
            fg_color=COLORS['bg'],
            height=400
        )
        self.todos_frame.pack(fill='both', expand=True, padx=20, pady=10)

    def add_todo(self):
        """Fügt neues ToDo hinzu"""
        title = self.task_entry.get().strip()
        if not title:
            return

        priority = self.priority_var.get()
        date = self.date_entry.get()

        self.storage.add_todo(title, priority, date)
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
        return len([t for t in todos if t.get('starred', False)])

    def load_todos(self):
        """Lädt und zeigt alle ToDos an"""
        # Clear existing
        for widget in self.todos_frame.winfo_children():
            widget.destroy()

        query = self.search_var.get().strip().lower() if hasattr(self, 'search_var') else ""

        if self.show_archive:
            todos = self.storage.load_archived_todos()
            if query:
                todos = [
                    t for t in todos
                    if query in t.get('title', '').lower()
                    or query in t.get('priority', '').lower()
                    or query in t.get('date', '')
                ]
            # Sortiere nach Archivierungsdatum (neueste zuerst)
            todos.sort(key=lambda x: x.get('archived_at', ''), reverse=True)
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
            if query:
                todos = [
                    t for t in todos
                    if query in t.get('title', '').lower()
                    or query in t.get('priority', '').lower()
                    or query in t.get('date', '')
                ]
            priority_order = {'Hoch': 0, 'Mittel': 1, 'Niedrig': 2}

            # Trenne in starred und normale Todos
            starred_todos = [t for t in todos if t.get('starred', False)]
            normal_todos = [t for t in todos if not t.get('starred', False)]

            # Sortiere beide Listen
            starred_todos.sort(key=lambda x: (x['date'], priority_order.get(x['priority'], 3)))
            normal_todos.sort(key=lambda x: (x['date'], priority_order.get(x['priority'], 3)))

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

    def create_todo_widget(self, todo, is_starred_section=False):
        """Erstellt Widget für einzelnes ToDo"""
        # Container für ToDo
        completed = todo.get('completed', False)
        starred = todo.get('starred', False)
        priority_color = COLORS.get(todo['priority'].lower(), COLORS['secondary'])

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
            command=lambda tid=todo['id']: self.toggle_todo(tid),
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
            command=lambda tid=todo['id']: self.toggle_star(tid),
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
                text=todo['title'],
                font=("Helvetica", 14, "overstrike"),
                text_color=COLORS['secondary'],
                anchor='w'
            )
        else:
            title_label = ctk.CTkLabel(
                text_frame,
                text=todo['title'],
                font=("Helvetica", 14, "bold"),
                text_color=COLORS['fg'],
                anchor='w'
            )
        title_label.pack(anchor='w')

        date_label = ctk.CTkLabel(
            text_frame,
            text=f"{todo['date']} · {todo['priority']}",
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
                command=lambda tid=todo['id']: self.archive_completed_todo(tid),
                width=30,
                height=30,
                corner_radius=6,
                fg_color="transparent",
                hover_color=COLORS['success'],
                font=("Helvetica", 14)
            )
            archive_btn.pack(side='left', padx=2)

        # Löschen-Button
        delete_btn = ctk.CTkButton(
            btn_frame,
            text="✕",
            command=lambda tid=todo['id']: self.delete_todo(tid),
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
        priority_color = COLORS.get(todo['priority'].lower(), COLORS['secondary'])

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
            text=todo['title'],
            font=("Helvetica", 14),
            text_color=COLORS['secondary'],
            anchor='w'
        )
        title_label.pack(anchor='w')

        archived_at = todo.get('archived_at', '')[:10]
        date_label = ctk.CTkLabel(
            text_frame,
            text=f"Erledigt: {todo['date']} · Archiviert: {archived_at}",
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
            command=lambda: self.restore_todo(todo['id']),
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
            command=lambda: self.delete_archived_todo(todo['id']),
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
            if todo['id'] == todo_id:
                todo['completed'] = not todo.get('completed', False)
                break
        self.storage.save_todos(todos)
        self.load_todos()

    def toggle_star(self, todo_id):
        """Markiert ToDo mit Stern (max 3)"""
        todos = self.storage.load_todos()
        starred_count = len([t for t in todos if t.get('starred', False)])

        for todo in todos:
            if todo['id'] == todo_id:
                is_starred = todo.get('starred', False)
                if is_starred:
                    # Stern entfernen
                    todo['starred'] = False
                elif starred_count < 3:
                    # Stern hinzufügen (nur wenn weniger als 3)
                    todo['starred'] = True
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
