.PHONY: all clean

TEST_SRCS = shift_register/shift_register_test_runner.py \
			tap_fsm/tap_fsm_test_runner.py \
			shift_register_pipo/shift_register_pipo_test_runner.py \
			ir_decoder/ir_decoder_test_runner.py \
			tap/tap_test_runner.py

all:
	uv run pytest $(TEST_SRCS)

clean:
	find . -name "_sim_build*" -type d -exec rm -rf {} + ; \
	find . -name "results*.xml" -delete ; \
	find . -name "*.ghw" -delete