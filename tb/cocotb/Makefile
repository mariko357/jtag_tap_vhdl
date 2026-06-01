.PHONY: all clean

all:
	uv run pytest shift_register/shift_register_test_runner.py tap_fsm/tap_fsm_test_runner.py

clean:
	find . -name "_sim_build*" -type d -exec rm -rf {} + ; \
	find . -name "results*.xml" -delete ; \
	find . -name "*.ghw" -delete