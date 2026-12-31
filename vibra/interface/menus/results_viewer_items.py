from molde import Color
from PySide6.QtCore import Qt
from PySide6.QtGui import QPen

from vibra import app
from vibra.engine import AnalysisID
from vibra.interface.menus.common_menu_items import ChildTreeWidgetItem, CommonMenuItems


class ResultsViewerItems(CommonMenuItems):
    """Menu Items

    This class is responsible for creating, configuring and building the items
    in the items menu, located on the left side of the interface.

    """

    def __init__(self):
        super().__init__(selectable=True)  # prevents reselecting the same item

        self.project = app().project

        self.setObjectName("results_viewer_items")
        self._create_items()
        self._create_connections()

    @property
    def analysis_id(self):
        return app().project.model.analysis_id

    def _create_items(self):

        ## Acoustic results items - 3D plots
        self.item_top_results_viewer_acoustic = self.add_top_item("Acoustic Results Viewer")
        self.item_child_3d_plots_acoustic = self.add_item("3D Plots")
        self.item_child_acoustic_mode_shapes = self.add_sub_item("Acoustic Mode Shapes")
        self.item_child_acoustic_nodal_solution_3d_plot_frequency = self.add_sub_item("Acoustic Pressure Field (Frequency)")
        self.item_child_acoustic_nodal_solution_3d_plot_time = self.add_sub_item("Acoustic Pressure Field (Time)")
        self.item_child_allowable_pulsations_screw_compressor_3d_plot = self.add_sub_item("Allowable Pulsations (Screw Compressor)")

        ## Acoustic results items - 2D plots
        self.item_child_2d_plots_acoustic = self.add_item("2D Plots")
        self.item_child_acoustic_nodal_solution_2d_plot_frequency = self.add_sub_item("Acoustic Pressure (Frequency)")
        self.item_child_acoustic_nodal_solution_2d_plot_time = self.add_sub_item("Acoustic Pressure (Time)")
        self.item_child_acoustic_nodal_solution_frf = self.add_sub_item("Acoustic Presssure FRF")
        self.item_child_acoustic_shaking_forces = self.add_sub_item("Acoustic Shaking Forces")
        self.item_child_allowable_pulsations_screw_compressor_2d_plot = self.add_sub_item("Allowable Pulsations (Screw Compressor)")
        self.item_child_allowable_pulsations_for_reciprocating_compressor = self.add_sub_item("Allowable Pulsations (Recip. Compressor)")
        self.item_child_TL_NR = self.add_sub_item("Transmission Loss or Attenuation")
        self.item_child_particle_velocity = self.add_sub_item("Particle Velocity")
        self.item_child_acoustic_impedance = self.add_sub_item("Acoustic Impedance")
        self.item_child_absorption_coefficient = self.add_sub_item("Absorption Coefficient")
        self.item_child_decompose_acoustic_waves = self.add_sub_item("Decompose Acoustic Waves")

        ## Structural results items - 3D plots
        self.item_top_structural_results_viewer = self.add_top_item("Structural Results Viewer")
        self.item_child_3d_plots_structural = self.add_item("3D Plots")
        self.item_child_structural_mode_shapes = self.add_sub_item("Structural Mode Shapes")
        self.item_child_structural_nodal_solution_3d_plot_frequency = self.add_sub_item("Displacements Field (Frequency)")
        self.item_child_structural_nodal_solution_3d_plot_static = self.add_sub_item("Displacements Field (Static)")
        self.item_child_structural_nodal_solution_3d_plot_time = self.add_sub_item("Displacements Field (Time)")
        self.item_child_stresses_3d_plot_frequency = self.add_sub_item("Stresses Field (Frequency)")
        self.item_child_stresses_3d_plot_static = self.add_sub_item("Stresses Field (Static)")
        self.item_child_stresses_3d_plot_time = self.add_sub_item("Stresses Field (Time)")

        ## Structural results items - 2D plots
        self.item_child_2d_plots_structural = self.add_item("2D Plots")
        self.item_child_structural_nodal_solution_2d_plot_frequency = self.add_sub_item("Nodal Solution (Frequency)")
        self.item_child_structural_nodal_solution_2d_plot_static = self.add_sub_item("Nodal Solution (Static)")
        self.item_child_structural_nodal_solution_2d_plot_time = self.add_sub_item("Nodal Solution (Time)")
        self.item_child_stresses_2d_plot_frequency = self.add_sub_item("Stress (Frequency)")
        self.item_child_stresses_2d_plot_static = self.add_sub_item("Stress (Static)")
        self.item_child_stresses_2d_plot_time = self.add_sub_item("Stress (Time)")
        # self.item_child_reaction_frequency_response = self.add_sub_item("Plot Reactions (Frequency)")

        self.top_level_items = [
            self.item_top_results_viewer_acoustic,
            self.item_top_structural_results_viewer,
        ]

    def _create_connections(self):
        """
        This function iterates through all child items, connecting the items one by one
        into a function called child name + _callback, if the function exists
        """

        for top_level_items in self.top_level_items:
            for index in range(top_level_items.childCount()):
                item_child = top_level_items.child(index)
                item_child_name = self._find_qtree_widget_item_name(item_child)

                if item_child_name is None:
                    continue

                function_name = item_child_name + "_callback"
                function_exists = hasattr(self, function_name)

                if not function_exists:
                    continue

                function = getattr(self, function_name)
                if callable(function):
                    item_child.clicked.connect(function)

        app().main_window.theme_changed.connect(self.set_theme)

    def _find_qtree_widget_item_name(self, qtree_widet_item):
        for attr_name, attr_value in self.__dict__.items():
            if attr_value == qtree_widet_item:
                return attr_name

    def modify_advanced_results_items_accessibility(self):

        def hide_advanced_items(hide: bool):
            self.item_child_acoustic_nodal_solution_2d_plot_time.setHidden(hide)
            self.item_child_acoustic_nodal_solution_3d_plot_time.setHidden(hide)
            self.item_child_allowable_pulsations_screw_compressor_2d_plot.setHidden(hide)
            self.item_child_allowable_pulsations_screw_compressor_3d_plot.setHidden(hide)
            self.item_child_structural_nodal_solution_2d_plot_time.setHidden(hide)
            self.item_child_structural_nodal_solution_3d_plot_time.setHidden(hide)
            self.item_child_stresses_2d_plot_time.setHidden(hide)
            self.item_child_stresses_3d_plot_time.setHidden(hide)

        valid_analysis = self.analysis_id in [AnalysisID.ACOUSTIC_HARMONIC, AnalysisID.COUPLED_HARMONIC]
        if not valid_analysis:
            hide_advanced_items(True)
            return

        # only allow time domain plots for equally distributed solution steps
        # with a compressor as the main excitation source
        cond_A = self.project.model.has_spectral_content_been_modified()
        cond_B = not self.project.model.is_there_a_compressor_excitation_in_model()
        hide_advanced_items(cond_A or cond_B)

    def update_structural_analysis_visibility_items(self):
        self.item_top_structural_results_viewer.setHidden(False)
        self.item_top_results_viewer_acoustic.setHidden(True)

    def update_acoustic_analysis_visibility_items(self):
        self.item_top_results_viewer_acoustic.setHidden(False)
        self.item_top_structural_results_viewer.setHidden(True)

    def update_coupled_analysis_visibility_items(self):
        self.item_top_structural_results_viewer.setHidden(False)
        self.item_top_results_viewer_acoustic.setHidden(False)

    def hide_acoustic_harmonic_items(self, hide: bool):
        self.item_child_2d_plots_acoustic.setHidden(hide)
        self.item_child_acoustic_nodal_solution_3d_plot_frequency.setHidden(hide)

        if hide:
            self.item_child_3d_plots_acoustic.setExpanded(True)

        app().main_window.results_viewer_widget.results_viewer_items.setFixedHeight(120 if hide else 240)

    def hide_structural_harmonic_items(self, hide: bool):
        # self.item_child_2d_plots_structural.setHidden(hide)
        self.item_child_structural_nodal_solution_2d_plot_frequency.setHidden(hide)
        self.item_child_structural_nodal_solution_3d_plot_frequency.setHidden(hide)
        self.item_child_stresses_2d_plot_frequency.setHidden(hide)
        self.item_child_stresses_3d_plot_frequency.setHidden(hide)

        if hide:
            self.item_child_3d_plots_structural.setExpanded(True)

        app().main_window.results_viewer_widget.results_viewer_items.setFixedHeight(120 if hide else 240)

    def hide_structural_static_items(self, hide: bool):
        self.item_child_structural_nodal_solution_2d_plot_static.setHidden(hide)
        self.item_child_structural_nodal_solution_3d_plot_static.setHidden(hide)
        self.item_child_stresses_2d_plot_static.setHidden(hide)
        self.item_child_stresses_3d_plot_static.setHidden(hide)
        self.item_child_3d_plots_structural.setExpanded(True)

        # if hide:
        #     self.item_child_3d_plots_structural.setExpanded(True)

        app().main_window.results_viewer_widget.results_viewer_items.setFixedHeight(120 if hide else 240)

    def update_items(self):
        """
        Enables and disables the Child Items on the menu after the solution is done.
        """

        analysis_id = self.analysis_id
        if analysis_id == AnalysisID.NO_ANALYSIS:
            return

        if analysis_id.is_structural():
            self.update_structural_analysis_visibility_items()

        elif analysis_id.is_acoustic():
            self.update_acoustic_analysis_visibility_items()

        elif analysis_id.is_harmonic_coupled():
            self.update_coupled_analysis_visibility_items()

        self.modify_advanced_results_items_accessibility()

        if analysis_id in [AnalysisID.STRUCTURAL_HARMONIC, AnalysisID.COUPLED_HARMONIC]:
            self.item_child_structural_mode_shapes.setHidden(True)
            self.hide_structural_harmonic_items(False)
            self.hide_structural_static_items(True)

        if analysis_id == AnalysisID.STRUCTURAL_STATIC:
            self.item_child_structural_mode_shapes.setHidden(True)
            self.hide_structural_harmonic_items(True)
            self.hide_structural_static_items(False)

        if analysis_id == AnalysisID.STRUCTURAL_MODAL:
            self.item_child_structural_mode_shapes.setHidden(False)
            self.hide_structural_harmonic_items(True)
            self.hide_structural_static_items(True)

        if analysis_id == AnalysisID.ACOUSTIC_MODAL:
            self.item_child_acoustic_mode_shapes.setHidden(False)
            self.hide_acoustic_harmonic_items(True)

        if analysis_id in [AnalysisID.ACOUSTIC_HARMONIC, AnalysisID.COUPLED_HARMONIC]:
            self.item_child_acoustic_mode_shapes.setHidden(True)
            self.hide_acoustic_harmonic_items(False)

        self.update_allowable_pulsation_criteria_visibility_for_reciprocating_compressor(analysis_id)
        self.update_allowable_pulsation_criteria_visibility_screw_compressor(analysis_id)
        self.update_tree_visibility_after_solution()
        self.update_results_items_warnings()

    def update_allowable_pulsation_criteria_visibility_for_reciprocating_compressor(self, analysis_id: int):
        compressor_exists = False
        if analysis_id in [AnalysisID.ACOUSTIC_HARMONIC, AnalysisID.COUPLED_HARMONIC]:
            compressor_exists = app().project.model.is_the_property_present_in_model("reciprocating_compressor_excitation", "surfaces")

        self.item_child_allowable_pulsations_for_reciprocating_compressor.setHidden(not compressor_exists)

    def update_allowable_pulsation_criteria_visibility_screw_compressor(self, analysis_id: int):
        compressor_exists = False
        if analysis_id in [AnalysisID.ACOUSTIC_HARMONIC, AnalysisID.COUPLED_HARMONIC]:
            for (prop_label, *args), prop_data in app().project.model.properties.surface_properties.items():
                if prop_label in ["compressor_excitation_spectrum", "compressor_excitation_waveform"]:
                    compressor_type = prop_data.get("compressor_type")
                    if compressor_type == "screw":
                        compressor_exists = True
                        break

        self.item_child_allowable_pulsations_screw_compressor_2d_plot.setHidden(not compressor_exists)
        self.item_child_allowable_pulsations_screw_compressor_3d_plot.setHidden(not compressor_exists)

    def update_tree_visibility_after_solution(self):
        """Expands and collapses the Top Level Items on
        the menu after the solution is done.
        """

        self.collapseAll()
        analysis_id = self.analysis_id

        if analysis_id.is_structural():
            self.expandItem(self.item_top_structural_results_viewer)

        elif analysis_id.is_acoustic():
            self.expandItem(self.item_top_results_viewer_acoustic)

        elif analysis_id in [AnalysisID.COUPLED_HARMONIC]:
            self.expandItem(self.item_top_structural_results_viewer)
            self.expandItem(self.item_top_results_viewer_acoustic)

    def set_theme(self, theme: str):

        if theme == "dark":
            self.line_color = Color(26, 115, 232, 150).to_qt()
            self.background_color = Color(60, 60, 70).to_qt()
        else:
            self.line_color = Color(26, 115, 232, 150).to_qt()
            self.background_color = Color(225, 230, 230).to_qt()

        border_role = Qt.UserRole + 1
        border_pen = QPen(self.line_color)
        border_pen.setWidth(1)

        for item in self.top_level_items:
            item.setBackground(0, self.background_color)
            item.setData(0, border_role, border_pen)

    def update_results_items_warnings(self):

        # check if the current solution is outdated
        warning = app().project.model.outdated_solution

        for top_level_item in self.top_level_items:
            top_level_item.set_warning(warning)
            for index in range(top_level_item.childCount()):
                item_child: ChildTreeWidgetItem = top_level_item.child(index)
                if item_child.isDisabled():
                    item_child.setToolTip(0, "")
                    item_child.set_warning(False)
                    continue

                tool_tip = ""
                if warning:
                    tool_tip = "<b style='color:red'>The solution is outdated because the model configuration does not match that of the current solution.</b>"

                item_child.set_warning(warning, update_item_color=False)
                item_child.setToolTip(0, tool_tip)
