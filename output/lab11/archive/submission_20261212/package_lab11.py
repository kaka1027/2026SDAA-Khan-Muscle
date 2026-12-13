"""Build a Lab 11 submission from the recorded Git commit."""
from io import BytesIO
from pathlib import Path
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile


ARCHIVE = Path(__file__).resolve().parent
UPSTREAM = ARCHIVE / 'upstream'
REVISION = '1b16ea7909146366c5d60dfb3e50d98ca5f84db5'
PACKAGE = ARCHIVE / 'Lab11_KsMuscle_Runnable.zip'


def main():
    archived = subprocess.check_output(['git', 'archive', '--format=zip', REVISION], cwd=UPSTREAM)
    with ZipFile(BytesIO(archived)) as source, ZipFile(PACKAGE, 'w', ZIP_DEFLATED) as bundle:
        for entry in source.infolist():
            if not entry.is_dir():
                bundle.writestr(entry, source.read(entry))
        for filename in ('快速启动.md', 'Start_Windows.cmd'):
            bundle.write(ARCHIVE / filename, filename)

    with ZipFile(PACKAGE) as bundle:
        assert bundle.testzip() is None
        with ZipFile(BytesIO(archived)) as source:
            assert all(bundle.read(path) == source.read(path) for path in source.namelist() if not path.endswith('/'))
        print(f'{PACKAGE.name}: {len(bundle.namelist())} files; tracked files match {REVISION}.')


if __name__ == '__main__':
    main()
