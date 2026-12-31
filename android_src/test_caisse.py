import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'screens'))

from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, NoTransition
from dashboard import DashboardScreen
from caisse import CaisseScreen
from stock import StockScreen

class TestApp(App):
    def build(self):
        sm = ScreenManager(transition=NoTransition())
        sm.add_widget(CaisseScreen(name='caisse')) # Start in Caisse
        return sm

if __name__ == '__main__':
    TestApp().run()
