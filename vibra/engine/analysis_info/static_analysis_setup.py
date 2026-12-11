from dataclasses import dataclass

from vibra.engine.analysis_info import AnalysisID
from vibra.utils.dataclass_utils import ignore_extra_kwargs


@ignore_extra_kwargs
@dataclass(kw_only=True)
class StaticAnalysisSetup:
    external_loads: bool = False
    self_weight_load: bool = False
    gravity_vector: list[float, float, float]
    analysis_id: int = AnalysisID.NO_ANALYSIS
    outdated_solution: bool = False

    def as_dict(self):
        return {
            "external_loads" : self.external_loads,
            "self_weight_load": self.self_weight_load,
            "gravity_vector" : self.gravity_vector,
            "outdated_solution" : self.outdated_solution,
        }