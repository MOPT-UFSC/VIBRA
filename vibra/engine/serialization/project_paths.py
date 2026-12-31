import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Optional


class ProjectPaths:
    def __init__(self, working_directory: Optional[Path | str] = None):
        self._tmp_dir = TemporaryDirectory(prefix="project_")
        self.set_working_directory(working_directory)

    def set_working_directory(self, working_directory):
        if working_directory is None:
            working_directory = self._tmp_dir.name

        self.working_directory = Path(working_directory)

        if not self.working_directory.exists():
            self.working_directory.mkdir(parents=True)

        self.project_setup_filepath = self.working_directory / "project_setup.json"
        self.fluid_library_filepath = self.working_directory / "fluid_library.json"
        self.material_library_filepath = self.working_directory / "material_library.json"
        self.geometry_data_filepath = self.working_directory / "geometry_data.hdf5"
        self.model_properties_filepath = self.working_directory / "model_properties.json"
        self.mesh_data_filepath = self.working_directory / "mesh_data.hdf5"
        self.mesh_quality_data_filepath = self.working_directory / "mesh_quality_data.json"
        self.imported_table_data_filepath = self.working_directory / "imported_tables_data.hdf5"
        self.results_data_filepath = self.working_directory / "results_data.hdf5"
        self.thumbnail_filepath = self.working_directory / "thumbnail.png"
        self.harmonic_solution_filepath = self.working_directory / "harmonic_solution.hdf5"
        self.modal_solution_filepath = self.working_directory / "modal_solution.hdf5"
        self.static_solution_filepath = self.working_directory / "static_solution.hdf5"
        self.hashes_filepath = self.working_directory / "hashes.json"
        self.geometry_folder = self.working_directory / "geometry_file"
        self.temporary_folder_path = self.working_directory / "temp"

    @property
    def results_paths(self):
        return [
            self.results_data_filepath,
            self.harmonic_solution_filepath,
            self.modal_solution_filepath,
            self.static_solution_filepath,
        ]

    def clear_data(self):
        shutil.rmtree(self.working_directory, ignore_errors=True)
        self.working_directory.mkdir(parents=True)

    def is_empty(self):
        return not any(self.working_directory.iterdir())

    def remove_temporary_folder(self):
        if self.temporary_folder_path.exists():
            shutil.rmtree(self.temporary_folder_path, ignore_errors=True)