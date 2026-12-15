from molde.colors import color_names
from vtkmodules.vtkRenderingCore import vtkCamera

from vibra import app
from vibra.engine.model import Model
from vibra.interface.viewer_3d import sources

from .symbols_actor import SymbolsActor


class SymbolsActorNormal(SymbolsActor):
    def __init__(self, model: Model | None, camera: vtkCamera):
        super().__init__(camera)

        self.model = model

        self.configure_appearance()
        self.build()
        self.set_zbuffer_offsets(1, -6600)
        # as the symbols do not change size when zooming, this is needed for reset_camera to work properly
        self.UseBoundsOff()

    def configure_appearance(self):
        self.GetProperty().SetAmbient(0.5)
        self.PickableOff()

    def build(self):
        self.clear_symbols()

        if self.model is None:
            super().build()
            return

        self._build_nodal_normals()
        self._build_element_normals()
        super().build()

    def _build_nodal_normals(self):
        if not app().main_window.results_render_widget.visualization_filter.nodal_normal_symbols:
            return

        mesh = self.model.mesh
        for (_, node_id), normal_vector in mesh.nodal_normals_data.items():
            coords = mesh.nodal_coordinates[node_id, 1:]
            self.add_marker(sources.create_outwards_arrow_source, coords, normal_vector, color=color_names.GRAY)

    def _build_element_normals(self):
        if not app().main_window.results_render_widget.visualization_filter.element_normal_symbols:
            return

        mesh = self.model.mesh
        visible_surfaces = app().main_window.entity_visibility.get_visible_surfaces()

        for (surface_id, _), (normal, center) in mesh.element_normals_data.items():
            if surface_id in visible_surfaces:
                self.add_marker(
                    sources.create_outwards_arrow_source,
                    center,
                    normal,
                    color=color_names.GRAY,
                )
