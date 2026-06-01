import shutil
from pathlib import Path

from cocotb_tools.runner import get_runner

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).parent
SOURCES = [
    ROOT / "src" / "jtag_pkg.vhdl",
    ROOT / "src" / "tap_fsm.vhdl",
]


def test_tap_fsm():
    runner = get_runner("ghdl")
    build_dir = HERE / "_sim_build"
    shutil.rmtree(build_dir, ignore_errors=True)
    runner.build(
        sources=SOURCES,
        hdl_toplevel="tap_fsm",
        always=True,
        build_dir=build_dir,
        build_args=["--std=08"]
    )
    runner.test(
        hdl_toplevel="tap_fsm",
        test_module="tap_fsm",
        build_dir=build_dir,
        elab_args=["--std=08"],
        test_args=["--std=08"],
        plusargs=[f"--wave={build_dir}/tap_fsm.ghw"],
    )