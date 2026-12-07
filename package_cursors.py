"""Package Tuxedo Gentleman Cursors with project-relative paths."""

from zipfile import ZipFile, ZIP_DEFLATED
import json

from build_cursors import ROOT, MASTER_DIR, PROJECT_ID, PROJECT_NAME


def package():
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("project_name") != PROJECT_ID or manifest.get("display_name") != PROJECT_NAME:
        raise ValueError("Project metadata is out of date. Run build_cursors.py first.")
    files = [ROOT / state["file"] for state in manifest["states"]]
    files += [ROOT / name for name in (
        "README.md", "使用说明.txt", "双击安装.bat", "install-cursors.ps1", "右键安装.inf",
        "manifest.json", "状态映射表.csv", "总览.png", "热点总览.png", "小尺寸预览.png",
        "build_cursors.py", "verify_cursors.py", "package_cursors.py", "requirements.txt",
        "cursor_assets/validation.json",
    )]
    files += [MASTER_DIR / state["master"] for state in manifest["states"]]
    files.append(MASTER_DIR / "README.md")
    for path in files:
        if not path.is_file():
            raise FileNotFoundError(path)
    output = ROOT / f"{PROJECT_ID}.zip"
    temporary = output.with_suffix(".tmp.zip")
    try:
        with ZipFile(temporary, "w", compression=ZIP_DEFLATED) as archive:
            for path in files:
                archive.write(path, f"{PROJECT_ID}/{path.relative_to(ROOT).as_posix()}")
        with ZipFile(temporary) as archive:
            if archive.testzip() is not None:
                raise ValueError("Archive integrity check failed")
        temporary.replace(output)
    finally:
        temporary.unlink(missing_ok=True)
    print(f"Packaged {len(files)} files: {output.name}")


if __name__ == "__main__":
    package()
