from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QCloseEvent

from vibra import app, TEMP_PROJECT_DIR
from vibra.interface.ui_generated.project.save_project_data_selector_ui import SaveProjectDataSelector_UI


class SaveProjectDataSelector(SaveProjectDataSelector_UI):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        app().main_window.set_input_widget(self)

        self._config_window()
        self._initialize()
        self._configure_qt_variables()
        self._create_connections()

        self.get_required_memory()

        while self.keep_window_open:
            self.exec()

    @property
    def project_paths(self):
        return app().project.project_paths

    def _config_window(self):
        self.setWindowFlags(Qt.WindowStaysOnTopHint)
        self.setWindowModality(Qt.WindowModal)
        self.setWindowIcon(app().main_window.vibra_icon)
        self.setWindowTitle("Vibra")

    def _initialize(self):
        self.keep_window_open = True
        self.complete = False

    def _configure_qt_variables(self):
        self.lineEdit_required_memory.setDisabled(True)

    def _create_connections(self):

        # QCheckBox connections
        self.checkBox_mesh_data.stateChanged.connect(self.remove_solution_data)
        self.checkBox_solution_data.stateChanged.connect(self.get_required_memory)

        # QPushButton connections
        self.pushButton_exit.clicked.connect(self.close)
        self.pushButton_proceed.clicked.connect(self.proceed_callback)

    def get_required_memory(self):

        if not TEMP_PROJECT_DIR.exists():
            self.lineEdit_required_memory.clear()
            return

        size_of_file = get_folder_size(TEMP_PROJECT_DIR) / 1024**2

        if not self.checkBox_solution_data.isChecked():
            results_paths = [
            self.project_paths.harmonic_solution_filepath,
            self.project_paths.modal_solution_filepath,
            self.project_paths.static_solution_filepath,
            ]

            size_of_file -= sum(f.stat().st_size for f in results_paths if f.is_file()) / 1024**2

        if not self.checkBox_mesh_data.isChecked():
            mesh_paths = [
            self.project_paths.mesh_data_filepath,
            self.project_paths.mesh_quality_data_filepath,
            ]

            size_of_file -= sum(f.stat().st_size for f in mesh_paths if f.is_file()) / 1024**2

        self.lineEdit_required_memory.setText(f"{size_of_file : .4}")

    def remove_solution_data(self):
        save_solution = self.checkBox_mesh_data.isChecked()
        self.checkBox_solution_data.setEnabled(save_solution)

        if not save_solution:
            self.checkBox_solution_data.setChecked(False)

        self.get_required_memory()

    def proceed_callback(self):
        self.ignore_results_data =  not self.checkBox_solution_data.isChecked()
        self.ignore_mesh_data = not self.checkBox_mesh_data.isChecked()
        self.complete = True
        self.close()

    def closeEvent(self, a0: QCloseEvent | None) -> None:
        self.keep_window_open = False
        return super().closeEvent(a0)
    
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Enter or event.key() == Qt.Key_Return:
            self.proceed_callback()
        elif event.key() == Qt.Key_Escape:
            self.close()

def get_folder_size(path: Path):
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())