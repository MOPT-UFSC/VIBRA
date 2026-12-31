import gc
import logging
import sys
from collections import defaultdict
from dataclasses import dataclass
from time import perf_counter

import numpy as np
from scipy.sparse import coo_matrix, csr_matrix
from tqdm import tqdm

from vibra.engine.analysis_info import HarmonicAnalysisSetup, StaticAnalysisSetup
from vibra.engine.assemblers.structural.structural_excitations_assembler import StructuralExcitationsAssembler
from vibra.engine.elements.elements_1d.structural.structural_1d_element import Structural1DElement
from vibra.engine.elements.elements_2d.structural.structural_2d_element import Structural2DElement
from vibra.engine.model import Model
from vibra.engine.properties.material import Material
from vibra.errors import InvalidAnalysisSetupError

@dataclass
class DistributedPropertyData:
    element_ids: np.ndarray
    connectivities: np.ndarray
    pdata_values: list[complex | np.ndarray]
    is_normal: np.ndarray


@dataclass
class SparseMatrixData:
    data: np.ndarray
    rows: np.ndarray
    cols: np.ndarray


class StructuralAssembler:
    def __init__(self, model: Model):

        self.model = model
        self.properties = model.properties

        self.reset()

        self.excitations_assembler = StructuralExcitationsAssembler(self)

        self.is_model_large = len(self.model.domains_processor.structural_dofs_indices) >= 5e5


    def reset(self):

        self.frequency_dependent = False
        self.frequencies = None

        self.prescribed_dof_values = {}
        self.prescribed_values = np.array([])

        self.displacement_dof = np.array([])
        self.prescribed_dof_indices = None
        self.unprescribed_dof_indices = None

        self.material_map = {}
        self.material_dampings_map = {}
        self.surface_data_for_shell_elements = {}
        self.material_dampings = None
        self.f_eq = 0.

        # global matrices and excitation vector
        self.reset_global_matrices_attributes()

        self.sparse_matrix_data: dict[str, SparseMatrixData] = {}


    def reset_global_matrices_attributes(self):
        self.data_K = None
        self.data_M = None
        self.cols = None
        self.rows = None


    @property
    def number_3d_elements(self):
        return self.model.domains_processor.number_3d_structural_elements


    @property
    def structural_dofs_indices(self):
        return self.model.domains_processor.structural_dofs_indices


    def define_structural_elements(self):
        self.model.set_structural_elements()
        self.element_1d = self.model.structural_element_1d
        self.element_2d = self.model.structural_element_2d
        self.element_3d = self.model.structural_element_3d


    def update_number_of_frequencies(self):
        analysis_setup = self.model.analysis_setup

        if isinstance(analysis_setup, HarmonicAnalysisSetup):
            self.frequencies = analysis_setup.get_frequencies()
            self.number_frequencies = len(self.frequencies)

        else:
            self.frequencies = None
            self.number_frequencies = 1


    def get_property_data_for_selected_property(self, selected_property: str) -> dict[int, np.ndarray]:
        """
        This method returns, for a given property, the integrated
        property-related data in array format.
        """
        output_data = defaultdict(int)

        for (property, surface_id), data in self.properties.surface_properties.items():
            if property != selected_property:
                continue

            if not isinstance(data, dict):
                continue

            element_integration = data.get("element_integration", True)
            if property == "nodal_loads" and element_integration:
                continue

            nodes = self.model.mesh.get_nodes_from_surface(surface_id)
            if nodes is None:
                continue

            _nodes = self.model.get_mapped_nodes(nodes, "structural")

            property_data_from_nodes = self.model.get_structural_property_data_from_nodes(_nodes, data, "surfaces")
            for gdof, p_data in property_data_from_nodes.items():
                output_data[gdof] += p_data

        for (property, line_id), data in self.properties.line_properties.items():
            if property != selected_property:
                continue

            element_integration = data.get("element_integration", True)
            if property == "nodal_loads" and element_integration:
                continue

            nodes = self.model.mesh.get_nodes_from_line(line_id)
            if nodes is None:
                continue

            _nodes = self.model.get_mapped_nodes(nodes, "structural")

            property_data_from_nodes = self.model.get_structural_property_data_from_nodes(_nodes, data, "lines")
            for gdof, p_data in property_data_from_nodes.items():
                output_data[gdof] += p_data

        for (property, point_id), data in self.properties.point_properties.items():
            if property != selected_property:
                continue

            node_id = self.model.mesh.nodes_from_points.get(point_id)
            if node_id is None:
                continue

            _nodes = self.model.get_mapped_nodes(node_id, "structural")
            # _nodes = np.array([node_id], dtype=np.int32)
            property_data_from_nodes = self.model.get_structural_property_data_from_nodes(_nodes, data, "points")
            for gdof, p_data in property_data_from_nodes.items():
                output_data[gdof] += p_data

        for (property, node_id), data in self.properties.nodal_properties.items():
            if property != selected_property:
                continue

            _nodes = self.model.get_mapped_nodes(node_id, "structural")
            # _nodes = np.array([node_id], dtype=np.int32)
            property_data_from_nodes = self.model.get_structural_property_data_from_nodes(_nodes, data, "nodes")
            for gdof, p_data in property_data_from_nodes.items():
                output_data[gdof] += p_data

        return output_data


    def process_property_arrays(self, data: dict):
        """
        This method returns all the values of the structural degrees of freedom with prescribed structural displacement or rotation boundary conditions.

        Returns
        ----------
        array
            Values of the structural degrees of freedom with prescribed displacement or rotation boundary conditions.

        See also
        --------
        get_prescribed_indices : Indexes of the structural degrees of freedom with prescribed displacement or rotation boundary conditions.

        get_unprescribed_indices : Indexes of the structural free degrees of freedom.
        """

        try:
            property_data = {}
            for gdof in data:
                value = data[gdof]

                aux_ones = np.ones(self.number_frequencies, dtype=np.complex128)
                if isinstance(value, complex):
                    property_data[gdof] = aux_ones * value

                elif isinstance(value, np.ndarray):
                    property_data[gdof] = value[: self.number_frequencies]

        except Exception as _error_log:
            print(str(_error_log))

        return property_data


    def reorder_property_data_based_on_gdof(self, input_property_data: dict):

        output_property_data = {}
        ordered_gdof = np.sort(list(input_property_data.keys()))
        for gdof in ordered_gdof:
            output_property_data[gdof] = input_property_data[gdof]

        return output_property_data


    def process_prescribed_dof_data(self):

        input_prescribed_dof_data = self.get_property_data_for_selected_property("prescribed_dof")
        output_prescribed_dof_data = self.reorder_property_data_based_on_gdof(input_prescribed_dof_data)
        self.prescribed_dof_values = self.process_property_arrays(output_prescribed_dof_data)

        self.prescribed_dof_indices = list(self.prescribed_dof_values.keys())
        self.prescribed_values = np.array(list(self.prescribed_dof_values.values()), dtype=np.complex128)


    def process_unprescribed_indices(self):
        """
        Returns the unprescribed dof indices.
        """
        all_indices = np.arange(self.model.domains_processor.total_str_dofs, dtype=np.int32)
        self.unprescribed_dof_indices = np.delete(all_indices, self.prescribed_dof_indices)


    def process_dofs_indices(self):
        self.process_prescribed_dof_data()
        self.process_unprescribed_indices()


    def get_displacement_dof(self):
        """
        This method returns the displacement dof from
        3d solid elements if there is any volume or
        the 2d face elements, otherwise.
        """
        if self.model.mesh.solids_connectivity.size:
            return self.structural_dofs_indices

        else:
            nodes_from_2d_elements = np.array([*set(self.model.mesh.faces_connectivity[:, 4:].ravel())], dtype=np.int32)

            dof = self.element_2d.dof_per_node
            local_dof_2d = np.arange(self.element_2d.dof_per_node, dtype=np.int32)            
            displacement_ldof_2d = local_dof_2d[0 : int(self.element_2d.dof_per_node / 2)]

            displacement_dof_from_2d_elements = dof * nodes_from_2d_elements.reshape(-1, 1) + displacement_ldof_2d
            displacement_dof = displacement_dof_from_2d_elements.ravel()

        return displacement_dof


    def process_frequency_based_arrays(self, values: list[complex | float | np.ndarray | None], denominator: float = 1.0):
        """
        For a given list of values, this method returns an output list of two-dimensional
        arrays whose columns have the same size as the frequencies vector.

        Parameters
        ----------
        values: list
            The input values list to be converted.

        denominator: float, optional
            The denominator value used to compute the property density.

        Returns
        -------
        array_of_values: np.ndarray
            The output two-bidimensional array vector whose columns
            have the same size as the frequencies vector.
        """

        try:
            values_list = []
            n_freq = self.number_frequencies

            aux_ones = np.ones(n_freq, dtype=np.complex128)
            aux_zeros = np.zeros(n_freq, dtype=np.complex128)

            for value in values:
                if value is None:
                    values_list.append(aux_zeros)

                elif isinstance(value, complex | float):
                    values_list.append(aux_ones * value)

                elif isinstance(value, np.ndarray):
                    values_list.append(value[:n_freq])

        except Exception as _error_log:
            print(str(_error_log))
            # TODO: check matrix dimensions for compatibility
            return aux_ones

        array_of_values = np.array(values_list, dtype=np.complex128) / denominator

        # filter values based on frequency mask
        if array_of_values.shape[1] - n_freq:
            return array_of_values[self.model.solution_steps_mask, :]

        return array_of_values


    def process_material_and_dampings_of_volumes(self):
        """
        This method maps the materials against each volume.
        """
        self.material_map.clear()
        self.material_dampings_map.clear()

        for vol_id in self.model.mesh.elements_from_volume:
            material = self.properties._get_property("material", volume=vol_id)
            if isinstance(material, Material):
                self.material_map[vol_id] = material

            dampings = self.properties._get_property("material_dampings", volume=vol_id)
            if not isinstance(dampings, dict):
                continue

            self.material_dampings_map[vol_id] = [dampings.get("alpha"), dampings.get("beta"), dampings.get("eta")]


    def get_distributed_data_for_1d_element_integration(self, property_label: str) -> DistributedPropertyData | None:
        """
        This method processes the foundation stiffness data for element integration.

        Returns
        -------
        integration_data: dict
            A dictionary containing the connectivities and the data of each
            processed 2d elements.
        """

        pdata_values = {}
        connectivities = {}
        integration_data = {}
        is_normal = {}

        for key, data in self.properties.line_properties.items():
            prop, line_id = key
            if prop != property_label:
                continue

            data: dict
            values = data.get("values")
            normal = data.get("normal", False)
            direct_input = data.get("direct_input", True)

            line_elements = list(self.model.mesh.elements_from_line.get(line_id))
            line_connect = self.model.mesh.get_connectivity_from_line(line_id)

            if direct_input:
                line_length = self.element_1d.integrate_length(line_connect)
                k_densities = self.process_frequency_based_arrays(values, denominator=line_length)
            else:
                k_densities = self.process_frequency_based_arrays(values)

            for i, el in enumerate(line_elements):
                connectivities[el] = line_connect[i]
                pdata_values[el] = k_densities
                is_normal[el] = normal

        if connectivities:
            integration_data = {
                "element_ids" : np.array(list(connectivities.keys()), dtype=np.int32),
                "connectivities" : np.array(list(connectivities.values()), dtype=np.int32),
                "pdata_values" : list(pdata_values.values()),
                "is_normal" : np.array(list(is_normal.values()), dtype=bool),
            }

            return DistributedPropertyData(**integration_data)


    def get_distributed_data_for_2d_element_integration(self, property_label: str) -> DistributedPropertyData | None:
        """
        This method processes the foundation stiffness data for element integration.

        Returns
        -------
        integration_data: dict
            A dictionary containing the connectivities and the data of each
            processed 2d elements.
        """

        pdata_values = {}
        connectivities = {}
        integration_data = {}
        is_normal = {}

        for key, data in self.properties.surface_properties.items():
            prop, surface_id = key
            if prop != property_label:
                continue

            data: dict
            values = data.get("values")
            normal = data.get("normal", False)
            direct_input = data.get("direct_input", True)

            surf_elements = list(self.model.mesh.elements_from_surface.get(surface_id))
            surf_connect = self.model.mesh.get_connectivity_from_surface(surface_id)

            if direct_input:
                surface_area = self.element_2d.integrate_area(surf_connect)
                k_densities = self.process_frequency_based_arrays(values, denominator=surface_area)
            else:
                k_densities = self.process_frequency_based_arrays(values)

            # # # NOTE: uncomment the following lines if interested in validating the distributed mass property
            # if property_label == "distributed_mass":
            #     k_densities = self.process_frequency_based_arrays([435.4350843])

            # print()
            # print(f"Area: {surface_area} m²")
            # print(f"property_density: {k_densities} {data.get("units")}")
            # print()

            for i, el in enumerate(surf_elements):
                connectivities[el] = surf_connect[i]
                pdata_values[el] = k_densities
                is_normal[el] = normal

        if connectivities:
            integration_data = {
                "element_ids" : np.array(list(connectivities.keys()), dtype=np.int32),
                "connectivities" : np.array(list(connectivities.values()), dtype=np.int32),
                "pdata_values" : list(pdata_values.values()),
                "is_normal" : np.array(list(is_normal.values()), dtype=bool),
            }

            return DistributedPropertyData(**integration_data)


    def process_surface_data_for_shell_elements(self):
        """
        This method maps the surface data against each surface.
        """
        self.surface_data_for_shell_elements.clear()

        for surf_id in self.model.mesh.elements_from_surface:
            material = self.properties._get_property("material", surface=surf_id)
            if material is None:
                continue

            surface_data = self.properties._get_property("surface_thickness", surface=surf_id)
            if surface_data is None:
                continue

            if isinstance(surface_data, dict) and isinstance(material, Material):
                self.surface_data_for_shell_elements[surf_id] = {"material": material, "surface_data": surface_data}


    def compute_data_to_process_global_matrices_for_shell_elements(self, reorder: bool = True, print_log: bool = False):
        """
        Calculates global matrices.
        """

        self.rows, self.cols = self.element_2d.generate_ind_rows_cols(reorder=reorder)

        self.dof = self.element_2d.dof_per_element
        self.number_2d_elements = len(self.element_2d.connectivity)

        self.total_dof = self.element_2d.dof_per_node * len(self.element_2d.nodal_coordinates)

        self.displacement_dof = self.get_displacement_dof()
    
        self.data_K = np.zeros((self.number_2d_elements, self.dof, self.dof), dtype=np.complex128)
        self.data_M = np.zeros((self.number_2d_elements, self.dof, self.dof), dtype=np.complex128)

        # initialize variable
        last_progress = 0

        # loop for 2d elements
        with tqdm(
            self.model.mesh.faces_connectivity,
            desc="Processing the elementary matrices data for face elements",
            unit="element",
            file=sys.stderr,
            disable=not print_log,
        ) as progress_bar:
            for element_id, surf_id, _, _, *connect_nodes in progress_bar:
                if self.model.stop_processing:
                    return True

                progress = int(100 * (element_id / self.number_2d_elements))
                if progress != last_progress:
                    logging.info(f"Processing the elementary matrices data for face elements... [{int(progress)}/100]")

                last_progress = progress

                # material from surface
                material = self.surface_data_for_shell_elements[surf_id]["material"]

                # material from volume
                surface_data = self.surface_data_for_shell_elements[surf_id]["surface_data"]

                Ke, Me = self.element_2d.elementary_matrices(element_id, material, surface_data.get("surface_thickness"))

                self.data_K[element_id, :, :] = Ke
                self.data_M[element_id, :, :] = Me

        if self.model.reduced_memory_mode:
            self.write_global_matrices_arrays()


    def compute_data_to_process_global_matrices_for_solid_elements(self, reorder: bool = True, print_log: bool = False):
        """
        This method computes data to process the global matrices for solid elements.
        """

        self.active_2d_element_dof = []
        self.dof = self.element_3d.dof_per_element

        self.rows, self.cols, _ = self.element_3d.generate_ind_rows_cols(reorder=reorder)

        self.displacement_dof = self.get_displacement_dof()

        self.data_K = np.zeros((self.number_3d_elements, self.dof, self.dof), dtype=np.float64)
        self.data_M = np.zeros((self.number_3d_elements, self.dof, self.dof), dtype=np.float64)

        if self.material_dampings_map:
            self.material_dampings = np.zeros((self.number_3d_elements, 3), dtype=np.float64)

        for index, element_id in enumerate(self.model.domains_processor.elements_of_domain.get("structural", [])):
            vol_id = self.model.mesh.solids_connectivity[element_id, 1]

        # initialize variable
        last_progress = 0

        # with tqdm(
        #     self.model.mesh.solids_connectivity,
        #     desc="Processing the elementary matrices data for solid elements",
        #     unit="element",
        #     file=sys.stderr,
        #     disable=not print_log,
        # ) as progress_bar:

        # loop for 3d elements
        for index, element_id in enumerate(self.model.domains_processor.elements_of_domain.get("structural", [])):
            if self.model.stop_processing:
                return True

            progress = int((100 * (index / self.number_3d_elements) // 5) * 5)
            if progress != last_progress:
                logging.info(f"Processing the elementary matrices data for solid elements... [{int(progress)}/100]")

            last_progress = progress

            # get the volume of the 3D element
            vol_id = self.model.mesh.solids_connectivity[element_id, 1]

            # volume material
            material = self.material_map.get(vol_id)
            if material is None:
                print(f"-> Element without material: {element_id}")
                continue

            Ke, Me = self.element_3d.elementary_matrices(element_id, material)
            self.data_K[index, :, :] = Ke
            self.data_M[index, :, :] = Me

            # material dampings
            material_dampings = self.material_dampings_map.get(vol_id)
            if material_dampings is None:
                continue

            self.material_dampings[index, :] = material_dampings

        if self.model.reduced_memory_mode:
            self.write_global_matrices_arrays()


    def assemble_body_load_vector_for_static_analysis(self):
        """
        This method assembles the body loads vector for static analysis.
        """

        analysis_setup = self.model.analysis_setup
        if not isinstance(analysis_setup, StaticAnalysisSetup):
            return 0.

        if not analysis_setup.self_weight_load:
            return 0.

        gravity_vector = np.array(analysis_setup.gravity_vector, dtype=np.float64)
        if not gravity_vector.any():
            return 0.

        fe_body_load = np.zeros(self.model.total_dofs, dtype=np.float64)

        # initialize variable
        last_progress = 0

        # loop for 3d elements
        for index, element_id in enumerate(self.model.domains_processor.elements_of_domain.get("structural", [])):

            if self.model.stop_processing:
                return True

            progress = int((100 * (index / self.number_3d_elements) // 5) * 5)
            if progress != last_progress:
                logging.info(f"Processing the body load vector for solid elements... [{int(progress)}/100]")

            last_progress = progress

            # get the volume of the 3D element
            vol_id = self.model.mesh.solids_connectivity[element_id, 1]

            # volume material
            material = self.material_map.get(vol_id)
            if material is None:
                print(f"-> Element without material: {element_id}")
                continue

            # element indices
            indices = self.element_3d.get_rows_and_cols_indices_1D(element_id)

            # elementary body load vector
            fe_body_load[indices] += self.element_3d.elementary_body_load_vector(element_id, material, gravity_vector)

        # partitioning the load vector
        if self.model.drop_domain:
            structural_dofs = self.structural_dofs_indices
            fe_body_load = fe_body_load[structural_dofs]

        return fe_body_load


    def compute_data_to_process_global_matrices(self, reorder: bool = True, print_log: bool = False):
        """
        This method preprocesses all the required data to assemble the global matrices.
        """
        if self.model.mesh.solids_connectivity.size:
            self.process_material_and_dampings_of_volumes()
            self.compute_data_to_process_global_matrices_for_solid_elements(reorder=reorder, print_log=print_log)
            self.process_data_to_assemble_distributed_global_matrices()

        else:
            self.process_surface_data_for_shell_elements()
            self.compute_data_to_process_global_matrices_for_shell_elements(reorder=reorder, print_log=print_log)

        self.process_dofs_indices()


    def assemble_global_mass_matrix(self, index: int = 0):
        """
        This method assembles the global mass matrix.
        """
        M = coo_matrix((self.data_M.ravel(), (self.rows, self.cols)), shape=self.model.gm_shape).tocsr()

        if self.model.drop_domain:
            idx = self.structural_dofs_indices
            M = M[idx, :][:, idx]

        return M


    def assemble_global_stiffness_matrix(self, index: int = 0):
        """
        This method assembles the global stiffness matrix.
        """
        K = coo_matrix((self.data_K.ravel(), (self.rows, self.cols)), shape=self.model.gm_shape).tocsr()

        if self.model.drop_domain:
            idx = self.structural_dofs_indices
            K = K[idx, :][:, idx]

        return K


    def assemble_global_mass_and_stiffness_matrices(self, index: int = 0):
        """
        This method assembles the global mass matrix.
        """

        if any(item is None for item in [self.rows, self.cols, self.data_M, self.data_K]):
            self.load_global_matrices_data()

        logging.info("Processing global mass matrix... [35/100]")
        M = coo_matrix((self.data_M.ravel(), (self.rows, self.cols)), shape=self.model.gm_shape).tocsr()

        logging.info("Processing global stiffness matrix... [75/100]")
        K = coo_matrix((self.data_K.ravel(), (self.rows, self.cols)), shape=self.model.gm_shape).tocsr()

        if self.model.drop_domain:
            idx = self.structural_dofs_indices
            M = M[idx, :][:, idx]
            K = K[idx, :][:, idx]

        return M, K


    def assemble_global_damping_matrix(self, freq: float, index: int):

        if not freq:
            raise ValueError(f"Unsupported frequency value: {freq} [Hz]")

        if any(item is None for item in [self.rows, self.cols, self.data_M, self.data_K]):
            self.load_global_matrices_data()

        analysis_setup = self.model.analysis_setup
        assert isinstance(analysis_setup, HarmonicAnalysisSetup)

        # assemble the global damping distributed matrix
        C_dist = self.assemble_distributed_damping_global_matrix(index=index)

        omega = 2 * np.pi * freq
        alpha, beta, eta = self.model.global_damping

        if self.material_dampings_map:
            alpha += self.material_dampings[:, 0].reshape(-1, 1, 1)
            beta += self.material_dampings[:, 1].reshape(-1, 1, 1)
            eta += self.material_dampings[:, 2].reshape(-1, 1, 1)

        if any(self.model.global_damping) or self.material_dampings_map:
            data_C: np.ndarray = alpha * self.data_M 
            data_C += (beta + eta / omega) * self.data_K
            C = coo_matrix((data_C.ravel(), (self.rows, self.cols)), shape=self.model.gm_shape).tocsr()

        else:
            C = csr_matrix(self.model.gm_shape, dtype=np.float64)

        if self.model.drop_domain:
            idx = self.structural_dofs_indices
            C = C[idx, :][:, idx]

        C += C_dist

        return C


    def process_data_to_assemble_distributed_global_matrices(self):
        """
        This method processes the sparse matrix data to assemble all distributed-related
        properties global matrices.
        """

        properties = [
            "distributed_mass",
            "distributed_stiffness",
            "distributed_damping",
        ]

        self.sparse_matrix_data: dict[str, SparseMatrixData] = {}
        all_integration_data: dict[str, DistributedPropertyData | None] = {}

        for _property in properties:
            all_integration_data[f"{_property}_1d"] = self.get_distributed_data_for_1d_element_integration(_property)
            all_integration_data[f"{_property}_2d"] = self.get_distributed_data_for_2d_element_integration(_property)

        for key, integration_data in all_integration_data.items():
            if not isinstance(integration_data, DistributedPropertyData):
                continue

            element = self.element_1d if "1d" in key else self.element_2d
            self.sparse_matrix_data[key] = self.get_global_matrix_data_to_assemble_sparse_matrix(integration_data, element)


    def get_global_matrix_data_to_assemble_sparse_matrix(
        self,
        integration_data: DistributedPropertyData,
        element: Structural1DElement | Structural2DElement,
    ):
        """
        For a distributed property, this method processes data from the global
        matrix in order to assemble the sparse matrix.

        Parameters
        ----------
        integration_data: DistributedPropertyData
            A data class with the preprocessed integration data.

        element: Structural1DElement or Structural2DElement
            The structural element type.

        is_vectorial: bool, optional
            This argument determines whether the distributed property is vectorial or not.

        Return
        ------
        sp_data: SparseMatrixData
            The sparse matrix data to assemble the global matrix.
        """

        def get_3d_diagonal_matrix(matrix_2d: np.ndarray):
            n_rows, n_cols = matrix_2d.shape
            indices = np.arange(n_cols)

            matrix_3d = np.zeros((n_rows, n_cols, n_cols), dtype=matrix_2d.dtype)
            matrix_3d[:, indices, indices] = matrix_2d

            return matrix_3d

        connectivities = integration_data.connectivities
        pdata_values = integration_data.pdata_values
        is_normal = integration_data.is_normal

        n_el = len(connectivities)
        n_freq = self.number_frequencies
        e_dofs = element.dof_per_element

        # intialize the 4D data array
        data = np.zeros((n_freq, n_el, e_dofs, e_dofs), dtype=np.complex128)

        # process the rows and columns indices to assemble sparse matrices
        rows, cols = element.get_rows_and_cols_indices_2D(connectivities)

        for i, _normal in enumerate(is_normal):
            value = pdata_values[i]
            if len(value) == 1:
                if _normal:
                    x_density = value.reshape(-1, 1, 1)
                else:
                    x_density = np.eye(element.dof_per_node) * value.reshape(-1, 1, 1)

            else:
                x_density = get_3d_diagonal_matrix(value.T)

            data[:, i, :, :] = element.integrate_distributed_property(i, x_density, is_normal=_normal)

        sp_data = SparseMatrixData(data, rows, cols)

        return sp_data


    def assemble_distributed_mass_global_matrix(self, index: int = 0):
        """
        This method assembles the distributed mass global matrix by
        accounting for the contributions of 1D and 2D elements.

        Parameter
        ---------
        index: int, optional
            The frequency step index.

        """
        M_dist = 0.

        if "distributed_mass_1d" in self.sparse_matrix_data:
            sp_data = self.sparse_matrix_data.get("distributed_mass_1d")
            M_dist += csr_matrix(
                (sp_data.data[index, :, :, :].ravel(), (sp_data.rows, sp_data.cols)), shape=self.model.gm_shape
            )

        if "distributed_mass_2d" in self.sparse_matrix_data:
            sp_data = self.sparse_matrix_data.get("distributed_mass_2d")
            M_dist += csr_matrix(
                (sp_data.data[index, :, :, :].ravel(), (sp_data.rows, sp_data.cols)), shape=self.model.gm_shape
            )

        if not isinstance(M_dist, csr_matrix):
            return 0.
 
        if self.model.drop_domain:
            idx = self.structural_dofs_indices
            M_dist = M_dist[idx, :][:, idx]

        return M_dist


    def assemble_distributed_stiffness_global_matrix(self, index: int = 0):
        """
        This method assembles the distributed stiffness global matrix by
        accounting for the contributions of 1D and 2D elements.

        Parameter
        ---------
        index: int, optional
            The frequency step index.

        """
        K_dist = 0.

        if "distributed_stiffness_1d" in self.sparse_matrix_data:
            sp_data = self.sparse_matrix_data.get("distributed_stiffness_1d")
            K_dist += coo_matrix(
                (sp_data.data[index, :, :, :].ravel(), (sp_data.rows, sp_data.cols)), shape=self.model.gm_shape
            ).tocsr()

        if "distributed_stiffness_2d" in self.sparse_matrix_data:
            sp_data = self.sparse_matrix_data.get("distributed_stiffness_2d")
            K_dist += coo_matrix(
                (sp_data.data[index, :, :, :].ravel(), (sp_data.rows, sp_data.cols)), shape=self.model.gm_shape
            ).tocsr()

        if not isinstance(K_dist, csr_matrix):
            return 0.

        if self.model.drop_domain:
            idx = self.structural_dofs_indices
            K_dist = K_dist[idx, :][:, idx]

        return K_dist


    def assemble_distributed_damping_global_matrix(self, index: int = 0):
        """
        This method assembles the distributed damping global matrix by
        accounting for the contributions of 1D and 2D elements.

        Parameter
        ---------
        index: int, optional
            The frequency step index.

        """
        C_dist = 0.

        if "distributed_damping_1d" in self.sparse_matrix_data:
            sp_data = self.sparse_matrix_data.get("distributed_damping_1d")
            C_dist += coo_matrix(
                (sp_data.data[index, :, :, :].ravel(), (sp_data.rows, sp_data.cols)), shape=self.model.gm_shape
            ).tocsr()

        if "distributed_damping_2d" in self.sparse_matrix_data:
            sp_data = self.sparse_matrix_data.get("distributed_damping_2d")
            C_dist += coo_matrix(
                (sp_data.data[index, :, :, :].ravel(), (sp_data.rows, sp_data.cols)), shape=self.model.gm_shape
            ).tocsr()

        if not isinstance(C_dist, csr_matrix):
            return 0.
 
        if self.model.drop_domain:
            idx = self.structural_dofs_indices
            C_dist = C_dist[idx, :][:, idx]

        return C_dist


    def process_global_matrices_data(self, reorder: bool = True, print_log: bool = False):
        """
        This method assembles the global matrices of the structural model.
        """

        if not self.model.volumes_of_domain:
            self.model.domains_processor.update_domains_mappings()

        logging.info("Gathering data to assemble global matrices... [10/100]")
        self.define_structural_elements()
        self.update_number_of_frequencies()
        self.model.process_surface_thickness()

        logging.info("Gathering data to assemble global matrices... [25/100]")
        t0 = perf_counter()
        if self.compute_data_to_process_global_matrices(reorder=reorder, print_log=print_log):
            return
        dt = perf_counter() - t0

        if print_log:
            print(f"Elapsed time to process data to assemble global matrices: {dt: .6f} [s]")


    def process_global_matrices_data_and_excitations(self, reorder: bool = True, print_log: bool = False):
        """
        This method assembles the global matrices and excitations of the structural model.
        """
        self.process_global_matrices_data(reorder=reorder, print_log=print_log)
        self.excitations_assembler.assemble_model_excitations()


    def compute_load_vector(self, index: int) -> np.ndarray:
        """
        Use this method to compute the structural load vector {f}.

        Parameters
        ----------
        index: int
            The solution step index.

        Return
        ------
        load_vector: np.ndarray
            The structural load vector

        """

        self.add_logging_info("Computing the load vector... [95/100]")
        load_vector = self.excitations_assembler.structural_load[:, index] - self.f_eq

        if self.prescribed_dof_indices:
            return load_vector[self.unprescribed_dof_indices]

        return load_vector


    def compute_load_vector_for_static_analysis(self) -> np.ndarray:
        """
        Use this method to compute the structural load vector {f}.

        Return
        ------
        load_vector: np.ndarray
            The structural load vector

        """

        if not isinstance(self.model.analysis_setup, StaticAnalysisSetup):
            raise InvalidAnalysisSetupError(
                "An invalid analysis setup has been detected. A StaticAnalysisSetup must be configured "
                " in order to proceed with the calculation of the load vector for the static analysis."
            )

        logging.info("Computing the load vector... [25/100]")
        load_vector = np.zeros(self.structural_dofs_indices.size, dtype=np.complex128)
        
        logging.info("Computing the load vector... [50/100]")
        load_vector -= self.f_eq

        logging.info("Computing the load vector... [75/100]")
        if self.model.analysis_setup.external_loads:
            load_vector += self.excitations_assembler.structural_load[:, 0]

        logging.info("Computing the load vector... [85/100]")
        if self.model.analysis_setup.self_weight_load:
            load_vector += self.assemble_body_load_vector_for_static_analysis()

        if self.prescribed_dof_indices:
            return load_vector[self.unprescribed_dof_indices]

        return load_vector


    def compute_dynamic_stiffness_matrix(self, index: int) -> csr_matrix:
        """
        Use this method to compute the global structural dynamic stiffness matrix.

        Parameters
        ----------
        freq: float
            The frequency value in Hz.

        index: int
            The solution step index.

        Return
        ------
        Kd: csr_matrix
            The global structural dynamic stiffness matrix.

        """

        analysis_setup = self.model.analysis_setup
        assert isinstance(analysis_setup, HarmonicAnalysisSetup)

        # i-th step frequency in Hz
        freq = self.frequencies[index]

        if not freq:
            raise ValueError(f"Unsupported frequency value: {freq} [Hz]")

        if any(item is None for item in [self.rows, self.cols, self.data_M, self.data_K]):
            self.load_global_matrices_data()

        self.add_logging_info("Processing global matrices for distributed properties... [25/100]")
        C_dist = self.assemble_distributed_damping_global_matrix(index=index)
        M_dist = self.assemble_distributed_mass_global_matrix(index=index)
        K_dist = self.assemble_distributed_stiffness_global_matrix(index=index)

        # frequency in radians
        omega = 2 * np.pi * freq

        alpha, beta, eta = self.model.global_damping

        if self.material_dampings_map:
            alpha += self.material_dampings[:, 0].reshape(-1, 1, 1)
            beta += self.material_dampings[:, 1].reshape(-1, 1, 1)
            eta += self.material_dampings[:, 2].reshape(-1, 1, 1)

        self.add_logging_info("Processing dynamic stiffness matrix... [50/100]")
        factor_M = -(omega**2) + alpha * (1j * omega)
        data_Kd: np.ndarray = factor_M * self.data_M

        if self.model.reduced_memory_mode:
            self.data_M = None

        self.add_logging_info("Processing dynamic stiffness matrix... [65/100]")
        factor_K = 1 + (beta + eta / omega) * (1j * omega)
        data_Kd += factor_K * self.data_K

        if self.model.reduced_memory_mode:
            self.data_K = None

        self.add_logging_info("Processing dynamic stiffness matrix... [75/100]")
        Kd = coo_matrix((data_Kd.ravel(), (self.rows, self.cols)), shape=self.model.gm_shape).tocsr()

        if self.model.reduced_memory_mode:
            self.rows = None
            self.cols = None

        if self.model.drop_domain:
            idx = self.structural_dofs_indices
            Kd = Kd[idx, :][:, idx]

        self.add_logging_info("Processing dynamic stiffness matrix... [90/100]")
        if isinstance(M_dist, csr_matrix):
            Kd -= (omega**2) * M_dist
        if isinstance(C_dist, csr_matrix):
            Kd += (1j * omega) * C_dist
        if isinstance(K_dist, csr_matrix):
            Kd += K_dist

        if self.prescribed_values.any():
            self.f_eq = Kd[:, self.prescribed_dof_indices] @ self.prescribed_values[:, index]
        else:
            self.f_eq = 0.

        if self.prescribed_dof_indices:
            Kd = Kd[self.unprescribed_dof_indices, :][:, self.unprescribed_dof_indices]

        return Kd


    def compute_static_stiffness_matrix(self):
        """
        This method assembles the stiffness global matrix for static analyzes.
        """

        analysis_setup = self.model.analysis_setup
        assert isinstance(analysis_setup, StaticAnalysisSetup)

        if any(item is None for item in [self.rows, self.cols, self.data_K]):
            self.load_global_matrices_data()

        logging.info("Processing global matrices for distributed properties... [25/100]")
        Ks = self.assemble_distributed_stiffness_global_matrix()

        logging.info("Processing dynamic stiffness matrix... [75/100]")
        Ks += coo_matrix((self.data_K.ravel(), (self.rows, self.cols)), shape=self.model.gm_shape).tocsr()

        if self.model.reduced_memory_mode:
            self.reset_global_matrices_attributes()

        if self.model.drop_domain:
            idx = self.structural_dofs_indices
            Ks = Ks[idx, :][:, idx]

        if self.prescribed_values.any():
            self.f_eq = Ks[:, self.prescribed_dof_indices] @ self.prescribed_values[:, 0]
        else:
            self.f_eq = 0.

        if self.prescribed_dof_indices:
            Ks = Ks[self.unprescribed_dof_indices, :][:, self.unprescribed_dof_indices]

        return Ks


    def build_eigenproblem_system(self):

        # process the global mass and stiffness matrices
        M, K = self.assemble_global_mass_and_stiffness_matrices()

        # reassemble the global distributed mass and stiffness matrices
        M_dist = self.assemble_distributed_mass_global_matrix()
        K_dist = self.assemble_distributed_stiffness_global_matrix()

        M += M_dist
        K += K_dist

        if self.prescribed_dof_indices:
            idx = self.unprescribed_dof_indices
            M = M[idx, :][:, idx]
            K = K[idx, :][:, idx]

        is_complex = np.any(np.iscomplex(K.data)) or np.any(np.iscomplex(M.data))
        if not is_complex:
            K.data = np.real(K.data)
            M.data = np.real(M.data)

        return K, M, True


    def reinsert_the_prescribed_dof(self, solution: np.ndarray, modal_analysis: bool = False):
        """
        This method reinsert the value of the prescribed degree of freedom in the solution.

        Parameters
        ----------
        solution : array
            Solution data from the direct method, modal superposition or modal shapes from modal analysis.

        modal_analysis : boll, optional
            True if the modal analysis was evaluated.

        Returns
        ----------
        array
            Solution of all the degrees of freedom.
        """

        rows = len(solution) + len(self.prescribed_dof_indices)
        cols = solution.shape[1]

        full_solution = np.zeros((rows, cols), dtype=solution.dtype)

        if len(self.prescribed_dof_indices):
            if modal_analysis:
                full_solution[self.prescribed_dof_indices, :] = np.zeros((len(self.prescribed_dof_indices), cols))
            else:
                full_solution[self.prescribed_dof_indices, :] = self.prescribed_values[:, :cols]

        full_solution[self.unprescribed_dof_indices, :] = solution

        return full_solution


    def reinsert_the_prescribed_dof_into_solution_vector(self, solution: np.ndarray, solution_step: int | None = None):
        """
        This method reinserts the value of the prescribed degree of freedom in the solution array.

        Parameters
        ----------
        solution : np.ndarray
            Solution data obtained from harmonic analysis using the direct method.

        solution_step: int
            The solution step index.

        Returns
        -------
        full_solution: np.ndarray
            An array that contains the solution of all the degrees of freedom.
        """
        is_complex = solution.dtype == np.complex128
        rows = len(solution) + len(self.prescribed_dof_indices)

        full_solution = np.zeros(rows, dtype=solution.dtype)
        full_solution[self.unprescribed_dof_indices] = solution

        if len(self.prescribed_dof_indices):
            if isinstance(solution_step, int):
                values = self.prescribed_values[:, solution_step]
            else:
                values = self.prescribed_values[:, 0]

            full_solution[self.prescribed_dof_indices] = values if is_complex else np.real(values)

        return full_solution


    def write_global_matrices_arrays(self):

        if self.is_model_large:
            print()
            print("Allocated RAM for structural global matrices")
            print(f"data K -> {self.get_size_in_GB(self.data_K) : .4f} GB")
            print(f"data M -> {self.get_size_in_GB(self.data_M) : .4f} GB")
            print(f"rows I -> {self.get_size_in_GB(self.rows) : .4f} GB")
            print(f"cols J -> {self.get_size_in_GB(self.cols) : .4f} GB")

        self.add_logging_info("Writing the global matrices data... [25/100]")
        self.model.array_writer("structural_rows_indices.npy", self.rows)

        self.add_logging_info("Writing the global matrices data... [50/100]")
        self.model.array_writer("structural_cols_indices.npy", self.cols)

        self.add_logging_info("Writing the global matrices data... [75/100]")
        self.model.array_writer("structural_data_M.npy", self.data_M)

        self.add_logging_info("Writing the global matrices data... [98/100]")
        self.model.array_writer("structural_data_K.npy", self.data_K)


    def load_global_matrices_data(self):
        self.rows = self.model.array_reader("structural_rows_indices.npy")
        self.cols = self.model.array_reader("structural_cols_indices.npy")
        self.data_M = self.model.array_reader("structural_data_M.npy")
        self.data_K = self.model.array_reader("structural_data_K.npy")


    def add_logging_info(self, text: str):
        if self.is_model_large:
            logging.info(text)


    def get_size_in_GB(self, data: np.ndarray):
        return sys.getsizeof(data) / (1024**3)