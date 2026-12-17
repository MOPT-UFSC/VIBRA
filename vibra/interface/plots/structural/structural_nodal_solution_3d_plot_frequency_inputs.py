import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout, QTreeWidgetItem

from vibra import app
from vibra.interface.loading_window import LoadingWindow
from vibra.interface.plots.general.animation_widget import AnimationWidget
from vibra.interface.plots.general.results_display_widget import ResultsDisplayWidget
from vibra.interface.ui_generated.plots.structural.structural_nodal_solution_3d_plot_frequency_inputs_ui import (
    StructuralNodalSolution3dPlotFrequencyInputs_UI,
)
from vibra.interface.viewer_3d.plot_setup import DisplacementDataType, DisplacementFieldPlotSetupFrequency


class StructuralNodalSolution3dPlotFrequencyInputs(StructuralNodalSolution3dPlotFrequencyInputs_UI):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self._initialize()
        self._configure_widgets()
        self._add_animation_widget()
        self._add_color_widget()
        self._create_connections()

        self.load_frequencies()

    def showEvent(self, event):
        super().showEvent(event)

        app().main_window.show_results_render_widget()

        if not app().main_window.action_show_structural_domains.isChecked():
            app().main_window.action_show_structural_domains.trigger()

    def _initialize(self):
        self.selected_frequency_index = None

    def _configure_widgets(self):

        self.lineEdit_selected_frequency.setDisabled(True)
        self.lineEdit_selected_frequency.setProperty("status", "information")

        for i, width in enumerate([80, 140]):
            self.treeWidget_frequencies.setColumnWidth(i, width)
            self.treeWidget_frequencies.headerItem().setTextAlignment(i, Qt.AlignCenter)

    def _create_connections(self):

        # QComboBox connections
        self.comboBox_plot_type.currentIndexChanged.connect(self.plot_data_callback)
        self.comboBox_plotting_results.currentIndexChanged.connect(self.update_plotting_results_combo_box_items)

        # QTreeWidget connections
        self.treeWidget_frequencies.itemClicked.connect(self.on_click_item)
        self.treeWidget_frequencies.itemDoubleClicked.connect(self.on_click_item)

        self.animation_widget.comboBox_multiplification_factor.currentIndexChanged.connect(self.plot_data_callback)
        self.results_display_widget.colormap_changed.connect(self.animation_widget.update_color_and_deformation)
        self.results_display_widget.min_max_value_changed.connect(self.animation_widget.update_color_and_deformation)

        self.update_animation_widget_visibility()

    def _add_animation_widget(self):
        self.grid_layout = QGridLayout()
        self.grid_layout.setContentsMargins(0, 0, 0, 0)
        self.frame_animation.setLayout(self.grid_layout)

        self.animation_widget = AnimationWidget()
        self.grid_layout.addWidget(self.animation_widget)
        self.frame_animation.setFixedHeight(230)

    def _add_color_widget(self):
        grid_layout = QGridLayout()
        grid_layout.setContentsMargins(0, 0, 0, 0)
        self.frame_color.setLayout(grid_layout)

        self.results_display_widget = ResultsDisplayWidget()
        grid_layout.addWidget(self.results_display_widget)
        self.frame_color.setFixedHeight(140)

    def update_plotting_results_combo_box_items(self):
        prefixes = ["u", "v", "a"]
        ind = self.get_number_of_differentiations()
        prefix = prefixes[ind]

        self.comboBox_plot_type.blockSignals(True)
        self.comboBox_plot_type.clear()

        for suffix in ["sum", "x", "y", "z"]:
            self.comboBox_plot_type.addItem(f"{prefix}_{suffix}")

        self.comboBox_plot_type.blockSignals(False)
        self.plot_data_callback()

    def update_animation_widget_visibility(self):
        return
        index = self.comboBox_plot_type.currentIndex()
        if index >= 4:
            self.animation_widget.setDisabled(True)
        else:
            self.animation_widget.setDisabled(False)

    def get_plot_type(self) -> DisplacementDataType:
        prefixes = ["u", "v", "a"]
        suffixes = ["sum", "x", "y", "z"]

        ind_dformat = self.get_number_of_differentiations()
        ind_ptype = self.comboBox_plot_type.currentIndex()

        return DisplacementDataType(f"{prefixes[ind_dformat]}_{suffixes[ind_ptype]}")

    def get_plot_units(self) -> str:
        units = ["m", "m/s", "m/s²", "mm", "mm/s", "mm/s²", "um", "um/s", "um/s²"]
        return units[self.comboBox_plotting_results.currentIndex()]

    def get_unit_factor(self) -> float:
        unit_factors = [1.0, 1e3, 1e6]
        return unit_factors[self.comboBox_plotting_results.currentIndex() // 3]

    def plot_data_callback(self):
        self.update_animation_widget_visibility()
        if self.lineEdit_selected_frequency.text() == "":
            return

        frequency_selected = float(self.lineEdit_selected_frequency.text())
        selector_mask = np.abs(self.frequencies - frequency_selected) < 1e-6

        if selector_mask.any():
            self.selected_frequency_index = self.indices[selector_mask][0]

        if self.selected_frequency_index is None:
            return

        self.animation_widget.reset_sliders()
        self.results_display_widget.configure_validators(-1e14, 1e14)

        plot_setup = DisplacementFieldPlotSetupFrequency(
            phase=self.animation_widget.phase_in_radians,
            magnification_factor=self.animation_widget.magnification_factor,
            index=self.selected_frequency_index,
            plot_type=self.get_plot_type(),
            unit=self.get_plot_units(),
            n_diff=self.get_number_of_differentiations(),
            unit_factor=self.get_unit_factor()
        )

        self.animation_widget.stop_animation()

        def update_render():
            rrw = app().main_window.results_render_widget
            rrw.set_plot_setup(plot_setup)
            rrw.update_plot()

        LoadingWindow(update_render, delayed=False).run()

    def get_selected_frequency_index(self):
        if self.selected_frequency_index is not None:
            return self.selected_frequency_index

        return 0

    def get_number_of_differentiations(self):
        return self.comboBox_plotting_results.currentIndex() % 3

    def configure_results_display_widget(self):
        self.results_display_widget.configure_widget()

    def load_frequencies(self):
        self.treeWidget_frequencies.setDisabled(False)
        if not isinstance(app().project.model.frequencies, np.ndarray):
            return

        self.frequencies = app().project.model.frequencies
        self.indices = np.arange(len(self.frequencies), dtype=int)

        self.treeWidget_frequencies.clear()
        for index, frequency in enumerate(self.frequencies):
            round_freq = round(frequency, 12)
            item = QTreeWidgetItem([str(index + 1), f"{round_freq}"])

            for i in range(2):
                item.setTextAlignment(i, Qt.AlignCenter)

            self.treeWidget_frequencies.addTopLevelItem(item)

        first_item = self.treeWidget_frequencies.topLevelItem(0)
        first_item.setSelected(True)
        self.treeWidget_frequencies.itemClicked.emit(first_item, 0)

    def on_click_item(self, item: QTreeWidgetItem):
        self.lineEdit_selected_frequency.setText(item.text(1))
        self.plot_data_callback()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Enter or event.key() == Qt.Key_Return:
            self.plot_data_callback()
        elif event.key() == Qt.Key_Escape:
            self.close()
