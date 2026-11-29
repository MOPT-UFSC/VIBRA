from functools import partial

from PySide6.QtWidgets import QFrame, QGridLayout, QWidget

from vibra import app
from vibra.interface.menus.results_viewer_items import ResultsViewerItems
from vibra.interface.plots.acoustic.acoustic_impedance_inputs import AcousticImpedanceInputs
from vibra.interface.plots.acoustic.acoustic_mode_shape_inputs import AcousticModeShapeInputs
from vibra.interface.plots.acoustic.acoustic_nodal_solution_2d_plot_frequency_inputs import AcousticNodalSolution2dPlotFrequencyInputs
from vibra.interface.plots.acoustic.acoustic_nodal_solution_2d_plot_time_inputs import AcousticNodalSolution2dPlotTimeInputs
from vibra.interface.plots.acoustic.acoustic_nodal_solution_3d_plot_frequency_inputs import AcousticNodalSolution3dPlotFrequencyInputs
from vibra.interface.plots.acoustic.acoustic_nodal_solution_3d_plot_time_inputs import AcousticNodalSolution3dPlotTimeInputs
from vibra.interface.plots.acoustic.acoustic_pressure_frf_inputs import AcousticPressureFRFInputs
from vibra.interface.plots.acoustic.acoustic_shaking_forces_inputs import AcousticShakingForcesInputs
from vibra.interface.plots.acoustic.acoustic_waves_decomposition_inputs import AcousticWavesDecompositionInputs
from vibra.interface.plots.acoustic.allowable_pulsation_3d_plot_for_screw_compressor_inputs import AllowablePulsations3DPlotForScrewCompressorInputs
from vibra.interface.plots.acoustic.allowable_pulsations_2d_plot_for_screw_compressor_inputs import AllowablePulsations2DPlotForScrewCompressorInputs
from vibra.interface.plots.acoustic.allowable_pulsations_for_reciprocating_compressor import AllowablePulsationsForReciprocatingCompressorInputs
from vibra.interface.plots.acoustic.particle_velocity_inputs import ParticleVelocityInputs
from vibra.interface.plots.acoustic.surface_absorption_coefficient_inputs import SurfaceAbsorptionCoefficientInputs
from vibra.interface.plots.acoustic.transmission_loss_inputs import TransmissionLossInputs
from vibra.interface.plots.general.animation_widget import AnimationWidget
from vibra.interface.plots.structural.structural_mode_shape_inputs import StructuralModeShapeInputs
from vibra.interface.plots.structural.structural_nodal_solution_2d_plot_frequency_inputs import StructuralNodalSolution2dPlotFrequencytInputs
from vibra.interface.plots.structural.structural_nodal_solution_2d_plot_static_inputs import StructuralNodalSolution2dPlotStatictInputs
from vibra.interface.plots.structural.structural_nodal_solution_2d_plot_time_inputs import StructuralNodalSolution2dPlotTimeInputs
from vibra.interface.plots.structural.structural_nodal_solution_3d_plot_frequency_inputs import StructuralNodalSolution3dPlotFrequencyInputs
from vibra.interface.plots.structural.structural_nodal_solution_3d_plot_static_inputs import StructuralNodalSolution3dPlotStaticInputs
from vibra.interface.plots.structural.structural_nodal_solution_3d_plot_time_inputs import StructuralNodalSolution3dPlotTimeInputs
from vibra.interface.plots.structural.structural_stress_2d_plot_frequency_inputs import StructuralStress2dPlotFrequencyInputs
from vibra.interface.plots.structural.structural_stress_2d_plot_static_inputs import StructuralStress2dPlotStaticInputs
from vibra.interface.plots.structural.structural_stress_2d_plot_time_inputs import StructuralStress2dPlotTimeInputs
from vibra.interface.plots.structural.structural_stress_3d_plot_frequency_inputs import StructuralStress3dPlotFrequencyInputs
from vibra.interface.plots.structural.structural_stress_3d_plot_static_inputs import StructuralStress3dPlotStaticInputs
from vibra.interface.plots.structural.structural_stress_3d_plot_time_inputs import StructuralStress3dPlotTimeInputs
from vibra.interface.ui_generated.menu.left_menu_widget_ui import LeftMenuWidget_UI


class ResultsViewerWidget(LeftMenuWidget_UI):
    def __init__(self):
        super().__init__()

        self.reset()
        self._define_qt_variables()
        self._create_connections()

    def reset(self):
        self.current_widget = None
        self.animation_widget: AnimationWidget | None = None

    def process_input(self, working_class, *args, **kwargs):
        app().main_window.close_dialogs()
        read = working_class(*args, **kwargs)
        return read

    def hide_bottom_widget(self):
        self.bottom_widget.hide()

    def current_widget_is_animatable(self) -> bool:
        return isinstance(self.current_widget, (
            StructuralModeShapeInputs,
            StructuralNodalSolution3dPlotFrequencyInputs,
            StructuralNodalSolution3dPlotStaticInputs,
            StructuralNodalSolution3dPlotTimeInputs,
            StructuralStress3dPlotFrequencyInputs,
            StructuralStress3dPlotStaticInputs,
            StructuralStress3dPlotTimeInputs,
            AcousticModeShapeInputs,
            AcousticNodalSolution3dPlotFrequencyInputs,
            AcousticNodalSolution3dPlotTimeInputs,
        ))

    def _define_qt_variables(self):
        self.main_frame = QFrame()
        self.results_viewer_items = ResultsViewerItems()

        self.grid_layout = QGridLayout()
        self.grid_layout.setContentsMargins(0, 0, 0, 0)
        self.top_widget.setLayout(self.grid_layout)

        self.grid_layout.addWidget(self.results_viewer_items)
        self.top_widget.adjustSize()

    def _create_connections(self):

        # Structural
        self.results_viewer_items.item_child_structural_mode_shapes.clicked.connect(partial(self.add_modal_widget, "structural"))
        self.results_viewer_items.item_child_structural_nodal_solution_3d_plot_frequency.clicked.connect(partial(self.add_structural_nodal_solution_3d_plot_widget, "frequency"))
        self.results_viewer_items.item_child_structural_nodal_solution_3d_plot_static.clicked.connect(partial(self.add_structural_nodal_solution_3d_plot_widget, "static"))
        self.results_viewer_items.item_child_structural_nodal_solution_3d_plot_time.clicked.connect(partial(self.add_structural_nodal_solution_3d_plot_widget, "time"))
        self.results_viewer_items.item_child_stresses_3d_plot_frequency.clicked.connect(partial(self.add_stresses_3d_plot_widget, "frequency"))
        self.results_viewer_items.item_child_stresses_3d_plot_static.clicked.connect(partial(self.add_stresses_3d_plot_widget, "static"))
        self.results_viewer_items.item_child_stresses_3d_plot_time.clicked.connect(partial(self.add_stresses_3d_plot_widget, "time"))
        self.results_viewer_items.item_child_structural_nodal_solution_2d_plot_frequency.clicked.connect(partial(self.add_structural_nodal_solution_2d_plot_widget, "frequency"))
        self.results_viewer_items.item_child_structural_nodal_solution_2d_plot_static.clicked.connect(partial(self.add_structural_nodal_solution_2d_plot_widget, "static"))
        self.results_viewer_items.item_child_structural_nodal_solution_2d_plot_time.clicked.connect(partial(self.add_structural_nodal_solution_2d_plot_widget, "time"))
        self.results_viewer_items.item_child_stresses_2d_plot_frequency.clicked.connect(partial(self.add_stresses_2d_plot_widget, "frequency"))
        self.results_viewer_items.item_child_stresses_2d_plot_static.clicked.connect(partial(self.add_stresses_2d_plot_widget, "static"))
        self.results_viewer_items.item_child_stresses_2d_plot_time.clicked.connect(partial(self.add_stresses_2d_plot_widget, "time"))

        # Acoustic
        self.results_viewer_items.item_child_acoustic_mode_shapes.clicked.connect(partial(self.add_modal_widget, "acoustic"))
        self.results_viewer_items.item_child_acoustic_nodal_solution_3d_plot_frequency.clicked.connect(partial(self.add_acoustic_nodal_solution_3d_plot_widget, "frequency"))
        self.results_viewer_items.item_child_acoustic_nodal_solution_3d_plot_time.clicked.connect(partial(self.add_acoustic_nodal_solution_3d_plot_widget, "time"))
        self.results_viewer_items.item_child_allowable_pulsations_screw_compressor_3d_plot.clicked.connect(partial(self.add_acoustic_nodal_solution_3d_plot_widget, "screw_compressor_criterion"))
        self.results_viewer_items.item_child_acoustic_nodal_solution_2d_plot_frequency.clicked.connect(partial(self.add_acoustic_nodal_solution_2d_plot_widget, "frequency"))
        self.results_viewer_items.item_child_acoustic_nodal_solution_2d_plot_time.clicked.connect(partial(self.add_acoustic_nodal_solution_2d_plot_widget, "time"))
        self.results_viewer_items.item_child_acoustic_nodal_solution_frf.clicked.connect(partial(self.add_acoustic_nodal_solution_2d_plot_widget, "FRF"))
        self.results_viewer_items.item_child_acoustic_shaking_forces.clicked.connect(partial(self.add_acoustic_nodal_solution_2d_plot_widget, "shaking_forces"))
        self.results_viewer_items.item_child_decompose_acoustic_waves.clicked.connect(partial(self.add_acoustic_nodal_solution_2d_plot_widget, "frequency"))
        self.results_viewer_items.item_child_allowable_pulsations_for_reciprocating_compressor.clicked.connect(partial(self.add_acoustic_nodal_solution_2d_plot_widget, "reciprocating_compressor_criterion"))
        self.results_viewer_items.item_child_allowable_pulsations_screw_compressor_2d_plot.clicked.connect(partial(self.add_acoustic_nodal_solution_2d_plot_widget, "screw_compressor_criterion"))
        self.results_viewer_items.item_child_TL_NR.clicked.connect(partial(self.add_acoustic_nodal_solution_2d_plot_widget, "transmission_loss"))
        self.results_viewer_items.item_child_particle_velocity.clicked.connect(partial(self.add_acoustic_nodal_solution_2d_plot_widget, "particle_velocity"))
        self.results_viewer_items.item_child_acoustic_impedance.clicked.connect(partial(self.add_acoustic_nodal_solution_2d_plot_widget, "acoustic_impedance"))
        self.results_viewer_items.item_child_absorption_coefficient.clicked.connect(partial(self.add_acoustic_nodal_solution_2d_plot_widget, "absorption_coefficient"))

    def get_item(self):
        return self.results_viewer_items

    def update_visibility_items(self):
        self.results_viewer_items.clear_last_item()
        self.results_viewer_items.update_items()
        self.results_viewer_items.update_tree_visibility_after_solution()

    def add_modal_widget(self, domain: str):
        app().main_window.results_widget.reset_plot_setup()

        match domain:
            case "structural":
                self.current_widget = self.process_input(StructuralModeShapeInputs)
            case "acoustic":
                self.current_widget = self.process_input(AcousticModeShapeInputs)
            case _:
                return

        if app().main_window.results_widget.playing_animation:
            app().main_window.results_widget.stop_animation()

        self.add_widget(self.current_widget)

    def add_structural_nodal_solution_3d_plot_widget(self, plot_type: str):
        app().main_window.results_widget.reset_plot_setup()

        match plot_type:
            case "frequency":
                self.current_widget = self.process_input(StructuralNodalSolution3dPlotFrequencyInputs)
            case "static":
                self.current_widget = self.process_input(StructuralNodalSolution3dPlotStaticInputs)
            case "time":
                self.current_widget = self.process_input(StructuralNodalSolution3dPlotTimeInputs)
            case _:
                return

        if app().main_window.results_widget.playing_animation:
            app().main_window.results_widget.stop_animation()

        self.add_widget(self.current_widget)

    def add_stresses_3d_plot_widget(self, plot_type: str):
        app().main_window.results_widget.reset_plot_setup()

        match plot_type:
            case "frequency":
                self.current_widget = self.process_input(StructuralStress3dPlotFrequencyInputs)
            case "static":
                self.current_widget = self.process_input(StructuralStress3dPlotStaticInputs)
            case "time":
                self.current_widget = self.process_input(StructuralStress3dPlotTimeInputs)
            case _:
                return

        if app().main_window.results_widget.playing_animation:
            app().main_window.results_widget.stop_animation()

        self.add_widget(self.current_widget)

    def add_structural_nodal_solution_2d_plot_widget(self, plot_type: str):

        match plot_type:
            case "frequency":
                self.current_widget = self.process_input(StructuralNodalSolution2dPlotFrequencytInputs)
            case "static":
                self.current_widget = self.process_input(StructuralNodalSolution2dPlotStatictInputs)
            case "time":
                self.current_widget = self.process_input(StructuralNodalSolution2dPlotTimeInputs)
            case _:
                return

        if app().main_window.results_widget.playing_animation:
            app().main_window.results_widget.stop_animation()

        self.add_widget(self.current_widget)

    def add_stresses_2d_plot_widget(self, plot_type: str):

        match plot_type:
            case "frequency":
                self.current_widget = self.process_input(StructuralStress2dPlotFrequencyInputs)
            case "static":
                self.current_widget = self.process_input(StructuralStress2dPlotStaticInputs)
            case "time":
                self.current_widget = self.process_input(StructuralStress2dPlotTimeInputs)
            case _:
                return

        if app().main_window.results_widget.playing_animation:
            app().main_window.results_widget.stop_animation()

        self.add_widget(self.current_widget)

    def add_acoustic_nodal_solution_3d_plot_widget(self, plot_type: str):
        app().main_window.results_widget.reset_plot_setup()

        match plot_type:
            case "frequency":
                self.current_widget = self.process_input(AcousticNodalSolution3dPlotFrequencyInputs)
            case "screw_compressor_criterion":
                self.current_widget = self.process_input(AllowablePulsations3DPlotForScrewCompressorInputs)
            case "time":
                self.current_widget = self.process_input(AcousticNodalSolution3dPlotTimeInputs)
            case _:
                return

        if app().main_window.results_widget.playing_animation:
            app().main_window.results_widget.stop_animation()

        self.add_widget(self.current_widget)

    def add_acoustic_nodal_solution_2d_plot_widget(self, plot_type: str):

        match plot_type:
            case "frequency":
                self.current_widget = self.process_input(AcousticNodalSolution2dPlotFrequencyInputs)
            case "time":
                self.current_widget = self.process_input(AcousticNodalSolution2dPlotTimeInputs)
            case "FRF":
                self.current_widget = self.process_input(AcousticPressureFRFInputs)
            case "shaking_forces":
                self.current_widget = self.process_input(AcousticShakingForcesInputs)
            case "reciprocating_compressor_criterion":
                self.current_widget = self.process_input(AllowablePulsationsForReciprocatingCompressorInputs)
            case "screw_compressor_criterion":
                self.current_widget = self.process_input(AllowablePulsations2DPlotForScrewCompressorInputs)
            case "transmission_loss":
                self.current_widget = self.process_input(TransmissionLossInputs)
            case "particle_velocity":
                self.current_widget = self.process_input(ParticleVelocityInputs)
            case "acoustic_impedance":
                self.current_widget = self.process_input(AcousticImpedanceInputs)
            case "absorption_coefficient":
                self.current_widget = self.process_input(SurfaceAbsorptionCoefficientInputs)
            case "decompose_waves":
                self.current_widget = self.process_input(AcousticWavesDecompositionInputs)
            case _:
                return

        if app().main_window.results_widget.playing_animation:
            app().main_window.results_widget.stop_animation()

        self.add_widget(self.current_widget)

    def add_widget(self, widget: QWidget):

        # update the animation widget attribute
        self.animation_widget = None
        if self.current_widget_is_animatable():
            self.animation_widget = self.current_widget.animation_widget

        if isinstance(self.bottom_widget, QWidget):
            self.bottom_widget.hide()

        results_widget = app().main_window.results_widget
        results_widget.user_min_value = None
        results_widget.user_max_value = None

        configure_results_display_widget = getattr(widget, "configure_results_display_widget", None)
        if configure_results_display_widget is not None:
            configure_results_display_widget()

        self.layout().replaceWidget(self.bottom_widget, widget)
        self.bottom_widget = widget

        self.adjustSize()
        widget.show()