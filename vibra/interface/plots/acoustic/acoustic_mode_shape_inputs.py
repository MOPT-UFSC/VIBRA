import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QGridLayout, QTreeWidgetItem

from vibra import app
from vibra.engine.solution import ModalSolution
from vibra.interface.common.common_interface import export_modal_analysis_results
from vibra.interface.loading_window import LoadingWindow
from vibra.interface.plots.general.animation_widget import AnimationWidget
from vibra.interface.plots.general.results_display_widget import ResultsDisplayWidget
from vibra.interface.ui_generated.plots.acoustic.acoustic_mode_shape_inputs_ui import AcousticModeShapeInputs_UI
from vibra.interface.viewer_3d.plot_setup import PressureFieldPlotSetupFrequency, PressurePlotType


class AcousticModeShapeInputs(AcousticModeShapeInputs_UI):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self._initialize()
        self._add_animation_widget()
        self._add_color_widget()
        self._create_connections()
        self.load_natural_frequencies()

    def showEvent(self, event):
        super().showEvent(event)

        app().main_window.show_results_render_widget()

        if not app().main_window.action_show_acoustic_domains.isChecked():
            app().main_window.action_show_acoustic_domains.trigger()

    def _initialize(self):
        self.mode_index = None

    def _create_connections(self):

        # QComboBox connections
        self.comboBox_plot_type.currentIndexChanged.connect(self.update_plot)

        # QPushButton connections
        self.pushButton_export_results.clicked.connect(self.export_results_callback)

        # QTreeWidget connections
        self.treeWidget_frequencies.itemClicked.connect(self.on_click_item)
        self.treeWidget_frequencies.itemDoubleClicked.connect(self.on_click_item)

        self.results_display_widget.colormap_changed.connect(self.animation_widget.update_color_and_deformation)
        self.results_display_widget.min_max_value_changed.connect(self.animation_widget.update_color_and_deformation)

    def _add_animation_widget(self):

        self.grid_layout = QGridLayout()
        self.grid_layout.setContentsMargins(0, 0, 0, 0)
        self.frame_animation.setLayout(self.grid_layout)

        self.animation_widget = AnimationWidget(frame_factor_visible=False)
        self.grid_layout.addWidget(self.animation_widget)
        self.frame_animation.setFixedHeight(180)

    def _add_color_widget(self):
        grid_layout = QGridLayout()
        grid_layout.setContentsMargins(0, 0, 0, 0)
        self.frame_color.setLayout(grid_layout)

        self.results_display_widget = ResultsDisplayWidget()
        grid_layout.addWidget(self.results_display_widget)
        self.frame_color.setFixedHeight(140)

    def configure_results_display_widget(self):
        self.results_display_widget.configure_widget()

    def _configure_widgets(self):
        self.lineEdit_natural_frequency.setDisabled(True)
        self.lineEdit_natural_frequency.setProperty("status", "information")

        solution = app().project.model.solution
        if not isinstance(solution, ModalSolution):
            return

        if isinstance(solution.complex_natural_frequencies, np.ndarray) and solution.complex_natural_frequencies.size:
            widths = [60, 160]
            headers = ["Mode", "Damped frequency [Hz]", "Damping ratio [--]"]

        else:
            widths = [120, 160]
            headers = ["Mode", "Frequency [Hz]"]

        font = QFont()
        font.setPointSize(9)

        self.treeWidget_frequencies.setColumnCount(len(headers))

        for i, header in enumerate(headers):
            self.treeWidget_frequencies.headerItem().setFont(i, font)
            self.treeWidget_frequencies.headerItem().setText(i, header)
            if i < 2:
                self.treeWidget_frequencies.setColumnWidth(i, widths[i])

            self.treeWidget_frequencies.headerItem().setTextAlignment(i, Qt.AlignmentFlag.AlignCenter)

    def update_animation_widget_visibility(self):
        index = self.comboBox_plot_type.currentIndex()
        if index >= 2:
            self.animation_widget.setDisabled(True)
        else:
            self.animation_widget.setDisabled(False)

    def export_results_callback(self):
        export_modal_analysis_results(self, self.modes_to_frequencies, "acoustic")

    def update_plot(self):
        self.update_animation_widget_visibility()
        if self.lineEdit_natural_frequency.text() == "":
            return

        self.mode_index = self.natural_frequencies.index(self.selected_natural_frequency)
        self.animation_widget.reset_sliders()

        if self.get_plot_type() in [PressurePlotType.ABSOLUTE_ANIMATION, PressurePlotType.ABSOLUTE_VALUES]:
            self.results_display_widget.configure_validators(0, 1e14)
        else:
            self.results_display_widget.configure_validators(-1e14, 1e14)

        plot_setup = PressureFieldPlotSetupFrequency(
            phase=self.animation_widget.phase_in_radians,
            index=self.mode_index,
            plot_type=self.get_plot_type(),
        )

        self.animation_widget.stop_animation()

        def update_render():
            rrw = app().main_window.results_render_widget
            rrw.set_plot_setup(plot_setup)
            rrw.update_plot()

        LoadingWindow(update_render, delayed=False).run()

    def update_transparency_callback(self):
        transparency = self.slider_transparency.value() / 100
        app().main_window.results_render_widget.set_opacity(1 - transparency)

    def get_plot_type(self) -> PressurePlotType:
        plot_types = [
            "non_absolute_animation",
            "absolute_animation",
            "absolute_values",
            "real_values",
            "imag_values",
        ]
        index = self.comboBox_plot_type.currentIndex()
        return PressurePlotType(plot_types[index])

    def load_natural_frequencies(self):
        solution = app().project.model.solution
        if not isinstance(solution, ModalSolution):
            return

        self._configure_widgets()

        if isinstance(solution.complex_natural_frequencies, np.ndarray) and solution.complex_natural_frequencies.size:
            self.natural_frequencies = list(solution.complex_natural_frequencies)
        else:
            self.natural_frequencies = list(solution.natural_frequencies)

        modes = np.arange(1, len(self.natural_frequencies) + 1, 1)
        self.modes_to_frequencies = dict(zip(modes, self.natural_frequencies))

        self.treeWidget_frequencies.clear()
        for mode, value in self.modes_to_frequencies.items():
            if isinstance(value, complex):
                cols = 3
                damping_ratio = -np.real(value) / np.abs(value)
                damped_frequency = np.abs(value) * ((1 - damping_ratio**2) ** (1 / 2))
                new = QTreeWidgetItem([str(mode), str(round(damped_frequency, 4)), str(round(damping_ratio, 4))])
            else:
                cols = 2
                new = QTreeWidgetItem([str(mode), str(round(value, 4))])

            if mode == 1:
                new.setSelected(True)

            for i in range(cols):
                new.setTextAlignment(i, Qt.AlignmentFlag.AlignCenter)

            self.treeWidget_frequencies.addTopLevelItem(new)

        first_item = self.treeWidget_frequencies.topLevelItem(0)
        self.treeWidget_frequencies.scrollToTop()

        if first_item is not None:
            first_item.setSelected(True)
            self.treeWidget_frequencies.itemClicked.emit(first_item, 0)

    def current_mode_index(self):
        if self.mode_index is not None:
            return self.mode_index
        return 0

    def on_click_item(self, item: QTreeWidgetItem):
        selected_frequency = self.modes_to_frequencies[int(item.text(0))]

        if isinstance(selected_frequency, complex):
            damping_ratio = -np.real(selected_frequency) / np.abs(selected_frequency)
            damped_frequency = np.abs(selected_frequency) * ((1 - damping_ratio**2) ** (1 / 2))
            self.lineEdit_natural_frequency.setText(str(round(damped_frequency, 4)))
        else:
            self.lineEdit_natural_frequency.setText(f"{selected_frequency: .6f}")

        self.selected_natural_frequency = selected_frequency
        self.update_plot()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Enter or event.key() == Qt.Key_Return:
            self.update_plot()
