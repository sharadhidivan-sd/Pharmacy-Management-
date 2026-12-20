"""
Main Pharmacy Analytics Dashboard View.
Displays 10 live KPI cards, Quick Action buttons, Matplotlib daily/monthly charts,
recent transactions, top-selling medicines, inventory summary, and live alert panels.
"""

from __future__ import annotations

from typing import Any

import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from frontend.components import COLORS, FONT_FAMILY, DataTable, StatCard
from utils.helpers import format_currency


class DashboardView(ctk.CTkScrollableFrame):
    """Interactive commercial pharmacy dashboard dynamically backed by SQLite."""

    def __init__(self, master: Any, app: Any) -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.grid_columnconfigure(0, weight=1)
        self._daily_canvas: FigureCanvasTkAgg | None = None
        self._monthly_canvas: FigureCanvasTkAgg | None = None

        self._build_ui()

    def _build_ui(self) -> None:
        # Top Header & Quick Actions
        top_bar = ctk.CTkFrame(self, fg_color="transparent")
        top_bar.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        top_bar.grid_columnconfigure(0, weight=1)

        title_box = ctk.CTkFrame(top_bar, fg_color="transparent")
        title_box.grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            title_box,
            text="Pharmacy Operations Dashboard",
            font=ctk.CTkFont(family=FONT_FAMILY, size=22, weight="bold"),
            text_color=COLORS["text_dark"],
        ).pack(anchor="w")
        self.sub_lbl = ctk.CTkLabel(
            title_box,
            text="Live overview of sales, inventory health, alerts, and shop analytics",
            font=ctk.CTkFont(family=FONT_FAMILY, size=12),
            text_color=COLORS["text_muted"],
        )
        self.sub_lbl.pack(anchor="w")

        quick_bar = ctk.CTkFrame(top_bar, fg_color="transparent")
        quick_bar.grid(row=0, column=1, sticky="e")

        quick_buttons = [
            ("+ New Bill", COLORS["teal_primary"], COLORS["teal_dark"], lambda: self.app.navigate("billing")),
            ("+ Add Medicine", COLORS["blue_accent"], "#1D4ED8", self._quick_add_medicine),
            ("+ Add Customer", "#0284C7", "#0369A1", self._quick_add_customer),
            ("View Stock", "#334155", "#1E293B", lambda: self.app.navigate("medicines")),
        ]
        for text, fg, hov, cmd in quick_buttons:
            ctk.CTkButton(
                quick_bar,
                text=text,
                height=38,
                corner_radius=10,
                fg_color=fg,
                hover_color=hov,
                font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
                command=cmd,
            ).pack(side="left", padx=(8, 0))

        # 10 KPI Cards Grid (5 columns x 2 rows)
        kpi_grid = ctk.CTkFrame(self, fg_color="transparent")
        kpi_grid.grid(row=1, column=0, sticky="ew", pady=(0, 14))
        for col in range(5):
            kpi_grid.grid_columnconfigure(col, weight=1, uniform="kpi")

        self.cards: dict[str, StatCard] = {}
        card_specs = [
            ("total_medicines", "Medicines in Stock", "0", "0 units available", COLORS["teal_primary"], "medicines"),
            ("total_categories", "Medicine Categories", "0", "Active classifications", COLORS["blue_accent"], "categories"),
            ("total_customers", "Registered Customers", "0", "Loyalty & billing profiles", "#0284C7", "customers"),
            ("total_suppliers", "Total Suppliers", "0", "Wholesale distributors", "#4F46E5", "suppliers"),
            ("today_sales", "Today's Sales", "₹0.00", "Retail revenue today", COLORS["success"], "sales"),
            ("today_bills", "Today's Bills", "0", "Completed invoices", "#0EA5E9", "sales"),
            ("total_purchases", "Total Purchases", "₹0.00", "Cumulative supplier spend", "#6366F1", "purchases"),
            ("low_stock", "Low / Out of Stock", "0", "Requires restocking", COLORS["warning"], "alerts"),
            ("expired", "Expired Medicines", "0", "Blocked from billing", COLORS["danger"], "alerts"),
            ("near_expiry", "Near-Expiry Batches", "0", "Expiring soon", "#EA580C", "alerts"),
        ]

        for idx, (key, title, val, sub, accent, nav_target) in enumerate(card_specs):
            r, c = divmod(idx, 5)
            card = StatCard(
                kpi_grid,
                title=title,
                value=val,
                subtitle=sub,
                accent_color=accent,
                on_click=lambda target=nav_target: self.app.navigate(target),
            )
            card.grid(row=r, column=c, sticky="nsew", padx=5, pady=5)
            self.cards[key] = card

        # Charts Row (Daily Sales + Monthly Sales)
        charts_row = ctk.CTkFrame(self, fg_color="transparent")
        charts_row.grid(row=2, column=0, sticky="ew", pady=(0, 14))
        charts_row.grid_columnconfigure(0, weight=1, uniform="chart")
        charts_row.grid_columnconfigure(1, weight=1, uniform="chart")

        self.daily_chart_card = ctk.CTkFrame(
            charts_row,
            fg_color=COLORS["bg_card"],
            corner_radius=14,
            border_width=1,
            border_color=COLORS["border"],
        )
        self.daily_chart_card.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        ctk.CTkLabel(
            self.daily_chart_card,
            text="Daily Sales Trend (Last 10 Days)",
            font=ctk.CTkFont(family=FONT_FAMILY, size=14, weight="bold"),
            text_color=COLORS["text_dark"],
        ).pack(anchor="w", padx=16, pady=(14, 4))
        self.daily_chart_holder = ctk.CTkFrame(self.daily_chart_card, fg_color="transparent", height=230)
        self.daily_chart_holder.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.monthly_chart_card = ctk.CTkFrame(
            charts_row,
            fg_color=COLORS["bg_card"],
            corner_radius=14,
            border_width=1,
            border_color=COLORS["border"],
        )
        self.monthly_chart_card.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
        ctk.CTkLabel(
            self.monthly_chart_card,
            text="Monthly Sales Overview",
            font=ctk.CTkFont(family=FONT_FAMILY, size=14, weight="bold"),
            text_color=COLORS["text_dark"],
        ).pack(anchor="w", padx=16, pady=(14, 4))
        self.monthly_chart_holder = ctk.CTkFrame(self.monthly_chart_card, fg_color="transparent", height=230)
        self.monthly_chart_holder.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # Middle Row: Recent Sales & Top-Selling Medicines
        mid_row = ctk.CTkFrame(self, fg_color="transparent")
        mid_row.grid(row=3, column=0, sticky="ew", pady=(0, 14))
        mid_row.grid_columnconfigure(0, weight=3)
        mid_row.grid_columnconfigure(1, weight=2)

        recent_card = ctk.CTkFrame(
            mid_row,
            fg_color=COLORS["bg_card"],
            corner_radius=14,
            border_width=1,
            border_color=COLORS["border"],
        )
        recent_card.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        recent_hdr = ctk.CTkFrame(recent_card, fg_color="transparent")
        recent_hdr.pack(fill="x", padx=16, pady=(12, 6))
        ctk.CTkLabel(
            recent_hdr,
            text="Recent Sales Transactions",
            font=ctk.CTkFont(family=FONT_FAMILY, size=14, weight="bold"),
            text_color=COLORS["text_dark"],
        ).pack(side="left")
        ctk.CTkButton(
            recent_hdr,
            text="View All",
            width=80,
            height=28,
            corner_radius=8,
            fg_color=COLORS["teal_soft"],
            hover_color="#99F6E4",
            text_color=COLORS["teal_dark"],
            command=lambda: self.app.navigate("sales"),
        ).pack(side="right")

        self.recent_table = DataTable(
            recent_card,
            columns=[
                ("invoice_number", "Invoice No.", 120, "w"),
                ("customer_name", "Customer", 145, "w"),
                ("sale_date", "Date & Time", 135, "center"),
                ("payment_method", "Mode", 70, "center"),
                ("grand_total_fmt", "Amount", 95, "e"),
            ],
            height=6,
            on_double_click=lambda _row: self.app.navigate("sales"),
        )
        self.recent_table.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        top_card = ctk.CTkFrame(
            mid_row,
            fg_color=COLORS["bg_card"],
            corner_radius=14,
            border_width=1,
            border_color=COLORS["border"],
        )
        top_card.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
        ctk.CTkLabel(
            top_card,
            text="Top-Selling Medicines",
            font=ctk.CTkFont(family=FONT_FAMILY, size=14, weight="bold"),
            text_color=COLORS["text_dark"],
        ).pack(anchor="w", padx=16, pady=(12, 6))
        self.top_table = DataTable(
            top_card,
            columns=[
                ("medicine_name", "Medicine", 170, "w"),
                ("units_sold", "Units", 65, "e"),
                ("revenue_fmt", "Revenue", 95, "e"),
            ],
            height=6,
        )
        self.top_table.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        # Bottom Row: Inventory Summary, Low-Stock Alert, Expiry Alert
        bot_row = ctk.CTkFrame(self, fg_color="transparent")
        bot_row.grid(row=4, column=0, sticky="ew", pady=(0, 10))
        for col in range(3):
            bot_row.grid_columnconfigure(col, weight=1, uniform="bot")

        self.inv_summary_card = self._make_alert_panel(
            bot_row, 0, "Inventory Summary by Category", COLORS["teal_primary"],
            lambda: self.app.navigate("medicines"),
        )
        self.low_stock_panel = self._make_alert_panel(
            bot_row, 1, "Low & Out-of-Stock Alerts", COLORS["warning"],
            lambda: self.app.navigate("alerts"),
        )
        self.expiry_panel = self._make_alert_panel(
            bot_row, 2, "Expired & Near-Expiry Alerts", COLORS["danger"],
            lambda: self.app.navigate("alerts"),
        )

    def _make_alert_panel(
        self, parent: Any, col: int, title: str, accent: str, on_open: Any
    ) -> ctk.CTkFrame:
        card = ctk.CTkFrame(
            parent,
            fg_color=COLORS["bg_card"],
            corner_radius=14,
            border_width=1,
            border_color=COLORS["border"],
        )
        padx = (0, 6) if col == 0 else ((6, 0) if col == 2 else (6, 6))
        card.grid(row=0, column=col, sticky="nsew", padx=padx)

        hdr = ctk.CTkFrame(card, fg_color="transparent")
        hdr.pack(fill="x", padx=14, pady=(12, 6))
        ctk.CTkLabel(
            hdr,
            text=title,
            font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
            text_color=accent,
        ).pack(side="left")
        ctk.CTkButton(
            hdr,
            text="Manage",
            width=70,
            height=26,
            corner_radius=7,
            fg_color="#F1F5F9",
            hover_color="#E2E8F0",
            text_color=COLORS["text_dark"],
            command=on_open,
        ).pack(side="right")

        body = ctk.CTkFrame(card, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=14, pady=(0, 12))
        return body

    def _quick_add_medicine(self) -> None:
        self.app.navigate("medicines")
        self.after(80, lambda: self.app.views["medicines"].open_add_dialog())

    def _quick_add_customer(self) -> None:
        self.app.navigate("customers")
        self.after(80, lambda: self.app.views["customers"].open_add_dialog())

    def refresh(self) -> None:
        """Reload all dashboard KPIs, charts, and panels from SQLite."""
        metrics = self.app.inventory_service.get_dashboard_metrics()
        settings = self.app.settings_service.get_settings()
        sym = settings.get("currency_symbol", "₹")

        self.cards["total_medicines"].update_data(
            str(metrics["total_medicines"]),
            f"{metrics['total_units_in_stock']} active units | {format_currency(metrics['stock_retail_value'], sym)}",
        )
        self.cards["total_categories"].update_data(str(metrics["total_categories"]))
        self.cards["total_customers"].update_data(str(metrics["total_customers"]))
        self.cards["total_suppliers"].update_data(str(metrics["total_suppliers"]))
        self.cards["today_sales"].update_data(format_currency(metrics["today_sales_amount"], sym))
        self.cards["today_bills"].update_data(str(metrics["today_bills_count"]))
        self.cards["total_purchases"].update_data(format_currency(metrics["total_purchases_amount"], sym))
        self.cards["low_stock"].update_data(str(metrics["low_stock_count"]))
        self.cards["expired"].update_data(str(metrics["expired_count"]))
        self.cards["near_expiry"].update_data(
            str(metrics["near_expiry_count"]),
            f"Within {metrics['alerts']['near_expiry_days']} days",
        )

        # Recent Sales
        recent_rows = [
            {**r, "grand_total_fmt": format_currency(r["grand_total"], sym)}
            for r in metrics["recent_sales"]
        ]
        self.recent_table.set_rows(recent_rows)

        # Top Selling
        top_rows = [
            {**r, "revenue_fmt": format_currency(r["revenue"], sym)}
            for r in metrics["top_selling"]
        ]
        self.top_table.set_rows(top_rows)

        # Render Matplotlib Charts
        self._render_daily_chart(metrics["daily_series"], sym)
        self._render_monthly_chart(metrics["monthly_series"], sym)

        # Render Bottom Alert Panels
        self._fill_inventory_summary(metrics["category_summary"])
        self._fill_low_stock_panel(metrics["alerts"])
        self._fill_expiry_panel(metrics["alerts"])

    def _render_daily_chart(self, series: list[tuple[str, float]], sym: str) -> None:
        if self._daily_canvas is not None:
            self._daily_canvas.get_tk_widget().destroy()
            self._daily_canvas = None

        fig = Figure(figsize=(5.2, 2.4), dpi=96, facecolor="#FFFFFF")
        ax = fig.add_subplot(111)
        labels = [s[0] for s in series]
        values = [s[1] for s in series]

        ax.plot(labels, values, color="#0D9488", linewidth=2.4, marker="o", markersize=5)
        ax.fill_between(range(len(labels)), values, color="#CCFBF1", alpha=0.55)
        ax.set_facecolor("#FFFFFF")
        ax.tick_params(axis="x", labelsize=8, rotation=25, colors="#475569")
        ax.tick_params(axis="y", labelsize=8, colors="#475569")
        ax.grid(axis="y", linestyle="--", alpha=0.35, color="#CBD5E1")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.set_ylabel(f"Sales ({sym})", fontsize=8.5, color="#475569")
        fig.tight_layout(pad=1.0)

        canvas = FigureCanvasTkAgg(fig, master=self.daily_chart_holder)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)
        self._daily_canvas = canvas

    def _render_monthly_chart(self, series: list[tuple[str, float]], sym: str) -> None:
        if self._monthly_canvas is not None:
            self._monthly_canvas.get_tk_widget().destroy()
            self._monthly_canvas = None

        fig = Figure(figsize=(5.2, 2.4), dpi=96, facecolor="#FFFFFF")
        ax = fig.add_subplot(111)
        labels = [s[0] for s in series] or ["No Data"]
        values = [s[1] for s in series] or [0.0]

        bars = ax.bar(labels, values, color="#2563EB", width=0.5, edgecolor="#1D4ED8")
        ax.set_facecolor("#FFFFFF")
        ax.tick_params(axis="x", labelsize=8.5, colors="#475569")
        ax.tick_params(axis="y", labelsize=8, colors="#475569")
        ax.grid(axis="y", linestyle="--", alpha=0.35, color="#CBD5E1")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.set_ylabel(f"Revenue ({sym})", fontsize=8.5, color="#475569")
        for bar in bars:
            h = bar.get_height()
            if h > 0:
                ax.text(
                    bar.get_x() + bar.get_width() / 2.0,
                    h,
                    f"{h:,.0f}",
                    ha="center",
                    va="bottom",
                    fontsize=7.5,
                    color="#1E293B",
                )
        fig.tight_layout(pad=1.0)

        canvas = FigureCanvasTkAgg(fig, master=self.monthly_chart_holder)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)
        self._monthly_canvas = canvas

    @staticmethod
    def _clear_frame(frame: ctk.CTkFrame) -> None:
        for child in frame.winfo_children():
            child.destroy()

    def _fill_inventory_summary(self, summary: list[dict[str, Any]]) -> None:
        self._clear_frame(self.inv_summary_card)
        for row in summary[:6]:
            line = ctk.CTkFrame(self.inv_summary_card, fg_color=COLORS["row_alt"], corner_radius=8)
            line.pack(fill="x", pady=3)
            ctk.CTkLabel(
                line,
                text=f"{row['category_name']} ({row['med_count']} meds)",
                font=ctk.CTkFont(family=FONT_FAMILY, size=12),
                text_color=COLORS["text_dark"],
            ).pack(side="left", padx=10, pady=6)
            ctk.CTkLabel(
                line,
                text=f"{row['unit_count']} units",
                font=ctk.CTkFont(family=FONT_FAMILY, size=12, weight="bold"),
                text_color=COLORS["teal_dark"],
            ).pack(side="right", padx=10, pady=6)

    def _fill_low_stock_panel(self, alerts: dict[str, Any]) -> None:
        self._clear_frame(self.low_stock_panel)
        combined = [
            (r["medicine_name"], f"OUT OF STOCK (Min {r['min_stock_level']})", COLORS["danger_soft"], COLORS["danger"])
            for r in alerts["out_of_stock"]
        ] + [
            (r["medicine_name"], f"{r['sellable_stock']} left (Min {r['min_stock_level']})", COLORS["warning_soft"], COLORS["warning"])
            for r in alerts["low_stock"]
        ]
        if not combined:
            ctk.CTkLabel(
                self.low_stock_panel,
                text="All medicines are above minimum stock levels.",
                font=ctk.CTkFont(family=FONT_FAMILY, size=12),
                text_color=COLORS["success"],
            ).pack(anchor="w", pady=10)
            return

        for name, badge, bg, fg in combined[:6]:
            line = ctk.CTkFrame(self.low_stock_panel, fg_color=bg, corner_radius=8)
            line.pack(fill="x", pady=3)
            ctk.CTkLabel(
                line,
                text=name[:22],
                font=ctk.CTkFont(family=FONT_FAMILY, size=12, weight="bold"),
                text_color=COLORS["text_dark"],
            ).pack(side="left", padx=10, pady=6)
            ctk.CTkLabel(
                line,
                text=badge,
                font=ctk.CTkFont(family=FONT_FAMILY, size=11, weight="bold"),
                text_color=fg,
            ).pack(side="right", padx=10, pady=6)

    def _fill_expiry_panel(self, alerts: dict[str, Any]) -> None:
        self._clear_frame(self.expiry_panel)
        combined = [
            (f"{r['medicine_name'][:18]} ({r['batch_number']})", f"EXPIRED {r['expiry_date']}", COLORS["danger_soft"], COLORS["danger"])
            for r in alerts["expired_batches"]
        ] + [
            (f"{r['medicine_name'][:18]} ({r['batch_number']})", f"Exp {r['expiry_date']}", COLORS["warning_soft"], COLORS["warning"])
            for r in alerts["near_expiry_batches"]
        ]
        if not combined:
            ctk.CTkLabel(
                self.expiry_panel,
                text="No expired or near-expiry medicine batches.",
                font=ctk.CTkFont(family=FONT_FAMILY, size=12),
                text_color=COLORS["success"],
            ).pack(anchor="w", pady=10)
            return

        for name, badge, bg, fg in combined[:6]:
            line = ctk.CTkFrame(self.expiry_panel, fg_color=bg, corner_radius=8)
            line.pack(fill="x", pady=3)
            ctk.CTkLabel(
                line,
                text=name,
                font=ctk.CTkFont(family=FONT_FAMILY, size=12, weight="bold"),
                text_color=COLORS["text_dark"],
            ).pack(side="left", padx=10, pady=6)
            ctk.CTkLabel(
                line,
                text=badge,
                font=ctk.CTkFont(family=FONT_FAMILY, size=11, weight="bold"),
                text_color=fg,
            ).pack(side="right", padx=10, pady=6)
