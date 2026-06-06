import shutil
from pathlib import Path

from cocotb_tools.runner import get_runner

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).parent
SOURCES = [
    ROOT / "src" / "jtag_pkg.vhdl",
    ROOT / "src" / "ir_decoder.vhdl",
]


def test_ir_decoder():
    runner = get_runner("ghdl")
    build_dir = HERE / "_sim_build"
    shutil.rmtree(build_dir, ignore_errors=True)
    runner.build(
        sources=SOURCES,
        hdl_toplevel="ir_decoder",
        always=True,
        build_dir=build_dir,
        build_args=["--std=08"],
    )
    runner.test(
        hdl_toplevel="ir_decoder",
        test_module="ir_decoder",
        build_dir=build_dir,
        elab_args=["--std=08"],
        test_args=["--std=08"],
        plusargs=[f"--wave={build_dir}/ir_decoder.ghw"],
    )
