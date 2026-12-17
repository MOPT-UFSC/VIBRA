from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from itertools import chain

import numpy as np
import xxhash
from molde import Color
from vtkmodules.util.numpy_support import numpy_to_vtk, vtk_to_numpy
from vtkmodules.vtkCommonCore import vtkDataArray, vtkMath, vtkPoints, vtkUnsignedCharArray
from vtkmodules.vtkCommonDataModel import (
    VTK_HEXAHEDRON,
    VTK_QUADRATIC_HEXAHEDRON,
    VTK_QUADRATIC_TETRA,
    VTK_TETRA,
    vtkCellArray,
    vtkPlane,
    vtkPolyData,
    vtkUnstructuredGrid,
)
from vtkmodules.vtkFiltersCore import vtkCutter
from vtkmodules.vtkRenderingCore import (
    vtkActor,
    vtkAreaPicker,
    vtkDataSetMapper,
    vtkHardwarePicker,
    vtkPolyDataMapper,
    vtkPropAssembly,
    vtkRenderer,
)

from vibra.engine.mesher.mesh import Mesh
from vibra.engine.model import Model
from vibra.interface.general.entity_visibility_handler import EntityVisibilityHandler
from vibra.utils.interface_utils import SectionPlane
from vibra.utils.math_functions import inside_plane
from vibra.utils.vtk_utils import create_cells, linearize_2d_cells, linearize_3d_cells, triangulate_2d_cells


@dataclass
class MeshCachedInfo:
    mesh_id: int = 0
    node_colors_hash: str = ""
    edge_colors_hash: str = ""
    face_colors_hash: str = ""
    volume_colors_hash: str = ""
    section_plane_hash: int = 0
    section_plane_mode: SectionPlane.SectionMode = SectionPlane.SectionMode.DISABLED

    @classmethod
    def array_hash(cls, array: np.ndarray | vtkDataArray) -> str:
        ndarray = vtk_to_numpy(array) if isinstance(array, vtkDataArray) else array
        hasher = xxhash.xxh128()
        hasher.update(ndarray)
        return hasher.hexdigest()


@dataclass
class PickedMesh:
    picked_nodes: set[int] = field(default_factory=set)
    picked_faces: set[int] = field(default_factory=set)
    picked_solids: set[int] = field(default_factory=set)

    def clear(self):
        self.picked_nodes.clear()
        self.picked_faces.clear()
        self.picked_solids.clear()


class MeshActor(vtkPropAssembly):
    def __init__(self, model: Model | None):
        super().__init__()

        self.model = model
        self.section_plane: SectionPlane | None = None
        self.entity_visibility_handler: EntityVisibilityHandler | None = None
        self.cached_info = MeshCachedInfo()

        self._create_variables()
        self._configure_actors_parameters()

    @property
    def mesh(self) -> Mesh | None:
        if self.model is None:
            return

        return self.model.mesh

    def update(self):
        if self.mesh is None:
            self.clear_data()
            return

        if not self._is_cutting():
            self.build_mesh_without_section_plane()
        else:
            self.build_mesh_with_section_plane()

        self._ignore_bounds_of_empty_parts()
        self.update_caches()

    def clear_data(self):
        self.cached_info = MeshCachedInfo()

        self.node_data.SetVerts(vtkCellArray())
        self.node_colors.SetNumberOfTuples(0)
        self.node_colors.Modified()

        self.surface_data.SetPolys(vtkCellArray())
        self.surface_colors.SetNumberOfTuples(0)
        self.surface_colors.Modified()

        self.volume_data.SetPoints(self.points)
        self.volume_data.SetCells(vtkUnsignedCharArray(), vtkCellArray())
        self.volume_colors.SetNumberOfTuples(0)
        self.volume_colors.Modified()

        self._node_ids = np.array([], dtype=int)
        self._face_ids = np.array([], dtype=int)
        self._solid_ids = np.array([], dtype=int)
        self._surface_ids = np.array([], dtype=int)
        self._volume_ids = np.array([], dtype=int)

    def _create_variables(self):
        self.hardware_picker = vtkHardwarePicker()
        self.hardware_picker.SetPixelTolerance(0)
        self.hardware_picker.SnapToMeshPointOff()
        self.area_picker = vtkAreaPicker()
        self.area_picker.PickFromListOn()

        self.points = vtkPoints()
        self._masked_nodes = np.array([], dtype=int)

        self.node_colors = vtkUnsignedCharArray()
        self.node_data = vtkPolyData()
        self.node_mapper = vtkPolyDataMapper()
        self.node_actor = vtkActor()
        self._node_ids = np.array([], dtype=int)

        self.edge_colors = vtkUnsignedCharArray()
        self.edge_data = vtkPolyData()
        self.edge_mapper = vtkPolyDataMapper()
        self.edge_actor = vtkActor()
        self._edge_ids = np.array([], dtype=int)
        self._edge_dimension = np.array([], dtype=int)

        self.surface_colors = vtkUnsignedCharArray()
        self.surface_data = vtkPolyData()
        self.surface_mapper = vtkPolyDataMapper()
        self.surface_actor = vtkActor()
        self._face_ids = np.array([], dtype=int)
        self._surface_ids = np.array([], dtype=int)

        self.volume_colors = vtkUnsignedCharArray()
        self.volume_data = vtkUnstructuredGrid()
        self.volume_mapper = vtkDataSetMapper()
        self.volume_actor = vtkActor()
        self._solid_ids = np.array([], dtype=int)
        self._volume_ids = np.array([], dtype=int)

        self.section_cutter = vtkCutter()
        self.section_colors = vtkUnsignedCharArray()
        self.section_data = vtkPolyData()
        self.section_mapper = vtkPolyDataMapper()
        self.section_actor = vtkActor()

        self.ghost_data = vtkPolyData()
        self.ghost_mapper = vtkPolyDataMapper()
        self.ghost_actor = vtkActor()

    def _configure_actors_parameters(self):
        self.node_colors.SetName("color")
        self.node_colors.SetNumberOfComponents(3)
        self.node_data.SetPoints(self.points)
        self.node_data.GetCellData().SetScalars(self.node_colors)
        self.node_mapper.SetInputData(self.node_data)
        self.node_mapper.StaticOn()
        self.node_actor.SetMapper(self.node_mapper)
        self.node_actor.GetProperty().SetPointSize(10)
        self.node_actor.GetProperty().RenderPointsAsSpheresOn()
        self.node_actor.GetProperty().LightingOff()
        self.AddPart(self.node_actor)

        self.edge_colors.SetName("color")
        self.edge_colors.SetNumberOfComponents(4)
        self.edge_data.SetPoints(self.points)
        self.edge_data.GetCellData().SetScalars(self.edge_colors)
        self.edge_mapper.SetInputData(self.edge_data)
        self.edge_mapper.StaticOn()
        self.edge_actor.SetMapper(self.edge_mapper)
        self.edge_actor.GetProperty().SetRepresentationToWireframe()
        self.edge_actor.GetProperty().SetLineWidth(7)
        self.edge_actor.GetProperty().SetColor(1, 1, 1)
        self.edge_actor.PickableOff()
        self.AddPart(self.edge_actor)

        self.surface_colors.SetName("color")
        self.surface_colors.SetNumberOfComponents(4)
        self.surface_data.SetPoints(self.points)
        self.surface_data.GetCellData().SetScalars(self.surface_colors)
        self.surface_mapper.SetInputData(self.surface_data)
        self.surface_mapper.StaticOn()
        self.surface_actor.SetForceOpaque(True)
        self.surface_actor.SetMapper(self.surface_mapper)
        self.AddPart(self.surface_actor)

        self.volume_colors.SetName("color")
        self.volume_colors.SetNumberOfComponents(4)
        self.volume_data.SetPoints(self.points)
        _ = self.volume_data.GetCellData().SetScalars(self.volume_colors)
        self.volume_mapper.SetInputData(self.volume_data)
        self.volume_mapper.StaticOn()
        self.volume_actor.GetShaderProperty().AddFragmentShaderReplacement(
            "//VTK::Light::Impl",
            True,
            "if (opacity < 1) { discard; }\n//VTK::Light::Impl",
            False,
        )
        self.volume_actor.SetForceOpaque(True)
        self.volume_actor.SetMapper(self.volume_mapper)
        self.AddPart(self.volume_actor)

        self.section_cutter.SetInputData(self.volume_data)
        self.section_mapper.SetInputConnection(self.section_cutter.GetOutputPort())
        self.section_mapper.InterpolateScalarsBeforeMappingOn()
        self.section_actor.SetForceOpaque(True)
        self.section_actor.SetMapper(self.section_mapper)
        self.AddPart(self.section_actor)

        self.ghost_data.SetPoints(self.points)
        self.ghost_mapper.StaticOn()
        self.ghost_mapper.SetResolveCoincidentTopologyToPolygonOffset()
        self.ghost_mapper.SetRelativeCoincidentTopologyPolygonOffsetParameters(1.1, 0)
        self.ghost_mapper.SetInputData(self.ghost_data)
        self.ghost_actor.SetMapper(self.ghost_mapper)
        self.ghost_actor.GetProperty().SetOpacity(0.03)
        self.ghost_actor.GetProperty().LightingOff()
        self.ghost_actor.PickableOff()
        self.ghost_mapper.ScalarVisibilityOff()
        self.ghost_mapper.StaticOn()
        self.AddPart(self.ghost_actor)

    def build_mesh_without_section_plane(self):
        assert self.mesh is not None
        assert self.mesh.nodal_coordinates is not None
        assert self.mesh.faces_connectivity is not None
        assert self.mesh.solids_connectivity is not None

        if not self._mesh_updated():
            return

        self.points.SetData(numpy_to_vtk(self.mesh.nodal_coordinates[:, 1:].astype(np.float32)))
        self.points.Modified()

        self._node_ids = np.unique(self.mesh.faces_connectivity[:, 4:])
        node_cells = create_cells(self._node_ids)
        self.node_data.SetVerts(node_cells)
        self.node_colors.SetNumberOfTuples(len(self._node_ids))
        self.node_colors.Fill(255)
        self.node_mapper.Modified()

        edges_linearized = linearize_2d_cells(self.mesh.faces_connectivity)
        edge_cells = create_cells(edges_linearized[:, 4:])
        self.edge_data.SetLines(edge_cells)
        self.edge_colors.SetNumberOfTuples(len(edges_linearized))
        self.edge_colors.Fill(255)
        self._edge_ids = edges_linearized[:, 1].ravel()
        self._edge_dimension = np.full_like(self._edge_ids, 2).ravel()

        faces_triangulated = triangulate_2d_cells(self.mesh.faces_connectivity)
        face_cells = create_cells(faces_triangulated[:, 4:])
        self.surface_data.SetPolys(face_cells)
        self.ghost_data.SetPolys(face_cells)
        self.surface_colors.SetNumberOfTuples(len(faces_triangulated))
        self.surface_colors.Fill(255)
        self.surface_mapper.Modified()
        self._face_ids = faces_triangulated[:, 0].ravel()
        self._surface_ids = faces_triangulated[:, 1].ravel()

        self.volume_data.SetPoints(self.points)
        self.volume_data.SetCells(vtkUnsignedCharArray(), vtkCellArray())
        self.volume_colors.SetNumberOfTuples(0)
        self.volume_colors.Modified()
        self._solid_ids = np.array([], dtype=int)
        self._volume_ids = np.array([], dtype=int)

    def build_mesh_with_section_plane(self):
        assert self.mesh is not None
        assert self.mesh.nodal_coordinates is not None
        assert self.mesh.faces_connectivity is not None
        assert self.mesh.solids_connectivity is not None
        assert self.section_plane is not None

        if not self._mesh_updated():
            return

        self.points.SetData(numpy_to_vtk(self.mesh.nodal_coordinates[:, 1:].astype(np.float32)))
        self.points.Modified()

        faces_connectivity = self.mesh.faces_connectivity[:, 4:]
        solids_connectivity = self.mesh.solids_connectivity[:, 4:]
        self._masked_nodes = self._find_masked_nodes()
        visible_nodes_per_solid = self._masked_nodes[solids_connectivity].sum(axis=1, dtype=np.int8)
        solids_in_middle_mask = (0 < visible_nodes_per_solid) & (visible_nodes_per_solid < solids_connectivity.shape[1])
        faces_before_plane_mask = self._masked_nodes[faces_connectivity].all(axis=1)
        solids_in_middle = self.mesh.solids_connectivity[solids_in_middle_mask]
        faces_before_plane = self.mesh.faces_connectivity[faces_before_plane_mask]

        node_indexes = np.unique(np.concatenate((solids_in_middle[:, 4:].ravel(), faces_before_plane[:, 4:].ravel())))
        node_cells = create_cells(node_indexes)
        self.node_data.SetVerts(node_cells)
        self.node_colors.SetNumberOfTuples(len(node_indexes))
        self.node_colors.Fill(255)
        self.node_mapper.Modified()
        self._node_ids = node_indexes

        edges_2d = linearize_2d_cells(faces_before_plane)
        edges_3d = linearize_3d_cells(solids_in_middle)
        edges_linearized = np.vstack((edges_2d, edges_3d))
        cells = create_cells(edges_linearized[:, 4:])
        self.edge_data.SetLines(cells)
        self.edge_colors.SetNumberOfTuples(len(edges_linearized))
        self.edge_colors.Fill(255)
        self._edge_ids = edges_linearized[:, 1].ravel()
        self._edge_dimension = np.concatenate((
            np.full(len(edges_2d), 2),
            np.full(len(edges_3d), 3),
        )).ravel()  # fmt: skip

        faces_triangulated = triangulate_2d_cells(faces_before_plane)
        face_cells = create_cells(faces_triangulated[:, 4:])
        self.surface_data.SetPolys(face_cells)
        self.surface_colors.SetNumberOfTuples(len(faces_triangulated))
        self.surface_mapper.Modified()
        self.surface_colors.Fill(255)
        self._face_ids = faces_triangulated[:, 0].ravel()
        self._surface_ids = faces_triangulated[:, 1].ravel()

        cell, order = self._get_3d_cell_and_order(solids_in_middle[:, 4:].shape[1])
        solid_cells = create_cells(solids_in_middle[:, order][:, 4:])
        self.volume_data.SetCells(cell, solid_cells)
        self.volume_colors.SetNumberOfTuples(len(solids_in_middle))
        self.volume_mapper.Modified()
        self.volume_colors.Fill(255)
        self._solid_ids = solids_in_middle[:, 0].ravel()
        self._volume_ids = solids_in_middle[:, 1].ravel()

        plane = vtkPlane()
        plane.SetOrigin(self.section_plane.origin)
        plane.SetNormal(self.section_plane.get_normal())
        self.section_cutter.SetCutFunction(plane)

    def update_caches(self):
        node_colors_hash = MeshCachedInfo.array_hash(self.node_colors)
        if node_colors_hash != self.cached_info.node_colors_hash:
            self.cached_info.node_colors_hash = node_colors_hash
            self.node_colors.Modified()

        edge_colors_hash = MeshCachedInfo.array_hash(self.edge_colors)
        if edge_colors_hash != self.cached_info.edge_colors_hash:
            self.cached_info.edge_colors_hash = edge_colors_hash
            self.edge_colors.Modified()

        surface_colors_hash = MeshCachedInfo.array_hash(self.surface_colors)
        if surface_colors_hash != self.cached_info.face_colors_hash:
            self.cached_info.face_colors_hash = surface_colors_hash
            self.surface_colors.Modified()

        section_colors_hash = MeshCachedInfo.array_hash(self.volume_colors)
        if section_colors_hash != self.cached_info.volume_colors_hash:
            self.cached_info.volume_colors_hash = section_colors_hash
            self.volume_colors.Modified()

        mesh_id = id(self.mesh)
        if mesh_id != self.cached_info.mesh_id:
            self.cached_info.mesh_id = mesh_id
            # Don't need to modify anything, but might in the future

        if (self.section_plane is not None) and (self.section_plane.mode != SectionPlane.SectionMode.CUTTING):
            section_plane_hash = int(self.section_plane.mode)
        else:
            section_plane_hash = hash(self.section_plane)

        if section_plane_hash != self.cached_info.section_plane_hash:
            self.cached_info.section_plane_hash = section_plane_hash

    def pick(self, x: int, y: int, renderer: vtkRenderer) -> PickedMesh:
        self.hardware_picker.Pick(x, y, 0, renderer)
        cell_id = self.hardware_picker.GetCellId()

        match self.hardware_picker.GetActor():
            case self.volume_actor:
                ids = self._solid_ids
                if 0 <= cell_id < len(ids):
                    return PickedMesh(picked_solids={ids[cell_id]})

            case self.surface_actor:
                ids = self._face_ids
                if 0 <= cell_id < len(ids):
                    return PickedMesh(picked_faces={ids[cell_id]})

            case self.node_actor:
                ids = self._node_ids
                if 0 <= cell_id < len(ids):
                    return PickedMesh(picked_nodes={ids[cell_id]})
            case _:
                ...

        return PickedMesh()

    def area_pick(self, x0: int, y0: int, x1: int, y1: int, renderer: vtkRenderer) -> PickedMesh:
        assert self.mesh is not None
        assert self.mesh.nodal_coordinates is not None
        assert self.mesh.faces_connectivity is not None
        assert self.mesh.solids_connectivity is not None

        coordinates = self.mesh.nodal_coordinates[:, 1:]
        faces_coordinates = self.mesh.faces_connectivity[:, 4:]
        solid_coordinates = self.mesh.solids_connectivity[:, 4:]

        if not self._is_cutting():
            nodes_mask = np.ones(len(coordinates), dtype=bool)
        else:
            nodes_mask = self._masked_nodes.copy()
            visible_node_ids = self._node_ids
            visible_nodes_mask = np.isin(self.mesh.nodal_coordinates[:, 0], visible_node_ids)
            nodes_mask[visible_nodes_mask] = True

        self.area_picker.AreaPick(x0, y0, x1, y1, renderer)
        frustum = self.area_picker.GetFrustum()

        for i in range(frustum.GetNumberOfPlanes()):
            plane = frustum.GetPlane(i)
            nodes_mask &= inside_plane(
                coordinates,
                plane.GetOrigin(),
                [-i for i in plane.GetNormal()],
            ).ravel()

        faces_mask = nodes_mask[faces_coordinates].any(axis=1)
        solids_mask = nodes_mask[solid_coordinates].any(axis=1)

        return PickedMesh(
            picked_nodes=set(self.mesh.nodal_coordinates[nodes_mask, 0].astype(int)),
            picked_faces=set(self.mesh.faces_connectivity[faces_mask, 0]),
            picked_solids=set(self.mesh.solids_connectivity[solids_mask, 0]),
        )

    def set_node_color(self, color: Color):
        vtk_to_numpy(self.node_colors)[:, :3] = color.to_rgb()

    def set_edge_color(self, color: Color):
        vtk_to_numpy(self.edge_colors)[:, :3] = color.to_rgb()

    def set_surface_color(self, color: Color):
        vtk_to_numpy(self.surface_colors)[:, :3] = color.to_rgb()

    def set_volume_color(self, color: Color):
        vtk_to_numpy(self.volume_colors)[:, :3] = color.to_rgb()

    def set_nodes_size(self, size: int):
        self.node_actor.GetProperty().SetPointSize(size)

    def set_edge_thickness(self, thickness: int):
        self.edge_actor.GetProperty().SetLineWidth(thickness)

    def paint_nodes(self, color: Color, nodes: Iterable[int]):
        if self.mesh is None:
            return

        nodes = list(nodes)
        if not nodes:
            return

        node_ids = self._node_ids
        node_colors = vtk_to_numpy(self.node_colors)

        paint_position_mask = np.isin(node_ids, nodes)
        node_colors[paint_position_mask, :3] = color.to_rgb()

    def paint_face_elements(self, color: Color, face_elements: Iterable[int]):
        if self.mesh is None:
            return

        face_elements = list(face_elements)
        if not face_elements:
            return

        surface_ids = self._face_ids
        surface_colors = vtk_to_numpy(self.surface_colors)
        paint_position_mask = np.isin(surface_ids, face_elements)
        surface_colors[paint_position_mask, :3] = color.to_rgb()

    def paint_solid_elements(self, color: Color, solid_elements: Iterable[int]):
        if self.mesh is None:
            return

        assert self.mesh.faces_connectivity is not None
        assert self.mesh.solids_connectivity is not None
        assert self.mesh.nodal_coordinates is not None

        solid_elements = list(solid_elements)
        if not solid_elements:
            return

        section_ids = self._solid_ids
        section_colors = vtk_to_numpy(self.volume_colors)
        paint_position_mask = np.isin(section_ids, solid_elements)
        section_colors[paint_position_mask, :3] = color.to_rgb()

    def paint_surfaces(self, color: Color, surfaces: Iterable[int]):
        if self.mesh is None:
            return

        surfaces = list(surfaces)
        if not surfaces:
            return

        surface_ids = self._surface_ids
        surface_colors = vtk_to_numpy(self.surface_colors)
        paint_position_mask = np.isin(surface_ids, surfaces)
        surface_colors[paint_position_mask, :3] = color.to_rgb()

    def paint_volumes(self, color: Color, volumes: Iterable[int]):
        if self.mesh is None:
            return

        volumes = list(volumes)
        if not volumes:
            return

        surface_groups = [self.mesh.surfaces_from_volume[v] for v in volumes if (v in self.mesh.surfaces_from_volume)]
        surfaces = list(chain.from_iterable(surface_groups))
        self.paint_surfaces(color, surfaces)

        if not self._is_cutting():
            return

        volume_ids = self._volume_ids
        section_colors = vtk_to_numpy(self.volume_colors)

        paint_position_mask = np.isin(volume_ids, volumes)
        section_colors[paint_position_mask, :3] = color.to_rgb()

    def paint_volumes_batched(self, color_to_volumes: dict[Color, list[int]]):
        if self.mesh is None:
            return

        if not color_to_volumes:
            return

        surface_ids = self._surface_ids
        surface_colors = vtk_to_numpy(self.surface_colors)

        volume_ids = self._volume_ids
        section_colors = vtk_to_numpy(self.volume_colors)

        size = surface_ids.max() + 1 if (surface_ids.size > 0) else 0
        surfaces_lut = np.ones((size, 3), dtype=np.uint8)

        size = volume_ids.max() + 1 if (volume_ids.size > 0) else 0
        section_lut = np.ones((size, 3), dtype=np.uint8)

        for color, volumes in color_to_volumes.items():
            volumes = np.asarray(volumes)
            valid = (volumes >= 0) & (volumes < len(section_lut))
            section_lut[volumes[valid]] = color.to_rgb()

            for volume in volumes:
                surfaces = np.asarray(self.mesh.surfaces_from_volume.get(volume, []))
                valid = (surfaces >= 0) & (surfaces < len(surfaces_lut))
                surfaces_lut[surfaces[valid]] = color.to_rgb()

        np.take(surfaces_lut, surface_ids, axis=0, out=surface_colors[:, :3])
        np.take(section_lut, volume_ids, axis=0, out=section_colors[:, :3])

    def set_nodes_visibility(self, visible: bool):
        self.node_actor.SetVisibility(visible)

    def set_edges_visibility(self, visible: bool):
        self.edge_actor.SetVisibility(visible)

    def set_surfaces_visibility(self, visible: bool):
        self.surface_actor.SetVisibility(visible)

    def set_solids_visibility(self, visible: bool):
        self.volume_actor.SetVisibility(visible)

    def set_section_visibility(self, visible: bool):
        self.section_actor.SetVisibility(visible)

    def set_ghost_visibility(self, visible: bool):
        self.ghost_actor.SetVisibility(visible)

    def hide_nodes(self, nodes: Sequence[int] | None = None):
        if nodes is None:
            vtk_to_numpy(self.node_colors)[:, 3] = 0
        else:
            self._set_node_cells_visibility(nodes, visible=False)

    def show_nodes(self, nodes: Sequence[int] | None = None):
        if nodes is None:
            vtk_to_numpy(self.node_colors)[:, 3] = 255
        else:
            self._set_node_cells_visibility(nodes, visible=True)

    def hide_surfaces(self, surfaces: Sequence[int] | None = None):
        if surfaces is None:
            vtk_to_numpy(self.surface_colors)[:, 3] = 0
            vtk_to_numpy(self.edge_colors)[(self._edge_dimension == 2), 3] = 0
        else:
            self._set_surface_cells_visibility(surfaces, visible=False)

    def hide_volumes(self, volumes: Sequence[int] | None = None):
        if volumes is None:
            vtk_to_numpy(self.volume_colors)[:, 3] = 0
            vtk_to_numpy(self.edge_colors)[(self._edge_dimension == 3), 3] = 0
        else:
            self._set_volume_cells_visibility(volumes, visible=False)

    def show_surfaces(self, surfaces: Sequence[int] | None = None):
        if surfaces is None:
            vtk_to_numpy(self.surface_colors)[:, 3] = 255
            vtk_to_numpy(self.edge_colors)[(self._edge_dimension == 2), 3] = 255
        else:
            self._set_surface_cells_visibility(surfaces, visible=True)

    def show_volumes(self, volumes: Sequence[int] | None = None):
        if volumes is None:
            vtk_to_numpy(self.volume_colors)[:, 3] = 255
            vtk_to_numpy(self.edge_colors)[(self._edge_dimension == 3), 3] = 255
        else:
            self._set_volume_cells_visibility(volumes, visible=True)

    def _set_node_cells_visibility(self, nodes: Sequence[int], *, visible: bool):
        if self.mesh is None:
            return

        node_ids = self._node_ids
        node_colors = vtk_to_numpy(self.node_colors)

        alpha = 255 if visible else 0
        mask = np.isin(node_ids, nodes)
        node_colors[mask, 3] = alpha

    def _set_surface_cells_visibility(self, surfaces: Sequence[int], *, visible: bool):
        if self.mesh is None:
            return

        surfaces = list(surfaces)
        if not surfaces:
            return

        assert self.mesh.faces_connectivity is not None

        alpha = 255 if visible else 0
        surface_ids = self._surface_ids
        surface_colors = vtk_to_numpy(self.surface_colors)
        edge_ids = self._edge_ids
        edge_colors = vtk_to_numpy(self.edge_colors)

        mask = np.isin(surface_ids, surfaces)
        surface_colors[mask, 3] = alpha

        mask = np.isin(edge_ids, surfaces) & (self._edge_dimension == 2)
        edge_colors[mask, 3] = alpha

    def _set_volume_cells_visibility(self, volumes: Sequence[int], *, visible: bool):
        if self.mesh is None:
            return

        if not self._is_cutting():
            return

        volumes = list(volumes)
        if not volumes:
            return

        assert self.mesh.solids_connectivity is not None

        alpha = 255 if visible else 0
        section_ids = self._volume_ids
        section_colors = vtk_to_numpy(self.volume_colors)
        edge_ids = self._edge_ids
        edge_colors = vtk_to_numpy(self.edge_colors)

        mask = np.isin(section_ids, volumes)
        section_colors[mask, 3] = alpha

        mask = np.isin(edge_ids, volumes) & (self._edge_dimension == 3)
        edge_colors[mask, 3] = alpha

    def _get_parts(self) -> list[vtkActor]:
        return list(self.GetParts())  # pyrefly: ignore[bad-argument-type]

    def _find_masked_nodes(self) -> np.ndarray:
        if self.mesh is None:
            return np.array([], dtype=int)

        if self.mesh.nodal_coordinates is None:
            return np.array([], dtype=int)

        if self.mesh.solids_connectivity is None:
            return np.array([], dtype=int)

        if not self._is_cutting():
            return np.array([], dtype=int)

        coordinates = self.mesh.nodal_coordinates[:, 1:]

        mask = inside_plane(
            coordinates,
            self.section_plane.origin,
            self.section_plane.get_normal(),
        ).ravel()

        return mask

    def _ignore_bounds_of_empty_parts(self):
        for part in self._get_parts():
            part.SetUseBounds(vtkMath.AreBoundsInitialized(part.GetBounds()))

    def _is_cutting(self) -> bool:
        if self.section_plane is None:
            return False
        return self.section_plane.mode == SectionPlane.SectionMode.CUTTING

    def _mesh_updated(self):
        if id(self.mesh) != self.cached_info.mesh_id:
            return True

        if (self.section_plane is not None) and (self.section_plane.mode != SectionPlane.SectionMode.CUTTING):
            section_plane_hash = int(self.section_plane.mode)
        else:
            section_plane_hash = hash(self.section_plane)

        if section_plane_hash != self.cached_info.section_plane_hash:
            return True

        return False

    def _get_3d_cell_and_order(self, n_points: int) -> tuple[int, tuple]:
        match n_points:
            case 4:
                return VTK_TETRA, tuple(range(4 + 4))
            case 8:
                return VTK_HEXAHEDRON, tuple(range(4 + 8))
            case 10:
                return VTK_QUADRATIC_TETRA, (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 12)
            case 20:
                return VTK_QUADRATIC_HEXAHEDRON, (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 17, 13, 20, 22, 23, 21, 14, 16, 18, 19)
            case _:
                raise NotImplementedError(f"Unsupported number of points for a 3D cell: {n_points}")
