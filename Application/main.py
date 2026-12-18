"""
MERSAD - AI-Assisted Exam Proctoring with Human Review
C-DE312 Team 22 - application entry point (coordinator: Member 1)

Run:   python main.py

Module integration contract (agreed for all three members)
-----------------------------------------------------------
Each GUI module file defines:
    MODULE_TITLE = "Readable title for the sidebar"
    class ModuleFrame(customtkinter.CTkFrame):
        def __init__(self, master): ...
and uses db_connection.py for every database call.

main.py loads the three modules below. If a teammate's module is not
delivered yet (or fails to import), a placeholder page is shown instead, so
the application still starts and the other modules stay usable.
"""

import importlib
import traceback

import customtkinter as ctk

import db_connection

APP_TITLE = "MERSAD - AI-Assisted Exam Proctoring with Human Review"

# (module file name, fallback sidebar title, owner)
MODULES = [
    ("student_exam_management", "Students & Exams", "Member 1"),
    ("monitoring_booking", "Monitoring & Bookings", "Member 2"),
    ("integrity_review", "Reviews & Integrity", "Member 3"),
]

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


class PlaceholderFrame(ctk.CTkFrame):
    def __init__(self, master, title, owner, reason):
        super().__init__(master, fg_color="transparent")
        ctk.CTkLabel(self, text=title, font=ctk.CTkFont(size=22, weight="bold")).pack(pady=(40, 8))
        ctk.CTkLabel(self, text=f"This module ({owner}) is not integrated yet.").pack()
        box = ctk.CTkTextbox(self, width=700, height=200)
        box.pack(pady=16)
        box.insert("1.0", reason)
        box.configure(state="disabled")


class MersadApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1300x780")
        self.minsize(1100, 650)

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # ---- sidebar -------------------------------------------------------
        sidebar = ctk.CTkFrame(self, width=220, corner_radius=0)
        sidebar.grid(row=0, column=0, sticky="nsw")
        sidebar.grid_rowconfigure(10, weight=1)
        ctk.CTkLabel(sidebar, text="MERSAD", font=ctk.CTkFont(size=26, weight="bold")).grid(
            row=0, column=0, padx=20, pady=(24, 0))
        ctk.CTkLabel(sidebar, text="Exam Proctoring\nwith Human Review",
                     font=ctk.CTkFont(size=12)).grid(row=1, column=0, padx=20, pady=(0, 20))

        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

        self.pages = {}
        self.buttons = {}
        for i, (module_name, fallback_title, owner) in enumerate(MODULES):
            title, factory = self._load_module(module_name, fallback_title, owner)
            btn = ctk.CTkButton(sidebar, text=title, anchor="w",
                                command=lambda m=module_name: self.show_page(m))
            btn.grid(row=2 + i, column=0, padx=16, pady=6, sticky="ew")
            self.buttons[module_name] = btn
            self.pages[module_name] = factory

        # ---- connection status ---------------------------------------------
        ok, message = db_connection.test_connection()
        self.status = ctk.CTkLabel(sidebar, text=("● " if ok else "✕ ") + ("Connected" if ok else "Not connected"),
                                   text_color=("green" if ok else "red"))
        self.status.grid(row=11, column=0, padx=16, pady=(0, 4), sticky="w")
        ctk.CTkLabel(sidebar, text=f"{db_connection.SERVER}\n{db_connection.DATABASE}",
                     font=ctk.CTkFont(size=11), justify="left").grid(row=12, column=0, padx=16, pady=(0, 16), sticky="w")
        if not ok:
            self.after(300, lambda: _error_box(self, "Database connection", message))

        self.current = None
        self.show_page(MODULES[0][0])

    def _load_module(self, module_name, fallback_title, owner):
        """Return (sidebar title, function that builds the page)."""
        try:
            module = importlib.import_module(module_name)
            frame_cls = getattr(module, "ModuleFrame")
            title = getattr(module, "MODULE_TITLE", fallback_title)
            return title, (lambda: frame_cls(self.content))
        except Exception:  # missing or broken module must not crash the whole app
            reason = traceback.format_exc()
            return fallback_title, (lambda: PlaceholderFrame(self.content, fallback_title, owner, reason))

    def show_page(self, module_name):
        if self.current is not None:
            self.current.destroy()
        try:
            self.current = self.pages[module_name]()
        except Exception:
            title = next(t for m, t, _ in MODULES if m == module_name)
            owner = next(o for m, _, o in MODULES if m == module_name)
            self.current = PlaceholderFrame(self.content, title, owner, traceback.format_exc())
        self.current.grid(row=0, column=0, sticky="nsew")
        for name, btn in self.buttons.items():
            btn.configure(fg_color=("#1f538d" if name == module_name else "transparent"),
                          text_color=("white" if name == module_name else ("gray10", "gray90")))


def _error_box(parent, title, message):
    from tkinter import messagebox
    messagebox.showerror(title, message, parent=parent)


if __name__ == "__main__":
    MersadApp().mainloop()
