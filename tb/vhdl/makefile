# ghdl
GHDL_CMD = ghdl
GHDL_FLAGS  = -fsynopsys --std=08

GTKWAVE_CMD = gtkwave

WORKDIR = waves

SRC_DIR = ../../src
PKG = $(SRC_DIR)/jtag_pkg.vhdl
SRC = $(SRC_DIR)/tap_fsm.vhdl
TBS_SRC = fsm_tb.vhdl

TBS = $(basename $(TBS_SRC))
OUT_WAVES = $(addprefix $(WORKDIR)/,$(TBS))


.PHONY: sim clean show

$(WORKDIR):
	mkdir -p $(WORKDIR)

analyze: $(WORKDIR)
	$(GHDL_CMD) -a $(GHDL_FLAGS) $(PKG)
	$(GHDL_CMD) -a $(GHDL_FLAGS) $(SRC) $(TBS_SRC)

$(OUT_WAVES): analyze
	$(GHDL_CMD) -e $(GHDL_FLAGS) $(notdir $@)
	$(GHDL_CMD) -r $(GHDL_FLAGS) $(notdir $@) --vcd=$@.vcd --wave=$@.ghw

sim: $(OUT_WAVES)

show: sim
	$(GTKWAVE_CMD) -f $(OUT_WAVES).ghw &


clean:
	rm -rf $(WORKDIR)