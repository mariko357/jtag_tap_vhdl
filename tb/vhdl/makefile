.PHONY: all clean

all:
	uv run --project ../cocotb pytest test_ghdl.py -v

clean:
	rm -f work-obj08.cf
	rm -rf waves