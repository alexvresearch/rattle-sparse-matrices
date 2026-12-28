#!/bin/sh
# Compile this example against the caller's local checkouts. Builds run offline.
set -eu
if [ "$#" -eq 2 ]; then
    example=main
elif [ "$#" -eq 3 ] && [ "$3" = grouped ]; then
    example=grouped
else
    echo "Usage: $0 /path/to/rattle-machine-learning /path/to/rattle-linear-algebra [grouped]" >&2
    exit 2
fi
peer=$(cd "$1" && pwd -P)
linear=$(cd "$2" && pwd -P)
cd "$(dirname "$0")/../.."
. "$peer/toolchain.sh"
. "$peer/crates.sh"
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
mkdir -p "$stage/peer"
cp -R src "$stage/"
cp "examples/learning/$example.rt" "$stage/app.rt"
for name in crates.sh src $names; do
    if [ -d "$peer/$name/src" ]; then
        mkdir "$stage/peer/$name"
        cp -R "$peer/$name/src" "$stage/peer/$name/src"
    else
        cp -R "$peer/$name" "$stage/peer/"
    fi
done
for name in matrices rotations spectra squares; do
    mkdir -p "$stage/peer/linear-algebra/$name"
    cp -R "$linear/$name/src" "$stage/peer/linear-algebra/$name/"
done
COPYFILE_DISABLE=1 tar -cf - -C "$stage" src peer app.rt |
    with_rattle sh -ec '
        tar --no-same-owner --warning=no-unknown-keyword -xf -
        set -- build --unproved --crate-name app --output "$PWD/app" \
            --library-crates core,os,access,heap,global,alloc,std
        for dep in core os access heap global alloc std; do
            set -- "$@" "$dep=$RATTLE_HOME/lib/std/$dep/$dep.rti"
        done
        rattle "$@" $(cd peer && . ./crates.sh && links) \
            "sparse=$PWD/src/lib.rt,core,os,std" \
            "app=$PWD/app.rt,core,os,std,sparse,learning"
        exec timeout -k 3s 120s "$PWD/app"
    '
