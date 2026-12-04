import numpy as np
import pytest

from vibra import PROJECT_DIR
from vibra.engine.analysis_info import AnalysisID, FrequencySpacing
from vibra.engine.assemblers.acoustic.acoustic_assembler import AcousticAssembler
from vibra.engine.dissipation_models.porous_materials_models import PorousMaterialModels
from vibra.engine.mesher.mesh_setup import MeshSetup
from vibra.engine.model import Model
from vibra.engine.properties.fluid import Fluid
from vibra.engine.solvers import HarmonicSolver

HB_DATA = {
    "model": "Hamet-Berengier",
    "porosity": 0.15,
    "tortuosity": 2.5,
    "flow_resistivity": 5000,
}


@pytest.fixture
def air() -> Fluid:
    return Fluid(
        name="Air std",
        identifier=1,
        color=(200, 200, 200),
        pressure=101325,
        temperature=293.15,
        fluid_density=1.204263,
        speed_of_sound=343.395034,
        isentropic_exponent=1.401985,
        thermal_conductivity=2.5503e-02,
        specific_heat_Cp=1006.400178,
        dynamic_viscosity=1.8247e-05,
        molar_mass=28.958601,
    )


def reference_hamet_berengier(Rs, por, T, f, rho0, c0, gamma, N_pr):
    """
    Original formulation of the Hamet-Berengier model, written in terms of the
    characteristic impedance and the wavenumber of the porous layer.
    """
    F_nu = 1 - 1j * ((por * Rs) / (2 * np.pi * rho0 * T)) / f
    F_theta = 1 - 1j * (Rs / (2 * np.pi * rho0 * N_pr)) / f

    kc = (2 * np.pi * f * np.sqrt(T) / c0) * np.sqrt(F_nu) * np.sqrt(gamma - (gamma - 1) / F_theta)
    Zc = (rho0 * c0 * np.sqrt(T) / por) * np.sqrt(F_nu) * (gamma - (gamma - 1) / F_theta) ** (-0.5)
    return Zc, kc


def surface_impedance_rigid_backing(Zc, kc, h):
    return -1j * Zc / np.tan(kc * h)


def absorption_coefficient(Z, Z0):
    return 1 - np.abs((Z - Z0) / (Z + Z0)) ** 2


def get_effective_properties(fluid: Fluid, frequencies: np.ndarray, data: dict = HB_DATA):
    omega = 2 * np.pi * frequencies
    return PorousMaterialModels(Model()).get_Hamet_Berengier_effective_properties(omega, fluid, data)


def test_hamet_berengier_matches_reference_formulation(air: Fluid):
    f = np.arange(20, 4000, 10, dtype=float)
    omega = 2 * np.pi * f

    rho_eff, C_eff = get_effective_properties(air, f)

    Zc_ref, kc_ref = reference_hamet_berengier(
        HB_DATA["flow_resistivity"],
        HB_DATA["porosity"],
        HB_DATA["tortuosity"],
        f,
        air.fluid_density,
        air.speed_of_sound,
        air.isentropic_exponent,
        air.prandtl_number,
    )

    np.testing.assert_allclose(rho_eff * C_eff, Zc_ref, rtol=1e-12)
    np.testing.assert_allclose(omega / C_eff, kc_ref, rtol=1e-12)

    # absorption coefficient of a 4 cm layer on a rigid backing (normal incidence)
    h = 0.04
    Z0 = air.impedance
    alpha = absorption_coefficient(surface_impedance_rigid_backing(rho_eff * C_eff, omega / C_eff, h), Z0)
    alpha_ref = absorption_coefficient(surface_impedance_rigid_backing(Zc_ref, kc_ref, h), Z0)

    np.testing.assert_allclose(alpha, alpha_ref, atol=1e-12)
    assert np.all((alpha >= 0) & (alpha <= 1))


def test_hamet_berengier_high_frequency_limit(air: Fluid):
    # the visco-thermal effects vanish at high frequencies
    rho_eff, C_eff = get_effective_properties(air, np.array([1e9]))

    por = HB_DATA["porosity"]
    tor = HB_DATA["tortuosity"]

    np.testing.assert_allclose(rho_eff, air.fluid_density * tor / por, rtol=1e-4)
    np.testing.assert_allclose(C_eff, air.speed_of_sound / np.sqrt(tor), rtol=1e-4)


def test_hamet_berengier_is_passive(air: Fluid):
    # e^{+j omega t} convention: waves decay (Im k < 0) and the material dissipates (Re Zc > 0)
    f = np.logspace(0, 4, 200)
    rho_eff, C_eff = get_effective_properties(air, f)
    k = 2 * np.pi * f / C_eff

    assert np.all(k.imag < 0)
    assert np.all((rho_eff * C_eff).real > 0)


def test_hamet_berengier_requires_prandtl_number(air: Fluid):
    air.thermal_conductivity = 0
    with pytest.raises(ValueError):
        get_effective_properties(air, np.array([100.0]))


def test_process_effective_properties_with_hamet_berengier(air: Fluid):
    model = Model()
    model.properties._set_property("fluid", air, volume=1)
    model.properties._set_property("porous_material_model", dict(HB_DATA), volume=1)

    frequencies = np.array([0, 100, 200, 300], dtype=float)

    pm_models = PorousMaterialModels(model)
    pm_models.process_effective_properties(frequencies)

    assert 1 in pm_models.effective_properties
    effective_properties = pm_models.effective_properties[1]
    assert effective_properties["model"] == "Hamet-Berengier"

    # the zero frequency is skipped
    rho_eff, C_eff = get_effective_properties(air, frequencies[1:])
    np.testing.assert_allclose(effective_properties["rho_eff"], rho_eff)
    np.testing.assert_allclose(effective_properties["C_eff"], C_eff)


def test_hamet_berengier_harmonic_analysis_matches_plane_wave_solution(air: Fluid):
    """
    Cylinder (radius 0.25 m, length 2 m) filled with the porous material, excited
    by a uniform normal velocity on one end and rigid elsewhere. Below the first
    cut-on frequency the FEM pressure field must match the plane wave solution
    p(y) = j * Zc * v * cos(k * (L - y)) / sin(k * L), with v the (outward) normal velocity.
    """
    L = 2.0
    v = 1.0

    model = Model()
    model.properties._set_property("fluid", air, volume=1)
    model.properties._set_property("fluid", air, surface=4)
    model.properties._set_property(
        "surface_velocity",
        {"real_values": [v], "imag_values": [0], "element_integration": True},
        surface=4,
    )
    model.properties._set_property("porous_material_model", dict(HB_DATA), volume=1)

    model.set_geometry_path(str(PROJECT_DIR / "data/examples/geometry_files/cylinder.step"))
    model.set_length_unit()
    model.set_geometry_quality_factor()
    model.initialize_mesh()
    model.set_mesh_setup(MeshSetup(minimum_element_size=50, maximum_element_size=50))
    model.process_mesh()

    analysis_setup = model.get_harmonic_analysis_setup(
        analysis_id=AnalysisID.ACOUSTIC_HARMONIC,
        frequency_spacing=FrequencySpacing.EQUALLY_DISTRIBUTED,
        f_min=100,
        f_max=200,
        f_step=50,
    )
    model.set_analysis_setup(analysis_setup)
    model.process_porous_material_properties()

    assembler = AcousticAssembler(model)
    assembler.assemble_global_matrices_and_excitations()
    solution = HarmonicSolver(assembler).solve_direct()

    frequencies = np.array(solution.frequencies)
    rho_eff, C_eff = get_effective_properties(air, frequencies)
    k = 2 * np.pi * frequencies / C_eff
    Zc = rho_eff * C_eff

    nodal_coordinates = np.asarray(model.mesh.nodal_coordinates)
    node_ids = nodal_coordinates[:, 0].astype(int)
    y = nodal_coordinates[:, 2]

    pressures = np.asarray(solution.acoustic_solution)[node_ids, :]
    for i in range(len(frequencies)):
        p_ref = 1j * Zc[i] * v * np.cos(k[i] * (L - y)) / np.sin(k[i] * L)
        relative_error = np.max(np.abs(pressures[:, i] - p_ref)) / np.max(np.abs(p_ref))
        assert relative_error < 0.05
