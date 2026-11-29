
"""
Cloud-compatible NCBI AMRFinderPlus adapter for ResistScan.

Installs the official Linux AMRFinderPlus 4.2.7 binary on first use,
downloads its database, and runs nucleotide FASTA analysis.

Designed for Streamlit Community Cloud (Linux).
"""

import json
import os
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
from pathlib import Path

import pandas as pd


AMRFINDER_VERSION = "4.2.7"
RELEASE_TAG = f"amrfinder_v{AMRFINDER_VERSION}"

INSTALL_DIR = (
    Path(os.environ.get("RESISTSCAN_AMRFINDER_DIR", "/tmp/resistscan_amrfinder"))
    / AMRFINDER_VERSION
)

EXECUTABLE = INSTALL_DIR / "amrfinder"
INSTALL_MARKER = INSTALL_DIR / ".installation_complete"


def _run(command, timeout=3600, cwd=None):
    """Run a command and raise a useful error if it fails."""

    result = subprocess.run(
        command,
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )

    if result.returncode != 0:
        details = (result.stderr or result.stdout or "No error details").strip()

        raise RuntimeError(
            f"Command failed: {' '.join(map(str, command))}\n{details[-5000:]}"
        )

    return result


def _download(url, destination):
    """Download a file with a user-agent."""

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "ResistScan/1.0"},
    )

    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    with urllib.request.urlopen(request, timeout=120) as response:
        with destination.open("wb") as output:
            shutil.copyfileobj(response, output)


def _get_release_asset():
    """Find the official Linux binary archive for the pinned release."""

    api_url = (
        "https://api.github.com/repos/ncbi/amr/releases/tags/"
        + RELEASE_TAG
    )

    request = urllib.request.Request(
        api_url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "ResistScan/1.0",
        },
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        release = json.loads(response.read().decode("utf-8"))

    assets = release.get("assets", [])

    for asset in assets:
        name = asset.get("name", "").lower()
        url = asset.get("browser_download_url", "")

        if "amrfinder_binaries" in name and url:
            return url

    raise RuntimeError(
        f"Could not find the AMRFinderPlus {AMRFINDER_VERSION} "
        "binary archive in the official NCBI release."
    )


def _check_system_dependencies():
    """Check that BLAST+ and HMMER are available."""

    required = ["blastp", "hmmsearch"]

    missing = [
        executable
        for executable in required
        if shutil.which(executable) is None
    ]

    if missing:
        raise RuntimeError(
            "Missing Linux dependencies: "
            + ", ".join(missing)
            + ". Check ResistScan/packages.txt."
        )


def _install_amrfinder():
    """Install the official AMRFinderPlus binary and its database."""

    if INSTALL_MARKER.exists() and EXECUTABLE.is_file():
        return

    INSTALL_DIR.mkdir(parents=True, exist_ok=True)

    _check_system_dependencies()

    archive = INSTALL_DIR / "amrfinder_binaries.tar.gz"
    asset_url = _get_release_asset()

    _download(asset_url, archive)

    try:
        with tarfile.open(archive, "r:gz") as tar:
            # Reject archive entries that attempt to escape INSTALL_DIR.
            root = INSTALL_DIR.resolve()

            for member in tar.getmembers():
                target = (INSTALL_DIR / member.name).resolve()

                if target != root and root not in target.parents:
                    raise RuntimeError(
                        "Unsafe path detected in AMRFinderPlus archive."
                    )

            tar.extractall(INSTALL_DIR)

    finally:
        if archive.exists():
            archive.unlink()

    # Locate the executable in the extracted archive.
    candidates = list(INSTALL_DIR.rglob("amrfinder"))

    candidates = [
        path for path in candidates
        if path.is_file() and os.access(path, os.X_OK)
    ]

    if not candidates:
        raise RuntimeError(
            "AMRFinderPlus executable was not found after extraction."
        )

    binary = candidates[0]

    # Keep the executable and its supporting files together.
    binary_dir = binary.parent

    if binary_dir != INSTALL_DIR:
        EXECUTABLE.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(binary, EXECUTABLE)

        # AMRFinderPlus may require files shipped beside its executable.
        for item in binary_dir.iterdir():
            if item.name == "amrfinder":
                continue

            destination = INSTALL_DIR / item.name

            if item.is_dir() and not destination.exists():
                shutil.copytree(item, destination)
            elif item.is_file() and not destination.exists():
                shutil.copy2(item, destination)
    else:
        EXECUTABLE.chmod(0o755)

    if not EXECUTABLE.is_file():
        raise RuntimeError("AMRFinderPlus installation failed.")

    # Download and index the official NCBI database.
    _run(
        [str(EXECUTABLE), "--update"],
        timeout=3600,
        cwd=INSTALL_DIR,
    )

    INSTALL_MARKER.write_text(
        f"AMRFinderPlus {AMRFINDER_VERSION} installed\n",
        encoding="utf-8",
    )


def ensure_amrfinder():
    """Ensure AMRFinderPlus and its database are ready."""

    if not INSTALL_MARKER.exists() or not EXECUTABLE.is_file():
        _install_amrfinder()

    _check_system_dependencies()

    return EXECUTABLE


def run_amrfinder(
    fasta_path,
    organism=None,
    include_plus=False,
    threads=2,
):
    """
    Run AMRFinderPlus on a nucleotide FASTA file.

    Parameters
    ----------
    fasta_path:
        Input nucleotide FASTA path.

    organism:
        Optional AMRFinderPlus organism group.

    include_plus:
        Whether to enable the optional --plus workflow.

    threads:
        Number of processing threads.

    Returns
    -------
    pandas.DataFrame
        AMRFinderPlus tab-separated output.
    """

    fasta_path = Path(fasta_path).resolve()

    if not fasta_path.is_file():
        raise FileNotFoundError(
            f"FASTA file not found: {fasta_path}"
        )

    executable = ensure_amrfinder()

    with tempfile.TemporaryDirectory(
        prefix="resistscan_amrfinder_"
    ) as temp_dir:

        output_file = Path(temp_dir) / "amrfinder_results.tsv"

        command = [
            str(executable),
            "--nucleotide",
            str(fasta_path),
            "--output",
            str(output_file),
            "--threads",
            str(max(1, int(threads))),
        ]

        if organism:
            command.extend([
                "--organism",
                str(organism),
            ])

        if include_plus:
            command.append("--plus")

        _run(
            command,
            timeout=3600,
            cwd=INSTALL_DIR,
        )

        if not output_file.exists():
            raise RuntimeError(
                "AMRFinderPlus completed without creating its output file."
            )

        try:
            return pd.read_csv(
                output_file,
                sep="\t",
                dtype=str,
                keep_default_na=False,
            )

        except pd.errors.EmptyDataError:
            return pd.DataFrame()


def get_amrfinder_version():
    """Return the installed AMRFinderPlus version information."""

    executable = ensure_amrfinder()

    result = _run(
        [str(executable), "--version"],
        timeout=30,
        cwd=INSTALL_DIR,
    )

    return (result.stdout or result.stderr).strip()

