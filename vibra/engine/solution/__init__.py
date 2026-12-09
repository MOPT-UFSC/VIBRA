# isort:skip_file
from .harmonic_solution import HarmonicSolution
from .modal_solution import ModalSolution
from .static_solution import StaticSolution
from .lazy_harmonic_solution import LazyHarmonicSolution

Solution = HarmonicSolution | ModalSolution | StaticSolution | LazyHarmonicSolution

__all__ = [
    "Solution",
    "ModalSolution",
    "HarmonicSolution",
    "StaticSolution",
    "LazyHarmonicSolution",
]
