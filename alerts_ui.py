"""
Stock Alerts and Expiry Management UI.
"""

from __future__ import annotations

from typing import Any

import customtkinter as ctk

from frontend.components import COLORS, FONT_FAMILY, ConfirmDialog, DataTable
from utils.helpers import days_until


class AlertsView(ctk.CTkFrame):
    """Displays Low-Stock, Out-of-Stock, Expired, and Near-Expiry medicine batches."""

    def __init__(self, master: Any, app: Any) -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self._build_ui()

    def _build_ui(self) -> None:
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        hdr.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            hdr,
            text="Stock Alerts & Expiry Tracking",
            font=ctk.CTkFont(family=FONT_FAMILY, size=22, weight="bold"),
            text_color=COLORS["text_dark"],
        ).grid(row=0, column=0, sticky="w")

        self.badge_lbl = ctk.CTkLabel(
            hdr,
            text="Near-Expiry Window: 45 days",
            font=ctk.CTkFont(family=FONT_FAMILY, size=12, weight="bold"),
            fg_color=COLORS["warning_soft"],
            text_color=COLORS["warning"],
            corner_radius=8,
            padx=12,
            pady=6,
        )
        self.badge_lbl.grid(row=0, column=1, sticky="e")

        self.tabs = ctk.CTkTabview(
            self,
            fg_color="transparent",
            segmented_button_selected_color=COLORS["teal_primary"],
            segmented_button_selected_hover_color=COLORS["teal_dark"],
        )
        self.tabs.grid(row=1, column=0, sticky="nsew")

        tab_low = self.tabs.add("Low Stock")
        tab_out = self.tabs.add("Out of Stock")
        tab_exp = self.tabs.add("Expired Batches")
        tab_near = self.tabs.add("Near Expiry")

        # Low Stock Tab
        tab_low.grid_rowconfigure(0, weight=1)
        tab_low.grid_columnconfigure(0, weight=1)
        self.low_table = DataTable(
            tab_low,
            columns=[
                ("medicine_code", "Code", 90, "w"),
                ("medicine_name", "Medicine Name", 210, "w"),
                ("generic_name", "Generic Name", 180, "w"),
                ("category_name", "Category", 120, "w"),
                ("sellable_stock", "Remaining Stock", 110, "e"),
                ("min_stock_level", "Min Level", 95, "e"),
            ],
            height=14,
        )
        self.low_table.grid(row=0, column=0, sticky="nsew")

        low_bar = ctk.CTkFrame(tab_low, fg_color="transparent")
        low_bar.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        ctk.CTkButton(
            low_bar,
            text="Update Min Stock Level",
            height=36,
            corner_radius=8,
            fg_color=COLORS["blue_accent"],
            hover_color="#1D4ED8",
            command=self._update_min_stock,
        ).pack(side="left")
        ctk.CTkButton(
            low_bar,
            text="Restock via Purchases",
            height=36,
            corner_radius=8,
            fg_color=COLORS["teal_primary"],
            hover_color=COLORS["teal_dark"],
            command=lambda: self.app.navigate("purchases"),
        ).pack(side="left", padx=8)

        # Out of Stock Tab
        tab_out.grid_rowconfigure(0, weight=1)
        tab_out.grid_columnconfigure(0, weight=1)
        self.out_table = DataTable(
            tab_out,
            columns=[
                ("medicine_code", "Code", 90, "w"),
                ("medicine_name", "Medicine Name", 220, "w"),
                ("generic_name", "Generic Name", 190, "w"),
                ("category_name", "Category", 130, "w"),
                ("min_stock_level", "Min Level", 95, "e"),
            ],
            height=14,
        )
        self.out_table.grid(row=0, column=0, sticky="nsew")
        ctk.CTkButton(
            tab_out,
            text="Create Purchase Order to Restock",
            height=36,
            corner_radius=8,
            fg_color=COLORS["teal_primary"],
            hover_color=COLORS["teal_dark"],
            command=lambda: self.app.navigate("purchases"),
        ).grid(row=1, column=0, sticky="w", pady=(10, 0))

        # Expired Batches Tab
        tab_exp.grid_rowconfigure(0, weight=1)
        tab_exp.grid_columnconfigure(0, weight=1)
        self.exp_table = DataTable(
            tab_exp,
            columns=[
                ("medicine_code", "Code", 85, "w"),
                ("medicine_name", "Medicine Name", 210, "w"),
                ("category_name", "Category", 120, "w"),
                ("batch_number", "Batch No.", 110, "center"),
                ("expiry_date", "Expired On", 105, "center"),
                ("quantity_in_stock", "Blocked Qty", 100, "e"),
            ],
            height=14,
        )
        self.exp_table.grid(row=0, column=0, sticky="nsew")
        ctk.CTkButton(
            tab_exp,
            text="Mark Selected Expired Batch as Disposed (Zero Stock)",
            height=36,
            corner_radius=8,
            fg_color=COLORS["danger"],
            hover_color="#B91C1C",
            command=self._dispose_expired,
        ).grid(row=1, column=0, sticky="w", pady=(10, 0))

        # Near Expiry Tab
        tab_near.grid_rowconfigure(0, weight=1)
        tab_near.grid_columnconfigure(0, weight=1)
        self.near_table = DataTable(
            tab_near,
            columns=[
                ("medicine_code", "Code", 85, "w"),
                ("medicine_name", "Medicine Name", 205, "w"),
                ("category_name", "Category", 115, "w"),
                ("batch_number", "Batch No.", 105, "center"),
                ("expiry_date", "Expiry Date", 105, "center"),
                ("days_left", "Days Left", 85, "center"),
                ("quantity_in_stock", "Remaining Qty", 100, "e"),
            ],
            height=14,
        )
        self.near_table.grid(row=0, column=0, sticky="nsew")
        ctk.CTkButton(
            tab_near,
            text="Configure Near-Expiry Days in Settings",
            height=36,
            corner_radius=8,
            fg_color="#334155",
            hover_color="#1E293B",
            command=lambda: self.app.navigate("settings"),
        ).grid(row=1, column=0, sticky="w", pady=(10, 0))

    def refresh(self) -> None:
        alerts = self.app.inventory_service.get_alerts_summary()
        self.badge_lbl.configure(text=f"Near-Expiry Window: {alerts['near_expiry_days']} days")

        self.low_table.set_rows(alerts["low_stock"], tag_fn=lambda _r, _i: "warning")
        self.out_table.set_rows(alerts["out_of_stock"], tag_fn=lambda _r, _i: "danger")
        self.exp_table.set_rows(alerts["expired_batches"], tag_fn=lambda _r, _i: "danger")

        near_rows = [
            {**r, "days_left": f"{days_until(r['expiry_date'])} days"}
            for r in alerts["near_expiry_batches"]
        ]
        self.near_table.set_rows(near_rows, tag_fn=lambda _r, _i: "warning")

    def _update_min_stock(self) -> None:
        sel = self.low_table.get_selected()
        if not sel:
            self.app.toast.show("Select a medicine from the Low Stock table first.", "warning")
            return
        dlg = ctk.CTkInputDialog(
            text=f"New minimum stock level for {sel['medicine_name']} (Current: {sel['min_stock_level']}):",
            title="Update Minimum Stock Level",
        )
        val = dlg.get_input()
        if val is None:
            return
        try:
            lvl = int(val.strip())
            self.app.inventory_service.update_min_stock_level(sel["medicine_id"], lvl)
            self.app.refresh_all_views()
            self.app.toast.show("Minimum stock threshold updated.", "success")
        except Exception as exc:
            self.app.toast.show(str(exc), "error")

    def _dispose_expired(self) -> None:
        sel = self.exp_table.get_selected()
        if not sel:
            self.app.toast.show("Select an expired batch first.", "warning")
            return
        if not ConfirmDialog(
            self,
            "Dispose Expired Batch",
            f"Mark batch {sel['batch_number']} of '{sel['medicine_name']}' ({sel['quantity_in_stock']} units) as disposed?",
            danger=True,
        ).result:
            return
        self.app.inventory_service.dispose_expired_batch(sel["batch_id"])
        self.app.refresh_all_views()
        self.app.toast.show("Expired batch stock cleared.", "info")
