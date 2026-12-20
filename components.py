"""
Reusable CustomTkinter UI Components, Theme Palette, DataTable, StatCards, and Toasts.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Any, Callable, Sequence

import customtkinter as ctk
from PIL import Image

from utils.helpers import ASSETS_ICONS_DIR, ASSETS_IMAGES_DIR


COLORS = {
    "bg_app": "#F1F5F9",
    "bg_card": "#FFFFFF",
    "bg_sidebar": "#0F172A",
    "bg_sidebar_hover": "#1E293B",
    "teal_primary": "#0D9488",
    "teal_dark": "#0F766E",
    "teal_soft": "#CCFBF1",
    "blue_accent": "#2563EB",
    "blue_soft": "#DBEAFE",
    "text_dark": "#0F172A",
    "text_muted": "#64748B",
    "border": "#E2E8F0",
    "success": "#059669",
    "success_soft": "#D1FAE5",
    "warning": "#D97706",
    "warning_soft": "#FEF3C7",
    "danger": "#DC2626",
    "danger_soft": "#FEE2E2",
    "row_alt": "#F8FAFC",
}

FONT_FAMILY = "Segoe UI"


def load_ctk_icon(name: str, size: tuple[int, int] = (20, 20)) -> ctk.CTkImage | None:
    path = ASSETS_ICONS_DIR / f"{name}.png"
    if not path.exists():
        return None
    img = Image.open(path)
    return ctk.CTkImage(light_image=img, dark_image=img, size=size)


def load_ctk_logo(size: tuple[int, int] = (44, 44)) -> ctk.CTkImage | None:
    path = ASSETS_IMAGES_DIR / "pharmacy_logo.png"
    if not path.exists():
        return None
    img = Image.open(path)
    return ctk.CTkImage(light_image=img, dark_image=img, size=size)


class ToastManager:
    """Non-blocking animated-style floating notification banner."""

    def __init__(self, master: ctk.CTk) -> None:
        self.master = master
        self._active_frame: ctk.CTkFrame | None = None
        self._after_id: str | None = None

    def show(self, message: str, kind: str = "info", duration_ms: int = 3800) -> None:
        if self._after_id is not None:
            try:
                self.master.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None
        if self._active_frame is not None:
            self._active_frame.destroy()
            self._active_frame = None

        palette = {
            "success": (COLORS["success"], "#ECFDF5", "#065F46"),
            "error": (COLORS["danger"], "#FEF2F2", "#991B1B"),
            "warning": (COLORS["warning"], "#FFFBEB", "#92400E"),
            "info": (COLORS["teal_primary"], "#F0FDFA", "#115E59"),
        }
        accent, bg, fg = palette.get(kind, palette["info"])

        frame = ctk.CTkFrame(
            self.master,
            fg_color=bg,
            border_color=accent,
            border_width=2,
            corner_radius=10,
        )
        lbl = ctk.CTkLabel(
            frame,
            text=message,
            text_color=fg,
            font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
            wraplength=460,
            justify="left",
        )
        lbl.pack(side="left", padx=(14, 10), pady=10)

        close_btn = ctk.CTkButton(
            frame,
            text="✕",
            width=26,
            height=26,
            corner_radius=6,
            fg_color="transparent",
            hover_color=COLORS["border"],
            text_color=fg,
            command=self._dismiss,
        )
        close_btn.pack(side="right", padx=(0, 8), pady=6)

        frame.place(relx=0.985, rely=0.025, anchor="ne")
        frame.lift()
        self._active_frame = frame
        self._after_id = self.master.after(duration_ms, self._dismiss)

    def _dismiss(self) -> None:
        if self._active_frame is not None:
            self._active_frame.destroy()
            self._active_frame = None
        self._after_id = None


class StatCard(ctk.CTkFrame):
    """Rounded KPI card with colored accent strip, numeric value, and click support."""

    def __init__(
        self,
        master: Any,
        title: str,
        value: str,
        subtitle: str = "",
        accent_color: str = COLORS["teal_primary"],
        badge_bg: str = COLORS["teal_soft"],
        on_click: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(
            master,
            fg_color=COLORS["bg_card"],
            corner_radius=14,
            border_width=1,
            border_color=COLORS["border"],
        )
        self._on_click = on_click
        self.grid_columnconfigure(1, weight=1)

        strip = ctk.CTkFrame(self, width=6, corner_radius=4, fg_color=accent_color)
        strip.grid(row=0, column=0, rowspan=3, sticky="ns", padx=(10, 12), pady=12)

        self.title_lbl = ctk.CTkLabel(
            self,
            text=title,
            font=ctk.CTkFont(family=FONT_FAMILY, size=12, weight="bold"),
            text_color=COLORS["text_muted"],
            anchor="w",
        )
        self.title_lbl.grid(row=0, column=1, sticky="ew", padx=(0, 12), pady=(12, 2))

        self.value_lbl = ctk.CTkLabel(
            self,
            text=value,
            font=ctk.CTkFont(family=FONT_FAMILY, size=22, weight="bold"),
            text_color=COLORS["text_dark"],
            anchor="w",
        )
        self.value_lbl.grid(row=1, column=1, sticky="ew", padx=(0, 12))

        self.sub_lbl = ctk.CTkLabel(
            self,
            text=subtitle,
            font=ctk.CTkFont(family=FONT_FAMILY, size=11),
            text_color=accent_color,
            anchor="w",
        )
        self.sub_lbl.grid(row=2, column=1, sticky="ew", padx=(0, 12), pady=(2, 12))

        if on_click is not None:
            for widget in (self, strip, self.title_lbl, self.value_lbl, self.sub_lbl):
                widget.configure(cursor="hand2")
                widget.bind("<Button-1>", lambda _e: on_click())

    def update_data(self, value: str, subtitle: str | None = None) -> None:
        self.value_lbl.configure(text=value)
        if subtitle is not None:
            self.sub_lbl.configure(text=subtitle)


class DataTable(ctk.CTkFrame):
    """Styled ttk.Treeview table with scrollbars, alternating rows, and status tags."""

    _style_configured = False

    def __init__(
        self,
        master: Any,
        columns: Sequence[tuple[str, str, int, str]],
        height: int = 12,
        on_select: Callable[[dict[str, Any] | None], None] | None = None,
        on_double_click: Callable[[dict[str, Any]], None] | None = None,
    ) -> None:
        """
        columns: list of (key, heading, width, anchor) where anchor is 'w', 'center', or 'e'.
        """
        super().__init__(
            master,
            fg_color=COLORS["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
        )
        self._configure_ttk_style()
        self.columns_meta = list(columns)
        self._row_payloads: dict[str, dict[str, Any]] = {}
        self._on_select = on_select
        self._on_double_click = on_double_click

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        col_keys = [c[0] for c in self.columns_meta]
        self.tree = ttk.Treeview(
            self,
            columns=col_keys,
            show="headings",
            height=height,
            style="Pharmacy.Treeview",
            selectmode="browse",
        )

        for key, heading, width, anchor in self.columns_meta:
            self.tree.heading(key, text=heading, anchor=anchor)
            self.tree.column(key, width=width, minwidth=max(55, int(width * 0.6)), anchor=anchor)

        self.tree.tag_configure("odd", background="#FFFFFF")
        self.tree.tag_configure("even", background="#F8FAFC")
        self.tree.tag_configure("danger", background="#FEE2E2", foreground="#991B1B")
        self.tree.tag_configure("warning", background="#FEF3C7", foreground="#92400E")
        self.tree.tag_configure("success", background="#ECFDF5", foreground="#065F46")

        vsb = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew", padx=(8, 0), pady=(8, 0))
        vsb.grid(row=0, column=1, sticky="ns", padx=(0, 6), pady=(8, 0))
        hsb.grid(row=1, column=0, sticky="ew", padx=(8, 0), pady=(0, 6))

        self.tree.bind("<<TreeviewSelect>>", self._handle_select)
        self.tree.bind("<Double-1>", self._handle_double_click)

    @classmethod
    def _configure_ttk_style(cls) -> None:
        if cls._style_configured:
            return
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure(
            "Pharmacy.Treeview",
            background="#FFFFFF",
            foreground="#0F172A",
            fieldbackground="#FFFFFF",
            rowheight=34,
            borderwidth=0,
            font=(FONT_FAMILY, 10),
        )
        style.configure(
            "Pharmacy.Treeview.Heading",
            background="#0F766E",
            foreground="#FFFFFF",
            relief="flat",
            padding=(8, 8),
            font=(FONT_FAMILY, 10, "bold"),
        )
        style.map(
            "Pharmacy.Treeview.Heading",
            background=[("active", "#0D9488")],
        )
        style.map(
            "Pharmacy.Treeview",
            background=[("selected", "#CCFBF1")],
            foreground=[("selected", "#0F172A")],
        )
        cls._style_configured = True

    def set_rows(self, rows: Sequence[dict[str, Any]], tag_fn: Callable[[dict[str, Any], int], str] | None = None) -> None:
        for iid in self.tree.get_children():
            self.tree.delete(iid)
        self._row_payloads.clear()
        col_keys = [c[0] for c in self.columns_meta]

        for idx, row in enumerate(rows):
            values = [row.get(k, "") for k in col_keys]
            tag = tag_fn(row, idx) if tag_fn else ("even" if idx % 2 else "odd")
            iid = self.tree.insert("", "end", values=values, tags=(tag,))
            self._row_payloads[iid] = row

    def get_selected(self) -> dict[str, Any] | None:
        sel = self.tree.selection()
        if not sel:
            return None
        return self._row_payloads.get(sel[0])

    def _handle_select(self, _event: tk.Event) -> None:
        if self._on_select:
            self._on_select(self.get_selected())

    def _handle_double_click(self, _event: tk.Event) -> None:
        if self._on_double_click:
            item = self.get_selected()
            if item is not None:
                self._on_double_click(item)


class ConfirmDialog(ctk.CTkToplevel):
    """Styled modal confirmation dialog."""

    def __init__(self, master: Any, title: str, message: str, danger: bool = False) -> None:
        super().__init__(master)
        self.result = False
        self.title(title)
        self.geometry("430x200")
        self.resizable(False, False)
        self.configure(fg_color=COLORS["bg_card"])
        self.transient(master.winfo_toplevel())
        self.grab_set()

        # Center over parent
        self.update_idletasks()
        px = master.winfo_toplevel().winfo_rootx() + (master.winfo_toplevel().winfo_width() - 430) // 2
        py = master.winfo_toplevel().winfo_rooty() + (master.winfo_toplevel().winfo_height() - 200) // 2
        self.geometry(f"+{max(40, px)}+{max(40, py)}")

        ctk.CTkLabel(
            self,
            text=title,
            font=ctk.CTkFont(family=FONT_FAMILY, size=16, weight="bold"),
            text_color=COLORS["danger"] if danger else COLORS["text_dark"],
        ).pack(anchor="w", padx=22, pady=(20, 8))

        ctk.CTkLabel(
            self,
            text=message,
            font=ctk.CTkFont(family=FONT_FAMILY, size=13),
            text_color=COLORS["text_muted"],
            wraplength=386,
            justify="left",
        ).pack(anchor="w", padx=22, pady=(0, 18))

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=22, pady=(0, 18))

        ctk.CTkButton(
            btn_row,
            text="Cancel",
            width=110,
            height=36,
            corner_radius=8,
            fg_color="#E2E8F0",
            hover_color="#CBD5E1",
            text_color=COLORS["text_dark"],
            command=self._cancel,
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            btn_row,
            text="Confirm",
            width=120,
            height=36,
            corner_radius=8,
            fg_color=COLORS["danger"] if danger else COLORS["teal_primary"],
            hover_color="#B91C1C" if danger else COLORS["teal_dark"],
            text_color="#FFFFFF",
            command=self._confirm,
        ).pack(side="right")

        self.bind("<Escape>", lambda _e: self._cancel())
        self.wait_window(self)

    def _confirm(self) -> None:
        self.result = True
        self.destroy()

    def _cancel(self) -> None:
        self.result = False
        self.destroy()
