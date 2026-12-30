#!/bin/sh
# Use a known Linear Algebra revision without modifying the caller's checkout.
set -eu
if [ "$#" -ne 1 ]; then
    echo "Usage: $0 /path/to/rattle-linear-algebra" >&2
    exit 2
fi
revision=032fffc70095f269f767327ad40e264403e80a55
bundle=$(mktemp)
trap 'rm -f "$bundle"' EXIT
git -C "$1" archive --format=tar --prefix=linear/ "$revision" crates.sh src '*/src/*.rt' > "$bundle"
cd "$(dirname "$0")/../.."
. ./toolchain.sh
COPYFILE_DISABLE=1 tar -rf "$bundle" src examples/projected/main.rt
with_rattle sh -ec '
    tar --no-same-owner --warning=no-unknown-keyword -xf -
    set -- build --unproved --crate-name app --output "$PWD/app" \
        --library-crates core,os,access,heap,global,alloc,std
    for dep in core os access heap global alloc std; do
        set -- "$@" "$dep=$RATTLE_HOME/lib/std/$dep/$dep.rti"
    done
    . ./linear/crates.sh
    rattle "$@" $(cd linear && links) \
        "sparse=$PWD/src/lib.rt,core,os,std" \
        "app=$PWD/examples/projected/main.rt,core,os,std,sparse,linear_algebra,$all"
    exec timeout -k 3s 120s "$PWD/app"
' < "$bundle"
