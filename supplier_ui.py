"""
Supplier Management, Linked Medicines, and Supplier Purchase History UI.
"""

from __future__ import annotations

from typing import Any

import customtkinter as ctk

from frontend.components import COLORS, FONT_FAMILY, ConfirmDialog, DataTable
from utils.helpers import format_currency


class SupplierFormModal(ctk.CTkToplevel):
    """Modal dialog to create or update a wholesale supplier."""

    def __init__(self, master: Any, app: Any, supplier: dict[str, Any] | None, on_saved: Any) -> None:
        super().__init__(master)
        self.app = app
        self.supplier = supplier
        self.on_saved = on_saved
        is_edit = supplier is not None

        self.title("Edit Supplier" if is_edit else "Add New Supplier")
        self.geometry("460x430")
        self.resizable(False, False)
        self.configure(fg_color=COLORS["bg_card"])
        self.transient(master.winfo_toplevel())
        self.grab_set()

        ctk.CTkLabel(
            self,
            text="Update Supplier Details" if is_edit else "Register New Supplier",
            font=ctk.CTkFont(family=FONT_FAMILY, size=17, weight="bold"),
            text_color=COLORS["teal_dark"],
        ).pack(anchor="w", padx=20, pady=(18, 10))

        self.s_name_var = ctk.StringVar(value=supplier["supplier_name"] if is_edit else "")
        self.comp_var = ctk.StringVar(value=supplier["company_name"] if is_edit else "")
        self.phone_var = ctk.StringVar(value=supplier["contact_number"] if is_edit else "")
        self.email_var = ctk.StringVar(value=supplier["email"] if is_edit else "")
        self.addr_var = ctk.StringVar(value=supplier["address"] if is_edit else "")

        for label, var in [
            ("Contact Person Name *", self.s_name_var),
            ("Company Name *", self.comp_var),
            ("Contact Number *", self.phone_var),
            ("Email Address", self.email_var),
            ("Address", self.addr_var),
        ]:
            ctk.CTkLabel(self, text=label, font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", padx=20, pady=(4, 1))
            ctk.CTkEntry(self, textvariable=var, height=34, corner_radius=8).pack(fill="x", padx=20)

        self.err_lbl = ctk.CTkLabel(self, text="", text_color=COLORS["danger"], font=ctk.CTkFont(size=11))
        self.err_lbl.pack(anchor="w", padx=20, pady=(6, 0))

        btns = ctk.CTkFrame(self, fg_color="transparent")
        btns.pack(fill="x", padx=20, pady=12)
        ctk.CTkButton(
            btns, text="Cancel", width=100, fg_color="#E2E8F0", text_color=COLORS["text_dark"],
            hover_color="#CBD5E1", command=self.destroy,
        ).pack(side="right", padx=(8, 0))
        ctk.CTkButton(
            btns, text="Save Supplier", width=140, fg_color=COLORS["teal_primary"],
            hover_color=COLORS["teal_dark"], command=self._save,
        ).pack(side="right")

    def _save(self) -> None:
        payload = {
            "supplier_name": self.s_name_var.get(),
            "company_name": self.comp_var.get(),
            "contact_number": self.phone_var.get(),
            "email": self.email_var.get(),
            "address": self.addr_var.get(),
        }
        try:
            if self.supplier is None:
                self.app.supplier_service.create_supplier(payload)
            else:
                self.app.supplier_service.update_supplier(self.supplier["supplier_id"], payload)
            if self.on_saved:
                self.on_saved()
            self.destroy()
        except Exception as exc:
            self.err_lbl.configure(text=str(exc))


class SupplierView(ctk.CTkFrame):
    """Supplier CRUD directory with purchase history and linked medicines inspector."""

    def __init__(self, master: Any, app: Any) -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=2)
        self._build_ui()

    def _build_ui(self) -> None:
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        hdr.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            hdr,
            text="Supplier Management",
            font=ctk.CTkFont(family=FONT_FAMILY, size=22, weight="bold"),
            text_color=COLORS["text_dark"],
        ).grid(row=0, column=0, sticky="w")

        btns = ctk.CTkFrame(hdr, fg_color="transparent")
        btns.grid(row=0, column=1, sticky="e")
        for txt, fg, hov, cmd in [
            ("+ Add Supplier", COLORS["teal_primary"], COLORS["teal_dark"], self._open_add),
            ("Edit Selected", COLORS["blue_accent"], "#1D4ED8", self._open_edit),
            ("Delete", COLORS["danger"], "#B91C1C", self._delete_selected),
        ]:
            ctk.CTkButton(
                btns, text=txt, height=36, corner_radius=9, fg_color=fg, hover_color=hov,
                font=ctk.CTkFont(size=12, weight="bold"), command=cmd,
            ).pack(side="left", padx=(8, 0))

        # Left Directory
        left = ctk.CTkFrame(
            self, fg_color=COLORS["bg_card"], corner_radius=14, border_width=1, border_color=COLORS["border"]
        )
        left.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        left.grid_rowconfigure(1, weight=1)
        left.grid_columnconfigure(0, weight=1)

        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._load_suppliers())
        ctk.CTkEntry(
            left,
            textvariable=self.search_var,
            placeholder_text="Search suppliers by company, contact person, or phone...",
            height=36,
            corner_radius=8,
        ).grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 8))

        self.table = DataTable(
            left,
            columns=[
                ("supplier_id", "ID", 45, "center"),
                ("company_name", "Company Name", 170, "w"),
                ("supplier_name", "Contact Person", 125, "w"),
                ("contact_number", "Phone", 100, "w"),
                ("purchase_count", "Orders", 55, "center"),
                ("total_purchased_fmt", "Total Purchased", 105, "e"),
            ],
            height=15,
            on_select=self._on_select,
            on_double_click=lambda _r: self._open_edit(),
        )
        self.table.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))

        # Right Details TabView (Purchase History + Linked Medicines)
        right = ctk.CTkFrame(
            self, fg_color=COLORS["bg_card"], corner_radius=14, border_width=1, border_color=COLORS["border"]
        )
        right.grid(row=1, column=1, sticky="nsew", padx=(8, 0))
        right.grid_rowconfigure(1, weight=1)
        right.grid_columnconfigure(0, weight=1)

        self.detail_hdr = ctk.CTkLabel(
            right,
            text="Select a supplier to inspect purchases & medicines",
            font=ctk.CTkFont(family=FONT_FAMILY, size=14, weight="bold"),
            text_color=COLORS["teal_dark"],
        )
        self.detail_hdr.grid(row=0, column=0, sticky="w", padx=16, pady=(14, 6))

        tabs = ctk.CTkTabview(right, fg_color="transparent", segmented_button_selected_color=COLORS["teal_primary"])
        tabs.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        tab_pur = tabs.add("Purchase History")
        tab_med = tabs.add("Linked Medicines")

        tab_pur.grid_rowconfigure(0, weight=1)
        tab_pur.grid_columnconfigure(0, weight=1)
        self.pur_table = DataTable(
            tab_pur,
            columns=[
                ("invoice_number", "Invoice No.", 115, "w"),
                ("purchase_date", "Date", 90, "center"),
                ("item_count", "Items", 55, "center"),
                ("total_fmt", "Amount", 90, "e"),
            ],
            height=12,
        )
        self.pur_table.grid(row=0, column=0, sticky="nsew")

        tab_med.grid_rowconfigure(0, weight=1)
        tab_med.grid_columnconfigure(0, weight=1)
        self.med_table = DataTable(
            tab_med,
            columns=[
                ("medicine_code", "Code", 80, "w"),
                ("medicine_name", "Medicine", 160, "w"),
                ("total_stock", "Stock", 65, "e"),
            ],
            height=12,
        )
        self.med_table.grid(row=0, column=0, sticky="nsew")

    def refresh(self) -> None:
        self._load_suppliers()

    def _load_suppliers(self) -> None:
        sym = self.app.settings_service.get_settings().get("currency_symbol", "₹")
        rows = self.app.supplier_service.list_suppliers(self.search_var.get())
        formatted = [{**r, "total_purchased_fmt": format_currency(r["total_purchased"], sym)} for r in rows]
        self.table.set_rows(formatted)

    def _on_select(self, row: dict[str, Any] | None) -> None:
        if not row:
            return
        sym = self.app.settings_service.get_settings().get("currency_symbol", "₹")
        self.detail_hdr.configure(text=f"{row['company_name']} ({row['supplier_name']})")
        purchases = self.app.supplier_service.get_supplier_purchases(row["supplier_id"])
        self.pur_table.set_rows([{**p, "total_fmt": format_currency(p["total_amount"], sym)} for p in purchases])
        meds = self.app.supplier_service.get_supplier_medicines(row["supplier_id"])
        self.med_table.set_rows(meds)

    def _open_add(self) -> None:
        SupplierFormModal(self, self.app, None, self._after_change)

    def _open_edit(self) -> None:
        sel = self.table.get_selected()
        if not sel:
            self.app.toast.show("Select a supplier to edit.", "warning")
            return
        SupplierFormModal(self, self.app, sel, self._after_change)

    def _delete_selected(self) -> None:
        sel = self.table.get_selected()
        if not sel:
            self.app.toast.show("Select a supplier to delete.", "warning")
            return
        if not ConfirmDialog(self, "Delete Supplier", f"Delete supplier '{sel['company_name']}'?", danger=True).result:
            return
        try:
            self.app.supplier_service.delete_supplier(sel["supplier_id"])
            self._after_change()
            self.app.toast.show("Supplier deleted.", "info")
        except Exception as exc:
            self.app.toast.show(str(exc), "error")

    def _after_change(self) -> None:
        self.app.refresh_all_views()
        self.app.toast.show("Supplier records updated.", "success")
