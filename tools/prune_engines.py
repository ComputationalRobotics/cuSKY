"""Remove alternate solver implementations from the prepared direct-IPM tree."""
import re
import sys
from pathlib import Path

root = Path(sys.argv[1])
header = root / "cusky_direct.h"
source = header.read_text()
start = source.index("    static int v = -1;")
end = source.index("\n}", start)
header.write_text(source[:start] + "    return 1;" + source[end:])

# The compatibility entry points referenced by the upstream dispatcher report
# the unsupported method. Its alternative solve loops must not enter the build.
marker = "   /* cuSKY direct-only tripwire */"
pattern = re.compile(r"    if \(cusky_direct_only\(\)\) (cusky_direct_stop\([^\n;]+\);)" + re.escape(marker))
for path in root.glob("*.c"):
    source = path.read_text()
    if marker not in source:
        continue
    matches = list(pattern.finditer(source))
    if len(matches) != source.count(marker):
        raise ValueError(f"Unrecognized alternate solver entry in {path}")
    for match in reversed(matches):
        end = source.index("\n}", match.end())
        source = source[:match.start()] + "    " + match[1] + source[end:]
    path.write_text(source)
