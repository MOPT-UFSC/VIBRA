
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from vibra.engine.model import Model

from collections import defaultdict
from dataclasses import dataclass
from functools import cache
from time import perf_counter

import numpy as np

from vibra.engine.properties.fluid import Fluid
from vibra.engine.properties.material import Material
from vibra.errors import InvalidDomainError


@dataclass
class GroupData:
    group_label: str
    entity_type: str
    entities_id: list[int]

    def as_dict(self):
        return {
            "group_label": self.group_label,
            "entity_type": self.entity_type,
            "entities_id": self.entities_id,
        }


class ModelDomainsProcessor:
    def __init__(self, model: "Model"):

        self.model = model

        # use this attribute to control when logs are printed to the terminal
        self.auxiliar_logs = True

        self.reset()

    def reset(self):
        self.volumes_of_domain = defaultdict(list)
        self.surfaces_of_domain = {}
        self.lines_of_domain = {}
        self.points_of_domain = {}
        self.fluid_structure_interfaces = {}

        self.nodes_of_domain = {}
        self.elements_of_domain = {}

        self.structural_dofs_offset = 0
        self.acoustic_dofs_offset = 0

        self.acoustic_dofs_indices = None
        self.structural_dofs_indices = None

    @property
    def mesh(self):
        return self.model.mesh

    @property
    def properties(self):
        return self.model.properties

    def get_undefined_domains(self) -> set[int]:
        """
        This method returns the set of undefined domains.
        """
        all_volume_ids = self.model.mesh.all_volume_ids()
        acoustic_domains = self.model.volumes_of_domain.get("acoustic", [])
        structural_domains = self.model.volumes_of_domain.get("structural", [])
        return all_volume_ids ^ set(acoustic_domains) ^ set(structural_domains)

    def map_model_domains(self):
        """
        This method maps all entities of each domain.
        """

        self.volumes_of_domain.clear()
        self.surfaces_of_domain.clear()
        self.lines_of_domain.clear()
        self.points_of_domain.clear()

        for vol_id in self.mesh.all_volume_ids():
            fluid = self.properties._get_property("fluid", volume=vol_id)
            if isinstance(fluid, Fluid):
                self.volumes_of_domain["acoustic"].append(int(vol_id))

            material = self.properties._get_property("material", volume=vol_id)
            if isinstance(material, Material):
                self.volumes_of_domain["structural"].append(int(vol_id))

            if fluid is None and material is None:
                self.volumes_of_domain["undefined"].append(int(vol_id))

        acoustic_domains = self.volumes_of_domain.get("acoustic", [])
        structural_domains = self.volumes_of_domain.get("structural", [])
        self.volumes_of_domain["ambiguos"] = list(set(acoustic_domains) & set(structural_domains))

        for domain in ["acoustic", "structural"]:
            surfaces_of_domain = set()
            lines_of_domain = set()
            points_of_domain = set()

            for vol_id in self.volumes_of_domain.get(domain, []):
                surface_ids = self.mesh.surfaces_from_volume.get(vol_id, [])
                surfaces_of_domain |= set(surface_ids)

                for surf_id in surface_ids:
                    line_ids = self.mesh.lines_from_surface.get(surf_id, [])
                    lines_of_domain |= set(line_ids)

                    for line_id in line_ids:
                        point_ids = self.mesh.points_from_line.get(line_id, [])
                        points_of_domain |= set(point_ids)

            self.surfaces_of_domain[domain] = sorted(surfaces_of_domain)
            self.lines_of_domain[domain] = sorted(lines_of_domain)
            self.points_of_domain[domain] = sorted(points_of_domain)

    def map_fluid_structure_interfaces(self):
        """
        This method maps the fluid-structure interfaces.
        """

        acoustic_volumes = self.volumes_of_domain.get("acoustic", [])
        structural_volumes = self.volumes_of_domain.get("structural", [])

        self.fluid_structure_interfaces.clear()
        for surface_id, vol_ids in self.mesh.volumes_from_surface.items():
            if len(vol_ids) == 1:
                continue

            vol_a, vol_b = vol_ids
            if vol_a in acoustic_volumes and vol_b in structural_volumes:
                if vol_a in structural_volumes:
                    if self.auxiliar_logs:
                        print(f"The volume (a) {vol_a} touching the surface {surface_id} has multiple domains")
                    continue

                fluid_volume = vol_a
                structure_volume = vol_b

            elif vol_b in acoustic_volumes and vol_a in structural_volumes:
                if vol_b in structural_volumes:
                    if self.auxiliar_logs:
                        print(f"The volume (b) {vol_a} touching the surface {surface_id} has multiple domains")
                    continue

                fluid_volume = vol_b
                structure_volume = vol_a

            else:
                continue

            self.fluid_structure_interfaces[surface_id] = {
                "fluid_volume" : fluid_volume,
                "structure_volume" : structure_volume,
                }

    def map_nodes_and_elements_by_domain(self):
        """
        This method groups the nodes and elements for acoustic and structural domains.
        """
        self.nodes_of_domain.clear()
        self.elements_of_domain.clear()
        for domain, vol_ids in self.volumes_of_domain.items():
            rows = np.isin(self.mesh.solids_connectivity[:, 1], vol_ids)
            self.nodes_of_domain[domain] = np.unique(self.mesh.solids_connectivity[rows, 4:])
            self.elements_of_domain[domain] = np.unique(self.mesh.solids_connectivity[rows, 0])

    def process_nodes_mappings_by_domain(self):
        """
        This method maps the nodes of each domain to a continuous list of indices.
        """

        acoustic_nodes: np.ndarray = self.nodes_of_domain.get("acoustic", [])
        structural_nodes: np.ndarray = self.nodes_of_domain.get("structural", [])

        # the total number of nodes (per domain)
        self.number_acoustic_nodes = len(acoustic_nodes)
        self.number_structural_nodes = len(structural_nodes)

        # the total number of nodes
        total_nodes = len(self.mesh.nodal_coordinates)

        # map the nodes of each domain sequentially
        self.structural_nodes_mapping = np.full(total_nodes, -1, dtype=int)
        self.acoustic_nodes_mapping = np.full(total_nodes, -1, dtype=int)

        for index, node_id in enumerate(acoustic_nodes):
            self.acoustic_nodes_mapping[node_id] = index

        for index, node_id in enumerate(structural_nodes):
            self.structural_nodes_mapping[node_id] = index

        if self.auxiliar_logs:
            print()
            print(f"Number of acoustic nodes: {self.number_acoustic_nodes}")
            print(f"Number of structural nodes: {self.number_structural_nodes}")

    def process_element_mappings_by_domain(self):
        """
        This method maps the elements of each domain to a continuous list of indices.
        """

        acoustic_elements: np.ndarray = self.elements_of_domain.get("acoustic", [])
        structural_elements: np.ndarray = self.elements_of_domain.get("structural", [])

        # the total number of elements (per domain)
        self.number_3d_acoustic_elements = len(acoustic_elements)
        self.number_3d_structural_elements = len(structural_elements)

        # the total number of elements
        total_elements = len(self.mesh.solids_connectivity)

        # map the elements of each domain sequentially
        self.structural_elements_mapping = np.full(total_elements, -1, dtype=int)
        self.acoustic_elements_mapping = np.full(total_elements, -1, dtype=int)

        for index, element_id in enumerate(acoustic_elements):
            self.acoustic_elements_mapping[element_id] = index

        for index, element_id in enumerate(structural_elements):
            self.structural_elements_mapping[element_id] = index

        if self.auxiliar_logs:
            print(f"Number of acoustic elements: {self.number_3d_acoustic_elements}")
            print(f"Number of structural elements: {self.number_3d_structural_elements}")

    def process_dof_by_domain(self):
        """
        This method processes the DOFs indices arrays of each domain.
        """

        if self.model.acoustic_element_3d is None:
            self.model.set_acoustic_elements()

        if self.model.structural_element_3d is None:
            self.model.set_structural_elements()

        # number of dof per node for each domain
        dof_act = self.model.acoustic_element_3d.dof_per_node
        dof_str = self.model.structural_element_3d.dof_per_node

        self.total_act_dofs = dof_act * self.number_acoustic_nodes
        self.total_str_dofs = dof_str * self.number_structural_nodes
        self.total_dof = self.total_act_dofs + self.total_str_dofs

        # define the dof shifts for each domain
        self.structural_dofs_offset = 0
        self.acoustic_dofs_offset = self.total_str_dofs

        # process the structural dofs (continuous nodes sequence + dofs shift)
        nodes_str_seq = np.arange(self.number_structural_nodes, dtype=int).reshape(-1, 1)
        structural_dofs_indices = dof_str * nodes_str_seq + np.arange(dof_str) + self.structural_dofs_offset
        self.structural_dofs_indices = structural_dofs_indices.flatten()

        # process the acoustic dofs (continuous nodes sequence + dofs shift)
        nodes_act_seq = np.arange(self.number_acoustic_nodes, dtype=int).reshape(-1, 1)
        acoustic_dofs_indices = dof_act * nodes_act_seq + np.arange(dof_act) + self.acoustic_dofs_offset
        self.acoustic_dofs_indices = acoustic_dofs_indices.flatten()

        if self.auxiliar_logs:
            print(f"Number of acoustic DOFs: {self.total_act_dofs}")
            print(f"Number of structural DOFs: {self.total_str_dofs}")
            print(f"Total number of DOFs: {self.total_dof}")

        # TODO: to be removed after validation has been done
        # data = np.array([self.acoustic_nodes_mapping, self.structural_nodes_mapping]).T
        # np.savetxt("nodes_mappings.dat", data, delimiter=",", fmt="%i")

        # all_indices = np.arange(self.total_dof, dtype=int)
        # all_indices_conc = np.sort(np.append(self.structural_dofs_indices, self.acoustic_dofs_indices))
        # data = np.array([all_indices, all_indices_conc], dtype=int).T
        # np.savetxt("dof_indices.dat", data, delimiter=",", fmt="%i")
        # print(np.allclose(all_indices, all_indices_conc))

        # mask = np.isin(all_indices, str_dof_indices, invert=True)
        # act_dof_indices = all_indices[mask]

        # print(total_dof, str_dof_indices.size, act_dof_indices.size)

        # return total_dof, str_dof_indices, act_dof_indices

    def get_dofs_offset(self, domain: str) -> int:
        """
        This method returns, for a specific domain, the dofs shift.
        
        Parameter
        ---------
        domain: str
            The domain label (acoustic or structural)
        
        Return
        ------
        dofs_offset: int
            An integer representing the DOFs offset.

        """
        if domain == "acoustic":
            dofs_offset = self.acoustic_dofs_offset
        elif domain == "structural":
            dofs_offset = self.structural_dofs_offset
        else:
            raise InvalidDomainError(f"The domains {domain} is not supported.")

        return dofs_offset

    def update_domains_mappings(self):
        t0 = perf_counter()
        self.map_model_domains()
        dt1 = perf_counter() - t0

        t0 = perf_counter()
        self.map_fluid_structure_interfaces()
        dt2 = perf_counter() - t0

        t0 = perf_counter()
        self.map_nodes_and_elements_by_domain()
        dt3 = perf_counter() - t0

        t0 = perf_counter()
        self.process_nodes_mappings_by_domain()
        dt4 = perf_counter() - t0

        t0 = perf_counter()
        self.process_element_mappings_by_domain()
        dt5 = perf_counter() - t0

        t0 = perf_counter()
        self.process_dof_by_domain()
        dt6 = perf_counter() - t0

        if self.auxiliar_logs:
            print()
            print(f"Elapsed time to 'map_model_domains': {dt1 : .6f} s")
            print(f"Elapsed time to 'map_fluid_structure_interfaces': {dt2 : .6f} s")
            print(f"Elapsed time to 'map_nodes_and_elements_by_domain': {dt3 : .6f} s")
            print(f"Elapsed time to 'process_nodes_mappings_by_domain': {dt4 : .6f} s")
            print(f"Elapsed time to 'process_element_mappings_by_domain': {dt5 : .6f} s")
            print(f"Elapsed time to 'process_dof_by_domain': {dt6 : .6f} s")

    @cache
    def get_entities_mapping(self, volume_ids: tuple[int]) -> dict:
        """
        This method groups all entities related to the volume_ids.

        Parameter
        ---------
        volume_ids: tuple
            A tuple with the volume IDs.

        Return
        ------
        entities_mapping: dict
            A dictionary mapping each entity type to its corresponding 
            index list.
        """
        entities_mapping = {}
        aux_map = defaultdict(list)
        aux_map["volume"].extend(volume_ids)

        for vol_id in volume_ids:
            surfaces = self.mesh.surfaces_from_volume.get(vol_id)
            aux_map["surface"].extend(surfaces)

            for surf_id in surfaces:
                lines = self.mesh.lines_from_surface.get(surf_id)
                aux_map["line"].extend(lines)

                for line_id in lines:
                    points = self.mesh.points_from_line.get(line_id)
                    aux_map["point"].extend(points)

        for key, values in aux_map.items():
            entities_mapping[key] = np.unique(values)

        return entities_mapping
        
    def is_there_a_property_assigned_to_a_domain(self, domain: str, volume_ids: list[int]):
        """
        This method checks whether a valid property assigned to a domain 
        exists, returning `True` if it does and `False` otherwise.

        Parameter
        ---------
        domain: str
            The domain label (acoustic or structural)
        """

        if domain == "structural":
            properties = self.properties.structural_labels

        elif domain == "acoustic":
            properties = self.properties.acoustic_labels

        else:
            return False

        nodes_included = False
        entities_maping = self.get_entities_mapping(tuple(volume_ids))

        for entity_name, prop_name, tags, _ in self.properties.iterate_properties():
            if prop_name not in properties:
                continue

            if entity_name == "node" and not nodes_included:
                mask = np.isin(self.mesh.solids_connectivity[:, 1], volume_ids)
                entities_maping["node"] = np.unique(self.mesh.solids_connectivity[mask, 4:])
                nodes_included = True

            if tags in entities_maping.get(entity_name, []):
                return True

        return False

    def get_properties_assigned_to_a_domain(self, domain: str, volume_ids: list[int]):
        """
        This method returns a list with the properties
        assigned to a domain.

        Parameter
        ---------
        domain: str
            The domain label (acoustic or structural)
        """

        if domain == "structural":
            properties = self.properties.structural_labels

        elif domain == "acoustic":
            properties = self.properties.acoustic_labels

        else:
            return False

        nodes_included = False
        existing_properties = []
        entities_maping = self.get_entities_mapping(tuple(volume_ids))

        for entity_name, prop_name, tag, _ in self.properties.iterate_properties():
            if prop_name not in properties:
                continue

            if entity_name == "node" and not nodes_included:
                mask = np.isin(self.mesh.solids_connectivity[:, 1], volume_ids)
                entities_maping["node"] = np.unique(self.mesh.solids_connectivity[mask, 4:])
                nodes_included = True

            if tag not in entities_maping.get(entity_name, []):
                continue

            if prop_name in existing_properties:
                continue

            existing_properties.append((prop_name, entity_name, tag))

        return existing_properties