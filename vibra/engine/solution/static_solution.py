from copy import deepcopy
from functools import cached_property
from typing import override

import numpy as np

from vibra.engine import AnalysisID

from .common_solution import CommonSolution


class StaticSolution(CommonSolution):
    def __init__(
        self,
        analysis_id: AnalysisID,
        structural_solution: np.ndarray | None = None,
        displacement_dof: np.ndarray | None = None,
    ):
        if structural_solution is None:
            raise ValueError("A valid structural_solution must be provided")

        self.analysis_id = analysis_id

        self.structural_solution: np.ndarray | None = self._optional_immutable_array(structural_solution)
        self.displacement_dof: np.ndarray | None = self._optional_immutable_array(displacement_dof)
        super().__init__()

    @cached_property
    def iscomplex(self) -> bool:

        if (self.structural_solution is not None) and np.iscomplex(self.structural_solution):
            return True

        return False

    def copy(self):
        return deepcopy(self)

    @override
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, StaticSolution):
            return False

        return all(
            [
                self._compare_optional_arrays(self.structural_solution, other.structural_solution),
                self._compare_optional_arrays(self.displacement_dof, other.displacement_dof),
            ]
        )
