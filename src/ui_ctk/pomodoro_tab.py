"""
Pomodoro-Timer Tab für FocusForge
Timer mit Fokus- und Pausenphasen
"""
import customtkinter as ctk
from datetime import datetime, timedelta
from src.constants import COLORS, POMODORO_SETTINGS
from src.storage import Storage
from src.ui_ctk.ui_helpers import Tooltip, create_centered_header


class PomodoroTab(ctk.CTkFrame):
    """Pomodoro-Timer mit klassischem 25/5/15-Minuten-Zyklus.

    Verwaltet den Timer-Zustand (Fokus-/Pausenphasen), speichert abgeschlossene
    Pomodoros und benachrichtigt die übergeordnete App via Callback, damit der
    floating Timer in der Sidebar aktuell gehalten wird.
    """

    def __init__(self, parent, on_timer_update=None):
        """
        Args:
            parent:          Übergeordnetes CTk-Widget
            on_timer_update: Optionaler Callback mit Signatur
                             (event, time_str, status, color, cycle_pos, is_long_break).
                             Wird bei Start ('start'), jedem Tick ('tick') und Stop ('stop') aufgerufen.
        """
        super().__init__(parent, fg_color=COLORS['bg'])
        self.storage = Storage()
        self.settings = self.storage.load_settings()
        pomodoro_minutes = self.settings.get('pomodoro_minutes', {})
        self.focus_minutes = pomodoro_minutes.get('focus', POMODORO_SETTINGS['focus_time'] // 60)
        self.short_minutes = pomodoro_minutes.get('short_break', POMODORO_SETTINGS['short_break'] // 60)
        self.long_minutes = pomodoro_minutes.get('long_break', POMODORO_SETTINGS['long_break'] // 60)
        self.page = None
        self.timer_running = False
        self.is_break = False
        self.time_remaining = int(self.focus_minutes) * 60
        self.pomodoro_count = 0
        self.cycle_position = 0  # 0-3 für die 4 Pomodoros im Zyklus
        self.timer_job = None
        self.auto_start = bool(self.settings.get('auto_start', False))
        self.on_timer_update = on_timer_update
        self.is_long_break = False
        self.stats_popup = None
        self.setup_ui()

    def setup_ui(self):
        """Erstellt die UI-Komponenten"""
        # Page-Container begrenzt die maximale Breite im Content-Bereich
        self.page = ctk.CTkFrame(self, fg_color=COLORS['bg'])
        self.page.place(relx=0.5, rely=0.0, anchor="n", relheight=1.0)
        self.bind("<Configure>", self._on_resize)

        # Haupt-Container
        self.main_frame = ctk.CTkFrame(self.page, fg_color=COLORS['bg'])
        self.main_frame.pack(fill='both', expand=True)

        self.setup_main_ui()

    def setup_main_ui(self):
        """Erstellt die Haupt-Timer-UI"""
        # Header mit Stats-Button
        header_frame, _ = create_centered_header(self.main_frame, "Pomodoro-Timer")

        # Stats-Label und Button
        stats_container = ctk.CTkFrame(header_frame, fg_color="transparent")
        stats_container.grid(row=0, column=2, sticky="e")

        stats_label = ctk.CTkLabel(
            stats_container,
            text="Statistiken",
            font=("Helvetica", 12),
            text_color=COLORS['secondary']
        )
        stats_label.pack(side='left', padx=(0, 5))

        self.stats_btn = ctk.CTkButton(
            stats_container,
            text="📊",
            command=self.show_stats_popup,
            width=40,
            height=40,
            corner_radius=8,
            fg_color="transparent",
            hover_color=COLORS['secondary'],
            font=("Helvetica", 18)
        )
        self.stats_btn.pack(side='left')

        separator = ctk.CTkFrame(self.main_frame, height=1, fg_color=COLORS['border'])
        separator.pack(fill='x', padx=20, pady=(0, 10))

        # Status-Label
        self.status_label = ctk.CTkLabel(
            self.main_frame,
            text="Fokusphase",
            font=("Helvetica", 18),
            text_color=COLORS['primary']
        )
        self.status_label.pack(pady=10)

        # Timer-Display
        self.timer_label = ctk.CTkLabel(
            self.main_frame,
            text=self.format_time(self.time_remaining),
            font=("Helvetica", 60, "bold"),
            text_color=COLORS['fg']
        )
        self.timer_label.pack(pady=20)

        # Fortschrittsanzeige mit Zähler
        progress_container = ctk.CTkFrame(self.main_frame, fg_color=COLORS['bg'])
        progress_container.pack(pady=15)

        # Zähler-Label (1/4, 2/4, etc.)
        self.cycle_label = ctk.CTkLabel(
            progress_container,
            text="1/4",
            font=("Helvetica", 16, "bold"),
            text_color=COLORS['secondary']
        )
        self.cycle_label.pack(side='left', padx=(0, 12))

        # Fortschritts-Kreise (4 Kreise)
        self.progress_frame = ctk.CTkFrame(progress_container, fg_color=COLORS['bg'])
        self.progress_frame.pack(side='left')

        self.progress_circles = []
        for i in range(4):
            circle = ctk.CTkLabel(
                self.progress_frame,
                text="●",
                font=("Helvetica", 28),
                text_color=COLORS['secondary']
            )
            circle.pack(side='left', padx=6)
            self.progress_circles.append(circle)

        # Pomodoro-Zähler (Gesamtzahl)
        self.pomodoro_label = ctk.CTkLabel(
            self.main_frame,
            text=f"Heute: {self.get_today_count()} Pomodoros",
            font=("Helvetica", 14),
            text_color=COLORS['muted']
        )
        self.pomodoro_label.pack(pady=5)

        # Buttons
        button_frame = ctk.CTkFrame(self.main_frame, fg_color=COLORS['bg'])
        button_frame.pack(pady=20)

        # Kombinierter Start/Pause Button
        self.start_pause_btn = ctk.CTkButton(
            button_frame,
            text="Start",
            command=self.toggle_timer,
            fg_color=COLORS['success'],
            text_color=COLORS['fg'],
            width=120,
            height=40,
            font=("Helvetica", 16, "bold")
        )
        self.start_pause_btn.pack(side='left', padx=10)

        # Skip Button
        self.skip_btn = ctk.CTkButton(
            button_frame,
            text="⏭",
            command=self.skip_phase,
            fg_color=COLORS['secondary'],
            hover_color="#4a5568",
            text_color=COLORS['fg'],
            width=50,
            height=40,
            font=("Helvetica", 18)
        )
        self.skip_btn.pack(side='left', padx=10)
        Tooltip(self.skip_btn, "Überspringen")

        # Reset Button (Icon)
        self.reset_btn = ctk.CTkButton(
            button_frame,
            text="↺",
            command=self.reset_timer,
            fg_color=COLORS['danger'],
            hover_color="#dc2626",
            text_color=COLORS['fg'],
            width=50,
            height=40,
            font=("Helvetica", 22)
        )
        self.reset_btn.pack(side='left', padx=10)
        Tooltip(self.reset_btn, "Zurücksetzen")

        # Auto-Start Toggle
        auto_frame = ctk.CTkFrame(self.main_frame, fg_color=COLORS['bg'])
        auto_frame.pack(pady=15)

        self.auto_switch = ctk.CTkSwitch(
            auto_frame,
            text="Auto-Start",
            command=self.toggle_auto_start,
            font=("Helvetica", 14),
            progress_color=COLORS['primary']
        )
        self.auto_switch.pack()
        if self.auto_start:
            self.auto_switch.select()

        # Einstellungen
        settings_frame = ctk.CTkFrame(self.main_frame, fg_color=COLORS['surface_alt'], corner_radius=10)
        settings_frame.pack(pady=20, padx=40, fill='x')

        ctk.CTkLabel(
            settings_frame,
            text="Einstellungen (Minuten)",
            font=("Helvetica", 14, "bold"),
            text_color=COLORS['fg']
        ).pack(pady=(15, 10))

        settings_inner = ctk.CTkFrame(settings_frame, fg_color="transparent")
        settings_inner.pack(pady=(0, 15), padx=20)

        # Focus Time
        focus_frame = ctk.CTkFrame(settings_inner, fg_color="transparent")
        focus_frame.pack(side='left', padx=15)
        ctk.CTkLabel(focus_frame, text="Fokus", font=("Helvetica", 12), text_color=COLORS['muted']).pack()
        self.focus_entry = ctk.CTkEntry(focus_frame, width=50, height=30, justify='center')
        self.focus_entry.insert(0, str(self.focus_minutes))
        self.focus_entry.pack(pady=5)
        self.focus_entry.bind("<Return>", self.save_pomodoro_settings)
        self.focus_entry.bind("<FocusOut>", self.save_pomodoro_settings)

        # Short Break
        short_frame = ctk.CTkFrame(settings_inner, fg_color="transparent")
        short_frame.pack(side='left', padx=15)
        ctk.CTkLabel(short_frame, text="Kurze Pause", font=("Helvetica", 12), text_color=COLORS['muted']).pack()
        self.short_entry = ctk.CTkEntry(short_frame, width=50, height=30, justify='center')
        self.short_entry.insert(0, str(self.short_minutes))
        self.short_entry.pack(pady=5)
        self.short_entry.bind("<Return>", self.save_pomodoro_settings)
        self.short_entry.bind("<FocusOut>", self.save_pomodoro_settings)

        # Long Break
        long_frame = ctk.CTkFrame(settings_inner, fg_color="transparent")
        long_frame.pack(side='left', padx=15)
        ctk.CTkLabel(long_frame, text="Lange Pause", font=("Helvetica", 12), text_color=COLORS['muted']).pack()
        self.long_entry = ctk.CTkEntry(long_frame, width=50, height=30, justify='center')
        self.long_entry.insert(0, str(self.long_minutes))
        self.long_entry.pack(pady=5)
        self.long_entry.bind("<Return>", self.save_pomodoro_settings)
        self.long_entry.bind("<FocusOut>", self.save_pomodoro_settings)

    def _on_resize(self, event=None):
        """Passt die Seitenbreite bei Fenstergrößenänderung an (zentriert, 720–1000 px)."""
        width = self.winfo_width()
        available = max(720, width - 40)
        target = int(width * 0.6)
        target = min(1000, target, available)
        target = max(720, target)
        if self.page:
            self.page.place_configure(width=target)

    def show_stats_popup(self):
        """Öffnet das Statistik-Popup"""
        # Falls bereits offen, fokussieren
        if self.stats_popup is not None and self.stats_popup.winfo_exists():
            self.stats_popup.focus()
            return

        # Popup erstellen
        self.stats_popup = ctk.CTkToplevel(self)
        self.stats_popup.title("Pomodoro Statistiken")
        self.stats_popup.geometry("500x600")
        self.stats_popup.configure(fg_color=COLORS['bg'])

        # Modal machen
        self.stats_popup.transient(self.winfo_toplevel())
        self.stats_popup.grab_set()

        # Header
        header_frame = ctk.CTkFrame(self.stats_popup, fg_color=COLORS['bg'])
        header_frame.pack(fill='x', padx=20, pady=20)

        header = ctk.CTkLabel(
            header_frame,
            text="📊 Statistiken",
            font=("Helvetica", 24, "bold"),
            text_color=COLORS['fg']
        )
        header.pack(side='left')

        close_btn = ctk.CTkButton(
            header_frame,
            text="✕",
            command=self.stats_popup.destroy,
            width=35,
            height=35,
            corner_radius=8,
            fg_color="transparent",
            hover_color=COLORS['danger'],
            font=("Helvetica", 16)
        )
        close_btn.pack(side='right')

        # Tab-Buttons für Woche/Monat
        tab_frame = ctk.CTkFrame(self.stats_popup, fg_color=COLORS['bg'])
        tab_frame.pack(pady=10)

        self.week_btn = ctk.CTkButton(
            tab_frame,
            text="Woche",
            command=lambda: self.show_stats_period('week'),
            fg_color=COLORS['primary'],
            width=100,
            height=32
        )
        self.week_btn.pack(side='left', padx=5)

        self.month_btn = ctk.CTkButton(
            tab_frame,
            text="Monat",
            command=lambda: self.show_stats_period('month'),
            fg_color="transparent",
            width=100,
            height=32
        )
        self.month_btn.pack(side='left', padx=5)

        # Stats Content
        self.stats_content = ctk.CTkScrollableFrame(self.stats_popup, fg_color=COLORS['bg'])
        self.stats_content.pack(fill='both', expand=True, padx=20, pady=10)

        # Initial Wochenansicht laden
        self.show_stats_period('week')

    def show_stats_period(self, period):
        """Zeigt Statistiken für Woche oder Monat"""
        # Prüfen ob Popup und Widgets existieren
        if self.stats_popup is None or not self.stats_popup.winfo_exists():
            return

        # Update Button-Farben
        if period == 'week':
            self.week_btn.configure(fg_color=COLORS['primary'])
            self.month_btn.configure(fg_color="transparent")
            days = 7
        else:
            self.week_btn.configure(fg_color="transparent")
            self.month_btn.configure(fg_color=COLORS['primary'])
            days = 30

        # Clear content
        for widget in self.stats_content.winfo_children():
            widget.destroy()

        # Get stats
        stats = self.storage.get_pomodoros_for_period(days)
        total = sum(stats.values())
        max_count = max(stats.values()) if stats.values() else 1

        # Zusammenfassung
        summary_frame = ctk.CTkFrame(self.stats_content, fg_color="#2d2d2d", corner_radius=10)
        summary_frame.pack(fill='x', pady=10)

        ctk.CTkLabel(
            summary_frame,
            text=f"Gesamt: {total} Pomodoros",
            font=("Helvetica", 18, "bold"),
            text_color=COLORS['fg']
        ).pack(pady=15)

        avg = total / days if days > 0 else 0
        ctk.CTkLabel(
            summary_frame,
            text=f"Durchschnitt: {avg:.1f} pro Tag",
            font=("Helvetica", 14),
            text_color=COLORS['secondary']
        ).pack(pady=(0, 15))

        total_minutes = total * self.focus_minutes
        ctk.CTkLabel(
            summary_frame,
            text=f"Fokuszeit: {total_minutes} Minuten",
            font=("Helvetica", 14),
            text_color=COLORS['secondary']
        ).pack(pady=(0, 5))

        streak = self.storage.get_pomodoro_streak()
        ctk.CTkLabel(
            summary_frame,
            text=f"Streak: {streak} Tage",
            font=("Helvetica", 14),
            text_color=COLORS['secondary']
        ).pack(pady=(0, 15))

        # Tagesübersicht
        for i in range(days):
            date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
            count = stats.get(date, 0)
            weekday = (datetime.now() - timedelta(days=i)).strftime('%a')

            day_frame = ctk.CTkFrame(self.stats_content, fg_color="transparent")
            day_frame.pack(fill='x', pady=3)

            # Datum
            date_label = ctk.CTkLabel(
                day_frame,
                text=f"{weekday} {date[5:]}",
                font=("Helvetica", 12),
                text_color=COLORS['secondary'],
                width=80,
                anchor='w'
            )
            date_label.pack(side='left')

            # Fortschrittsbalken
            bar_frame = ctk.CTkFrame(day_frame, fg_color="#2d2d2d", height=20, corner_radius=4)
            bar_frame.pack(side='left', fill='x', expand=True, padx=10)
            bar_frame.pack_propagate(False)

            if count > 0 and max_count > 0:
                # Balkenbreite relativ zum Tagesmaximum – damit auch niedrige Werte sichtbar bleiben
                width_ratio = count / max_count
                bar = ctk.CTkFrame(
                    bar_frame,
                    fg_color=COLORS['success'],
                    corner_radius=4
                )
                bar.place(relwidth=width_ratio, relheight=1.0)

            # Anzahl
            count_label = ctk.CTkLabel(
                day_frame,
                text=str(count),
                font=("Helvetica", 12, "bold"),
                text_color=COLORS['fg'],
                width=30
            )
            count_label.pack(side='right')

    def get_today_count(self):
        """Gibt die Anzahl der Pomodoros für heute zurück"""
        today = datetime.now().strftime('%Y-%m-%d')
        return self.storage.get_pomodoros_by_date(today)

    def toggle_auto_start(self):
        """Schaltet Auto-Start um"""
        self.auto_start = self.auto_switch.get() == 1
        self.settings['auto_start'] = self.auto_start
        self.storage.save_settings(self.settings)

    def _parse_minutes(self, entry, fallback):
        """Liest einen Minutenwert aus einem Entry-Feld aus.

        Gibt mindestens 1 zurück; fällt bei ungültiger Eingabe auf fallback zurück.
        """
        try:
            value = int(entry.get())
            return max(1, value)
        except (TypeError, ValueError):
            return fallback

    def _get_current_duration_seconds(self):
        """Gibt die Dauer der aktuellen Phase in Sekunden zurück.

        Unterscheidet zwischen Fokusphase, kurzer Pause und langer Pause.
        """
        if self.is_break:
            return (self.long_minutes if self.is_long_break else self.short_minutes) * 60
        return self.focus_minutes * 60

    def save_pomodoro_settings(self, event=None):
        """Speichert Pomodoro-Einstellungen"""
        self.focus_minutes = self._parse_minutes(self.focus_entry, self.focus_minutes)
        self.short_minutes = self._parse_minutes(self.short_entry, self.short_minutes)
        self.long_minutes = self._parse_minutes(self.long_entry, self.long_minutes)

        self.settings['pomodoro_minutes'] = {
            'focus': self.focus_minutes,
            'short_break': self.short_minutes,
            'long_break': self.long_minutes
        }
        self.storage.save_settings(self.settings)

        if not self.timer_running:
            self.time_remaining = self._get_current_duration_seconds()
            self.timer_label.configure(text=self.format_time(self.time_remaining))

    def update_progress_circles(self):
        """Aktualisiert die Fortschritts-Kreise und den Zähler"""
        # Update Zähler
        self.cycle_label.configure(text=f"{self.get_display_cycle_position()}/4")

        for i, circle in enumerate(self.progress_circles):
            if i < self.cycle_position:
                circle.configure(text_color=COLORS['success'])
            elif i == self.cycle_position and self.timer_running and not self.is_break:
                circle.configure(text_color=COLORS['primary'])
            else:
                circle.configure(text_color=COLORS['secondary'])

    def format_time(self, seconds):
        """Formatiert Sekunden zu MM:SS"""
        minutes = seconds // 60
        secs = seconds % 60
        return f"{minutes:02d}:{secs:02d}"

    def get_display_cycle_position(self):
        """Gibt die Anzeige-Position (1-4) zurück"""
        # In der Fokusphase +1 vorausschauen (zeigt laufenden Zyklus), in der Pause einfrieren
        base = self.cycle_position + (0 if self.is_break else 1)
        return max(1, min(4, base))

    def toggle_timer(self):
        """Startet oder pausiert den Timer"""
        if self.timer_running:
            # Pausieren
            self.timer_running = False
            if self.timer_job:
                self.after_cancel(self.timer_job)
            self.start_pause_btn.configure(text="Start", fg_color=COLORS['success'])
        else:
            # Starten
            self.timer_running = True
            self.start_pause_btn.configure(text="Pause", fg_color=COLORS['warning'])
            self.update_progress_circles()
            self._notify_timer_started()
            self.tick()

    def skip_phase(self):
        """Überspringt die aktuelle Phase"""
        if self.timer_job:
            self.after_cancel(self.timer_job)
        self.timer_running = False
        self.timer_complete()

    def _notify_timer_started(self):
        """Benachrichtigt über Timer-Start"""
        if self.on_timer_update:
            if self.is_break:
                status = "Lange Pause" if self.is_long_break else "Kurze Pause"
                color = COLORS['success'] if self.is_long_break else COLORS['warning']
            else:
                status = "Fokusphase"
                color = COLORS['primary']
            self.on_timer_update('start', self.format_time(self.time_remaining), status, color, self.cycle_position, self.is_long_break)

    def _notify_timer_stopped(self):
        """Benachrichtigt über Timer-Stop"""
        if self.on_timer_update:
            self.on_timer_update('stop', None, None, None, None, None)

    def reset_timer(self):
        """Setzt den Timer zurück"""
        if self.timer_job:
            self.after_cancel(self.timer_job)
        self.timer_running = False
        self.is_break = False
        self.is_long_break = False
        self.cycle_position = 0
        self.save_pomodoro_settings()
        self.time_remaining = self.focus_minutes * 60
        self.timer_label.configure(text=self.format_time(self.time_remaining))
        self.status_label.configure(text="Fokusphase", text_color=COLORS['primary'])
        self.start_pause_btn.configure(text="Start", fg_color=COLORS['success'])
        self.update_progress_circles()
        self._notify_timer_stopped()

    def tick(self):
        """Timer-Tick (jede Sekunde)"""
        if self.timer_running:
            if self.time_remaining > 0:
                self.time_remaining -= 1
                time_str = self.format_time(self.time_remaining)
                self.timer_label.configure(text=time_str)
                # Update floating timer
                if self.on_timer_update:
                    status = self.status_label.cget("text")
                    color = self.status_label.cget("text_color")
                    self.on_timer_update('tick', time_str, status, color, self.cycle_position, self.is_long_break)
                self.timer_job = self.after(1000, self.tick)
            else:
                self.timer_complete()

    def timer_complete(self):
        """Wird aufgerufen wenn der Timer abläuft"""
        self.timer_running = False
        self.start_pause_btn.configure(text="Start", fg_color=COLORS['success'])

        if not self.is_break:
            # Fokusphase beendet - Pomodoro speichern
            self.pomodoro_count += 1
            self.storage.add_pomodoro_stat()
            self.pomodoro_label.configure(text=f"Heute: {self.get_today_count()} Pomodoros")

            # Aktualisiere Zyklus-Position
            self.progress_circles[self.cycle_position].configure(text_color=COLORS['success'])
            self.cycle_position += 1

            # Nach 4 Fokusphasen lange Pause, sonst kurze Pause
            if self.cycle_position >= 4:
                self.save_pomodoro_settings()
                self.time_remaining = self.long_minutes * 60
                self.status_label.configure(text="Lange Pause", text_color=COLORS['success'])
                self.is_long_break = True
                self.cycle_position = 0  # Zyklus-Reset für die nächste Runde
            else:
                self.save_pomodoro_settings()
                self.time_remaining = self.short_minutes * 60
                self.status_label.configure(text="Kurze Pause", text_color=COLORS['warning'])
                self.is_long_break = False
            self.is_break = True
        else:
            # Pause beendet
            self.save_pomodoro_settings()
            self.time_remaining = self.focus_minutes * 60
            self.status_label.configure(text="Fokusphase", text_color=COLORS['primary'])
            self.is_break = False
            self.is_long_break = False

        self.timer_label.configure(text=self.format_time(self.time_remaining))
        self.update_progress_circles()

        if self.on_timer_update:
            status = self.status_label.cget("text")
            color = self.status_label.cget("text_color")
            self.on_timer_update('tick', self.format_time(self.time_remaining), status, color, self.cycle_position, self.is_long_break)

        if self.auto_start:
            # Automatisch starten
            self.timer_running = True
            self.start_pause_btn.configure(text="Pause", fg_color=COLORS['warning'])
            self._notify_timer_started()
            self.tick()
