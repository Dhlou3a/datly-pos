
import tkinter as tk
from tkinter import ttk

def clear_treeview(tree):
    """
    Remove all items from a Treeview.
    """
    for item in tree.get_children():
        tree.delete(item)

def add_placeholder_rows(tree, count=5, message="Aucune donnée"):
    """
    Add empty placeholder rows to a treeview, optionally with a message in the first row.
    """
    clear_treeview(tree)
    cols = tree['columns']
    if not cols: return
    
    # 1. Message Row
    # We construct a list ["Message", "", "", ...]
    values = [message] + [""] * (len(cols) - 1)
    tree.insert("", "end", values=values)
    
    # 2. Empty Rows
    for _ in range(count - 1):
        tree.insert("", "end", values=[""] * len(cols))
