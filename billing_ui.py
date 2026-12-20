"""
Professional Pharmacy Point-of-Sale (POS) Billing Interface.
Supports fast medicine search, batch FEFO display, expired-stock blocking,
interactive cart, customer selection, GST/discount calculation, and PDF invoicing.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import customtkinter as ctk

from frontend.components import COLORS, FONT_FAMILY, ConfirmDialog, DataTable
from utils.helpers import INVOICES_PDF_DIR, format_currency, open_file_or_print
from utils.invoice_generator import generate_invoice_pdf


class QuickCustomerModal(ctk.CTkToplevel):
    """Lightweight modal to register a new customer directly from the POS screen."""

    def __init__(self, master: Any, customer_service: Any, on_created: Any) -> None:
        super().__init__(master)
        self.customer_service = customer_service
        self.on_created = on_created
        self.title("Quick Add Customer")
        self.geometry("420x340")
        self.resizable(False, False)
        self.configure(fg_color=COLORS["bg_card"])
        self.transient(master.winfo_toplevel())
        self.grab_set()

        ctk.CTkLabel(
            self,
            text="New Customer Profile",
            font=ctk.CTkFont(family=FONT_FAMILY, size=16, weight="bold"),
            text_color=COLORS["teal_dark"],
        ).pack(anchor="w", padx=20, pady=(16, 10))

        self.name_var = ctk.StringVar()
        self.phone_var = ctk.StringVar()
        self.email_var = ctk.StringVar()
        self.addr_var = ctk.StringVar()

        for label, var in [
            ("Customer Name *", self.name_var),
            ("Phone Number *", self.phone_var),
            ("Email Address", self.email_var),
            ("Address", self.addr_var),
        ]:
            ctk.CTkLabel(self, text=label, font=ctk.CTkFont(family=FONT_FAMILY, size=12, weight="bold")).pack(
                anchor="w", padx=20, pady=(4, 2)
            )
            ctk.CTkEntry(self, textvariable=var, height=34, corner_radius=8).pack(fill="x", padx=20)

        self.err_lbl = ctk.CTkLabel(self, text="", text_color=COLORS["danger"], font=ctk.CTkFont(size=11))
        self.err_lbl.pack(anchor="w", padx=20, pady=(6, 0))

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=20, pady=14)
        ctk.CTkButton(
            btn_row, text="Cancel", width=95, fg_color="#E2E8F0", text_color=COLORS["text_dark"],
            hover_color="#CBD5E1", command=self.destroy,
        ).pack(side="right", padx=(8, 0))
        ctk.CTkButton(
            btn_row, text="Save Customer", width=130, fg_color=COLORS["teal_primary"],
            hover_color=COLORS["teal_dark"], command=self._save,
        ).pack(side="right")

    def _save(self) -> None:
        try:
            cid = self.customer_service.create_customer(
                {
                    "customer_name": self.name_var.get(),
                    "phone_number": self.phone_var.get(),
                    "email": self.email_var.get(),
                    "address": self.addr_var.get(),
                }
            )
            self.on_created(cid)
            self.destroy()
        except Exception as exc:
            self.err_lbl.configure(text=str(exc))


class BillingView(ctk.CTkFrame):
    """Split-pane POS billing screen with live search, cart, and checkout summary."""

    def __init__(self, master: Any, app: Any) -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.cart: list[dict[str, Any]] = []
        self.customers_map: dict[str, dict[str, Any]] = {}
        self.last_generated_pdf: Path | None = None
        self._clock_after_id: str | None = None

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=11)
        self.grid_columnconfigure(1, weight=10)

        self._build_ui()
        self._tick_clock()

    def _build_ui(self) -> None:
        # Top Header Bar
        hdr = ctk.CTkFrame(
            self,
            fg_color=COLORS["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
        )
        hdr.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        hdr.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            hdr,
            text="Point of Sale (POS) Billing",
            font=ctk.CTkFont(family=FONT_FAMILY, size=20, weight="bold"),
            text_color=COLORS["text_dark"],
        ).grid(row=0, column=0, padx=16, pady=12, sticky="w")

        meta_box = ctk.CTkFrame(hdr, fg_color="transparent")
        meta_box.grid(row=0, column=1, padx=16, pady=10, sticky="e")

        self.invoice_badge = ctk.CTkLabel(
            meta_box,
            text="Invoice: INV-2026-0001",
            font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
            fg_color=COLORS["teal_soft"],
            text_color=COLORS["teal_dark"],
            corner_radius=8,
            padx=12,
            pady=5,
        )
        self.invoice_badge.pack(side="left", padx=(0, 10))

        self.clock_lbl = ctk.CTkLabel(
            meta_box,
            text="",
            font=ctk.CTkFont(family=FONT_FAMILY, size=12, weight="bold"),
            text_color=COLORS["text_muted"],
        )
        self.clock_lbl.pack(side="left")

        # LEFT PANE: Medicine Search & Batch Catalog
        left_card = ctk.CTkFrame(
            self,
            fg_color=COLORS["bg_card"],
            corner_radius=14,
            border_width=1,
            border_color=COLORS["border"],
        )
        left_card.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        left_card.grid_rowconfigure(2, weight=1)
        left_card.grid_columnconfigure(0, weight=1)

        search_row = ctk.CTkFrame(left_card, fg_color="transparent")
        search_row.grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 8))
        search_row.grid_columnconfigure(0, weight=1)

        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._refresh_catalog())
        self.search_entry = ctk.CTkEntry(
            search_row,
            textvariable=self.search_var,
            placeholder_text="Search medicine by name, ID, generic name, batch, or barcode...",
            height=38,
            corner_radius=10,
        )
        self.search_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        self.add_qty_var = ctk.StringVar(value="1")
        ctk.CTkLabel(search_row, text="Qty:", font=ctk.CTkFont(size=12, weight="bold")).grid(
            row=0, column=1, padx=(0, 4)
        )
        ctk.CTkEntry(search_row, textvariable=self.add_qty_var, width=54, height=38, corner_radius=8).grid(
            row=0, column=2, padx=(0, 8)
        )
        ctk.CTkButton(
            search_row,
            text="+ Add to Cart",
            height=38,
            corner_radius=10,
            fg_color=COLORS["teal_primary"],
            hover_color=COLORS["teal_dark"],
            font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
            command=self._add_selected_to_cart,
        ).grid(row=0, column=3)

        ctk.CTkLabel(
            left_card,
            text="Tip: Double-click any valid batch row to add 1 unit directly. Expired batches are blocked.",
            font=ctk.CTkFont(family=FONT_FAMILY, size=11),
            text_color=COLORS["text_muted"],
        ).grid(row=1, column=0, sticky="w", padx=16, pady=(0, 6))

        self.catalog_table = DataTable(
            left_card,
            columns=[
                ("medicine_code", "Code", 75, "w"),
                ("medicine_name", "Medicine Name", 175, "w"),
                ("batch_number", "Batch", 85, "center"),
                ("expiry_date", "Expiry", 88, "center"),
                ("quantity_in_stock", "Stock", 55, "e"),
                ("price_fmt", "Price", 78, "e"),
            ],
            height=16,
            on_double_click=lambda row: self._add_batch_row(row, qty=1),
        )
        self.catalog_table.grid(row=2, column=0, sticky="nsew", padx=12, pady=(0, 12))

        # RIGHT PANE: Customer, Cart & Payment Checkout
        right_card = ctk.CTkFrame(
            self,
            fg_color=COLORS["bg_card"],
            corner_radius=14,
            border_width=1,
            border_color=COLORS["border"],
        )
        right_card.grid(row=1, column=1, sticky="nsew", padx=(8, 0))
        right_card.grid_rowconfigure(1, weight=1)
        right_card.grid_columnconfigure(0, weight=1)

        # Customer Bar
        cust_box = ctk.CTkFrame(right_card, fg_color=COLORS["row_alt"], corner_radius=10)
        cust_box.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 8))
        cust_box.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            cust_box,
            text="Customer:",
            font=ctk.CTkFont(family=FONT_FAMILY, size=12, weight="bold"),
        ).grid(row=0, column=0, padx=(10, 6), pady=10)

        self.customer_var = ctk.StringVar(value="Walk-in Customer")
        self.customer_combo = ctk.CTkComboBox(
            cust_box,
            variable=self.customer_var,
            values=["Walk-in Customer"],
            height=34,
            state="readonly",
        )
        self.customer_combo.grid(row=0, column=1, sticky="ew", padx=(0, 8), pady=10)

        ctk.CTkButton(
            cust_box,
            text="+ New Customer",
            width=120,
            height=34,
            corner_radius=8,
            fg_color=COLORS["blue_accent"],
            hover_color="#1D4ED8",
            command=self._open_quick_customer,
        ).grid(row=0, column=2, padx=(0, 10), pady=10)

        # Cart Table + Cart Controls
        cart_wrap = ctk.CTkFrame(right_card, fg_color="transparent")
        cart_wrap.grid(row=1, column=0, sticky="nsew", padx=12)
        cart_wrap.grid_rowconfigure(0, weight=1)
        cart_wrap.grid_columnconfigure(0, weight=1)

        self.cart_table = DataTable(
            cart_wrap,
            columns=[
                ("medicine_name", "Medicine", 160, "w"),
                ("batch_number", "Batch", 78, "center"),
                ("unit_price_fmt", "Price", 72, "e"),
                ("quantity", "Qty", 45, "e"),
                ("item_total_fmt", "Total", 82, "e"),
            ],
            height=8,
        )
        self.cart_table.grid(row=0, column=0, sticky="nsew")

        cart_btns = ctk.CTkFrame(cart_wrap, fg_color="transparent")
        cart_btns.grid(row=1, column=0, sticky="ew", pady=(6, 6))
        for txt, cmd, bg, fg in [
            ("− Qty", lambda: self._adjust_selected_qty(-1), "#E2E8F0", COLORS["text_dark"]),
            ("+ Qty", lambda: self._adjust_selected_qty(1), "#E2E8F0", COLORS["text_dark"]),
            ("Set Qty", self._prompt_set_qty, "#DBEAFE", COLORS["blue_accent"]),
            ("Remove Item", self._remove_selected_cart_item, COLORS["danger_soft"], COLORS["danger"]),
        ]:
            ctk.CTkButton(
                cart_btns,
                text=txt,
                width=85,
                height=30,
                corner_radius=8,
                fg_color=bg,
                hover_color="#CBD5E1",
                text_color=fg,
                font=ctk.CTkFont(family=FONT_FAMILY, size=12, weight="bold"),
                command=cmd,
            ).pack(side="left", padx=(0, 6))

        # Financial & Payment Section
        pay_card = ctk.CTkFrame(right_card, fg_color=COLORS["row_alt"], corner_radius=12)
        pay_card.grid(row=2, column=0, sticky="ew", padx=12, pady=(4, 12))
        pay_card.grid_columnconfigure((1, 3), weight=1)

        self.discount_var = ctk.StringVar(value="0")
        self.tax_var = ctk.StringVar(value="12")
        self.payment_method_var = ctk.StringVar(value="Cash")
        self.amount_paid_var = ctk.StringVar(value="0.00")

        for var in (self.discount_var, self.tax_var, self.amount_paid_var):
            var.trace_add("write", lambda *_: self._recalculate_summary())

        ctk.CTkLabel(pay_card, text="Discount %:", font=ctk.CTkFont(size=12, weight="bold")).grid(
            row=0, column=0, sticky="w", padx=(12, 6), pady=(10, 4)
        )
        ctk.CTkEntry(pay_card, textvariable=self.discount_var, width=80, height=32).grid(
            row=0, column=1, sticky="w", pady=(10, 4)
        )

        ctk.CTkLabel(pay_card, text="GST / Tax %:", font=ctk.CTkFont(size=12, weight="bold")).grid(
            row=0, column=2, sticky="w", padx=(12, 6), pady=(10, 4)
        )
        ctk.CTkEntry(pay_card, textvariable=self.tax_var, width=80, height=32).grid(
            row=0, column=3, sticky="w", pady=(10, 4)
        )

        ctk.CTkLabel(pay_card, text="Payment Mode:", font=ctk.CTkFont(size=12, weight="bold")).grid(
            row=1, column=0, sticky="w", padx=(12, 6), pady=4
        )
        self.pay_seg = ctk.CTkSegmentedButton(
            pay_card,
            values=["Cash", "UPI", "Card"],
            variable=self.payment_method_var,
            selected_color=COLORS["teal_primary"],
            selected_hover_color=COLORS["teal_dark"],
            command=lambda _v: self._on_payment_mode_change(),
        )
        self.pay_seg.grid(row=1, column=1, columnspan=3, sticky="ew", padx=(0, 12), pady=4)

        ctk.CTkLabel(pay_card, text="Amount Paid:", font=ctk.CTkFont(size=12, weight="bold")).grid(
            row=2, column=0, sticky="w", padx=(12, 6), pady=4
        )
        self.paid_entry = ctk.CTkEntry(pay_card, textvariable=self.amount_paid_var, width=110, height=32)
        self.paid_entry.grid(row=2, column=1, sticky="w", pady=4)

        self.change_lbl = ctk.CTkLabel(
            pay_card,
            text="Change Due: ₹0.00",
            font=ctk.CTkFont(family=FONT_FAMILY, size=12, weight="bold"),
            text_color=COLORS["blue_accent"],
        )
        self.change_lbl.grid(row=2, column=2, columnspan=2, sticky="e", padx=12, pady=4)

        # Totals Strip
        totals_strip = ctk.CTkFrame(pay_card, fg_color="#FFFFFF", corner_radius=10, border_width=1, border_color=COLORS["border"])
        totals_strip.grid(row=3, column=0, columnspan=4, sticky="ew", padx=12, pady=(8, 8))
        totals_strip.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.sub_lbl = ctk.CTkLabel(totals_strip, text="Subtotal: ₹0.00", font=ctk.CTkFont(size=12))
        self.sub_lbl.grid(row=0, column=0, padx=8, pady=8)
        self.disc_lbl = ctk.CTkLabel(totals_strip, text="Disc: ₹0.00", font=ctk.CTkFont(size=12))
        self.disc_lbl.grid(row=0, column=1, padx=8, pady=8)
        self.tax_lbl = ctk.CTkLabel(totals_strip, text="GST: ₹0.00", font=ctk.CTkFont(size=12))
        self.tax_lbl.grid(row=0, column=2, padx=8, pady=8)
        self.grand_lbl = ctk.CTkLabel(
            totals_strip,
            text="Total: ₹0.00",
            font=ctk.CTkFont(family=FONT_FAMILY, size=15, weight="bold"),
            text_color=COLORS["teal_dark"],
        )
        self.grand_lbl.grid(row=0, column=3, padx=8, pady=8)

        # Action Buttons
        actions = ctk.CTkFrame(pay_card, fg_color="transparent")
        actions.grid(row=4, column=0, columnspan=4, sticky="ew", padx=12, pady=(2, 10))
        actions.grid_columnconfigure(0, weight=2)
        actions.grid_columnconfigure((1, 2), weight=1)

        ctk.CTkButton(
            actions,
            text="Complete Bill & Generate PDF",
            height=42,
            corner_radius=10,
            fg_color=COLORS["teal_primary"],
            hover_color=COLORS["teal_dark"],
            font=ctk.CTkFont(family=FONT_FAMILY, size=14, weight="bold"),
            command=self._complete_sale,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))

        ctk.CTkButton(
            actions,
            text="Print Last PDF",
            height=42,
            corner_radius=10,
            fg_color=COLORS["blue_accent"],
            hover_color="#1D4ED8",
            font=ctk.CTkFont(family=FONT_FAMILY, size=12, weight="bold"),
            command=self._print_last_pdf,
        ).grid(row=0, column=1, sticky="ew", padx=4)

        ctk.CTkButton(
            actions,
            text="Cancel Bill",
            height=42,
            corner_radius=10,
            fg_color="#E2E8F0",
            hover_color="#CBD5E1",
            text_color=COLORS["danger"],
            font=ctk.CTkFont(family=FONT_FAMILY, size=12, weight="bold"),
            command=self._cancel_bill,
        ).grid(row=0, column=2, sticky="ew", padx=(6, 0))

    def _tick_clock(self) -> None:
        self.clock_lbl.configure(text=datetime.now().strftime("%d %b %Y  %I:%M:%S %p"))
        self._clock_after_id = self.after(1000, self._tick_clock)

    def refresh(self) -> None:
        settings = self.app.settings_service.get_settings()
        self.tax_var.set(str(settings.get("default_gst_percent", 12.0)))
        self.invoice_badge.configure(text=f"Invoice: {self.app.billing_service.generate_next_invoice_number()}")
        self._reload_customers()
        self._refresh_catalog()
        self._refresh_cart_table()

    def _reload_customers(self, select_customer_id: int | None = None) -> None:
        customers = self.app.customer_service.list_customers()
        self.customers_map.clear()
        options = ["Walk-in Customer"]
        selected_label = "Walk-in Customer"
        for c in customers:
            label = f"{c['customer_name']} ({c['phone_number']})" if c["phone_number"] else c["customer_name"]
            self.customers_map[label] = c
            options.append(label)
            if select_customer_id and c["customer_id"] == select_customer_id:
                selected_label = label
        self.customer_combo.configure(values=options)
        self.customer_var.set(selected_label)

    def _refresh_catalog(self) -> None:
        sym = self.app.settings_service.get_settings().get("currency_symbol", "₹")
        rows = self.app.billing_service.search_batches_for_pos(self.search_var.get())
        formatted = []
        for r in rows:
            exp_txt = f"{r['expiry_date']} (EXP)" if r["is_expired"] else r["expiry_date"]
            formatted.append(
                {
                    **r,
                    "expiry_date": exp_txt,
                    "raw_expiry_date": r["expiry_date"],
                    "price_fmt": format_currency(r["selling_price"], sym),
                }
            )
        self.catalog_table.set_rows(
            formatted,
            tag_fn=lambda row, idx: "danger" if row["is_expired"] else ("even" if idx % 2 else "odd"),
        )

    def _add_selected_to_cart(self) -> None:
        row = self.catalog_table.get_selected()
        if not row:
            self.app.toast.show("Select a medicine batch from the left list first.", "warning")
            return
        try:
            qty = int(self.add_qty_var.get().strip())
            if qty <= 0:
                raise ValueError
        except ValueError:
            self.app.toast.show("Enter a valid positive quantity.", "error")
            return
        self._add_batch_row(row, qty=qty)

    def _add_batch_row(self, row: dict[str, Any], qty: int = 1) -> None:
        if row.get("is_expired"):
            self.app.toast.show(
                f"Blocked: {row['medicine_name']} (Batch {row['batch_number']}) is EXPIRED and cannot be sold!",
                "error",
            )
            return

        available = int(row["quantity_in_stock"])
        existing = next((c for c in self.cart if c["batch_id"] == row["batch_id"]), None)
        new_qty = (existing["quantity"] if existing else 0) + qty
        if new_qty > available:
            self.app.toast.show(
                f"Insufficient stock for {row['medicine_name']} ({row['batch_number']}): only {available} available.",
                "error",
            )
            return

        if existing:
            existing["quantity"] = new_qty
            existing["item_total"] = round(existing["unit_price"] * new_qty, 2)
        else:
            unit_price = round(float(row["selling_price"]), 2)
            self.cart.append(
                {
                    "medicine_id": row["medicine_id"],
                    "batch_id": row["batch_id"],
                    "medicine_name": row["medicine_name"],
                    "batch_number": row["batch_number"],
                    "unit_price": unit_price,
                    "available_stock": available,
                    "quantity": qty,
                    "item_total": round(unit_price * qty, 2),
                }
            )
        self._refresh_cart_table(auto_fill_paid=True)

    def _refresh_cart_table(self, auto_fill_paid: bool = False) -> None:
        sym = self.app.settings_service.get_settings().get("currency_symbol", "₹")
        rows = [
            {
                **c,
                "unit_price_fmt": format_currency(c["unit_price"], sym),
                "item_total_fmt": format_currency(c["item_total"], sym),
            }
            for c in self.cart
        ]
        self.cart_table.set_rows(rows)
        totals = self._compute_live_totals()
        if auto_fill_paid or self.payment_method_var.get() in ("UPI", "Card"):
            self.amount_paid_var.set(f"{totals['grand_total']:.2f}")
        self._recalculate_summary()

    def _compute_live_totals(self) -> dict[str, float]:
        try:
            disc = float(self.discount_var.get() or 0.0)
        except ValueError:
            disc = 0.0
        try:
            tax = float(self.tax_var.get() or 0.0)
        except ValueError:
            tax = 0.0
        return self.app.billing_service.calculate_totals(self.cart, disc, tax)

    def _on_payment_mode_change(self) -> None:
        totals = self._compute_live_totals()
        if self.payment_method_var.get() in ("UPI", "Card"):
            self.amount_paid_var.set(f"{totals['grand_total']:.2f}")
        self._recalculate_summary()

    def _recalculate_summary(self) -> None:
        sym = self.app.settings_service.get_settings().get("currency_symbol", "₹")
        totals = self._compute_live_totals()
        self.sub_lbl.configure(text=f"Subtotal: {format_currency(totals['subtotal'], sym)}")
        self.disc_lbl.configure(text=f"Disc: -{format_currency(totals['discount_amount'], sym)}")
        self.tax_lbl.configure(text=f"GST: {format_currency(totals['tax_amount'], sym)}")
        self.grand_lbl.configure(text=f"Total: {format_currency(totals['grand_total'], sym)}")

        try:
            paid = float(self.amount_paid_var.get() or 0.0)
        except ValueError:
            paid = 0.0
        change = max(0.0, round(paid - totals["grand_total"], 2))
        self.change_lbl.configure(text=f"Change Due: {format_currency(change, sym)}")

    def _adjust_selected_qty(self, delta: int) -> None:
        sel = self.cart_table.get_selected()
        if not sel:
            self.app.toast.show("Select an item in the cart first.", "warning")
            return
        item = next((c for c in self.cart if c["batch_id"] == sel["batch_id"]), None)
        if not item:
            return
        new_qty = item["quantity"] + delta
        if new_qty <= 0:
            self.cart.remove(item)
        elif new_qty > item["available_stock"]:
            self.app.toast.show(f"Only {item['available_stock']} units available in this batch.", "error")
            return
        else:
            item["quantity"] = new_qty
            item["item_total"] = round(item["unit_price"] * new_qty, 2)
        self._refresh_cart_table(auto_fill_paid=True)

    def _prompt_set_qty(self) -> None:
        sel = self.cart_table.get_selected()
        if not sel:
            self.app.toast.show("Select a cart item to update quantity.", "warning")
            return
        dialog = ctk.CTkInputDialog(
            text=f"Enter quantity for {sel['medicine_name']} (Max {sel['available_stock']}):",
            title="Update Quantity",
        )
        val = dialog.get_input()
        if val is None:
            return
        try:
            qty = int(val.strip())
            if qty <= 0 or qty > sel["available_stock"]:
                raise ValueError
        except ValueError:
            self.app.toast.show(f"Quantity must be between 1 and {sel['available_stock']}.", "error")
            return
        item = next((c for c in self.cart if c["batch_id"] == sel["batch_id"]), None)
        if item:
            item["quantity"] = qty
            item["item_total"] = round(item["unit_price"] * qty, 2)
            self._refresh_cart_table(auto_fill_paid=True)

    def _remove_selected_cart_item(self) -> None:
        sel = self.cart_table.get_selected()
        if not sel:
            self.app.toast.show("Select a cart item to remove.", "warning")
            return
        self.cart = [c for c in self.cart if c["batch_id"] != sel["batch_id"]]
        self._refresh_cart_table(auto_fill_paid=True)

    def _open_quick_customer(self) -> None:
        QuickCustomerModal(self, self.app.customer_service, lambda cid: self._reload_customers(cid))

    def _cancel_bill(self) -> None:
        if not self.cart:
            return
        dlg = ConfirmDialog(self, "Cancel Current Bill", "Clear all items from the current billing cart?", danger=True)
        if dlg.result:
            self.cart.clear()
            self.discount_var.set("0")
            self.amount_paid_var.set("0.00")
            self._refresh_cart_table()
            self.app.toast.show("Bill cancelled and cart cleared.", "info")

    def _complete_sale(self) -> None:
        if not self.cart:
            self.app.toast.show("Cart is empty. Add medicines before billing.", "warning")
            return

        cust_label = self.customer_var.get()
        cust_obj = self.customers_map.get(cust_label)
        customer_id = cust_obj["customer_id"] if cust_obj else None
        customer_name = cust_obj["customer_name"] if cust_obj else "Walk-in Customer"
        customer_phone = cust_obj["phone_number"] if cust_obj else ""

        try:
            disc = float(self.discount_var.get() or 0.0)
            tax = float(self.tax_var.get() or 0.0)
            paid = float(self.amount_paid_var.get() or 0.0)
            result = self.app.billing_service.create_sale(
                items=self.cart,
                customer_id=customer_id,
                customer_name=customer_name,
                customer_phone=customer_phone,
                discount_percent=disc,
                tax_percent=tax,
                payment_method=self.payment_method_var.get(),
                amount_paid=paid,
            )
            settings = self.app.settings_service.get_settings()
            sale = result["sale"]
            items = result["items"]
            pdf_path = INVOICES_PDF_DIR / f"{sale['invoice_number']}.pdf"
            generate_invoice_pdf(sale, items, settings, pdf_path)
            self.last_generated_pdf = pdf_path

            # Clear cart & refresh catalog/invoice number
            self.cart.clear()
            self.discount_var.set("0")
            self.amount_paid_var.set("0.00")
            self.refresh()
            self.app.refresh_all_views(except_key="billing")

            sym = settings.get("currency_symbol", "₹")
            self.app.toast.show(
                f"Bill {sale['invoice_number']} completed! Total: {format_currency(sale['grand_total'], sym)}. PDF saved.",
                "success",
            )
            if ConfirmDialog(
                self,
                "Invoice Generated",
                f"Invoice {sale['invoice_number']} saved to:\n{pdf_path}\n\nOpen the PDF invoice now?",
            ).result:
                open_file_or_print(pdf_path, print_file=False)
        except Exception as exc:
            self.app.toast.show(str(exc), "error")

    def _print_last_pdf(self) -> None:
        if not self.last_generated_pdf or not self.last_generated_pdf.exists():
            self.app.toast.show("Complete a bill first to print its PDF invoice.", "warning")
            return
        try:
            open_file_or_print(self.last_generated_pdf, print_file=True)
            self.app.toast.show("Sent invoice PDF to system printer.", "success")
        except Exception as exc:
            self.app.toast.show(f"Could not print directly ({exc}); opening PDF instead.", "warning")
            open_file_or_print(self.last_generated_pdf, print_file=False)
