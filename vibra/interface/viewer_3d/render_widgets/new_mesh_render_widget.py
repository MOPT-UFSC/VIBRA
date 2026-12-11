from collections import defaultdict
from collections.abc import Sequence

from molde.colors import Color, color_names
from molde.interactor_styles.box_selection_style import BoxSelectionInteractorStyle
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from vibra.engine.model import Model
from vibra.interface.general.entity_visibility_handler import EntityVisibilityHandler
from vibra.interface.general.selection_handler import SelectionHandler
from vibra.interface.viewer_3d.actors.mesh_actor import MeshActor
from vibra.interface.viewer_3d.actors.new_section_plane_actor import SectionPlaneActor
from vibra.interface.viewer_3d.render_widgets.model_info_text import (
    mesh_faces_info_text,
    mesh_solids_info_text,
    mesh_structural_boundary_conditions_info_text,
    nodes_info_text,
)
from vibra.interface.viewer_3d.render_widgets.vibra_render_widget import (
    VibraRenderWidget,
)
from vibra.utils.interface_utils import ColorMode, SectionPlane, VisualizationFilter
from vibra.utils.time_utils import function_timer


class NewMeshRenderWidget(VibraRenderWidget):
    def __init__(self):
        super().__init__()
        self.set_interactor_style(BoxSelectionInteractorStyle())

        self.visualization_filter = VisualizationFilter(
            lines=True,
            faces=True,
            color_mode=ColorMode.EMPTY,
        )
        self.create_actors()

        self.left_clicked.connect(self.click_start_callback)
        self.left_released.connect(self.click_end_callback)

    def create_actors(self):
        self.create_axes()
        self.create_scale_bar()

        self.section_plane_actor = SectionPlaneActor(self.model)
        self.add_actors(self.section_plane_actor)

        self.mesh_actor = MeshActor(self.model)
        self.add_actors(self.mesh_actor)

    def set_model(self, model: Model | None):
        super().set_model(model)
        self.mesh_actor.model = model
        self.section_plane_actor.model = model

    def set_section_plane(self, section_plane: SectionPlane):
        super().set_section_plane(section_plane)
        self.mesh_actor.section_plane = section_plane
        self.section_plane_actor.section_plane = section_plane

        if section_plane.mode == SectionPlane.SectionMode.PREVIEWING:
            self.mesh_actor.set_ghost_visibility(True)
            self.section_plane_actor.update()
            self.render()

    def set_entity_visibility_handler(self, entity_visibility_handler: EntityVisibilityHandler | None):
        super().set_entity_visibility_handler(entity_visibility_handler)
        self.mesh_actor.entity_visibility_handler = entity_visibility_handler

    @function_timer
    def update_plot(self, reset_camera: bool = False):
        super().update_plot()

        if self.isVisible() or reset_camera:
            self._must_update = False
        else:
            self._must_update = True
            return

        self.section_plane_actor.update()
        self.mesh_actor.update()

        self.update_visualization()

        if reset_camera:
            self.renderer.ResetCamera()

        self.render()

    @function_timer
    def update_visualization(self):
        self._update_nodes_appearance()
        self._update_edges_appearance()
        self._update_elements_appearance()
        self._update_ghost_visibility()

        self._update_theme()
        self._update_info_text()

        self.mesh_actor.update_caches()

    def _update_nodes_appearance(self):
        self.mesh_actor.set_nodes_visibility(visible=self.visualization_filter.points)
        if not self.visualization_filter.points:
            return

        self.mesh_actor.set_node_color(self.user_preferences.nodes_points_color)
        self.mesh_actor.set_nodes_size(self.user_preferences.nodes_size)

        if self.selection_handler is not None:
            self.mesh_actor.paint_nodes(
                self.user_preferences.selection_nodes_points_color,
                self.selection_handler.mesh_nodes,
            )

    def _update_edges_appearance(self):
        self.mesh_actor.set_edges_visibility(visible=self.visualization_filter.lines)
        if not self.visualization_filter.lines:
            return

        self.mesh_actor.set_edge_color(self.user_preferences.edges_color)
        self.mesh_actor.set_edge_thickness(self.user_preferences.edges_thickness)

    def _update_elements_appearance(self):
        self.mesh_actor.set_surfaces_visibility(visible=self.visualization_filter.faces)
        self.mesh_actor.set_solids_visibility(visible=self.visualization_filter.faces)

        if not self.visualization_filter.faces:
            return

        if self.visualization_filter.color_mode == ColorMode.EMPTY:
            self.mesh_actor.set_surface_color(self.user_preferences.faces_color)
            self.mesh_actor.set_volume_color(self.user_preferences.volumes_color)
        else:
            self._paint_surfaces_with_composition()

        if self.selection_handler is not None:
            self.mesh_actor.paint_solid_elements(
                self.user_preferences.selection_volumes_color,
                self.selection_handler.mesh_solids,
            )
            self.mesh_actor.paint_face_elements(
                self.user_preferences.selection_faces_color,
                self.selection_handler.mesh_faces,
            )
            self.mesh_actor.paint_volumes(
                self.user_preferences.selection_volumes_color,
                self.selection_handler.geometry_volumes,
            )
            self.mesh_actor.paint_surfaces(
                self.user_preferences.selection_faces_color,
                self.selection_handler.geometry_surfaces,
            )

        self.mesh_actor.show_volumes()
        self.mesh_actor.show_surfaces()
        if (self.entity_visibility_handler is not None) and self.entity_visibility_handler.has_hidden_entity():
            self.mesh_actor.hide_volumes(self.entity_visibility_handler.get_hidden_volumes())
            self.mesh_actor.hide_surfaces(self.entity_visibility_handler.get_hidden_surfaces())

        if (self.section_plane is not None) and (self.section_plane.mode == SectionPlane.SectionMode.CUTTING) and (self.section_plane.only_section):
            self.mesh_actor.set_surfaces_visibility(False)
            self.mesh_actor.set_solids_visibility(False)
            self.mesh_actor.set_section_visibility(True)

    def _update_ghost_visibility(self):
        parts_hidden = self.entity_visibility_handler.are_parts_hidden()
        section_plane = self.section_plane.mode == SectionPlane.SectionMode.CUTTING
        self.mesh_actor.set_ghost_visibility(visible=self.visualization_filter.ghost and (parts_hidden or section_plane))

    def _paint_surfaces_with_composition(self):
        if self.model is None:
            return

        mesh = self.model.mesh
        if mesh is None:
            return

        properties = self.model.properties
        color_to_volumes = defaultdict(list)

        for volume in self.entity_visibility_handler.get_visible_volumes():
            fluid = properties._get_property("fluid", volume=volume)
            material = properties._get_property("material", volume=volume)
            porous = properties._get_property("porous_material_model", volume=volume)

            if porous is not None:
                color = color_names.YELLOW_6
            elif material is not None:
                color = Color(*material.color)
            elif fluid is not None:
                color = Color(*fluid.color)
            else:
                color = color_names.WHITE

            color_to_volumes[color].append(volume)

        for color, volumes in color_to_volumes.items():
            self.mesh_actor.paint_volumes(color, volumes)

    def click_end_callback(self, x1: int, y1: int):
        # TODO: move this method to the tools
        mouse_moved = self.mouse_moved(x1, y1)

        if mouse_moved:
            selection = self.area_pick(self._last_click_position[0], self._last_click_position[1], x1, y1)
        else:
            selection = self.pick(x1, y1)

        modifiers = QApplication.keyboardModifiers()
        ctrl_pressed = modifiers & Qt.KeyboardModifier.ControlModifier
        alt_pressed = modifiers & Qt.KeyboardModifier.AltModifier

        self.selection_handler.update_from(
            selection,
            join=ctrl_pressed,
            remove=alt_pressed,
        )

    def pick(self, x: int, y: int) -> SelectionHandler:
        picked = self.mesh_actor.pick(x, y, self.renderer)

        selection = SelectionHandler(self.model)
        selection.set_mesh_selection(
            nodes=picked.picked_nodes,
            faces=picked.picked_faces,
            solids=picked.picked_solids,
        )
        return selection

    def area_pick(self, x0: int, y0: int, x1: int, y1: int) -> SelectionHandler:
        picked = self.mesh_actor.area_pick(x0, y0, x1, y1, self.renderer)

        selection = SelectionHandler(self.model)
        selection.set_mesh_selection(
            nodes=picked.picked_nodes,
            faces=picked.picked_faces,
            solids=picked.picked_solids,
        )
        return selection

    def _first_visible_volume(self, volumes: Sequence[int]) -> int | None:
        if self.entity_visibility_handler is None:
            return None

        for volume in volumes:
            if volume not in self.entity_visibility_handler._volumes_to_hide:
                return volume

    def _update_info_text(self):
        text = ""
        text += nodes_info_text()
        text += mesh_faces_info_text()
        text += mesh_solids_info_text()
        text += mesh_structural_boundary_conditions_info_text()

        self.set_info_text(text)
        self.update()
