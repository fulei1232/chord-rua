"""Run from the repository root."""
import typst
from pathlib import Path
pdf,warnings=typst.compile_with_warnings('paper/main.typ',root='.')
for w in warnings: print(w)
Path('docs/ChordRUA.pdf').write_bytes(pdf)
