"""Resolve authoritative read-only API reference assets.

The source checkout keeps these files in their original repository locations.
The container image copies only the required files into ``/app/assets`` and
sets ``NLGCP_API_ASSETS_ROOT``. Missing or unreadable assets fail closed rather
than being silently replaced with empty catalogues or zero-valued summaries.
"""

from __future__ import annotations

from pathlib import Path, PurePosixPath

from nlgcp_api.config import settings

B04_STATION_CATALOGUE = "docs/research/b04_station_coordinate_catalogue.csv"
IGS20_STATION_CATALOGUE = "docs/research/igs20_2024_station_coordinate_catalogue.csv"
SECURITY_FINDINGS_REGISTER = "research/archive/validation/security_findings_register.json"
EXPERIMENTS_DIR = "research/archive/experiments"
DATASETS_DIR = "research/archive/datasets"
REQUIRED_ASSETS = (
    B04_STATION_CATALOGUE,
    IGS20_STATION_CATALOGUE,
    SECURITY_FINDINGS_REGISTER,
)


class AssetUnavailableError(RuntimeError):
    """Raised when a required read-only API asset is unavailable."""


def _source_checkout_root() -> Path | None:
    for parent in Path(__file__).resolve().parents:
        if all((parent / path).is_file() for path in REQUIRED_ASSETS):
            return parent
    return None


def get_assets_root() -> Path:
    """Return the configured or source-checkout asset root."""
    if settings.api_assets_root is not None:
        configured = settings.api_assets_root.expanduser()
        if not configured.is_dir():
            raise AssetUnavailableError("NLGCP_API_ASSETS_ROOT is not a directory")
        return configured.resolve()

    source_root = _source_checkout_root()
    if source_root is None:
        raise AssetUnavailableError(
            "NLGCP_API_ASSETS_ROOT is required when the source-checkout assets are absent"
        )
    return source_root


def require_asset(relative_path: str) -> Path:
    """Return one required asset, rejecting traversal and missing files."""
    relative = PurePosixPath(relative_path)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("asset path must be relative and must not traverse")

    root = get_assets_root()
    try:
        resolved = root.joinpath(*relative.parts).resolve(strict=True)
    except (FileNotFoundError, OSError) as exc:
        raise AssetUnavailableError(f"required API asset is unavailable: {relative}") from exc

    if not resolved.is_relative_to(root) or not resolved.is_file():
        raise AssetUnavailableError(f"required API asset is unavailable: {relative}")
    return resolved


def list_asset_jsons(relative_dir: str) -> list[Path]:
    """Return sorted ``*.json`` files under a packaged asset directory.

    Used for the experiment/dataset catalogue. Fails closed with
    ``AssetUnavailableError`` when the directory is absent (e.g. an image
    built before the catalogue was packaged) instead of returning empty data.
    """
    relative = PurePosixPath(relative_dir)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("asset path must be relative and must not traverse")
    root = get_assets_root()
    directory = root.joinpath(*relative.parts)
    if not directory.is_dir():
        raise AssetUnavailableError(f"required API asset directory is unavailable: {relative}")
    return sorted(directory.glob("*.json"))
