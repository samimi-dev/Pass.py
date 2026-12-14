# -*- coding: utf-8 -*-
"""Import (Chrome / Edge / Firefox CSV & Pass.py Excel) and Category-Filtered Excel/CSV Export Dialog."""

import datetime
import os
from typing import Any, Dict, List, Tuple

from .image_validator import ImageValidator
from .theme import FONT_UI
from .transfer_service import VaultTransferService

try:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
except ImportError:
    tk = None  # type: ignore
    filedialog = None  # type: ignore
    messagebox = None  # type: ignore
    ttk = None  # type: ignore


class VaultTransferDialogsMixin:
    """Modal dialog for Browser CSV Import and Category-Filtered Excel/CSV Export."""

    def open_transfer_dialog(self) -> None:
        dlg, frame, footer = self._create_scrollable_dialog("Import / Export Passwords", 560, 610, has_footer=True)

        menu_bar = tk.Frame(frame, bg=self._c("surface_alt"), padx=4, pady=4)
        menu_bar.pack(fill="x", pady=(0, 14))

        content_holder = tk.Frame(frame, bg=self._c("surface"))
        content_holder.pack(fill="both", expand=True)

        tab_import = tk.Frame(content_holder, bg=self._c("surface"))
        tab_export = tk.Frame(content_holder, bg=self._c("surface"))

        tabs: Dict[str, Tuple[Any, Any]] = {}
        active_tab = {"name": "import"}

        def switch_tab(name: str) -> None:
            active_tab["name"] = name
            for key, (panel, btn) in tabs.items():
                if key == name:
                    panel.pack(fill="both", expand=True)
                    btn.configure(bg=self._c("surface"), fg=self._c("text"), font=(FONT_UI, 9, "bold"))
                else:
                    panel.pack_forget()
                    btn.configure(bg=self._c("surface_alt"), fg=self._c("muted"), font=(FONT_UI, 9, "normal"))
            if name == "import":
                ic = self._icon("import_white")
                action_btn.configure(text=" Import File to Vault", command=run_import, image=ic if ic is not None else "")
                if ic is not None:
                    action_btn._img_ref = ic
            else:
                ic = self._icon("export_white")
                action_btn.configure(text=" Export Selected Entries", command=run_export, image=ic if ic is not None else "")
                if ic is not None:
                    action_btn._img_ref = ic

        for key, label, icon_key, panel in [
            ("import", "Import (Browsers / File)", "import_doc", tab_import),
            ("export", "Export (Excel / CSV)", "export_doc", tab_export),
        ]:
            b = self._btn(
                menu_bar,
                icon_name=icon_key,
                text=f"  {label}",
                command=lambda k=key: switch_tab(k),
                font=(FONT_UI, 9),
                bg=self._c("surface_alt"),
                fg=self._c("muted"),
                relief="flat",
                padx=10,
                pady=7,
                cursor="hand2",
            )
            b.pack(side="left", fill="x", expand=True, padx=2)
            tabs[key] = (panel, b)

        # ---- Tab 1: Import ----
        tk.Label(tab_import, text="Import Passwords", font=(FONT_UI, 12, "bold"), bg=self._c("surface"), fg=self._c("text"), anchor="w").pack(fill="x", pady=(0, 4))
        tk.Label(
            tab_import,
            text="Auto-detects Chrome, Edge, Firefox (.csv) and Pass.py (.xlsx / .csv) files.",
            font=(FONT_UI, 9),
            bg=self._c("surface"),
            fg=self._c("muted"),
            wraplength=475,
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(0, 12))

        v_import_path = tk.StringVar()
        tk.Label(tab_import, text="Select File (.csv / .xlsx):", font=(FONT_UI, 9, "bold"), bg=self._c("surface"), fg=self._c("text"), anchor="w").pack(fill="x")
        file_row = tk.Frame(tab_import, bg=self._c("surface"))
        file_row.pack(fill="x", pady=(3, 12))
        tk.Entry(
            file_row,
            textvariable=v_import_path,
            font=(FONT_UI, 9),
            bg=self._c("surface_alt"),
            fg=self._c("text"),
            insertbackground=self._c("primary"),
            relief="flat",
        ).pack(side="left", fill="x", expand=True, ipady=7)

        def pick_import_file() -> None:
            chosen = filedialog.askopenfilename(
                title="Select Browser CSV or Pass.py Excel File",
                filetypes=[("Supported Files", "*.csv *.xlsx"), ("CSV Files", "*.csv"), ("Excel Workbooks", "*.xlsx")],
                parent=dlg,
            )
            if chosen:
                v_import_path.set(chosen)

        tk.Button(
            file_row,
            text="Browse...",
            command=pick_import_file,
            font=(FONT_UI, 9, "bold"),
            bg=self._c("surface_alt"),
            fg=self._c("text"),
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
        ).pack(side="left", padx=(6, 0))

        assign_grid = tk.Frame(tab_import, bg=self._c("surface"))
        assign_grid.pack(fill="x", pady=(0, 10))
        assign_grid.columnconfigure(0, weight=1)
        assign_grid.columnconfigure(1, weight=1)

        tk.Label(assign_grid, text="Default Category:", font=(FONT_UI, 9, "bold"), bg=self._c("surface"), fg=self._c("text"), anchor="w").grid(row=0, column=0, sticky="w", padx=(0, 8))
        tk.Label(assign_grid, text="Assign to Person:", font=(FONT_UI, 9, "bold"), bg=self._c("surface"), fg=self._c("text"), anchor="w").grid(row=0, column=1, sticky="w", padx=(8, 0))

        import_cat_combo = ttk.Combobox(assign_grid, values=self.categories, state="readonly")
        if self.categories:
            default_cat = "General" if "General" in self.categories else self.categories[0]
            import_cat_combo.set(default_cat)
        import_cat_combo.grid(row=1, column=0, sticky="ew", padx=(0, 8), pady=(3, 0))

        person_names = [p["name"] for p in self.people]
        import_person_combo = ttk.Combobox(assign_grid, values=person_names, state="readonly")
        def_p_idx = next((i for i, p in enumerate(self.people) if p["id"] == self.filter_person), 0)
        if self.people:
            import_person_combo.current(def_p_idx)
        import_person_combo.grid(row=1, column=1, sticky="ew", padx=(8, 0), pady=(3, 0))

        v_skip_dupes = tk.BooleanVar(value=True)
        tk.Checkbutton(
            tab_import,
            text="Skip duplicate credentials already stored in the vault",
            variable=v_skip_dupes,
            font=(FONT_UI, 9),
            bg=self._c("surface"),
            fg=self._c("text"),
            activebackground=self._c("surface"),
            activeforeground=self._c("text"),
            selectcolor=self._c("surface_alt"),
            highlightthickness=0,
            anchor="w",
        ).pack(fill="x", pady=(2, 12))

        hint_box = tk.Frame(tab_import, bg=self._c("surface_alt"), padx=12, pady=10)
        hint_box.pack(fill="x")
        tk.Label(
            hint_box,
            text="Browser Export Path:",
            font=(FONT_UI, 9, "bold"),
            bg=self._c("surface_alt"),
            fg=self._c("primary"),
            anchor="w",
        ).pack(fill="x", pady=(0, 2))
        tk.Label(
            hint_box,
            text=(
                "Chrome / Edge: Settings -> Passwords -> Export (.csv)  |  Firefox: about:logins -> Export Logins (.csv)\n"
                "Security tip: Delete any unencrypted browser .csv export file after importing."
            ),
            font=(FONT_UI, 8),
            bg=self._c("surface_alt"),
            fg=self._c("muted"),
            justify="left",
            wraplength=455,
            anchor="w",
        ).pack(fill="x")

        # ---- Tab 2: Export ----
        tk.Label(tab_export, text="Export Passwords by Category", font=(FONT_UI, 12, "bold"), bg=self._c("surface"), fg=self._c("text"), anchor="w").pack(fill="x", pady=(0, 4))
        warn_card = tk.Frame(
            tab_export,
            bg=self._c("surface_alt"),
            highlightbackground=self._c("accent"),
            highlightthickness=1,
            padx=10,
            pady=8,
        )
        warn_card.pack(fill="x", pady=(0, 10))
        tk.Label(
            warn_card,
            text="Security Notice: Exported Excel/CSV files are NOT encrypted. Store them securely and delete temporary copies when finished.",
            font=(FONT_UI, 8, "bold"),
            bg=self._c("surface_alt"),
            fg=self._c("accent"),
            wraplength=460,
            justify="left",
            anchor="w",
        ).pack(fill="x")

        tk.Label(tab_export, text="Export Format:", font=(FONT_UI, 9, "bold"), bg=self._c("surface"), fg=self._c("text"), anchor="w").pack(fill="x")
        v_export_fmt = tk.StringVar(value="xlsx")
        fmt_row = tk.Frame(tab_export, bg=self._c("surface"))
        fmt_row.pack(fill="x", pady=(2, 10))
        for lbl, val in [("Excel Workbook (.xlsx)", "xlsx"), ("CSV Spreadsheet (.csv)", "csv")]:
            tk.Radiobutton(
                fmt_row,
                text=lbl,
                variable=v_export_fmt,
                value=val,
                font=(FONT_UI, 9),
                bg=self._c("surface"),
                fg=self._c("text"),
                activebackground=self._c("surface"),
                activeforeground=self._c("text"),
                selectcolor=self._c("surface_alt"),
                highlightthickness=0,
                cursor="hand2",
            ).pack(side="left", padx=(0, 18))

        cat_hdr = tk.Frame(tab_export, bg=self._c("surface"))
        cat_hdr.pack(fill="x", pady=(2, 4))
        tk.Label(cat_hdr, text="Select Categories to Export:", font=(FONT_UI, 9, "bold"), bg=self._c("surface"), fg=self._c("text"), anchor="w").pack(side="left")

        cat_vars: Dict[str, tk.BooleanVar] = {}
        count_preview_lbl = tk.Label(tab_export, text="", font=(FONT_UI, 8, "bold"), bg=self._c("surface"), fg=self._c("primary"), anchor="w")

        def update_export_count(*_args: Any) -> None:
            selected = {c for c, v in cat_vars.items() if v.get()}
            matched = [e for e in self.entries if e.get("category") in selected]
            count_preview_lbl.configure(text=f"{len(matched)} credential(s) match selected categories ({len(selected)}/{len(cat_vars)} categories).")

        def set_all_cats(val: bool) -> None:
            for v in cat_vars.values():
                v.set(val)
            update_export_count()

        tk.Button(cat_hdr, text="Clear", command=lambda: set_all_cats(False), font=(FONT_UI, 8), bg=self._c("surface_alt"), fg=self._c("text"), relief="flat", padx=8, pady=2, cursor="hand2").pack(side="right")
        tk.Button(cat_hdr, text="Select All", command=lambda: set_all_cats(True), font=(FONT_UI, 8, "bold"), bg=self._c("surface_alt"), fg=self._c("primary"), relief="flat", padx=8, pady=2, cursor="hand2").pack(side="right", padx=(0, 6))

        cats_grid = tk.Frame(tab_export, bg=self._c("surface_alt"), padx=10, pady=8)
        cats_grid.pack(fill="x", pady=(0, 8))
        for idx, cname in enumerate(self.categories):
            cvar = tk.BooleanVar(value=True)
            cat_vars[cname] = cvar
            n_in_cat = sum(1 for e in self.entries if e.get("category") == cname)
            tk.Checkbutton(
                cats_grid,
                text=f"{cname} ({n_in_cat})",
                variable=cvar,
                command=update_export_count,
                font=(FONT_UI, 9),
                bg=self._c("surface_alt"),
                fg=self._c("text"),
                activebackground=self._c("surface_alt"),
                activeforeground=self._c("text"),
                selectcolor=self._c("surface"),
                highlightthickness=0,
                anchor="w",
                cursor="hand2",
            ).grid(row=idx // 2, column=idx % 2, sticky="w", padx=(0, 14), pady=2)

        count_preview_lbl.pack(fill="x", pady=(2, 0))
        update_export_count()

        # ---- Actions ----
        def run_import() -> None:
            if self.dek is None:
                return
            path = v_import_path.get().strip().strip('"')
            if not path:
                messagebox.showwarning("No File Selected", "Please select a CSV or Excel file to import.", parent=dlg)
                return
            target_cat = import_cat_combo.get() or (self.categories[0] if self.categories else "General")
            p_idx = import_person_combo.current()
            target_pid = self.people[p_idx]["id"] if 0 <= p_idx < len(self.people) else (self.people[0]["id"] if self.people else "1")

            try:
                parsed, detected_label = VaultTransferService.parse_import_file(
                    path,
                    source="auto",
                    default_category=target_cat,
                    default_person_id=target_pid,
                )
            except Exception as exc:
                messagebox.showerror("Import Failed", str(exc), parent=dlg)
                return

            if not parsed:
                messagebox.showinfo("Nothing to Import", "No credential rows were found in the selected file.", parent=dlg)
                return

            existing_keys = {VaultTransferService.entry_dedup_key(e) for e in self.entries}
            imported = 0
            skipped = 0
            skip_dupes = bool(v_skip_dupes.get())
            for item in parsed:
                dkey = VaultTransferService.entry_dedup_key(item)
                if skip_dupes and dkey in existing_keys:
                    skipped += 1
                    continue
                item["logo_key"] = ImageValidator.match_logo_key(item.get("site_url", ""), item.get("title", ""), self.custom_logos)
                self.db.save_entry(item, self.dek)
                existing_keys.add(dkey)
                imported += 1

            self._on_data_mutated()
            self.reload_data()
            self._build_list_pane()
            self.refresh_entry_list()
            self.render_detail_pane()
            self.show_toast(f"Imported {imported} entries ({detected_label})", parent=self)
            messagebox.showinfo(
                "Import Complete",
                f"Detected format: {detected_label}\nImported: {imported} credential(s)\nSkipped duplicates: {skipped}",
                parent=dlg,
            )
            dlg.destroy()

        def run_export() -> None:
            selected_cats = [c for c, v in cat_vars.items() if v.get()]
            if not selected_cats:
                messagebox.showwarning("No Categories", "Please select at least one category to export.", parent=dlg)
                return
            chosen_set = set(selected_cats)
            to_export = [e for e in self.entries if e.get("category") in chosen_set]
            if not to_export:
                messagebox.showinfo("No Credentials", "No passwords found in the selected categories.", parent=dlg)
                return

            fmt = v_export_fmt.get()
            ext = ".xlsx" if fmt == "xlsx" else ".csv"
            stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M")
            cat_slug = "all_categories" if len(selected_cats) == len(self.categories) else f"{len(selected_cats)}_categories"
            save_path = filedialog.asksaveasfilename(
                title="Save Exported Passwords",
                defaultextension=ext,
                initialfile=f"pass_vault_{cat_slug}_{stamp}{ext}",
                filetypes=[("Excel Workbook", "*.xlsx")] if fmt == "xlsx" else [("CSV Spreadsheet", "*.csv")],
                parent=dlg,
            )
            if not save_path:
                return
            if not messagebox.askyesno(
                "Confirm Plaintext Export",
                f"Export {len(to_export)} password(s) in unencrypted {ext.upper()} format to:\n{save_path}?",
                parent=dlg,
            ):
                return
            try:
                if fmt == "xlsx":
                    cnt = VaultTransferService.export_excel_xlsx(save_path, to_export, self.people)
                else:
                    cnt = VaultTransferService.export_csv(save_path, to_export, self.people)
                self.show_toast(f"Exported {cnt} entries to {os.path.basename(save_path)}", parent=dlg)
                messagebox.showinfo("Export Complete", f"Successfully exported {cnt} credential(s) to:\n{save_path}", parent=dlg)
            except Exception as exc:
                messagebox.showerror("Export Failed", str(exc), parent=dlg)

        action_btn = self._btn(
            footer,
            icon_name="import_white",
            text=" Import File to Vault",
            command=run_import,
            anchor="center",
            compound="left",
            font=(FONT_UI, 10, "bold"),
            bg=self._c("primary"),
            fg=self._c("primary_fg"),
            activebackground=self._c("primary"),
            activeforeground=self._c("primary_fg"),
            relief="flat",
            padx=18,
            pady=9,
            cursor="hand2",
        )
        action_btn.pack(fill="x")
        switch_tab("import")
