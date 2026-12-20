"""
Purchase Order and Stock Replenishment UI.
Supports multi-item supplier purchase invoices, batch creation/incrementing,
purchase history search, and purchase report export.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

import customtkinter as ctk

from frontend.components import COLORS, FONT_FAMILY, DataTable
from utils.helpers import REPORTS_PDF_DIR, format_currency, open_file_or_print, today_str
from utils.invoice_generator import generate_report_pdf


class PurchaseView(ctk.CTkFrame):
    """Purchase invoicing and purchase history module."""

    def __init__(self, master: Any, app: Any) -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.purchase_items: list[dict[str, Any]] = []
        self.suppliers_map: dict[str, int] = {}
        self.medicines_map: dict[str, dict[str, Any]] = {}

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self._build_ui()

    def _build_ui(self) -> None:
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        ctk.CTkLabel(
            hdr,
            text="Purchase & Stock Management",
            font=ctk.CTkFont(family=FONT_FAMILY, size=22, weight="bold"),
            text_color=COLORS["text_dark"],
        ).pack(side="left")

        self.tabs = ctk.CTkTabview(
            self,
            fg_color="transparent",
            segmented_button_selected_color=COLORS["teal_primary"],
            segmented_button_selected_hover_color=COLORS["teal_dark"],
        )
        self.tabs.grid(row=1, column=0, sticky="nsew")
        tab_new = self.tabs.add("New Purchase Invoice")
        tab_hist = self.tabs.add("Purchase History & Reports")

        self._build_new_purchase_tab(tab_new)
        self._build_history_tab(tab_hist)

    def _build_new_purchase_tab(self, parent: ctk.CTkFrame) -> None:
        parent.grid_rowconfigure(2, weight=1)
        parent.grid_columnconfigure(0, weight=1)

        # Invoice Header Card
        top_card = ctk.CTkFrame(
            parent, fg_color=COLORS["bg_card"], corner_radius=12, border_width=1, border_color=COLORS["border"]
        )
        top_card.grid(row=0, column=0, sticky="ew", pady=(4, 10))
        top_card.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.inv_var = ctk.StringVar()
        self.sup_var = ctk.StringVar()
        self.p_date_var = ctk.StringVar(value=today_str())
        self.tax_var = ctk.StringVar(value="0.00")
        self.notes_var = ctk.StringVar()

        self.tax_var.trace_add("write", lambda *_: self._update_purchase_totals())

        ctk.CTkLabel(top_card, text="Purchase Invoice No. *", font=ctk.CTkFont(size=12, weight="bold")).grid(
            row=0, column=0, sticky="w", padx=12, pady=(10, 2)
        )
        ctk.CTkEntry(top_card, textvariable=self.inv_var, height=34).grid(
            row=1, column=0, sticky="ew", padx=12, pady=(0, 10)
        )

        ctk.CTkLabel(top_card, text="Supplier *", font=ctk.CTkFont(size=12, weight="bold")).grid(
            row=0, column=1, sticky="w", padx=12, pady=(10, 2)
        )
        self.sup_combo = ctk.CTkComboBox(top_card, variable=self.sup_var, values=[], state="readonly", height=34)
        self.sup_combo.grid(row=1, column=1, sticky="ew", padx=12, pady=(0, 10))

        ctk.CTkLabel(top_card, text="Purchase Date *", font=ctk.CTkFont(size=12, weight="bold")).grid(
            row=0, column=2, sticky="w", padx=12, pady=(10, 2)
        )
        ctk.CTkEntry(top_card, textvariable=self.p_date_var, height=34).grid(
            row=1, column=2, sticky="ew", padx=12, pady=(0, 10)
        )

        ctk.CTkLabel(top_card, text="Notes / Reference", font=ctk.CTkFont(size=12, weight="bold")).grid(
            row=0, column=3, sticky="w", padx=12, pady=(10, 2)
        )
        ctk.CTkEntry(top_card, textvariable=self.notes_var, height=34, placeholder_text="Optional notes...").grid(
            row=1, column=3, sticky="ew", padx=12, pady=(0, 10)
        )

        # Add Medicine Line Card
        item_card = ctk.CTkFrame(
            parent, fg_color=COLORS["bg_card"], corner_radius=12, border_width=1, border_color=COLORS["border"]
        )
        item_card.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        item_card.grid_columnconfigure(0, weight=2)
        item_card.grid_columnconfigure((1, 2, 3, 4, 5, 6), weight=1)

        self.med_var = ctk.StringVar()
        self.batch_var = ctk.StringVar()
        self.mfg_var = ctk.StringVar(value=today_str())
        self.exp_var = ctk.StringVar(value=(date.today() + timedelta(days=365)).strftime("%Y-%m-%d"))
        self.qty_var = ctk.StringVar(value="20")
        self.buy_var = ctk.StringVar(value="0.00")
        self.sell_var = ctk.StringVar(value="0.00")

        ctk.CTkLabel(item_card, text="Medicine *", font=ctk.CTkFont(size=11, weight="bold")).grid(
            row=0, column=0, sticky="w", padx=10, pady=(10, 2)
        )
        self.med_combo = ctk.CTkComboBox(
            item_card, variable=self.med_var, values=[], state="readonly", height=34,
            command=lambda _v: self._on_medicine_selected(),
        )
        self.med_combo.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 10))

        for idx, (lbl, var) in enumerate([
            ("Batch No. *", self.batch_var),
            ("Mfg Date", self.mfg_var),
            ("Expiry Date *", self.exp_var),
            ("Qty *", self.qty_var),
            ("Buy Price *", self.buy_var),
            ("Sell Price", self.sell_var),
        ], start=1):
            ctk.CTkLabel(item_card, text=lbl, font=ctk.CTkFont(size=11, weight="bold")).grid(
                row=0, column=idx, sticky="w", padx=6, pady=(10, 2)
            )
            ctk.CTkEntry(item_card, textvariable=var, height=34).grid(
                row=1, column=idx, sticky="ew", padx=6, pady=(0, 10)
            )

        ctk.CTkButton(
            item_card,
            text="+ Add Item",
            height=34,
            corner_radius=8,
            fg_color=COLORS["blue_accent"],
            hover_color="#1D4ED8",
            font=ctk.CTkFont(weight="bold"),
            command=self._add_item,
        ).grid(row=1, column=7, padx=10, pady=(0, 10))

        # Purchase Items Table
        self.items_table = DataTable(
            parent,
            columns=[
                ("medicine_name", "Medicine Name", 200, "w"),
                ("batch_number", "Batch No.", 100, "center"),
                ("manufacturing_date", "Mfg Date", 95, "center"),
                ("expiry_date", "Expiry Date", 95, "center"),
                ("quantity", "Qty", 65, "e"),
                ("buy_fmt", "Purchase Price", 100, "e"),
                ("sell_fmt", "Selling Price", 100, "e"),
                ("total_fmt", "Line Total", 105, "e"),
            ],
            height=10,
        )
        self.items_table.grid(row=2, column=0, sticky="nsew")

        # Bottom Save & Totals Bar
        bot = ctk.CTkFrame(
            parent, fg_color=COLORS["bg_card"], corner_radius=12, border_width=1, border_color=COLORS["border"]
        )
        bot.grid(row=3, column=0, sticky="ew", pady=(10, 0))

        ctk.CTkButton(
            bot,
            text="Remove Selected Item",
            height=36,
            corner_radius=8,
            fg_color=COLORS["danger_soft"],
            hover_color="#FECACA",
            text_color=COLORS["danger"],
            command=self._remove_item,
        ).pack(side="left", padx=12, pady=10)

        ctk.CTkButton(
            bot,
            text="Save Purchase & Update Stock",
            height=40,
            corner_radius=10,
            fg_color=COLORS["teal_primary"],
            hover_color=COLORS["teal_dark"],
            font=ctk.CTkFont(family=FONT_FAMILY, size=14, weight="bold"),
            command=self._save_purchase,
        ).pack(side="right", padx=12, pady=10)

        self.total_lbl = ctk.CTkLabel(
            bot,
            text="Total Purchase: ₹0.00",
            font=ctk.CTkFont(family=FONT_FAMILY, size=15, weight="bold"),
            text_color=COLORS["teal_dark"],
        )
        self.total_lbl.pack(side="right", padx=14)

        ctk.CTkEntry(bot, textvariable=self.tax_var, width=80, height=34).pack(side="right", padx=(4, 10))
        ctk.CTkLabel(bot, text="Tax/Freight:", font=ctk.CTkFont(size=12, weight="bold")).pack(side="right")

    def _build_history_tab(self, parent: ctk.CTkFrame) -> None:
        parent.grid_rowconfigure(1, weight=3)
        parent.grid_rowconfigure(2, weight=2)
        parent.grid_columnconfigure(0, weight=1)

        flt = ctk.CTkFrame(
            parent, fg_color=COLORS["bg_card"], corner_radius=12, border_width=1, border_color=COLORS["border"]
        )
        flt.grid(row=0, column=0, sticky="ew", pady=(4, 10))
        flt.grid_columnconfigure(0, weight=2)

        self.hist_search_var = ctk.StringVar()
        self.hist_search_var.trace_add("write", lambda *_: self._load_history())
        ctk.CTkEntry(
            flt,
            textvariable=self.hist_search_var,
            placeholder_text="Search purchase invoices by invoice number or supplier...",
            height=36,
        ).grid(row=0, column=0, sticky="ew", padx=12, pady=10)

        ctk.CTkButton(
            flt,
            text="Export Purchase Report PDF",
            height=36,
            corner_radius=8,
            fg_color=COLORS["blue_accent"],
            hover_color="#1D4ED8",
            command=self._export_purchase_pdf,
        ).grid(row=0, column=1, padx=12, pady=10)

        self.hist_table = DataTable(
            parent,
            columns=[
                ("invoice_number", "Invoice No.", 125, "w"),
                ("purchase_date", "Date", 95, "center"),
                ("company_name", "Supplier Company", 190, "w"),
                ("item_count", "Items", 65, "center"),
                ("total_units", "Units", 70, "e"),
                ("total_fmt", "Total Amount", 110, "e"),
                ("notes", "Notes", 200, "w"),
            ],
            height=9,
            on_select=self._on_select_purchase,
        )
        self.hist_table.grid(row=1, column=0, sticky="nsew", pady=(0, 8))

        self.hist_items_table = DataTable(
            parent,
            columns=[
                ("medicine_code", "Code", 85, "w"),
                ("medicine_name", "Medicine Name", 195, "w"),
                ("batch_number", "Batch", 100, "center"),
                ("expiry_date", "Expiry", 95, "center"),
                ("quantity", "Qty", 65, "e"),
                ("buy_fmt", "Unit Cost", 95, "e"),
                ("total_fmt", "Line Total", 105, "e"),
            ],
            height=6,
        )
        self.hist_items_table.grid(row=2, column=0, sticky="nsew")

    def refresh(self) -> None:
        self.inv_var.set(self.app.purchase_service.generate_next_purchase_invoice())

        suppliers = self.app.supplier_service.list_suppliers()
        self.suppliers_map = {s["company_name"]: s["supplier_id"] for s in suppliers}
        sup_names = list(self.suppliers_map.keys())
        self.sup_combo.configure(values=sup_names)
        if sup_names and self.sup_var.get() not in self.suppliers_map:
            self.sup_var.set(sup_names[0])

        meds = self.app.medicine_service.list_medicines()
        self.medicines_map = {f"{m['medicine_name']} ({m['medicine_code']})": m for m in meds}
        med_labels = list(self.medicines_map.keys())
        self.med_combo.configure(values=med_labels)
        if med_labels and self.med_var.get() not in self.medicines_map:
            self.med_var.set(med_labels[0])
            self._on_medicine_selected()

        self._load_history()

    def _on_medicine_selected(self) -> None:
        med = self.medicines_map.get(self.med_var.get())
        if not med:
            return
        self.buy_var.set(f"{float(med['purchase_price']):.2f}")
        self.sell_var.set(f"{float(med['selling_price']):.2f}")

    def _add_item(self) -> None:
        med = self.medicines_map.get(self.med_var.get())
        if not med:
            self.app.toast.show("Select a medicine first.", "warning")
            return
        batch_no = self.batch_var.get().strip().upper()
        if not batch_no:
            self.app.toast.show("Enter a batch number.", "warning")
            return
        try:
            qty = int(self.qty_var.get().strip())
            p_price = float(self.buy_var.get().strip())
            s_price = float(self.sell_var.get().strip())
            if qty <= 0 or p_price <= 0 or s_price <= 0:
                raise ValueError
            datetime.strptime(self.exp_var.get().strip(), "%Y-%m-%d")
            if self.mfg_var.get().strip():
                datetime.strptime(self.mfg_var.get().strip(), "%Y-%m-%d")
        except ValueError:
            self.app.toast.show("Check quantity, prices (>0), and dates (YYYY-MM-DD).", "error")
            return

        line_total = round(qty * p_price, 2)
        self.purchase_items.append(
            {
                "medicine_id": med["medicine_id"],
                "medicine_name": med["medicine_name"],
                "batch_number": batch_no,
                "manufacturing_date": self.mfg_var.get().strip(),
                "expiry_date": self.exp_var.get().strip(),
                "quantity": qty,
                "purchase_price": round(p_price, 2),
                "selling_price": round(s_price, 2),
                "line_total": line_total,
            }
        )
        self.batch_var.set("")
        self._refresh_items_table()

    def _remove_item(self) -> None:
        sel = self.items_table.get_selected()
        if not sel:
            self.app.toast.show("Select an item row to remove.", "warning")
            return
        self.purchase_items = [
            it for it in self.purchase_items
            if not (it["medicine_id"] == sel["medicine_id"] and it["batch_number"] == sel["batch_number"])
        ]
        self._refresh_items_table()

    def _refresh_items_table(self) -> None:
        sym = self.app.settings_service.get_settings().get("currency_symbol", "₹")
        rows = [
            {
                **it,
                "buy_fmt": format_currency(it["purchase_price"], sym),
                "sell_fmt": format_currency(it["selling_price"], sym),
                "total_fmt": format_currency(it["line_total"], sym),
            }
            for it in self.purchase_items
        ]
        self.items_table.set_rows(rows)
        self._update_purchase_totals()

    def _update_purchase_totals(self) -> None:
        sym = self.app.settings_service.get_settings().get("currency_symbol", "₹")
        sub = sum(it["line_total"] for it in self.purchase_items)
        try:
            tax = float(self.tax_var.get() or 0.0)
        except ValueError:
            tax = 0.0
        self.total_lbl.configure(text=f"Total Purchase: {format_currency(sub + max(0.0, tax), sym)}")

    def _save_purchase(self) -> None:
        sup_id = self.suppliers_map.get(self.sup_var.get())
        if not sup_id:
            self.app.toast.show("Select a valid supplier.", "warning")
            return
        try:
            tax = float(self.tax_var.get() or 0.0)
            self.app.purchase_service.create_purchase(
                supplier_id=sup_id,
                purchase_date=self.p_date_var.get(),
                items=self.purchase_items,
                invoice_number=self.inv_var.get(),
                tax_amount=tax,
                notes=self.notes_var.get(),
            )
            self.purchase_items.clear()
            self.notes_var.set("")
            self.tax_var.set("0.00")
            self._refresh_items_table()
            self.app.refresh_all_views()
            self.app.toast.show("Purchase invoice saved and medicine stock updated!", "success")
        except Exception as exc:
            self.app.toast.show(str(exc), "error")

    def _load_history(self) -> None:
        sym = self.app.settings_service.get_settings().get("currency_symbol", "₹")
        rows = self.app.purchase_service.list_purchases(search=self.hist_search_var.get())
        self.hist_table.set_rows(
            [{**r, "total_fmt": format_currency(r["total_amount"], sym)} for r in rows]
        )

    def _on_select_purchase(self, row: dict[str, Any] | None) -> None:
        if not row:
            return
        sym = self.app.settings_service.get_settings().get("currency_symbol", "₹")
        _, items = self.app.purchase_service.get_purchase_details(row["purchase_id"])
        self.hist_items_table.set_rows(
            [
                {
                    **it,
                    "buy_fmt": format_currency(it["purchase_price"], sym),
                    "total_fmt": format_currency(it["total_price"], sym),
                }
                for it in items
            ]
        )

    def _export_purchase_pdf(self) -> None:
        settings = self.app.settings_service.get_settings()
        sym = settings.get("currency_symbol", "₹")
        rep = self.app.report_service.run_report("purchases", "", "", sym)
        out_path = REPORTS_PDF_DIR / f"purchase_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        generate_report_pdf(
            rep["title"], rep["subtitle"], rep["headers"], rep["rows"], rep["summary"], settings, out_path
        )
        self.app.toast.show(f"Purchase report exported to {out_path.name}", "success")
        open_file_or_print(out_path)
