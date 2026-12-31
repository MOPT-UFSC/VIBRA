import os
from time import time

import matplotlib.pyplot as plt
import numpy as np

from validation_files.data.WB.load_external_data import LoadExternalData
from vibra import PROJECT_DIR
from vibra.engine.analysis_info import AnalysisID, StaticAnalysisSetup
from vibra.engine.assemblers.structural.structural_assembler import StructuralAssembler
from vibra.engine.mesher.mesh import Mesh
from vibra.engine.model import Model
from vibra.engine.postprocessing import StructuralPostprocessing
from vibra.engine.properties.material import Material
from vibra.engine.solvers.static_solver import StaticSolver
from vibra.external_mesh.external_mesh_data import ExternalMeshData

udof_labels = [
    "ux", 
    "uy", 
    "uz",
    ]

stresses_labels = [
    "sigma_x", 
    "sigma_y", 
    "sigma_z", 
    "tau_xy", 
    "tau_xz",
    "tau_yz", 
    ]


def load_external_mesh_and_solve(support_type: str, load_type: str):

    # start decoding the Ansys script file (ds.dat file or input file)
    mesh_path = PROJECT_DIR / "validation_files/data/WB/structural/static_analysis/mesh/multi_curved_pipe_static_analysis.dat"
    if not os.path.exists(mesh_path):
        return

    print()
    print("SOLVING STRUCTURAL STATIC ANALYSIS FOR:")
    print(f"Support type: {support_type}")
    print(f"load type: {load_type}")

    # define the known 'Named selections' from model
    named_selection_map = {
        "input_face": 1,
        "output_face": 2,
    }

    # define surfaces from each volume
    surfaces_from_volume = {1 : [1],  2 : [4]}

    t0 = time()
    external_mesh = ExternalMeshData()
    external_mesh.read_file(mesh_path)
    external_mesh.set_named_selections(named_selection_map)
    external_mesh.decode_mesh_data_from_file()

    # nodes_from_named_selection = external_mesh.nodes_from_named_selection
    # for ns, nodes in nodes_from_named_selection.items():
    #     print(ns, len(nodes))

    dt = time() - t0
    print(f"\nElapsed time to decode the external mesh data: {round(dt, 4)} s")

    mesh = Mesh()
    mesh.import_external_nodal_coordinates(external_mesh.nodal_coordinates, index_zero=True)
    mesh.import_external_faces_connectivity(external_mesh.faces_connectivities, index_zero=True, etype_tag=9)
    mesh.import_external_solids_connectivity(external_mesh.solids_connectivities, index_zero=True, etype_tag=11)
    mesh.map_face_elements_to_solid_elements()
    mesh.map_surfaces_to_volumes(surfaces_from_volume)

    # export the mesh data
    mesh.export_nodal_coordinates("nodal_coordinates.dat")
    mesh.export_solid_elements_connectivity("solids_connectivity.dat")
    mesh.export_face_elements_connectivity("faces_connectivity.dat")

    # check collapsed elements
    # collapsed_3d_elements, collapsed_2d_elements, collapsed_1d_elements = mesh.get_collapsed_elements()

    # Define the material properties

    density = 7850
    elasticity_modulus = 2e11
    poisson_ratio = 0.30
    thermal_expansion_coefficient = 1.1e-5

    material = Material(   
        name = "Carbon steel",
        identifier = 1,
        color = (200, 200, 200),
        material_density = density,
        elasticity_modulus = elasticity_modulus,
        poisson_ratio = poisson_ratio,
        thermal_expansion_coefficient = thermal_expansion_coefficient
        )

    ## intialize the model
    model = Model()
    model.mesh = mesh

    ## assign material to volumes
    for vol_id in [1, 2, 3, 4]:
        model.properties._set_property("material", material, volume=vol_id)

    ## process the support boundary condition
    if support_type == "fixed_support":

        # dof prescription data
        dof_prescription_data = {
            "element_type": "3d_element",
            "real_values": [0.0, 0.0, 0.0],
            "imag_values": [0.0, 0.0, 0.0],
            }

        model.properties._set_property("prescribed_dof", dof_prescription_data, surface=named_selection_map.get("input_face"))

    else:

        # elastic support data
        elastic_support_data = {
            "element_type": "3d_element",
            "real_values": [0.0, 1e10, 0.0],
            "imag_values": [0.0, 0.0, 0.0],
            "normal": False,
            "direct_input" : False,
            "units": "N/m³",
            }

        model.properties._set_property("distributed_stiffness", elastic_support_data, surface=named_selection_map.get("input_face"))

    if "nodal_loads" in load_type:

        load_data = {
            "element_type": "3d_element",
            "real_values": [0.0, -25.0, 0.0],
            "imag_values": [0.0, 0.0, 0.0],
            "element_integration": True,
            }

        model.properties._set_property("nodal_loads", load_data, surface=named_selection_map.get("output_face"))

    ## Define the analysis setup
    analysis_setup = StaticAnalysisSetup(
        analysis_id = AnalysisID.STRUCTURAL_STATIC,
        external_loads = True,
        self_weight_load = True,
        gravity_vector = [0.0, -9.80665, 0.0],
    )

    # Set the analysis setup
    model.set_analysis_setup(analysis_setup)

    assembler = StructuralAssembler(model)

    # Set the analysis frequency setup
    assembler.process_global_matrices_data_and_excitations(reorder=False)

    t0 = time()
    # Solve static analysis
    static_solver = StaticSolver(assembler)
    model.solution = static_solver.solve_direct(print_log=True)

    dt = time() - t0
    print(f"Elapsed time to solve structural static analysis: {round(dt, 4)}s")

    # process the structural displacement plots
    dof_labels = ["ux", "uy", "uz"]

    for struct_label in ["ux_output", "uy_output", "uz_output"]:

        surface_id = named_selection_map.get("output_face")

        prefix = struct_label.split("_")[0]
        dof_index = dof_labels.index(prefix)

        nodes_struct = model.mesh.get_nodes_from_surface(surface_id)
        dofs_struct = model.get_dof_indices_from_nodes(nodes_struct, "structural")

        solution_struct = np.average(model.solution.structural_solution[dofs_struct[:, dof_index], :], axis=0)

        print(f"Structural displacement {prefix.capitalize()} = {solution_struct[0] : .12f} m")

    results_path = PROJECT_DIR / f"validation_files/data/WB/structural/static_analysis/results/{support_type}/{load_type}"
    ext_data = LoadExternalData(results_path)

    WB_displacements_data = ext_data.load_displacements(entire_solution=True, static_analysis=True)
    WB_stresses_data = ext_data.load_stresses(entire_solution=True, static_analysis=True)

    structural_post = StructuralPostprocessing(model)

    t0 = time()
    avg_nodal_stresses = structural_post.recover_nodal_averaged_structural_stresses()
    dt = time() - t0
    print(f"Time to compute nodal stresses: {dt} s")

   # Nodal results comparisons
    dofs_per_node = assembler.element_3d.dof_per_node

    # displacements plots
    for node_id in [4925, 2546, 182]:

        mapped_node_id = model.get_mapped_nodes(node_id-1, "structural")

        print()
        # plots for displacements
        for udof_label in udof_labels:
            compare_nodal_displacements_results(
                node_id,
                dofs_per_node,
                udof_label,
                model.solution.structural_solution,
                WB_displacements_data,
                )

        # plots for stresses
        for stress_label in stresses_labels[0:3]:
            compare_averaged_nodal_stresses_results(
                node_id,
                mapped_node_id,
                stress_label,
                avg_nodal_stresses, 
                WB_stresses_data,
                )


def compare_nodal_displacements_results(
        node_id: int, 
        dofs_per_node: int, 
        dof_label: str, 
        solution: np.ndarray,
        solution_reference: dict,
        named_selection: str = "all_solutions",
        ):

    response_vibra = get_model_response(
        node_id, 
        dof_label, 
        dofs_per_node, 
        solution,
        )

    response_ref = get_reference_nodal_response(
        node_id, 
        dof_label, 
        named_selection, 
        solution_reference,
        )

    if response_ref is None:
        return

    abs_diff = np.abs((response_vibra - response_ref) / response_ref)
    max_abs_diff = 100 * np.max(abs_diff)

    print(f"Maximum difference for {dof_label.capitalize()} @ node {node_id}: {max_abs_diff} [%]")


def compare_averaged_nodal_stresses_results(
    node_id: int,
    mapped_node_id: int,
    stress_label: str,
    avg_nodal_stresses: np.ndarray,
    solution_reference,
    named_selection: str = "all_solutions",
    ):

    stress_index = stresses_labels.index(stress_label)
    response_vibra = avg_nodal_stresses[mapped_node_id, stress_index, :]

    response_ref = get_reference_nodal_response(
        node_id, 
        stress_label, 
        named_selection, 
        solution_reference,
        )

    abs_diff = np.abs((response_vibra - response_ref) / response_ref)
    max_abs_diff = 100 * np.max(abs_diff)

    print(f"Maximum difference for averaged {stress_label.capitalize()} @ node {node_id}: {max_abs_diff} [%]")


def get_model_response(
        apdl_node_id: int, 
        dof_label: str, 
        dofs_per_node: int, 
        solution: np.ndarray) -> np.ndarray:

    local_dof = udof_labels.index(dof_label)

    index = int((apdl_node_id - 1) * dofs_per_node) + local_dof

    return solution[index, :]


def get_reference_nodal_response(
    node_id: int,
    _label: str,
    named_selection: str,
    solution_reference: dict,
    ):

    key = (_label, named_selection)
    freq_ref, _, nodal_solution_ref = solution_reference.get(key, (None, None, None))

    if freq_ref is None:
        return None

    if not isinstance(nodal_solution_ref, dict):
        return None

    return nodal_solution_ref.get(node_id)


if __name__ == "__main__":

    load_external_mesh_and_solve(
        "fixed_support",
        "only_gravity",
        )