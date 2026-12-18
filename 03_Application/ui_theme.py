"""
MERSAD - AI-Assisted Exam Proctoring with Human Review
Centralized Light + Dark SaaS Design System & Theme Manager.

Provides:
  - Unified color tokens (light, dark) for CustomTkinter & ttk.Treeview.
  - Persistent Light / Dark theme preference (~/.mersad_ui_prefs.json).
  - Live theme switching across all widgets, Treeviews, scrollbars, and dialogs.
  - Reusable SaaS card, button, entry, combobox, status badge, and modal dialog helpers.
"""

from __future__ import annotations

import json
import os
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk
from typing import Any, Callable, Optional
import weakref

import customtkinter as ctk

PREFS_PATH = Path.home() / ".mersad_ui_prefs.json"

# ---------------------------------------------------------------------------
# Color Tokens: (Light Mode, Dark Mode) tuples for CTk + flat dicts for ttk
# ---------------------------------------------------------------------------
class C:
    APP_BG = ("#F4F7FB", "#0B1120")
    SIDEBAR_BG = ("#FFFFFF", "#111827")
    HEADER_BG = ("#FFFFFF", "#111827")
    CARD_BG = ("#FFFFFF", "#162032")
    SURFACE_ALT = ("#F8FAFC", "#10192A")
    BORDER_CARD = ("#E2E8F0", "#243247")
    BORDER_INPUT = ("#CBD5E1", "#334155")
    INPUT_BG = ("#FFFFFF", "#0F172A")
    INPUT_DISABLED_BG = ("#F1F5F9", "#1E293B")

    TEXT = ("#0F172A", "#F1F5F9")
    TEXT_SEC = ("#475569", "#CBD5E1")
    TEXT_MUTED = ("#64748B", "#94A3B8")

    # Royal Blue + Teal (Light) | Cyan + Teal (Dark)
    PRIMARY = ("#1D4ED8", "#0891B2")
    PRIMARY_HOVER = ("#1E40AF", "#06B6D4")
    ACCENT = ("#0D9488", "#14B8A6")
    ACCENT_HOVER = ("#0F766E", "#2DD4BF")
    DANGER = ("#DC2626", "#EF4444")
    DANGER_HOVER = ("#B91C1C", "#DC2626")

    SECONDARY_BTN = ("#E2E8F0", "#243247")
    SECONDARY_HOVER = ("#CBD5E1", "#334155")
    SECONDARY_TEXT = ("#1E293B", "#E2E8F0")

    NAV_ACTIVE_BG = ("#EFF6FF", "#162A45")
    NAV_ACTIVE_TEXT = ("#1D4ED8", "#38BDF8")
    NAV_HOVER_BG = ("#F1F5F9", "#1E293B")

    TAB_UNSELECTED = ("#E8EEF5", "#182234")
    TAB_SELECTED = ("#DBEAFE", "#164E63")
    TAB_SELECTED_HOVER = ("#BFDBFE", "#155E75")

    PASS_BG = ("#DCFCE7", "#064E3B")
    PASS_FG = ("#166534", "#6EE7B7")
    WARN_BG = ("#FEF3C7", "#78350F")
    WARN_FG = ("#92400E", "#FCD34D")
    FAIL_BG = ("#FEE2E2", "#7F1D1D")
    FAIL_FG = ("#991B1B", "#FCA5A5")
    INFO_BG = ("#DBEAFE", "#0C4A6E")
    INFO_FG = ("#1E40AF", "#7DD3FC")


FLAT = {
    "light": {
        "table_bg": "#FFFFFF",
        "table_alt": "#F8FAFC",
        "table_fg": "#0F172A",
        "header_bg": "#1E3A8A",
        "header_hover": "#1D4ED8",
        "header_fg": "#FFFFFF",
        "sel_bg": "#DBEAFE",
        "sel_fg": "#1E3A8A",
        "border": "#E2E8F0",
        "scroll_trough": "#F1F5F9",
        "scroll_bg": "#CBD5E1",
        "scroll_active": "#94A3B8",
        "pass_bg": "#ECFDF5",
        "pass_fg": "#065F46",
        "warn_bg": "#FFFBEB",
        "warn_fg": "#92400E",
        "fail_bg": "#FEF2F2",
        "fail_fg": "#991B1B",
    },
    "dark": {
        "table_bg": "#131C2E",
        "table_alt": "#182338",
        "table_fg": "#F1F5F9",
        "header_bg": "#0F2942",
        "header_hover": "#164E63",
        "header_fg": "#E0F2FE",
        "sel_bg": "#164E63",
        "sel_fg": "#ECFEFF",
        "border": "#243247",
        "scroll_trough": "#0F172A",
        "scroll_bg": "#334155",
        "scroll_active": "#475569",
        "pass_bg": "#0B2E26",
        "pass_fg": "#6EE7B7",
        "warn_bg": "#33220B",
        "warn_fg": "#FCD34D",
        "fail_bg": "#331419",
        "fail_fg": "#FCA5A5",
    },
}

_PASS_VALUES = {
    "pass", "verified", "attended", "approved", "delivered", "no violation",
    "given", "retained", "no issue", "upheld", "completed",
}
_WARN_VALUES = {
    "warning", "pending", "manual review", "under review", "awaiting response",
    "observation", "minor issue", "sent", "scheduled", "weak", "in progress", "upcoming",
}
_FAIL_VALUES = {
    "fail", "failed", "cancelled", "rejected", "suspected misconduct",
    "violation - warning", "violation - grade penalty", "withdrawn", "declined", "escalation",
}

_CURRENT_MODE = "light"
_REGISTERED_TREES: weakref.WeakSet[ttk.Treeview] = weakref.WeakSet()
_LISTENERS: list[Callable[[str], None]] = []


def load_saved_theme() -> str:
    try:
        if PREFS_PATH.exists():
            data = json.loads(PREFS_PATH.read_text(encoding="utf-8"))
            if data.get("theme") in ("light", "dark"):
                return data["theme"]
    except Exception:
        pass
    return "light"


def save_theme(mode: str) -> None:
    try:
        PREFS_PATH.write_text(json.dumps({"theme": mode}), encoding="utf-8")
    except Exception:
        pass


def get_theme() -> str:
    return _CURRENT_MODE


def init_theme() -> str:
    mode = load_saved_theme()
    set_theme(mode, persist=False)
    return mode


def set_theme(mode: str, persist: bool = True) -> None:
    global _CURRENT_MODE
    mode = "dark" if str(mode).lower() == "dark" else "light"
    _CURRENT_MODE = mode
    ctk.set_appearance_mode(mode)
    ctk.set_default_color_theme("blue")
    if persist:
        save_theme(mode)
    apply_ttk_theme()
    for tree in list(_REGISTERED_TREES):
        try:
            apply_tree_tags(tree)
        except tk.TclError:
            pass
    for cb in list(_LISTENERS):
        try:
            cb(mode)
        except Exception:
            pass


def toggle_theme() -> str:
    new_mode = "dark" if _CURRENT_MODE == "light" else "light"
    set_theme(new_mode, persist=True)
    return new_mode


def register_listener(callback: Callable[[str], None]) -> None:
    if callback not in _LISTENERS:
        _LISTENERS.append(callback)


def apply_ttk_theme(widget: Any = None) -> None:
    if widget is None:
        widget = next(iter(_REGISTERED_TREES), None) or tk._default_root
    if widget is None:
        return
    p = FLAT[_CURRENT_MODE]
    style = ttk.Style(widget)
    try:
        if style.theme_use() != "clam":
            style.theme_use("clam")
    except tk.TclError:
        pass

    for base in ("Mersad.Treeview", "Treeview"):
        style.configure(
            base,
            background=p["table_bg"],
            fieldbackground=p["table_bg"],
            foreground=p["table_fg"],
            rowheight=32,
            borderwidth=0,
            relief="flat",
            font=("Segoe UI", 10),
        )
        style.map(
            base,
            background=[("selected", p["sel_bg"])],
            foreground=[("selected", p["sel_fg"])],
        )
        style.configure(
            f"{base}.Heading",
            background=p["header_bg"],
            foreground=p["header_fg"],
            borderwidth=0,
            relief="flat",
            font=("Segoe UI", 10, "bold"),
            padding=(10, 8),
        )
        style.map(
            f"{base}.Heading",
            background=[("active", p["header_hover"])],
            foreground=[("active", p["header_fg"])],
        )

    for orient in ("Vertical", "Horizontal"):
        sname = f"Mersad.{orient}.TScrollbar"
        style.configure(
            sname,
            troughcolor=p["scroll_trough"],
            background=p["scroll_bg"],
            bordercolor=p["scroll_trough"],
            arrowcolor=p["table_fg"],
            relief="flat",
            borderwidth=0,
        )
        style.map(sname, background=[("active", p["scroll_active"])])


def register_tree(tree: ttk.Treeview) -> None:
    _REGISTERED_TREES.add(tree)
    apply_ttk_theme(tree)
    apply_tree_tags(tree)


def apply_tree_tags(tree: ttk.Treeview) -> None:
    p = FLAT[_CURRENT_MODE]
    tree.tag_configure("even", background=p["table_bg"], foreground=p["table_fg"])
    tree.tag_configure("odd", background=p["table_alt"], foreground=p["table_fg"])
    tree.tag_configure("status_pass", background=p["pass_bg"], foreground=p["pass_fg"])
    tree.tag_configure("status_warn", background=p["warn_bg"], foreground=p["warn_fg"])
    tree.tag_configure("status_fail", background=p["fail_bg"], foreground=p["fail_fg"])


def classify_row_tag(values: list[str], row_index: int) -> str:
    lowered = {str(v).strip().lower() for v in values if v is not None}
    if lowered & _FAIL_VALUES:
        return "status_fail"
    if lowered & _WARN_VALUES:
        return "status_warn"
    if lowered & _PASS_VALUES:
        return "status_pass"
    return "even" if row_index % 2 == 0 else "odd"


# ---------------------------------------------------------------------------
# Typography Helpers
# ---------------------------------------------------------------------------
def font_title() -> ctk.CTkFont:
    return ctk.CTkFont(family="Segoe UI", size=20, weight="bold")


def font_section() -> ctk.CTkFont:
    return ctk.CTkFont(family="Segoe UI", size=15, weight="bold")


def font_kpi() -> ctk.CTkFont:
    return ctk.CTkFont(family="Segoe UI", size=22, weight="bold")


def font_body() -> ctk.CTkFont:
    return ctk.CTkFont(family="Segoe UI", size=12)


def font_bold() -> ctk.CTkFont:
    return ctk.CTkFont(family="Segoe UI", size=12, weight="bold")


def font_small() -> ctk.CTkFont:
    return ctk.CTkFont(family="Segoe UI", size=11)


# ---------------------------------------------------------------------------
# Reusable Styled Components
# ---------------------------------------------------------------------------
def card_frame(master: Any, **kwargs: Any) -> ctk.CTkFrame:
    defaults = dict(
        fg_color=C.CARD_BG,
        border_width=1,
        border_color=C.BORDER_CARD,
        corner_radius=12,
    )
    defaults.update(kwargs)
    return ctk.CTkFrame(master, **defaults)


def scrollable_card_frame(master: Any, **kwargs: Any) -> ctk.CTkScrollableFrame:
    defaults = dict(
        fg_color=C.CARD_BG,
        border_width=1,
        border_color=C.BORDER_CARD,
        corner_radius=12,
    )
    defaults.update(kwargs)
    return ctk.CTkScrollableFrame(master, **defaults)


def make_button(
    master: Any,
    text: str,
    command: Callable[[], Any],
    variant: str = "primary",
    **kwargs: Any,
) -> ctk.CTkButton:
    styles = {
        "primary": dict(fg_color=C.PRIMARY, hover_color=C.PRIMARY_HOVER, text_color=("#FFFFFF", "#FFFFFF")),
        "accent": dict(fg_color=C.ACCENT, hover_color=C.ACCENT_HOVER, text_color=("#FFFFFF", "#FFFFFF")),
        "danger": dict(fg_color=C.DANGER, hover_color=C.DANGER_HOVER, text_color=("#FFFFFF", "#FFFFFF")),
        "secondary": dict(fg_color=C.SECONDARY_BTN, hover_color=C.SECONDARY_HOVER, text_color=C.SECONDARY_TEXT),
    }
    cfg = dict(corner_radius=8, height=34, font=font_bold())
    cfg.update(styles.get(variant, styles["primary"]))
    cfg.update(kwargs)
    return ctk.CTkButton(master, text=text, command=command, **cfg)


def make_entry(master: Any, **kwargs: Any) -> ctk.CTkEntry:
    cfg = dict(
        fg_color=C.INPUT_BG,
        border_color=C.BORDER_INPUT,
        text_color=C.TEXT,
        placeholder_text_color=C.TEXT_MUTED,
        corner_radius=8,
        height=32,
        font=font_body(),
    )
    cfg.update(kwargs)
    return ctk.CTkEntry(master, **cfg)


def make_combo(master: Any, values: list[str], **kwargs: Any) -> ctk.CTkComboBox:
    cfg = dict(
        fg_color=C.INPUT_BG,
        border_color=C.BORDER_INPUT,
        button_color=C.SECONDARY_BTN,
        button_hover_color=C.SECONDARY_HOVER,
        dropdown_fg_color=C.CARD_BG,
        dropdown_hover_color=C.NAV_HOVER_BG,
        dropdown_text_color=C.TEXT,
        text_color=C.TEXT,
        corner_radius=8,
        height=32,
        font=font_body(),
        state="readonly",
    )
    cfg.update(kwargs)
    return ctk.CTkComboBox(master, values=values or [""], **cfg)


def make_option_menu(master: Any, values: list[str], **kwargs: Any) -> ctk.CTkOptionMenu:
    cfg = dict(
        fg_color=C.INPUT_BG,
        button_color=C.PRIMARY,
        button_hover_color=C.PRIMARY_HOVER,
        dropdown_fg_color=C.CARD_BG,
        dropdown_hover_color=C.NAV_HOVER_BG,
        dropdown_text_color=C.TEXT,
        text_color=C.TEXT,
        corner_radius=8,
        height=32,
        font=font_body(),
    )
    cfg.update(kwargs)
    return ctk.CTkOptionMenu(master, values=values or [""], **cfg)


def tabview_kwargs() -> dict[str, Any]:
    return dict(
        fg_color=C.CARD_BG,
        border_width=1,
        border_color=C.BORDER_CARD,
        corner_radius=12,
        segmented_button_fg_color=C.TAB_UNSELECTED,
        segmented_button_selected_color=C.TAB_SELECTED,
        segmented_button_selected_hover_color=C.TAB_SELECTED_HOVER,
        segmented_button_unselected_color=C.TAB_UNSELECTED,
        segmented_button_unselected_hover_color=C.NAV_HOVER_BG,
        text_color=C.TEXT,
    )


def make_tabview(master: Any, **kwargs: Any) -> ctk.CTkTabview:
    cfg = tabview_kwargs()
    cfg.update(kwargs)
    return ctk.CTkTabview(master, **cfg)


def style_tabview(tabview: ctk.CTkTabview) -> None:
    if getattr(tabview, "_tab_dict", None):
        tabview.configure(**tabview_kwargs())


def make_status_legend(master: Any) -> ctk.CTkFrame:
    bar = ctk.CTkFrame(master, fg_color="transparent")
    ctk.CTkLabel(bar, text="Status Legend:", font=font_small(), text_color=C.TEXT_MUTED).pack(
        side="left", padx=(0, 8)
    )
    for label, bg, fg in [
        ("Pass / Verified", C.PASS_BG, C.PASS_FG),
        ("Warning / Pending", C.WARN_BG, C.WARN_FG),
        ("Fail / Violation", C.FAIL_BG, C.FAIL_FG),
    ]:
        pill = ctk.CTkLabel(
            bar,
            text=f"  {label}  ",
            fg_color=bg,
            text_color=fg,
            corner_radius=6,
            font=font_small(),
            height=22,
        )
        pill.pack(side="left", padx=4)
    return bar


# ---------------------------------------------------------------------------
# Themed Modal Dialogs (with safe fallback when messagebox is monkeypatched)
# ---------------------------------------------------------------------------
def _is_mocked(kind: str) -> bool:
    if os.getenv("MERSAD_HEADLESS_DIALOGS") == "1":
        return True
    cur = {
        "info": messagebox.showinfo,
        "warn": messagebox.showwarning,
        "error": messagebox.showerror,
        "yesno": messagebox.askyesno,
    }[kind]
    return getattr(cur, "__module__", "") != "tkinter.messagebox"


def _open_modal(parent: Any, title: str, message: str, kind: str) -> bool:
    accent_map = {
        "info": (C.PRIMARY, "i"),
        "warn": (("#D97706", "#F59E0B"), "!"),
        "error": (C.DANGER, "✕"),
        "yesno": (C.ACCENT, "?"),
    }
    accent, glyph = accent_map.get(kind, (C.PRIMARY, "i"))

    root = parent.winfo_toplevel() if parent is not None else None
    dlg = ctk.CTkToplevel(root)
    dlg.title(title)
    dlg.configure(fg_color=C.CARD_BG)
    dlg.resizable(False, False)
    dlg.transient(root)

    result = {"val": False}

    # Accent header strip
    hdr = ctk.CTkFrame(dlg, fg_color=accent, corner_radius=0, height=44)
    hdr.pack(fill="x")
    hdr.pack_propagate(False)
    ctk.CTkLabel(
        hdr,
        text=f"  {glyph}   {title}",
        font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
        text_color="#FFFFFF",
    ).pack(side="left", padx=14, pady=8)

    body = ctk.CTkFrame(dlg, fg_color="transparent")
    body.pack(fill="both", expand=True, padx=20, pady=16)
    ctk.CTkLabel(
        body,
        text=message,
        font=font_body(),
        text_color=C.TEXT,
        justify="left",
        wraplength=420,
    ).pack(anchor="w")

    btn_row = ctk.CTkFrame(dlg, fg_color="transparent")
    btn_row.pack(fill="x", padx=20, pady=(0, 16))

    def _ok():
        result["val"] = True
        dlg.destroy()

    def _cancel():
        result["val"] = False
        dlg.destroy()

    if kind == "yesno":
        make_button(btn_row, "Cancel", _cancel, variant="secondary", width=96).pack(side="right", padx=(8, 0))
        make_button(btn_row, "Confirm", _ok, variant="primary", width=96).pack(side="right")
    else:
        make_button(btn_row, "OK", _ok, variant="primary", width=96).pack(side="right")

    dlg.bind("<Return>", lambda _e: _ok())
    dlg.bind("<Escape>", lambda _e: _cancel())
    dlg.update_idletasks()
    w = max(400, dlg.winfo_reqwidth())
    h = max(170, dlg.winfo_reqheight())
    if root is not None:
        rx = root.winfo_rootx() + (root.winfo_width() - w) // 2
        ry = root.winfo_rooty() + (root.winfo_height() - h) // 2
        dlg.geometry(f"{w}x{h}+{max(20, rx)}+{max(20, ry)}")
    else:
        dlg.geometry(f"{w}x{h}")
    dlg.grab_set()
    dlg.wait_window()
    return result["val"]


def show_info(parent: Any, message: str, title: str = "Done") -> None:
    if _is_mocked("info"):
        messagebox.showinfo(title, message, parent=parent)
        return
    _open_modal(parent, title, message, "info")


def show_warning(parent: Any, message: str, title: str = "Warning") -> None:
    if _is_mocked("warn"):
        messagebox.showwarning(title, message, parent=parent)
        return
    _open_modal(parent, title, message, "warn")


def show_error(parent: Any, message: str, title: str = "Error") -> None:
    if _is_mocked("error"):
        messagebox.showerror(title, message, parent=parent)
        return
    _open_modal(parent, title, message, "error")


def ask_yes_no(parent: Any, message: str, title: str = "Confirm") -> bool:
    if _is_mocked("yesno"):
        return bool(messagebox.askyesno(title, message, parent=parent))
    return _open_modal(parent, title, message, "yesno")
