"""
Medicine Category Management UI.
"""

from __future__ import annotations

from typing import Any

import customtkinter as ctk

from frontend.components import COLORS, FONT_FAMILY, ConfirmDialog, DataTable


class CategoryView(ctk.CTkFrame):
    """CRUD module for medicine categories with search and medicine filtering."""

    def __init__(self, master: Any, app: Any) -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.selected_id: int | None = None

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=2)

        self._build_ui()

    def _build_ui(self) -> None:
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        ctk.CTkLabel(
            hdr,
            text="Medicine Category Management",
            font=ctk.CTkFont(family=FONT_FAMILY, size=22, weight="bold"),
            text_color=COLORS["text_dark"],
        ).pack(side="left")

        # Left Table Card
        left = ctk.CTkFrame(
            self,
            fg_color=COLORS["bg_card"],
            corner_radius=14,
            border_width=1,
            border_color=COLORS["border"],
        )
        left.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        left.grid_rowconfigure(1, weight=1)
        left.grid_columnconfigure(0, weight=1)

        search_bar = ctk.CTkFrame(left, fg_color="transparent")
        search_bar.grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 8))
        search_bar.grid_columnconfigure(0, weight=1)

        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._load_table())
        ctk.CTkEntry(
            search_bar,
            textvariable=self.search_var,
            placeholder_text="Search categories...",
            height=36,
            corner_radius=8,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 8))

        ctk.CTkButton(
            search_bar,
            text="View Medicines in Category",
            height=36,
            corner_radius=8,
            fg_color=COLORS["blue_accent"],
            hover_color="#1D4ED8",
            command=self._filter_medicines_by_selected,
        ).grid(row=0, column=1)

        self.table = DataTable(
            left,
            columns=[
                ("category_id", "ID", 50, "center"),
                ("category_name", "Category Name", 175, "w"),
                ("medicine_count", "Medicines", 85, "center"),
                ("description", "Description", 240, "w"),
            ],
            height=15,
            on_select=self._on_select,
            on_double_click=lambda _r: self._filter_medicines_by_selected(),
        )
        self.table.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))

        # Right Form Card
        right = ctk.CTkFrame(
            self,
            fg_color=COLORS["bg_card"],
            corner_radius=14,
            border_width=1,
            border_color=COLORS["border"],
        )
        right.grid(row=1, column=1, sticky="nsew", padx=(8, 0))
        right.grid_columnconfigure(0, weight=1)

        self.form_title = ctk.CTkLabel(
            right,
            text="Add / Update Category",
            font=ctk.CTkFont(family=FONT_FAMILY, size=17, weight="bold"),
            text_color=COLORS["teal_dark"],
        )
        self.form_title.grid(row=0, column=0, sticky="w", padx=18, pady=(18, 12))

        self.name_var = ctk.StringVar()
        self.desc_var = ctk.StringVar()

        ctk.CTkLabel(right, text="Category Name *", font=ctk.CTkFont(size=12, weight="bold")).grid(
            row=1, column=0, sticky="w", padx=18
        )
        ctk.CTkEntry(right, textvariable=self.name_var, height=38, corner_radius=8).grid(
            row=2, column=0, sticky="ew", padx=18, pady=(4, 12)
        )

        ctk.CTkLabel(right, text="Description", font=ctk.CTkFont(size=12, weight="bold")).grid(
            row=3, column=0, sticky="w", padx=18
        )
        ctk.CTkEntry(right, textvariable=self.desc_var, height=38, corner_radius=8).grid(
            row=4, column=0, sticky="ew", padx=18, pady=(4, 16)
        )

        btns = ctk.CTkFrame(right, fg_color="transparent")
        btns.grid(row=5, column=0, sticky="ew", padx=18, pady=6)
        btns.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(
            btns,
            text="Add New",
            height=38,
            corner_radius=9,
            fg_color=COLORS["teal_primary"],
            hover_color=COLORS["teal_dark"],
            font=ctk.CTkFont(weight="bold"),
            command=self._create,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6), pady=4)

        ctk.CTkButton(
            btns,
            text="Update Selected",
            height=38,
            corner_radius=9,
            fg_color=COLORS["blue_accent"],
            hover_color="#1D4ED8",
            font=ctk.CTkFont(weight="bold"),
            command=self._update,
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0), pady=4)

        ctk.CTkButton(
            btns,
            text="Clear Form",
            height=36,
            corner_radius=9,
            fg_color="#E2E8F0",
            hover_color="#CBD5E1",
            text_color=COLORS["text_dark"],
            command=self._clear_form,
        ).grid(row=1, column=0, sticky="ew", padx=(0, 6), pady=4)

        ctk.CTkButton(
            btns,
            text="Delete Selected",
            height=36,
            corner_radius=9,
            fg_color=COLORS["danger_soft"],
            hover_color="#FECACA",
            text_color=COLORS["danger"],
            command=self._delete,
        ).grid(row=1, column=1, sticky="ew", padx=(6, 0), pady=4)

    def refresh(self) -> None:
        self._load_table()

    def _load_table(self) -> None:
        rows = self.app.category_service.list_categories(self.search_var.get())
        self.table.set_rows(rows)

    def _on_select(self, row: dict[str, Any] | None) -> None:
        if not row:
            return
        self.selected_id = row["category_id"]
        self.name_var.set(row["category_name"])
        self.desc_var.set(row["description"])

    def _clear_form(self) -> None:
        self.selected_id = None
        self.name_var.set("")
        self.desc_var.set("")

    def _create(self) -> None:
        try:
            self.app.category_service.create_category(self.name_var.get(), self.desc_var.get())
            self._clear_form()
            self.app.refresh_all_views()
            self.app.toast.show("Category created successfully.", "success")
        except Exception as exc:
            self.app.toast.show(str(exc), "error")

    def _update(self) -> None:
        if self.selected_id is None:
            self.app.toast.show("Select a category from the table first.", "warning")
            return
        try:
            self.app.category_service.update_category(self.selected_id, self.name_var.get(), self.desc_var.get())
            self.app.refresh_all_views()
            self.app.toast.show("Category updated successfully.", "success")
        except Exception as exc:
            self.app.toast.show(str(exc), "error")

    def _delete(self) -> None:
        if self.selected_id is None:
            self.app.toast.show("Select a category to delete.", "warning")
            return
        if not ConfirmDialog(self, "Delete Category", f"Delete category '{self.name_var.get()}'?", danger=True).result:
            return
        try:
            self.app.category_service.delete_category(self.selected_id)
            self._clear_form()
            self.app.refresh_all_views()
            self.app.toast.show("Category deleted.", "info")
        except Exception as exc:
            self.app.toast.show(str(exc), "error")

    def _filter_medicines_by_selected(self) -> None:
        sel = self.table.get_selected()
        if not sel:
            self.app.toast.show("Select a category first.", "warning")
            return
        self.app.navigate("medicines")
        self.after(60, lambda: self.app.views["medicines"].set_category_filter(sel["category_name"]))
