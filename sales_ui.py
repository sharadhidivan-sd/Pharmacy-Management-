"""
Sales History and Bill Management UI.
"""

from __future__ import annotations

from typing import Any

import customtkinter as ctk

from frontend.components import COLORS, FONT_FAMILY, DataTable
from utils.helpers import INVOICES_PDF_DIR, format_currency, open_file_or_print
from utils.invoice_generator import generate_invoice_pdf


class SalesHistoryView(ctk.CTkFrame):
    """Search, inspect, reprint, and export past sales invoices."""

    def __init__(self, master: Any, app: Any) -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.selected_sale_id: int | None = None

        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=2)
        self._build_ui()

    def _build_ui(self) -> None:
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        hdr.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            hdr,
            text="Sales History & Bill Management",
            font=ctk.CTkFont(family=FONT_FAMILY, size=22, weight="bold"),
            text_color=COLORS["text_dark"],
        ).grid(row=0, column=0, sticky="w")

        self.summary_pill = ctk.CTkLabel(
            hdr,
            text="0 Bills | Total: ₹0.00",
            font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
            fg_color=COLORS["teal_soft"],
            text_color=COLORS["teal_dark"],
            corner_radius=10,
            padx=14,
            pady=6,
        )
        self.summary_pill.grid(row=0, column=1, sticky="e")

        # Filters Bar
        flt = ctk.CTkFrame(
            self, fg_color=COLORS["bg_card"], corner_radius=12, border_width=1, border_color=COLORS["border"]
        )
        flt.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        flt.grid_columnconfigure(0, weight=2)

        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._load_sales())
        ctk.CTkEntry(
            flt,
            textvariable=self.search_var,
            placeholder_text="Search by invoice number, customer name, or phone...",
            height=36,
        ).grid(row=0, column=0, sticky="ew", padx=(12, 8), pady=10)

        self.mode_var = ctk.StringVar(value="All")
        ctk.CTkComboBox(
            flt,
            variable=self.mode_var,
            values=["All", "Cash", "UPI", "Card"],
            state="readonly",
            width=115,
            height=36,
            command=lambda _v: self._load_sales(),
        ).grid(row=0, column=1, padx=6, pady=10)

        self.from_var = ctk.StringVar()
        self.to_var = ctk.StringVar()
        ctk.CTkEntry(flt, textvariable=self.from_var, placeholder_text="From YYYY-MM-DD", width=130, height=36).grid(
            row=0, column=2, padx=6, pady=10
        )
        ctk.CTkEntry(flt, textvariable=self.to_var, placeholder_text="To YYYY-MM-DD", width=130, height=36).grid(
            row=0, column=3, padx=6, pady=10
        )
        ctk.CTkButton(
            flt, text="Filter", width=80, height=36, corner_radius=8,
            fg_color=COLORS["teal_primary"], hover_color=COLORS["teal_dark"], command=self._load_sales,
        ).grid(row=0, column=4, padx=(6, 6), pady=10)
        ctk.CTkButton(
            flt, text="Reset", width=75, height=36, corner_radius=8,
            fg_color="#E2E8F0", text_color=COLORS["text_dark"], hover_color="#CBD5E1", command=self._reset_filters,
        ).grid(row=0, column=5, padx=(0, 12), pady=10)

        # Left Bills Table
        self.sales_table = DataTable(
            self,
            columns=[
                ("invoice_number", "Invoice No.", 120, "w"),
                ("sale_date", "Date & Time", 135, "center"),
                ("customer_name", "Customer", 145, "w"),
                ("payment_method", "Mode", 65, "center"),
                ("item_count", "Items", 50, "center"),
                ("grand_total_fmt", "Grand Total", 100, "e"),
            ],
            height=15,
            on_select=self._on_select_sale,
        )
        self.sales_table.grid(row=2, column=0, sticky="nsew", padx=(0, 8))

        # Right Invoice Inspector
        right = ctk.CTkFrame(
            self, fg_color=COLORS["bg_card"], corner_radius=14, border_width=1, border_color=COLORS["border"]
        )
        right.grid(row=2, column=1, sticky="nsew", padx=(8, 0))
        right.grid_rowconfigure(2, weight=1)
        right.grid_columnconfigure(0, weight=1)

        self.inv_title = ctk.CTkLabel(
            right,
            text="Invoice Details",
            font=ctk.CTkFont(family=FONT_FAMILY, size=16, weight="bold"),
            text_color=COLORS["teal_dark"],
        )
        self.inv_title.grid(row=0, column=0, sticky="w", padx=16, pady=(14, 2))

        self.inv_meta = ctk.CTkLabel(
            right,
            text="Select a bill from the list to inspect items, reprint, or export PDF.",
            font=ctk.CTkFont(size=12),
            text_color=COLORS["text_muted"],
            justify="left",
        )
        self.inv_meta.grid(row=1, column=0, sticky="w", padx=16, pady=(0, 8))

        self.items_table = DataTable(
            right,
            columns=[
                ("medicine_name", "Medicine", 155, "w"),
                ("batch_number", "Batch", 75, "center"),
                ("quantity", "Qty", 45, "e"),
                ("unit_fmt", "Rate", 70, "e"),
                ("total_fmt", "Total", 80, "e"),
            ],
            height=11,
        )
        self.items_table.grid(row=2, column=0, sticky="nsew", padx=12)

        btn_bar = ctk.CTkFrame(right, fg_color="transparent")
        btn_bar.grid(row=3, column=0, sticky="ew", padx=12, pady=12)
        btn_bar.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(
            btn_bar,
            text="Export & Open PDF",
            height=38,
            corner_radius=9,
            fg_color=COLORS["teal_primary"],
            hover_color=COLORS["teal_dark"],
            font=ctk.CTkFont(weight="bold"),
            command=lambda: self._export_or_print(print_file=False),
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))

        ctk.CTkButton(
            btn_bar,
            text="Reprint Invoice",
            height=38,
            corner_radius=9,
            fg_color=COLORS["blue_accent"],
            hover_color="#1D4ED8",
            font=ctk.CTkFont(weight="bold"),
            command=lambda: self._export_or_print(print_file=True),
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0))

    def refresh(self) -> None:
        self._load_sales()

    def _reset_filters(self) -> None:
        self.search_var.set("")
        self.mode_var.set("All")
        self.from_var.set("")
        self.to_var.set("")
        self._load_sales()

    def _load_sales(self) -> None:
        sym = self.app.settings_service.get_settings().get("currency_symbol", "₹")
        rows = self.app.sales_service.list_sales(
            search=self.search_var.get(),
            payment_method=self.mode_var.get(),
            start_date=self.from_var.get(),
            end_date=self.to_var.get(),
        )
        totals = self.app.sales_service.get_sales_totals(
            search=self.search_var.get(),
            payment_method=self.mode_var.get(),
            start_date=self.from_var.get(),
            end_date=self.to_var.get(),
        )
        self.summary_pill.configure(
            text=f"{totals['bill_count']} Bills  |  Total Sales: {format_currency(totals['total_amount'], sym)}"
        )
        self.sales_table.set_rows(
            [{**r, "grand_total_fmt": format_currency(r["grand_total"], sym)} for r in rows]
        )

    def _on_select_sale(self, row: dict[str, Any] | None) -> None:
        if not row:
            return
        self.selected_sale_id = row["sale_id"]
        sym = self.app.settings_service.get_settings().get("currency_symbol", "₹")
        sale, items = self.app.sales_service.get_sale_details(row["sale_id"])
        self.inv_title.configure(text=f"Invoice {sale['invoice_number']}")
        self.inv_meta.configure(
            text=(
                f"Customer: {sale['customer_name']} ({sale['customer_phone'] or 'N/A'})\n"
                f"Subtotal: {format_currency(sale['subtotal'], sym)} | "
                f"Disc: {format_currency(sale['discount_amount'], sym)} | "
                f"GST: {format_currency(sale['tax_amount'], sym)} | "
                f"Grand Total: {format_currency(sale['grand_total'], sym)}"
            )
        )
        self.items_table.set_rows(
            [
                {
                    **it,
                    "unit_fmt": format_currency(it["unit_price"], sym),
                    "total_fmt": format_currency(it["item_total"], sym),
                }
                for it in items
            ]
        )

    def _export_or_print(self, print_file: bool) -> None:
        if self.selected_sale_id is None:
            self.app.toast.show("Select an invoice from the table first.", "warning")
            return
        sale, items = self.app.sales_service.get_sale_details(self.selected_sale_id)
        settings = self.app.settings_service.get_settings()
        pdf_path = INVOICES_PDF_DIR / f"{sale['invoice_number']}.pdf"
        generate_invoice_pdf(sale, items, settings, pdf_path)
        try:
            open_file_or_print(pdf_path, print_file=print_file)
            msg = "Sent invoice to printer." if print_file else f"Exported and opened {pdf_path.name}"
            self.app.toast.show(msg, "success")
        except Exception as exc:
            self.app.toast.show(f"PDF saved at {pdf_path.name} (Viewer note: {exc})", "info")
