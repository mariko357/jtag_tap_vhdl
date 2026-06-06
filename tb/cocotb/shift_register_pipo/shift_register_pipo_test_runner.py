from pathlib import Path

import pytest
from cocotb_tools.runner import get_runner

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).parent
SOURCES = [ROOT / "src" / "sreg_serial_parallel.vhdl"]

RESET_PATTERNS = ["zeros", "ones", "alt10", "alt01", "half1"]


def _reset_value(pattern: str, n: int) -> str:
    match pattern:
        case "zeros": return "0" * n
        case "ones":  return "1" * n
        case "alt10": return ("10" * n)[:n]
        case "alt01": return ("01" * n)[:n]
        case "half1": return "1" * ((n + 1) // 2) + "0" * (n // 2)


@pytest.mark.parametrize("reset_pattern", RESET_PATTERNS)
@pytest.mark.parametrize("n", [1, 2, 16, 32])
def test_shift_register_pipo(n, reset_pattern):
    reset_val = _reset_value(reset_pattern, n)
    runner = get_runner("ghdl")
    build_dir = HERE / f"_sim_build_N{n}_{reset_pattern}"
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
        parameters={"N": n, "RESET_VALUE": reset_val},
        extra_env={"RESET_VALUE": reset_val},
        plusargs=[f"--wave={build_dir}/shift_register_pipo_N{n}_{reset_pattern}.ghw"],
    )