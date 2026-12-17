import sys
from enum import IntEnum
from time import perf_counter

import numpy as np
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QCloseEvent, QTextDocument
from PySide6.QtWidgets import QApplication, QStyledItemDelegate, QTreeWidget, QTreeWidgetItem

from vibra import app
from vibra.interface.loading_window import LoadingWindow
from vibra.interface.numeric_checks.unit_utilities import convert_stress_unit
from vibra.interface.ui_generated.plots.structural.structural_stress_2d_plot_static_inputs_ui import (
    StructuralStress2dPlotStaticInputs_UI,
)


class SelectionType(IntEnum):
    GEOMETRY = 0
    MESH = 1


class HTMLDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index):
        self.initStyleOption(option, index)
        painter.save()

        doc = QTextDocument()
        doc.setHtml(option.text)

        # Limpa o texto para desenhar apenas o fundo e seleção da célula
        option.text = ""
        option.widget.style().drawControl(
            option.widget.style().ControlElement.CE_ItemViewItem, option, painter
        )

        # Calcula os deslocamentos para centralizar na horizontal (x) e vertical (y)
        x_offset = (option.rect.width() - doc.idealWidth()) / 2
        y_offset = (option.rect.height() - doc.size().height()) / 2

        # Garante que o texto não fique cortado à esquerda se a coluna for estreita
        x_offset = max(0, x_offset)

        painter.translate(option.rect.left() + x_offset, option.rect.top() + y_offset)
        doc.drawContents(painter)
        painter.restore()

    def sizeHint(self, option, index):
        self.initStyleOption(option, index)
        doc = QTextDocument()
        doc.setHtml(option.text)
        return QSize(int(doc.idealWidth()), int(doc.size().height()))


class StructuralStress2dPlotStaticInputs(StructuralStress2dPlotStaticInputs_UI):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        app().main_window.show_geometry_render_widget()

        if not app().main_window.action_show_structural_domains.isChecked():
            app().main_window.action_show_structural_domains.trigger()

        self._config_window()
        self._config_widgets()
        self._initialize()
        self._create_connections()

    @property
    def model(self):
        return app().project.model

    @property
    def mesh(self):
        return app().project.model.mesh

    @property
    def properties(self):
        return app().project.model.properties

    @property
    def nodal_averaged_stresses(self):
        t0 = perf_counter()
        nodal_averaged_stresses = self.structural_post.recover_nodal_averaged_structural_stresses()
        dt = perf_counter() - t0
        print(f"Time to compute all nodal stresses: {dt} s")
        return nodal_averaged_stresses

    @property
    def structural_post(self):
        return app().project.get_structural_postprocessing()

    @property
    def is_stress_data_cached(self):
        cache_info = self.structural_post.recover_nodal_averaged_structural_stresses.cache_info()
        return cache_info.currsize != 0

    def set_frames_disabled(self, disabled: bool):
        self.frame_selection_controls.setDisabled(disabled)
        self.pushButton_process_nodal_stresses.setEnabled(disabled)
        self.treeWidget_structural_results.setDisabled(disabled)

    def showEvent(self, event):
        super().showEvent(event)
        self.selection_type_callback()

    def _config_window(self):
        self.setWindowFlags(Qt.WindowStaysOnTopHint)
        self.setWindowModality(Qt.WindowModal)
        self.setWindowIcon(app().main_window.vibra_icon)

    def _config_widgets(self):
        for i, width in enumerate([110, 100]):
            self.treeWidget_structural_results.setColumnWidth(i, width)

    def _initialize(self):
        self.selected_entities = {}

        # update the widgets accessibility
        if self.is_stress_data_cached:
            self.process_stress_field()
        else:
            self.set_frames_disabled(True)

    def _create_connections(self):

        # QComboBox connection
        self.comboBox_selector_filter.currentIndexChanged.connect(self.selection_type_callback)
        self.comboBox_structural_stresses.currentIndexChanged.connect(self.get_model_results_data)
        self.comboBox_stress_units.currentIndexChanged.connect(self.get_model_results_data)

        # QPushButton connection
        self.pushButton_clear_results.clicked.connect(self.clear_results_callback)
        self.pushButton_process_nodal_stresses.clicked.connect(self.process_stress_field)

        app().main_window.selection.selection_changed.connect(self.geometry_selection_callback)

        self.geometry_selection_callback()

    def selection_type_callback(self):
        if self.comboBox_selector_filter.currentIndex() == SelectionType.MESH:
            app().main_window.show_mesh_render_widget()
        else:
            app().main_window.show_geometry_render_widget()

    def geometry_selection_callback(self):

        self.selected_entities.clear()

        surfaces = app().main_window.selection.geometry_surfaces
        if surfaces:
            text = ", ".join([str(i) for i in surfaces])
            surfaces, _ = self.model.check_selected_ids(text, "surfaces", domain="structural")
            if isinstance(surfaces, list):           
                self.selected_entities["surface"] = surfaces

        lines = app().main_window.selection.geometry_lines
        if lines:
            text = ", ".join([str(i) for i in lines])
            lines, _ = self.model.check_selected_ids(text, "lines", domain="structural")
            if isinstance(lines, list):           
                self.selected_entities["line"] = lines

        points = app().main_window.selection.geometry_points
        if points:
            text = ", ".join([str(i) for i in points])
            points, _ = self.model.check_selected_ids(text, "points", domain="structural")
            if isinstance(points, list):           
                self.selected_entities["point"] = points

        nodes = app().main_window.selection.mesh_nodes
        if nodes:
            text = ", ".join([str(i) for i in nodes])
            nodes, _ = self.model.check_selected_ids(text, "nodes", domain="structural")
            if isinstance(nodes, list):           
                self.selected_entities["node"] = nodes

        if not self.selected_entities:
            return

        self.get_model_results_data()

    def clear_results_callback(self):
        app().main_window.selection.set_geometry_selection()
        app().main_window.selection.set_mesh_selection()

        self.selected_entities.clear()
        self.treeWidget_structural_results.clear()

    def process_stress_field(self):

        # recover the averaged structural stresses
        if not self.is_stress_data_cached:
            def recover_stresses():
                t0 = perf_counter()
                self.structural_post.recover_nodal_averaged_structural_stresses()
                dt = perf_counter() - t0
                print(f"Time to compute all nodal stresses: {dt} s")

            LoadingWindow(recover_stresses, delayed=False).run()

        self.set_frames_disabled(False)

    def get_response(self, selection_type: str, selected_id: int, stress_type_index: int):

        surface_ids = []

        if selection_type == "surface":
            surface_ids = [selected_id]
            nodes = self.mesh.get_nodes_from_surface(selected_id)

        elif selection_type == "line":           
            surface_ids = self.mesh.surfaces_from_line[selected_id]
            nodes = self.mesh.get_nodes_from_line(selected_id)

        elif selection_type == "point":
            node_id = selected_id - 1
            nodes = np.array([node_id], dtype=int)

        else:
            nodes = np.array([selected_id], dtype=int)
        
        if selection_type in ["point", "node"]:   
            mask = np.sum(np.isin(self.mesh.faces_connectivity[:, 4:], nodes), axis=1) == 1
            surface_ids = [int(surf_id) for surf_id in np.unique(self.mesh.faces_connectivity[:, 1][mask])]

        for surf_id in surface_ids:

            surf_data = self.properties._get_property("surface_thickness", surface=surf_id)
            if isinstance(surf_data, dict):
                if self.model.structural_element_2d is None:
                    self.model.set_structural_elements()

            else:
                if self.model.structural_element_3d is None:
                    self.model.set_structural_elements()

        # process the structural dofs of the selected entities
        _node_ids = self.model.get_mapped_nodes(nodes, "structural")

        if isinstance(_node_ids, int):
            response = self.nodal_averaged_stresses[_node_ids, stress_type_index, 0]
        else:
            response = np.average(self.nodal_averaged_stresses[_node_ids, stress_type_index, 0], axis=0)

        response : np.ndarray

        return response if response.imag.any() else np.real(response)

    def update_headers_callback(self):
        stress_units = self.comboBox_stress_units.currentText()
        headers = ["Selection-ID", "Stress label", f"Value [{stress_units}]"]

        for i, header in enumerate(headers):
            # self.treeWidget_frequencies.headerItem().setFont(i, font)
            self.treeWidget_structural_results.headerItem().setText(i, header)
            self.treeWidget_structural_results.headerItem().setTextAlignment(i, Qt.AlignmentFlag.AlignCenter)

    def get_model_results_data(self):

        self.treeWidget_structural_results.clear()
        if not self.selected_entities:
            return

        stress_units = self.comboBox_stress_units.currentText()
        unit_factor = convert_stress_unit(1, "Pa", stress_units)

        stress_index = self.comboBox_structural_stresses.currentIndex()
        stress_label = self.get_stress_label()

        self.treeWidget_structural_results.setItemDelegateForColumn(1, HTMLDelegate(self.treeWidget_structural_results))

        self.update_headers_callback()

        for selection_type, selected_ids in self.selected_entities.items():
            for selected_id in selected_ids:

                y_data = self.get_response(selection_type, selected_id, stress_index)
                response = unit_factor * y_data

                item = QTreeWidgetItem([f"{selection_type}-{selected_id}", stress_label, f"{response : .8e}"])

                for i in range(3):
                    item.setTextAlignment(i, Qt.AlignCenter)

                self.treeWidget_structural_results.addTopLevelItem(item)

    def get_stress_label(self) -> str:

        # stress index
        index = self.comboBox_structural_stresses.currentIndex()

        # # stress subscript
        # subscript = ["x", "y", "z", "xy", "xz", "yz"]

        # # stress Greek letter
        # stress_letter = "\u03c3" if index < 3 else "\u03c4"

        # # stress label
        # return f"{stress_letter}_{subscript[index]}"

        stress_labels = [
            "\u03c3<sub>x</sub>",
            "\u03c3<sub>y</sub>",
            "\u03c3<sub>z</sub>",
            "\u03c4<sub>xy</sub>",
            "\u03c4<sub>xz</sub>",
            "\u03c4<sub>yz</sub>",
            ]

        return stress_labels[index]



    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Enter or event.key() == Qt.Key_Return:
            self.get_model_results_data()
        
    def closeEvent(self, a0: QCloseEvent | None) -> None:
        return super().closeEvent(a0)