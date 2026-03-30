"""Dock widget for Theme Manager with full theme CRUD and export/import."""

import json
import os

from qgis.core import (
    Qgis,
    QgsLayerTreeModel,
    QgsMapThemeCollection,
    QgsProject,
)
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import (
    QAbstractItemView,
    QDockWidget,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QToolButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)


class ThemeManagerDockWidget(QDockWidget):
    def __init__(self, iface, parent=None):
        super().__init__("Theme Manager", parent or iface.mainWindow())
        self.iface = iface
        self.setObjectName("ThemeManagerDockWidget")
        self._build_ui()
        self._connect_signals()
        self._refresh_theme_list()

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        # --- toolbar ---
        toolbar = QHBoxLayout()
        toolbar.setSpacing(2)

        self.btn_apply = self._make_btn(
            "Aplicar", "Aplicar tema selecionado ao mapa"
        )
        self.btn_create = self._make_btn(
            "Novo", "Criar tema a partir do estado atual do mapa"
        )
        self.btn_update = self._make_btn(
            "Atualizar", "Atualizar tema com o estado atual"
        )
        self.btn_rename = self._make_btn("Renomear", "Renomear tema selecionado")
        self.btn_duplicate = self._make_btn(
            "Duplicar", "Duplicar tema selecionado"
        )
        self.btn_delete = self._make_btn("Excluir", "Excluir tema selecionado")

        self.btn_export = self._make_btn("Exportar", "Exportar temas para JSON")
        self.btn_import = self._make_btn("Importar", "Importar temas de JSON")

        for btn in (
            self.btn_apply,
            self.btn_create,
            self.btn_update,
            self.btn_rename,
            self.btn_duplicate,
            self.btn_delete,
            self.btn_export,
            self.btn_import,
        ):
            toolbar.addWidget(btn)

        toolbar.addStretch()
        layout.addLayout(toolbar)

        # --- theme list ---
        self.theme_list = QListWidget()
        self.theme_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.theme_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.theme_list.customContextMenuRequested.connect(self._show_context_menu)
        layout.addWidget(self.theme_list, stretch=2)

        # --- details label ---
        lbl = QLabel("Camadas do tema:")
        lbl.setStyleSheet("font-weight: bold; margin-top: 4px;")
        layout.addWidget(lbl)

        # --- details tree ---
        self.details_tree = QTreeWidget()
        self.details_tree.setHeaderLabels(["Camada", "Visível", "Estilo"])
        self.details_tree.setRootIsDecorated(False)
        self.details_tree.setAlternatingRowColors(True)
        layout.addWidget(self.details_tree, stretch=1)

        self.setWidget(container)

    @staticmethod
    def _make_btn(text, tooltip):
        btn = QPushButton(text)
        btn.setToolTip(tooltip)
        btn.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        return btn

    # -------------------------------------------------------------- signals
    def _connect_signals(self):
        self.btn_apply.clicked.connect(self._apply_theme)
        self.btn_create.clicked.connect(self._create_theme)
        self.btn_update.clicked.connect(self._update_theme)
        self.btn_rename.clicked.connect(self._rename_theme)
        self.btn_duplicate.clicked.connect(self._duplicate_theme)
        self.btn_delete.clicked.connect(self._delete_theme)
        self.btn_export.clicked.connect(self._export_themes)
        self.btn_import.clicked.connect(self._import_themes)

        self.theme_list.itemSelectionChanged.connect(self._on_selection_changed)
        self.theme_list.itemDoubleClicked.connect(self._apply_theme)

        collection = QgsProject.instance().mapThemeCollection()
        collection.mapThemesChanged.connect(self._refresh_theme_list)

    # ------------------------------------------------------------- helpers
    def _collection(self) -> QgsMapThemeCollection:
        return QgsProject.instance().mapThemeCollection()

    def _selected_theme(self):
        item = self.theme_list.currentItem()
        return item.text() if item else None

    def _msg(self, text, level=Qgis.MessageLevel.Info, duration=3):
        self.iface.messageBar().pushMessage("Theme Manager", text, level, duration)

    # --------------------------------------------------------- refresh list
    def _refresh_theme_list(self):
        current = self._selected_theme()
        self.theme_list.blockSignals(True)
        self.theme_list.clear()
        for name in sorted(self._collection().mapThemes()):
            item = QListWidgetItem(name)
            self.theme_list.addItem(item)
            if name == current:
                self.theme_list.setCurrentItem(item)
        self.theme_list.blockSignals(False)
        self._on_selection_changed()

    # --------------------------------------------------- details / preview
    def _on_selection_changed(self):
        self.details_tree.clear()
        selected = self.theme_list.selectedItems()
        count = len(selected)
        name = selected[0].text() if count == 1 else None

        self.btn_delete.setEnabled(count >= 1)
        for btn in (
            self.btn_apply,
            self.btn_update,
            self.btn_rename,
            self.btn_duplicate,
        ):
            btn.setEnabled(count == 1)

        if count != 1:
            return

        collection = self._collection()
        record = collection.mapThemeState(name)
        project = QgsProject.instance()

        # Show visible layer records
        for layer_record in record.layerRecords():
            layer = layer_record.layer()
            if layer is None:
                continue
            layer_name = layer.name()
            visible = "Sim" if layer_record.isVisible else "Não"
            style = layer_record.currentStyle if layer_record.currentStyle else "(padrão)"
            tw_item = QTreeWidgetItem([layer_name, visible, style])
            self.details_tree.addTopLevelItem(tw_item)

        for col in range(3):
            self.details_tree.resizeColumnToContents(col)

    # -------------------------------------------------- context menu
    def _show_context_menu(self, pos):
        item = self.theme_list.itemAt(pos)
        if not item:
            return
        selected = self.theme_list.selectedItems()
        menu = QMenu(self)
        if len(selected) == 1:
            menu.addAction("Aplicar", self._apply_theme)
            menu.addAction("Atualizar com estado atual", self._update_theme)
            menu.addSeparator()
            menu.addAction("Renomear", self._rename_theme)
            menu.addAction("Duplicar", self._duplicate_theme)
            menu.addSeparator()
        if len(selected) == 1:
            menu.addAction("Excluir", self._delete_theme)
        else:
            menu.addAction(f"Excluir {len(selected)} temas", self._delete_theme)
        menu.exec(self.theme_list.viewport().mapToGlobal(pos))

    # ====================================================== ACTIONS ======

    def _apply_theme(self):
        name = self._selected_theme()
        if not name:
            return
        root = QgsProject.instance().layerTreeRoot()
        model = self.iface.layerTreeView().layerTreeModel()
        self._collection().applyTheme(name, root, model)
        self._msg(f'Tema "{name}" aplicado.')

    def _create_theme(self):
        name, ok = QInputDialog.getText(
            self, "Novo Tema", "Nome do tema:"
        )
        if not ok or not name.strip():
            return
        name = name.strip()
        collection = self._collection()
        if name in collection.mapThemes():
            self._msg(f'Tema "{name}" já existe.', Qgis.MessageLevel.Warning)
            return
        root = QgsProject.instance().layerTreeRoot()
        model = self.iface.layerTreeView().layerTreeModel()
        record = collection.createThemeFromCurrentState(root, model)
        collection.insert(name, record)
        self._msg(f'Tema "{name}" criado.')

    def _update_theme(self):
        name = self._selected_theme()
        if not name:
            return
        reply = QMessageBox.question(
            self,
            "Atualizar Tema",
            f'Sobrescrever tema "{name}" com o estado atual do mapa?',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        root = QgsProject.instance().layerTreeRoot()
        model = self.iface.layerTreeView().layerTreeModel()
        record = self._collection().createThemeFromCurrentState(root, model)
        self._collection().update(name, record)
        self._msg(f'Tema "{name}" atualizado.')

    def _rename_theme(self):
        old_name = self._selected_theme()
        if not old_name:
            return
        new_name, ok = QInputDialog.getText(
            self, "Renomear Tema", "Novo nome:", text=old_name
        )
        if not ok or not new_name.strip() or new_name.strip() == old_name:
            return
        new_name = new_name.strip()
        collection = self._collection()
        if new_name in collection.mapThemes():
            self._msg(f'Tema "{new_name}" já existe.', Qgis.MessageLevel.Warning)
            return
        record = collection.mapThemeState(old_name)
        collection.insert(new_name, record)
        collection.removeMapTheme(old_name)
        self._msg(f'Tema renomeado para "{new_name}".')

    def _duplicate_theme(self):
        src = self._selected_theme()
        if not src:
            return
        new_name, ok = QInputDialog.getText(
            self, "Duplicar Tema", "Nome da cópia:", text=f"{src} (cópia)"
        )
        if not ok or not new_name.strip():
            return
        new_name = new_name.strip()
        collection = self._collection()
        if new_name in collection.mapThemes():
            self._msg(f'Tema "{new_name}" já existe.', Qgis.MessageLevel.Warning)
            return
        record = collection.mapThemeState(src)
        collection.insert(new_name, record)
        self._msg(f'Tema "{src}" duplicado como "{new_name}".')

    def _delete_theme(self):
        names = [item.text() for item in self.theme_list.selectedItems()]
        if not names:
            return
        if len(names) == 1:
            msg = f'Tem certeza que deseja excluir o tema "{names[0]}"?'
        else:
            msg = f'Tem certeza que deseja excluir {len(names)} temas?'
        reply = QMessageBox.question(
            self,
            "Excluir Temas",
            msg,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        collection = self._collection()
        for name in names:
            collection.removeMapTheme(name)
        self._msg(f'{len(names)} tema(s) excluído(s).')

    # ============================================ EXPORT / IMPORT =======

    def _export_themes(self):
        collection = self._collection()
        themes = collection.mapThemes()
        if not themes:
            self._msg("Nenhum tema para exportar.", Qgis.MessageLevel.Warning)
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar Temas",
            os.path.expanduser("~/themes.json"),
            "JSON Files (*.json)",
        )
        if not path:
            return

        data = {}
        for name in themes:
            record = collection.mapThemeState(name)
            layers = []
            for lr in record.layerRecords():
                layer = lr.layer()
                if layer is None:
                    continue
                layers.append(
                    {
                        "layerId": layer.id(),
                        "layerName": layer.name(),
                        "isVisible": lr.isVisible,
                        "currentStyle": lr.currentStyle,
                        "expandedLayerNode": lr.expandedLayerNode,
                        "expandedLegendItems": list(lr.expandedLegendItems),
                    }
                )
            checked = []
            for cln in record.checkedGroupNodes():
                checked.append(cln.name() if hasattr(cln, "name") else str(cln))

            data[name] = {
                "layerRecords": layers,
                "hasExpandedStateInfo": record.hasExpandedStateInfo(),
                "hasCheckedStateInfo": record.hasCheckedStateInfo(),
            }

        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        self._msg(f"{len(data)} tema(s) exportado(s).")

    def _import_themes(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Importar Temas",
            os.path.expanduser("~"),
            "JSON Files (*.json)",
        )
        if not path:
            return

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        if not isinstance(data, dict):
            self._msg("Formato de arquivo inválido.", Qgis.MessageLevel.Critical)
            return

        collection = self._collection()
        project = QgsProject.instance()
        imported = 0
        skipped = 0

        for name, theme_data in data.items():
            layer_records_data = theme_data.get("layerRecords", [])
            layer_records = []
            all_found = True

            for lr_data in layer_records_data:
                # Try to find layer by ID first, then by name
                layer = project.mapLayer(lr_data.get("layerId", ""))
                if layer is None:
                    layers_by_name = project.mapLayersByName(
                        lr_data.get("layerName", "")
                    )
                    if layers_by_name:
                        layer = layers_by_name[0]

                if layer is None:
                    all_found = False
                    continue

                lr = QgsMapThemeCollection.MapThemeLayerRecord(layer)
                lr.isVisible = lr_data.get("isVisible", True)
                lr.currentStyle = lr_data.get("currentStyle", "")
                lr.expandedLayerNode = lr_data.get("expandedLayerNode", False)
                lr.expandedLegendItems = set(
                    lr_data.get("expandedLegendItems", [])
                )
                layer_records.append(lr)

            if not layer_records:
                skipped += 1
                continue

            record = QgsMapThemeCollection.MapThemeRecord()
            record.setLayerRecords(layer_records)
            record.setHasExpandedStateInfo(
                theme_data.get("hasExpandedStateInfo", False)
            )
            record.setHasCheckedStateInfo(
                theme_data.get("hasCheckedStateInfo", False)
            )

            if name in collection.mapThemes():
                reply = QMessageBox.question(
                    self,
                    "Tema Existente",
                    f'Tema "{name}" já existe. Substituir?',
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                )
                if reply == QMessageBox.StandardButton.Yes:
                    collection.update(name, record)
                    imported += 1
                else:
                    skipped += 1
            else:
                collection.insert(name, record)
                imported += 1

        msg_parts = [f"{imported} importado(s)"]
        if skipped:
            msg_parts.append(f"{skipped} ignorado(s)")
        self._msg("Temas: " + ", ".join(msg_parts) + ".")
