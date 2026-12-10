import os
from pathlib import Path
import zipfile


PROJECT_ROOT = Path(__file__).resolve().parent
EXCLUDED_DIRECTORIES = {
    ".git",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".idea",
    ".vscode",
    "node_modules",
    "dist",
    "build",
    "coverage",
    "htmlcov",
    "logs",
    "uploads",
    "temp",
    "tmp",
}
EXCLUDED_SUFFIXES = {
    ".pyc",
    ".pyo",
    ".db",
    ".sqlite",
    ".sqlite3",
    ".dump",
    ".sql",
    ".log",
    ".zip",
}


def _is_environment_directory(name: str) -> bool:
    normalized = name.lower()
    return (
        normalized in {"env", "venv"}
        or normalized.startswith((".venv", "venv-", "env-"))
    )


def _should_exclude(path: Path, is_directory: bool) -> bool:
    if is_directory:
        return (
            path.name in EXCLUDED_DIRECTORIES
            or _is_environment_directory(path.name)
        )

    if path.name == ".coverage" or path.name.endswith(".coverage"):
        return True
    if path.name in {".DS_Store", "Thumbs.db"}:
        return True

    if path.name.startswith(".env") and path.name != ".env.example":
        return True

    return path.suffix.lower() in EXCLUDED_SUFFIXES


def create_project_archive(
    project_root: Path = PROJECT_ROOT,
    archive_path: Path | None = None,
) -> Path:
    project_root = project_root.resolve()
    archive_path = (
        archive_path.resolve()
        if archive_path is not None
        else project_root.parent / f"{project_root.name}.zip"
    )
    archive_path.parent.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(
        archive_path,
        mode="w",
        compression=zipfile.ZIP_DEFLATED,
    ) as archive:
        for current_directory, directories, filenames in os.walk(
            project_root,
            topdown=True,
        ):
            current_path = Path(current_directory)
            directories[:] = [
                name
                for name in directories
                if not (current_path / name).is_symlink()
                and not _should_exclude(
                    current_path / name,
                    is_directory=True,
                )
            ]

            for name in filenames:
                file_path = current_path / name
                if file_path.is_symlink() or file_path == archive_path:
                    continue
                if _should_exclude(file_path, is_directory=False):
                    continue

                relative_path = file_path.relative_to(project_root)
                archive_name = (
                    Path(project_root.name) / relative_path
                ).as_posix()
                archive.write(file_path, archive_name)

    return archive_path


if __name__ == "__main__":
    print(f"Project archive created: {create_project_archive()}")
