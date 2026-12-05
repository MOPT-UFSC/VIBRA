import logging
from collections.abc import Callable, Iterable
from copy import deepcopy
from enum import IntEnum
from numbers import Number
from pathlib import Path
from typing import Optional

import numpy as np
from PIL.Image import Image

from vibra import errors
from vibra.engine.analysis_info import (
    AnalysisID,
    AnalysisMethod,
    AnalysisSetup,
    FrequencySpacing,
    HarmonicAnalysisSetup,
    ModalAnalysisSetup,
    StaticAnalysisSetup,
)
from vibra.engine.dissipation_models.porous_materials_models import PorousMaterialModels
from vibra.engine.dissipation_models.viscous_thermal_loss_models import ViscousThermalLossModels

# 1d elements
from vibra.engine.elements.elements_1d import (
    AcousticLine2,
    AcousticLine3,
    StructuralLine2,
    StructuralLine3,
)

# 2d elements
from vibra.engine.elements.elements_2d import (
    AcousticQuadrangle4,
    AcousticQuadrangle8,
    AcousticTriangle3,
    AcousticTriangle6,
    StructuralQuadrangle4,
    StructuralQuadrangle8,
    StructuralTriangle3,
    StructuralTriangle6,
)

# 3d elements
from vibra.engine.elements.elements_3d import (
    AcousticHexahedron8,
    AcousticHexahedron20,
    AcousticTetrahedron4,
    AcousticTetrahedron10,
    StructuralHexahedron8,
    StructuralHexahedron20,
    StructuralTetrahedron4,
    StructuralTetrahedron10,
)
from vibra.engine.geometry.geometry import LengthUnits
from vibra.engine.mesher.degrees_of_freedom_decoupling_new import DegreesOfFreedomDecoupling
from vibra.engine.mesher.element_setup import GMSH_VISUAL_MESH
from vibra.engine.mesher.mesh import Mesh
from vibra.engine.mesher.mesh_setup import ElementTopology, Hexahedron8, Hexahedron20, MeshSetup, Tetrahedron4, Tetrahedron10
from vibra.engine.model_domains_processor import ModelDomainsProcessor
from vibra.engine.model_selection_tools import ModelSelectionTools
from vibra.engine.properties.fluid import Fluid
from vibra.engine.properties.material import Material
from vibra.engine.properties.model_properties import ModelProperties
from vibra.engine.solution import HarmonicSolution, Solution
from vibra.engine.transfer_impedances.perforated_plate_models import (
    PerforatedPlateModels,
)
from vibra.errors import IncompleteSetupError
from vibra.extensions import SUPPORTED_GEOMETRY_EXTENSIONS
from vibra.interface import error_title
from vibra.interface.general.print_message_input import PrintMessageInput


class CouplingType(IntEnum):
    DISABLED = 0
    WEAK = 1
    STRONG = 2


class Model:
    def __init__(self, disable_resume_callback: Optional[Callable] = None):

        self.disable_resume_callback = disable_resume_callback

        self.reset_variables()
        self.set_reduced_memory_mode_off()

        self.domains_processor = ModelDomainsProcessor(self)
        self.model_selection_tools = ModelSelectionTools(self)

    @property
    def volumes_of_domain(self):
        return self.domains_processor.volumes_of_domain

    @property
    def drop_domain(self):
        if self.coupling_type != CouplingType.STRONG:
            return len(self.volumes_of_domain) != 1

        return False

    @property
    def total_dofs(self):
        return self.domains_processor.total_dof

    @property
    def gm_shape(self):
        return (self.total_dofs, self.total_dofs)

    @property
    def element_topology(self) -> ElementTopology | None:
        if not isinstance(self.mesh, Mesh):
            return

        if self.mesh.element_topology is None:
            self.mesh.update_element_topology_based_on_connectivity()

        return self.mesh.element_topology

    @property
    def analysis_id(self) -> AnalysisID:
        if isinstance(self.analysis_setup, AnalysisSetup):
            return self.analysis_setup.analysis_id

        return AnalysisID.NO_ANALYSIS

    @property
    def frequencies(self) -> Optional[np.ndarray]:
        """
        This property was created for retro compatibility.
        """
        if isinstance(self.analysis_setup, HarmonicAnalysisSetup):
            return self.analysis_setup.get_frequencies()

        return None

    @property
    def number_solution_steps(self):
        frequencies = self.frequencies
        if isinstance(frequencies, np.ndarray):
            return frequencies.size

        if isinstance(self.analysis_setup, StaticAnalysisSetup):
            return 1


    @property
    def solution_steps_mask(self):
        if isinstance(self.analysis_setup, HarmonicAnalysisSetup):
            return self.analysis_setup.solution_steps_mask

        return []

    @property
    def global_damping(self) -> Optional[np.ndarray]:
        """
        This property was created for retro compatibility.
        """
        if isinstance(self.analysis_setup, HarmonicAnalysisSetup):
            return self.analysis_setup.global_damping

        return (0., 0., 0.)

    @property
    def outdated_solution(self):
        if isinstance(self.analysis_setup, ModalAnalysisSetup | HarmonicAnalysisSetup):
            return self.analysis_setup.outdated_solution

        return False

    @property
    def can_resume_solution(self) -> bool:
        if not isinstance(self.solution, HarmonicSolution):
            return False

        try:
            return not np.all(self.solution.status)
        except Exception:
            return False

    def reset_variables(self):
        self.name: str = "Model"
        self.thumbnail: Optional[Image] = None

        self.length_unit: LengthUnits = "millimeter"
        self.mesh_setup: Optional[MeshSetup] = None
        self.analysis_setup: Optional[AnalysisSetup] = None

        self.solution: Optional[Solution] = None

        # TODO: review these variables
        self.mesh: Optional[Mesh] = None
        self.stop_processing = False
        self.geometry_path: Optional[Path | str] = None
        self.initial_element_size = None
        self.geometry_qf = 1.0

        self.coupling_type = CouplingType.WEAK

        self.current_frequencies = []

        self.decouple_info = {}
        self.nodes_mapping = {}

        self.acoustic_element_1d = None
        self.acoustic_element_2d = None
        self.acoustic_element_3d = None

        self.structural_element_1d = None
        self.structural_element_2d = None
        self.structural_element_3d = None

        self.properties = ModelProperties(self.disable_resume_callback)

        self.reset_dissipation_model_properties()

    def set_reduced_memory_mode_off(self):
        self.array_reader: None
        self.array_writer: None
        self.reduced_memory_mode = False

    def get_mapped_nodes(self, node_ids: list[int] | np.ndarray, domain: str) -> np.ndarray:
        """
        This method returns the mapped nodes indices according to the domain.

        Parameters
        ----------
        nodes: list or np.ndarray
            A list or an array with the nodes be mapped.

        domain: str
            The domain label (acoustic or structural).

        Return
        ------
        mapped_nodes: np.ndarray
            An array with the mapped nodes indices.
        """

        # process the dofs of selected nodes
        if domain == "acoustic":
            mapped_nodes = self.domains_processor.acoustic_nodes_mapping[node_ids]
        else:
            mapped_nodes = self.domains_processor.structural_nodes_mapping[node_ids]

        return mapped_nodes

    def get_dof_indices_from_nodes(self, nodes: list[int] | np.ndarray, domain: str) -> np.ndarray:
        """
        This method returns the global DOFs indices associated with a set of nodes.

        Parameters
        ----------
        nodes: list or np.ndarray
            A list or an array with the nodes in which the global DOFs
            indices must be evaluated.

        domain: str
            The domain label (acoustic or structural).

        Return
        ------
        global_dof_indices: np.ndarray
            An array with the global DOFs indices.
        """

        # process the dofs of selected nodes
        if domain == "acoustic":
            dof_per_node = self.acoustic_element_3d.dof_per_node
        else:
            dof_per_node = self.structural_element_3d.dof_per_node

        _nodes = self.get_mapped_nodes(nodes, domain)
        global_dof_indices = dof_per_node * _nodes.reshape(-1, 1) + np.arange(dof_per_node, dtype=np.int32)

        return global_dof_indices

    def process_connectivities_at_fluid_structure_interfaces(self, plot_element_normals: bool = False):

        logging.info("Processing the fluid-structure interface connectivities... [1/3]")

        structural_domains = self.volumes_of_domain.get("structural", [])
        surface_ids = list(self.domains_processor.fluid_structure_interfaces.keys())

        mask = np.isin(self.mesh.faces_connectivity[:, 1], surface_ids)
        interface_connectivities = self.mesh.faces_connectivity[mask, :]

        # reorder the connectivities
        self.structural_element_2d.reorder_connect(interface_connectivities[:, 4:].copy())

        # clears the element normals data attribute
        self.mesh.element_normals_data.clear()

        logging.info("Processing the fluid-structure interface connectivities... [2/3]")

        # initialize logging variables
        last_progress = 0
        n_el = len(self.structural_element_2d.connectivities)

        # process face-to-solid elements mapping
        if not self.mesh.face_to_solid_element:
            self.mesh.map_face_elements_to_solid_elements(fsi_surfaces=surface_ids)

        # correct the connectivities order
        for i, elem2d_id in enumerate(interface_connectivities[:, 0]):

            progress = int((100 * (i / n_el) // 5) * 5)
            if progress != last_progress:
                logging.info(f"Processing the 2D elements connectivities... [{progress}/100]")

            elem3d_ids = self.mesh.face_to_solid_element.get(elem2d_id, [])

            if len(elem3d_ids) != 2:
                print(f"The element 2D {elem2d_id} touches the solid elements: {[int(elem_id) for elem_id in elem3d_ids]}")
                continue

            for elem3d_id in self.mesh.face_to_solid_element.get(elem2d_id, []):
                vol_id = self.mesh.solids_connectivity[elem3d_id, 1]
                face_coords = self.mesh.nodal_coordinates[self.structural_element_2d.connectivities[i, :], 1:]
                solid_coords = self.mesh.nodal_coordinates[self.mesh.solids_connectivity[elem3d_id, 4:], 1:]
                
                if vol_id in structural_domains:
                    is_inverted = self.mesh.is_element_normal_vector_inverted(elem2d_id, face_coords, solid_coords, plot_element_normals=plot_element_normals)
                    if not is_inverted:
                        continue

                    self.structural_element_2d.invert_element_connectivity(i)
                    break

    def get_solid_elements_from_nodes(self, node_ids: list[int] | np.ndarray, domain: str):
        """
        This method processes the solid elements whose connectivities contain at least one
        element of the "node_ids" list or array.

        Parameters
        ----------
        node_ids: list or np.ndarray
            A list or an array of the node indices.

        domain: str
            The domain label (acoustic or structural)

        Return
        ------
        valid_element_ids: np.ndarray
            An array with the valid element IDs according to the selected domain.

        """

        mask = np.sum(np.isin(self.mesh.solids_connectivity[:, 4:], node_ids), axis=1) >= 1
        element_ids = self.mesh.solids_connectivity[mask, 0]

        element_ids_domain = self.domains_processor.elements_of_domain.get(domain, [])
        valid_element_ids = np.intersect1d(element_ids, element_ids_domain)

        return valid_element_ids

    def check_selected_ids(self, input_ids: str | int | Iterable, selection_label: str, domain: str = "both", single_id: bool = False):
        return self.model_selection_tools.check_selected_ids(input_ids, selection_label, domain=domain, single_id=single_id)

    def reset_current_solution(self):
        self.solution = None

    def get_harmonic_analysis_setup(self, **kwargs) -> HarmonicAnalysisSetup:
        analysis_setup = HarmonicAnalysisSetup(**kwargs)
        if isinstance(self.analysis_setup, ModalAnalysisSetup | HarmonicAnalysisSetup):
            analysis_setup.sigma_factor = self.analysis_setup.sigma_factor
            analysis_setup.modes_number = self.analysis_setup.modes_number
            if isinstance(self.analysis_setup, HarmonicAnalysisSetup) and not any(analysis_setup.global_damping):
                analysis_setup.global_damping = self.analysis_setup.global_damping

        analysis_setup.solution_steps_mask = self.get_solution_steps_mask(frequencies=analysis_setup.get_frequencies())

        return analysis_setup

    def reset_dissipation_model_properties(self):
        self.perforated_plate_impedance_data = {}
        self.porous_material_properties = {}
        self.viscous_thermal_model_properties = {}

    def set_length_unit(self, length_unit: str = "millimeter"):
        self.length_unit = length_unit

    def set_geometry_quality_factor(self, geometry_qf: float = 1.0):
        self.geometry_qf = geometry_qf

    def set_geometry_path(self, path: Path | str):
        self.geometry_path = path

    def check_path_for_geometry_file(self, path: Path | str):
        """
        This method returns True if a CAD extension file is detected
        in the input path, otherwise, it returns False.
        """

        if isinstance(path, Path):
            path = str(path)

        ext = path.split(".")[-1].lower()
        return ext in SUPPORTED_GEOMETRY_EXTENSIONS

    def set_properties(self, properties):
        self.properties = properties

    def set_mesh_setup(self, mesh_setup: MeshSetup | None):
        self.mesh_setup = mesh_setup

    def initialize_mesh(self):
        self.mesh = Mesh(length_unit=self.length_unit, geometry_qf=self.geometry_qf)

    def process_visual_geometry_mesh(self, path: str):
        self.mesh = Mesh(length_unit=self.length_unit, geometry_qf=self.geometry_qf)

        try:
            try:
                element_size = self.mesh.compute_initial_mesh_size(path)
                mesh_setup = MeshSetup(
                    minimum_element_size=element_size * 0.4,
                    maximum_element_size=element_size,
                    custom_element_setup=GMSH_VISUAL_MESH,
                )
                self.mesh.load_cad(path, mesh_setup)

            except Exception:
                element_size = 10
                mesh_setup = MeshSetup(
                    minimum_element_size=element_size * 0.5,
                    maximum_element_size=element_size,
                    custom_element_setup=GMSH_VISUAL_MESH,
                )

            self.initial_element_size = element_size

        except Exception as error_log:
            from traceback import print_exception

            print_exception(error_log)
            title = "Error while processing geometry"
            message = str(error_log)
            PrintMessageInput([error_title, title, message])
            return -1

    def process_mesh_data(self, path: str):
        self.initialize_mesh()

        try:
            logging.info("Processing mesh... [15/100]")

            self.mesh.geometry_imported = False
            self.mesh.load_mesh(path)

        except Exception as error_log:
            from traceback import print_exception

            print_exception(error_log)
            title = "Error while processing geometry"
            message = str(error_log)
            PrintMessageInput([error_title, title, message])
            return -1

    def process_mesh(self):
        if self.geometry_path is None:
            message = "Geometry not defined"
            context = (
                "The geometry file has not been defined yet."
                "You should to import a supported CAD file format to proceed."
                "\n\n"
                "Suported file formats: *.iges and *.step"
            )
            raise IncompleteSetupError(message, context=context)

        if self.mesh_setup is None:
            message = "Mesh setup not defined"
            context = "The mesh setup has not been defined yet.You should to configure the mesher to proceed."
            raise IncompleteSetupError(message, context=context)

        logging.info("Processing mesh [80/100]")
        self.mesh = Mesh(length_unit=self.length_unit, geometry_qf=self.geometry_qf)
        self.mesh.load_cad(self.geometry_path, self.mesh_setup)

        if self.disable_resume_callback is not None:
            self.disable_resume_callback()

    def set_analysis_setup(self, analysis_setup: Optional[AnalysisSetup]):
        if not isinstance(analysis_setup, AnalysisSetup | None):
            raise ValueError("Invalid analysis setup")

        self.analysis_setup = analysis_setup

    def get_solution_steps_mask(self, frequencies: np.ndarray | list | None = None, tol: float = 1e-10):

        if frequencies is None:
            frequencies = deepcopy(self.frequencies)

        if frequencies is None:
            return []

        all_true = [True for _ in range(len(frequencies))]
        table_frequencies = self.properties.process_all_tables_frequencies_vectors()

        if not table_frequencies:
            return all_true

        if len(table_frequencies) != 1:
            return all_true

        solution_steps_mask = []
        _table_frequencies = np.array(table_frequencies[0], dtype=float)

        for freq in _table_frequencies:
            diff_abs = np.min(np.abs(frequencies - freq)) < tol
            solution_steps_mask.append(bool(diff_abs))

        return solution_steps_mask

    def has_spectral_content_been_modified(self):

        if isinstance(self.analysis_setup, ModalAnalysisSetup | None):
            return False

        cond_A = self.analysis_setup.frequency_spacing == FrequencySpacing.USER_DEFINED
        cond_B = len(self.solution_steps_mask) != int(sum(self.solution_steps_mask))

        return cond_A or cond_B

    def modify_analysis_setup_to_filter_zero_frequency(self, analysis_setup: AnalysisSetup) -> AnalysisSetup:

        if not isinstance(analysis_setup, HarmonicAnalysisSetup):
            return analysis_setup

        if not AnalysisID.is_harmonic(analysis_setup.analysis_id):
            return analysis_setup

        table_exists = self.properties.check_if_there_are_tables_at_the_model()

        if table_exists:
            tabular_frequency_data = self.get_tabular_frequency_setup()
            if tabular_frequency_data is None:
                return analysis_setup

            _frequencies = np.array(tabular_frequency_data[-1], dtype=float)

        else:
            _frequencies = analysis_setup.get_frequencies()

        if not isinstance(_frequencies, np.ndarray):
            return analysis_setup

        if not any(_frequencies == 0):
            return analysis_setup

        current_mask = analysis_setup.solution_steps_mask
        equally_spaced = analysis_setup.frequency_spacing == FrequencySpacing.EQUALLY_DISTRIBUTED

        if analysis_setup.f_min == 0 and equally_spaced:
            analysis_setup.f_min = analysis_setup.f_step
            analysis_setup.frequencies = analysis_setup.get_frequencies()
        else:
            analysis_setup.frequencies = _frequencies[_frequencies != 0]

        new_mask = []
        for j, freq in enumerate(_frequencies):
            if freq == 0:
                if table_exists:
                    new_mask.append(False)
            else:
                new_mask.append(current_mask[j])

        analysis_setup.solution_steps_mask = new_mask

        return analysis_setup

    def is_the_mesh_setup_defined(self):
        if isinstance(self.geometry_path, str | Path):
            if self.is_there_a_geometry_imported():
                if not isinstance(self.mesh_setup, MeshSetup):
                    return True

        return False

    def is_there_a_valid_mesh(self):
        if isinstance(self.geometry_path, str | Path):
            if self.is_there_a_geometry_imported():
                if not isinstance(self.mesh_setup, MeshSetup):
                    return False

        assert self.mesh is not None

        disconnected_nodes = bool(self.mesh.disconnected_nodes)
        collapsed_elements = bool(self.mesh.collapsed_elements_data)

        if disconnected_nodes or collapsed_elements:
            return False

        if self.mesh.surfaces_from_volume:
            return self.mesh.solids_connectivity.any()

        if self.mesh.lines_from_surface:
            return self.mesh.faces_connectivity.any()

        return False

    def is_there_a_geometry_imported(self):
        suffix = Path(self.geometry_path).suffix.strip(".").lower()
        return suffix in SUPPORTED_GEOMETRY_EXTENSIONS

    def is_there_a_compressor_excitation_in_model(self):
        compressor_properties = [
            "compressor_excitation_spectrum",
            "compressor_excitation_waveform",
            "reciprocating_compressor_excitation",
        ]

        for prop_label in compressor_properties:
            if self.properties.is_the_surface_property_present_in_the_model(prop_label):
                return True

        return False

    def is_there_a_valid_analysis_setup(self, current_analysis_id: int | None = None):

        if not isinstance(self.analysis_setup, HarmonicAnalysisSetup | ModalAnalysisSetup | StaticAnalysisSetup):
            return False

        if self.analysis_id == AnalysisID.NO_ANALYSIS:
            return False

        if isinstance(current_analysis_id, int):
            if self.analysis_id != current_analysis_id:
                return False

        def check_modal_setup():
            for key in ["modes_number", "sigma_factor"]:
                f_data = getattr(self.analysis_setup, key)
                if not isinstance(f_data, Number):
                    return False
            return True

        if AnalysisID(self.analysis_id).is_harmonic():
            frequencies = self.analysis_setup.frequencies
            solution_steps_mask = self.analysis_setup.solution_steps_mask
            analysis_method = self.analysis_setup.analysis_method

            if isinstance(frequencies, np.ndarray | list):
                if isinstance(solution_steps_mask, np.ndarray | list):
                    return True

            for key in ["f_min", "f_max", "f_step"]:
                f_data = getattr(self.analysis_setup, key)
                if not isinstance(f_data, Number):
                    return False

            if analysis_method == AnalysisMethod.MODE_SUPERPOSITION:
                return check_modal_setup()

            return True

        elif AnalysisID(self.analysis_id).is_modal():
            return check_modal_setup()

        elif AnalysisID(self.analysis_id).is_static():
            external_loads = self.analysis_setup.external_loads
            self_weight_load = self.analysis_setup.self_weight_load
            gravity_vector = self.analysis_setup.gravity_vector
            return any([external_loads, self_weight_load and any(gravity_vector)])

    def change_analysis_frequency_setup(self, frequencies: list | np.ndarray | None):
        if frequencies is None:
            return False

        if isinstance(frequencies, np.ndarray):
            frequencies = list(frequencies)

        empty_list = self.current_frequencies == []
        table_exists = self.properties.check_if_there_are_tables_at_the_model()

        if empty_list or not table_exists:
            self.current_frequencies = frequencies
            return False

        return not np.allclose(self.current_frequencies, frequencies, atol=1e-12)

    def get_tabular_frequency_setup(self) -> None | tuple:
        """
        This method returns the frequency setup of the model's tabular data.
        """
        tables_frequencies = self.properties.process_all_tables_frequencies_vectors()
        if len(tables_frequencies) != 1:
            return None

        frequencies = tables_frequencies[0]
        f_min = frequencies[0]
        f_max = frequencies[-1]
        f_step = frequencies[1] - frequencies[0]

        return (f_min, f_max, f_step, frequencies)

    def get_structural_elements(self):
        element_type = self.element_topology

        if element_type == Tetrahedron4:
            return StructuralTetrahedron4(self), StructuralTriangle3(self), StructuralLine2(self)

        elif element_type == Tetrahedron10:
            return StructuralTetrahedron10(self), StructuralTriangle6(self), StructuralLine3(self)

        elif element_type == Hexahedron8:
            return StructuralHexahedron8(self), StructuralQuadrangle4(self), StructuralLine2(self)

        elif element_type == Hexahedron20:
            return StructuralHexahedron20(self), StructuralQuadrangle8(self), StructuralLine3(self)

        else:
            raise NotImplementedError(f'Element type "{element_type}" is not supported yet.')

    def get_acoustic_elements(self):
        element_type = self.element_topology

        if element_type == Tetrahedron4:
            return AcousticTetrahedron4(self), AcousticTriangle3(self), AcousticLine2(self)

        elif element_type == Tetrahedron10:
            return AcousticTetrahedron10(self), AcousticTriangle6(self), AcousticLine3(self)

        elif element_type == Hexahedron8:
            return AcousticHexahedron8(self), AcousticQuadrangle4(self), AcousticLine2(self)

        elif element_type == Hexahedron20:
            return AcousticHexahedron20(self), AcousticQuadrangle8(self), AcousticLine3(self)

        else:
            raise NotImplementedError(f'Element type "{element_type}" is not supported yet.')

    def set_structural_elements(self):
        element_3d, element_2d, element_1d = self.get_structural_elements()
        self.structural_element_1d = element_1d
        self.structural_element_2d = element_2d
        self.structural_element_3d = element_3d

    def set_acoustic_elements(self):
        element_3d, element_2d, element_1d = self.get_acoustic_elements()
        self.acoustic_element_1d = element_1d
        self.acoustic_element_2d = element_2d
        self.acoustic_element_3d = element_3d

    def get_acoustic_global_dof_from_nodes(self, node_ids: np.ndarray):
        """
        This method returns the global dof for the entered nodes.

        Parameter
        ---------
        node_ids: np.ndarray
            The vector with the node indices.

        Return
        ------
        global_dof: np.array
            An array containing the global dof from input nodes.
        """
        _nodes = node_ids.reshape(-1, 1)
        _dof_per_node = self.acoustic_element_3d.dof_per_node

        global_dofs = _dof_per_node * _nodes + np.arange(_dof_per_node)
        global_dofs = np.array(global_dofs.flatten(), dtype=np.int32)

        return [int(g_dof) for g_dof in global_dofs]

    def get_structural_property_data_from_nodes(self, nodes: np.ndarray, data: dict, selection: str):
        if data["element_type"] == "2d_element":
            element_2d = self.structural_element_2d
            if element_2d is None:
                return {}

            dof_per_node = element_2d.dof_per_node

        else:
            element_3d = self.structural_element_3d
            if element_3d is None:
                return {}

            dof_per_node = element_3d.dof_per_node

        local_dof = np.arange(dof_per_node, dtype=np.int32)
        global_dof = dof_per_node * nodes.reshape(-1, 1) + local_dof

        n_int = 0
        if "integrate" in data:
            n_int = data.get("integrate", 0)

        output_data = {}

        for node_gdof in global_dof:
            for j, gdof in enumerate(node_gdof):
                values = data["values"][j]
                if values is None:
                    continue

                if isinstance(values, np.ndarray):
                    avg_value = values[self.solution_steps_mask]
                else:
                    avg_value = values

                if n_int and isinstance(self.frequencies, np.ndarray):
                    output_data[gdof] = avg_value / ((1j * 2 * np.pi * self.frequencies)**n_int)
                else:
                    output_data[gdof] = avg_value

        return output_data

    def map_fluid_properties_to_volumes(self):
        """
        This method maps the fluid properties against each volume
        to calculate the global matrices factors.
        """

        if self.frequencies is None:
            number_frequencies = 1
        elif isinstance(self.frequencies, np.ndarray):
            number_frequencies = self.frequencies.size
        else:
            return {}, False

        if self.analysis_id == AnalysisID.NO_ANALYSIS:
            raise errors.InvalidModelSetupError("An AnalysisID should be provided.")

        # auxiliar vector of ones
        aux_ones = np.ones(number_frequencies, dtype=float)

        # prevent frequency-varying fluid properties while solving acoustic modal analysis
        is_harmonic = AnalysisID(self.analysis_id).is_harmonic_acoustic_or_coupled()

        frequency_dependent = False
        fluid_properties_from_volume = {}

        for vol_id in self.mesh.elements_from_volume:
            pm_data = self.porous_material_properties.get(vol_id)
            vt_data = self.viscous_thermal_model_properties.get(vol_id)
            # pm_data = self.properties._get_property("porous_material_model", volume=vol_id)
            # vt_data = self.properties._get_property("viscous_thermal_model", volume=vol_id)
            fluid = self.properties._get_property("fluid", volume=vol_id)

            if isinstance(pm_data, dict) and is_harmonic:
                rho_f = pm_data.get("rho_eff")
                C_f = pm_data.get("C_eff")
                frequency_dependent = True

            elif isinstance(vt_data, dict) and is_harmonic:
                rho_f = vt_data.get("rho_eff")
                C_f = vt_data.get("C_eff")
                frequency_dependent = True

            elif isinstance(fluid, Fluid):
                proportional_damping = self.properties._get_property("proportional_damping", volume=vol_id)
                rho = self.properties.get_fluid_density(fluid, proportional_damping)
                C = self.properties.get_speed_of_sound(fluid, proportional_damping)
                rho_f = rho * aux_ones
                C_f = C * aux_ones

            else:
                continue

            fluid_properties_from_volume[vol_id] = {
                "rho_f": rho_f,
                "C_f": C_f,
                "rho_0": fluid.fluid_density,
                "C_0": fluid.speed_of_sound,
                "mu_0": fluid.dynamic_viscosity,
            }

        return fluid_properties_from_volume, frequency_dependent

    def get_fluid_properties_from_surface(self, surface_id: int):
        """
        This method returns the fluid density and speed of sound properties
        from selected surface. If an internal surface is selected, neighboring
        volumes will be compared and valid properties will be returned if a single
        fluid was detected. The output data is in complex array form.

        Parameters
        ----------
        surface_id: int
            The selected surface id.

        Returns
        -------
        density: np.ndarray
            The fluid density array of complex values.

        speed_of_sound: np.ndarray
            The fluid speed of sound array of complex values.

        """
        fluid = None
        volumes_from_surface = self.mesh.volumes_from_surface[surface_id]

        if len(volumes_from_surface) == 1:
            for key in self.properties.volume_properties:
                property, volume_id = key
                if volume_id != volumes_from_surface[0]:
                    continue

                if property == "viscous_thermal_model":
                    vt_model = ViscousThermalLossModels(self)
                    vt_model.process_effective_properties()

                    vt_properties: dict = vt_model.effective_properties.get(volume_id)
                    density = vt_properties.get("rho_eff")
                    speed_of_sound = vt_properties.get("C_eff")

                    return density, speed_of_sound

                elif property == "porous_material_model":
                    pm_model = PorousMaterialModels(self)
                    pm_model.process_effective_properties()

                    pm_properties: dict = pm_model.effective_properties.get(volume_id)
                    density = pm_properties.get("rho_eff")
                    speed_of_sound = pm_properties.get("C_eff")

                    return density, speed_of_sound

            fluid = self.properties._get_property("fluid", surface=surface_id)

        elif len(volumes_from_surface) > 1:
            fluids = []
            for volume_id in volumes_from_surface:
                fluid = self.properties._get_property("fluid", volume=volume_id)
                if not isinstance(fluid, Fluid):
                    continue
                if fluid not in fluids:
                    fluids.append(fluid)

            if len(fluids) == 1:
                fluid = fluids[0]

        if isinstance(fluid, Fluid):
            proportional_damping = self.properties._get_property("proportional_damping", volume=volumes_from_surface[0])
            density = self.properties.get_fluid_density(fluid, proportional_damping)
            speed_of_sound = self.properties.get_speed_of_sound(fluid, proportional_damping)
            return density, speed_of_sound

        return None, None

    def get_fluid_properties_from_volume(self, volume_id: int):
        """
        This method returns the fluid density and speed of sound properties
        from selected volume. The output data is in complex array form.
        """
        for key in self.properties.volume_properties:
            property, vol_id = key
            if vol_id != volume_id:
                continue

            if property == "viscous_thermal_model":
                vt_model = ViscousThermalLossModels(self)
                vt_model.process_effective_properties()

                vt_properties: dict = vt_model.effective_properties.get(volume_id)
                density = vt_properties.get("rho_eff")
                speed_of_sound = vt_properties.get("C_eff")

                return density, speed_of_sound

            elif property == "porous_material_model":
                pm_model = PorousMaterialModels(self)
                pm_model.process_effective_properties()

                pm_properties: dict = pm_model.effective_properties.get(volume_id)
                density = pm_properties.get("rho_eff")
                speed_of_sound = pm_properties.get("C_eff")

                return density, speed_of_sound

        fluid = self.properties._get_property("fluid", volume=volume_id)
        proportional_damping = self.properties._get_property("proportional_damping", volume=vol_id)

        if isinstance(fluid, Fluid):
            density = self.properties.get_fluid_density(fluid, proportional_damping)
            speed_of_sound = self.properties.get_speed_of_sound(fluid, proportional_damping)
            return density, speed_of_sound

        return None, None

    def get_surface_density_and_speed_of_sound(self, surface_id: int) -> float | complex | np.ndarray:
        """
        It returs the density and speed of sound of selected surface.

        Parameter
        ---------
        surface_id: int
            The selected surface ID.

        Returns
        -------
        density: np.ndarray, float or None
            The density of selected surface.

        speed_of_sound: np.ndarray, float or None
            The speed of sound of selected surface.
        """

        density = None
        speed_of_sound = None

        rho_eff_pm, C_eff_pm = self.get_porous_material_model_effective_properties(surface_id)
        rho_eff_tv, C_eff_tv = self.get_viscous_thermal_model_effective_properties(surface_id)

        if isinstance(rho_eff_pm, np.ndarray):
            density = rho_eff_pm
            speed_of_sound = C_eff_pm

        elif isinstance(rho_eff_tv, np.ndarray):
            density = rho_eff_tv
            speed_of_sound = C_eff_tv

        else:
            fluid = self.properties._get_property("fluid", surface=surface_id)
            if not isinstance(fluid, Fluid):
                return None, None

            density = fluid.fluid_density
            speed_of_sound = fluid.speed_of_sound

        return (density, speed_of_sound)

    def get_surface_impedance(self, surface_id: int) -> float | complex | np.ndarray:
        """
        It returs the acoustic impedance of selected surface.

        Parameter
        ---------
        surface_id: int
            The selected surface ID.

        Returns
        -------
        impedance: np.ndarray, float or None
            The acoustic impedance of selected surface.
        """

        impedance = None

        at_data = self.properties._get_property("anechoic_termination", surface=surface_id)
        si_data = self.properties._get_property("specific_impedance", surface=surface_id)
        pw_data = self.properties._get_property("incident_plane_wave", surface=surface_id)

        if isinstance(at_data, dict) or isinstance(pw_data, dict):
            density, speed_of_sound = self.get_surface_density_and_speed_of_sound(surface_id)
            impedance = density * speed_of_sound

        elif isinstance(si_data, dict):
            if "real_values" in si_data:
                real_values = np.array(si_data["real_values"])
                imag_values = np.array(si_data["imag_values"])
                impedance = real_values + 1j * imag_values

            elif "anechoic_termination" in si_data:
                density, speed_of_sound = self.get_surface_density_and_speed_of_sound(surface_id)
                impedance = density * speed_of_sound

            elif "values" in si_data:
                impedance = si_data["values"][0]

        return impedance

    def is_surface_impedance_frequency_dependent(self, surface_id: int) -> bool:
        """
        This method verifies whether the acoustic impedance of the selected surface is
        frequency-dependent, returning True if positive and False otherwise.
        """
        properties = ["porous_material_model", "viscous_thermal_model", "proportional_damping"]
        for volume_id in self.mesh.volumes_from_surface.get(surface_id):
            for _property in properties:
                prop_data = self.properties._get_property(_property, volume=volume_id)
                if isinstance(prop_data, dict):
                    return True
        return False

    def is_element2d_triangular(self):
        _, acoustic_element_2d, _ = self.get_acoustic_elements()
        return isinstance(acoustic_element_2d, AcousticTriangle3 | AcousticTriangle6)

    def get_downstream_pressure_and_particle_velocity(self, surface_id: int):
        """
        This method computes the downstream pressure and particle velocity
        from the model acoustic excitation.

        Parameters
        ----------
        surface_id: int
            The input surface ID.

        Returns
        -------
        P_downstream: np.ndarray
            The downstream pressure vector or matrix.

        V_downstream: np.ndarray
            The downstream velocity vector or matrix.
        """

        frequencies = self.frequencies

        Zo_in = self.get_surface_impedance(surface_id)
        if Zo_in is None:
            return None, None

        pw_data = self.properties._get_property("incident_plane_wave", surface=surface_id)
        sv_data = self.properties._get_property("surface_velocity", surface=surface_id)

        if not (pw_data or sv_data):
            return None, None

        if isinstance(pw_data, dict):
            values = pw_data.get("values")[0]
            s_vector = np.array(pw_data.get("ipw_vector"), dtype=float)

            if isinstance(values, complex | float):
                P_inc = values * np.ones_like(frequencies, dtype=np.complex128)
            else:
                P_inc = values

            node_normals = self.mesh.get_stacked_normals_for_surface_elements(surface_id)
            avg_normal = np.average(node_normals, axis=0).flatten()

            P_downstream = P_inc * (avg_normal @ s_vector)
            V_downstream = -P_downstream / Zo_in

        if isinstance(sv_data, dict):
            if "real_values" in sv_data:
                real_values = np.array(sv_data["real_values"])
                imag_values = np.array(sv_data["imag_values"])
                V_in = real_values + 1j * imag_values

            elif "values" in sv_data:
                V_in = sv_data["values"][0]
                V_in = V_in[self.solution_steps_mask]

            P_downstream = V_in * Zo_in / 2
            V_downstream = P_downstream / Zo_in

        return P_downstream, V_downstream

    def process_porous_material_properties(self):
        """
        This method processes the porous material model effective properties.
        """
        pm_model = PorousMaterialModels(self)
        pm_model.process_effective_properties()
        self.porous_material_properties = deepcopy(pm_model.effective_properties)

    def get_porous_material_model_effective_properties(self, surface_id: int):
        """
        This method returns the porous material model-related
        effective properties of selected surface.

        Parameter
        ---------
        surface_id: int
            The surface tag.

        Returns
        -------
        rho_eff: np.ndarray or None
            The effective fluid density.

        C_eff: np.ndarray or None
            The effective speed of sound.
        """

        rho_eff = None
        C_eff = None

        for key in self.properties.volume_properties:
            prop, volume_id = key
            if prop != "porous_material_model":
                continue

            if volume_id not in self.mesh.surfaces_from_volume:
                continue

            if surface_id in self.mesh.surfaces_from_volume.get(volume_id):
                if not self.porous_material_properties:
                    self.process_porous_material_properties()

                pm_properties = self.porous_material_properties.get(volume_id)
                if not isinstance(pm_properties, dict):
                    continue

                rho_eff = pm_properties.get("rho_eff")
                C_eff = pm_properties.get("C_eff")
                break

        return rho_eff, C_eff

    def process_viscous_thermal_model_properties(self):
        """
        This method processes the viscous thermal model effective properties.
        """
        vt_model = ViscousThermalLossModels(self)
        vt_model.process_effective_properties()
        self.viscous_thermal_model_properties = deepcopy(vt_model.effective_properties)

    def get_viscous_thermal_model_effective_properties(self, surface_id: int):
        """
        This method returns the viscous thermal model-related
        effective properties of selected surface.

        Parameter
        ---------
        surface_id: int
            The surface tag.

        Returns
        -------
        rho_eff: np.ndarray or None
            The effective fluid density.

        C_eff: np.ndarray or None
            The effective speed of sound.
        """

        rho_eff = None
        C_eff = None

        for key in self.properties.volume_properties:
            prop, volume_id = key
            if prop != "viscous_thermal_model":
                continue

            if volume_id not in self.mesh.surfaces_from_volume:
                continue

            if surface_id in self.mesh.surfaces_from_volume.get(volume_id):
                if not self.viscous_thermal_model_properties:
                    self.process_viscous_thermal_model_properties()

                vt_properties = self.viscous_thermal_model_properties.get(volume_id)
                if not isinstance(vt_properties, dict):
                    continue

                rho_eff = vt_properties.get("rho_eff")
                C_eff = vt_properties.get("C_eff")
                break

        return rho_eff, C_eff

    def process_perforated_plate_impedance(self, solution: np.ndarray | None = None):
        """
        This method processes the internal perforated plate acoustic impedance.

        Parameters
        ----------
        solution: np.ndarray, optional
            The nodal pressures solution matrix used to compute the non-linear
            perforated plate model.
        """
        pp_model = PerforatedPlateModels(self)
        pp_model.process_acoustic_transfer_impedances()

        self.perforated_plate_impedance_data.clear()
        self.perforated_plate_impedance_data = pp_model.perforated_plate_impedance_data

    def process_surface_thickness(self):
        for key, data in self.properties.surface_properties.items():
            property, surface_id = key
            if property == "surface_thickness":
                self.mesh.set_face_element_thickness(surface_id, data)

    def is_surface_thickness_properly_applied_in_model(self):
        volume_exists = self.mesh.are_there_volumes_in_geometry()
        if volume_exists:
            return None

        surface_ids = self.mesh.geometry_information.get("surfaces")
        _, surface_without_thickness = self.properties.get_entities_with_and_without_property("surface_thickness", surfaces=surface_ids)

        return surface_without_thickness

    def is_the_property_present_in_model(self, property_to_check: str, attribution_filter: str | None = None):
        """ """
        properties = {
            "volumes": self.properties.volume_properties,
            "surfaces": self.properties.surface_properties,
            "lines": self.properties.line_properties,
            "points": self.properties.point_properties,
            "nodes": self.properties.nodal_properties,
        }

        if attribution_filter is None:
            for _property in properties.values():
                for property_label, *args in _property:
                    if property_label == property_to_check:
                        return True

        _property = properties.get(attribution_filter, {})
        for property_label, *args in _property:
            if property_label == property_to_check:
                return True

        return False

    def process_degrees_of_freedom_decoupling(self):
        if not self.properties.is_the_surface_property_present_in_the_model("degrees_of_freedom_decoupling"):
            return

        self.mesh.cache_mesh_information()
        self.dof_decoupling = DegreesOfFreedomDecoupling(self)
        self.dof_decoupling.process_degrees_of_freedom_decoupling()

    def toggle_processing_callback(self):
        self.stop_processing = not self.stop_processing
