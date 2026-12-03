"""Case-viewer use cases: browse BraTS cases, fetch volumes, fetch slices."""

from __future__ import annotations

from ml.core.volumes import region_volumes_cm3

from ..domain.cases import (
    CaseSlice,
    CaseSummary,
    ExpertSegmentation,
    VolumeFile,
    VolumeKind,
)
from ..domain.errors import NotFoundError
from .ports import CaseSource

_VOLUME_DECIMALS = 3


def _summarize(case_id: str, expert: ExpertSegmentation) -> CaseSummary:
    """Per-region expert volumes in cm3, rounded for display, with their total."""
    volumes = {
        name: round(value, _VOLUME_DECIMALS)
        for name, value in region_volumes_cm3(expert.labels, expert.spacing).items()
    }
    return CaseSummary(
        case_id=case_id,
        slices=expert.slices,
        volumes_cm3=volumes,
        total_cm3=round(sum(volumes.values()), _VOLUME_DECIMALS),
    )


class CaseViewerService:
    """Serve the sample cases: summaries, downloadable volumes, and slices."""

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

    def get_slice(self, case_id: str, z: int) -> CaseSlice:
        """One axial slice; ``z`` is clamped into ``[0, slices - 1]``.

        Raises:
            NotFoundError: If the case or one of its volumes is missing.
        """
        expert = self._cases.expert_segmentation(case_id)
        z = max(0, min(z, expert.slices - 1))
        return CaseSlice(
            slice_index=z,
            slices=expert.slices,
            base=self._cases.base_slice(case_id, z),
            labels=expert.labels[..., z],
        )

    def _summary(self, case_id: str) -> CaseSummary:
        """The case summary, computed once."""
        if case_id not in self._summaries:
            expert = self._cases.expert_segmentation(case_id)
            self._summaries[case_id] = _summarize(case_id, expert)
        return self._summaries[case_id]
