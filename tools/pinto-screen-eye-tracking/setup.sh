#!/usr/bin/env bash
set -euo pipefail
pinto_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
pinto_clone="$pinto_root/.runtime/upstream"
pinto_revision=48b7e3794ba1d96224b9acd16fe5bc30f105206c
export npm_config_cache="$pinto_root/.runtime/npm-cache"
export ELECTRON_CACHE="$pinto_root/.runtime/electron-cache"
mkdir -p "$pinto_root/.runtime"
node -e 'const [major,minor]=process.versions.node.split(".").map(Number); if(major<22||(major===22&&minor<12))process.exit(1)' || {
  printf 'Se requiere Node.js 22.12 o posterior.\n' >&2; exit 1;
}
if [[ ! -d "$pinto_clone/.git" ]]; then
  git clone --no-checkout https://github.com/PINTO0309/screen-eye-tracking.git "$pinto_clone"
  git -C "$pinto_clone" checkout --detach "$pinto_revision"
fi
python3 "$pinto_root/prepare_models.py"
npm install --prefix "$pinto_root/.runtime/bootstrap" --ignore-scripts --no-audit --no-fund pnpm@10.33.0
pinto_pnpm="$pinto_root/.runtime/bootstrap/node_modules/.bin/pnpm"
cd "$pinto_clone"
"$pinto_pnpm" install --frozen-lockfile --ignore-scripts --store-dir "$pinto_root/.runtime/store"
node node_modules/electron/install.js
"$pinto_pnpm" run build
"$pinto_pnpm" run typecheck
"$pinto_pnpm" test
bash "$pinto_root/run.sh" --check
node "$pinto_root/check_models.cjs"
printf '\nPreparado sin abrir la cámara. Ejecuta run.sh --diagonal 15.6 o --diagonal 14.\n'
