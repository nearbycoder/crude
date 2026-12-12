# Source with a fresh scratch directory and the host triple. Export the
# selection once so nested builds share the same compiler and libraries.
if [[ -z ${OIL:-} && -z ${OIL_HOME:-} ]]; then
    tools/oil-snapshot.sh "$1/oil"
    export OIL_HOME="$1/oil"
    export OIL_ARM64=${OIL_ARM64:-"$OIL_HOME/bootstrap/seeds/oil-linux-arm64"}
fi
export OIL_HOME=${OIL_HOME:-../oil}
export OIL=${OIL:-"$OIL_HOME/bootstrap/seeds/oil-$2"}
