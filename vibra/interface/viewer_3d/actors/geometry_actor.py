from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from enum import IntEnum, auto
from itertools import chain

import numpy as np
import xxhash
from molde import Color
from scipy.linalg import svd
from vtkmodules.util.numpy_support import numpy_to_vtk, vtk_to_numpy
from vtkmodules.vtkCommonCore import vtkDataArray, vtkFloatArray, vtkPoints, vtkUnsignedCharArray
from vtkmodules.vtkCommonDataModel import vtkCellArray, vtkPlane, vtkPolyData
from vtkmodules.vtkFiltersCore import vtkAppendPolyData, vtkCutter, vtkPolyDataNormals, vtkPolyDataTangents
from vtkmodules.vtkFiltersGeneral import vtkContourTriangulator
from vtkmodules.vtkFiltersTexture import vtkTextureMapToPlane
from vtkmodules.vtkRenderingCore import vtkActor, vtkAreaPicker, vtkHardwarePicker, vtkPolyDataMapper, vtkPropAssembly, vtkRenderer

from vibra import TEXTURE_DIR
from vibra.engine.mesher.mesh import Mesh
from vibra.engine.model import Model
from vibra.interface.general.entity_visibility_handler import EntityVisibilityHandler
from vibra.interface.general.selection_handler import SelectionHandler
from vibra.utils.interface_utils import SectionPlane, SectionPlaneMode
from vibra.utils.math_functions import inside_plane
from vibra.utils.time_utils import function_timer
from vibra.utils.vtk_utils import create_cells, fill_array, linearize_1d_cells, read_texture, triangulate_2d_cells


class GeometryTextures(IntEnum):
    FLAT_TEXTURE = auto()
    CHESS_TEXTURE = auto()
    SPONGE_TEXTURE = auto()
    HOLES_TEXTURE = auto()
    METAL_TEXTURE = auto()

    def bias(self):
        return (float(self) - 1) * self.span()

    @classmethod
    def span(cls):
        return 1 / len(cls)


@dataclass
class GeometryCachedInfo:
    mesh_id: int = 0
    point_colors_hash: str = ""
    line_colors_hash: str = ""
    surface_colors_hash: str = ""
    texture_coords_hash: str = ""
    section_plane_hash: int = 0

    @classmethod
    def array_hash(cls, array: np.ndarray | vtkDataArray) -> str:
        ndarray = vtk_to_numpy(array) if isinstance(array, vtkDataArray) else array
        hasher = xxhash.xxh128()
        hasher.update(ndarray)
        return hasher.hexdigest()


class GeometryActor(vtkPropAssembly):
    def __init__(self, model: Model | None):
        super().__init__()

        self.model = model
        self.section_plane: SectionPlane | None = None
        self.entity_visibility_handler: EntityVisibilityHandler | None = None
        self.cached_info = GeometryCachedInfo()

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

        self.build_mesh()
        self.build_section_plane()

        self.update_caches()

    def clear_data(self):
        self.point_data.SetPolys(vtkCellArray())
        self.point_colors.SetNumberOfTuples(0)
        self.point_colors.Modified()

        self.line_data.SetPolys(vtkCellArray())
        self.line_colors.SetNumberOfTuples(0)
        self.line_colors.Modified()

        self.surface_data.SetPolys(vtkCellArray())
        self.surface_colors.SetNumberOfTuples(0)
        self.surface_colors.Modified()

        self.section_data.SetLines(vtkCellArray())
        self.section_data.Modified()

        self._point_ids = np.array([], dtype=int)
        self._line_ids = np.array([], dtype=int)
        self._node_surface_ids = np.array([], dtype=int)
        self._cell_surface_ids = np.array([], dtype=int)

    def _create_variables(self):
        self.hardware_picker = vtkHardwarePicker()
        self.hardware_picker.SetPixelTolerance(0)
        self.hardware_picker.SnapToMeshPointOff()
        self.area_picker = vtkAreaPicker()
        self.area_picker.PickFromListOn()

        self.points = vtkPoints()
        self.texture_coords = vtkFloatArray()

        self.point_colors = vtkUnsignedCharArray()
        self.point_data = vtkPolyData()
        self.point_mapper = vtkPolyDataMapper()
        self.point_actor = vtkActor()
        self._point_ids = np.array([], dtype=int)

        self.line_colors = vtkUnsignedCharArray()
        self.line_data = vtkPolyData()
        self.line_mapper = vtkPolyDataMapper()
        self.line_actor = vtkActor()
        self._line_ids = np.array([], dtype=int)

        self.surface_colors = vtkUnsignedCharArray()
        self.surface_data = vtkPolyData()
        self.surface_mapper = vtkPolyDataMapper()
        self.surface_actor = vtkActor()
        self._node_surface_ids = np.array([], dtype=int)
        self._cell_surface_ids = np.array([], dtype=int)

        self.section_colors = vtkUnsignedCharArray()
        self.section_data = vtkPolyData()
        self.section_mapper = vtkPolyDataMapper()
        self.section_actor = vtkActor()
        self._section_volume_ids = np.array([], dtype=int)

        self.ghost_mapper = vtkPolyDataMapper()
        self.ghost_actor = vtkActor()

        self.diffuse_texture = read_texture(TEXTURE_DIR / "diffuse.png")
        self.normal_texture = read_texture(TEXTURE_DIR / "normals.png")

    def _configure_actors_parameters(self):
        self.texture_coords.SetName("tcoords")
        self.texture_coords.SetNumberOfComponents(2)

        self.point_colors.SetName("color")
        self.point_colors.SetNumberOfComponents(4)
        self.point_data.SetPoints(self.points)
        self.point_data.GetCellData().SetScalars(self.point_colors)
        self.point_mapper.StaticOn()
        self.point_mapper.SetInputData(self.point_data)
        self.point_actor.SetMapper(self.point_mapper)
        self.point_actor.GetProperty().SetPointSize(15)
        self.point_actor.GetProperty().RenderPointsAsSpheresOn()
        self.point_actor.GetProperty().LightingOff()
        self.AddPart(self.point_actor)

        self.line_colors.SetName("color")
        self.line_colors.SetNumberOfComponents(4)
        self.line_data.SetPoints(self.points)
        self.line_data.GetCellData().SetScalars(self.line_colors)
        self.line_mapper.StaticOn()
        self.line_mapper.SetInputData(self.line_data)
        self.line_actor.SetMapper(self.line_mapper)
        self.line_actor.GetProperty().SetRepresentationToWireframe()
        self.line_actor.GetProperty().RenderLinesAsTubesOn()
        self.line_actor.GetProperty().SetLineWidth(5)
        self.line_actor.GetProperty().SetColor(1, 1, 1)
        self.AddPart(self.line_actor)

        self.surface_colors.SetName("color")
        self.surface_colors.SetNumberOfComponents(4)
        self.surface_data.SetPoints(self.points)
        self.surface_data.GetCellData().SetScalars(self.surface_colors)
        self.surface_data.GetPointData().SetTCoords(self.texture_coords)
        self.surface_mapper.StaticOn()
        self.surface_mapper.SetInputData(self.surface_data)
        self.surface_actor.SetMapper(self.surface_mapper)
        self.surface_actor.SetTexture(self.diffuse_texture)
        self.surface_actor.GetProperty().SetNormalTexture(self.normal_texture)
        self.surface_actor.GetProperty().SetSpecularPower(60)
        self.surface_actor.GetProperty().SetSpecular(1.2)
        self.surface_actor.GetProperty().SetNormalScale(0.2)
        self.surface_actor.SetForceOpaque(True)
        self.AddPart(self.surface_actor)

        self.section_colors.SetName("color")
        self.section_colors.SetNumberOfComponents(4)
        self.section_mapper.StaticOn()
        self.section_mapper.SetInputData(self.section_data)
        self.section_mapper.ScalarVisibilityOn()
        self.section_mapper.SetScalarModeToUseCellData()
        self.section_actor.GetShaderProperty().AddFragmentShaderReplacement(
            "//VTK::Light::Impl",
            True,
            """
            if (opacity < 1) { 
                discard;
            }
            
            //VTK::Light::Impl

            float spacing = 12.0;
            float thickness = 2.0;
        
            float pattern = mod(
                gl_FragCoord.x + gl_FragCoord.y,
                spacing
            );
        
            if (pattern < thickness)
            {
                gl_FragData[0] = vec4(0.0, 0.0, 0.0, 1.0);
            }
            """,
            False,
        )
        self.section_actor.SetMapper(self.section_mapper)
        self.section_actor.GetProperty().LightingOff()
        self.AddPart(self.section_actor)

        self.ghost_mapper.StaticOn()
        self.ghost_mapper.SetResolveCoincidentTopologyToPolygonOffset()
        self.ghost_mapper.SetRelativeCoincidentTopologyPolygonOffsetParameters(1.1, 0)
        self.ghost_mapper.SetInputData(self.surface_data)
        self.ghost_actor.SetMapper(self.ghost_mapper)
        self.ghost_actor.GetProperty().SetOpacity(0.03)
        self.ghost_actor.GetProperty().LightingOff()
        self.ghost_actor.PickableOff()
        self.ghost_mapper.ScalarVisibilityOff()
        self.AddPart(self.ghost_actor)

    def build_mesh(self):
        assert self.mesh is not None
        assert self.mesh.nodal_coordinates is not None
        assert self.mesh.lines_connectivity is not None
        assert self.mesh.faces_connectivity is not None

        if id(self.mesh) == self.cached_info.mesh_id:
            return

        nodal_coordinates, faces_connectivity = self._decouple_faces_connectivity()
        self.points.SetData(numpy_to_vtk(nodal_coordinates[:, 1:].astype(np.float32)))
        self.points.Modified()

        nodes = np.array(list(self.mesh.nodes_from_points.values()))
        point_cells = create_cells(nodes)
        self.point_data.SetVerts(point_cells)
        self.point_colors.SetNumberOfTuples(len(nodes))
        self.point_colors.Fill(0)
        vtk_to_numpy(self.point_colors)[:, 3] = 255
        self._point_ids = np.array(list(self.mesh.nodes_from_points.keys()))

        lines_linearized = linearize_1d_cells(self.mesh.lines_connectivity)
        line_cells = create_cells(lines_linearized[:, 4:])
        self.line_data.SetLines(line_cells)
        self.line_colors.SetNumberOfTuples(len(lines_linearized))
        self.line_colors.Fill(0)
        vtk_to_numpy(self.line_colors)[:, 3] = 255
        self._line_ids = lines_linearized[:, 1].flatten()

        faces_triangulated = triangulate_2d_cells(faces_connectivity)
        face_cells = create_cells(faces_triangulated[:, 4:])
        self.surface_data.SetPolys(face_cells)
        self.surface_colors.SetNumberOfTuples(len(faces_triangulated))
        self.surface_colors.Fill(255)
        self._cell_surface_ids = faces_triangulated[:, 1]
        self._node_surface_ids = np.zeros(shape=len(nodal_coordinates), dtype=int)
        self._node_surface_ids[faces_connectivity[:, 4:]] = faces_connectivity[:, 1, None]

        self._add_nodal_texture_info(nodal_coordinates, faces_connectivity)

    def build_section_plane(self):
        assert self.mesh is not None
        assert self.mesh.nodal_coordinates is not None
        assert self.mesh.faces_connectivity is not None

        if not self._section_plane_modified():
            return

        mappers = [self.point_mapper, self.line_mapper, self.surface_mapper]
        for mapper in mappers:
            mapper.RemoveAllClippingPlanes()

        if not self._is_cutting():
            self.section_actor.VisibilityOff()
            return
        self.section_actor.VisibilityOn()

        plane = vtkPlane()
        plane.SetOrigin(self.section_plane.origin)
        plane.SetNormal(self.section_plane.get_normal())

        for mapper in mappers:
            mapper.AddClippingPlane(plane)
            mapper.Modified()

        coordinates = self.mesh.nodal_coordinates[:, 1:]
        triangular_faces = triangulate_2d_cells(self.mesh.faces_connectivity)
        nodes_mask = inside_plane(
            coordinates,
            self.section_plane.origin,
            self.section_plane.get_normal(),
        ).ravel()

        faces_connectivity = triangular_faces[:, 4:]
        visible_nodes_per_face = nodes_mask[faces_connectivity].sum(axis=1, dtype=np.int8)
        faces_in_middle_mask = (0 < visible_nodes_per_face) & (visible_nodes_per_face < faces_connectivity.shape[1])

        faces_in_middle = triangular_faces[faces_in_middle_mask]

        merged = vtkAppendPolyData()
        welded = vtkPolyData()
        welded.SetPoints(self.points)

        volume_ids: list[int] = []

        for volume, surfaces in self.mesh.surfaces_from_volume.items():
            mask = np.isin(faces_in_middle[:, 1], surfaces).ravel()
            volume_faces = faces_in_middle[mask, 4:]
            welded.SetPolys(create_cells(volume_faces))

            cutter = vtkCutter()
            cutter.SetCutFunction(plane)
            cutter.SetInputData(welded)
            cutter.Update()

            triangulator = vtkContourTriangulator()
            triangulator.SetInputData(cutter.GetOutput())
            triangulator.Update()

            data: vtkPolyData = triangulator.GetOutput()
            volume_ids.append(np.full(data.GetNumberOfCells(), volume))
            merged.AddInputData(data)

        merged.Update()

        add_tcoords = vtkTextureMapToPlane()
        add_tcoords.SetInputData(merged.GetOutput())
        add_tcoords.Update()

        add_normals = vtkPolyDataNormals()
        add_normals.SplittingOff()
        add_normals.SetInputData(add_tcoords.GetOutput())
        add_normals.Update()

        add_tangents = vtkPolyDataTangents()
        add_tangents.SetInputData(add_normals.GetOutput())
        add_tangents.Update()

        data = add_tangents.GetOutput()
        self.section_colors = fill_array(data, "color", (255, 0, 255, 255))

        self._section_volume_ids = np.concatenate(volume_ids)
        self.section_data.ShallowCopy(data)
        self.section_data.GetCellData().SetActiveScalars("color")
        self.section_data.Modified()

    def update_caches(self):
        point_colors_hash = GeometryCachedInfo.array_hash(self.point_colors)
        if point_colors_hash != self.cached_info.point_colors_hash:
            self.cached_info.point_colors_hash = point_colors_hash
            self.point_colors.Modified()

        line_colors_hash = GeometryCachedInfo.array_hash(self.line_colors)
        if line_colors_hash != self.cached_info.line_colors_hash:
            self.cached_info.line_colors_hash = line_colors_hash
            self.line_colors.Modified()

        surface_colors_hash = GeometryCachedInfo.array_hash(self.surface_colors)
        if surface_colors_hash != self.cached_info.surface_colors_hash:
            self.cached_info.surface_colors_hash = surface_colors_hash
            self.surface_colors.Modified()

        texture_coords_hash = GeometryCachedInfo.array_hash(self.texture_coords)
        if texture_coords_hash != self.cached_info.texture_coords_hash:
            self.cached_info.texture_coords_hash = texture_coords_hash
            self.texture_coords.Modified()

        mesh_id = id(self.mesh)
        if mesh_id != self.cached_info.mesh_id:
            self.cached_info.mesh_id = mesh_id

        if (self.section_plane is not None) and (self.section_plane.mode != SectionPlaneMode.CUTTING):
            section_plane_hash = int(self.section_plane.mode)
        else:
            section_plane_hash = hash(self.section_plane)

        if section_plane_hash != self.cached_info.section_plane_hash:
            self.cached_info.section_plane_hash = section_plane_hash

    def pick(self, x: int, y: int, renderer: vtkRenderer) -> SelectionHandler:
        self.hardware_picker.Pick(x, y, 0, renderer)
        cell_id = self.hardware_picker.GetCellId()

        selection = SelectionHandler(self.model)

        match self.hardware_picker.GetActor():
            case self.section_actor:
                ids = self._section_volume_ids
                if 0 <= cell_id < len(ids):
                    selection.set_geometry_selection(volumes={ids[cell_id]})

            case self.surface_actor:
                ids = self._cell_surface_ids
                if 0 <= cell_id < len(ids):
                    surface = ids[cell_id]
                    volumes = set(self.mesh.volumes_from_surface.get(surface, []))
                    selection.set_geometry_selection(surfaces={surface}, volumes=volumes)

            case self.line_actor:
                ids = self._line_ids
                if 0 <= cell_id < len(ids):
                    selection.set_geometry_selection(lines={ids[cell_id]})

            case self.point_actor:
                ids = self._point_ids
                if 0 <= cell_id < len(ids):
                    selection.set_geometry_selection(points={ids[cell_id]})
            case _:
                ...

        return selection

    def area_pick(self, x0: int, y0: int, x1: int, y1: int, renderer: vtkRenderer) -> SelectionHandler:
        assert self.mesh is not None
        assert self.mesh.nodal_coordinates is not None
        assert self.mesh.faces_connectivity is not None
        assert self.mesh.solids_connectivity is not None

        coordinates = self.mesh.nodal_coordinates[:, 1:]
        lines_only_connectivity = self.mesh.lines_connectivity[:, 4:]
        faces_only_connectivity = self.mesh.faces_connectivity[:, 4:]

        if (self.section_plane is None) or (self.section_plane.mode == SectionPlaneMode.DISABLED):
            nodes_mask = np.ones(len(coordinates), dtype=bool)
        else:
            nodes_mask = inside_plane(
                coordinates,
                self.section_plane.origin,
                self.section_plane.get_normal(),
            ).ravel()

        self.area_picker.AreaPick(x0, y0, x1, y1, renderer)
        frustum = self.area_picker.GetFrustum()

        for i in range(frustum.GetNumberOfPlanes()):
            plane = frustum.GetPlane(i)
            nodes_mask &= inside_plane(
                coordinates,
                plane.GetOrigin(),
                [-i for i in plane.GetNormal()],
            ).ravel()

        lines_mask = nodes_mask[lines_only_connectivity].any(axis=1)
        faces_mask = nodes_mask[faces_only_connectivity].any(axis=1)
        nodes = self.mesh.nodal_coordinates[nodes_mask, 0].astype(int)

        picked_points = {self.mesh.points_from_nodes[i] for i in nodes if i in self.mesh.points_from_nodes}
        picked_lines = self.mesh.all_line_ids() - set(self.mesh.lines_connectivity[~lines_mask, 1])
        picked_surfaces = self.mesh.all_surface_ids() - set(self.mesh.faces_connectivity[~faces_mask, 1])
        picked_volumes = set(chain.from_iterable(self.mesh.volumes_from_surface.get(s, []) for s in picked_surfaces))

        selection = SelectionHandler(self.model)
        selection.set_geometry_selection(
            points=picked_points,
            lines=picked_lines,
            surfaces=picked_surfaces,
            volumes=picked_volumes,
        )
        return selection

    def _decouple_faces_connectivity(self):
        assert self.mesh is not None
        assert self.mesh.nodal_coordinates is not None
        assert self.mesh.faces_connectivity is not None

        seen = np.zeros(shape=len(self.mesh.nodal_coordinates), dtype=bool)
        nodes_stack = [self.mesh.nodal_coordinates]
        connectivity = self.mesh.faces_connectivity.copy()
        existing_nodes = len(self.mesh.nodal_coordinates)

        for surface_elements in self.mesh.elements_from_surface.values():
            # Find the nodes that have already appeared in previous surfaces
            surface_nodes = self.mesh.faces_connectivity[surface_elements, 4:]
            repeated_mask = seen[surface_nodes]
            repeated_nodes, inverse_indices = np.unique(
                surface_nodes[repeated_mask],
                return_inverse=True,
            )
            new_nodes = np.arange(len(repeated_nodes)) + existing_nodes

            # Copy the repetitons in such a way that the surfaces do not share a common node
            nodes_stack.append(self.mesh.nodal_coordinates[repeated_nodes])
            rows, cols = np.where(repeated_mask)
            connectivity[surface_elements[rows], 4 + cols] = new_nodes[inverse_indices]

            # Update values for the next iterations
            existing_nodes += len(repeated_nodes)
            seen[surface_nodes] = True

        return np.vstack(nodes_stack), connectivity

    def _add_nodal_texture_info(self, nodal_coordinates: np.ndarray, faces_connectivity: np.ndarray):
        assert self.mesh is not None

        texture_coordinates = np.zeros(shape=(len(nodal_coordinates), 2))
        for surface_id, surface_elements in self.mesh.elements_from_surface.items():
            node_indices = np.unique(faces_connectivity[surface_elements, 4:])
            texture_coordinates[node_indices] = self._generate_tcoords(
                nodal_coordinates[node_indices, 1:],
                surface_normals=self.mesh.normals_surface.get(surface_id),
            )

        min_t = texture_coordinates.min()
        max_t = texture_coordinates.max()
        texture_coordinates -= min_t
        if min_t != max_t:
            texture_coordinates /= max_t - min_t
        texture_coordinates[:, 0] /= len(GeometryTextures)
        self.texture_coords.SetNumberOfTuples(len(texture_coordinates))
        vtk_to_numpy(self.texture_coords)[:] = texture_coordinates

        self.surface_data.GetPointData().RemoveArray("Normals")
        add_normals = vtkPolyDataNormals()
        add_normals.SplittingOff()
        add_normals.SetInputData(self.surface_data)
        add_normals.Update()
        normals = add_normals.GetOutput().GetPointData().GetNormals()
        self.surface_data.GetPointData().SetNormals(normals)

        self.surface_data.GetPointData().RemoveArray("Tangents")
        add_tangents = vtkPolyDataTangents()
        add_tangents.SetInputData(self.surface_data)
        add_tangents.Update()
        tangents = add_tangents.GetOutput().GetPointData().GetTangents()
        self.surface_data.GetPointData().SetTangents(tangents)

        self.surface_data.Modified()

    def clear_textures(self, texture: GeometryTextures = GeometryTextures.FLAT_TEXTURE):
        uv = vtk_to_numpy(self.surface_data.GetPointData().GetTCoords())
        uv[:, 0] = uv[:, 0] % GeometryTextures.span() + texture.bias()

    def set_surfaces_texture(self, texture: GeometryTextures, surfaces: Iterable[int]):
        surfaces = list(surfaces)
        if not surfaces:
            return

        texture = GeometryTextures(texture)
        uv = vtk_to_numpy(self.surface_data.GetPointData().GetTCoords())
        u = uv[:, 0]
        mask = np.isin(self._node_surface_ids, surfaces)
        if mask.size:
            u[mask] = u[mask] % GeometryTextures.span() + texture.bias()

    def set_volumes_texture(self, texture: GeometryTextures, volumes: Iterable[int]):
        if self.mesh is None:
            return

        surfaces = set()
        for volume in volumes:
            surfaces.update(self.mesh.surfaces_from_volume.get(volume, []))

        self.set_surfaces_texture(texture, surfaces)

    def set_surface_texture_batched(self, texture_to_surfaces: dict[GeometryTextures, list[int]]):
        if not texture_to_surfaces:
            return

        uv = vtk_to_numpy(self.surface_data.GetPointData().GetTCoords())
        u = uv[:, 0]
        node_surface_ids = self._node_surface_ids

        size = node_surface_ids.max() + 1
        lut = np.zeros(size, dtype=np.float64)
        lut_valid = np.zeros(size, dtype=bool)

        for texture, surfaces in texture_to_surfaces.items():
            surfaces = [i for i in surfaces if 0 <= i < size]
            lut[surfaces] = GeometryTextures(texture).bias()
            lut_valid[surfaces] = True

        mask = lut_valid[node_surface_ids]
        u[mask] = u[mask] % GeometryTextures.span() + lut[node_surface_ids[mask]]

    def set_point_color(self, color: Color):
        vtk_to_numpy(self.point_colors)[:, :3] = color.to_rgb()

    def set_line_color(self, color: Color):
        vtk_to_numpy(self.line_colors)[:, :3] = color.to_rgb()

    def set_surface_color(self, color: Color):
        vtk_to_numpy(self.surface_colors)[:, :3] = color.to_rgb()
        self.section_actor.GetProperty().SetColor(*color.to_rgb_f())

    def set_point_size(self, size: int):
        self.point_actor.GetProperty().SetPointSize(size)

    def set_line_thickness(self, thickness):
        self.line_actor.GetProperty().SetLineWidth(thickness)

    def paint_points(self, color: Color, points: Iterable[int]):
        if self.mesh is None:
            return

        if not points:
            return

        if isinstance(points, set):
            points = list(points)

        point_ids = self._point_ids
        point_colors = vtk_to_numpy(self.point_colors)

        mask = np.isin(point_ids, points)
        point_colors[mask, :3] = color.to_rgb()

    def paint_lines(self, color: Color, lines: Iterable[int]):
        if self.mesh is None:
            return

        if not lines:
            return

        if isinstance(lines, set):
            lines = list(lines)

        line_ids = self._line_ids
        line_colors = vtk_to_numpy(self.line_colors)

        mask = np.isin(line_ids, lines)
        line_colors[mask, :3] = color.to_rgb()

    def paint_surfaces(self, color: Color, surfaces: Iterable[int]):
        if self.mesh is None:
            return

        if not surfaces:
            return

        if isinstance(surfaces, set):
            surfaces = list(surfaces)

        surface_ids = self._cell_surface_ids
        surface_colors = vtk_to_numpy(self.surface_colors)

        mask = np.isin(surface_ids, surfaces)
        surface_colors[mask, :3] = color.to_rgb()

    def paint_volumes(self, color: Color, volumes: Iterable[int]):
        if self.mesh is None:
            return

        surface_groups = [self.mesh.surfaces_from_volume[v] for v in volumes if (v in self.mesh.surfaces_from_volume)]
        surfaces = list(chain.from_iterable(surface_groups))
        self.paint_surfaces(color, surfaces)

        if not self._is_cutting():
            return

        if isinstance(volumes, set):
            volumes = list(volumes)

        section_ids = self._section_volume_ids
        section_colors = vtk_to_numpy(self.section_colors)

        mask = np.isin(section_ids, volumes)
        section_colors[mask, :3] = color.to_rgb()
        self.section_colors.Modified()

    def paint_surfaces_batched(self, color_to_surfaces: dict[Color, list[int]]):
        if self.mesh is None:
            return

        if not color_to_surfaces:
            return

        surface_ids = self._cell_surface_ids
        surface_colors = vtk_to_numpy(self.surface_colors)

        size = surface_ids.max() + 1
        lut = np.ones((size, 3), dtype=np.uint8)
        lut_valid = np.zeros(size, dtype=bool)

        for color, surfaces in color_to_surfaces.items():
            lut[surfaces] = color.to_rgb()
            lut_valid[surfaces] = True

        np.take(lut, surface_ids, axis=0, out=surface_colors[:, :3])

    def paint_volumes_batched(self, color_to_volumes: dict[Color, list[int]]):
        if self.mesh is None:
            return

        if not color_to_volumes:
            return

        surface_ids = self._cell_surface_ids
        surface_colors = vtk_to_numpy(self.surface_colors)

        section_ids = self._section_volume_ids
        section_colors = vtk_to_numpy(self.section_colors)

        surfaces_size = surface_ids.max() + 1 if (surface_ids.size > 0) else 0
        surfaces_lut = np.ones((surfaces_size, 3), dtype=np.uint8)

        section_size = section_ids.max() + 1 if (section_ids.size > 0) else 0
        section_lut = np.ones((section_size, 3), dtype=np.uint8)

        for color, volumes in color_to_volumes.items():
            volumes = np.asarray(volumes)
            valid = (volumes >= 0) & (volumes < len(section_lut))
            section_lut[volumes[valid]] = color.to_rgb()

            for volume in volumes:
                surfaces = self.mesh.surfaces_from_volume.get(volume, [])
                surfaces = [i for i in surfaces if 0 <= i < surfaces_size]
                surfaces_lut[surfaces] = color.to_rgb()

        np.take(surfaces_lut, surface_ids, axis=0, out=surface_colors[:, :3])
        np.take(section_lut, section_ids, axis=0, out=section_colors[:, :3])

    def get_surface_colors(self) -> tuple[np.ndarray, np.ndarray]:
        surface_colors = vtk_to_numpy(self.surface_colors).copy()
        return surface_colors

    def apply_surface_colors(self, new_surface_colors: np.ndarray):
        vtk_to_numpy(self.surface_colors)[:] = new_surface_colors

    def set_points_visibility(self, visible: bool):
        self.point_actor.SetVisibility(visible)

    def set_lines_visibility(self, visible: bool):
        self.line_actor.SetVisibility(visible)

    def set_surfaces_visibility(self, visible: bool):
        self.surface_actor.SetVisibility(visible)

    def set_ghost_visibility(self, visible: bool):
        self.ghost_actor.SetVisibility(visible)

    def hide_points(self, points: Sequence[int] | None = None):
        if points is None:
            vtk_to_numpy(self.point_colors)[:, 3] = 0
        else:
            self._set_point_cells_visibility(points, visible=False)

    def show_points(self, points: Sequence[int] | None = None):
        if points is None:
            vtk_to_numpy(self.point_colors)[:, 3] = 255
        else:
            self._set_point_cells_visibility(points, visible=True)

    def hide_lines(self, lines: Sequence[int] | None = None):
        if lines is None:
            vtk_to_numpy(self.line_colors)[:, 3] = 0
        else:
            self._set_line_cells_visibility(lines, visible=False)

    def show_lines(self, lines: Sequence[int] | None = None):
        if lines is None:
            vtk_to_numpy(self.line_colors)[:, 3] = 255
        else:
            self._set_line_cells_visibility(lines, visible=True)

    def hide_surfaces(self, surfaces: Sequence[int] | None = None):
        if surfaces is None:
            vtk_to_numpy(self.surface_colors)[:, 3] = 0
        else:
            self._set_surface_cells_visibility(surfaces, visible=False)

    def show_surfaces(self, surfaces: Sequence[int] | None = None):
        if surfaces is None:
            vtk_to_numpy(self.surface_colors)[:, 3] = 255
        else:
            self._set_surface_cells_visibility(surfaces, visible=True)

    def hide_volumes(self, volumes: Sequence[int] | None = None):
        if volumes is None:
            vtk_to_numpy(self.surface_colors)[:, 3] = 0
            vtk_to_numpy(self.section_colors)[:, 3] = 0
        else:
            self._set_volume_cells_visibility(volumes, visible=False)

    def show_volumes(self, volumes: Sequence[int] | None = None):
        if volumes is None:
            vtk_to_numpy(self.surface_colors)[:, 3] = 255
            vtk_to_numpy(self.section_colors)[:, 3] = 255
        else:
            self._set_volume_cells_visibility(volumes, visible=True)

    def _set_point_cells_visibility(self, points: Sequence[int], *, visible: bool):
        if self.mesh is None:
            return

        if not points:
            return

        if isinstance(points, set):
            points = list(points)

        point_ids = self._point_ids
        point_colors = vtk_to_numpy(self.point_colors)

        alpha = 255 if visible else 0
        mask = np.isin(point_ids, points)
        point_colors[mask, 3] = alpha

    def _set_line_cells_visibility(self, lines: Sequence[int], *, visible: bool):
        if self.mesh is None:
            return

        if not lines:
            return

        if isinstance(lines, set):
            lines = list(lines)

        line_ids = self._line_ids
        line_colors = vtk_to_numpy(self.line_colors)

        alpha = 255 if visible else 0
        mask = np.isin(line_ids, lines)
        line_colors[mask, 3] = alpha

    def _set_surface_cells_visibility(self, surfaces: Sequence[int], *, visible: bool):
        if self.mesh is None:
            return

        if not surfaces:
            return

        if isinstance(surfaces, set):
            surfaces = list(surfaces)

        surface_ids = self._cell_surface_ids
        surface_colors = vtk_to_numpy(self.surface_colors)

        alpha = 255 if visible else 0
        mask = np.isin(surface_ids, surfaces)
        surface_colors[mask, 3] = alpha

    def _set_volume_cells_visibility(self, volumes: Sequence[int], *, visible: bool):
        if self.mesh is None:
            return

        if not volumes:
            return

        surfaces = set()
        for volume in volumes:
            surfaces.update(self.mesh.surfaces_from_volume.get(volume, []))
        self._set_surface_cells_visibility(surfaces, visible=visible)

        if not self._is_cutting():
            return

        if isinstance(volumes, set):
            volumes = list(volumes)

        volume_ids = self._section_volume_ids
        section_colors = vtk_to_numpy(self.section_colors)

        alpha = 255 if visible else 0
        mask = np.isin(volume_ids, volumes)
        section_colors[mask, 3] = alpha

    def _generate_tcoords(
        self,
        coords: np.ndarray,
        surface_normals: np.ndarray | None = None,
    ):
        centered = coords - coords.mean(axis=0)
        _, s_coords, Vh_coords = svd(centered, full_matrices=False, check_finite=False)
        is_plane = s_coords[2] < 1e-6

        if is_plane or (surface_normals is None):
            # Planar projection
            return centered @ np.asarray(Vh_coords)[:2].T

        avg_normal = np.average(surface_normals, axis=0).round(6)
        avg_normal /= np.linalg.norm(avg_normal)
        _, s_normals, Vh_normals = svd(surface_normals, full_matrices=False, check_finite=False)
        is_cylinder = s_normals[2] < 1e-6

        if is_cylinder:
            # Almost cylindrical projection
            cylinder_axis = Vh_normals[-1]
            cylinder_idx = np.argmax(np.abs(Vh_coords @ cylinder_axis))
            normal_idx = np.argmax(np.abs(Vh_coords @ avg_normal))
            middle_idx = 3 - cylinder_idx - normal_idx

            order = [cylinder_idx, middle_idx, normal_idx]
            Vh_coords = np.asarray(Vh_coords)[order]
            uv = centered @ np.asarray(Vh_coords)[:2].T

            max_v = np.abs(uv[:, 1]).max()
            normalized_v = uv[:, 1] / max_v
            uv[:, 1] = max_v * np.arcsin(normalized_v)
            return uv

        # Almost spherical projection
        uv = centered @ np.asarray(Vh_coords)[:2].T

        max_u = np.abs(uv[:, 0]).max()
        normalized_u = uv[:, 0] / max_u
        uv[:, 0] = max_u * np.arcsin(normalized_u)

        max_v = np.abs(uv[:, 1]).max()
        normalized_v = uv[:, 1] / max_v
        uv[:, 1] = max_v * np.arcsin(normalized_v)

        return uv

    def _section_plane_modified(self):
        if id(self.mesh) != self.cached_info.mesh_id:
            return True

        if (self.section_plane is not None) and (self.section_plane.mode != SectionPlaneMode.CUTTING):
            section_plane_hash = int(self.section_plane.mode)
        else:
            section_plane_hash = hash(self.section_plane)

        if section_plane_hash != self.cached_info.section_plane_hash:
            return True

        return False

    def _is_cutting(self) -> bool:
        if self.section_plane is None:
            return False
        return self.section_plane.mode == SectionPlaneMode.CUTTING
