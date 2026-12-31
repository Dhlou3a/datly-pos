import tkinter as tk
from caisse import CaisseTab, SodexoDialog, TraiteManagementView
import unittest

class TestPaymentFixes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = tk.Tk()
        cls.root.withdraw()

    def test_01_loyalty_handler_exists(self):
        caisse = CaisseTab(self.root)
        self.assertTrue(hasattr(caisse, 'open_loyalty_management'), "Method open_loyalty_management should be defined")
        print("✓ open_loyalty_management exists")

    def test_02_traite_view_can_instantiate(self):
        # Test if we can create the view without errors
        view = TraiteManagementView(self.root, [1, 'REF', 'CLIENT'], 100.0)
        self.assertIsNotNone(view)
        print("✓ TraiteManagementView instantiated successfully")
        view.destroy()

    def test_03_sodexo_dialog_can_instantiate(self):
        # Test if we can create the dialog without errors (without wait_window)
        # Note: SodexoDialog doesn't call wait_window in __init__, so it shouldn't block
        dialog = SodexoDialog(self.root, 100.0)
        self.assertIsNotNone(dialog.window)
        print("✓ SodexoDialog instantiated successfully")
        dialog.window.destroy()

    @classmethod
    def tearDownClass(cls):
        cls.root.destroy()

if __name__ == "__main__":
    unittest.main()
