"""Main plugin class for Theme Manager."""

import os

from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import QAction

from .theme_manager_dockwidget import ThemeManagerDockWidget


class ThemeManagerPlugin:
    def __init__(self, iface):
        self.iface = iface
        self.plugin_dir = os.path.dirname(__file__)
        self.dockwidget = None
        self.action = None

    def initGui(self):
        icon_path = os.path.join(self.plugin_dir, "icon.svg")
        self.action = QAction(
            QIcon(icon_path),
            "Theme Manager",
            self.iface.mainWindow(),
        )
        self.action.setCheckable(True)
        self.action.triggered.connect(self._toggle_dockwidget)

        self.iface.addToolBarIcon(self.action)
        self.iface.addPluginToMenu("&Theme Manager", self.action)

    def unload(self):
        self.iface.removePluginMenu("&Theme Manager", self.action)
        self.iface.removeToolBarIcon(self.action)
        if self.dockwidget is not None:
            self.iface.removeDockWidget(self.dockwidget)
            self.dockwidget.deleteLater()
            self.dockwidget = None

    def _toggle_dockwidget(self, checked):
        if checked:
            if self.dockwidget is None:
                self.dockwidget = ThemeManagerDockWidget(self.iface)
                self.dockwidget.visibilityChanged.connect(self._on_visibility_changed)
                self.iface.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.dockwidget)
            self.dockwidget.show()
        else:
            if self.dockwidget is not None:
                self.dockwidget.hide()

    def _on_visibility_changed(self, visible):
        self.action.setChecked(visible)
