"""
Serial Number (IMEI) Tracking UI
Full GSM / Phone Store Command Center:
- Live KPI cards (In Stock, Sold, Active Warranty, Defective / SAV)
- Add IMEI with Dual-SIM (IMEI 1 + IMEI 2), Luhn 15-digit validation, Storage, Condition, Color, Purchase Price, Warranty
- Full Device & Warranty Details Card on double-click
- Quick Sale (deducts stock, logs caisse, blocks already-sold IMEIs, supports French decimal commas)
- Customer Return (restores stock & marks back in_stock) + Defective / SAV status + Printable Warranty Certificate
"""
import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
from datetime import datetime
from serial_number_manager import SerialNumberManager, validate_imei_luhn
import sqlite3
from database import DB_NAME, get_db_connection
from table_styling import create_styled_table, add_placeholder_rows, clear_and_fill_placeholders


class SerialNumberTrackingWindow:
    """Main IMEI/Serial Number tracking window for GSM & electronics stores."""

    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("📱 Gestion des Numéros de Série (IMEI) — Mode GSM")
        sw = self.window.winfo_screenwidth()
        sh = self.window.winfo_screenheight()
        self.window.geometry(f"{sw}x{max(sh - 60, 720)}+0+0")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#f1f5f9")
        self._search_after_id = None

        self.create_ui()
        self.load_data()

    def create_ui(self):
        # 1. KPI Summary Strip (clean Datly white cards with soft #e2e8f0 hairline border)
        kpi_frame = tk.Frame(self.window, bg="#f1f5f9", pady=12)
        kpi_frame.pack(fill="x", padx=20)
        self.kpi_labels = {}
        kpi_defs = [
            ("in_stock", "EN STOCK", "#0f172a", "📱"),
            ("sold", "VENDUS", "#0f172a", "💰"),
            ("warranty_active", "GARANTIE ACTIVE", "#0f172a", "🛡️"),
            ("defective", "DÉFECTUEUX / SAV", "#b91c1c", "🔧"),
        ]
        for idx, (key, title, color, icon) in enumerate(kpi_defs):
            card = tk.Frame(
                kpi_frame, bg="#ffffff", bd=0,
                highlightthickness=1, highlightbackground="#e2e8f0",
                padx=16, pady=12
            )
            card.grid(row=0, column=idx, sticky="ew", padx=(0 if idx == 0 else 12, 0))
            kpi_frame.columnconfigure(idx, weight=1)
            tk.Label(card, text=f"{icon}  {title}", font=("Segoe UI", 8, "bold"), bg="#ffffff", fg="#64748b").pack(anchor="w")
            lbl = tk.Label(card, text="0", font=("Segoe UI", 20, "bold"), bg="#ffffff", fg=color)
            lbl.pack(anchor="w", pady=(2, 0))
            self.kpi_labels[key] = lbl

        # 2. Filter / Action Bar (clean two-zone toolbar)
        filter_frame = tk.Frame(
            self.window, bg="#ffffff", pady=10, padx=14, bd=0,
            highlightthickness=1, highlightbackground="#e2e8f0"
        )
        filter_frame.pack(fill="x", padx=20, pady=(0, 10))

        # Left: live search + clear + status filter
        left_bar = tk.Frame(filter_frame, bg="#ffffff")
        left_bar.pack(side="left", fill="x")

        tk.Label(left_bar, text="🔍", bg="#ffffff", fg="#64748b", font=("Segoe UI", 11)).pack(side="left", padx=(0, 4))
        self.search_var = tk.StringVar()
        search_entry = tk.Entry(
            left_bar, textvariable=self.search_var, width=26, font=("Segoe UI", 10),
            bg="#f8fafc", fg="#0f172a", insertbackground="#0f172a",
            relief="flat", bd=0, highlightthickness=1, highlightbackground="#cbd5e1", highlightcolor="#2563eb"
        )
        search_entry.pack(side="left", padx=(0, 4), ipady=5)
        search_entry.bind("<Return>", lambda _e: self.load_data())
        search_entry.bind("<KeyRelease>", self._on_search_key)

        tk.Button(
            left_bar, text="✕", bg="#f1f5f9", fg="#64748b", font=("Segoe UI", 10, "bold"),
            relief="flat", bd=0, highlightthickness=0, cursor="hand2",
            command=self._clear_search, padx=11, pady=8
        ).pack(side="left", padx=(0, 10))

        tk.Label(left_bar, text="Statut:", bg="#ffffff", fg="#475569", font=("Segoe UI", 9, "bold")).pack(side="left", padx=(0, 5))
        self.status_filter = ttk.Combobox(
            left_bar, width=12, state="readonly",
            values=["Tous", "En Stock", "Vendu", "Réservé", "Défectueux"]
        )
        self.status_filter.pack(side="left")
        self.status_filter.current(0)
        self.status_filter.bind("<<ComboboxSelected>>", lambda _e: self.load_data())

        # Right: cohesive 3-tone Datly toolbar (Primary Blue, Neutral Slate, Soft Danger)
        right_bar = tk.Frame(filter_frame, bg="#ffffff")
        right_bar.pack(side="right")

        def toolbar_btn(text, role, cmd, padx=12):
            if role == "primary":
                bg, fg, abg = "#2563eb", "#ffffff", "#1d4ed8"
            elif role == "danger":
                bg, fg, abg = "#fee2e2", "#b91c1c", "#fecaca"
            else:
                bg, fg, abg = "#f1f5f9", "#1e293b", "#e2e8f0"
            tk.Button(
                right_bar, text=text, bg=bg, fg=fg,
                activebackground=abg, activeforeground=fg,
                font=("Segoe UI", 10, "bold" if role == "primary" else "normal"),
                relief="flat", bd=0, highlightthickness=0,
                cursor="hand2", command=cmd, padx=padx, pady=9
            ).pack(side="right", padx=3)

        toolbar_btn("+ Ajouter IMEI", "primary", self.add_imei_dialog, padx=15)
        toolbar_btn("Vendre", "secondary", self.quick_sale)
        toolbar_btn("Modifier", "secondary", self.edit_imei_dialog)
        toolbar_btn("Réserver", "secondary", self.mark_reserved)
        toolbar_btn("Retour", "secondary", self.return_to_stock)
        toolbar_btn("Garantie", "secondary", self.show_warranty_certificate)
        toolbar_btn("SAV", "danger", self.mark_defective)
        toolbar_btn("Supprimer", "danger", self.delete_imei)
        toolbar_btn("Exporter", "secondary", self.export_excel)
        toolbar_btn("🔄", "secondary", self.load_data, padx=12)

        # 3. Table Section
        table_container = tk.Frame(
            self.window, bg="#ffffff", bd=0,
            highlightthickness=1, highlightbackground="#e2e8f0"
        )
        table_container.pack(fill="both", expand=True, padx=20, pady=(0, 16))

        cols = ("ID", "IMEI 1", "IMEI 2", "PRODUIT", "STOCKAGE", "COULEUR", "ÉTAT", "STATUT", "CLIENT", "VENTE", "FIN GARANTIE")
        widths = [45, 140, 130, 190, 78, 85, 78, 92, 145, 92, 98]

        self.tree, vsb, hsb, table_scroll_container = create_styled_table(table_container, cols, widths)
        table_scroll_container.pack(fill="both", expand=True)

        self.tree.tag_configure("in_stock", background="#dcfce7")
        self.tree.tag_configure("sold", background="#f1f5f9")
        self.tree.tag_configure("reserved", background="#fef3c7")
        self.tree.tag_configure("defective", background="#fee2e2")

        self.tree.bind("<Double-1>", self.show_details)
        self.tree.bind("<Button-3>", self.show_menu)
        self.tree.bind("<Button-2>", self.show_menu)
        self.tree.bind("<Control-Button-1>", self.show_menu)

    def _on_search_key(self, _event=None):
        if self._search_after_id:
            try:
                self.window.after_cancel(self._search_after_id)
            except Exception:
                pass
        self._search_after_id = self.window.after(220, self.load_data)

    def _clear_search(self):
        self.search_var.set("")
        self.status_filter.current(0)
        self.load_data()

    def _get_selected_id(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Sélection", "Veuillez sélectionner un appareil / IMEI dans la liste.", parent=self.window)
            return None
        vals = self.tree.item(sel[0], "values")
        if not vals or not str(vals[0]).strip().isdigit():
            return None
        return int(vals[0])

    def load_data(self):
        clear_and_fill_placeholders(self.tree)
        try:
            search = self.search_var.get().strip()
            status = self.status_filter.get()
            filters = {}
            if search:
                filters["search"] = search
            if status != "Tous":
                status_map = {
                    "En Stock": "in_stock",
                    "Vendu": "sold",
                    "Réservé": "reserved",
                    "Défectueux": "defective",
                }
                filters["status"] = status_map.get(status)

            rows = SerialNumberManager.get_all_serials(filters)
            stats = SerialNumberManager.get_statistics()
            for k, lbl in self.kpi_labels.items():
                lbl.config(text=str(stats.get(k, 0)))

            for item in self.tree.get_children():
                self.tree.delete(item)

            if not rows:
                add_placeholder_rows(self.tree)
            else:
                for row in rows:
                    sid = row.get("id")
                    imei1 = row.get("imei") or row.get("serial_number") or "N/A"
                    imei2 = row.get("imei2") or "-"
                    name = row.get("product_name") or "Article Inconnu"
                    storage = row.get("storage") or "-"
                    color = row.get("color") or "-"
                    cond = row.get("condition") or "Neuf"
                    raw_status = str(row.get("status") or "in_stock").lower()
                    status_display = {
                        "in_stock": "EN STOCK",
                        "sold": "VENDU",
                        "reserved": "RÉSERVÉ",
                        "defective": "DÉFECTUEUX",
                    }.get(raw_status, raw_status.upper())
                    client = row.get("customer_name") or "-"
                    sale_date = row.get("sale_date") or "-"
                    w_end = row.get("warranty_end_date") or f"{row.get('warranty_months', 12)} mois"

                    self.tree.insert("", "end", values=(
                        sid, imei1, imei2, name, storage, color, cond, status_display, client, sale_date, w_end
                    ), tags=(raw_status,))
        except Exception as e:
            print(f"Error loading serials: {e}")
            messagebox.showerror("Erreur", f"Erreur lors du chargement: {e}", parent=self.window)

    def export_excel(self):
        from export_utils import export_treeview_to_csv
        export_treeview_to_csv(self.tree, "stock_imei_serials", self.window)

    def add_imei_dialog(self):
        AddIMEIDialog(self.window, callback=self.load_data)

    def edit_imei_dialog(self):
        sid = self._get_selected_id()
        if not sid:
            return
        rec = SerialNumberManager.get_by_id(sid)
        if not rec:
            messagebox.showerror("Erreur", "Appareil introuvable.", parent=self.window)
            return
        AddIMEIDialog(self.window, callback=self.load_data, edit_record=rec)

    def delete_imei(self):
        sid = self._get_selected_id()
        if not sid:
            return
        rec = SerialNumberManager.get_by_id(sid)
        if not rec:
            return
        if str(rec.get("status") or "").lower() == "sold":
            messagebox.showwarning(
                "Action Bloquée",
                "Impossible de supprimer un appareil déjà VENDU.\nUtilisez 'Retour' d'abord pour conserver l'historique comptable.",
                parent=self.window,
            )
            return
        imei_lbl = rec.get("imei") or rec.get("serial_number") or f"#{sid}"
        if messagebox.askyesno("Supprimer IMEI", f"Supprimer définitivement l'IMEI {imei_lbl} ?", parent=self.window):
            res = SerialNumberManager.delete_serial(sid)
            if res.get("success"):
                self.load_data()
            else:
                messagebox.showerror("Erreur", res.get("error", "Erreur inconnue"), parent=self.window)

    def show_details(self, _event=None):
        sid = self._get_selected_id()
        if not sid:
            return
        rec = SerialNumberManager.get_by_id(sid)
        if not rec:
            return
        w_end = rec.get("warranty_end_date")
        w_status = "Non activée (En stock)"
        if rec.get("status") == "sold" and w_end:
            try:
                days_left = (datetime.strptime(str(w_end)[:10], "%Y-%m-%d") - datetime.now()).days
                w_status = f"✅ ACTIVE ({days_left} jours restants)" if days_left >= 0 else f"❌ EXPIRÉE depuis {abs(days_left)} jours"
            except Exception:
                w_status = f"Fin : {w_end}"

        info = (
            f"📱 FICHE APPAREIL / IMEI #{rec.get('id')}\n"
            f"{'=' * 42}\n"
            f"Produit : {rec.get('stock_product_name') or rec.get('product_name') or '-'}\n"
            f"IMEI 1 : {rec.get('imei') or rec.get('serial_number') or '-'}\n"
            f"IMEI 2 : {rec.get('imei2') or '-'}\n"
            f"Stockage : {rec.get('storage') or '-'}  |  Couleur : {rec.get('color') or '-'}  |  État : {rec.get('condition') or 'Neuf'}\n"
            f"Statut : {str(rec.get('status') or 'in_stock').upper()}\n"
            f"Prix Achat : {float(rec.get('purchase_price') or 0):.3f} DT  (le {rec.get('purchase_date') or '-'})\n"
            f"{'-' * 42}\n"
            f"Client : {rec.get('customer_name') or '-'}  (Tél: {rec.get('customer_phone') or '-'})\n"
            f"Date Vente : {rec.get('sale_date') or '-'}  |  Prix Vente : {float(rec.get('sale_price') or 0):.3f} DT\n"
            f"N° Facture : {rec.get('invoice_number') or '-'}\n"
            f"Garantie : {rec.get('warranty_months') or 12} mois — {w_status}\n"
            f"Notes : {rec.get('notes') or '-'}"
        )
        messagebox.showinfo("Fiche Appareil GSM", info, parent=self.window)

    def show_warranty_certificate(self):
        sid = self._get_selected_id()
        if not sid:
            return
        rec = SerialNumberManager.get_by_id(sid)
        if not rec:
            return
        if str(rec.get("status") or "").lower() != "sold":
            messagebox.showwarning(
                "Garantie Non Activée",
                "Cet appareil n'a pas encore été vendu.\nLe certificat de garantie est généré une fois la vente effectuée.",
                parent=self.window,
            )
            return
        cert = (
            f"📜 CERTIFICAT DE GARANTIE GSM\n"
            f"========================================\n"
            f"Appareil : {rec.get('stock_product_name') or rec.get('product_name') or '-'}\n"
            f"IMEI 1   : {rec.get('imei') or rec.get('serial_number') or '-'}\n"
            f"IMEI 2   : {rec.get('imei2') or '-'}\n"
            f"Stockage : {rec.get('storage') or '-'}  |  Couleur : {rec.get('color') or '-'}\n"
            f"Client   : {rec.get('customer_name') or 'Passager'}  ({rec.get('customer_phone') or '-'})\n"
            f"Achat le : {rec.get('sale_date') or '-'}\n"
            f"Garantie : {rec.get('warranty_months') or 12} mois (jusqu'au {rec.get('warranty_end_date') or '-'})\n"
            f"Facture  : {rec.get('invoice_number') or '-'}\n"
            f"========================================\n"
            f"(Copié dans le presse-papiers pour impression)"
        )
        try:
            self.window.clipboard_clear()
            self.window.clipboard_append(cert)
        except Exception:
            pass
        messagebox.showinfo("Certificat de Garantie", cert, parent=self.window)

    def show_menu(self, event):
        row_id = self.tree.identify_row(event.y)
        if row_id:
            self.tree.selection_set(row_id)
        selection = self.tree.selection()
        if not selection:
            return
        vals = self.tree.item(selection[0], "values")
        if not vals or not str(vals[0]).strip().isdigit():
            return
        menu = tk.Menu(self.window, tearoff=0)
        menu.add_command(label="🔍 Fiche Détaillée", command=self.show_details)
        menu.add_command(label="✏️ Modifier l'IMEI", command=self.edit_imei_dialog)
        menu.add_command(label="💰 Vendre Appareil", command=self.quick_sale)
        menu.add_command(label="📌 Réserver Appareil", command=self.mark_reserved)
        menu.add_command(label="📜 Certificat de Garantie", command=self.show_warranty_certificate)
        menu.add_separator()
        menu.add_command(label="↩️ Retour Client / Remettre en Stock", command=self.return_to_stock)
        menu.add_command(label="🔧 Marquer Défectueux / SAV", command=self.mark_defective)
        menu.add_separator()
        menu.add_command(label="🗑️ Supprimer l'IMEI", command=self.delete_imei)
        menu.post(event.x_root, event.y_root)

    def quick_sale(self):
        sid = self._get_selected_id()
        if not sid:
            return
        rec = SerialNumberManager.get_by_id(sid)
        if not rec:
            return
        status = str(rec.get("status") or "in_stock").lower()
        if status == "sold":
            messagebox.showwarning("Déjà Vendu", "Cet appareil est déjà marqué comme VENDU !", parent=self.window)
            return
        if status == "defective":
            messagebox.showwarning(
                "Appareil Défectueux / SAV",
                "Cet appareil est marqué DÉFECTUEUX / SAV.\nRemettez-le d'abord en stock avant de le vendre.",
                parent=self.window,
            )
            return
        if status == "reserved":
            if not messagebox.askyesno(
                "Appareil Réservé",
                "Cet appareil est actuellement RÉSERVÉ.\nVoulez-vous quand même procéder à sa vente ?",
                parent=self.window,
            ):
                return
        QuickSaleDialog(self.window, sid, self.load_data)

    def mark_reserved(self):
        sid = self._get_selected_id()
        if not sid:
            return
        rec = SerialNumberManager.get_by_id(sid)
        if not rec:
            return
        status = str(rec.get("status") or "in_stock").lower()
        if status != "in_stock":
            messagebox.showwarning(
                "Action Impossible",
                "Seul un appareil EN STOCK peut être réservé.",
                parent=self.window,
            )
            return
        if messagebox.askyesno("Réserver Appareil", "Marquer cet appareil comme RÉSERVÉ ?", parent=self.window):
            res = SerialNumberManager.update_status(sid, "reserved", note="Réservé client", restore_stock=False)
            if res.get("success"):
                self.load_data()
            else:
                messagebox.showerror("Erreur", res.get("error", "Erreur inconnue"), parent=self.window)

    def return_to_stock(self):
        sid = self._get_selected_id()
        if not sid:
            return
        rec = SerialNumberManager.get_by_id(sid)
        if not rec:
            return
        status = str(rec.get("status") or "in_stock").lower()
        if status == "in_stock":
            messagebox.showinfo("Déjà en Stock", "Cet appareil est déjà EN STOCK.", parent=self.window)
            return
        msg = (
            "Remettre cet IMEI en stock ?\n(+1 sur le stock produit et réinitialisation de la vente)"
            if status == "sold"
            else "Remettre cet appareil en stock (+1 si retour SAV) ?"
        )
        if messagebox.askyesno("Retour en Stock", msg, parent=self.window):
            res = SerialNumberManager.update_status(sid, "in_stock", note="Retour en stock", restore_stock=True)
            if res.get("success"):
                messagebox.showinfo("Succès", "Appareil remis en stock.", parent=self.window)
                self.load_data()
            else:
                messagebox.showerror("Erreur", res.get("error", "Erreur inconnue"), parent=self.window)

    def mark_defective(self):
        sid = self._get_selected_id()
        if not sid:
            return
        rec = SerialNumberManager.get_by_id(sid)
        if not rec:
            return
        if str(rec.get("status") or "").lower() == "defective":
            messagebox.showinfo("Déjà en SAV", "Cet appareil est déjà marqué DÉFECTUEUX / SAV.", parent=self.window)
            return
        if messagebox.askyesno("SAV / Défectueux", "Marquer cet appareil comme DÉFECTUEUX / SAV ?", parent=self.window):
            res = SerialNumberManager.update_status(sid, "defective", note="Envoyé SAV", restore_stock=False)
            if res.get("success"):
                self.load_data()
            else:
                messagebox.showerror("Erreur", res.get("error", "Erreur inconnue"), parent=self.window)


def _center_dialog(dialog, width, height):
    dialog.update_idletasks()
    w = max(width, dialog.winfo_reqwidth() + 8)
    h = max(height, dialog.winfo_reqheight() + 12)
    sw = dialog.winfo_screenwidth()
    sh = dialog.winfo_screenheight()
    x = max(20, (sw - w) // 2)
    y = max(40, (sh - h) // 2 - 30)
    dialog.geometry(f"{w}x{h}+{x}+{y}")


class AddIMEIDialog:
    def __init__(self, parent, callback=None, edit_record=None):
        self.callback = callback
        self.edit_record = edit_record
        self.products = []
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(
            "Modifier un Appareil / IMEI — Datly" if edit_record else "Ajouter un Appareil / IMEI — Datly"
        )
        self.dialog.configure(bg="#f1f5f9")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()

        self.create_ui()
        self.load_products()
        if self.edit_record:
            self._prefill_edit_record()
        _center_dialog(self.dialog, 660, 510)
        self.dialog.bind("<Escape>", lambda _e: self.dialog.destroy())
        self.imei_entry.focus_set()

    def _styled_entry(self, parent, default="", font_size=10):
        e = tk.Entry(
            parent,
            font=("Segoe UI", font_size),
            bg="#ffffff",
            fg="#0f172a",
            insertbackground="#0f172a",
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground="#cbd5e1",
            highlightcolor="#2563eb",
        )
        if default:
            e.insert(0, default)
        return e

    def create_ui(self):
        is_edit = bool(self.edit_record)
        # Modern Datly deep-slate header
        header = tk.Frame(self.dialog, bg="#0f172a", height=64)
        header.pack(fill="x")
        header.pack_propagate(False)

        hdr_inner = tk.Frame(header, bg="#0f172a")
        hdr_inner.pack(fill="both", expand=True, padx=22, pady=10)

        badge = tk.Label(
            hdr_inner, text="✏️" if is_edit else "📱", font=("Segoe UI", 15),
            bg="#2563eb", fg="white", width=3, pady=3
        )
        badge.pack(side="left", padx=(0, 12))

        title_box = tk.Frame(hdr_inner, bg="#0f172a")
        title_box.pack(side="left", fill="y")
        tk.Label(
            title_box,
            text=f"Modifier Appareil / IMEI #{self.edit_record['id']}" if is_edit else "Enregistrement Appareil / IMEI",
            font=("Segoe UI", 13, "bold"), bg="#0f172a", fg="#ffffff"
        ).pack(anchor="w")
        tk.Label(
            title_box,
            text="Corrigez les caractéristiques de l'appareil" if is_edit else "Associez un numéro de série GSM à un article du stock",
            font=("Segoe UI", 9), bg="#0f172a", fg="#94a3b8"
        ).pack(anchor="w")

        # Main card area
        body = tk.Frame(self.dialog, bg="#f1f5f9", padx=20, pady=16)
        body.pack(fill="both", expand=True)

        card = tk.Frame(
            body, bg="#ffffff", bd=0,
            highlightthickness=1, highlightbackground="#e2e8f0",
            padx=22, pady=18
        )
        card.pack(fill="both", expand=True)

        # Row 1: Product (full width)
        tk.Label(
            card, text="PRODUIT (STOCK)", font=("Segoe UI", 8, "bold"),
            bg="#ffffff", fg="#475569"
        ).pack(anchor="w")
        self.product_cb = ttk.Combobox(card, font=("Segoe UI", 10), state="readonly")
        self.product_cb.pack(fill="x", pady=(4, 14), ipady=3)

        # Row 2: IMEI 1 & IMEI 2 side-by-side
        row_imei = tk.Frame(card, bg="#ffffff")
        row_imei.pack(fill="x", pady=(0, 12))
        row_imei.columnconfigure(0, weight=1, uniform="imei")
        row_imei.columnconfigure(1, weight=1, uniform="imei")

        col_i1 = tk.Frame(row_imei, bg="#ffffff")
        col_i1.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        tk.Label(
            col_i1, text="IMEI 1 PRINCIPAL * (15 CHIFFRES)", font=("Segoe UI", 8, "bold"),
            bg="#ffffff", fg="#475569"
        ).pack(anchor="w")
        self.imei_entry = self._styled_entry(col_i1)
        self.imei_entry.pack(fill="x", pady=(4, 2), ipady=6)
        self.lbl_luhn = tk.Label(
            col_i1, text="Scannez ou saisissez l'IMEI", font=("Segoe UI", 8),
            bg="#ffffff", fg="#94a3b8"
        )
        self.lbl_luhn.pack(anchor="w")
        self.imei_entry.bind("<KeyRelease>", self._check_luhn_live)

        col_i2 = tk.Frame(row_imei, bg="#ffffff")
        col_i2.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        tk.Label(
            col_i2, text="IMEI 2 (DUAL-SIM — OPTIONNEL)", font=("Segoe UI", 8, "bold"),
            bg="#ffffff", fg="#475569"
        ).pack(anchor="w")
        self.imei2_entry = self._styled_entry(col_i2)
        self.imei2_entry.pack(fill="x", pady=(4, 2), ipady=6)
        tk.Label(
            col_i2, text="Laissez vide si appareil simple SIM", font=("Segoe UI", 8),
            bg="#ffffff", fg="#94a3b8"
        ).pack(anchor="w")

        # Row 3: Stockage | État | Couleur (3 columns)
        row_spec = tk.Frame(card, bg="#ffffff")
        row_spec.pack(fill="x", pady=(0, 14))
        row_spec.columnconfigure(0, weight=1, uniform="spec")
        row_spec.columnconfigure(1, weight=1, uniform="spec")
        row_spec.columnconfigure(2, weight=1, uniform="spec")

        c1 = tk.Frame(row_spec, bg="#ffffff")
        c1.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        tk.Label(c1, text="STOCKAGE", font=("Segoe UI", 8, "bold"), bg="#ffffff", fg="#475569").pack(anchor="w")
        self.storage_cb = ttk.Combobox(
            c1, values=["32 Go", "64 Go", "128 Go", "256 Go", "512 Go", "1 To"], font=("Segoe UI", 10)
        )
        self.storage_cb.set("128 Go")
        self.storage_cb.pack(fill="x", pady=(4, 0), ipady=3)

        c2 = tk.Frame(row_spec, bg="#ffffff")
        c2.grid(row=0, column=1, sticky="nsew", padx=8)
        tk.Label(c2, text="ÉTAT", font=("Segoe UI", 8, "bold"), bg="#ffffff", fg="#475569").pack(anchor="w")
        self.condition_cb = ttk.Combobox(
            c2, values=["Neuf", "Occasion", "Reconditionné"], state="readonly", font=("Segoe UI", 10)
        )
        self.condition_cb.set("Neuf")
        self.condition_cb.pack(fill="x", pady=(4, 0), ipady=3)

        c3 = tk.Frame(row_spec, bg="#ffffff")
        c3.grid(row=0, column=2, sticky="nsew", padx=(8, 0))
        tk.Label(c3, text="COULEUR", font=("Segoe UI", 8, "bold"), bg="#ffffff", fg="#475569").pack(anchor="w")
        self.color_entry = self._styled_entry(c3)
        self.color_entry.pack(fill="x", pady=(4, 0), ipady=6)

        # Row 4: Prix d'Achat | Garantie (2 columns)
        row_fin = tk.Frame(card, bg="#ffffff")
        row_fin.pack(fill="x", pady=(0, 8))
        row_fin.columnconfigure(0, weight=1, uniform="fin")
        row_fin.columnconfigure(1, weight=1, uniform="fin")

        f1 = tk.Frame(row_fin, bg="#ffffff")
        f1.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        tk.Label(f1, text="PRIX D'ACHAT (DT)", font=("Segoe UI", 8, "bold"), bg="#ffffff", fg="#475569").pack(anchor="w")
        self.purchase_price_entry = self._styled_entry(f1, "0.000")
        self.purchase_price_entry.pack(fill="x", pady=(4, 0), ipady=6)

        f2 = tk.Frame(row_fin, bg="#ffffff")
        f2.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        tk.Label(f2, text="GARANTIE (MOIS)", font=("Segoe UI", 8, "bold"), bg="#ffffff", fg="#475569").pack(anchor="w")
        self.warranty_entry = self._styled_entry(f2, "12")
        self.warranty_entry.pack(fill="x", pady=(4, 0), ipady=6)

        # Optional stock increment checkbox (Add mode only)
        self.inc_stock_var = tk.BooleanVar(value=False)
        if not is_edit:
            tk.Checkbutton(
                card, text="Incrémenter la quantité en stock (+1) pour ce produit",
                variable=self.inc_stock_var, bg="#ffffff", fg="#334155",
                activebackground="#ffffff", font=("Segoe UI", 9), cursor="hand2"
            ).pack(anchor="w", pady=(4, 0))

        # Clean footer bar with side-by-side actions
        sep = tk.Frame(self.dialog, bg="#e2e8f0", height=1)
        sep.pack(fill="x")
        footer = tk.Frame(self.dialog, bg="#ffffff", padx=22, pady=12)
        footer.pack(fill="x")

        save_text = "✓  Mettre à jour" if is_edit else "✓  Enregistrer l'IMEI"
        tk.Button(
            footer, text=save_text, font=("Segoe UI", 10, "bold"),
            bg="#2563eb", fg="#ffffff",
            activebackground="#1d4ed8", activeforeground="#ffffff",
            relief="flat", bd=0, highlightthickness=0, cursor="hand2",
            command=self.save, padx=22, pady=9
        ).pack(side="right")

        tk.Button(
            footer, text="Annuler", font=("Segoe UI", 10),
            bg="#f1f5f9", fg="#334155", activebackground="#e2e8f0", activeforeground="#0f172a",
            relief="flat", bd=0, highlightthickness=0, cursor="hand2",
            command=self.dialog.destroy, padx=18, pady=9
        ).pack(side="right", padx=(0, 10))

    def _prefill_edit_record(self):
        rec = self.edit_record
        pid = rec.get("product_id")
        if pid and self.products:
            for i, p in enumerate(self.products):
                if p[0] == pid:
                    self.product_cb.current(i)
                    break
        self.imei_entry.delete(0, "end")
        self.imei_entry.insert(0, rec.get("imei") or rec.get("serial_number") or "")
        self.imei2_entry.delete(0, "end")
        if rec.get("imei2"):
            self.imei2_entry.insert(0, rec.get("imei2"))
        if rec.get("storage"):
            self.storage_cb.set(rec.get("storage"))
        if rec.get("condition"):
            self.condition_cb.set(rec.get("condition"))
        self.color_entry.delete(0, "end")
        if rec.get("color"):
            self.color_entry.insert(0, rec.get("color"))
        self.purchase_price_entry.delete(0, "end")
        self.purchase_price_entry.insert(0, f"{float(rec.get('purchase_price') or 0):.3f}")
        self.warranty_entry.delete(0, "end")
        self.warranty_entry.insert(0, str(rec.get("warranty_months") if rec.get("warranty_months") is not None else 12))
        self._check_luhn_live()

    def _check_luhn_live(self, _e=None):
        val = self.imei_entry.get().strip()
        if not val:
            self.lbl_luhn.config(text="Scannez ou saisissez l'IMEI", fg="#94a3b8")
        elif len(val) == 15 and val.isdigit():
            if validate_imei_luhn(val):
                self.lbl_luhn.config(text="✓ IMEI 15 chiffres valide (Luhn OK)", fg="#10b981")
            else:
                self.lbl_luhn.config(text="⚠ Chiffre Luhn inhabituel (vérifiez)", fg="#f59e0b")
        else:
            self.lbl_luhn.config(text=f"Saisie en cours ({len(val)}/15 chiffres)", fg="#64748b")

    def load_products(self):
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id, product_name, barcode FROM stock ORDER BY product_name")
            self.products = cursor.fetchall()
            values = [f"{p[1]} ({p[2]})" for p in self.products]
            self.product_cb["values"] = values
            if values:
                self.product_cb.current(0)
        except Exception as e:
            print(f"Error loading products: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def save(self):
        if not self.products:
            messagebox.showwarning(
                "Stock Vide",
                "Aucun article trouvé dans le stock.\nAjoutez d'abord le modèle de téléphone dans le module ARTICLES / STOCK.",
                parent=self.dialog,
            )
            return
        idx = self.product_cb.current()
        if idx < 0:
            messagebox.showwarning("Attention", "Veuillez sélectionner un produit.", parent=self.dialog)
            return

        imei = self.imei_entry.get().strip()
        imei2 = self.imei2_entry.get().strip()
        color = self.color_entry.get().strip()
        warranty_str = self.warranty_entry.get().strip()
        p_price_str = self.purchase_price_entry.get().strip()

        if not imei:
            messagebox.showwarning("Attention", "L'IMEI est obligatoire.", parent=self.dialog)
            return

        # Warn on malformed or invalid-Luhn IMEI before saving
        if not (len(imei) == 15 and imei.isdigit() and validate_imei_luhn(imei)):
            if not messagebox.askyesno(
                "Vérification IMEI",
                f"L'IMEI saisi ({imei}) ne correspond pas au format GSM standard 15 chiffres (Luhn).\n\nVoulez-vous l'enregistrer quand même (ex: numéro de série non-GSM) ?",
                parent=self.dialog,
            ):
                return

        try:
            p_price_val = float((p_price_str or "0").replace(",", "."))
            if p_price_val < 0:
                messagebox.showwarning("Attention", "Le prix d'achat ne peut pas être négatif.", parent=self.dialog)
                return
        except ValueError:
            messagebox.showwarning("Attention", "Le prix d'achat doit être un nombre valide.", parent=self.dialog)
            return

        try:
            warranty_val = int(warranty_str) if warranty_str else 12
            if warranty_val < 0:
                messagebox.showwarning("Attention", "La garantie (mois) ne peut pas être négative.", parent=self.dialog)
                return
        except ValueError:
            messagebox.showwarning("Attention", "La garantie (mois) doit être un entier valide.", parent=self.dialog)
            return

        product_id = self.products[idx][0]
        product_name = self.products[idx][1]
        try:
            data = {
                "product_id": product_id,
                "product_name": product_name,
                "serial_number": imei,
                "imei": imei,
                "imei2": imei2 or None,
                "color": color,
                "storage": self.storage_cb.get().strip(),
                "condition": self.condition_cb.get().strip() or "Neuf",
                "purchase_price": p_price_val,
                "warranty_months": warranty_val,
                "status": "in_stock",
                "increment_stock": bool(self.inc_stock_var.get()) if not self.edit_record else False,
            }
            if self.edit_record:
                result = SerialNumberManager.update_serial(self.edit_record["id"], data)
                ok_msg = "IMEI mis à jour avec succès."
            else:
                result = SerialNumberManager.add_serial(data)
                ok_msg = "IMEI enregistré avec succès."
            if result.get("success"):
                messagebox.showinfo("Succès", ok_msg, parent=self.dialog)
                self.dialog.destroy()
                if self.callback:
                    self.callback()
            else:
                messagebox.showerror("Erreur", result.get("error", "Erreur inconnue"), parent=self.dialog)
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de l'enregistrement: {e}", parent=self.dialog)


class QuickSaleDialog:
    def __init__(self, parent, serial_id, callback=None):
        self.serial_id = serial_id
        self.callback = callback
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Vente Rapide (IMEI) — Datly")
        self.dialog.configure(bg="#f1f5f9")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()

        rec = SerialNumberManager.get_by_id(serial_id)
        subtitle = "Déduit le stock (-1) et enregistre la vente en caisse"
        if rec:
            imei_txt = rec.get("imei") or rec.get("serial_number") or ""
            prod_txt = rec.get("stock_product_name") or rec.get("product_name") or ""
            if prod_txt or imei_txt:
                subtitle = f"{prod_txt}  •  IMEI {imei_txt}".strip(" •")

        # Deep-slate header
        header = tk.Frame(self.dialog, bg="#0f172a", height=62)
        header.pack(fill="x")
        header.pack_propagate(False)

        hdr_inner = tk.Frame(header, bg="#0f172a")
        hdr_inner.pack(fill="both", expand=True, padx=22, pady=10)

        tk.Label(
            hdr_inner, text="💰", font=("Segoe UI", 14),
            bg="#2563eb", fg="white", width=3, pady=3
        ).pack(side="left", padx=(0, 12))

        title_box = tk.Frame(hdr_inner, bg="#0f172a")
        title_box.pack(side="left", fill="y")
        tk.Label(
            title_box, text="Vente Rapide Appareil GSM",
            font=("Segoe UI", 13, "bold"), bg="#0f172a", fg="#ffffff"
        ).pack(anchor="w")
        tk.Label(
            title_box, text=subtitle, font=("Segoe UI", 9),
            bg="#0f172a", fg="#94a3b8"
        ).pack(anchor="w")

        # Card body
        body = tk.Frame(self.dialog, bg="#f1f5f9", padx=20, pady=16)
        body.pack(fill="both", expand=True)

        card = tk.Frame(
            body, bg="#ffffff", bd=0,
            highlightthickness=1, highlightbackground="#e2e8f0",
            padx=22, pady=18
        )
        card.pack(fill="both", expand=True)

        def styled_entry(parent_frame, default=""):
            e = tk.Entry(
                parent_frame, font=("Segoe UI", 10),
                bg="#ffffff", fg="#0f172a", insertbackground="#0f172a",
                relief="flat", bd=0,
                highlightthickness=1, highlightbackground="#cbd5e1", highlightcolor="#2563eb"
            )
            if default:
                e.insert(0, default)
            return e

        # Row 1: Client | Téléphone
        r1 = tk.Frame(card, bg="#ffffff")
        r1.pack(fill="x", pady=(0, 14))
        r1.columnconfigure(0, weight=1, uniform="qs1")
        r1.columnconfigure(1, weight=1, uniform="qs1")

        c_left = tk.Frame(r1, bg="#ffffff")
        c_left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        tk.Label(c_left, text="NOM CLIENT *", font=("Segoe UI", 8, "bold"), bg="#ffffff", fg="#475569").pack(anchor="w")
        self.customer = styled_entry(c_left)
        self.customer.pack(fill="x", pady=(4, 0), ipady=6)

        c_right = tk.Frame(r1, bg="#ffffff")
        c_right.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        tk.Label(c_right, text="TÉLÉPHONE", font=("Segoe UI", 8, "bold"), bg="#ffffff", fg="#475569").pack(anchor="w")
        self.phone = styled_entry(c_right)
        self.phone.pack(fill="x", pady=(4, 0), ipady=6)

        # Row 2: Prix | Garantie
        r2 = tk.Frame(card, bg="#ffffff")
        r2.pack(fill="x", pady=(0, 14))
        r2.columnconfigure(0, weight=1, uniform="qs2")
        r2.columnconfigure(1, weight=1, uniform="qs2")

        p_left = tk.Frame(r2, bg="#ffffff")
        p_left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        tk.Label(p_left, text="PRIX DE VENTE (DT) *", font=("Segoe UI", 8, "bold"), bg="#ffffff", fg="#475569").pack(anchor="w")
        self.price = styled_entry(p_left)
        self.price.pack(fill="x", pady=(4, 0), ipady=6)

        p_right = tk.Frame(r2, bg="#ffffff")
        p_right.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        tk.Label(p_right, text="GARANTIE (MOIS)", font=("Segoe UI", 8, "bold"), bg="#ffffff", fg="#475569").pack(anchor="w")
        self.warranty = styled_entry(p_right, "12")
        self.warranty.pack(fill="x", pady=(4, 0), ipady=6)

        # Row 3: Facture | Mode de Paiement
        r3 = tk.Frame(card, bg="#ffffff")
        r3.pack(fill="x", pady=(0, 2))
        r3.columnconfigure(0, weight=1, uniform="qs3")
        r3.columnconfigure(1, weight=1, uniform="qs3")

        i_left = tk.Frame(r3, bg="#ffffff")
        i_left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        tk.Label(i_left, text="N° FACTURE (OPTIONNEL)", font=("Segoe UI", 8, "bold"), bg="#ffffff", fg="#475569").pack(anchor="w")
        self.invoice = styled_entry(i_left)
        self.invoice.pack(fill="x", pady=(4, 0), ipady=6)

        i_right = tk.Frame(r3, bg="#ffffff")
        i_right.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        tk.Label(i_right, text="MODE DE PAIEMENT", font=("Segoe UI", 8, "bold"), bg="#ffffff", fg="#475569").pack(anchor="w")
        self.payment_cb = ttk.Combobox(
            i_right, values=["Espèce", "Carte Bancaire", "Chèque", "Virement"],
            state="readonly", font=("Segoe UI", 10)
        )
        self.payment_cb.set("Espèce")
        self.payment_cb.pack(fill="x", pady=(4, 0), ipady=3)

        # Pre-fill retail price from stock if available
        if rec and rec.get("stock_price"):
            self.price.insert(0, f"{float(rec['stock_price']):.3f}")

        # Footer bar
        sep = tk.Frame(self.dialog, bg="#e2e8f0", height=1)
        sep.pack(fill="x")
        footer = tk.Frame(self.dialog, bg="#ffffff", padx=22, pady=12)
        footer.pack(fill="x")

        tk.Button(
            footer, text="✓  Confirmer la Vente", font=("Segoe UI", 10, "bold"),
            bg="#2563eb", fg="#ffffff", activebackground="#1d4ed8", activeforeground="#ffffff",
            relief="flat", bd=0, highlightthickness=0, cursor="hand2",
            command=self.confirm, padx=22, pady=9
        ).pack(side="right")

        tk.Button(
            footer, text="Annuler", font=("Segoe UI", 10),
            bg="#f1f5f9", fg="#334155", activebackground="#e2e8f0", activeforeground="#0f172a",
            relief="flat", bd=0, highlightthickness=0, cursor="hand2",
            command=self.dialog.destroy, padx=18, pady=9
        ).pack(side="right", padx=(0, 10))

        _center_dialog(self.dialog, 560, 425)
        self.dialog.bind("<Escape>", lambda _e: self.dialog.destroy())
        self.customer.focus_set()

    def confirm(self):
        customer = self.customer.get().strip()
        price_str = self.price.get().strip()
        warranty_str = self.warranty.get().strip()
        if not customer or not price_str:
            messagebox.showwarning("Attention", "Nom Client et Prix sont obligatoires.", parent=self.dialog)
            return
        try:
            sale_price = float(price_str.replace(",", "."))
            if sale_price <= 0:
                messagebox.showwarning("Attention", "Le prix de vente doit être supérieur à 0.", parent=self.dialog)
                return
        except ValueError:
            messagebox.showerror("Erreur", "Le prix doit être un nombre valide.", parent=self.dialog)
            return

        try:
            warranty_months = int(warranty_str) if warranty_str else 12
            if warranty_months < 0:
                messagebox.showwarning("Attention", "La garantie ne peut pas être négative.", parent=self.dialog)
                return
        except ValueError:
            messagebox.showerror("Erreur", "La garantie (mois) doit être un entier valide.", parent=self.dialog)
            return

        try:
            sale_data = {
                "customer_name": customer,
                "customer_phone": self.phone.get().strip(),
                "sale_price": sale_price,
                "invoice_number": self.invoice.get().strip(),
                "payment_method": self.payment_cb.get().strip() or "Espèce",
                "warranty_months": warranty_months,
                "sale_date": datetime.now().strftime("%Y-%m-%d"),
            }
            result = SerialNumberManager.mark_as_sold(self.serial_id, sale_data, deduct_stock=True, record_caisse=True)
            if result.get("success"):
                messagebox.showinfo(
                    "Succès",
                    f"Vente enregistrée !\nStock déduit (-1) et caisse mise à jour ({sale_data['payment_method']}).\nGarantie valable jusqu'au {result.get('warranty_end_date')}.",
                    parent=self.dialog,
                )
                self.dialog.destroy()
                if self.callback:
                    self.callback()
            else:
                messagebox.showerror("Erreur", result.get("error", "Erreur lors de la vente."), parent=self.dialog)
        except Exception as e:
            messagebox.showerror("Erreur", str(e), parent=self.dialog)


if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()
    SerialNumberTrackingWindow(root)
    root.mainloop()
