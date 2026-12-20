"""
Application Settings, Shop Configuration, and Database Backup/Restore UI.
"""

from __future__ import annotations

from datetime import datetime
from tkinter import filedialog
from typing import Any

import customtkinter as ctk

from frontend.components import COLORS, FONT_FAMILY, ConfirmDialog
from utils.backup import create_database_backup, restore_database_backup


class SettingsView(ctk.CTkScrollableFrame):
    """Configures pharmacy details, GST/currency, alert thresholds, and DB backup/restore."""

    def __init__(self, master: Any, app: Any) -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.grid_columnconfigure((0, 1), weight=1)
        self._build_ui()

    def _build_ui(self) -> None:
        ctk.CTkLabel(
            self,
            text="Application Settings & Data Safety",
            font=ctk.CTkFont(family=FONT_FAMILY, size=22, weight="bold"),
            text_color=COLORS["text_dark"],
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))

        # Left Card: Pharmacy Profile & Invoice Settings
        shop_card = ctk.CTkFrame(
            self, fg_color=COLORS["bg_card"], corner_radius=14, border_width=1, border_color=COLORS["border"]
        )
        shop_card.grid(row=1, column=0, sticky="nsew", padx=(0, 8), pady=(0, 12))
        shop_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            shop_card,
            text="Medical Shop & Invoice Configuration",
            font=ctk.CTkFont(family=FONT_FAMILY, size=16, weight="bold"),
            text_color=COLORS["teal_dark"],
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(16, 10))

        self.vars = {
            "pharmacy_name": ctk.StringVar(),
            "pharmacy_address": ctk.StringVar(),
            "pharmacy_phone": ctk.StringVar(),
            "pharmacy_email": ctk.StringVar(),
            "gst_number": ctk.StringVar(),
            "default_gst_percent": ctk.StringVar(),
            "currency_symbol": ctk.StringVar(),
            "invoice_header": ctk.StringVar(),
            "invoice_footer": ctk.StringVar(),
            "low_stock_threshold": ctk.StringVar(),
            "near_expiry_days": ctk.StringVar(),
        }

        left_fields = [
            ("Pharmacy Name *", "pharmacy_name"),
            ("Pharmacy Address *", "pharmacy_address"),
            ("Phone Number *", "pharmacy_phone"),
            ("Email Address", "pharmacy_email"),
            ("GSTIN / License No.", "gst_number"),
            ("Invoice Header Title *", "invoice_header"),
            ("Invoice Footer Message", "invoice_footer"),
        ]
        r = 1
        for label, key in left_fields:
            ctk.CTkLabel(shop_card, text=label, font=ctk.CTkFont(size=12, weight="bold")).grid(
                row=r, column=0, sticky="w", padx=18, pady=(4, 1)
            )
            ctk.CTkEntry(shop_card, textvariable=self.vars[key], height=34, corner_radius=8).grid(
                row=r + 1, column=0, sticky="ew", padx=18, pady=(0, 6)
            )
            r += 2

        # Right Column: Tax, Thresholds & Backup/Restore
        right_col = ctk.CTkFrame(self, fg_color="transparent")
        right_col.grid(row=1, column=1, sticky="nsew", padx=(8, 0), pady=(0, 12))
        right_col.grid_columnconfigure(0, weight=1)

        tax_card = ctk.CTkFrame(
            right_col, fg_color=COLORS["bg_card"], corner_radius=14, border_width=1, border_color=COLORS["border"]
        )
        tax_card.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        tax_card.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(
            tax_card,
            text="Billing Defaults & Stock Alert Thresholds",
            font=ctk.CTkFont(family=FONT_FAMILY, size=16, weight="bold"),
            text_color=COLORS["teal_dark"],
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=18, pady=(16, 10))

        for idx, (label, key) in enumerate([
            ("Currency Symbol", "currency_symbol"),
            ("Default GST (%)", "default_gst_percent"),
            ("Low-Stock Alert Threshold", "low_stock_threshold"),
            ("Near-Expiry Alert Window (Days)", "near_expiry_days"),
        ]):
            row_i, col_i = divmod(idx, 2)
            box = ctk.CTkFrame(tax_card, fg_color="transparent")
            box.grid(row=row_i + 1, column=col_i, sticky="ew", padx=14, pady=6)
            ctk.CTkLabel(box, text=label, font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w")
            ctk.CTkEntry(box, textvariable=self.vars[key], height=34, corner_radius=8).pack(fill="x", pady=(2, 0))

        ctk.CTkButton(
            tax_card,
            text="Save All Shop Settings",
            height=40,
            corner_radius=10,
            fg_color=COLORS["teal_primary"],
            hover_color=COLORS["teal_dark"],
            font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
            command=self._save_settings,
        ).grid(row=3, column=0, columnspan=2, sticky="ew", padx=18, pady=16)

        # Database Backup & Restore Card
        backup_card = ctk.CTkFrame(
            right_col, fg_color=COLORS["bg_card"], corner_radius=14, border_width=1, border_color=COLORS["border"]
        )
        backup_card.grid(row=1, column=0, sticky="ew")
        backup_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            backup_card,
            text="Database Backup & Restore",
            font=ctk.CTkFont(family=FONT_FAMILY, size=16, weight="bold"),
            text_color=COLORS["blue_accent"],
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(16, 6))

        ctk.CTkLabel(
            backup_card,
            text=(
                "Create a consistent online backup of your SQLite pharmacy database, or restore "
                "from a verified backup file. A safety snapshot is automatically saved before restoring."
            ),
            font=ctk.CTkFont(size=12),
            text_color=COLORS["text_muted"],
            wraplength=420,
            justify="left",
        ).grid(row=1, column=0, sticky="w", padx=18, pady=(0, 12))

        self.db_path_lbl = ctk.CTkLabel(
            backup_card,
            text="",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_muted"],
        )
        self.db_path_lbl.grid(row=2, column=0, sticky="w", padx=18, pady=(0, 12))

        btn_row = ctk.CTkFrame(backup_card, fg_color="transparent")
        btn_row.grid(row=3, column=0, sticky="ew", padx=18, pady=(0, 18))
        btn_row.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(
            btn_row,
            text="Backup Database Now",
            height=40,
            corner_radius=10,
            fg_color=COLORS["blue_accent"],
            hover_color="#1D4ED8",
            font=ctk.CTkFont(weight="bold"),
            command=self._backup_db,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))

        ctk.CTkButton(
            btn_row,
            text="Restore from Backup",
            height=40,
            corner_radius=10,
            fg_color=COLORS["warning"],
            hover_color="#B45309",
            font=ctk.CTkFont(weight="bold"),
            command=self._restore_db,
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0))

    def refresh(self) -> None:
        s = self.app.settings_service.get_settings()
        for k, var in self.vars.items():
            var.set(str(s.get(k, "")))
        self.db_path_lbl.configure(text=f"Active Database: {self.app.db.db_path}")

    def _save_settings(self) -> None:
        payload = {k: var.get() for k, var in self.vars.items()}
        try:
            updated = self.app.settings_service.update_settings(payload)
            self.app.update_shop_header(updated["pharmacy_name"])
            self.app.refresh_all_views()
            self.app.toast.show("Settings saved successfully.", "success")
        except Exception as exc:
            self.app.toast.show(str(exc), "error")

    def _backup_db(self) -> None:
        default_name = f"pharmacy_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
        dest = filedialog.asksaveasfilename(
            title="Save Database Backup",
            defaultextension=".db",
            initialfile=default_name,
            filetypes=[("SQLite Database", "*.db"), ("All Files", "*.*")],
        )
        if not dest:
            return
        try:
            saved_path = create_database_backup(self.app.db, dest)
            self.app.toast.show(f"Database backup saved to {saved_path.name}", "success")
        except Exception as exc:
            self.app.toast.show(f"Backup failed: {exc}", "error")

    def _restore_db(self) -> None:
        src = filedialog.askopenfilename(
            title="Select Database Backup to Restore",
            filetypes=[("SQLite Database", "*.db"), ("All Files", "*.*")],
        )
        if not src:
            return
        if not ConfirmDialog(
            self,
            "Confirm Database Restore",
            "Restoring will replace all current records with the selected backup.\n"
            "An automatic safety copy of your current database will be created first.\n\nProceed?",
            danger=True,
        ).result:
            return
        try:
            safety = restore_database_backup(self.app.db, src)
            self.app.refresh_all_views()
            s = self.app.settings_service.get_settings()
            self.app.update_shop_header(s.get("pharmacy_name", "MedCare Plus Pharmacy"))
            self.app.toast.show(f"Database restored! Safety snapshot saved as {safety.name}", "success")
        except Exception as exc:
            self.app.toast.show(f"Restore failed: {exc}", "error")
