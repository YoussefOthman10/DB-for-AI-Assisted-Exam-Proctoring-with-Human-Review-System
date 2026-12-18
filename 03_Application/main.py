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
import ui_theme
from ui_theme import C

APP_TITLE = "MERSAD - AI-Assisted Exam Proctoring with Human Review"

# (module file name, fallback sidebar title, owner, icon glyph, subtitle)
MODULES = [
    ("student_exam_management", "Students & Exams", "Member 1", "🎓", "Core Academic Records, Exams & Sessions"),
    ("monitoring_booking", "Monitoring & Bookings", "Member 2", "🛡", "Testing Centers, Readiness Checks & Live Telemetry"),
    ("integrity_review", "Reviews & Integrity", "Member 3", "⚖", "Proctor Actions, Human Reviews, Cases & Appeals"),
]

ui_theme.init_theme()


class PlaceholderFrame(ctk.CTkFrame):
    def __init__(self, master, title, owner, reason):
        super().__init__(master, fg_color="transparent")
        card = ui_theme.card_frame(self)
        card.pack(fill="both", expand=True, padx=24, pady=24)
        ctk.CTkLabel(
            card, text=title, font=ui_theme.font_title(), text_color=C.TEXT
        ).pack(pady=(36, 6))
        ctk.CTkLabel(
            card,
            text=f"This module ({owner}) could not be loaded.",
            font=ui_theme.font_body(),
            text_color=C.TEXT_SEC,
        ).pack()
        box = ctk.CTkTextbox(
            card,
            width=720,
            height=220,
            fg_color=C.SURFACE_ALT,
            text_color=C.TEXT,
            border_width=1,
            border_color=C.BORDER_CARD,
        )
        box.pack(pady=18, padx=24)
        box.insert("1.0", reason)
        box.configure(state="disabled")


class MersadApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1380x840")
        self.minsize(1140, 680)
        self.configure(fg_color=C.APP_BG)

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # ---- Sidebar -------------------------------------------------------
        sidebar_wrap = ctk.CTkFrame(
            self,
            width=250,
            corner_radius=0,
            fg_color=C.SIDEBAR_BG,
            border_width=0,
        )
        sidebar_wrap.grid(row=0, column=0, sticky="nsw")
        sidebar_wrap.grid_propagate(False)
        sidebar_wrap.grid_columnconfigure(0, weight=1)
        sidebar_wrap.grid_rowconfigure(10, weight=1)

        # Right border line for sidebar
        sep = ctk.CTkFrame(sidebar_wrap, width=1, fg_color=C.BORDER_CARD, corner_radius=0)
        sep.place(relx=1.0, rely=0, relheight=1.0, anchor="ne")

        # Brand badge
        brand = ctk.CTkFrame(sidebar_wrap, fg_color="transparent")
        brand.grid(row=0, column=0, padx=18, pady=(22, 18), sticky="ew")
        badge = ctk.CTkFrame(brand, width=40, height=40, corner_radius=10, fg_color=C.PRIMARY)
        badge.pack(side="left", padx=(0, 10))
        badge.pack_propagate(False)
        ctk.CTkLabel(
            badge,
            text="M",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color="#FFFFFF",
        ).place(relx=0.5, rely=0.5, anchor="center")

        brand_txt = ctk.CTkFrame(brand, fg_color="transparent")
        brand_txt.pack(side="left", fill="x")
        ctk.CTkLabel(
            brand_txt,
            text="MERSAD",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color=C.TEXT,
        ).pack(anchor="w")
        ctk.CTkLabel(
            brand_txt,
            text="Exam Proctoring Suite",
            font=ui_theme.font_small(),
            text_color=C.TEXT_MUTED,
        ).pack(anchor="w")

        ctk.CTkLabel(
            sidebar_wrap,
            text="MODULES",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=C.TEXT_MUTED,
        ).grid(row=1, column=0, padx=20, pady=(4, 6), sticky="w")

        # ---- Right Workspace (Header + KPI Cards + Module Content) ---------
        workspace = ctk.CTkFrame(self, fg_color=C.APP_BG, corner_radius=0)
        workspace.grid(row=0, column=1, sticky="nsew")
        workspace.grid_columnconfigure(0, weight=1)
        workspace.grid_rowconfigure(2, weight=1)

        # Header Bar
        header = ctk.CTkFrame(
            workspace, height=68, corner_radius=0, fg_color=C.HEADER_BG
        )
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)
        header.grid_columnconfigure(0, weight=1)

        hdr_sep = ctk.CTkFrame(header, height=1, fg_color=C.BORDER_CARD, corner_radius=0)
        hdr_sep.place(relx=0, rely=1.0, relwidth=1.0, anchor="sw")

        title_box = ctk.CTkFrame(header, fg_color="transparent")
        title_box.grid(row=0, column=0, padx=22, pady=10, sticky="w")
        self.header_title = ctk.CTkLabel(
            title_box, text="Students & Exams", font=ui_theme.font_title(), text_color=C.TEXT
        )
        self.header_title.pack(anchor="w")
        self.header_sub = ctk.CTkLabel(
            title_box,
            text="C-DE312 Team 22 · Human-in-the-Loop Governance",
            font=ui_theme.font_small(),
            text_color=C.TEXT_MUTED,
        )
        self.header_sub.pack(anchor="w")

        controls = ctk.CTkFrame(header, fg_color="transparent")
        controls.grid(row=0, column=1, padx=20, pady=12, sticky="e")

        self.refresh_kpi_btn = ui_theme.make_button(
            controls,
            "↻ Refresh Stats",
            self.refresh_kpis,
            variant="secondary",
            width=120,
            height=32,
        )
        self.refresh_kpi_btn.pack(side="left", padx=(0, 12))

        self.theme_btn = ui_theme.make_button(
            controls,
            self._theme_btn_label(),
            self._on_theme_toggle,
            variant="secondary",
            width=136,
            height=32,
        )
        self.theme_btn.pack(side="left")

        # KPI Stat Strip
        kpi_row = ctk.CTkFrame(workspace, fg_color="transparent")
        kpi_row.grid(row=1, column=0, sticky="ew", padx=18, pady=(14, 4))
        for col_idx in range(5):
            kpi_row.grid_columnconfigure(col_idx, weight=1)

        self.kpi_labels = {}
        kpi_specs = [
            ("students", "Total Students", C.PRIMARY),
            ("exams", "Scheduled Exams", C.ACCENT),
            ("sessions", "Exam Sessions", C.PRIMARY),
            ("bookings", "Center Bookings", C.ACCENT),
            ("cases", "Integrity Cases", ("#D97706", "#F59E0B")),
        ]
        for idx, (key, caption, accent_col) in enumerate(kpi_specs):
            card = ui_theme.card_frame(kpi_row)
            card.grid(
                row=0,
                column=idx,
                sticky="ew",
                padx=(0 if idx == 0 else 6, 0 if idx == 4 else 6),
            )
            stripe = ctk.CTkFrame(card, height=4, fg_color=accent_col, corner_radius=2)
            stripe.pack(fill="x", padx=12, pady=(10, 4))
            val_lbl = ctk.CTkLabel(
                card, text="—", font=ui_theme.font_kpi(), text_color=C.TEXT
            )
            val_lbl.pack(anchor="w", padx=14)
            ctk.CTkLabel(
                card, text=caption, font=ui_theme.font_small(), text_color=C.TEXT_MUTED
            ).pack(anchor="w", padx=14, pady=(0, 10))
            self.kpi_labels[key] = val_lbl

        # Module content container
        self.content = ctk.CTkFrame(workspace, fg_color="transparent")
        self.content.grid(row=2, column=0, sticky="nsew", padx=18, pady=(8, 16))
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

        # Sidebar navigation buttons
        self.pages = {}
        self.buttons = {}
        self.meta = {}
        for i, (module_name, fallback_title, owner, glyph, subtitle) in enumerate(MODULES):
            title, factory = self._load_module(module_name, fallback_title, owner)
            self.meta[module_name] = (title, subtitle)
            btn = ctk.CTkButton(
                sidebar_wrap,
                text=f"  {glyph}   {title}",
                anchor="w",
                height=42,
                corner_radius=10,
                font=ui_theme.font_bold(),
                fg_color="transparent",
                hover_color=C.NAV_HOVER_BG,
                text_color=C.TEXT_SEC,
                command=lambda m=module_name: self.show_page(m),
            )
            btn.grid(row=2 + i, column=0, padx=14, pady=4, sticky="ew")
            self.buttons[module_name] = btn
            self.pages[module_name] = factory

        # ---- Connection Status Card (Sidebar Bottom) -----------------------
        ok, message = db_connection.test_connection()
        conn_card = ui_theme.card_frame(sidebar_wrap, fg_color=C.SURFACE_ALT)
        conn_card.grid(row=11, column=0, padx=14, pady=16, sticky="ew")

        status_bg = C.PASS_BG if ok else C.FAIL_BG
        status_fg = C.PASS_FG if ok else C.FAIL_FG
        status_txt = "●  Connected" if ok else "✕  Disconnected"
        self.status_badge = ctk.CTkLabel(
            conn_card,
            text=f"  {status_txt}  ",
            fg_color=status_bg,
            text_color=status_fg,
            corner_radius=6,
            font=ui_theme.font_small(),
            height=24,
        )
        self.status_badge.pack(anchor="w", padx=12, pady=(10, 6))
        ctk.CTkLabel(
            conn_card,
            text=f"Server: {db_connection.SERVER}\nDatabase: {db_connection.DATABASE}",
            font=ui_theme.font_small(),
            text_color=C.TEXT_MUTED,
            justify="left",
        ).pack(anchor="w", padx=12, pady=(0, 10))

        if not ok:
            self.after(350, lambda: ui_theme.show_error(self, message, "Database Connection"))

        self.refresh_kpis()
        self.current = None
        self.show_page(MODULES[0][0])

    def _theme_btn_label(self) -> str:
        return "☀  Light Mode" if ui_theme.get_theme() == "dark" else "🌙  Dark Mode"

    def _on_theme_toggle(self) -> None:
        ui_theme.toggle_theme()
        self.theme_btn.configure(text=self._theme_btn_label())

    def refresh_kpis(self) -> None:
        queries = {
            "students": "SELECT COUNT(*) FROM Student",
            "exams": "SELECT COUNT(*) FROM Exam",
            "sessions": "SELECT COUNT(*) FROM ExamSession",
            "bookings": "SELECT COUNT(*) FROM TestingCenterBooking",
            "cases": "SELECT COUNT(*) FROM IntegrityCase",
        }
        for key, sql in queries.items():
            try:
                row = db_connection.fetch_one(sql)
                val = str(row[0]) if row else "0"
            except Exception:
                val = "—"
            self.kpi_labels[key].configure(text=val)

    def _load_module(self, module_name, fallback_title, owner):
        """Return (sidebar title, function that builds the page)."""
        try:
            module = importlib.import_module(module_name)
            frame_cls = getattr(module, "ModuleFrame")
            title = getattr(module, "MODULE_TITLE", fallback_title)
            return title, (lambda: frame_cls(self.content))
        except Exception:
            reason = traceback.format_exc()
            return fallback_title, (lambda: PlaceholderFrame(self.content, fallback_title, owner, reason))

    def show_page(self, module_name):
        if self.current is not None:
            self.current.destroy()
        try:
            self.current = self.pages[module_name]()
        except Exception:
            title = next(t for m, t, _, _, _ in MODULES if m == module_name)
            owner = next(o for m, _, o, _, _ in MODULES if m == module_name)
            self.current = PlaceholderFrame(self.content, title, owner, traceback.format_exc())
        self.current.grid(row=0, column=0, sticky="nsew")

        title, subtitle = self.meta.get(module_name, (module_name, ""))
        self.header_title.configure(text=title)
        self.header_sub.configure(text=subtitle)

        for name, btn in self.buttons.items():
            is_active = name == module_name
            btn.configure(
                fg_color=C.NAV_ACTIVE_BG if is_active else "transparent",
                text_color=C.NAV_ACTIVE_TEXT if is_active else C.TEXT_SEC,
            )
        self.refresh_kpis()


if __name__ == "__main__":
    MersadApp().mainloop()
