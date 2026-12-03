"""Case-viewer use cases: browse BraTS cases and fetch their volumes."""

from __future__ import annotations

from ml.core.volumes import region_volumes_cm3

from ..domain.cases import (
    CaseSummary,
    ExpertSegmentation,
    VolumeFile,
    VolumeKind,
    rounded_volumes,
)
from ..domain.errors import NotFoundError
from .ports import CaseSource


def _summarize(case_id: str, expert: ExpertSegmentation) -> CaseSummary:
    """Per-region expert volumes in cm3 with their total."""
    volumes, total = rounded_volumes(region_volumes_cm3(expert.labels, expert.spacing))
    return CaseSummary(
        case_id=case_id,
        slices=expert.slices,
        volumes_cm3=volumes,
        total_cm3=total,
    )


class CaseViewerService:
    """Serve the sample cases: summaries and downloadable volumes."""

    def __init__(self, cases: CaseSource) -> None:
        """Wire the case source; summaries are cached per case."""
        self._cases = cases
        self._summaries: dict[str, CaseSummary] = {}

    def list_cases(self) -> list[CaseSummary]:
        """All readable cases, largest total tumor volume first."""
        summaries = []
        for case_id in self._cases.case_ids():
            try:
                summaries.append(self._summary(case_id))
            except NotFoundError:
                continue
        summaries.sort(key=lambda summary: summary.total_cm3, reverse=True)
        return summaries

    def get_volume(self, case_id: str, kind: VolumeKind) -> VolumeFile:
        """A NIfTI volume to download; ``pred`` exists only after segmentation.

        Raises:
            NotFoundError: If the case, volume, or predicted mask is missing.
        """
        if kind == "pred":
            data = self._cases.mask_bytes(case_id)
            if data is None:
                raise NotFoundError("case not segmented")
            return VolumeFile(filename=f"{case_id}_pred.nii", source=data)
        return VolumeFile(
            filename=f"{case_id}_{kind}.nii.gz",
            source=self._cases.volume_path(case_id, kind),
        )

    def _summary(self, case_id: str) -> CaseSummary:
        """The case summary, computed once."""
        if case_id not in self._summaries:
            expert = self._cases.expert_segmentation(case_id)
            self._summaries[case_id] = _summarize(case_id, expert)
        return self._summaries[case_id]
