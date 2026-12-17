from enum import IntEnum

import numpy as np
from PySide6.QtCore import QSignalBlocker, Qt
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QTreeWidgetItem

from vibra import app
from vibra.interface.numeric_checks.unit_utilities import convert_angle_unit, convert_length_unit
from vibra.interface.ui_generated.plots.structural.structural_nodal_solution_2d_plot_static_inputs_ui import (
    StructuralNodalSolution2dPlotStaticInputs_UI,
)


class SelectionType(IntEnum):
    GEOMETRY = 0
    MESH = 1


class StructuralNodalSolution2dPlotStatictInputs(StructuralNodalSolution2dPlotStaticInputs_UI):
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
    def nodal_solution(self):
        return app().project.model.solution.structural_solution

    def showEvent(self, event):
        super().showEvent(event)
        self.selection_type_callback()

    def _config_window(self):
        self.setWindowFlags(Qt.WindowStaysOnTopHint)
        self.setWindowModality(Qt.WindowModal)
        self.setWindowIcon(app().main_window.vibra_icon)

    def _config_widgets(self):
        for i, width in enumerate([120, 60]):
            self.treeWidget_structural_results.setColumnWidth(i, width)

    def _initialize(self):
        self.selected_entities = {}

    def _create_connections(self):

        # QComboBox connection
        self.comboBox_selector_filter.currentIndexChanged.connect(self.selection_type_callback)
        self.comboBox_structural_results.currentIndexChanged.connect(self.update_units_combo_box_items)
        self.comboBox_output_units.currentIndexChanged.connect(self.get_model_results_data)

        # QPushButton connection
        self.pushButton_clear_results.clicked.connect(self.clear_results_callback)

        app().main_window.selection.selection_changed.connect(self.geometry_selection_callback)
        self.update_combo_box_items_callback()

        self.geometry_selection_callback()

    def update_combo_box_items_callback(self):

        self.comboBox_structural_results.clear()

        def dof_label(dof_index: str):
            dof_type = "U" if dof_index < 3 else "\u03b8"
            directions = ["x", "y", "z", "x", "y", "z"]
            return f"{dof_type}{directions[dof_index]}"#.format(dof_type, directions[dof_index])

        volume_exists = self.mesh.are_there_volumes_in_geometry()
        n_dofs = 3 if volume_exists else 6

        for dof_index in range(n_dofs):
            _dof_label = dof_label(dof_index)
            self.comboBox_structural_results.addItem(f"Displacement {_dof_label}")

    def update_units_combo_box_items(self):

        with QSignalBlocker(self.comboBox_output_units):
            self.comboBox_output_units.clear()
            index = self.get_structure_data_index()

            if index <= 2:
                for label in ["m", "mm", "um", "in", "ft"]:
                    self.comboBox_output_units.addItem(f"{label}")
            else:
                for label in ["rad", "deg"]:
                    self.comboBox_output_units.addItem(f"{label}")

            if index == 2:
                self.comboBox_output_units.addItem("g")

        if self.selected_entities:
            self.get_model_results_data()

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

    def get_response(self, selection_type: str, selected_id: int, dof_index: int):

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
                # dof_per_node = self.model.structural_element_2d.dof_per_node

            else:
                if self.model.structural_element_3d is None:
                    self.model.set_structural_elements()
                # dof_per_node = self.model.structural_element_3d.dof_per_node

        # process the structural dofs of the selected entities
        gdof = self.model.get_dof_indices_from_nodes(nodes, "structural")
        rows = gdof[:, dof_index]

        if isinstance(rows, int):
            response = self.nodal_solution[rows, 0]
        else:
            response = np.average(self.nodal_solution[rows, 0], axis=0)

        return response

    def get_model_results_data(self):

        self.treeWidget_structural_results.clear()
        if not self.selected_entities:
            return

        dof_index = self.get_dof_index()
        dof_label = self.get_dof_label()

        unit_factor = self.get_unit_factor()
        unit = self.comboBox_output_units.currentText()

        for selection_type, selected_ids in self.selected_entities.items():
            for selected_id in selected_ids:

                y_data = self.get_response(selection_type, selected_id, dof_index)
                response = unit_factor * y_data

                item = QTreeWidgetItem([f"{selection_type}-{selected_id}", dof_label, f"{response : .8e} [{unit}]"])
                for i in range(3):
                    item.setTextAlignment(i, Qt.AlignCenter)

                self.treeWidget_structural_results.addTopLevelItem(item)

    def get_structure_data_index(self) -> int:
        """
        This method returns an integer corresponding to the structural data, where 0 represents 
        displacement, 1 represents velocity, and 2 represents acceleration.
        """
        volume_exists = self.mesh.are_there_volumes_in_geometry()
        n_dofs = 3 if volume_exists else 6
        index = self.comboBox_structural_results.currentIndex()
        return index // n_dofs

    def get_dof_index(self) -> int:
        """
        This method returns an integer corresponding to the structural local dof index.
        """
        volume_exists = self.mesh.are_there_volumes_in_geometry()
        n_dofs = 3 if volume_exists else 6
        index = self.comboBox_structural_results.currentIndex()
        return index % n_dofs

    def get_unit_factor(self):

        index = self.get_structure_data_index()
        unit_label = self.comboBox_output_units.currentText()

        if index <= 2:
            if unit_label == "g":
                unit_factor = 1 / 9.80665
            else:
                unit_factor = convert_length_unit(1, "m", unit_label)
        else:
            unit_factor = convert_angle_unit(1, "rad", unit_label)

        return unit_factor

    def get_dof_label(self):
        index = self.comboBox_structural_results.currentIndex()
        dof_labels = ["Ux", "Uy", "Uz", "Rx", "Ry", "Rz"]
        return dof_labels[index]

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Enter or event.key() == Qt.Key_Return:
            self.get_model_results_data()
        
    def closeEvent(self, a0: QCloseEvent | None) -> None:
        return super().closeEvent(a0)