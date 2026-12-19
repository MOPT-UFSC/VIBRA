from collections import defaultdict
from collections.abc import Sequence

from molde.colors import Color, color_names
from molde.interactor_styles import BoxSelectionInteractorStyle
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from vibra import app
from vibra.engine.model import Model
from vibra.interface.general.entity_visibility_handler import EntityVisibilityHandler
from vibra.interface.general.selection_handler import SelectionHandler
from vibra.interface.viewer_3d.actors.geometry_actor import (
    GeometryActor,
    GeometryTextures,
)
from vibra.interface.viewer_3d.actors.new_section_plane_actor import SectionPlaneActor
from vibra.interface.viewer_3d.actors.symbols_actor_acoustic import SymbolsActorAcoustic
from vibra.interface.viewer_3d.actors.symbols_actor_normal import SymbolsActorNormal
from vibra.interface.viewer_3d.actors.symbols_actor_structural import (
    SymbolsActorStructural,
)
from vibra.interface.viewer_3d.render_widgets.model_info_text import (
    acoustic_boundary_conditions_info_text,
    faces_info_text,
    fluid_info_text,
    lines_info_text,
    mass_source_info_text,
    material_info_text,
    perforated_plate_info_text,
    points_info_text,
    porous_material_info_text,
    proportional_damping_info_text,
    structural_additional_info_text,
    structural_boundary_conditions_info_text,
    viscous_thermal_info_text,
    volumes_info_text,
)
from vibra.interface.viewer_3d.render_widgets.vibra_render_widget import (
    VibraRenderWidget,
)
from vibra.utils.interface_utils import ColorMode, SectionPlane, SectionPlaneMode


class NewGeometryRenderWidget(VibraRenderWidget):
    def __init__(self):
        super().__init__()
        self.set_interactor_style(BoxSelectionInteractorStyle())

        self.create_actors()

        self.left_clicked.connect(self.click_start_callback)
        self.left_released.connect(self.click_end_callback)

    def create_actors(self):
        self.create_axes()
        self.create_scale_bar()

        self.section_plane_actor = SectionPlaneActor(self.model)
        self.add_actors(self.section_plane_actor)

        self.acoustic_symbols_actor = SymbolsActorAcoustic(self.model, self.renderer.GetActiveCamera())
        self.add_actors(self.acoustic_symbols_actor)

        self.structural_symbols_actor = SymbolsActorStructural(self.model, self.renderer.GetActiveCamera())
        self.add_actors(self.structural_symbols_actor)

        self.normal_symbols = SymbolsActorNormal(self.model, self.renderer.GetActiveCamera())
        self.add_actors(self.normal_symbols)

        self.geometry_actor = GeometryActor(self.model)
        self.add_actors(self.geometry_actor)

    def set_model(self, model: Model | None):
        super().set_model(model)
        self.acoustic_symbols_actor.model = model
        self.structural_symbols_actor.model = model
        self.normal_symbols.model = model
        self.geometry_actor.model = model
        self.section_plane_actor.model = model

    def set_section_plane(self, section_plane: SectionPlane):
        super().set_section_plane(section_plane)
        self.geometry_actor.section_plane = section_plane
        self.section_plane_actor.section_plane = section_plane

        if section_plane.mode == SectionPlaneMode.PREVIEWING:
            self.geometry_actor.set_ghost_visibility(True)
            self.section_plane_actor.update()
            self.render()

    def set_entity_visibility_handler(self, entity_visibility_handler: EntityVisibilityHandler | None):
        super().set_entity_visibility_handler(entity_visibility_handler)
        self.geometry_actor.entity_visibility_handler = entity_visibility_handler

    def update_plot(self, reset_camera: bool = False):
        if self._lazy_plot(forced=reset_camera):
            return

        super().update_plot()

        self.section_plane_actor.update()
        self.geometry_actor.update()
        self.acoustic_symbols_actor.build()
        self.structural_symbols_actor.build()

        self.update_visualization()

        if reset_camera:
            self.renderer.ResetCamera()

        self.render()

    def update_visualization(self):

        if app().main_window.action_show_undefined_domains.isChecked():
            self.acoustic_symbols_actor.SetVisibility(False)
            self.structural_symbols_actor.SetVisibility(False)

        else:
            # It may happen that the analysis toolbar has not been created yet.
            # If so, retrieve the analysis type and physical domain from the project
            try:
                physical_domain = app().main_window.analysis_toolbar.combo_box_physical_domain.currentText()
            except Exception:
                physical_domain = app().project.get_physical_domain()

            acoustic_domains = app().main_window.action_show_acoustic_domains.isChecked()
            structural_domains = app().main_window.action_show_structural_domains.isChecked()

            show_acoustic_symbols = self.visualization_filter.symbols and physical_domain in ["Acoustic", "Coupled"] and not structural_domains

            show_structural_symbols = self.visualization_filter.symbols and physical_domain in ["Structural", "Coupled"] and not acoustic_domains

            self.acoustic_symbols_actor.SetVisibility(show_acoustic_symbols)
            self.structural_symbols_actor.SetVisibility(show_structural_symbols)

        self._update_points_appearance()
        self._update_lines_appearance()
        self._update_surfaces_appearance()
        self._update_ghost_visibility()

        self._update_theme()
        self._update_info_text()

        self.geometry_actor.update_caches()

    def update_normal_symbols(self):
        # this is not a great solution, but I don't know to make it better for now
        self.normal_symbols.build()
        self.render()

    def _update_points_appearance(self):
        self.geometry_actor.set_points_visibility(visible=self.visualization_filter.points)
        if not self.visualization_filter.points:
            return

        self.geometry_actor.set_point_size(self.user_preferences.points_size)
        self.geometry_actor.set_point_color(self.user_preferences.nodes_points_color)
        if self.selection_handler is not None:
            self.geometry_actor.paint_points(
                self.user_preferences.selection_nodes_points_color,
                self.selection_handler.geometry_points,
            )

    def _update_lines_appearance(self):
        self.geometry_actor.set_lines_visibility(visible=self.visualization_filter.lines)
        if not self.visualization_filter.lines:
            return

        self.geometry_actor.set_line_thickness(self.user_preferences.lines_thickness)
        self.geometry_actor.set_line_color(self.user_preferences.lines_color)
        if self.selection_handler is not None:
            self.geometry_actor.paint_lines(
                self.user_preferences.selection_lines_color,
                self.selection_handler.geometry_lines,
            )

    def _update_surfaces_appearance(self):
        self.geometry_actor.set_surfaces_visibility(visible=self.visualization_filter.faces)
        if not self.visualization_filter.faces:
            return

        if self.visualization_filter.color_mode == ColorMode.EMPTY:
            self.geometry_actor.set_surface_color(self.user_preferences.faces_color)
        else:
            self._paint_surfaces_with_composition()

        if self.selection_handler is not None:
            self.geometry_actor.paint_volumes(
                self.user_preferences.selection_volumes_color,
                self.selection_handler.geometry_volumes,
            )
            self.geometry_actor.paint_surfaces(
                self.user_preferences.selection_faces_color,
                self.selection_handler.geometry_surfaces,
            )

        if (self.entity_visibility_handler is not None) and self.entity_visibility_handler.has_hidden_entity():
            self.geometry_actor.hide_volumes()
            self.geometry_actor.show_volumes(list(self.entity_visibility_handler.get_visible_volumes()))
            self.geometry_actor.hide_surfaces(list(self.entity_visibility_handler.get_hidden_surfaces()))
        else:
            self.geometry_actor.show_volumes()

        if (self.section_plane is not None) and (self.section_plane.mode == SectionPlaneMode.CUTTING) and (self.section_plane.only_section):
            self.geometry_actor.set_surfaces_visibility(False)

    def _update_ghost_visibility(self):
        if self.entity_visibility_handler is None:
            return

        parts_hidden = self.entity_visibility_handler.are_parts_hidden()
        section_plane = self.section_plane.mode == SectionPlaneMode.CUTTING
        self.geometry_actor.set_ghost_visibility(visible=self.visualization_filter.ghost and (parts_hidden or section_plane))

    def _paint_surfaces_with_composition(self):
        if self.model is None:
            return

        if self.entity_visibility_handler is None:
            return

        mesh = self.model.mesh
        if mesh is None:
            return

        properties = self.model.properties

        color_to_volumes = defaultdict(list)
        texture_to_surfaces = defaultdict(list)

        for volume in self.entity_visibility_handler.get_visible_volumes():
            fluid = properties._get_property("fluid", volume=volume)
            material = properties._get_property("material", volume=volume)
            porous = properties._get_property("porous_material_model", volume=volume)
            surfaces: list = mesh.surfaces_from_volume.get(volume, [])

            if porous is not None:
                color = color_names.YELLOW_6
                texture = GeometryTextures.SPONGE_TEXTURE

            elif material is not None:
                color = Color(*material.color)
                texture = GeometryTextures.METAL_TEXTURE

            elif fluid is not None:
                color = Color(*fluid.color)
                texture = GeometryTextures.FLAT_TEXTURE

            else:
                color = color_names.WHITE
                texture = GeometryTextures.CHESS_TEXTURE

            color_to_volumes[color].append(volume)
            texture_to_surfaces[texture].extend(surfaces)

        self.geometry_actor.paint_volumes_batched(color_to_volumes)
        self.geometry_actor.set_surface_texture_batched(texture_to_surfaces)

        surfaces_with_perforated_plates = self._surfaces_with_perforated_plate()
        self.geometry_actor.set_surfaces_texture(GeometryTextures.HOLES_TEXTURE, surfaces_with_perforated_plates)
        self.geometry_actor.paint_surfaces(color_names.WHITE, surfaces_with_perforated_plates)

    def click_end_callback(self, x1: int, y1: int):
        # TODO: move this method to the tools

        if self.selection_handler is None:
            return

        mouse_moved = self.mouse_moved(x1, y1)
        if mouse_moved:
            selection = self.area_pick(self._last_click_position[0], self._last_click_position[1], x1, y1)
        else:
            selection = self.pick(x1, y1)

        modifiers = QApplication.keyboardModifiers()
        ctrl_pressed = modifiers & Qt.KeyboardModifier.ControlModifier
        shift_pressed = modifiers & Qt.KeyboardModifier.ShiftModifier
        alt_pressed = modifiers & Qt.KeyboardModifier.AltModifier

        select_volume = any([self._is_double_click, shift_pressed, self.selection_handler.volume_selection_mode])
        if select_volume:
            selection.geometry_surfaces.clear()
        elif selection.geometry_surfaces:
            selection.geometry_volumes.clear()

        if self.entity_visibility_handler is not None:
            # TODO: fix for hidden points and lines
            selection.geometry_surfaces -= self.entity_visibility_handler.get_hidden_surfaces()
            selection.geometry_volumes -= self.entity_visibility_handler.get_hidden_volumes()

        self.selection_handler.update_from(
            selection,
            join=ctrl_pressed,
            remove=alt_pressed,
        )

    def pick(self, x: int, y: int) -> SelectionHandler:
        return self.geometry_actor.pick(x, y, self.renderer)

    def area_pick(self, x0: int, y0: int, x1: int, y1: int) -> SelectionHandler:
        return self.geometry_actor.area_pick(x0, y0, x1, y1, self.renderer)

    def _first_visible_volume(self, volumes: Sequence[int]) -> int | None:
        if self.entity_visibility_handler is None:
            return None

        for volume in volumes:
            if volume not in self.entity_visibility_handler._volumes_to_hide:
                return volume

    def _surfaces_with_perforated_plate(self) -> list[int]:
        # Find both surfaces of a perforated plate
        assert self.model is not None
        assert self.model.mesh is not None

        mesh = self.model.mesh
        properties = self.model.properties

        surfaces_with_perforated_plates = set()
        for surface in mesh.all_surface_ids():
            perforated = properties._get_property("perforated_plate_model", surface=surface)
            decoupling = properties._get_property("degrees_of_freedom_decoupling", surface=surface)
            if (perforated is not None) and (decoupling is not None):
                surfaces_with_perforated_plates.add(surface)
                complementary_surface = decoupling.get("new_surface_id")
                if complementary_surface is not None:
                    surfaces_with_perforated_plates.add(complementary_surface)

        return list(surfaces_with_perforated_plates)

    def _update_info_text(self):
        _, physical_domain = self.get_analysis_type_and_physical_domain()

        text = ""
        text += points_info_text()
        text += lines_info_text()
        text += faces_info_text()
        text += volumes_info_text()

        if physical_domain in ["structural", "coupled"]:
            text += material_info_text()
            text += structural_boundary_conditions_info_text()
            text += structural_additional_info_text()

        if physical_domain in ["acoustic", "coupled"]:
            text += fluid_info_text()
            text += proportional_damping_info_text()
            text += porous_material_info_text()
            text += viscous_thermal_info_text()
            text += perforated_plate_info_text()
            text += acoustic_boundary_conditions_info_text()
            text += mass_source_info_text()

        self.set_info_text(text)
        self.update()

    def get_analysis_type_and_physical_domain(self):
        try:
            analysis_toolbar = app().main_window.analysis_toolbar
            analysis_type = analysis_toolbar.combo_box_analysis_type.currentText()
            physical_domain = analysis_toolbar.combo_box_physical_domain.currentText()
        except Exception:
            analysis_type = app().project.get_analysis_type()
            physical_domain = app().project.get_physical_domain()

        analysis_type = analysis_type.lower()
        physical_domain = physical_domain.lower()

        return analysis_type, physical_domain
