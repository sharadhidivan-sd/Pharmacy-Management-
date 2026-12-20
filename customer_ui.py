"""
Customer Management and Purchase History UI.
"""

from __future__ import annotations

from typing import Any

import customtkinter as ctk

from frontend.components import COLORS, FONT_FAMILY, ConfirmDialog, DataTable
from utils.helpers import format_currency, today_str


class CustomerFormModal(ctk.CTkToplevel):
    """Modal dialog for adding or updating a customer."""

    def __init__(self, master: Any, app: Any, customer: dict[str, Any] | None, on_saved: Any) -> None:
        super().__init__(master)
        self.app = app
        self.customer = customer
        self.on_saved = on_saved
        is_edit = customer is not None

        self.title("Edit Customer" if is_edit else "Add New Customer")
        self.geometry("460x420")
        self.resizable(False, False)
        self.configure(fg_color=COLORS["bg_card"])
        self.transient(master.winfo_toplevel())
        self.grab_set()

        ctk.CTkLabel(
            self,
            text="Update Customer Profile" if is_edit else "Register New Customer",
            font=ctk.CTkFont(family=FONT_FAMILY, size=17, weight="bold"),
            text_color=COLORS["teal_dark"],
        ).pack(anchor="w", padx=20, pady=(18, 10))

        self.name_var = ctk.StringVar(value=customer["customer_name"] if is_edit else "")
        self.phone_var = ctk.StringVar(value=customer["phone_number"] if is_edit else "")
        self.email_var = ctk.StringVar(value=customer["email"] if is_edit else "")
        self.addr_var = ctk.StringVar(value=customer["address"] if is_edit else "")
        self.reg_var = ctk.StringVar(value=customer["registration_date"] if is_edit else today_str())

        for label, var in [
            ("Customer Name *", self.name_var),
            ("Phone Number *", self.phone_var),
            ("Email Address", self.email_var),
            ("Address", self.addr_var),
            ("Registration Date (YYYY-MM-DD)", self.reg_var),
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
            btns, text="Save Customer", width=140, fg_color=COLORS["teal_primary"],
            hover_color=COLORS["teal_dark"], command=self._save,
        ).pack(side="right")

    def _save(self) -> None:
        payload = {
            "customer_name": self.name_var.get(),
            "phone_number": self.phone_var.get(),
            "email": self.email_var.get(),
            "address": self.addr_var.get(),
            "registration_date": self.reg_var.get(),
        }
        try:
            if self.customer is None:
                self.app.customer_service.create_customer(payload)
            else:
                self.app.customer_service.update_customer(self.customer["customer_id"], payload)
            if self.on_saved:
                self.on_saved()
            self.destroy()
        except Exception as exc:
            self.err_lbl.configure(text=str(exc))


class CustomerView(ctk.CTkFrame):
    """Customer directory with live purchase history inspector."""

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
            text="Customer Management",
            font=ctk.CTkFont(family=FONT_FAMILY, size=22, weight="bold"),
            text_color=COLORS["text_dark"],
        ).grid(row=0, column=0, sticky="w")

        btns = ctk.CTkFrame(hdr, fg_color="transparent")
        btns.grid(row=0, column=1, sticky="e")
        for txt, fg, hov, cmd in [
            ("+ Add Customer", COLORS["teal_primary"], COLORS["teal_dark"], self.open_add_dialog),
            ("Edit Selected", COLORS["blue_accent"], "#1D4ED8", self._open_edit_dialog),
            ("Delete", COLORS["danger"], "#B91C1C", self._delete_selected),
        ]:
            ctk.CTkButton(
                btns, text=txt, height=36, corner_radius=9, fg_color=fg, hover_color=hov,
                font=ctk.CTkFont(size=12, weight="bold"), command=cmd,
            ).pack(side="left", padx=(8, 0))

        # Left Customer Directory
        left = ctk.CTkFrame(
            self, fg_color=COLORS["bg_card"], corner_radius=14, border_width=1, border_color=COLORS["border"]
        )
        left.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        left.grid_rowconfigure(1, weight=1)
        left.grid_columnconfigure(0, weight=1)

        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._load_customers())
        ctk.CTkEntry(
            left,
            textvariable=self.search_var,
            placeholder_text="Search customers by name, phone number, or email...",
            height=36,
            corner_radius=8,
        ).grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 8))

        self.table = DataTable(
            left,
            columns=[
                ("customer_id", "ID", 45, "center"),
                ("customer_name", "Customer Name", 150, "w"),
                ("phone_number", "Phone", 105, "w"),
                ("email", "Email", 145, "w"),
                ("total_bills", "Bills", 50, "center"),
                ("total_spent_fmt", "Total Spent", 95, "e"),
                ("registration_date", "Registered", 90, "center"),
            ],
            height=15,
            on_select=self._on_select,
            on_double_click=lambda _r: self._open_edit_dialog(),
        )
        self.table.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))

        # Right Purchase History Panel
        right = ctk.CTkFrame(
            self, fg_color=COLORS["bg_card"], corner_radius=14, border_width=1, border_color=COLORS["border"]
        )
        right.grid(row=1, column=1, sticky="nsew", padx=(8, 0))
        right.grid_rowconfigure(2, weight=1)
        right.grid_columnconfigure(0, weight=1)

        self.history_title = ctk.CTkLabel(
            right,
            text="Customer Purchase History",
            font=ctk.CTkFont(family=FONT_FAMILY, size=16, weight="bold"),
            text_color=COLORS["teal_dark"],
        )
        self.history_title.grid(row=0, column=0, sticky="w", padx=16, pady=(14, 2))

        self.history_sub = ctk.CTkLabel(
            right,
            text="Select a customer to view their past bills and total purchases.",
            font=ctk.CTkFont(family=FONT_FAMILY, size=12),
            text_color=COLORS["text_muted"],
        )
        self.history_sub.grid(row=1, column=0, sticky="w", padx=16, pady=(0, 8))

        self.history_table = DataTable(
            right,
            columns=[
                ("invoice_number", "Invoice No.", 115, "w"),
                ("sale_date", "Date & Time", 130, "center"),
                ("payment_method", "Mode", 65, "center"),
                ("grand_total_fmt", "Total", 85, "e"),
            ],
            height=14,
        )
        self.history_table.grid(row=2, column=0, sticky="nsew", padx=12, pady=(0, 12))

    def refresh(self) -> None:
        self._load_customers()

    def _load_customers(self) -> None:
        sym = self.app.settings_service.get_settings().get("currency_symbol", "₹")
        rows = self.app.customer_service.list_customers(self.search_var.get())
        formatted = [{**r, "total_spent_fmt": format_currency(r["total_spent"], sym)} for r in rows]
        self.table.set_rows(formatted)

    def _on_select(self, row: dict[str, Any] | None) -> None:
        if not row:
            return
        sym = self.app.settings_service.get_settings().get("currency_symbol", "₹")
        self.history_title.configure(text=f"History — {row['customer_name']}")
        self.history_sub.configure(
            text=f"Phone: {row['phone_number']} | Bills: {row['total_bills']} | Total Spent: {format_currency(row['total_spent'], sym)}"
        )
        hist = self.app.customer_service.get_customer_purchase_history(row["customer_id"])
        self.history_table.set_rows([{**h, "grand_total_fmt": format_currency(h["grand_total"], sym)} for h in hist])

    def open_add_dialog(self) -> None:
        CustomerFormModal(self, self.app, None, self._after_change)

    def _open_edit_dialog(self) -> None:
        sel = self.table.get_selected()
        if not sel:
            self.app.toast.show("Select a customer to edit.", "warning")
            return
        CustomerFormModal(self, self.app, sel, self._after_change)

    def _delete_selected(self) -> None:
        sel = self.table.get_selected()
        if not sel:
            self.app.toast.show("Select a customer to delete.", "warning")
            return
        if not ConfirmDialog(
            self, "Delete Customer", f"Delete customer '{sel['customer_name']}'? Past sales invoices will remain preserved.", danger=True
        ).result:
            return
        try:
            self.app.customer_service.delete_customer(sel["customer_id"])
            self._after_change()
            self.app.toast.show("Customer deleted.", "info")
        except Exception as exc:
            self.app.toast.show(str(exc), "error")

    def _after_change(self) -> None:
        self.app.refresh_all_views()
        self.app.toast.show("Customer records updated.", "success")
