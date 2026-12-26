"""Compute powers of the SHA-3 pi/rho matrix over Z_5."""

from pathlib import Path

import numpy as np

MODULO = 5
OUT_FILE = (
    Path(__file__).resolve().parent.parent
    / "generated"
    / "hw08"
    / "powers_of_m"
)

if __name__ == "__main__":
    blocks = []
    # @@ powers_begin
    M = np.array([[0, 1], [2, 3]])
    powM = np.identity(2, dtype=int)
    for i in range(1, 25):
        powM = (powM @ M) % MODULO
        # @@ powers_end
        preStr = "{:2d}: ".format(i)
        blocks.append(f"{preStr} {np.array2string(powM, prefix=preStr)}")

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text("\n\n".join(blocks))
