"""
Reports and Analytics Module UI.
Supports 15 database-backed reports with date range filtering, embedded
Matplotlib charts, PDF export, CSV export, and system printing.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from backend.report_service import REPORT_TYPES
from frontend.components import COLORS, FONT_FAMILY, DataTable
from utils.helpers import REPORTS_CSV_DIR, REPORTS_PDF_DIR, export_rows_to_csv, open_file_or_print
from utils.invoice_generator import generate_report_pdf


class ReportsView(ctk.CTkFrame):
    """Comprehensive analytical reports center with chart, table, PDF, and CSV export."""

    def __init__(self, master: Any, app: Any) -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.report_label_to_key = {label: key for key, label in REPORT_TYPES}
        self.current_report: dict[str, Any] | None = None
        self._chart_canvas: FigureCanvasTkAgg | None = None
        self.table_widget: DataTable | None = None

        self.grid_rowconfigure(3, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self._build_ui()

    def _build_ui(self) -> None:
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        hdr.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            hdr,
            text="Reports & Business Analytics",
            font=ctk.CTkFont(family=FONT_FAMILY, size=22, weight="bold"),
            text_color=COLORS["text_dark"],
        ).grid(row=0, column=0, sticky="w")

        exports = ctk.CTkFrame(hdr, fg_color="transparent")
        exports.grid(row=0, column=1, sticky="e")
        for txt, fg, hov, cmd in [
            ("Export PDF", COLORS["teal_primary"], COLORS["teal_dark"], lambda: self._export_pdf(False)),
            ("Export CSV", COLORS["blue_accent"], "#1D4ED8", self._export_csv),
            ("Print Report", "#334155", "#1E293B", lambda: self._export_pdf(True)),
        ]:
            ctk.CTkButton(
                exports, text=txt, height=36, corner_radius=9, fg_color=fg, hover_color=hov,
                font=ctk.CTkFont(size=12, weight="bold"), command=cmd,
            ).pack(side="left", padx=(8, 0))

        # Controls Bar
        ctrl = ctk.CTkFrame(
            self, fg_color=COLORS["bg_card"], corner_radius=12, border_width=1, border_color=COLORS["border"]
        )
        ctrl.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        ctrl.grid_columnconfigure(0, weight=2)

        self.report_var = ctk.StringVar(value=REPORT_TYPES[0][1])
        ctk.CTkComboBox(
            ctrl,
            variable=self.report_var,
            values=[label for _, label in REPORT_TYPES],
            state="readonly",
            height=36,
            command=lambda _v: self._generate(),
        ).grid(row=0, column=0, sticky="ew", padx=(12, 8), pady=10)

        self.start_var = ctk.StringVar(value=(date.today() - timedelta(days=30)).strftime("%Y-%m-%d"))
        self.end_var = ctk.StringVar(value=date.today().strftime("%Y-%m-%d"))

        ctk.CTkLabel(ctrl, text="Start:", font=ctk.CTkFont(size=12, weight="bold")).grid(row=0, column=1, padx=(6, 4))
        ctk.CTkEntry(ctrl, textvariable=self.start_var, width=115, height=36).grid(row=0, column=2, padx=4, pady=10)
        ctk.CTkLabel(ctrl, text="End:", font=ctk.CTkFont(size=12, weight="bold")).grid(row=0, column=3, padx=(6, 4))
        ctk.CTkEntry(ctrl, textvariable=self.end_var, width=115, height=36).grid(row=0, column=4, padx=4, pady=10)

        ctk.CTkButton(
            ctrl,
            text="Generate Report",
            height=36,
            corner_radius=8,
            fg_color=COLORS["teal_primary"],
            hover_color=COLORS["teal_dark"],
            font=ctk.CTkFont(weight="bold"),
            command=self._generate,
        ).grid(row=0, column=5, padx=(8, 12), pady=10)

        # Summary Strip
        self.summary_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.summary_frame.grid(row=2, column=0, sticky="ew", pady=(0, 10))

        # Split Body: Table (left) + Chart (right)
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=3, column=0, sticky="nsew")
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=3)
        body.grid_columnconfigure(1, weight=2)

        self.table_holder = ctk.CTkFrame(body, fg_color="transparent")
        self.table_holder.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self.table_holder.grid_rowconfigure(0, weight=1)
        self.table_holder.grid_columnconfigure(0, weight=1)

        self.chart_card = ctk.CTkFrame(
            body, fg_color=COLORS["bg_card"], corner_radius=14, border_width=1, border_color=COLORS["border"]
        )
        self.chart_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        self.chart_title_lbl = ctk.CTkLabel(
            self.chart_card,
            text="Report Visualization",
            font=ctk.CTkFont(family=FONT_FAMILY, size=14, weight="bold"),
            text_color=COLORS["text_dark"],
        )
        self.chart_title_lbl.pack(anchor="w", padx=14, pady=(12, 4))
        self.chart_holder = ctk.CTkFrame(self.chart_card, fg_color="transparent")
        self.chart_holder.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def refresh(self) -> None:
        self._generate()

    def _generate(self) -> None:
        key = self.report_label_to_key.get(self.report_var.get(), "daily_sales")
        sym = self.app.settings_service.get_settings().get("currency_symbol", "₹")
        try:
            rep = self.app.report_service.run_report(key, self.start_var.get(), self.end_var.get(), sym)
        except Exception as exc:
            self.app.toast.show(str(exc), "error")
            return

        self.current_report = rep

        # Summary Pills
        for child in self.summary_frame.winfo_children():
            child.destroy()
        for label, val in rep["summary"]:
            pill = ctk.CTkFrame(
                self.summary_frame, fg_color=COLORS["bg_card"], corner_radius=10,
                border_width=1, border_color=COLORS["border"],
            )
            pill.pack(side="left", padx=(0, 10))
            ctk.CTkLabel(
                pill, text=label, font=ctk.CTkFont(size=11, weight="bold"), text_color=COLORS["text_muted"]
            ).pack(side="left", padx=(12, 6), pady=8)
            ctk.CTkLabel(
                pill, text=val, font=ctk.CTkFont(size=13, weight="bold"), text_color=COLORS["teal_dark"]
            ).pack(side="left", padx=(0, 12), pady=8)

        # Rebuild Table for dynamic column count
        if self.table_widget is not None:
            self.table_widget.destroy()
        headers = rep["headers"]
        col_specs = []
        for idx, h in enumerate(headers):
            anchor = "e" if any(k in h.lower() for k in ("total", "revenue", "price", "qty", "units", "bills", "cost", "profit", "stock", "level", "spent", "tax", "discount", "amount")) else "w"
            width = 160 if idx == 0 or "name" in h.lower() else 100
            col_specs.append((f"c{idx}", h, width, anchor))

        self.table_widget = DataTable(self.table_holder, columns=col_specs, height=15)
        self.table_widget.grid(row=0, column=0, sticky="nsew")

        row_dicts = []
        for r in rep["rows"]:
            row_dicts.append({f"c{idx}": val for idx, val in enumerate(r)})
        self.table_widget.set_rows(row_dicts)

        # Render Chart
        self._render_chart(rep)

    def _render_chart(self, rep: dict[str, Any]) -> None:
        self.chart_title_lbl.configure(text=rep.get("chart_title", "Analytics Chart"))
        if self._chart_canvas is not None:
            self._chart_canvas.get_tk_widget().destroy()
            self._chart_canvas = None

        fig = Figure(figsize=(4.4, 3.6), dpi=96, facecolor="#FFFFFF")
        ax = fig.add_subplot(111)
        labels = rep.get("chart_labels") or []
        values = rep.get("chart_values") or []

        if not labels:
            ax.text(0.5, 0.5, "No chart data for selection", ha="center", va="center", color="#64748B")
            ax.set_axis_off()
        else:
            ax.bar(range(len(labels)), values, color="#0D9488", width=0.55)
            ax.set_xticks(range(len(labels)))
            ax.set_xticklabels(labels, rotation=32, ha="right", fontsize=8, color="#475569")
            ax.tick_params(axis="y", labelsize=8, colors="#475569")
            ax.grid(axis="y", linestyle="--", alpha=0.35)
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
        fig.tight_layout(pad=1.2)

        canvas = FigureCanvasTkAgg(fig, master=self.chart_holder)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)
        self._chart_canvas = canvas

    def _export_pdf(self, print_file: bool) -> None:
        if not self.current_report:
            return
        settings = self.app.settings_service.get_settings()
        key = self.report_label_to_key.get(self.report_var.get(), "report")
        out_path = REPORTS_PDF_DIR / f"{key}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        generate_report_pdf(
            self.current_report["title"],
            self.current_report["subtitle"],
            self.current_report["headers"],
            self.current_report["rows"],
            self.current_report["summary"],
            settings,
            out_path,
        )
        try:
            open_file_or_print(out_path, print_file=print_file)
            msg = "Report sent to printer." if print_file else f"PDF exported: {out_path.name}"
            self.app.toast.show(msg, "success")
        except Exception as exc:
            self.app.toast.show(f"PDF saved ({out_path.name}): {exc}", "info")

    def _export_csv(self) -> None:
        if not self.current_report:
            return
        key = self.report_label_to_key.get(self.report_var.get(), "report")
        out_path = REPORTS_CSV_DIR / f"{key}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        export_rows_to_csv(self.current_report["headers"], self.current_report["rows"], out_path)
        self.app.toast.show(f"CSV exported: {out_path.name}", "success")
        open_file_or_print(out_path, print_file=False)
