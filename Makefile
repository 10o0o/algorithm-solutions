UV ?= uv run --frozen
PY ?= $(UV) python
CXX ?= g++
CXXFLAGS ?= -std=c++20 -O2 -Wall -Wextra
ifeq ($(SAN),1)
SANFLAGS := -fsanitize=address,undefined -fno-omit-frame-pointer -g
else
SANFLAGS :=
endif
ROUTE_LANG ?= py
PLATFORM ?= atcoder
OFFSET ?= 200
BAND ?= 150
COUNT ?= 1

.PHONY: run stress route sync pick due stats test check

run:
	@if [ -z "$(FILE)" ]; then echo "Usage: make run FILE=<path.py|path.cpp> [IN=<input>] [SAN=1]"; exit 1; fi
	@case "$(FILE)" in \
		*.py) \
			if [ -n "$(IN)" ]; then $(PY) "$(FILE)" < "$(IN)"; else $(PY) "$(FILE)"; fi ;; \
		*.cpp) \
			mkdir -p .local && \
			$(CXX) $(CXXFLAGS) $(SANFLAGS) "$(FILE)" -o .local/run.out && \
			if [ -n "$(IN)" ]; then ./.local/run.out < "$(IN)"; else ./.local/run.out; fi ;; \
		*) \
			echo "Unsupported file extension: $(FILE) (expected .py or .cpp)"; exit 1 ;; \
	esac

stress:
	@if [ -z "$(SOL)" ] || [ -z "$(GEN)" ]; then echo "Usage: make stress SOL=<path> GEN=<path> [BRUTE=<path>] [CASES=100] [TIMEOUT=2.0] [CHECKER=<path>] [SAN=1]"; exit 1; fi
	$(PY) scripts/stress.py --sol "$(SOL)" --gen "$(GEN)" \
		$(if $(BRUTE),--brute "$(BRUTE)") \
		$(if $(CASES),--cases "$(CASES)") \
		$(if $(TIMEOUT),--timeout "$(TIMEOUT)") \
		$(if $(CHECKER),--checker "$(CHECKER)") \
		$(if $(filter 1,$(SAN)),--sanitize) \
		$(if $(SEED),--seed "$(SEED)") \
		$(if $(OUT_DIR),--out-dir "$(OUT_DIR)")

route:
	$(PY) scripts/companion_router.py --lang "$(ROUTE_LANG)" --open

sync:
	$(PY) scripts/sync_stats.py sync

pick:
	$(PY) scripts/sync_stats.py pick --platform "$(PLATFORM)" --offset "$(OFFSET)" --band "$(BAND)" --count "$(COUNT)" \
		$(if $(SEED),--seed "$(SEED)") \
		$(if $(BASE),--base "$(BASE)") \
		$(if $(filter 1,$(SHOW_TAGS)),--show-tags)

due:
	$(PY) scripts/tracker.py due

stats:
	$(PY) scripts/tracker.py stats

test:
	$(PY) -m unittest discover -s tests -v

check:
	$(PY) -m py_compile scripts/*.py lib/py/*.py tests/*.py
	$(PY) -m unittest discover -s tests -v
	$(PY) scripts/tracker.py validate
	$(PY) scripts/validate_notes.py
	$(CXX) $(CXXFLAGS) -fsyntax-only templates/cpp20.cpp
	uv lock --check
