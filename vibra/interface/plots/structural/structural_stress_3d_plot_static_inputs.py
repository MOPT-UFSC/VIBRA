from time import perf_counter

import numpy as np
from PySide6.QtCore import QSignalBlocker, Qt, Signal
from PySide6.QtWidgets import QGridLayout

from vibra import app
from vibra.interface.loading_window import LoadingWindow
from vibra.interface.numeric_checks.unit_utilities import convert_stress_unit
from vibra.interface.plots.general.animation_widget import AnimationWidget
from vibra.interface.plots.general.results_display_widget import ResultsDisplayWidget
from vibra.interface.ui_generated.plots.structural.structural_stress_3d_plot_static_inputs_ui import StructuralStress3dPlotStaticInputs_UI
from vibra.interface.viewer_3d.plot_setup import StressDataType, StressFieldPlotSetupStatic


class StructuralStress3dPlotStaticInputs(StructuralStress3dPlotStaticInputs_UI):
    value_changed = Signal()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self._initialize()
        self._configure_widgets()
        self._add_animation_widget()
        self._add_color_widget()
        self._create_connections()

    def showEvent(self, event=None):
        super().showEvent(event)

        app().main_window.render_widget_changed.emit()
        app().main_window.view_toolbar.disable_selection_tool()

        if self.is_stress_data_computed:
            app().main_window.show_results_render_widget()
        else:
            app().main_window.show_geometry_render_widget()

        if not app().main_window.action_show_structural_domains.isChecked():
            app().main_window.action_show_structural_domains.trigger()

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
    def structural_post(self):
        return app().project.get_structural_postprocessing()

    @property
    def is_stress_data_computed(self):
        return isinstance(self.structural_post.nodal_averaged_stresses_frequency, np.ndarray)

    def _initialize(self):
        pass

    def _configure_widgets(self):

        # update the widgets accessibility
        if self.is_stress_data_computed:
            self.process_stress_field()
        else:
            self.set_frames_disabled(True)

    def set_frames_disabled(self, disabled: bool):
        self.frame_animation.setDisabled(disabled)
        self.frame_color.setDisabled(disabled)
        self.frame_frequency.setDisabled(disabled)
        self.pushButton_process_nodal_stresses.setEnabled(disabled)

    def _create_connections(self):

        # QComboBox connections
        self.comboBox_plot_type.currentIndexChanged.connect(self.plot_data_callback)
        self.comboBox_plotting_results.currentIndexChanged.connect(self.plot_data_callback)
        self.comboBox_stress_units.currentIndexChanged.connect(self.plot_data_callback)

        # QPushButton connection
        self.pushButton_process_nodal_stresses.clicked.connect(self.process_stress_field)

        self.animation_widget.comboBox_multiplification_factor.currentIndexChanged.connect(self.plot_data_callback)
        self.results_display_widget.colormap_changed.connect(self.animation_widget.update_color_and_deformation)
        self.results_display_widget.min_max_value_changed.connect(self.animation_widget.update_color_and_deformation)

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

    def configure_results_display_widget(self):
        self.results_display_widget.configure_widget()

    def update_animation_widget_visibility(self):
        index = self.comboBox_plot_type.currentIndex()
        if index >= 2:
            self.animation_widget.setDisabled(True)
        else:
            self.animation_widget.setDisabled(False)

    def process_stress_field(self):

        # recover the averaged structural stresses
        if not self.is_stress_data_computed:

            def recover_stresses():
                t0 = perf_counter()
                self.structural_post.recover_nodal_averaged_structural_stresses()
                dt = perf_counter() - t0
                print(f"Time to compute all nodal stresses: {dt} s")

            LoadingWindow(recover_stresses, delayed=False).run()

        self.set_frames_disabled(False)
        self.plot_data_callback()

    def plot_data_callback(self):

        stress_index = self.comboBox_plotting_results.currentIndex()
        plot_type = self.get_plot_type()

        if stress_index == 6 and plot_type == StressDataType.NON_ABSOLUTE_ANIMATION:
            with QSignalBlocker(self.comboBox_plot_type):
                self.comboBox_plot_type.setCurrentIndex(1)
                plot_type = self.get_plot_type()

        self.update_animation_widget_visibility()

        if self.get_plot_type() in [StressDataType.ABSOLUTE_ANIMATION, StressDataType.ABSOLUTE_VALUES]:
            self.results_display_widget.configure_validators(0, 1e14)
        else:
            self.results_display_widget.configure_validators(-1e14, 1e14)

        stress_units = self.comboBox_stress_units.currentText()
        unit_factor = convert_stress_unit(1, "Pa", stress_units)

        plot_setup = StressFieldPlotSetupStatic(
            phase=self.animation_widget.phase_in_radians,
            magnification_factor=self.animation_widget.magnification_factor,
            stress_type=stress_index,
            plot_type=plot_type,
            unit=stress_units,
            unit_factor=unit_factor,
        )

        self.animation_widget.reset_sliders()
        self.animation_widget.stop_animation()

        def update_render():
            rrw = app().main_window.results_render_widget
            rrw.set_plot_setup(plot_setup)
            rrw.update_plot()

        LoadingWindow(update_render, delayed=False).run()

        self.showEvent()

    def get_plot_type(self) -> StressDataType:
        plot_types = [
            "non_absolute_animation",
            "absolute_animation",
            "absolute_values",
            "real_values",
            "imag_values",
        ]
        index = self.comboBox_plot_type.currentIndex()
        return StressDataType(plot_types[index])

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Enter or event.key() == Qt.Key_Return:
            self.plot_data_callback()
