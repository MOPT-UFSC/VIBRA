import numpy as np
from vtkmodules.vtkFiltersSources import (
    vtkCubeSource,
)
from vtkmodules.vtkRenderingCore import vtkActor, vtkPolyDataMapper

from vibra.engine.model import Model
from vibra.utils.interface_utils import SectionPlane
from vibra.utils.math_functions import bounds_distance, lerp, rotation_matrices


class SectionPlaneActor(vtkActor):
    def __init__(self, model: Model):
        self.model = model
        self.section_plane: SectionPlane | None = None

        self._create_variables()
        self._configure_actors_parameters()

    def _create_variables(self):
        self.source = vtkCubeSource()
        self.mapper = vtkPolyDataMapper()

    def _configure_actors_parameters(self):
        self.source.SetCenter(0, 0, 0)
        self.source.SetXLength(0.005)
        self.source.SetYLength(1)
        self.source.SetZLength(1)

        self.mapper.StaticOn()

        self.PickableOff()
        self.GetProperty().LightingOff()

    def update(self):
        self.VisibilityOff()

        if self.section_plane is None:
            return

        if self.section_plane.mode == SectionPlane.SectionPlaneMode.DISABLED:
            return

        self.VisibilityOn()
        self.SetPosition(tuple(self.section_plane.origin))
