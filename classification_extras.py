"""
classification_extras.py
------------------------
Adds the missing "Modifier" (rename) and photo features to the classification
management pages (Marques, Familles, Sous-familles, Rayons, Gammes).

Used by article_management.py: attach_extras(window_obj, table, stock_cols).
- Rename updates the reference table AND every article that uses the old name.
- Photo is copied into the app data folder and its path stored in <table>.image_path.
"""
import os
import shutil
import sqlite3
import platform
import tkinter as tk
from tkinter import ttk, filedialog

import pro_dialog as messagebox
from database import get_db_connection

_IMG_TYPES = [("Images", "*.png *.jpg *.jpeg *.gif *.bmp *.webp"), ("Tous les fichiers", "*.*")]


def _images_dir():
    if platform.system() == "Windows":
        base = os.path.join(os.getenv("APPDATA") or os.path.expanduser("~"), "Datly_Supermarket")
    else:
        base = os.path.join(os.path.expanduser("~"), ".datly")
    d = os.path.join(base, "classification_images")
    os.makedirs(d, exist_ok=True)
    return d


def ensure_image_column(table):
    conn = None
    try:
        conn = get_db_connection()
        cols = [r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]
        if cols and "image_path" not in cols:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN image_path TEXT")
            conn.commit()
    except Exception as e:
        print(f"[WARN] ensure_image_column({table}): {e}")
    finally:
        if conn:
            conn.close()


class _Extras:
    def __init__(self, owner, table, stock_cols):
        self.o = owner
        self.table = table
        self.stock_cols = stock_cols
        self.photo_ref = None
        ensure_image_column(table)
        self._build()

    # ---------- UI ----------
    def _build(self):
        win = self.o.window
        bar = tk.Frame(win, bg="#eef2f7", pady=8, padx=12)
        bar.pack(side="bottom", fill="x")

        tk.Button(bar, text="✏️ Modifier", bg="#2563eb", fg="white", font=("Segoe UI", 10, "bold"),
                  padx=14, pady=6, command=self.modify).pack(side="left", padx=(0, 8))
        tk.Button(bar, text="🖼️ Ajouter / Changer photo", bg="#7c3aed", fg="white", font=("Segoe UI", 10, "bold"),
                  padx=14, pady=6, command=self.choose_photo).pack(side="left", padx=(0, 8))
        tk.Button(bar, text="🗑️ Retirer photo", bg="#64748b", fg="white", font=("Segoe UI", 10),
                  padx=12, pady=6, command=self.remove_photo).pack(side="left")

        self.preview = tk.Label(bar, text="Aucune photo", bg="#ffffff", fg="#475569", relief="solid", bd=1,
                                width=14, height=6, font=("Segoe UI", 8))
        self.preview.pack(side="right")

        self.o.tree.bind("<<TreeviewSelect>>", lambda e: self.show_preview(), add="+")
        self.o.tree.bind("<Double-1>", lambda e: self.modify(), add="+")

    # ---------- helpers ----------
    def _msg(self, message, is_error=True):
        fn = getattr(self.o, "show_inline_message", None)
        if callable(fn):
            fn(message, is_error=is_error)
            return
        try:
            if not hasattr(self, "_status"):
                self._status = tk.Label(self.o.window, text="", anchor="w", bg="#ecf0f1", font=("Segoe UI", 9))
                self._status.pack(side="bottom", fill="x")
            self._status.config(text=message, fg="#e74c3c" if is_error else "#27ae60")
            self.o.window.after(3000, lambda: self._status.winfo_exists() and self._status.config(text=""))
        except Exception:
            pass
    def _selected(self):
        sel = self.o.tree.selection()
        if not sel:
            self._msg("⚠️ Sélectionnez d'abord un élément dans la liste")
            return None
        vals = self.o.tree.item(sel[0], "values")
        if not vals or str(vals[0]).strip() == "":
            self._msg("⚠️ Sélectionnez d'abord un élément dans la liste")
            return None
        return int(vals[0]), str(vals[1])

    def _reload(self):
        for fn in ("load_brands", "load_categories", "load_departments", "load_data"):
            if hasattr(self.o, fn):
                getattr(self.o, fn)()
                break

    # ---------- modify ----------
    def modify(self):
        sel = self._selected()
        if not sel:
            return
        item_id, old_name = sel
        dlg = tk.Toplevel(self.o.window)
        dlg.title("Modifier")
        dlg.configure(bg="white")
        dlg.transient(self.o.window)
        x = self.o.window.winfo_rootx() + 80
        y = self.o.window.winfo_rooty() + 120
        dlg.geometry(f"420x170+{x}+{y}")
        tk.Label(dlg, text="Nouveau nom :", bg="white", font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=20, pady=(20, 4))
        var = tk.StringVar(value=old_name)
        ent = tk.Entry(dlg, textvariable=var, font=("Segoe UI", 11), relief="solid", bd=1, fg="#1e293b", bg="white")
        ent.pack(fill="x", padx=20, ipady=4)
        ent.focus_set()
        ent.select_range(0, "end")

        def do_save(_e=None):
            new_name = var.get().strip()
            if not new_name:
                messagebox.showwarning("Nom requis", "Le nom ne peut pas être vide.", parent=dlg)
                return
            if new_name == old_name:
                dlg.destroy()
                return
            conn = None
            try:
                conn = get_db_connection()
                conn.execute(f"UPDATE {self.table} SET name = ? WHERE id = ?", (new_name, item_id))
                for col in self.stock_cols:
                    conn.execute(f"UPDATE stock SET {col} = ? WHERE {col} = ?", (new_name, old_name))
                conn.commit()
                dlg.destroy()
                self._reload()
                self._msg("✅ Modifié avec succès (articles mis à jour)", is_error=False)
            except sqlite3.IntegrityError:
                if conn:
                    conn.rollback()
                messagebox.showerror("Doublon", "Ce nom existe déjà.", parent=dlg)
            except Exception as e:
                if conn:
                    conn.rollback()
                messagebox.showerror("Erreur", f"Modification impossible : {e}", parent=dlg)
            finally:
                if conn:
                    conn.close()

        ent.bind("<Return>", do_save)
        bf = tk.Frame(dlg, bg="white")
        bf.pack(fill="x", padx=20, pady=18)
        tk.Button(bf, text="Enregistrer", bg="#16a34a", fg="white", font=("Segoe UI", 10, "bold"),
                  padx=16, pady=5, command=do_save).pack(side="right")
        tk.Button(bf, text="Annuler", bg="#94a3b8", fg="white", font=("Segoe UI", 10),
                  padx=14, pady=5, command=dlg.destroy).pack(side="right", padx=8)

    # ---------- photo ----------
    def _get_photo_path(self, item_id):
        conn = None
        try:
            conn = get_db_connection()
            row = conn.execute(f"SELECT image_path FROM {self.table} WHERE id = ?", (item_id,)).fetchone()
            return row[0] if row and row[0] else None
        except Exception:
            return None
        finally:
            if conn:
                conn.close()

    def _set_photo_path(self, item_id, path):
        conn = None
        try:
            conn = get_db_connection()
            conn.execute(f"UPDATE {self.table} SET image_path = ? WHERE id = ?", (path, item_id))
            conn.commit()
            return True
        except Exception as e:
            if conn:
                conn.rollback()
            messagebox.showerror("Erreur", f"Photo non enregistrée : {e}", parent=self.o.window)
            return False
        finally:
            if conn:
                conn.close()

    def choose_photo(self):
        sel = self._selected()
        if not sel:
            return
        item_id, _name = sel
        src = filedialog.askopenfilename(parent=self.o.window, title="Choisir une photo", filetypes=_IMG_TYPES)
        if not src:
            return
        try:
            ext = os.path.splitext(src)[1].lower() or ".png"
            dest = os.path.join(_images_dir(), f"{self.table}_{item_id}{ext}")
            shutil.copyfile(src, dest)
        except Exception as e:
            messagebox.showerror("Erreur", f"Impossible de copier l'image : {e}", parent=self.o.window)
            return
        if self._set_photo_path(item_id, dest):
            self.show_preview()
            self._msg("✅ Photo enregistrée", is_error=False)

    def remove_photo(self):
        sel = self._selected()
        if not sel:
            return
        if self._set_photo_path(sel[0], None):
            self.show_preview()
            self._msg("Photo retirée", is_error=False)

    def show_preview(self):
        sel = self.o.tree.selection()
        self.photo_ref = None
        if not sel:
            self.preview.config(image="", text="Aucune photo", width=14, height=6)
            return
        vals = self.o.tree.item(sel[0], "values")
        try:
            item_id = int(vals[0])
        except (ValueError, TypeError, IndexError):
            self.preview.config(image="", text="Aucune photo", width=14, height=6)
            return
        path = self._get_photo_path(item_id)
        if path and os.path.exists(path):
            try:
                from PIL import Image, ImageTk
                img = Image.open(path)
                img.thumbnail((110, 90))
                self.photo_ref = ImageTk.PhotoImage(img)
                self.preview.config(image=self.photo_ref, text="", width=110, height=90)
                return
            except Exception as _err:
                print(f"[WARN] classification_extras.py:244: {_err}")
        self.preview.config(image="", text="Aucune photo", width=14, height=6)


def attach_extras(owner, table, stock_cols):
    """Attach Modifier + photo tools to a classification management window."""
    try:
        owner._extras = _Extras(owner, table, stock_cols)
    except Exception as e:
        print(f"[WARN] attach_extras({table}) failed: {e}")
