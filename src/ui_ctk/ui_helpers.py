"""
Gemeinsame UI-Helfer für CustomTkinter
"""
import customtkinter as ctk
from src.constants import COLORS


class Tooltip:
    """Zeigt einen schwebenden Hinweistext an, wenn der Nutzer über ein Widget fährt."""

    def __init__(self, widget, text):
        """
        Args:
            widget: Das CTk-Widget, dem der Tooltip zugewiesen wird
            text:   Der anzuzeigende Hinweistext
        """
        self.widget = widget
        self.text = text
        self.tooltip_window = None
        widget.bind("<Enter>", self.show)
        widget.bind("<Leave>", self.hide)

    def show(self, event=None):
        """Zeigt das Tooltip-Fenster knapp unterhalb des Widgets an."""
        x, y, _, _ = self.widget.bbox("insert") if hasattr(self.widget, 'bbox') else (0, 0, 0, 0)
        x += self.widget.winfo_rootx() + 25
        y += self.widget.winfo_rooty() + 35

        self.tooltip_window = tw = ctk.CTkToplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        tw.attributes("-topmost", True)

        label = ctk.CTkLabel(
            tw,
            text=self.text,
            font=("Helvetica", 11),
            fg_color="#404040",
            corner_radius=4,
            text_color=COLORS['fg']
        )
        label.pack(padx=6, pady=4)

    def hide(self, event=None):
        """Zerstört das Tooltip-Fenster."""
        if self.tooltip_window:
            self.tooltip_window.destroy()
            self.tooltip_window = None


def create_centered_header(parent, title, pady=20, padx=20):
    """Erstellt einen zentrierten Header mit 3-Spalten-Layout.

    Die mittlere Spalte enthält den Titel; die linke und rechte Spalte
    bleiben frei für optionale Aktions-Widgets (z.B. Buttons).

    Returns:
        (header_frame, header_label): Der äußere Frame und das Label-Widget
    """
    header_frame = ctk.CTkFrame(parent, fg_color="transparent")
    header_frame.pack(fill='x', padx=padx, pady=pady)
    header_frame.grid_columnconfigure(0, weight=1)
    header_frame.grid_columnconfigure(1, weight=1)
    header_frame.grid_columnconfigure(2, weight=1)

    header = ctk.CTkLabel(
        header_frame,
        text=title,
        font=("Helvetica", 24, "bold"),
        text_color=COLORS['fg']
    )
    header.grid(row=0, column=1)
    return header_frame, header
