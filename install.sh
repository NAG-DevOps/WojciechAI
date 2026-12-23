#!/bin/sh
# Install a specific published WojAI release into an isolated user environment.
set -eu

if [ "$#" -ne 1 ]; then
    echo "Usage: sh install.sh vMAJOR.MINOR.PATCH" >&2
    exit 2
fi

tag=$1
command -v python3 >/dev/null 2>&1 || { echo "Python 3.11+ is required." >&2; exit 1; }
command -v curl >/dev/null 2>&1 || { echo "curl is required." >&2; exit 1; }

python3 - "$tag" <<'PY'
import re
import sys

if sys.version_info < (3, 11):
    sys.exit("Python 3.11 or newer is required.")
if not re.fullmatch(r"v(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)", sys.argv[1]):
    sys.exit("Expected a release tag such as v0.1.0.")
PY

: "${HOME:?HOME must be set}"
version=${tag#v}
root="$HOME/.local/share/wojai/venvs"
bindir="$HOME/.local/bin"
link="$bindir/wojai"
wheel="wojciechai-${version}-py3-none-any.whl"
release="https://github.com/NAG-DevOps/WojciechAI/releases/download/$tag"

# Never replace an unrelated command.
if [ -L "$link" ]; then
    case "$(readlink "$link")" in
        "$root"/*/bin/wojai) ;;
        *) echo "Refusing to replace unrelated symlink: $link" >&2; exit 1 ;;
    esac
elif [ -e "$link" ]; then
    echo "Refusing to replace existing file: $link" >&2
    exit 1
fi

tmp=$(mktemp -d "${TMPDIR:-/tmp}/wojai-install.XXXXXXXX")
cleanup() {
    rm -f "$tmp/$wheel" "$tmp/SHA256SUMS"
    rmdir "$tmp"
}
trap cleanup EXIT

curl --fail --silent --show-error --location --proto '=https' --proto-redir '=https' \
    --output "$tmp/$wheel" "$release/$wheel"
curl --fail --silent --show-error --location --proto '=https' --proto-redir '=https' \
    --output "$tmp/SHA256SUMS" "$release/SHA256SUMS"

# Verify the wheel against the release's checksum before invoking pip.
python3 - "$tmp/$wheel" "$tmp/SHA256SUMS" <<'PY'
import hashlib
import pathlib
import sys

wheel = pathlib.Path(sys.argv[1])
checksums = pathlib.Path(sys.argv[2]).read_text(encoding="utf-8").splitlines()
matches = [line.split(maxsplit=1)[0] for line in checksums
           if len(line.split(maxsplit=1)) == 2
           and line.split(maxsplit=1)[1].lstrip("*") == wheel.name]
digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
if len(matches) != 1 or matches[0].lower() != digest:
    sys.exit("Wheel checksum verification failed.")
PY

mkdir -p "$root" "$bindir"
venv=$(mktemp -d "$root/$version.XXXXXXXX")
echo "Installing $tag into $venv"
python3 -m venv "$venv"
"$venv/bin/python" -m pip install --disable-pip-version-check "$tmp/$wheel"
"$venv/bin/wojai" --help >/dev/null

# Stage the symlink on the same filesystem so upgrades replace it atomically.
staging=$(mktemp -d "$bindir/.wojai-install.XXXXXXXX")
ln -s "$venv/bin/wojai" "$staging/wojai"
mv -f "$staging/wojai" "$link"
rmdir "$staging"

echo "Installed $tag. Run $link --help"
echo "Add $bindir to PATH if the wojai command is not found."
