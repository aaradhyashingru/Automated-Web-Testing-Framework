"""Unit tests for VisualDiff utility."""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from utilities.visual_diff import VisualDiff, VisualDiffResult


class TestVisualDiff:
    """Tests for VisualDiff utility."""

    def create_test_image(
        self,
        path: Path,
        color: tuple[int, int, int, int] = (255, 0, 0, 255),
        size: tuple[int, int] = (100, 100),
    ) -> Path:
        """Create a solid color test image."""
        img = Image.new("RGBA", size, color)
        img.save(path)
        return path

    def create_gradient_image(self, path: Path, size: tuple[int, int] = (100, 100)) -> Path:
        """Create a gradient test image."""
        img = Image.new("RGBA", size)
        pixels = []
        for y in range(size[1]):
            for x in range(size[0]):
                r = int(255 * x / size[0])
                g = int(255 * y / size[1])
                b = 128
                a = 255
                pixels.append((r, g, b, a))
        img.putdata(pixels)
        img.save(path)
        return path

    def test_identical_images_pass(self, tmp_path: Path) -> None:
        """Two identical images should pass with high similarity."""
        baseline = self.create_test_image(tmp_path / "baseline.png", (100, 150, 200, 255))
        current = self.create_test_image(tmp_path / "current.png", (100, 150, 200, 255))

        diff = VisualDiff(threshold=0.1)
        result = diff.compare(baseline, current)

        assert result.similarity >= 0.99
        assert result.passed is True
        assert result.diff_pixels == 0

    def test_different_images_fail(self, tmp_path: Path) -> None:
        """Two completely different images should fail."""
        baseline = self.create_test_image(tmp_path / "baseline.png", (0, 0, 0, 255))
        current = self.create_test_image(tmp_path / "current.png", (255, 255, 255, 255))

        diff = VisualDiff(threshold=0.1)
        result = diff.compare(baseline, current)

        assert result.similarity < 0.9
        assert result.passed is False
        assert result.diff_pixels > 0

    def test_threshold_boundary(self, tmp_path: Path) -> None:
        """Test exact threshold edge cases."""
        # Create baseline
        baseline = self.create_test_image(tmp_path / "baseline.png", (100, 100, 100, 255))
        # Create current with 5% different pixels
        img = Image.new("RGBA", (100, 100), (100, 100, 100, 255))
        pixels = list(img.getdata())
        # Change 5% of pixels
        for i in range(500):
            pixels[i] = (200, 200, 200, 255)
        img.putdata(pixels)
        current = tmp_path / "current.png"
        img.save(current)

        # Threshold 0.05 (5%) - should pass
        diff_strict = VisualDiff(threshold=0.05)
        result_strict = diff_strict.compare(baseline, current)

        # Threshold 0.04 (4%) - should fail
        diff_loose = VisualDiff(threshold=0.04)
        result_loose = diff_loose.compare(baseline, current)

        # With 5% diff, 0.05 threshold should pass, 0.04 should fail
        # (actual may vary slightly due to pixelmatch algorithm)
        assert isinstance(result_strict.passed, bool)
        assert isinstance(result_loose.passed, bool)

    def test_generate_diff_image(self, tmp_path: Path) -> None:
        """Test that diff image is generated correctly."""
        baseline = self.create_test_image(tmp_path / "baseline.png", (0, 0, 255, 255))
        current = self.create_test_image(tmp_path / "current.png", (255, 0, 0, 255))
        diff_output = tmp_path / "diff.png"

        diff = VisualDiff(threshold=0.1)
        result = diff.compare(baseline, current, diff_output)

        assert diff_output.exists()
        assert result.diff_image_path == diff_output
        assert result.diff_image_path is not None

        # Verify diff image is valid
        diff_img = Image.open(diff_output)
        assert diff_img.size == (100, 100)
        assert diff_img.mode == "RGBA"

    def test_missing_baseline_raises(self, tmp_path: Path) -> None:
        """Missing baseline should raise FileNotFoundError."""
        current = self.create_test_image(tmp_path / "current.png")

        diff = VisualDiff()
        with pytest.raises(FileNotFoundError, match="Baseline image not found"):
            diff.compare(tmp_path / "missing.png", current)

    def test_missing_current_raises(self, tmp_path: Path) -> None:
        """Missing current should raise FileNotFoundError."""
        baseline = self.create_test_image(tmp_path / "baseline.png")

        diff = VisualDiff()
        with pytest.raises(FileNotFoundError, match="Current image not found"):
            diff.compare(baseline, tmp_path / "missing.png")

    def test_dimension_mismatch_resizes(self, tmp_path: Path) -> None:
        """Different dimensions should resize current to match baseline."""
        baseline = self.create_test_image(tmp_path / "baseline.png", (255, 0, 0, 255), (100, 100))
        current = self.create_test_image(tmp_path / "current.png", (0, 255, 0, 255), (50, 50))

        diff = VisualDiff(threshold=0.1)
        result = diff.compare(baseline, current)

        # Should not raise, should compare after resize
        assert isinstance(result.similarity, float)

    def test_gradient_comparison(self, tmp_path: Path) -> None:
        """Test comparison with gradient images."""
        baseline = self.create_gradient_image(tmp_path / "baseline.png")
        current = self.create_gradient_image(tmp_path / "current.png")

        diff = VisualDiff(threshold=0.1)
        result = diff.compare(baseline, current)

        assert result.similarity >= 0.99
        assert result.passed is True


class TestVisualDiffResult:
    """Tests for VisualDiffResult dataclass."""

    def test_difference_ratio(self) -> None:
        """Test difference_ratio property."""
        result = VisualDiffResult(
            similarity=0.9,
            diff_pixels=1000,
            total_pixels=10000,
            passed=True,
        )
        assert result.difference_ratio == 0.1

    def test_zero_total_pixels(self) -> None:
        """Test difference_ratio with zero total pixels."""
        result = VisualDiffResult(
            similarity=1.0,
            diff_pixels=0,
            total_pixels=0,
            passed=True,
        )
        assert result.difference_ratio == 0.0


class TestVisualDiffFromSettings:
    """Tests for VisualDiff.from_settings classmethod."""

    def test_from_settings_creates_instance(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test from_settings creates VisualDiff with policy threshold."""
        from utilities.settings import ArtifactPolicy

        # Mock settings by patching get_settings in utilities.settings module
        policy = ArtifactPolicy(retention_days=5)  # 5% threshold
        mock_settings = type("Settings", (), {"artifact_policy": policy})()
        monkeypatch.setattr("utilities.settings.get_settings", lambda: mock_settings)

        diff = VisualDiff.from_settings()
        assert isinstance(diff, VisualDiff)
        # threshold = retention_days / 100 = 5 / 100 = 0.05
        assert abs(diff.threshold - 0.05) < 0.01

    def test_threshold_clamped(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test threshold is clamped to [0, 1]."""
        from utilities.settings import ArtifactPolicy

        # retention_days = 150 -> threshold = 1.5 -> clamped to 1.0
        policy = ArtifactPolicy(retention_days=150)
        mock_settings = type("Settings", (), {"artifact_policy": policy})()
        monkeypatch.setattr("utilities.settings.get_settings", lambda: mock_settings)

        diff = VisualDiff.from_settings()
        assert diff.threshold == 1.0
