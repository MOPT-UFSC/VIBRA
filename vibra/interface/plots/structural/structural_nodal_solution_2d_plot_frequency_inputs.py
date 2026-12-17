from enum import IntEnum

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtGui import QCloseEvent

from vibra import app
from vibra.engine.analysis_info import HarmonicAnalysisSetup
from vibra.interface.common.common_interface import update_entities_selection
from vibra.interface.data_handler.export_model_results import ExportModelResults
from vibra.interface.general.print_message_input import PrintMessageInput
from vibra.interface.numeric_checks.unit_utilities import convert_angle_unit, convert_length_unit
from vibra.interface.plots.general.frequency_response_plotter import FrequencyResponsePlotter
from vibra.interface.ui_generated.plots.structural.structural_nodal_solution_2d_plot_frequency_inputs_ui import (
    StructuralNodalSolution2dPlotFrequencyInputs_UI,
)


class SelectionType(IntEnum):
    SURFACES = 0
    LINES = 1
    POINTS = 2
    NODES = 3


class StructuralNodalSolution2dPlotFrequencytInputs(StructuralNodalSolution2dPlotFrequencyInputs_UI):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        app().main_window.show_geometry_render_widget()

        if not app().main_window.action_show_structural_domains.isChecked():
            app().main_window.action_show_structural_domains.trigger()

        self._config_window()
        self._initialize()
        self._create_connections()

        self._load_analysis_setup_and_solution()
        self.geometry_selection_callback()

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

    def _initialize(self):
        self.plotter = None
        self.exporter = None
        self.model_results = {}
        self.selection_types = ["surfaces", "lines", "points", "nodes"]

    def _create_connections(self):

        # QComboBox connection
        self.comboBox_selector_filter.currentIndexChanged.connect(self.selection_type_callback)
        self.comboBox_structural_results.currentIndexChanged.connect(self.update_units_combo_box_items)

        # QPushButton connection
        self.pushButton_export_data.clicked.connect(self.export_data_callback)
        self.pushButton_plot_data.clicked.connect(self.plot_data_callback)

        app().main_window.selection.selection_changed.connect(self.geometry_selection_callback)
        self.update_combo_box_items_callback()

    def update_combo_box_items_callback(self):

        self.comboBox_structural_results.clear()

        def dof_label(dof_index: str, n_int: int):
            dof_type = "U" if dof_index < 3 else "\u03b8"
            directions = ["x", "y", "z", "x", "y", "z"]
            data_types = ["{}{}", "d{}{}/dt", "d²{}{}/dt²"]
            # data_types = ["{}<sub>{}</sub>", "d{}<sub>{}</sub>/dt", "d²{}<sub>{}</sub>/dt²"]
            return data_types[n_int].format(dof_type, directions[dof_index])

        volume_exists = self.mesh.are_there_volumes_in_geometry()
        n_dofs = 3 if volume_exists else 6

        for j, results_label in enumerate(["Displacement", "Velocity", "Acceleration"]):
            for dof_index in range(n_dofs):
                _dof_label = dof_label(dof_index, j)
                # self.comboBox_structural_results.setItemText(dof_index, f"{_dof_label}")
                self.comboBox_structural_results.addItem(f"{results_label} {_dof_label}")

    def update_units_combo_box_items(self):

        self.comboBox_output_units.clear()
        index = self.get_structure_data_index()

        suffixes = ["", "/s", "/s²"]
        unit_den = suffixes[index]

        if index <= 2:
            for label in ["m", "mm", "um", "in", "ft"]:
                self.comboBox_output_units.addItem(f"{label}{unit_den}")
        else:
            for label in ["rad", "deg"]:
                self.comboBox_output_units.addItem(f"{label}{unit_den}")

        if index == 2:
            self.comboBox_output_units.addItem("g")

    def selection_type_callback(self):
        if self.comboBox_selector_filter.currentIndex() == SelectionType.NODES:
            app().main_window.show_mesh_render_widget()
        else:
            app().main_window.show_geometry_render_widget()

    def geometry_selection_callback(self):

        faces = app().main_window.selection.geometry_surfaces
        lines = app().main_window.selection.geometry_lines
        points = app().main_window.selection.geometry_points
        nodes = app().main_window.selection.mesh_nodes

        if faces:
            text = ", ".join([str(i) for i in faces])
            self.lineEdit_selection_id.setText(text)
            self.comboBox_selector_filter.setCurrentIndex(0)

        elif lines:
            text = ", ".join([str(i) for i in lines])
            self.lineEdit_selection_id.setText(text)
            self.comboBox_selector_filter.setCurrentIndex(1)

        elif points:
            text = ", ".join([str(i) for i in points])
            self.lineEdit_selection_id.setText(text)
            self.comboBox_selector_filter.setCurrentIndex(2)

        elif nodes:
            text = ", ".join([str(i) for i in nodes])
            self.lineEdit_selection_id.setText(text)
            self.comboBox_selector_filter.setCurrentIndex(3)

    def _load_analysis_setup_and_solution(self):
        analysis_setup = self.model.analysis_setup

        self.analysis_method = ""
        if isinstance(analysis_setup, HarmonicAnalysisSetup):
            analysis_method = analysis_setup.analysis_method.capitalize().replace("_", " ")
            self.analysis_method = f"{analysis_method} method"

        self.frequencies = self.model.frequencies

    def check_inputs(self):

        index = self.comboBox_selector_filter.currentIndex()
        selection = self.selection_types[index]

        input_ids = self.lineEdit_selection_id.text()
        self.selected_ids, error_data = self.model.check_selected_ids(  
            input_ids,
            selection,
            domain="structural",
        )

        if error_data is not None:
            self.lineEdit_selection_id.setFocus()
            PrintMessageInput(error_data)
            return True

        app().main_window.selection.selection_changed.disconnect(self.geometry_selection_callback)
        update_entities_selection(self.lineEdit_selection_id, selection, self.selected_ids)
        app().main_window.selection.selection_changed.connect(self.geometry_selection_callback)

        return False

    def plot_data_callback(self):

        if self.check_inputs():
            return

        self.join_model_data()
        self.plotter = FrequencyResponsePlotter(close_dialogs=True)
        self.plotter._set_model_results_data_to_plot(self.model_results)

    def export_data_callback(self):
        
        if self.check_inputs():
            return

        self.join_model_data()
        self.exporter = ExportModelResults()
        self.exporter._set_data_to_export(self.model_results)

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
            response = self.nodal_solution[rows,:]
        else:
            response = np.average(self.nodal_solution[rows,:], axis=0)

        # differentiate the structural nodal solution (if required)
        n_int = self.get_structure_data_index()
        if n_int:
            response *= (1j * 2 * np.pi * self.frequencies)**n_int

        return response

    def join_model_data(self):

        self.model_results.clear()
        dof_index = self.get_dof_index()
        index = self.comboBox_selector_filter.currentIndex()
        selection_type = self.selection_types[index][:-1]

        self.y_label = self.get_ylabel()
        self.unit = self.comboBox_output_units.currentText()
        self.title = f"Structural frequency response - {self.analysis_method}"

        unit_factor = self.get_unit_factor()

        for i, selected_id in enumerate(self.selected_ids):

            key = (selection_type, (selected_id))
            legend_label = f"Structural response {self.y_label.lower()} at {selection_type} [{selected_id}]"
            y_data = self.get_response(selection_type, selected_id, dof_index)

            self.model_results[key] = {
                "x_data": self.frequencies,
                "y_data": unit_factor * y_data,
                "x_label": "Frequency [Hz]",
                "y_label": self.y_label,
                "title": self.title,
                "data_type": self.y_label,
                "legend": legend_label,
                "units": self.unit,
                "color": get_color(i),
                "linestyle": "-",
            }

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

    def get_ylabel(self) -> str:
        dof_index = self.get_dof_index()
        index = self.get_structure_data_index()

        directions = ["x", "y", "z", "x", "y", "z"]
        dof_label = "u" if dof_index < 3 else "\u03b8"
        data_types = ["${}_{}$", "$d{}_{}$/dt", "d²${}_{}$/dt²"]

        text = data_types[index].format(dof_label, directions[dof_index])
        results_label = self.comboBox_structural_results.currentText().split(" ")[0]

        if index and dof_index >= 3:
            return f"Angular {results_label.lower()} {text}"

        return f"{results_label} {text}"

    def get_unit_factor(self):

        index = self.get_structure_data_index()
        unit_label = self.comboBox_output_units.currentText().split("/")[0]

        if index <= 2:
            if unit_label == "g":
                unit_factor = 1 / 9.80665
            else:
                unit_factor = convert_length_unit(1, "m", unit_label)
        else:
            unit_factor = convert_angle_unit(1, "rad", unit_label)

        return unit_factor

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Enter or event.key() == Qt.Key_Return:
            self.plot_data_callback()
        
    def closeEvent(self, a0: QCloseEvent | None) -> None:

        if self.exporter is not None:
            self.exporter.close()

        if self.plotter is not None:
            self.plotter.close()

        return super().closeEvent(a0)
    
def get_color(index: int):

    colors = [  
        (0,0,1), 
        (0,0,0), 
        (1,0,0),
        (0,1,1), 
        (1,0,1), 
        (1,1,0),
        (0.25,0.25,0.25),
        ]

    if index <= 6:
        return colors[index]

    return tuple(np.random.randint(0, 255, size=3) / 255)
