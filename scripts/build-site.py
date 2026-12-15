#!/usr/bin/env python3
"""Build this repository's site using atm-bd's shared site builder."""

import os
from pathlib import Path

from atm_bd.site_build import main


if __name__ == "__main__":
    os.chdir(Path(__file__).resolve().parent.parent)
    main()
