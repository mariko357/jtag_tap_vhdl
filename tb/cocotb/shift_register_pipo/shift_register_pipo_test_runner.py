from pathlib import Path

import pytest
from cocotb_tools.runner import get_runner

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).parent
SOURCES = [ROOT / "src" / "sreg_serial_parallel.vhdl"]


@pytest.mark.parametrize("n", [2 ** i for i in range(6)])
def test_shift_register_pipo(n):
    runner = get_runner("ghdl")
    build_dir = HERE / f"_sim_build_N{n}"
    runner.build(
        sources=SOURCES,
        hdl_toplevel="sreg_serial_parallel",
        always=True,
        build_dir=build_dir,
    )
    runner.test(
        hdl_toplevel="sreg_serial_parallel",
        test_module="shift_register_pipo",
        build_dir=build_dir,
        parameters={"N": n, "RESET_VALUE": "0" * n},
        plusargs=[f"--wave={build_dir}/shift_register_pipo_N{n}.ghw"],
    )