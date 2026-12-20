"""
Medicine Inventory and Batch-Wise Stock Management UI.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

import customtkinter as ctk

from frontend.components import COLORS, FONT_FAMILY, ConfirmDialog, DataTable
from utils.helpers import format_currency


class MedicineFormModal(ctk.CTkToplevel):
    """Modal dialog for creating or editing a medicine record (and initial batch on add)."""

    def __init__(
        self,
        master: Any,
        app: Any,
        medicine: dict[str, Any] | None = None,
        on_saved: Any = None,
    ) -> None:
        super().__init__(master)
        self.app = app
        self.medicine = medicine
        self.on_saved = on_saved
        is_edit = medicine is not None

        self.title("Edit Medicine" if is_edit else "Add New Medicine")
        self.geometry("680x640" if not is_edit else "680x510")
        self.resizable(False, False)
        self.configure(fg_color=COLORS["bg_card"])
        self.transient(master.winfo_toplevel())
        self.grab_set()

        self.categories = self.app.category_service.list_categories()
        self.suppliers = self.app.supplier_service.list_suppliers()
        self.cat_map = {c["category_name"]: c["category_id"] for c in self.categories}
        self.sup_map = {"None": None}
        for s in self.suppliers:
            self.sup_map[s["company_name"]] = s["supplier_id"]

        container = ctk.CTkScrollableFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=18, pady=14)
        container.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(
            container,
            text="Update Medicine Details" if is_edit else "Register New Medicine & Initial Batch",
            font=ctk.CTkFont(family=FONT_FAMILY, size=17, weight="bold"),
            text_color=COLORS["teal_dark"],
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))

        default_code = medicine["medicine_code"] if is_edit else self.app.medicine_service.generate_next_medicine_code()
        self.code_var = ctk.StringVar(value=default_code)
        self.name_var = ctk.StringVar(value=medicine["medicine_name"] if is_edit else "")
        self.generic_var = ctk.StringVar(value=medicine["generic_name"] if is_edit else "")
        self.mfg_var = ctk.StringVar(value=medicine["manufacturer"] if is_edit else "")
        self.p_price_var = ctk.StringVar(value=str(medicine["purchase_price"]) if is_edit else "")
        self.s_price_var = ctk.StringVar(value=str(medicine["selling_price"]) if is_edit else "")
        self.min_lvl_var = ctk.StringVar(value=str(medicine["min_stock_level"]) if is_edit else "15")
        self.barcode_var = ctk.StringVar(value=medicine["barcode"] if is_edit else "")
        self.desc_var = ctk.StringVar(value=medicine["description"] if is_edit else "")

        cat_names = list(self.cat_map.keys()) or ["Tablets"]
        default_cat = medicine["category_name"] if is_edit and medicine.get("category_name") in self.cat_map else cat_names[0]
        self.cat_var = ctk.StringVar(value=default_cat)

        sup_names = list(self.sup_map.keys())
        default_sup = medicine["supplier_name"] if is_edit and medicine.get("supplier_name") in self.sup_map else "None"
        self.sup_var = ctk.StringVar(value=default_sup)

        fields = [
            ("Medicine ID / Code *", self.code_var, 1, 0),
            ("Medicine Name *", self.name_var, 1, 1),
            ("Generic Name", self.generic_var, 2, 0),
            ("Manufacturer *", self.mfg_var, 2, 1),
            ("Purchase Price *", self.p_price_var, 4, 0),
            ("Selling Price *", self.s_price_var, 4, 1),
            ("Minimum Stock Level *", self.min_lvl_var, 5, 0),
            ("Barcode (Optional)", self.barcode_var, 5, 1),
        ]

        for label, var, r, c in fields:
            box = ctk.CTkFrame(container, fg_color="transparent")
            box.grid(row=r, column=c, sticky="ew", padx=6, pady=4)
            ctk.CTkLabel(box, text=label, font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w")
            ctk.CTkEntry(box, textvariable=var, height=34, corner_radius=8).pack(fill="x", pady=(2, 0))

        # Category & Supplier dropdowns
        cat_box = ctk.CTkFrame(container, fg_color="transparent")
        cat_box.grid(row=3, column=0, sticky="ew", padx=6, pady=4)
        ctk.CTkLabel(cat_box, text="Category *", font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w")
        ctk.CTkComboBox(cat_box, variable=self.cat_var, values=cat_names, state="readonly", height=34).pack(
            fill="x", pady=(2, 0)
        )

        sup_box = ctk.CTkFrame(container, fg_color="transparent")
        sup_box.grid(row=3, column=1, sticky="ew", padx=6, pady=4)
        ctk.CTkLabel(sup_box, text="Primary Supplier", font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w")
        ctk.CTkComboBox(sup_box, variable=self.sup_var, values=sup_names, state="readonly", height=34).pack(
            fill="x", pady=(2, 0)
        )

        desc_box = ctk.CTkFrame(container, fg_color="transparent")
        desc_box.grid(row=6, column=0, columnspan=2, sticky="ew", padx=6, pady=4)
        ctk.CTkLabel(desc_box, text="Description / Notes", font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w")
        ctk.CTkEntry(desc_box, textvariable=self.desc_var, height=34, corner_radius=8).pack(fill="x", pady=(2, 0))

        if not is_edit:
            batch_hdr = ctk.CTkLabel(
                container,
                text="Initial Stock Batch (Optional — leave Batch No. blank to add later via Purchases)",
                font=ctk.CTkFont(family=FONT_FAMILY, size=12, weight="bold"),
                text_color=COLORS["blue_accent"],
            )
            batch_hdr.grid(row=7, column=0, columnspan=2, sticky="w", padx=6, pady=(12, 4))

            self.batch_no_var = ctk.StringVar()
            self.batch_qty_var = ctk.StringVar(value="0")
            self.mfg_date_var = ctk.StringVar(value=date.today().strftime("%Y-%m-%d"))
            self.exp_date_var = ctk.StringVar(value=(date.today() + timedelta(days=365)).strftime("%Y-%m-%d"))

            for label, var, r, c in [
                ("Batch Number", self.batch_no_var, 8, 0),
                ("Initial Stock Qty", self.batch_qty_var, 8, 1),
                ("Mfg Date (YYYY-MM-DD)", self.mfg_date_var, 9, 0),
                ("Expiry Date (YYYY-MM-DD)", self.exp_date_var, 9, 1),
            ]:
                b_box = ctk.CTkFrame(container, fg_color="transparent")
                b_box.grid(row=r, column=c, sticky="ew", padx=6, pady=4)
                ctk.CTkLabel(b_box, text=label, font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w")
                ctk.CTkEntry(b_box, textvariable=var, height=34, corner_radius=8).pack(fill="x", pady=(2, 0))

        self.err_lbl = ctk.CTkLabel(container, text="", text_color=COLORS["danger"], font=ctk.CTkFont(size=11))
        self.err_lbl.grid(row=10, column=0, columnspan=2, sticky="w", padx=6, pady=(6, 0))

        btns = ctk.CTkFrame(self, fg_color="transparent")
        btns.pack(fill="x", padx=22, pady=(4, 14))
        ctk.CTkButton(
            btns, text="Cancel", width=105, fg_color="#E2E8F0", text_color=COLORS["text_dark"],
            hover_color="#CBD5E1", command=self.destroy,
        ).pack(side="right", padx=(8, 0))
        ctk.CTkButton(
            btns, text="Save Changes" if is_edit else "Save Medicine", width=150,
            fg_color=COLORS["teal_primary"], hover_color=COLORS["teal_dark"], command=self._save,
        ).pack(side="right")

    def _save(self) -> None:
        payload = {
            "medicine_code": self.code_var.get(),
            "medicine_name": self.name_var.get(),
            "generic_name": self.generic_var.get(),
            "category_id": self.cat_map.get(self.cat_var.get()),
            "manufacturer": self.mfg_var.get(),
            "supplier_id": self.sup_map.get(self.sup_var.get()),
            "purchase_price": self.p_price_var.get(),
            "selling_price": self.s_price_var.get(),
            "min_stock_level": self.min_lvl_var.get(),
            "description": self.desc_var.get(),
            "barcode": self.barcode_var.get(),
            "sync_batch_prices": False,
        }
        try:
            if self.medicine is None:
                initial_batch = None
                if self.batch_no_var.get().strip():
                    initial_batch = {
                        "batch_number": self.batch_no_var.get(),
                        "quantity_in_stock": self.batch_qty_var.get(),
                        "manufacturing_date": self.mfg_date_var.get(),
                        "expiry_date": self.exp_date_var.get(),
                    }
                self.app.medicine_service.create_medicine(payload, initial_batch=initial_batch)
            else:
                self.app.medicine_service.update_medicine(self.medicine["medicine_id"], payload)
            if self.on_saved:
                self.on_saved()
            self.destroy()
        except Exception as exc:
            self.err_lbl.configure(text=str(exc))


class BatchManagerModal(ctk.CTkToplevel):
    """Modal to view, add, update, or remove batch records for a medicine."""

    def __init__(self, master: Any, app: Any, medicine: dict[str, Any], on_changed: Any) -> None:
        super().__init__(master)
        self.app = app
        self.medicine = medicine
        self.on_changed = on_changed
        self.title(f"Batch Stock Manager — {medicine['medicine_name']}")
        self.geometry("760x520")
        self.configure(fg_color=COLORS["bg_card"])
        self.transient(master.winfo_toplevel())
        self.grab_set()

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self,
            text=f"Batches for {medicine['medicine_name']} ({medicine['medicine_code']})",
            font=ctk.CTkFont(family=FONT_FAMILY, size=16, weight="bold"),
            text_color=COLORS["teal_dark"],
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(14, 8))

        self.table = DataTable(
            self,
            columns=[
                ("batch_number", "Batch No.", 110, "w"),
                ("manufacturing_date", "Mfg Date", 100, "center"),
                ("expiry_date", "Expiry Date", 100, "center"),
                ("quantity_in_stock", "Qty", 65, "e"),
                ("p_price_fmt", "Buy Price", 85, "e"),
                ("s_price_fmt", "Sell Price", 85, "e"),
                ("expiry_status", "Status", 80, "center"),
            ],
            height=9,
            on_select=self._fill_from_selected,
        )
        self.table.grid(row=1, column=0, sticky="nsew", padx=18)

        form = ctk.CTkFrame(self, fg_color=COLORS["row_alt"], corner_radius=12)
        form.grid(row=2, column=0, sticky="ew", padx=18, pady=12)
        form.grid_columnconfigure((0, 1, 2), weight=1)

        self.batch_var = ctk.StringVar()
        self.mfg_var = ctk.StringVar(value=date.today().strftime("%Y-%m-%d"))
        self.exp_var = ctk.StringVar(value=(date.today() + timedelta(days=365)).strftime("%Y-%m-%d"))
        self.qty_var = ctk.StringVar(value="20")
        self.buy_var = ctk.StringVar(value=str(medicine["purchase_price"]))
        self.sell_var = ctk.StringVar(value=str(medicine["selling_price"]))

        for idx, (lbl, var) in enumerate([
            ("Batch Number *", self.batch_var),
            ("Mfg Date (YYYY-MM-DD)", self.mfg_var),
            ("Expiry Date *", self.exp_var),
            ("Quantity *", self.qty_var),
            ("Purchase Price *", self.buy_var),
            ("Selling Price *", self.sell_var),
        ]):
            r, c = divmod(idx, 3)
            box = ctk.CTkFrame(form, fg_color="transparent")
            box.grid(row=r, column=c, sticky="ew", padx=8, pady=6)
            ctk.CTkLabel(box, text=lbl, font=ctk.CTkFont(size=11, weight="bold")).pack(anchor="w")
            ctk.CTkEntry(box, textvariable=var, height=32).pack(fill="x")

        btns = ctk.CTkFrame(form, fg_color="transparent")
        btns.grid(row=2, column=0, columnspan=3, sticky="ew", padx=8, pady=(6, 10))
        ctk.CTkButton(
            btns, text="Save / Update Batch", fg_color=COLORS["teal_primary"],
            hover_color=COLORS["teal_dark"], command=self._save_batch,
        ).pack(side="left")
        ctk.CTkButton(
            btns, text="Delete Selected Batch", fg_color=COLORS["danger_soft"],
            hover_color="#FECACA", text_color=COLORS["danger"], command=self._delete_batch,
        ).pack(side="left", padx=8)
        ctk.CTkButton(
            btns, text="Close", fg_color="#E2E8F0", text_color=COLORS["text_dark"],
            hover_color="#CBD5E1", command=self.destroy,
        ).pack(side="right")

        self._reload()

    def _reload(self) -> None:
        sym = self.app.settings_service.get_settings().get("currency_symbol", "₹")
        rows = self.app.medicine_service.get_medicine_batches(self.medicine["medicine_id"])
        formatted = [
            {
                **r,
                "p_price_fmt": format_currency(r["purchase_price"], sym),
                "s_price_fmt": format_currency(r["selling_price"], sym),
            }
            for r in rows
        ]
        self.table.set_rows(
            formatted,
            tag_fn=lambda row, idx: "danger" if row["expiry_status"] == "Expired" else ("even" if idx % 2 else "odd"),
        )

    def _fill_from_selected(self, row: dict[str, Any] | None) -> None:
        if not row:
            return
        self.batch_var.set(row["batch_number"])
        self.mfg_var.set(row["manufacturing_date"])
        self.exp_var.set(row["expiry_date"])
        self.qty_var.set(str(row["quantity_in_stock"]))
        self.buy_var.set(str(row["purchase_price"]))
        self.sell_var.set(str(row["selling_price"]))

    def _save_batch(self) -> None:
        try:
            self.app.medicine_service.add_or_update_batch(
                self.medicine["medicine_id"],
                {
                    "batch_number": self.batch_var.get(),
                    "manufacturing_date": self.mfg_var.get(),
                    "expiry_date": self.exp_var.get(),
                    "quantity_in_stock": self.qty_var.get(),
                    "purchase_price": self.buy_var.get(),
                    "selling_price": self.sell_var.get(),
                    "supplier_id": self.medicine.get("supplier_id"),
                },
            )
            self._reload()
            self.on_changed()
            self.app.toast.show("Batch record saved.", "success")
        except Exception as exc:
            self.app.toast.show(str(exc), "error")

    def _delete_batch(self) -> None:
        sel = self.table.get_selected()
        if not sel:
            self.app.toast.show("Select a batch to delete.", "warning")
            return
        try:
            self.app.medicine_service.delete_batch(sel["batch_id"])
            self._reload()
            self.on_changed()
            self.app.toast.show("Batch deleted.", "info")
        except Exception as exc:
            self.app.toast.show(str(exc), "error")


class MedicineView(ctk.CTkFrame):
    """Full Medicine Inventory Management Module."""

    def __init__(self, master: Any, app: Any) -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.category_name_to_id: dict[str, int | None] = {"All Categories": None}
        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self._build_ui()

    def _build_ui(self) -> None:
        # Header
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        hdr.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            hdr,
            text="Medicine Inventory Management",
            font=ctk.CTkFont(family=FONT_FAMILY, size=22, weight="bold"),
            text_color=COLORS["text_dark"],
        ).grid(row=0, column=0, sticky="w")

        btn_bar = ctk.CTkFrame(hdr, fg_color="transparent")
        btn_bar.grid(row=0, column=1, sticky="e")

        for txt, fg, hov, cmd in [
            ("+ Add Medicine", COLORS["teal_primary"], COLORS["teal_dark"], self.open_add_dialog),
            ("Edit Selected", COLORS["blue_accent"], "#1D4ED8", self._open_edit_dialog),
            ("Manage Batches", "#0284C7", "#0369A1", self._open_batches_dialog),
            ("Delete", COLORS["danger"], "#B91C1C", self._delete_selected),
        ]:
            ctk.CTkButton(
                btn_bar,
                text=txt,
                height=36,
                corner_radius=9,
                fg_color=fg,
                hover_color=hov,
                font=ctk.CTkFont(family=FONT_FAMILY, size=12, weight="bold"),
                command=cmd,
            ).pack(side="left", padx=(8, 0))

        # Filters Card
        flt = ctk.CTkFrame(
            self,
            fg_color=COLORS["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
        )
        flt.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        flt.grid_columnconfigure(0, weight=2)
        flt.grid_columnconfigure((1, 2, 3), weight=1)

        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._load_table())
        ctk.CTkEntry(
            flt,
            textvariable=self.search_var,
            placeholder_text="Search by medicine name, code, generic name, or barcode...",
            height=36,
            corner_radius=8,
        ).grid(row=0, column=0, sticky="ew", padx=(12, 8), pady=10)

        self.cat_filter_var = ctk.StringVar(value="All Categories")
        self.cat_combo = ctk.CTkComboBox(
            flt,
            variable=self.cat_filter_var,
            values=["All Categories"],
            state="readonly",
            height=36,
            command=lambda _v: self._load_table(),
        )
        self.cat_combo.grid(row=0, column=1, sticky="ew", padx=6, pady=10)

        self.mfg_filter_var = ctk.StringVar(value="All Manufacturers")
        self.mfg_combo = ctk.CTkComboBox(
            flt,
            variable=self.mfg_filter_var,
            values=["All Manufacturers"],
            state="readonly",
            height=36,
            command=lambda _v: self._load_table(),
        )
        self.mfg_combo.grid(row=0, column=2, sticky="ew", padx=6, pady=10)

        self.sort_var = ctk.StringVar(value="Name (A-Z)")
        self.sort_map = {
            "Name (A-Z)": "name",
            "Price (Low → High)": "price_asc",
            "Price (High → Low)": "price_desc",
            "Stock (Low → High)": "qty_asc",
            "Stock (High → Low)": "qty_desc",
            "Earliest Expiry": "expiry",
        }
        ctk.CTkComboBox(
            flt,
            variable=self.sort_var,
            values=list(self.sort_map.keys()),
            state="readonly",
            height=36,
            command=lambda _v: self._load_table(),
        ).grid(row=0, column=3, sticky="ew", padx=(6, 12), pady=10)

        # Table
        self.table = DataTable(
            self,
            columns=[
                ("medicine_code", "ID", 80, "w"),
                ("medicine_name", "Medicine Name", 170, "w"),
                ("generic_name", "Generic Name", 155, "w"),
                ("category_name", "Category", 110, "w"),
                ("manufacturer", "Manufacturer", 120, "w"),
                ("buy_fmt", "Buy", 75, "e"),
                ("sell_fmt", "Sell", 75, "e"),
                ("sellable_stock", "Stock", 60, "e"),
                ("min_stock_level", "Min", 50, "e"),
                ("next_expiry_disp", "Next Expiry", 95, "center"),
                ("stock_status", "Status", 100, "center"),
            ],
            height=16,
            on_double_click=lambda _r: self._open_batches_dialog(),
        )
        self.table.grid(row=2, column=0, sticky="nsew")

    def set_category_filter(self, category_name: str) -> None:
        self.refresh()
        if category_name in self.category_name_to_id:
            self.cat_filter_var.set(category_name)
            self._load_table()

    def refresh(self) -> None:
        cats = self.app.category_service.list_categories()
        self.category_name_to_id = {"All Categories": None}
        for c in cats:
            self.category_name_to_id[c["category_name"]] = c["category_id"]
        self.cat_combo.configure(values=list(self.category_name_to_id.keys()))
        if self.cat_filter_var.get() not in self.category_name_to_id:
            self.cat_filter_var.set("All Categories")

        mfgs = ["All Manufacturers"] + self.app.medicine_service.list_manufacturers()
        self.mfg_combo.configure(values=mfgs)
        if self.mfg_filter_var.get() not in mfgs:
            self.mfg_filter_var.set("All Manufacturers")

        self._load_table()

    def _load_table(self) -> None:
        sym = self.app.settings_service.get_settings().get("currency_symbol", "₹")
        cat_id = self.category_name_to_id.get(self.cat_filter_var.get())
        sort_key = self.sort_map.get(self.sort_var.get(), "name")
        rows = self.app.medicine_service.list_medicines(
            search=self.search_var.get(),
            category_id=cat_id,
            manufacturer=self.mfg_filter_var.get(),
            sort_by=sort_key,
        )
        formatted = []
        for r in rows:
            formatted.append(
                {
                    **r,
                    "buy_fmt": format_currency(r["purchase_price"], sym),
                    "sell_fmt": format_currency(r["selling_price"], sym),
                    "next_expiry_disp": r["next_expiry"] or "-",
                }
            )

        def row_tag(row: dict[str, Any], idx: int) -> str:
            st = row["stock_status"]
            if st in ("Out of Stock", "Expired Only", "Expired Batch"):
                return "danger"
            if st in ("Low Stock", "Near Expiry"):
                return "warning"
            return "even" if idx % 2 else "odd"

        self.table.set_rows(formatted, tag_fn=row_tag)

    def open_add_dialog(self) -> None:
        MedicineFormModal(self, self.app, medicine=None, on_saved=self._after_mutation)

    def _open_edit_dialog(self) -> None:
        sel = self.table.get_selected()
        if not sel:
            self.app.toast.show("Select a medicine row to edit.", "warning")
            return
        MedicineFormModal(self, self.app, medicine=sel, on_saved=self._after_mutation)

    def _open_batches_dialog(self) -> None:
        sel = self.table.get_selected()
        if not sel:
            self.app.toast.show("Select a medicine row to manage its batches.", "warning")
            return
        BatchManagerModal(self, self.app, medicine=sel, on_changed=self._after_mutation)

    def _delete_selected(self) -> None:
        sel = self.table.get_selected()
        if not sel:
            self.app.toast.show("Select a medicine row to delete.", "warning")
            return
        dlg = ConfirmDialog(
            self,
            "Delete Medicine",
            f"Are you sure you want to delete '{sel['medicine_name']}' ({sel['medicine_code']})?",
            danger=True,
        )
        if not dlg.result:
            return
        try:
            self.app.medicine_service.delete_medicine(sel["medicine_id"])
            self._after_mutation()
            self.app.toast.show("Medicine deleted successfully.", "info")
        except Exception as exc:
            self.app.toast.show(str(exc), "error")

    def _after_mutation(self) -> None:
        self.app.refresh_all_views()
        self.app.toast.show("Inventory updated.", "success")
