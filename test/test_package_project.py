from pathlib import Path
import zipfile

from package_project import create_project_archive


def test_project_archive_excludes_secrets_environments_and_local_artifacts(
    tmp_path,
):
    project_root = tmp_path / "CivicCare-AI"
    archive_path = tmp_path / "share.zip"

    included_files = [
        "README.md",
        "app/main.py",
        ".env.example",
    ]
    excluded_files = [
        ".env",
        ".env.production",
        ".venv-1/pyvenv.cfg",
        ".git/config",
        "__pycache__/main.pyc",
        ".pytest_cache/v/cache/nodeids",
        "civiccare_local.db",
        ".vscode/settings.json",
        "backup.sql",
        "old-project.zip",
        "Thumbs.db",
    ]
    for relative_path in included_files + excluded_files:
        file_path = project_root / relative_path
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text("test data", encoding="utf-8")

    created_archive = create_project_archive(project_root, archive_path)

    assert created_archive == archive_path
    with zipfile.ZipFile(archive_path) as archive:
        entries = set(archive.namelist())

    for relative_path in included_files:
        assert (Path(project_root.name) / relative_path).as_posix() in entries
    for relative_path in excluded_files:
        assert (Path(project_root.name) / relative_path).as_posix() not in entries
