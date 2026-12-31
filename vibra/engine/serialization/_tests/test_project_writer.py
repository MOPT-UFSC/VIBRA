import zipfile
from pathlib import Path

import pytest

from vibra.engine.serialization.project_paths import ProjectPaths
from vibra.engine.serialization.project_writer import ProjectWriter


def test_write_file_writes_working_directory_into_zip(tmp_path: Path):
    working_dir = tmp_path / "working_dir"
    paths = ProjectPaths(working_dir)
    (working_dir / "example.txt").write_text("project data")

    project_path = tmp_path / "project.vibra"
    ProjectWriter(paths).write_file(project_path)

    assert project_path.is_file()
    with zipfile.ZipFile(project_path) as file:
        assert file.read("example.txt") == b"project data"


def test_write_file_raises_when_parent_folder_does_not_exist(tmp_path: Path):
    working_dir = tmp_path / "working_dir"
    paths = ProjectPaths(working_dir)
    (working_dir / "example.txt").write_text("project data")

    project_path = tmp_path / "missing" / "nested" / "project.vibra"

    with pytest.raises(FileNotFoundError):
        ProjectWriter(paths).write_file(project_path)

    assert not project_path.exists()
    assert not project_path.parent.exists()
