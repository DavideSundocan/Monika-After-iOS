#!/bin/bash
# Builds Stockfish 8 (the version MAS ships) plus ios/stockfish/mas_stockfish.cpp
# into a static library.
#
# usage: build.sh <stockfish-src-dir> <output.a>
# CXX, CXXFLAGS and AR may be set to cross-compile (the iOS build does).
set -euo pipefail

src=$1
out=$2
here=$(cd "$(dirname "$0")" && pwd)
CXX=${CXX:-c++}
AR=${AR:-ar}

# Let the bridge free the hash table between games.
if ! grep -q "void release()" "$src/tt.h"; then
  perl -0pi -e 's/(  void clear\(\);\n)/$1  void release() { free(mem); mem = nullptr; clusterCount = 0; }\n/' "$src/tt.h"
fi
grep -q "void release()" "$src/tt.h" || { echo "could not patch tt.h"; exit 1; }

# Stockfish hands its position history to the search on each "go", which
# leaves it empty. It only runs once per program normally; here each game is
# a new session, so start every session with a fresh history.
if ! grep -q "MAS: fresh history" "$src/uci.cpp"; then
  perl -0pi -e 's/(\n  pos\.set\(StartFEN, false, &States->back\(\), Threads\.main\(\)\);)/\n  States = StateListPtr(new std::deque<StateInfo>(1)); \/\/ MAS: fresh history$1/' "$src/uci.cpp"
fi
grep -q "MAS: fresh history" "$src/uci.cpp" || { echo "could not patch uci.cpp"; exit 1; }

obj=$(mktemp -d)
flags="-std=c++11 -O3 -DNDEBUG -DIS_64BIT -fvisibility=default ${CXXFLAGS:-}"
# main.cpp is replaced by mas_stockfish.cpp; tbcore.cpp is #included by tbprobe.cpp.
files=$(ls "$src"/*.cpp | grep -v '/main\.cpp$')
pids=()
for f in $files "$src/syzygy/tbprobe.cpp" "$here/mas_stockfish.cpp"; do
  $CXX $flags -I"$src" -c "$f" -o "$obj/$(basename "${f%.cpp}").o" &
  pids+=($!)
done
for p in "${pids[@]}"; do wait "$p" || { echo "compile failed"; exit 1; }; done
n=$(ls "$obj"/*.o | wc -l)
[ "$n" -ge 20 ] || { echo "only $n objects built"; exit 1; }
rm -f "$out"
$AR rcs "$out" "$obj"/*.o
rm -rf "$obj"
echo "built $out from $n objects"
