from dataclasses import dataclass
from enum import IntEnum, StrEnum, auto
from typing import Union


class PressurePlotType(StrEnum):
    ABSOLUTE_ANIMATION = auto()
    NON_ABSOLUTE_ANIMATION = auto()
    ABSOLUTE_VALUES = auto()
    REAL_VALUES = auto()
    IMAG_VALUES = auto()


class DisplacementDataType(StrEnum):
    U_SUM = auto()
    U_X = auto()
    U_Y = auto()
    U_Z = auto()
    V_SUM = auto()
    V_X = auto()
    V_Y = auto()
    V_Z = auto()
    A_SUM = auto()
    A_X = auto()
    A_Y = auto()
    A_Z = auto()


class StressDataType(StrEnum):
    ABSOLUTE_ANIMATION = auto()
    NON_ABSOLUTE_ANIMATION = auto()
    ABSOLUTE_VALUES = auto()
    REAL_VALUES = auto()
    IMAG_VALUES = auto()


class StressType(IntEnum):
    NORMAL_STRESS_X = 0
    NORMAL_STRESS_Y = 1
    NORMAL_STRESS_Z = 2
    SHEAR_STRESS_XY = 3
    SHEAR_STRESS_XZ = 4
    SHEAR_STRESS_YZ = 5
    VON_MISES_STRESS = 6
    TRESCA_STRESS = 7
    MAXIMUM_PRINCIPAL_STRESS_1 = 8
    MAXIMUM_PRINCIPAL_STRESS_2 = 9
    MAXIMUM_PRINCIPAL_STRESS_3 = 10

    def get_stress_label(self):
        match self:
            case self.NORMAL_STRESS_X:
                return "Normal stress x"
            case self.NORMAL_STRESS_Y:
                return "Normal stress y"
            case self.NORMAL_STRESS_Z:
                return "Normal stress z"
            case self.SHEAR_STRESS_XY:
                return "Shear stress xy"
            case self.SHEAR_STRESS_XZ:
                return "Shear stress xz"
            case self.SHEAR_STRESS_YZ:
                return "Shear stress yz"
            case self.VON_MISES_STRESS:
                return "von Mises stress"
            case self.TRESCA_STRESS:
                return "Tresca stress"
            case self.MAXIMUM_PRINCIPAL_STRESS_1:
                return "Max. principal stress 1"
            case self.MAXIMUM_PRINCIPAL_STRESS_2:
                return "Max. principal stress 2"
            case self.MAXIMUM_PRINCIPAL_STRESS_3:
                return "Max. principal stress 3"

    def is_normal_or_shear_stress(self):
        return self in [
            StressType.NORMAL_STRESS_X,
            StressType.NORMAL_STRESS_Y,
            StressType.NORMAL_STRESS_Z,
            StressType.SHEAR_STRESS_XY,
            StressType.SHEAR_STRESS_XZ,
            StressType.SHEAR_STRESS_YZ,
        ]

    def is_post_processed_stress(self):
        return self in [
            StressType.VON_MISES_STRESS,
            StressType.TRESCA_STRESS,
            StressType.MAXIMUM_PRINCIPAL_STRESS_1,
            StressType.MAXIMUM_PRINCIPAL_STRESS_2,
            StressType.MAXIMUM_PRINCIPAL_STRESS_3,
        ]


@dataclass(slots=True)
class NoPlotSetup:
    unit: str = "--"


@dataclass(slots=True)
class DisplacementFieldPlotSetupFrequency:
    phase: float
    index: int
    magnification_factor: float | None
    plot_type: DisplacementDataType
    unit: str = "--"
    n_diff: int = 0
    unit_factor: float = 1.0


@dataclass(slots=True)
class DisplacementFieldPlotSetupTime:
    time_index: int
    magnification_factor: float | None
    plot_type: DisplacementDataType
    n_diff: int = 0
    n_div: int | None = None
    spectral_lines: int | None = None
    unit: str = "--"
    unit_factor: float = 1.0
    reduced_loop_time: float | None = None


@dataclass(slots=True)
class StressFieldPlotSetupFrequency:
    phase: float
    index: int
    magnification_factor: float | None
    stress_type: StressType
    plot_type: StressDataType
    unit: str = "--"
    n_diff: int = 0
    unit_factor: float = 1.0


@dataclass(slots=True)
class StressFieldPlotSetupTime:
    time_index: int
    magnification_factor: float | None
    stress_type: StressType
    plot_type: StressDataType
    n_diff: int = 0
    n_div: int | None = None
    spectral_lines: int | None = None
    unit: str = "--"
    unit_factor: float = 1.0
    reduced_loop_time: float | None = None


@dataclass(slots=True)
class PressureFieldPlotSetupFrequency:
    phase: float
    index: int
    plot_type: PressurePlotType
    unit: str = "--"
    unit_factor: float = 1.0


@dataclass(slots=True)
class PressureFieldPlotSetupTime:
    time_index: int
    plot_type: PressurePlotType
    n_div: int | None = None
    spectral_lines: int | None = None
    unit: str = "--"
    unit_factor: float = 1.0
    reduced_loop_time: float | None = None


@dataclass(slots=True)
class AllowablePulsationForScrewCompressorsPlotSetup:
    plot_type: PressurePlotType
    unit: str = "--"
    n_div: int | None = None
    spectral_lines: int | None = None
    penalization_factor: int = 0


@dataclass(slots=True)
class DisplacementFieldPlotSetupStatic:
    phase: float
    magnification_factor: float | None
    plot_type: DisplacementDataType
    unit: str = "--"
    n_diff: int = 0
    unit_factor: float = 1.0


@dataclass(slots=True)
class StressFieldPlotSetupStatic:
    phase: float
    magnification_factor: float | None
    stress_type: StressType
    plot_type: StressDataType
    unit: str = "--"
    n_diff: int = 0
    unit_factor: float = 1.0


# Do not forget to add the type here
PlotSetup = Union[  # noqa: UP007
    NoPlotSetup,
    DisplacementFieldPlotSetupFrequency,
    DisplacementFieldPlotSetupTime,
    StressFieldPlotSetupFrequency,
    StressFieldPlotSetupTime,
    PressureFieldPlotSetupFrequency,
    PressureFieldPlotSetupTime,
    AllowablePulsationForScrewCompressorsPlotSetup,
    DisplacementFieldPlotSetupStatic,
    StressFieldPlotSetupStatic,
]

AcousticPlotSetups = Union[  # noqa: UP007
    PressureFieldPlotSetupFrequency,
    PressureFieldPlotSetupTime,
    AllowablePulsationForScrewCompressorsPlotSetup,
]

StructuralPlotSetups = Union[  # noqa: UP007
    DisplacementFieldPlotSetupFrequency,
    DisplacementFieldPlotSetupTime,
    StressFieldPlotSetupFrequency,
    StressFieldPlotSetupTime,
    DisplacementFieldPlotSetupStatic,
    StressFieldPlotSetupStatic,
]

FrequencyPlotSetups = Union[  # noqa: UP007
    DisplacementFieldPlotSetupFrequency,
    StressFieldPlotSetupFrequency,
    PressureFieldPlotSetupFrequency,
]

TimePlotSetups = Union[  # noqa: UP007
    DisplacementFieldPlotSetupTime,
    StressFieldPlotSetupTime,
    PressureFieldPlotSetupTime,
]

StaticPlotSetups = Union[  # noqa: UP007
    DisplacementFieldPlotSetupStatic,
    StressFieldPlotSetupStatic,
]
