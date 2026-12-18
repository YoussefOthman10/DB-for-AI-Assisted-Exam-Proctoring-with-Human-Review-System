"""
MERSAD - AI-Assisted Exam Proctoring with Human Review
C-DE312 Team 22 - application entry point (coordinator: Member 1)

Run:   python main.py
"""

import importlib
import sys
import traceback
from pathlib import Path

import customtkinter as ctk

import db_connection
import ui_theme
from ui_theme import C

APP_TITLE = "MERSAD - AI-Assisted Exam Proctoring with Human Review"

_BONUS_DIR = Path(__file__).resolve().parent.parent / "04_Bonus_Report"
if _BONUS_DIR.is_dir() and str(_BONUS_DIR) not in sys.path:
    sys.path.append(str(_BONUS_DIR))

# (module file name, fallback sidebar title, owner, icon glyph, subtitle)
MODULES = [
    ("student_exam_management", "Students & Exams", "Member 1", "🎓", "Core Academic Records, Exams & Sessions"),
    ("monitoring_booking", "Monitoring & Bookings", "Member 2", "🛡", "Testing Centers, Readiness Checks & Live Telemetry"),
    ("integrity_review", "Reviews & Integrity", "Member 3", "⚖", "Proctor Actions, Human Reviews, Cases & Appeals"),
    ("testing_center_booking_report", "Report", "Member 2", "📊", "Testing Center Booking Summary Report"),
]

ui_theme.init_theme()

SIDEBAR_EXPANDED = 248
SIDEBAR_COLLAPSED = 74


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
        self.geometry("1400x860")
        self.minsize(1140, 680)
        self.configure(fg_color=C.APP_BG)
        ui_theme.apply_ttk_theme(self)

        ico_path = Path(__file__).resolve().parent / "assets" / "mersad_logo.ico"
        if ico_path.exists():
            try:
                self.iconbitmap(str(ico_path))
            except Exception:
                pass

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.sidebar_collapsed = False
        self._sidebar_width = SIDEBAR_EXPANDED
        self._animating = False

        # ---- Collapsible Sidebar -------------------------------------------
        self.sidebar_wrap = ctk.CTkFrame(
            self,
            width=SIDEBAR_EXPANDED,
            corner_radius=0,
            fg_color=C.SIDEBAR_BG,
            border_width=0,
        )
        self.sidebar_wrap.grid(row=0, column=0, sticky="nsw")
        self.sidebar_wrap.grid_propagate(False)
        self.sidebar_wrap.grid_columnconfigure(0, weight=1)
        self.sidebar_wrap.grid_rowconfigure(10, weight=1)

        sep = ctk.CTkFrame(self.sidebar_wrap, width=1, fg_color=C.BORDER_CARD, corner_radius=0)
        sep.place(relx=1.0, rely=0, relheight=1.0, anchor="ne")

        # Top brand + collapse toggle row
        brand_row = ctk.CTkFrame(self.sidebar_wrap, fg_color="transparent")
        brand_row.grid(row=0, column=0, padx=14, pady=(18, 14), sticky="ew")
        brand_row.grid_columnconfigure(0, weight=1)

        self.brand_left = ctk.CTkFrame(brand_row, fg_color="transparent")
        self.brand_left.grid(row=0, column=0, sticky="w")

        self._logo_img = ui_theme.load_logo_image((36, 36))
        self._logo_img_sm = ui_theme.load_logo_image((26, 26))
        if self._logo_img is not None:
            self.logo_lbl = ctk.CTkLabel(self.brand_left, image=self._logo_img, text="")
        else:
            self.logo_lbl = ctk.CTkLabel(
                self.brand_left,
                text="M",
                width=36,
                height=36,
                corner_radius=10,
                fg_color=C.PRIMARY,
                text_color="#FFFFFF",
                font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold"),
            )
        self.logo_lbl.pack(side="left", padx=(0, 8))

        self.brand_row = brand_row

        self.brand_txt = ctk.CTkFrame(self.brand_left, fg_color="transparent")
        self.brand_txt.pack(side="left", fill="x")
        ctk.CTkLabel(
            self.brand_txt,
            text="MERSAD",
            font=ctk.CTkFont(family="Segoe UI", size=19, weight="bold"),
            text_color=C.TEXT,
        ).pack(anchor="w")
        ctk.CTkLabel(
            self.brand_txt,
            text="Exam Proctoring",
            font=ui_theme.font_small(),
            text_color=C.TEXT_MUTED,
        ).pack(anchor="w")

        self.collapse_btn = ui_theme.make_button(
            brand_row,
            "«",
            self.toggle_sidebar,
            variant="secondary",
            width=30,
            height=30,
        )
        self.collapse_btn.grid(row=0, column=1, sticky="e")
        ui_theme.ToolTip(
            self.collapse_btn,
            lambda: "Expand Sidebar" if self.sidebar_collapsed else "Collapse Sidebar",
            lambda: True,
        )

        self.modules_hdr = ctk.CTkLabel(
            self.sidebar_wrap,
            text="MODULES",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=C.TEXT_MUTED,
        )
        self.modules_hdr.grid(row=1, column=0, padx=18, pady=(2, 6), sticky="w")

        # ---- Right Workspace (Header + KPI Cards + Module Content) ---------
        workspace = ctk.CTkFrame(self, fg_color=C.APP_BG, corner_radius=0)
        workspace.grid(row=0, column=1, sticky="nsew")
        workspace.grid_columnconfigure(0, weight=1)
        workspace.grid_rowconfigure(2, weight=1)

        header = ctk.CTkFrame(workspace, height=68, corner_radius=0, fg_color=C.HEADER_BG)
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
            width=124,
            height=32,
        )
        self.refresh_kpi_btn.pack(side="left", padx=(0, 10))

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

        self.content = ctk.CTkFrame(workspace, fg_color="transparent")
        self.content.grid(row=2, column=0, sticky="nsew", padx=18, pady=(8, 16))
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

        # Sidebar navigation buttons + collapsed tooltips
        self.pages = {}
        self.buttons = {}
        self.meta = {}
        self.nav_specs = {}
        for i, (module_name, fallback_title, owner, glyph, subtitle) in enumerate(MODULES):
            title, factory = self._load_module(module_name, fallback_title, owner)
            self.meta[module_name] = (title, subtitle)
            self.nav_specs[module_name] = (glyph, title)
            btn = ctk.CTkButton(
                self.sidebar_wrap,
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
            btn.grid(row=2 + i, column=0, padx=12, pady=4, sticky="ew")
            ui_theme.ToolTip(
                btn,
                lambda t=title: t,
                lambda: self.sidebar_collapsed,
            )
            self.buttons[module_name] = btn
            self.pages[module_name] = factory

        # ---- Connection Status Card (Sidebar Bottom) -----------------------
        ok, message = db_connection.test_connection()
        self._conn_ok = ok
        self.conn_card = ui_theme.card_frame(self.sidebar_wrap, fg_color=C.SURFACE_ALT)
        self.conn_card.grid(row=11, column=0, padx=12, pady=14, sticky="ew")

        status_bg = C.PASS_BG if ok else C.FAIL_BG
        status_fg = C.PASS_FG if ok else C.FAIL_FG
        status_txt = "●  Connected" if ok else "✕  Disconnected"
        self.status_badge = ctk.CTkLabel(
            self.conn_card,
            text=f"  {status_txt}  ",
            fg_color=status_bg,
            text_color=status_fg,
            corner_radius=6,
            font=ui_theme.font_small(),
            height=24,
        )
        self.status_badge.pack(anchor="w", padx=10, pady=(10, 6))
        self.conn_details = ctk.CTkLabel(
            self.conn_card,
            text=f"Server: {db_connection.SERVER}\nDatabase: {db_connection.DATABASE}",
            font=ui_theme.font_small(),
            text_color=C.TEXT_MUTED,
            justify="left",
        )
        self.conn_details.pack(anchor="w", padx=10, pady=(0, 10))
        ui_theme.ToolTip(
            self.conn_card,
            lambda: f"{'Connected' if ok else 'Disconnected'} · {db_connection.SERVER}/{db_connection.DATABASE}",
            lambda: self.sidebar_collapsed,
        )

        if not ok:
            self.after(350, lambda: ui_theme.show_error(self, message, "Database Connection"))

        self.refresh_kpis()
        self.current = None
        self.show_page(MODULES[0][0])

    # ------------------------------------------------------------------
    # Sidebar collapse / expand
    # ------------------------------------------------------------------
    def toggle_sidebar(self) -> None:
        if self._animating:
            return
        self.sidebar_collapsed = not self.sidebar_collapsed
        target = SIDEBAR_COLLAPSED if self.sidebar_collapsed else SIDEBAR_EXPANDED
        self._apply_sidebar_contents()
        self._animate_sidebar_width(target)

    def _apply_sidebar_contents(self) -> None:
        if self.sidebar_collapsed:
            self.brand_txt.pack_forget()
            self.modules_hdr.grid_remove()
            self.brand_row.grid_configure(padx=8)
            self.logo_lbl.pack_configure(padx=(0, 2))
            if self._logo_img_sm is not None:
                self.logo_lbl.configure(image=self._logo_img_sm)
            self.collapse_btn.configure(text="»", width=26, height=26)
            for m, btn in self.buttons.items():
                glyph, _ = self.nav_specs[m]
                btn.configure(text=glyph, anchor="center")
            self.conn_details.pack_forget()
            self.status_badge.configure(text="●" if self._conn_ok else "✕")
            self.status_badge.pack_configure(anchor="center", padx=6, pady=8)
        else:
            self.brand_row.grid_configure(padx=14)
            self.logo_lbl.pack_configure(padx=(0, 8))
            if self._logo_img is not None:
                self.logo_lbl.configure(image=self._logo_img)
            self.brand_txt.pack(side="left", fill="x")
            self.modules_hdr.grid()
            self.collapse_btn.configure(text="«", width=30, height=30)
            for m, btn in self.buttons.items():
                glyph, title = self.nav_specs[m]
                btn.configure(text=f"  {glyph}   {title}", anchor="w")
            self.status_badge.configure(
                text="  ●  Connected  " if self._conn_ok else "  ✕  Disconnected  "
            )
            self.status_badge.pack_configure(anchor="w", padx=10, pady=(10, 6))
            self.conn_details.pack(anchor="w", padx=10, pady=(0, 10))

    def _animate_sidebar_width(self, target: int) -> None:
        step = -22 if self._sidebar_width > target else 22
        nxt = self._sidebar_width + step
        done = (step < 0 and nxt <= target) or (step > 0 and nxt >= target)
        self._sidebar_width = target if done else nxt
        self.sidebar_wrap.configure(width=self._sidebar_width)
        if not done:
            self._animating = True
            self.after(12, lambda: self._animate_sidebar_width(target))
        else:
            self._animating = False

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
