"""Package a clean, administrator-manifested Windows folder build."""
from pathlib import Path
from hashlib import sha256
from importlib import metadata
import sys
import zipfile

from version_gate import VERSION


def notices():
    base = Path(sys.base_prefix)
    for title, rel in [
        ("Python", "LICENSE.txt"),
        ("Tk", "tcl/tk8.6/license.terms"),
        ("Tcl", "tcl/tcl8.6/license.terms"),
    ]:
        path = base / rel
        if path.is_file():
            yield title + ".txt", path
    for name in ("numpy", "opencv-python", "PyInstaller", "PyYAML"):
        try:
            dist = metadata.distribution(name)
        except metadata.PackageNotFoundError:
            if name == "PyYAML":
                continue
            raise
        for entry in dist.files or []:
            if ".dist-info/" in str(entry) and entry.name.startswith(("LICENSE", "COPYING")):
                yield name + "-" + entry.name, Path(dist.locate_file(entry))


def pack():
    root = Path(__file__).resolve().parent
    folder = root / "dist" / "EpicSeven-RTA-Recorder"
    exe = folder / "실레나 자동 기록기.exe"
    if b'level="requireAdministrator"' not in exe.read_bytes():
        raise ValueError("Expected a Windows administrator manifest")
    for name in ["stats_seed.json", "world_stats16.js", "world_stats16.tpl",
                 "world_stats16.css", "vision_data.npz", "ban_data.npz",
                 "live_data.npz", "stat_read.npz"]:
        if (folder / "_internal" / name).read_bytes() != (root / name).read_bytes():
            raise ValueError("Rebuild for updated asset " + name)
    files = []
    for item in sorted(folder.rglob("*")):
        if item.is_symlink():
            raise ValueError("Unexpected symlink " + str(item))
        if not item.is_file():
            continue
        rel = item.relative_to(folder)
        if item != exe and rel.parts[0] != "_internal":
            raise ValueError("Unexpected output " + str(item))
        if item.name in ("arena_matches.js", "arena_revision.js") or (
            item.suffix.lower() in (".json", ".html", ".csv", ".jpg", ".jpeg", ".png")
            and rel.as_posix() != "_internal/stats_seed.json"
        ):
            raise ValueError("Unrecognized data file " + str(item))
        files.append((item, rel.as_posix()))
    files.append((root / "사용법.txt", "사용법.txt"))
    files.extend((p, "notices/" + n) for n, p in notices())
    out = root / "release" / f"{folder.name}-v{VERSION}-win64.zip"
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for item, name in files:
            archive.write(item, folder.name + "/" + name)
    with zipfile.ZipFile(out) as archive:
        if len(archive.namelist()) != len(set(archive.namelist())) or archive.testzip():
            raise ValueError("Invalid release ZIP")
    digest = sha256(out.read_bytes()).hexdigest()
    (out.parent / "SHA256SUMS.txt").write_text(digest + "  " + out.name + "\n", encoding="ascii")
    print(out, out.stat().st_size, digest)


if __name__ == "__main__":
    pack()
