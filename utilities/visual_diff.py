"""Visual regression testing utility using pixelmatch."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from PIL import Image

if TYPE_CHECKING:
    from utilities.settings import ArtifactPolicy

try:
    from pixelmatch import pixelmatch
except ImportError:  # pragma: no cover - optional dependency
    pixelmatch = None  # type: ignore


@dataclass(frozen=True)
class VisualDiffResult:
    """Result of a visual comparison."""

    similarity: float
    diff_pixels: int
    total_pixels: int
    passed: bool
    diff_image_path: Path | None = None

    @property
    def difference_ratio(self) -> float:
        """Ratio of different pixels to total (0.0 = identical)."""
        return self.diff_pixels / self.total_pixels if self.total_pixels else 0.0


class VisualDiff:
    """Visual regression testing using pixelmatch.

    Compares two PNG images and quantifies visual differences.
    """

    def __init__(
        self,
        threshold: float = 0.1,
        artifact_policy: ArtifactPolicy | None = None,
    ) -> None:
        """Initialize visual diff comparator.

        Args:
            threshold: Maximum allowed difference ratio (0.0-1.0).
                       Default 0.1 = 10% pixels can differ.
            artifact_policy: Optional artifact policy for config.
        """
        if pixelmatch is None:
            raise RuntimeError(
                "pixelmatch not installed. Install with: pip install pixelmatch"
            )

        if not 0.0 <= threshold <= 1.0:
            raise ValueError("threshold must be between 0.0 and 1.0")

        self.threshold = threshold
        self.artifact_policy = artifact_policy

    def compare(
        self,
        baseline_path: Path | str,
        current_path: Path | str,
        diff_output_path: Path | str | None = None,
    ) -> VisualDiffResult:
        """Compare two images and return visual diff result.

        Args:
            baseline_path: Path to baseline/reference image.
            current_path: Path to current/test image.
            diff_output_path: Optional path to save diff image.

        Returns:
            VisualDiffResult with similarity score and pass/fail.
        """
        baseline = Path(baseline_path)
        current = Path(current_path)

        if not baseline.exists():
            raise FileNotFoundError(f"Baseline image not found: {baseline}")
        if not current.exists():
            raise FileNotFoundError(f"Current image not found: {current}")

        # Load images
        img_baseline = Image.open(baseline).convert("RGBA")
        img_current = Image.open(current).convert("RGBA")

        # Ensure same dimensions
        if img_baseline.size != img_current.size:
            # Resize current to match baseline
            try:
                # Pillow >= 9.1.0
                resample = Image.Resampling.LANCZOS
            except AttributeError:
                # Pillow < 9.1.0
                resample = Image.LANCZOS  # type: ignore[attr-defined]
            img_current = img_current.resize(img_baseline.size, resample)

        width, height = img_baseline.size
        total_pixels = width * height

        # Convert to flat RGBA arrays (required by pixelmatch)
        # Format: [R1, G1, B1, A1, R2, G2, B2, A2, ...]
        baseline_data = list(img_baseline.getdata())
        current_data = list(img_current.getdata())

        baseline_flat = [v for pixel in baseline_data for v in pixel]
        current_flat = [v for pixel in current_data for v in pixel]

        # Allocate diff output array
        diff_flat: list[int | float] = [0] * (width * height * 4)

        # Run pixelmatch - returns number of different pixels
        diff_pixels = pixelmatch(
            img1=baseline_flat,
            img2=current_flat,
            width=width,
            height=height,
            output=diff_flat,
            threshold=0.1,  # Per-pixel threshold
        )

        similarity = 1.0 - (diff_pixels / total_pixels)
        passed = similarity >= (1.0 - self.threshold)

        # Save diff image if requested
        diff_path: Path | None = None
        if diff_output_path:
            diff_path = Path(diff_output_path)
            diff_path.parent.mkdir(parents=True, exist_ok=True)
            # Convert flat diff array back to image (bytes expects ints 0-255)
            diff_bytes = bytes(int(v) for v in diff_flat)
            diff_img = Image.frombytes("RGBA", (width, height), diff_bytes)
            diff_img.save(diff_path)

        return VisualDiffResult(
            similarity=similarity,
            diff_pixels=diff_pixels,
            total_pixels=total_pixels,
            passed=passed,
            diff_image_path=diff_path,
        )

    def attach_to_allure(
        self,
        result: VisualDiffResult,
        test_name: str,
    ) -> None:
        """Attach visual diff results to Allure report.

        Args:
            result: VisualDiffResult from compare().
            test_name: Test name for attachment naming.
        """
        try:
            import allure
        except ImportError:
            return

        allure.attach(
            f"Similarity: {result.similarity:.4f}\n"
            f"Diff pixels: {result.diff_pixels}/{result.total_pixels}\n"
            f"Threshold: {self.threshold}\n"
            f"Passed: {result.passed}",
            name=f"VisualDiff_{test_name}",
            attachment_type=allure.attachment_type.TEXT,
        )

    @classmethod
    def from_settings(cls) -> VisualDiff:
        """Create VisualDiff using threshold from artifact policy."""
        from utilities.settings import get_settings

        settings = get_settings()
        # Support env var override
        threshold = float(os.environ.get("ARTIFACT_VISUAL_THRESHOLD", settings.artifact_policy.retention_days / 100))
        threshold = max(0.0, min(1.0, threshold))  # Clamp to [0, 1]
        return cls(threshold=threshold, artifact_policy=settings.artifact_policy)
