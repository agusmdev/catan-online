"""``python -m app.engine``: build the library if needed and print its folder."""

import sys

from app.engine.build import BuildError, built_library_dir

if __name__ == "__main__":
    try:
        sys.stdout.write(f"{built_library_dir()}\n")
    except BuildError as exc:
        sys.exit(str(exc))
