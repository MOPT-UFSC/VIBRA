
from PySide6.QtGui import Qt
from PySide6.QtWidgets import QLabel, QLineEdit

from vibra import app
from vibra.engine import AnalysisID, StaticAnalysisSetup
from vibra.interface import error_title
from vibra.interface.common.common_interface import check_mesh_related_issues  #, mesher_interface_callback
from vibra.interface.general.print_message_input import PrintMessageInput
from vibra.interface.numeric_checks.double_validator import StrictDoubleValidator
from vibra.interface.ui_generated.analysis.static_analysis_input_ui import StaticAnalysisInput_UI


class StaticAnalysisInput(StaticAnalysisInput_UI):
    def __init__(self):
        super().__init__()
        app().main_window.set_input_widget(self)

        self._initialize()
        self._config_window()
        self._configure_validators()
        self._create_connections()
        self._load_analysis_setup()
        check_mesh_related_issues(self.pushButton_run_analysis)

        while self.keep_window_open:
            self.exec()

    def _configure_validators(self):

        self.lineEdit_acceleration_x_axis.setValidator(StrictDoubleValidator(-1e8, 1e8, 6))
        self.lineEdit_acceleration_y_axis.setValidator(StrictDoubleValidator(-1e8, 1e8, 6))
        self.lineEdit_acceleration_z_axis.setValidator(StrictDoubleValidator(-1e8, 1e8, 6))

    def _initialize(self):
        self.keep_window_open = True
        self.proceed_solution = False

    def _config_window(self):
        self.setWindowFlags(Qt.WindowStaysOnTopHint)
        self.setWindowModality(Qt.WindowModal)
        self.setWindowIcon(app().main_window.vibra_icon)
        self.setWindowTitle("Vibra")

    def _create_connections(self):

        self.checkBox_self_weight_load.stateChanged.connect(self.weight_load_state_changed_callback)

        self.pushButton_run_analysis.clicked.connect(self.run_analysis)
        self.pushButton_enter_setup.clicked.connect(self.enter_setup_callback)

    def weight_load_state_changed_callback(self):
        self_weight_load = self.checkBox_self_weight_load.isChecked()
        for widget in [QLabel, QLineEdit]:
            for _widget in self.findChildren(widget):
                if _widget == self.label_title:
                    continue

                _widget.setEnabled(self_weight_load)

        if not self_weight_load:
            return

        if self.lineEdit_acceleration_x_axis.text() == "--":
            self.lineEdit_acceleration_x_axis.setText("0.0")

        if self.lineEdit_acceleration_y_axis.text() == "--":
            self.lineEdit_acceleration_y_axis.setText("-9.80665")

        if self.lineEdit_acceleration_z_axis.text() == "--":
            self.lineEdit_acceleration_z_axis.setText("0.0")

    def _load_analysis_setup(self):

        analysis_setup = app().project.model.analysis_setup
        if not isinstance(analysis_setup, StaticAnalysisSetup):
            self.checkBox_external_loads.setChecked(True)
            self.checkBox_self_weight_load.setChecked(True)
            return

        external_loads = analysis_setup.external_loads
        self_weight_load = analysis_setup.self_weight_load
        gravity_vector = analysis_setup.gravity_vector

        self.checkBox_external_loads.setChecked(external_loads) 
        self.checkBox_self_weight_load.setChecked(self_weight_load)

        self.lineEdit_acceleration_x_axis.setText(f"{gravity_vector[0]}" if self_weight_load else "--")
        self.lineEdit_acceleration_y_axis.setText(f"{gravity_vector[1]}" if self_weight_load else "--")
        self.lineEdit_acceleration_z_axis.setText(f"{gravity_vector[2]}" if self_weight_load else "--")

    def enter_setup_callback(self):

        gravity_vector = []
        self_weight_load = self.checkBox_self_weight_load.isChecked()

        if self_weight_load:
            line_edits = [
                self.lineEdit_acceleration_x_axis,
                self.lineEdit_acceleration_y_axis,
                self.lineEdit_acceleration_z_axis,
            ]

            for line_edit in line_edits:
                str_value = line_edit.text()
                gravity_vector.append(0. if str_value == "" else float(str_value))

            if not any(gravity_vector):
                title = "Invalid gravity vector detected"
                message = "Enter a valid gravity vector if you'd like to include the self-weight load effects."
                PrintMessageInput([error_title, title, message])
                return

        external_loads = self.checkBox_external_loads.isChecked()

        analysis_setup = StaticAnalysisSetup(
            analysis_id = AnalysisID.STRUCTURAL_STATIC,
            external_loads = external_loads,
            self_weight_load = self_weight_load,
            gravity_vector = gravity_vector,
        )

        app().project.configure_analysis(analysis_setup)
        app().main_window.analysis_toolbar.enable_pushbutons.emit()

        if app().main_window.action_results_workspace.isChecked():
            app().main_window.action_model_workspace_callback()

        self.close()

    def run_analysis(self):

        # if not app().project.model.is_there_a_valid_mesh():
        #     if mesher_interface_callback(self, close_after_generate=True):
        #         return

        if self.enter_setup_callback():
            return

        self.proceed_solution = True
        app().main_window.analysis_toolbar.enable_pushbutons.emit()
        self.close()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Enter or event.key() == Qt.Key_Return:
            self.run_analysis()
        elif event.key() == Qt.Key_Escape:
            self.close()

    def closeEvent(self, a0):
        self.keep_window_open = False
        return super().closeEvent(a0)