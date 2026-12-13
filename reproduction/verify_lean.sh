#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ -n ${LEAN_BIN:-} ]]; then export PATH="$LEAN_BIN:$PATH"; fi
version=$(lean --version)
echo "$version"
[[ $version == *611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9* ]]
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export LEAN_PATH="$work" LEAN_NUM_THREADS=1 LEAN_ABORT_ON_PANIC=1
lean -j1 -DwarningAsError=true -o "$work/Lift.olean" Lift.lean | tee "$work/proof.log"
[[ $(grep -c axioms "$work/proof.log") == 5 ]]
if grep -q sorryAx "$work/proof.log"; then exit 1; fi
if [[ ${1:-} != --all ]]; then exit 0; fi
leanexport Lift -- Lift.disjoint Lift.characterize Lift.odd_iff Lift.lower_bound Lift.triangle Nat.div Nat.mod Nat.land Nat.lor Nat.xor Nat.shiftLeft Nat.shiftRight > "$work/theorems.ndjson"
cd "$work"
python3 -I -S -B - <<'PY'
import hashlib, json
from pathlib import Path
src = Path("theorems.ndjson")
print("SHA256", hashlib.sha256(src.read_bytes()).hexdigest())
Path("Nanoda.json").write_text(json.dumps({
    "export_file_path": src.name, "num_threads": 1,
    "permitted_axioms": ["propext", "Quot.sound", "Classical.choice"],
    "unpermitted_axiom_hard_error": True, "nat_extension": True,
    "string_extension": True, "print_success_message": True, "pp_to_stdout": True
}))
PY
for cmd in leanchecker leanchecker-paranoid; do
    echo "$cmd"
    "$cmd" --silent --from-export theorems.ndjson
done
echo "nanoda_bin"
nanoda_bin Nanoda.json 2>&1 | tee nanoda.log
grep -Eq '^Checked [0-9]+ declarations with no errors$' nanoda.log
for ax in propext Classical.choice Quot.sound; do
    grep -Fq "axiom $ax" nanoda.log
done
echo "lean4lean"
lean4lean --import theorems.ndjson
for cmd in con-leche con-ron; do
    echo "$cmd"
    "$cmd" --verified --jobs=1 theorems.ndjson
done
echo "Verification completed"
