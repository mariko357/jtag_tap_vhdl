import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = ROOT / "src"
TB_DIR = Path(__file__).parent

GHDL = "ghdl"
FLAGS = ["--std=08", "-fsynopsys"]

SOURCES = [
    SRC_DIR / "jtag_pkg.vhdl",
    SRC_DIR / "tap_fsm.vhdl",
    SRC_DIR / "shift_register.vhdl",
    SRC_DIR / "tap.vhdl",
    TB_DIR / "fsm_tb.vhdl",
    TB_DIR / "shift_reg_tb.vhdl",
    TB_DIR / "tap_tb.vhdl",
]

TESTBENCHES = ["fsm_tb", "shift_reg_tb", "tap_tb"]


@pytest.fixture(scope="session")
def build_dir(tmp_path_factory):
    d = tmp_path_factory.mktemp("ghdl")
    subprocess.run([GHDL, "-a"] + FLAGS + [str(s) for s in SOURCES], cwd=d, check=True)
    return d


@pytest.mark.parametrize("tb", TESTBENCHES)
def test_ghdl(tb, build_dir):
    subprocess.run([GHDL, "-e"] + FLAGS + [tb], cwd=build_dir, check=True)
    subprocess.run(
        [GHDL, "-r"] + FLAGS + [tb, f"--wave={build_dir}/{tb}.ghw"],
        cwd=build_dir,
        check=True,
    )