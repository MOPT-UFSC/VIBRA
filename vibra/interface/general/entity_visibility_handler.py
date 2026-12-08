from collections.abc import Sequence

import numpy as np
from PySide6.QtCore import QObject, Signal

from vibra.engine.analysis_info.analysis_enums import PhysicalDomain
from vibra.engine.model import Model


class EntityVisibilityHandler(QObject):
    changed = Signal()

    def __init__(self, model: Model):
        super().__init__()

        self.model = model
        self.physical_domain: PhysicalDomain = PhysicalDomain.COUPLED

        self._surfaces_to_hide = set()
        self._volumes_to_hide = set()

    def set_model(self, model: Model):
        self.model = model

    def get_visible_nodes(self, domain_nodes: np.ndarray | None = None) -> np.ndarray:
        mesh = self.model.mesh
        if mesh is None:
            return set()

        nodes_counter = np.zeros(len(mesh.nodal_coordinates), dtype=np.int32)
        visible_volumes = self._get_domain_volumes() - self._volumes_to_hide

        for volume_id in visible_volumes:
            nodes = mesh.get_nodes_from_volume(volume_id)
            if (domain_nodes is None) or np.isin(nodes, domain_nodes).all():
                nodes_counter[nodes] += 1

        for surface_id in self._surfaces_to_hide:
            nodes = mesh.get_nodes_from_surface(surface_id)
            nodes_counter[nodes] -= 1

        return np.where(nodes_counter > 0)[0]

    def get_hidden_nodes(self) -> set[int]:
        mesh = self.model.mesh
        if mesh is None:
            return set()

        all_nodes = mesh.all_node_ids()
        return all_nodes - self.get_visible_nodes()

    def get_visible_surfaces(self) -> set[int]:
        mesh = self.model.mesh
        if mesh is None:
            return set()

        visible_surfaces = set()
        domain_volumes = self._get_domain_volumes()

        for volume, surfaces in mesh.surfaces_from_volume.items():
            if (volume not in self._volumes_to_hide) and (volume in domain_volumes):
                visible_surfaces |= set(surfaces)

        visible_surfaces -= self._surfaces_to_hide
        return visible_surfaces

    def get_hidden_surfaces(self) -> set[int]:
        mesh = self.model.mesh
        if mesh is None:
            return set()

        all_surfaces = mesh.all_surface_ids()
        return all_surfaces - self.get_visible_surfaces()

    def get_hidden_volumes(self) -> set[int]:
        return set(self._volumes_to_hide)

    def are_parts_hidden(self) -> bool:
        return bool(self._surfaces_to_hide or self._volumes_to_hide)

    def get_visible_volumes(self) -> set[int]:
        mesh = self.model.mesh
        if mesh is None:
            return set()

        all_volumes = mesh.all_volume_ids()
        return all_volumes - self.get_hidden_volumes()

    def hide_surfaces(self, surfaces: Sequence[int]):
        self._surfaces_to_hide |= set(surfaces)
        if surfaces:
            self.changed.emit()

    def hide_volumes(self, volumes: Sequence[int]):
        self._volumes_to_hide |= set(volumes)
        if volumes:
            self.changed.emit()

    def has_hidden_entity(self) -> bool:
        if self._surfaces_to_hide:
            return True

        if self._volumes_to_hide:
            return True

        if self.physical_domain in [PhysicalDomain.ACOUSTIC, PhysicalDomain.STRUCTURAL]:
            return True

        return False

    def unhide_all(self):
        # This is only to avoid unnecessary callbacks
        if not any((self._surfaces_to_hide, self._volumes_to_hide)):
            return

        self._surfaces_to_hide.clear()
        self._volumes_to_hide.clear()
        self.changed.emit()

    def _get_domain_volumes(self) -> set[int]:
        mesh = self.model.mesh
        if mesh is None:
            return set()

        properties = self.model.properties

        match self.physical_domain:
            case PhysicalDomain.ACOUSTIC:
                property = "fluid"
            case PhysicalDomain.STRUCTURAL:
                property = "material"
            case _:
                return mesh.all_volume_ids()

        return {
            volume_id for volume_id in mesh.all_volume_ids() 
            if properties._get_property(property, volume=volume_id) is not None
        }  # fmt: skip
