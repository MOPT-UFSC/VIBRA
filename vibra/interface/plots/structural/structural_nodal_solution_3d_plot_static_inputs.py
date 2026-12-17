from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout

from vibra import app
from vibra.interface.loading_window import LoadingWindow
from vibra.interface.plots.general.animation_widget import AnimationWidget
from vibra.interface.plots.general.results_display_widget import ResultsDisplayWidget
from vibra.interface.ui_generated.plots.structural.structural_nodal_solution_3d_plot_static_inputs_ui import (
    StructuralNodalSolution3dPlotStaticInputs_UI,
)
from vibra.interface.viewer_3d.plot_setup import DisplacementDataType, DisplacementFieldPlotSetupStatic


class StructuralNodalSolution3dPlotStaticInputs(StructuralNodalSolution3dPlotStaticInputs_UI):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self._initialize()
        self._configure_widgets()
        self._add_animation_widget()
        self._add_color_widget()
        self._create_connections()

        self.plot_data_callback()

    def showEvent(self, event):
        super().showEvent(event)

        app().main_window.show_results_render_widget()

        if not app().main_window.action_show_structural_domains.isChecked():
            app().main_window.action_show_structural_domains.trigger()

        app().main_window.render_widget_changed.emit()
        app().main_window.view_toolbar.disable_selection_tool()

    def _initialize(self):
        self.selected_frequency_index = None

    def _configure_widgets(self):
        pass

    def _create_connections(self):

        # QComboBox connections
        self.comboBox_plot_type.currentIndexChanged.connect(self.plot_data_callback)
        self.comboBox_plotting_results.currentIndexChanged.connect(self.update_plotting_results_combo_box_items)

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

        self.comboBox_plot_type.blockSignals(True)
        self.comboBox_plot_type.clear()

        for suffix in ["sum", "x", "y", "z"]:
            self.comboBox_plot_type.addItem(f"u_{suffix}")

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
        suffixes = ["sum", "x", "y", "z"]
        ind_ptype = self.comboBox_plot_type.currentIndex()

        return DisplacementDataType(f"u_{suffixes[ind_ptype]}")

    def get_plot_units(self) -> str:
        units = ["m", "mm", "um"]
        return units[self.comboBox_plotting_results.currentIndex()]

    def get_unit_factor(self) -> float:
        unit_factors = [1.0, 1e3, 1e6]
        return unit_factors[self.comboBox_plotting_results.currentIndex()]

    def plot_data_callback(self):

        self.update_animation_widget_visibility()

        self.animation_widget.reset_sliders()
        self.results_display_widget.configure_validators(-1e14, 1e14)

        plot_setup = DisplacementFieldPlotSetupStatic(
            phase=self.animation_widget.phase_in_radians,
            magnification_factor=self.animation_widget.magnification_factor,
            plot_type=self.get_plot_type(),
            unit=self.get_plot_units(),
            n_diff=0,
            unit_factor=self.get_unit_factor(),
        )

        self.animation_widget.stop_animation()

        def update_render():
            rrw = app().main_window.results_render_widget
            rrw.set_plot_setup(plot_setup)
            rrw.update_plot()

        LoadingWindow(update_render, delayed=False).run()

    def configure_results_display_widget(self):
        self.results_display_widget.configure_widget()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Enter or event.key() == Qt.Key_Return:
            self.plot_data_callback()
        elif event.key() == Qt.Key_Escape:
            self.close()
