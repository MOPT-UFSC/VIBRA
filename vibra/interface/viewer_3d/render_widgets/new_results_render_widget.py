import logging
from dataclasses import dataclass

import numpy as np
from PySide6.QtCore import Signal

from vibra.engine import AnalysisID
from vibra.engine.model import Model
from vibra.engine.postprocessing.acoustic_postprocessing import AcousticPostprocessing
from vibra.engine.postprocessing.structural_postprocessing import StructuralPostprocessing
from vibra.interface.general.entity_visibility_handler import EntityVisibilityHandler
from vibra.interface.viewer_3d.actors.new_section_plane_actor import SectionPlaneActor
from vibra.interface.viewer_3d.actors.results_actor import ResultsActor
from vibra.interface.viewer_3d.plot_setup import (
    AllowablePulsationForScrewCompressorsPlotSetup,
    DisplacementFieldPlotSetupFrequency,
    DisplacementFieldPlotSetupStatic,
    DisplacementFieldPlotSetupTime,
    FrequencyPlotSetups,
    NoPlotSetup,
    PlotSetup,
    PressureFieldPlotSetupFrequency,
    PressureFieldPlotSetupTime,
    StaticPlotSetups,
    StressFieldPlotSetupFrequency,
    StressFieldPlotSetupStatic,
    StressFieldPlotSetupTime,
    StressType,
)
from vibra.interface.viewer_3d.render_widgets.model_info_text import (
    allowable_pulsation_for_screw_compressor_info_text,
    analysis_info_text,
)
from vibra.interface.viewer_3d.render_widgets.vibra_render_widget import (
    VibraRenderWidget,
)
from vibra.utils.interface_utils import SectionPlane, SectionPlaneMode

logger = logging.getLogger(__name__)


@dataclass(kw_only=True)
class PostprocessedData:
    deformed_coordinates: np.ndarray | None = None
    color_scalars: np.ndarray | None = None
    domain_nodes: np.ndarray | None = None
    mult_factor: float | None = None
    min_color: float = 0
    max_color: float = 0
    symetric: bool = False
    time_vector: np.ndarray | None = None


class NewResultsRenderWidget(VibraRenderWidget):
    postprocessed_data_changed = Signal()

    def __init__(self):
        super().__init__()

        self.postprocessed_data = PostprocessedData()
        self.frames_data: dict[int, PostprocessedData] = {}
        self._interrupt_cache = False
        self.plot_setup: PlotSetup = NoPlotSetup()
        self.user_min_color = None
        self.user_max_color = None
        self.opacity = 1

        self.create_actors()

    def create_actors(self):
        self.create_axes()
        self.create_scale_bar()
        self.create_color_bar()
        self.colorbar_actor.SetLabelFormat("%+0.1e")

        self.section_plane_actor = SectionPlaneActor(self.model)
        self.add_actors(self.section_plane_actor)

        self.results_actor = ResultsActor(self.model)
        self.add_actors(self.results_actor)

    def set_model(self, model: Model | None):
        super().set_model(model)
        self.results_actor.model = model
        self.section_plane_actor.model = model

    def set_section_plane(self, section_plane: SectionPlane):
        super().set_section_plane(section_plane)
        self.results_actor.section_plane = section_plane
        self.section_plane_actor.section_plane = section_plane

        if section_plane.mode == SectionPlaneMode.PREVIEWING:
            self.results_actor.set_ghost_visibility(True)
            self.section_plane_actor.update()
            self.render()

    def set_entity_visibility_handler(self, entity_visibility_handler: EntityVisibilityHandler | None):
        super().set_entity_visibility_handler(entity_visibility_handler)
        self.results_actor.entity_visibility_handler = entity_visibility_handler

    def set_opacity(self, opacity: float):
        self.results_actor.set_opacity(opacity)
        self.render()

    def update_plot(self, reset_camera: bool = False):
        if self._lazy_plot(forced=reset_camera):
            logger.info("Postpone update")
            return

        logger.info("Updating logo")
        super().update_plot()

        logger.info("Updating section plane")
        self.section_plane_actor.update()

        logger.info("Updating results actor")
        self.results_actor.update()

        logger.info("Updating visualization")
        self.update_visualization()

        if reset_camera:
            logger.info("Reseting camera")
            self.renderer.ResetCamera()

        logger.info("Rendering")
        self.render()

    def update_visualization(self):
        self.results_actor.set_nodes_visibility(visible=self.visualization_filter.points)
        self.results_actor.set_edges_visibility(visible=self.visualization_filter.lines)
        self.results_actor.set_surfaces_visibility(visible=self.visualization_filter.faces)
        self.results_actor.set_solids_visibility(visible=self.visualization_filter.faces)
        self.results_actor.set_section_visibility(False)

        if self.entity_visibility_handler is not None:
            parts_hidden = self.entity_visibility_handler.are_parts_hidden()
            section_plane = self.section_plane.mode == SectionPlaneMode.CUTTING
            self.results_actor.set_ghost_visibility(visible=self.visualization_filter.ghost and (parts_hidden or section_plane))

        self.results_actor.set_nodes_size(self.user_preferences.nodes_size)

        self._update_theme()
        self._update_info_text()
        self._update_colorbar_unit()

        pp = self.postprocessed_data
        self.results_actor.show_results_mode()

        self.results_actor.hide_results()
        if (self.entity_visibility_handler is not None) and self.entity_visibility_handler.has_hidden_entity():
            visible_nodes = self.entity_visibility_handler.get_visible_nodes(pp.domain_nodes)
            self.results_actor.show_results(visible_nodes)
        else:
            self.results_actor.show_results(pp.domain_nodes)

        if pp.deformed_coordinates is None:
            self.results_actor.reset_coordinates()
        else:
            self.results_actor.set_coordinates(pp.deformed_coordinates)

        if pp.color_scalars is None:
            self.results_actor.reset_color_scalars()
            self.colorbar_actor.VisibilityOff()
        else:
            min_color = pp.min_color
            if self.user_min_color:
                min_color = self.user_min_color

            max_color = pp.max_color
            if self.user_max_color is not None:
                max_color = self.user_max_color

            color_table = self.results_actor.set_color_scalars(
                pp.color_scalars,
                min_color,
                max_color,
                colormap=self.user_preferences.color_map,
            )
            self.colorbar_actor.SetLookupTable(color_table)
            self.colorbar_actor.VisibilityOn()

        if (self.section_plane is not None) and (self.section_plane.mode == SectionPlaneMode.CUTTING) and (self.section_plane.only_section):
            self.results_actor.set_surfaces_visibility(False)
            self.results_actor.set_solids_visibility(False)
            self.results_actor.set_section_visibility(True)

        self.results_actor.update_caches()

    def set_plot_setup(self, plot_setup: PlotSetup | None):
        self.clear_cache()

        logger.info("Setting plot setup [5/100]")
        if (plot_setup is None) or isinstance(plot_setup, NoPlotSetup):
            self.plot_setup = NoPlotSetup()
        else:
            assert isinstance(plot_setup, PlotSetup)
            self.plot_setup = plot_setup

        logger.info("Setting plot setup [10/100]")
        self.postprocessed_data = self._get_postprocessed_data()
        self.postprocessed_data_changed.emit()

    def reset_plot_setup(self):
        self.plot_setup = NoPlotSetup()

    def show_frame(self, frame: int):
        logger.info(f"Started showing frame {frame}")

        data = self.frames_data.get(frame)
        if data is None:
            return

        self.results_actor.show_results_mode()

        if data.deformed_coordinates is None:
            self.results_actor.reset_coordinates()
        else:
            self.results_actor.set_coordinates(data.deformed_coordinates)

        if data.color_scalars is None:
            self.results_actor.reset_color_scalars()
            self.colorbar_actor.VisibilityOff()
        else:
            min_color = data.min_color
            if self.user_min_color:
                min_color = self.user_min_color

            max_color = data.max_color
            if self.user_max_color is not None:
                max_color = self.user_max_color

            color_table = self.results_actor.set_color_scalars(
                data.color_scalars,
                min_color,
                max_color,
                colormap=self.user_preferences.color_map,
            )
            self.colorbar_actor.SetLookupTable(color_table)
            self.colorbar_actor.VisibilityOn()

        self.results_actor.update_caches()
        self.render()
        logger.info(f"Finished showing frame {frame}")

    def clear_cache(self):
        self.frames_data.clear()

    def cache_frames(self, total_frames: int) -> bool:
        if all(i in self.frames_data for i in range(total_frames)):
            return True

        new_frames = {}
        min_color = float("+inf")
        max_color = float("-inf")
        for frame in range(total_frames):
            if self._interrupt_cache:
                self.clear_cache()
                self._interrupt_cache = False
                return False

            if frame in new_frames:
                continue

            logger.info(f"Caching frame [{frame + 1}/{total_frames}]")
            data = self._get_postprocessed_data(frame, total_frames)
            new_frames[frame] = data

            min_color = min(min_color, data.min_color)
            max_color = max(max_color, data.max_color)

            if data.symetric:
                mirrored_frame = total_frames - frame - 1
                new_frames[mirrored_frame] = data

        for frame in new_frames.values():
            frame.min_color = min_color
            frame.max_color = max_color

        self.frames_data = new_frames
        return True

    def stop_animation_caching(self):
        self._interrupt_cache = True

    def _get_postprocessed_data(self, frame: int | None = None, total_frames: int | None = None) -> PostprocessedData:
        match self.plot_setup:
            case NoPlotSetup():
                return PostprocessedData()

            case PressureFieldPlotSetupFrequency():
                phase = None
                if (frame is not None) and (total_frames is not None):
                    phase = frame / total_frames * 2 * np.pi
                return self._postprocess_pressure_field_frequency_domain(phase)

            case PressureFieldPlotSetupTime():
                return self._postprocess_pressure_field_time_domain(frame)

            case AllowablePulsationForScrewCompressorsPlotSetup():
                return self._postprocess_allowable_pulsation_for_screw_compressor()

            case DisplacementFieldPlotSetupFrequency():
                phase = None
                if (frame is not None) and (total_frames is not None):
                    phase = frame / total_frames * 2 * np.pi
                return self._postprocess_displacement_field_frequency_domain(phase)

            case DisplacementFieldPlotSetupTime():
                return self._postprocess_displacement_field_time_domain(frame)

            case StressFieldPlotSetupFrequency():
                phase = None
                if (frame is not None) and (total_frames is not None):
                    phase = frame / total_frames * 2 * np.pi
                return self._postprocess_stress_field_frequency_domain(phase)

            case StressFieldPlotSetupTime():
                return self._postprocess_stress_field_time_domain(frame)

            case DisplacementFieldPlotSetupStatic():
                phase = None
                if (frame is not None) and (total_frames is not None):
                    phase = frame / total_frames * np.pi - np.pi / 2
                return self._postprocess_displacement_field_static_domain(phase)

            case StressFieldPlotSetupStatic():
                phase = None
                if (frame is not None) and (total_frames is not None):
                    phase = frame / total_frames * np.pi - np.pi / 2
                return self._postprocess_stress_field_static_domain(phase)

            case _:
                raise NotImplementedError(f'Plot setup "{self.plot_setup}" not implemented.')

    def _postprocess_pressure_field_frequency_domain(self, phase: float | None = None):
        assert isinstance(self.plot_setup, PressureFieldPlotSetupFrequency)
        assert self.model is not None

        postprocessor = self._get_acoustic_postprocessing()
        if postprocessor is None:
            return
        analysis_id = self.model.analysis_id
        phase = self.plot_setup.phase if (phase is None) else (phase)
        data = postprocessor.compute_acoustic_pressures_for_3d_plot_frequency(
            self.plot_setup.index,
            phase,
            self.plot_setup.plot_type,
            unit_factor=self.plot_setup.unit_factor,
            is_modal=analysis_id.is_modal(),
        )

        if data is None:
            return None

        color_scalars, min_value, max_value, is_complex = data
        acoustic_nodes = self.model.domains_processor.nodes_of_domain.get("acoustic")

        _color_scalars = np.zeros(len(self.model.mesh.nodal_coordinates), dtype=np.float32)
        _color_scalars[acoustic_nodes] = color_scalars

        return PostprocessedData(
            color_scalars=_color_scalars,
            domain_nodes=acoustic_nodes,
            min_color=min_value,
            max_color=max_value,
            symetric=not is_complex,
        )

    def _postprocess_pressure_field_time_domain(self, time_index: int | None = None):
        assert isinstance(self.plot_setup, PressureFieldPlotSetupTime)
        assert self.model is not None

        postprocessor = self._get_acoustic_postprocessing()
        if postprocessor is None:
            return

        time_index = self.plot_setup.time_index if (time_index is None) else time_index
        data = postprocessor.compute_acoustic_pressures_for_3d_plot_time(
            time_index,
            self.plot_setup.plot_type,
            unit_factor=self.plot_setup.unit_factor,
            n_div=self.plot_setup.n_div,
            spectral_lines=self.plot_setup.spectral_lines,
            reduced_loop_time=self.plot_setup.reduced_loop_time,
        )

        if data is None:
            return None

        time_vector, color_scalars, min_value, max_value = data
        acoustic_nodes = self.model.domains_processor.nodes_of_domain.get("acoustic")

        _color_scalars = np.zeros(len(self.model.mesh.nodal_coordinates), dtype=np.float32)
        _color_scalars[acoustic_nodes] = color_scalars

        return PostprocessedData(
            color_scalars=_color_scalars,
            domain_nodes=acoustic_nodes,
            min_color=min_value,
            max_color=max_value,
            time_vector=time_vector,
        )

    def _postprocess_allowable_pulsation_for_screw_compressor(self):
        assert isinstance(self.plot_setup, AllowablePulsationForScrewCompressorsPlotSetup)
        assert self.model is not None

        postprocessor = self._get_acoustic_postprocessing()
        if postprocessor is None:
            return

        data = postprocessor.compute_allowable_pulsation_field_for_screw_compressor(
            n_div=self.plot_setup.n_div,
            spectral_lines=self.plot_setup.spectral_lines,
        )

        if data is None:
            return None

        color_scalars, min_value, max_value = data

        # apply the penalization factor, if necessary
        penalization_factor = self.plot_setup.penalization_factor / 100
        max_value *= 1 - penalization_factor

        acoustic_nodes = self.model.domains_processor.nodes_of_domain.get("acoustic")

        _color_scalars = np.zeros(len(self.model.mesh.nodal_coordinates), dtype=np.float32)
        _color_scalars[acoustic_nodes] = color_scalars

        return PostprocessedData(
            color_scalars=_color_scalars,
            domain_nodes=acoustic_nodes,
            min_color=min_value,
            max_color=max_value,
        )

    def _postprocess_displacement_field_frequency_domain(self, phase: float | None = None):
        assert isinstance(self.plot_setup, DisplacementFieldPlotSetupFrequency)
        assert self.model is not None

        postprocessor = self._get_structural_postprocessing()
        if postprocessor is None:
            return

        analysis_id = self.model.analysis_id
        phase = self.plot_setup.phase if (phase is None) else phase
        data = postprocessor.compute_displacements_for_3d_plot(
            self.plot_setup.index,
            phase,
            self.plot_setup.plot_type,
            n_diff=self.plot_setup.n_diff,
            unit_factor=self.plot_setup.unit_factor,
            is_modal=analysis_id.is_modal(),
        )

        if data is None:
            return None

        displacements, color_scalars, min_value, max_value, is_complex = data
        structural_nodes = self.model.domains_processor.nodes_of_domain.get("structural")

        deformed_coords = self.model.mesh.nodal_coordinates[:, 1:].copy()
        max_value = max_value if max_value != 0 else 1.0
        magnification_factor = self.plot_setup.magnification_factor
        mult_factor = 1.0 if magnification_factor is None else magnification_factor / (10 * max_value)
        deformed_coords[structural_nodes, :] += mult_factor * displacements

        _color_scalars = np.zeros(len(self.model.mesh.nodal_coordinates), dtype=np.float32)
        _color_scalars[structural_nodes] = color_scalars

        return PostprocessedData(
            deformed_coordinates=deformed_coords.astype(np.float32),
            color_scalars=_color_scalars,
            domain_nodes=structural_nodes,
            mult_factor=mult_factor,
            min_color=min_value,
            max_color=max_value,
            symetric=not is_complex,
        )

    def _postprocess_displacement_field_time_domain(self, time_index: int | None = None):
        assert isinstance(self.plot_setup, DisplacementFieldPlotSetupTime)
        assert self.model is not None

        postprocessor = self._get_structural_postprocessing()
        if postprocessor is None:
            return

        time_index = self.plot_setup.time_index if (time_index is None) else time_index
        data = postprocessor.compute_displacements_for_3d_plot_time(
            time_index,
            self.plot_setup.plot_type,
            unit_factor=self.plot_setup.unit_factor,
            n_diff=self.plot_setup.n_diff,
            n_div=self.plot_setup.n_div,
            spectral_lines=self.plot_setup.spectral_lines,
            reduced_loop_time=self.plot_setup.reduced_loop_time,
        )

        if data is None:
            return None

        time_vector, displacements, color_scalars, min_value, max_value = data
        structural_nodes = self.model.domains_processor.nodes_of_domain.get("structural")

        deformed_coords = self.model.mesh.nodal_coordinates[:, 1:].copy()
        max_value = max_value if max_value != 0 else 1.0
        magnification_factor = self.plot_setup.magnification_factor
        mult_factor = 1.0 if magnification_factor is None else magnification_factor / (10 * max_value)
        deformed_coords[structural_nodes, :] += mult_factor * displacements

        _color_scalars = np.zeros(len(self.model.mesh.nodal_coordinates), dtype=np.float32)
        _color_scalars[structural_nodes] = color_scalars

        return PostprocessedData(
            deformed_coordinates=deformed_coords.astype(np.float32),
            color_scalars=_color_scalars,
            domain_nodes=structural_nodes,
            mult_factor=mult_factor,
            min_color=min_value,
            max_color=max_value,
            time_vector=time_vector,
        )

    def _postprocess_stress_field_frequency_domain(self, phase: float | None = None):
        assert isinstance(self.plot_setup, StressFieldPlotSetupFrequency)
        assert self.model is not None

        postprocessor = self._get_structural_postprocessing()
        if postprocessor is None:
            return

        analysis_id = self.model.analysis_id
        phase = self.plot_setup.phase if (phase is None) else phase
        displacement_data = postprocessor.compute_displacements_for_3d_plot(
            self.plot_setup.index,
            phase,
            self.plot_setup.plot_type,
            n_diff=self.plot_setup.n_diff,
            is_modal=analysis_id.is_modal(),
            stress_plot=True,
        )

        if displacement_data is None:
            return None

        displacements, max_disp = displacement_data

        if StressType(self.plot_setup.stress_type).is_normal_or_shear_stress():
            stress_data = postprocessor.compute_structural_stresses_for_3d_plot_frequency(
                self.plot_setup.index,
                phase,
                self.plot_setup.stress_type,
                self.plot_setup.plot_type,
                unit_factor=self.plot_setup.unit_factor,
            )
        else:
            stress_data = postprocessor.compute_advanced_structural_stresses_for_3d_plot_frequency(
                self.plot_setup.index,
                phase,
                self.plot_setup.stress_type,
                self.plot_setup.plot_type,
                unit_factor=self.plot_setup.unit_factor,
            )

        if stress_data is None:
            return None

        color_scalars, min_value, max_value, _ = stress_data
        structural_nodes = self.model.domains_processor.nodes_of_domain.get("structural")

        deformed_coords = self.model.mesh.nodal_coordinates[:, 1:].copy()
        max_disp = max_disp if max_disp != 0 else 1.0
        magnification_factor = self.plot_setup.magnification_factor
        mult_factor = 1.0 if magnification_factor is None else magnification_factor / (10 * max_disp)
        deformed_coords[structural_nodes, :] += mult_factor * displacements

        _color_scalars = np.zeros(len(self.model.mesh.nodal_coordinates), dtype=np.float32)
        _color_scalars[structural_nodes] = color_scalars

        return PostprocessedData(
            deformed_coordinates=deformed_coords.astype(np.float32),
            color_scalars=_color_scalars,
            domain_nodes=structural_nodes,
            mult_factor=mult_factor,
            min_color=min_value,
            max_color=max_value,
            symetric=False,
        )

    def _postprocess_stress_field_time_domain(self, time_index: int | None = None):
        assert isinstance(self.plot_setup, StressFieldPlotSetupTime)
        assert self.model is not None

        postprocessor = self._get_structural_postprocessing()
        if postprocessor is None:
            return

        time_index = self.plot_setup.time_index if (time_index is None) else time_index
        displacement_data = postprocessor.compute_displacements_for_3d_plot_time(
            time_index,
            self.plot_setup.plot_type,
            unit_factor=self.plot_setup.unit_factor,
            n_diff=self.plot_setup.n_diff,
            n_div=self.plot_setup.n_div,
            spectral_lines=self.plot_setup.spectral_lines,
            reduced_loop_time=self.plot_setup.reduced_loop_time,
            stress_plot=True,
        )

        if displacement_data is None:
            return None

        time_vector, displacements, max_disp = displacement_data

        if StressType(self.plot_setup.stress_type).is_normal_or_shear_stress():
            stress_data = postprocessor.compute_structural_stresses_for_3d_plot_time(
                time_index,
                time_vector,
                self.plot_setup.stress_type,
                self.plot_setup.plot_type,
                unit_factor=self.plot_setup.unit_factor,
                n_div=self.plot_setup.n_div,
                spectral_lines=self.plot_setup.spectral_lines,
            )
        else:
            stress_data = postprocessor.compute_advanced_structural_stresses_for_3d_plot_time(
                time_index,
                self.plot_setup.stress_type,
                self.plot_setup.plot_type,
                unit_factor=self.plot_setup.unit_factor,
                n_div=self.plot_setup.n_div,
                spectral_lines=self.plot_setup.spectral_lines,
            )

        if stress_data is None:
            return None

        color_scalars, min_value, max_value, _ = stress_data
        structural_nodes = self.model.domains_processor.nodes_of_domain.get("structural")

        deformed_coords = self.model.mesh.nodal_coordinates[:, 1:].copy()
        max_disp = max_disp if max_disp != 0 else 1.0
        magnification_factor = self.plot_setup.magnification_factor
        mult_factor = 1.0 if magnification_factor is None else magnification_factor / (10 * max_disp)
        deformed_coords[structural_nodes, :] += mult_factor * displacements

        _color_scalars = np.zeros(len(self.model.mesh.nodal_coordinates), dtype=np.float32)
        _color_scalars[structural_nodes] = color_scalars

        return PostprocessedData(
            deformed_coordinates=deformed_coords.astype(np.float32),
            color_scalars=_color_scalars,
            domain_nodes=structural_nodes,
            mult_factor=mult_factor,
            min_color=min_value,
            max_color=max_value,
            time_vector=time_vector,
        )

    def _postprocess_displacement_field_static_domain(self, phase: float | None = None):
        assert isinstance(self.plot_setup, DisplacementFieldPlotSetupStatic)
        assert self.model is not None

        postprocessor = self._get_structural_postprocessing()
        if postprocessor is None:
            return

        phase = self.plot_setup.phase if (phase is None) else phase
        data = postprocessor.compute_displacements_for_3d_plot(
            0,
            phase,
            self.plot_setup.plot_type,
            n_diff=self.plot_setup.n_diff,
            unit_factor=self.plot_setup.unit_factor,
            is_modal=False,
        )

        if data is None:
            return None

        displacements, color_scalars, min_value, max_value, is_complex = data
        structural_nodes = self.model.domains_processor.nodes_of_domain.get("structural")

        deformed_coords = self.model.mesh.nodal_coordinates[:, 1:].copy()
        max_value = max_value if max_value != 0 else 1.0
        magnification_factor = self.plot_setup.magnification_factor
        mult_factor = 1.0 if magnification_factor is None else magnification_factor / (10 * max_value)
        deformed_coords[structural_nodes, :] += mult_factor * displacements

        _color_scalars = np.zeros(len(self.model.mesh.nodal_coordinates), dtype=np.float32)
        _color_scalars[structural_nodes] = color_scalars

        return PostprocessedData(
            deformed_coordinates=deformed_coords.astype(np.float32),
            color_scalars=_color_scalars,
            domain_nodes=structural_nodes,
            mult_factor=mult_factor,
            min_color=min_value,
            max_color=max_value,
            symetric=not is_complex,
        )

    def _postprocess_stress_field_static_domain(self, phase: float | None = None):
        assert isinstance(self.plot_setup, StressFieldPlotSetupStatic)
        assert self.model is not None

        postprocessor = self._get_structural_postprocessing()
        if postprocessor is None:
            return

        phase = self.plot_setup.phase if (phase is None) else phase
        displacement_data = postprocessor.compute_displacements_for_3d_plot(
            0,
            phase,
            self.plot_setup.plot_type,
            n_diff=self.plot_setup.n_diff,
            is_modal=False,
            stress_plot=True,
        )

        if displacement_data is None:
            return None

        displacements, max_disp = displacement_data

        if StressType(self.plot_setup.stress_type).is_normal_or_shear_stress():
            stress_data = postprocessor.compute_structural_stresses_for_3d_plot_frequency(
                0,
                phase,
                self.plot_setup.stress_type,
                self.plot_setup.plot_type,
                unit_factor=self.plot_setup.unit_factor,
            )
        else:
            stress_data = postprocessor.compute_advanced_structural_stresses_for_3d_plot_frequency(
                0,
                phase,
                self.plot_setup.stress_type,
                self.plot_setup.plot_type,
                unit_factor=self.plot_setup.unit_factor,
            )

        if stress_data is None:
            return None

        color_scalars, min_value, max_value, _ = stress_data
        structural_nodes = self.model.domains_processor.nodes_of_domain.get("structural")

        deformed_coords = self.model.mesh.nodal_coordinates[:, 1:].copy()
        max_disp = max_disp if max_disp != 0 else 1.0
        magnification_factor = self.plot_setup.magnification_factor
        mult_factor = 1.0 if magnification_factor is None else magnification_factor / (10 * max_disp)
        deformed_coords[structural_nodes, :] += mult_factor * displacements

        _color_scalars = np.zeros(len(self.model.mesh.nodal_coordinates), dtype=np.float32)
        _color_scalars[structural_nodes] = color_scalars

        return PostprocessedData(
            deformed_coordinates=deformed_coords.astype(np.float32),
            color_scalars=_color_scalars,
            domain_nodes=structural_nodes,
            mult_factor=mult_factor,
            min_color=min_value,
            max_color=max_value,
            symetric=False,
        )

    def _get_acoustic_postprocessing(self) -> AcousticPostprocessing | None:
        if self.project is not None:
            return self.project.get_acoustic_postprocessing()

        if self.model is not None:
            return AcousticPostprocessing(self.model)

    def _get_structural_postprocessing(self) -> StructuralPostprocessing | None:
        if self.project is not None:
            return self.project.get_structural_postprocessing()

        if self.model is not None:
            return StructuralPostprocessing(self.model)

    def _update_info_text(self):
        if self.project is None:
            return

        if not self.project.is_there_a_valid_solution():
            return

        text = ""
        analysis_id = self.project.model.analysis_id

        if analysis_id == AnalysisID.NO_ANALYSIS:
            return

        if isinstance(self.plot_setup, FrequencyPlotSetups | StaticPlotSetups):
            text += analysis_info_text(self.plot_setup)

        elif isinstance(self.plot_setup, AllowablePulsationForScrewCompressorsPlotSetup):
            screw_compressor_allowable_pulsation_criterion = self.postprocessed_data.max_color
            text += allowable_pulsation_for_screw_compressor_info_text(
                screw_compressor_allowable_pulsation_criterion,
                self.plot_setup.penalization_factor,
            )

        self.set_info_text(text)

    def _update_colorbar_unit(self):
        if not hasattr(self, "colorbar_actor"):
            return
        self.colorbar_actor.SetTitle(f"Unit: [{self.plot_setup.unit}]")
