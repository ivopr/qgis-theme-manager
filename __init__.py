"""QGIS Theme Manager - Advanced map theme management."""


def classFactory(iface):
    from .theme_manager import ThemeManagerPlugin
    return ThemeManagerPlugin(iface)
