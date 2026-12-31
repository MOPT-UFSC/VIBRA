import builtins
import functools
import hashlib
import inspect
from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import asdict, dataclass, fields
from enum import Enum, IntEnum, auto
from functools import partial, wraps
from typing import Any

import numpy as np
from molde.colors import Color, color_names
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QWidget
from vtkmodules.vtkRenderingCore import vtkCoordinate

from vibra.interface.enums import Workspaces
from vibra.utils.math_functions import rotation_matrices

window_title = "Error"


class ColorMode(IntEnum):
    EMPTY = auto()
    COLORED = auto()
    MATERIAL = auto()
    FLUID = auto()


@dataclass
class VisualizationFilter:
    points: bool = False
    lines: bool = False
    faces: bool = False
    solids: bool = False
    symbols: bool = False
    ghost: bool = True
    nodal_normal_symbols: bool = False
    element_normal_symbols: bool = False
    color_mode: ColorMode = ColorMode.COLORED

    def is_visible(self, workspace: Workspaces) -> bool:
        if workspace == Workspaces.RESULTS:
            return any([self.faces, self.lines])

        return any([self.points, self.lines, self.faces, self.solids])

    def to_dict(self) -> dict:
        return {key: value for key, value in asdict(self).items() if (value != False) and (key != "color_mode")}

    @classmethod
    def all_true(cls):
        obj = cls()
        for field in fields(obj):
            if isinstance(getattr(obj, field.name), bool):
                setattr(obj, field.name, True)
        return obj

    @classmethod
    def all_false(cls):
        obj = cls()
        for field in fields(obj):
            if isinstance(getattr(obj, field.name), bool):
                setattr(obj, field.name, False)
        return obj

    @classmethod
    def default(cls, workspace: Workspaces):
        if workspace == Workspaces.RESULTS:
            return cls(faces=True, solids=True)

        return cls(lines=True, faces=True, solids=True, symbols=True)


@dataclass
class GeometryRendererConfig:
    points_color: Color = color_names.YELLOW_5
    lines_color: Color = color_names.BLACK
    surfaces_color: Color = color_names.WHITE
    selected_points_color: Color = color_names.RED
    selected_lines_color: Color = color_names.RED
    selected_surfaces_color: Color = color_names.BLUE
    background_top: Color = Color("#0b0f17")
    background_bottom: Color = Color("#3e424d")
    points_size: int = 15
    lines_thickness: int = 3


@dataclass
class MeshRendererConfig:
    nodes_color: Color = color_names.YELLOW_5
    edges_color: Color = color_names.BLACK
    surfaces_color: Color = color_names.WHITE
    volumes_color: Color = color_names.GRAY_7
    selected_nodes_color: Color = color_names.RED
    selected_edges_color: Color = color_names.RED
    selected_surfaces_color: Color = color_names.BLUE_6
    selected_volumes_color: Color = color_names.BLUE
    background_top: Color = Color("#3e424d")
    background_bottom: Color = Color("#0b0f17")
    nodes_size: int = 10
    edges_thickness: int = 1


class SectionPlaneMode(IntEnum):
    DISABLED = auto()
    PREVIEWING = auto()
    CUTTING = auto()


@dataclass(frozen=True)
class SectionPlane:
    origin: tuple[float, float, float]
    orientation: tuple[float, float, float]
    invert_value: bool = False
    mode: SectionPlaneMode = SectionPlaneMode.CUTTING
    only_section: bool = False
    visible: bool = True

    def get_normal(self) -> tuple[float, float, float]:
        orientation = np.array(self.orientation) * np.pi / 180
        rx, ry, rz = rotation_matrices(*orientation)
        normal = rz @ rx @ ry @ np.array([1, 0, 0, 1])
        normal = normal[:3]

        if self.invert_value:
            normal = -normal

        return normal


@contextmanager
def block_signals[T: QWidget](widget: T) -> Generator[T, None, None]:
    widget.blockSignals(True)
    try:
        yield widget
    finally:
        widget.blockSignals(False)


@contextmanager
def disable_updates(widget: QWidget):
    widget.setUpdatesEnabled(False)
    try:
        yield widget
    finally:
        widget.setUpdatesEnabled(True)


def qt_run_delayed(function):
    """
    Apparently sometimes qt needs a delay to correctly update its internal state.
    This decorator delays a function so they can propperly function.
    """

    @wraps(function)
    def wrapper(*args, **kwargs):
        QTimer.singleShot(0, partial(function, *args, **kwargs))

    return wrapper


def world_to_screen_coords(xyz, renderer):
    coordinate = vtkCoordinate()
    coordinate.SetCoordinateSystemToWorld()
    coordinate.SetValue(xyz)
    view_coords = coordinate.GetComputedViewportValue(renderer)
    return np.array(view_coords)


def screen_to_world_coords(xyz, renderer):
    coordinate = vtkCoordinate()
    coordinate.SetCoordinateSystemToViewport()
    coordinate.SetValue(xyz)
    world_coords = coordinate.GetComputedWorldValue(renderer)
    return np.array(world_coords)


def qt_extensions(extensions: list[str]) -> str:
    return " ".join(f"*.{ext.upper()} *.{ext.lower()}" for ext in extensions)


def preview_cache[T: Callable[..., Any]](func: T) -> T:
    """
    Caches the result of a function based on its source code and arguments.

    It is meant to be used with the cli preview functionality to avoid recomputing
    the same results across executions of the same script.
    """

    source_code = inspect.getsource(func)
    func_hash = hashlib.md5(source_code.encode("utf-8")).hexdigest()

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        cache_store = getattr(builtins, "__HOT_RELOAD_CACHE__", {})

        key = (func.__name__, func_hash, args, frozenset(kwargs.items()))

        if key not in cache_store:
            cache_store[key] = func(*args, **kwargs)

        return cache_store[key]

    return wrapper  # pyright: ignore[reportReturnType]
