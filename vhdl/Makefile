# SFD-8 in VHDL: simulation with ghdl
#
#   make sim T=alu382     analyse everything, run tb/alu382_tb.vhd (entity alu382_tb)
#   make wave T=alu382    same, then open the waveform in gtkwave
#   make check            only analyse (syntax/type check) every file
#   make clean
#
# STOP is the simulated time limit (default 20ms): make sim T=pc STOP=1ms
#
# Unlike the lab Makefile, file order doesn't matter here: `ghdl -i` imports all
# files and `ghdl -m` analyses them in dependency order.

GHDL  = ghdl
FLAGS = --std=08 --workdir=build
SRC   = $(wildcard src/*.vhd)
TBS   = $(wildcard tb/*.vhd)
T    ?= alu382
STOP ?= 20ms

.PHONY: sim wave check clean

build:
	mkdir -p build

check: | build
	$(GHDL) -i $(FLAGS) $(SRC)
	$(GHDL) -a $(FLAGS) $(SRC)

sim: | build
	$(GHDL) -i $(FLAGS) $(SRC) $(TBS)
	$(GHDL) -m $(FLAGS) $(T)_tb
	$(GHDL) -r $(FLAGS) $(T)_tb --stop-time=$(STOP)

wave: | build
	$(GHDL) -i $(FLAGS) $(SRC) $(TBS)
	$(GHDL) -m $(FLAGS) $(T)_tb
	$(GHDL) -r $(FLAGS) $(T)_tb --stop-time=$(STOP) --wave=build/$(T).ghw
	gtkwave build/$(T).ghw

clean:
	rm -rf build *.o *.cf $(TBS:tb/%.vhd=%)
