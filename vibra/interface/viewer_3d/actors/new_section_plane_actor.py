from molde.colors import color_names
from vtkmodules.vtkFiltersSources import (
    vtkCubeSource,
)
from vtkmodules.vtkRenderingCore import vtkActor, vtkPolyDataMapper

from vibra.engine.model import Model
from vibra.utils.interface_utils import SectionPlane, SectionPlaneMode


class SectionPlaneActor(vtkActor):
    def __init__(self, model: Model):
        self.model = model
        self.section_plane: SectionPlane | None = None
        self.last_mesh_id: int = 0
        self.mesh_scale = 1

        self._create_variables()
        self._configure_actors_parameters()

    def _create_variables(self):
        self.source = vtkCubeSource()
        self.mapper = vtkPolyDataMapper()

    def _configure_actors_parameters(self):
        self.source.SetCenter(0, 0, 0)
        self.source.SetXLength(0.0001)
        self.source.SetYLength(1)
        self.source.SetZLength(1)
        self.source.Update()

        self.mapper.SetInputData(self.source.GetOutput())
        self.mapper.StaticOn()

        self.PickableOff()
        self.GetProperty().LightingOff()

    def update(self):
        if self.section_plane is None:
            self.VisibilityOff()
            return

        match self.section_plane.mode:
            case SectionPlaneMode.DISABLED:
                self.VisibilityOff()
                return

            case SectionPlaneMode.PREVIEWING:
                color = color_names.BLUE
                self.GetProperty().SetColor(*color.to_rgb_f())
                self.GetProperty().SetOpacity(1)

            case SectionPlaneMode.CUTTING:
                color = color_names.GRAY
                self.GetProperty().SetColor(*color.to_rgb_f())
                self.GetProperty().SetOpacity(0.3)

        mesh = self.model.mesh
        if mesh is None:
            return

        if id(mesh) != self.last_mesh_id:
            self.mesh_scale = mesh.get_principal_diagonal_structure_parallelepiped()
            self.last_mesh_id = id(mesh)

        self.SetVisibility(self.section_plane.visible)
        self.SetPosition(tuple(self.section_plane.origin))
        self.SetOrientation(tuple(self.section_plane.orientation))
        self.SetScale(self.mesh_scale)
