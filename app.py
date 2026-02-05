"""
FocusForge - Lern-Produktivitäts-App
Hauptanwendung mit CustomTkinter
"""
import customtkinter as ctk
from src.ui_ctk.todo_tab import TodoTab
from src.ui_ctk.pomodoro_tab import PomodoroTab
from src.ui_ctk.flashcard_tab import FlashcardTab
from src.constants import COLORS
from src.storage import Storage


class FocusForge(ctk.CTk):
    """Hauptanwendung"""

    def __init__(self):
        super().__init__()

        self.storage = Storage()
        self.settings = self.storage.load_settings()

        # Fenster-Konfiguration
        self.title("FocusForge")
        self.geometry(self.settings.get('window_geometry', "1000x700"))

        # Dark Mode
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        # Layout
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Floating Timer Widget (unten rechts)
        self.floating_timer = None
        self.floating_timer_visible = False

        # Sidebar
        self.sidebar = ctk.CTkFrame(self, width=200, corner_radius=0, fg_color=COLORS['bg'])
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(4, weight=1)

        # Logo/Title
        logo = ctk.CTkLabel(
            self.sidebar,
            text="FocusForge",
            font=("Helvetica", 24, "bold"),
            text_color=COLORS['primary']
        )
        logo.grid(row=0, column=0, padx=20, pady=(30, 40))

        # Navigation Buttons
        self.todo_btn = ctk.CTkButton(
            self.sidebar,
            text="📋 ToDo",
            command=self.show_todo,
            font=("Helvetica", 16),
            height=50,
            fg_color=COLORS['primary'],
            hover_color=COLORS['secondary']
        )
        self.todo_btn.grid(row=1, column=0, padx=20, pady=10, sticky="ew")

        self.pomodoro_btn = ctk.CTkButton(
            self.sidebar,
            text="⏱️ Pomodoro",
            command=self.show_pomodoro,
            font=("Helvetica", 16),
            height=50,
            fg_color="transparent",
            hover_color=COLORS['secondary']
        )
        self.pomodoro_btn.grid(row=2, column=0, padx=20, pady=10, sticky="ew")

        self.flashcard_btn = ctk.CTkButton(
            self.sidebar,
            text="🎴 Flashcards",
            command=self.show_flashcards,
            font=("Helvetica", 16),
            height=50,
            fg_color="transparent",
            hover_color=COLORS['secondary']
        )
        self.flashcard_btn.grid(row=3, column=0, padx=20, pady=10, sticky="ew")

        # Info
        info = ctk.CTkLabel(
            self.sidebar,
            text="v1.0.0",
            font=("Helvetica", 10),
            text_color=COLORS['secondary']
        )
        info.grid(row=5, column=0, padx=20, pady=20)

        # Content Frame
        self.content_frame = ctk.CTkFrame(self, corner_radius=0, fg_color=COLORS['bg'])
        self.content_frame.grid(row=0, column=1, sticky="nsew", padx=0, pady=0)

        # Tabs
        self.todo_tab = None
        self.pomodoro_tab = None
        self.flashcard_tab = None
        self.current_tab = None

        self.protocol("WM_DELETE_WINDOW", self.on_close)

        # Letztes Tab laden
        last_tab = self.settings.get('last_tab', 'todo')
        if last_tab == 'pomodoro':
            self.show_pomodoro()
        elif last_tab == 'flashcards':
            self.show_flashcards()
        else:
            self.show_todo()

    def hide_all_tabs(self):
        """Versteckt alle Tabs"""
        if self.current_tab:
            self.current_tab.grid_forget()

    def update_button_colors(self, active_btn):
        """Aktualisiert Button-Farben"""
        buttons = [self.todo_btn, self.pomodoro_btn, self.flashcard_btn]
        for btn in buttons:
            if btn == active_btn:
                btn.configure(fg_color=COLORS['primary'])
            else:
                btn.configure(fg_color="transparent")

    def show_todo(self):
        """Zeigt ToDo-Tab"""
        self.hide_all_tabs()
        if not self.todo_tab:
            self.todo_tab = TodoTab(self.content_frame)
            self.todo_tab.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)
        else:
            self.todo_tab.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)
            self.todo_tab.load_todos()  # Refresh

        self.content_frame.grid_rowconfigure(0, weight=1)
        self.content_frame.grid_columnconfigure(0, weight=1)
        self.current_tab = self.todo_tab
        self.update_button_colors(self.todo_btn)
        self.set_last_tab('todo')

    def show_pomodoro(self):
        """Zeigt Pomodoro-Tab"""
        self.hide_all_tabs()
        if not self.pomodoro_tab:
            self.pomodoro_tab = PomodoroTab(self.content_frame, on_timer_update=self.handle_timer_update)
            self.pomodoro_tab.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)
        else:
            self.pomodoro_tab.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)

        self.content_frame.grid_rowconfigure(0, weight=1)
        self.content_frame.grid_columnconfigure(0, weight=1)
        self.current_tab = self.pomodoro_tab
        self.update_button_colors(self.pomodoro_btn)
        self.set_last_tab('pomodoro')

    def handle_timer_update(self, event, time_str, status, color, cycle_position, is_long_break=False):
        """Verarbeitet Timer-Updates vom PomodoroTab"""
        if event == 'start':
            self.show_floating_timer()
            self.update_floating_timer(time_str, status, color, cycle_position, is_long_break)
        elif event == 'stop':
            self.hide_floating_timer()
        elif event == 'tick':
            self.update_floating_timer(time_str, status, color, cycle_position, is_long_break)

    def show_flashcards(self):
        """Zeigt Flashcard-Tab"""
        self.hide_all_tabs()
        if not self.flashcard_tab:
            self.flashcard_tab = FlashcardTab(self.content_frame)
            self.flashcard_tab.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)
        else:
            self.flashcard_tab.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)
            self.flashcard_tab.show_overview()  # Refresh

        self.content_frame.grid_rowconfigure(0, weight=1)
        self.content_frame.grid_columnconfigure(0, weight=1)
        self.current_tab = self.flashcard_tab
        self.update_button_colors(self.flashcard_btn)
        self.set_last_tab('flashcards')

    def set_last_tab(self, tab_key: str):
        """Speichert zuletzt geöffnetes Tab"""
        if self.settings.get('last_tab') != tab_key:
            self.settings['last_tab'] = tab_key
            self.storage.save_settings(self.settings)

    def create_floating_timer(self):
        """Erstellt das schwebende Timer-Widget"""
        if self.floating_timer:
            return

        self.floating_timer = ctk.CTkFrame(
            self,
            width=340,
            height=45,
            corner_radius=22,
            fg_color="#2d2d2d",
            border_width=1,
            border_color=COLORS['primary']
        )

        # Innerer Container für horizontales Layout
        self.floating_inner_frame = ctk.CTkFrame(self.floating_timer, fg_color="transparent")
        self.floating_inner_frame.pack(fill='both', expand=True, padx=12, pady=8)

        # Timer-Icon
        self.floating_icon_label = ctk.CTkLabel(
            self.floating_inner_frame,
            text="⏱",
            font=("Helvetica", 16),
            text_color=COLORS['primary']
        )
        self.floating_icon_label.pack(side='left', padx=(0, 6))

        # Timer-Zeit Anzeige
        self.floating_time_label = ctk.CTkLabel(
            self.floating_inner_frame,
            text="25:00",
            font=("Helvetica", 16, "bold"),
            text_color=COLORS['fg']
        )
        self.floating_time_label.pack(side='left', padx=(0, 8))

        # Trennlinie
        separator = ctk.CTkFrame(self.floating_inner_frame, width=1, height=18, fg_color=COLORS['secondary'])
        separator.pack(side='left', padx=(0, 8))

        # Zähler-Label (0/4)
        self.floating_cycle_label = ctk.CTkLabel(
            self.floating_inner_frame,
            text="0/4",
            font=("Helvetica", 11, "bold"),
            text_color=COLORS['secondary']
        )
        self.floating_cycle_label.pack(side='left', padx=(0, 4))

        # Fortschritts-Kreise (4 kleine Punkte)
        self.floating_progress_frame = ctk.CTkFrame(self.floating_inner_frame, fg_color="transparent")
        self.floating_progress_frame.pack(side='left', padx=(0, 8))

        self.floating_circles = []
        for i in range(4):
            circle = ctk.CTkLabel(
                self.floating_progress_frame,
                text="●",
                font=("Helvetica", 10),
                text_color=COLORS['secondary']
            )
            circle.pack(side='left', padx=1)
            self.floating_circles.append(circle)

        # Trennlinie
        separator2 = ctk.CTkFrame(self.floating_inner_frame, width=1, height=18, fg_color=COLORS['secondary'])
        separator2.pack(side='left', padx=(0, 8))

        # Status-Anzeige
        self.floating_status_label = ctk.CTkLabel(
            self.floating_inner_frame,
            text="Fokus",
            font=("Helvetica", 11),
            text_color=COLORS['primary']
        )
        self.floating_status_label.pack(side='left', padx=(0, 8))

        # Skip-Button
        self.floating_skip_btn = ctk.CTkButton(
            self.floating_inner_frame,
            text="⏭",
            command=self.skip_from_floating,
            width=28,
            height=28,
            corner_radius=14,
            fg_color=COLORS['secondary'],
            hover_color="#4a5568",
            text_color=COLORS['fg'],
            font=("Helvetica", 12)
        )
        self.floating_skip_btn.pack(side='left')

        # Klick führt zum Pomodoro-Tab (außer Skip-Button)
        clickable_widgets = [self.floating_timer, self.floating_inner_frame, self.floating_icon_label,
                            self.floating_time_label, self.floating_status_label,
                            separator, separator2, self.floating_progress_frame,
                            self.floating_cycle_label]
        clickable_widgets.extend(self.floating_circles)

        for widget in clickable_widgets:
            widget.bind("<Button-1>", lambda e: self.show_pomodoro())
            widget.configure(cursor="hand2")

    def skip_from_floating(self):
        """Überspringt die aktuelle Phase vom Floating Timer aus"""
        if self.pomodoro_tab:
            self.pomodoro_tab.skip_phase()

    def show_floating_timer(self):
        """Zeigt das schwebende Timer-Widget"""
        if not self.floating_timer:
            self.create_floating_timer()

        if not self.floating_timer_visible:
            self.floating_timer.place(relx=1.0, rely=1.0, x=-20, y=-20, anchor="se")
            self.floating_timer_visible = True

    def hide_floating_timer(self):
        """Versteckt das schwebende Timer-Widget"""
        if self.floating_timer and self.floating_timer_visible:
            self.floating_timer.place_forget()
            self.floating_timer_visible = False

    def update_floating_timer(self, time_str, status, status_color, cycle_position=0, is_long_break=False):
        """Aktualisiert das schwebende Timer-Widget"""
        if self.floating_timer:
            self.floating_time_label.configure(text=time_str)
            # Status-Text - zeigt "Lange Pause" wenn is_long_break True ist
            if status == "Lange Pause" or is_long_break:
                short_status = "Lange Pause"
            else:
                short_status = {"Fokusphase": "Fokus", "Kurze Pause": "Pause"}.get(status, status)
            self.floating_status_label.configure(text=short_status, text_color=status_color)
            self.floating_icon_label.configure(text_color=status_color)
            self.floating_timer.configure(border_color=status_color)

            # Update Zähler
            if hasattr(self, 'floating_cycle_label') and cycle_position is not None:
                self.floating_cycle_label.configure(text=f"{cycle_position}/4")

            # Update Fortschritts-Kreise
            if hasattr(self, 'floating_circles') and cycle_position is not None:
                for i, circle in enumerate(self.floating_circles):
                    if i < cycle_position:
                        circle.configure(text_color=COLORS['success'])
                    elif i == cycle_position and status == "Fokusphase":
                        circle.configure(text_color=status_color)
                    else:
                        circle.configure(text_color=COLORS['secondary'])

    def on_close(self):
        """Speichert Fensterzustand und schließt die App"""
        self.settings['window_geometry'] = self.geometry()
        self.storage.save_settings(self.settings)
        self.destroy()


if __name__ == "__main__":
    app = FocusForge()
    app.mainloop()
