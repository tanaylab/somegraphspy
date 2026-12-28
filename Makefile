NAME = somegraphspy

MAX_LINE_LENGTH = 120

ALL_SOURCE_FILES = $(shell git ls-files)

PY_SOURCE_FILES = $(filter %.py, $(ALL_SOURCE_FILES))

RST_SOURCE_FILES = $(filter-out docs/examples/%, $(filter %.rst, $(ALL_SOURCE_FILES)))

DOCS_SOURCE_FILES = $(filter-out docs/v0.2.0/%, $(filter docs/%, $(ALL_SOURCE_FILES)))

.DEFAULT_GOAL := help

define PRINT_HELP_PYSCRIPT
import re, sys

for line in sys.stdin:
	match = re.match(r'^([a-zA-Z_-]+):.*?## (.*)$$', line)
	if match:
		target, help = match.groups()
		print("%-20s %s" % (target, help.replace('TODO-', 'TODO')))
endef
export PRINT_HELP_PYSCRIPT

help:
	@python3 -c "$$PRINT_HELP_PYSCRIPT" < $(MAKEFILE_LIST)

clean: clean-make clean-build clean-pyc clean-test clean-docs  ## remove all build, test, coverage and Python artifacts

clean-make:
	rm -fr .make.*

clean-build:
	rm -fr dist/
	rm -fr .eggs/
	find . -name '*.egg-info' -exec rm -fr {} +
	find . -name '*.egg' -exec rm -f {} +

clean-pyc:
	find . -name .mypy_cache -exec rm -fr {} +
	find . -name '*.pyc' -exec rm -f {} +
	find . -name '*.pyo' -exec rm -f {} +
	find . -name '*~' -exec rm -f {} +
	find . -name '__pycache__' -exec rm -fr {} +

clean-test:
	rm -f .coverage
	rm -fr htmlcov/
	rm -fr .pytest_cache

clean-docs:
	rm -fr docs/v0.2.0

TODO = todo$()x

pc: $(TODO) ci staged  ## check everything before commit

ci: format vendored smells pytest docs browser-tests dist  ## check everything in a CI server

# In a full build, the check that everything is staged runs after the docs, which write files into the repository.
# This lets the stages run in parallel (`make -j pc`). A stage run by itself is not affected.
ifneq ($(filter pc ci,$(MAKECMDGOALS)),)
staged: docs
endif

staged:  ## check everything is staged for git commit
	@if git status . | grep -q 'Changes not staged\|Untracked files'; \
	then \
	    git status; \
	    echo 'There are unstaged changes (run `git add .`).'; \
	    false; \
	else true; \
	fi

format: trailingspaces longlines linebreaks backticks fstrings isort black flake8 juliaformat ## check code format

trailingspaces: .make.trailingspaces  ## check for trailing spaces

REAL_SOURCE_FILES = \
    $(filter-out %.png, \
    $(filter-out %.svg, \
    $(filter-out docs/v0.2.0/%, \
    $(filter-out docs/examples/%, \
    $(filter-out $(NAME)/vendored/%, \
    $(filter-out tests/export/%, \
    $(filter-out tests/fixtures/%, \
    $(ALL_SOURCE_FILES))))))))

.make.trailingspaces: $(REAL_SOURCE_FILES)
	@echo "trailingspaces"
	@if grep -Hn '\s$$' $(REAL_SOURCE_FILES); \
	then \
	    echo 'Files contain trailing spaces (run `make reformat` or `make stripspaces`).'; \
	    false; \
	else true; \
	fi
	touch $@

longlines: .make.longlines  ## check for long lines in the files flake8 doesn't check

LONG_LINES_FILES = $(filter-out %.py, $(REAL_SOURCE_FILES))

.make.longlines: $(LONG_LINES_FILES)
	@echo "longlines"
	@if awk 'length > $(MAX_LINE_LENGTH) {print FILENAME ":" FNR ": " length " columns"; found = 1} END {exit !found}' \
	        $(LONG_LINES_FILES); \
	then \
	    echo 'Files contain lines longer than $(MAX_LINE_LENGTH) columns (fix manually).'; \
	    false; \
	else true; \
	fi
	touch $@

linebreaks: .make.linebreaks  ## check line breaks in Python code

.make.linebreaks: $(PY_SOURCE_FILES)
	@echo "linebreaks"
	@if grep -Hn "[^=*][^][/<>\"'a-zA-Z0-9_,:()#}{.?!\\=\`+-]$$" $(PY_SOURCE_FILES) | grep -v -- '--$$\|import \*$$'; \
	then \
	    echo 'Files wrap lines after instead of before an operator (fix manually).'; \
	    false; \
	fi
	touch $@

backticks: .make.backticks  ## check usage of backticks in documentation

.make.backticks: $(PY_SOURCE_FILES) $(RST_SOURCE_FILES)
	@echo "backticks"
	@OK=true; \
	for FILE in $(PY_SOURCE_FILES) $(RST_SOURCE_FILES); \
	do \
	    if ( sed 's/`genindex`/genindex/;s/``\([^`]*\)``/\1/g;s/:[^ :]*:`[^`]*`/_/g;s/`\([^`]*\)`_/\1_/g' "$$FILE" \
               | grep --label "$$FILE" -n -H '`' \
               | grep -v 'NOT BACKTICKS' \
               ) \
	    then OK=false; \
	    fi; \
	done; \
	if $$OK; \
	then true; \
	else \
	    echo 'Documentation contains invalid ` markers (fix manually).'; \
	    false; \
	fi
	touch $@

fstrings: .make.fstrings  ## check f-strings in Python code

.make.fstrings: $(PY_SOURCE_FILES)
	@echo "fstrings"
	@if grep -Hn '^[^"]*\("\([^"]\|\\"\)*"[^"]*\)*[^f]"\([^"]\|\\"\)*{' $(PY_SOURCE_FILES) | grep -v 'NOT F-STRING'; \
	then \
	    echo 'Strings appear to be f-strings, but are not (fix manually).'; \
	    false; \
	fi
	touch $@

isort: .make.isort  ## check imports with isort

.make.isort: $(PY_SOURCE_FILES)
	isort --line-length $(MAX_LINE_LENGTH) --force-single-line-imports --check $(NAME) tests browser_tests
	touch $@

$(TODO): .make.$(TODO)  ## check there are no leftover TODO-X

.make.$(TODO): $(REAL_SOURCE_FILES)
	@echo 'grep -n -i $(TODO) $$(REAL_SOURCE_FILES)'
	@if grep -n -i $(TODO) $(REAL_SOURCE_FILES); \
	then \
	    echo "Files contain $(TODO) markers (fix manually)."; \
	    false; \
	else true; \
	fi
	touch $@

black: .make.black  ## check format with black

.make.black: $(PY_SOURCE_FILES)
	black --line-length $(MAX_LINE_LENGTH) --target-version py311 --check $(NAME) tests browser_tests
	touch $@

flake8: .make.flake8  ## check format with flake8

.make.flake8: $(PY_SOURCE_FILES)
	flake8 --max-line-length $(MAX_LINE_LENGTH) --ignore F401,E402,F403,W503,E704,E722 $(NAME) tests browser_tests
	touch $@

JL_SOURCE_FILES = $(filter %.jl, $(ALL_SOURCE_FILES))

JULIA_FORMAT = julia --project=$(NAME)/julia/format_env -e 'using Pkg; Pkg.resolve(); Pkg.instantiate()' \
    && julia --project=$(NAME)/julia/format_env -e

juliaformat: .make.juliaformat  ## check format of Julia code with JuliaFormatter

.make.juliaformat: $(JL_SOURCE_FILES) $(NAME)/julia/.JuliaFormatter.toml
	@echo "juliaformat"
	@if ! $(JULIA_FORMAT) 'using JuliaFormatter; exit(format("$(NAME)/julia"; overwrite = false) ? 0 : 1)'; \
	then \
	    echo 'Julia files are not formatted (run `make reformat` or `make juliaformatify`).'; \
	    false; \
	fi
	touch $@

# The files of somegraphsts which the package ships: its classic-script bundle, its PDF code, its subsetter code, its
# export page, its npm package's manifest (which holds its version), the templates of a notebook's outputs, and the
# plotly.js which its pages load. They come
# from the somegraphsts commit whose schema SomeGraphs.jl writes the wire messages with. That commit is the second word
# of the first line of SomeGraphs.jl's `vendored/SOURCE`. Use `make fetch_vendored SOMEGRAPHS_TS=<clone>
# SOMEGRAPHS_JL=<clone>` to fetch from other clones. The test page of
# the export page comes from the same commit, into tests/export. The test font beside it isn't in somegraphsts' git, so
# it isn't fetched. The generated Python module of the schema comes from the same commit too, into the package. So do
# the fixture sets of the tests, into tests/fixtures. So does the views file of the schema, which names the views that
# the cases of the puts and copies write into.
SOMEGRAPHS_TS ?= ../somegraphsts
SOMEGRAPHS_JL ?= ../SomeGraphs.jl
VENDORED_FILES = somegraphs.iife.js somegraphs.pdf.js somegraphs.subset.js somegraphs.export.html somegraphs.export.js \
    package.json somegraphs.notebook_image.html somegraphs.notebook_page.html somegraphs.notebook_part.html \
    somegraphs.notebook_pdf.html somegraphs.small.html somegraphs.standalone.html
EXPORT_TEST_FILES = somegraphs.export_test.html somegraphs.export_test.js
SCHEMA_FILE = somegraphs_schema.py
# The generated enums module, vendored as $(NAME)/$(ENUMS_FILE).
ENUMS_SOURCE_FILE = somegraphs_enums.py
ENUMS_FILE = enums.py
VIEWS_FILE = somegraphs.views.json
FIXTURE_SETS = flips helpers notebook_outputs pages puts_and_copies template_filler wrapper_shape
FIXTURE_FILES = $(addsuffix /*, $(addprefix tests/fixtures/, $(FIXTURE_SETS))) tests/fixtures/$(VIEWS_FILE)
# The manual's example pages: a fragment per graph kind (included after its builder in `somegraphs_schema.rst`), the
# loader which draws them, and the pages of their own.
EXAMPLE_PAGES = points line lines bars series_bars distribution distributions heatmap loader \
    examples_common examples_colors_and_sizes examples_hovers_and_entities
EXAMPLE_FILES = $(addprefix docs/examples/, $(addsuffix .rst, $(EXAMPLE_PAGES)))

fetch_vendored:  ## fetch the files vendored from somegraphsts, and record them in $(NAME)/vendored/SOURCE
	@set -e -o pipefail; \
	COMMIT=$$(sed -n '1s/^[^ ]* //p' $(SOMEGRAPHS_JL)/vendored/SOURCE); \
	for FILE in $(VENDORED_FILES); \
	do git -C $(SOMEGRAPHS_TS) show "$$COMMIT:dist/js/$$FILE" > $(NAME)/vendored/$$FILE; \
	done; \
	for FILE in $(EXPORT_TEST_FILES); \
	do git -C $(SOMEGRAPHS_TS) show "$$COMMIT:dist/js/$$FILE" > tests/export/$$FILE; \
	done; \
	git -C $(SOMEGRAPHS_TS) show "$$COMMIT:dist/python/$(SCHEMA_FILE)" > $(NAME)/$(SCHEMA_FILE); \
	git -C $(SOMEGRAPHS_TS) show "$$COMMIT:dist/python/$(ENUMS_SOURCE_FILE)" > $(NAME)/$(ENUMS_FILE); \
	mkdir -p docs/examples; \
	for PAGE in $(EXAMPLE_PAGES); \
	do git -C $(SOMEGRAPHS_TS) show "$$COMMIT:dist/python/examples/$$PAGE.rst" > docs/examples/$$PAGE.rst; \
	done; \
	for SET in $(FIXTURE_SETS); \
	do rm -rf tests/fixtures/$$SET; \
	    mkdir -p tests/fixtures/$$SET; \
	    for FILE in $$(git -C $(SOMEGRAPHS_TS) ls-tree --name-only "$$COMMIT" scripts/test/$$SET/); \
	    do git -C $(SOMEGRAPHS_TS) show "$$COMMIT:$$FILE" > tests/fixtures/$$SET/$$(basename $$FILE); \
	    done; \
	done; \
	git -C $(SOMEGRAPHS_TS) show "$$COMMIT:schema/$(VIEWS_FILE)" > tests/fixtures/$(VIEWS_FILE); \
	TEMPLATE=$$(git -C $(SOMEGRAPHS_TS) show "$$COMMIT:dist/js/somegraphs.small.html"); \
	URL=$$(echo "$$TEMPLATE" | sed -n 's/.*src="\(https:[^"]*\/plotly.min.js\)".*/\1/p'); \
	INTEGRITY=$$(echo "$$TEMPLATE" | grep -A1 '/plotly.min.js"' | sed -n 's/.*integrity="\([^"]*\)".*/\1/p'); \
	curl -sSf -o $(NAME)/vendored/plotly.min.js "$$URL"; \
	if [ "sha384-$$(openssl dgst -sha384 -binary $(NAME)/vendored/plotly.min.js | base64 -w0)" != "$$INTEGRITY" ]; \
	then \
	    rm -f $(NAME)/vendored/plotly.min.js; \
	    echo "The plotly.js of $$URL isn't of the integrity $$INTEGRITY of the small page."; \
	    false; \
	fi; \
	(echo "somegraphsts $$COMMIT"; sha256sum $(addprefix $(NAME)/vendored/, $(VENDORED_FILES) plotly.min.js) \
	    $(addprefix tests/export/, $(EXPORT_TEST_FILES)) $(NAME)/$(SCHEMA_FILE) $(NAME)/$(ENUMS_FILE) \
	    $(FIXTURE_FILES) $(EXAMPLE_FILES)) > $(NAME)/vendored/SOURCE

vendored: .make.vendored  ## check the vendored files are the ones recorded in $(NAME)/vendored/SOURCE

.make.vendored: $(NAME)/vendored/SOURCE $(addprefix $(NAME)/vendored/, $(VENDORED_FILES) plotly.min.js) \
    $(addprefix tests/export/, $(EXPORT_TEST_FILES)) $(NAME)/$(SCHEMA_FILE) $(NAME)/$(ENUMS_FILE) $(FIXTURE_FILES) \
    $(EXAMPLE_FILES)
	@echo "vendored"
	@if ! tail -n +2 $(NAME)/vendored/SOURCE | sha256sum --check --quiet; \
	then \
	    echo 'The vendored files differ from $(NAME)/vendored/SOURCE (run `make fetch_vendored`).'; \
	    false; \
	fi
	touch $@

reformat: stripspaces isortify blackify juliaformatify  ## reformat code

stripspaces:  # strip trailing spaces
	@echo stripspaces
	@for FILE in $$(grep -l '\s$$' \
	    $$(git ls-files | grep -v 'docs/v\|docs/examples/\|$(NAME)/vendored/\|tests/export/\|tests/fixtures/')); \
	do sed -i -s 's/\s\s*$$//' $$FILE; \
	done

isortify:  ## sort imports with isort
	isort --line-length $(MAX_LINE_LENGTH) --force-single-line-imports $(NAME) tests browser_tests

blackify:  ## reformat with black
	black --line-length $(MAX_LINE_LENGTH) --target-version py311 $(NAME) tests browser_tests

juliaformatify:  ## reformat Julia code with JuliaFormatter
	$(JULIA_FORMAT) 'using JuliaFormatter; format("$(NAME)/julia")'

smells: mypy pylint floss  ## check for code smells

pylint: .make.pylint  ## check code with pylint

.make.pylint: $(PY_SOURCE_FILES)
	pylint --good-names=X \
	    --disable=fixme,protected-access,wrong-import-position,no-name-in-module,too-many-arguments,too-many-locals \
	    --disable=too-many-public-methods,too-few-public-methods,bare-except,line-too-long \
	    $(NAME) tests browser_tests
	touch $@

mypy: .make.mypy  ## check code with mypy

.make.mypy: $(PY_SOURCE_FILES)
	mypy $(NAME) tests browser_tests
	touch $@

# Floss checks the Julia rules (from JuliaPackageTools) on the Julia package, loaded as Python loads it.
JULIA_PACKAGE_TOOLS ?= ../JuliaPackageTools

floss: .make.floss  ## check the Julia package with floss

.make.floss: $(JL_SOURCE_FILES) $(JULIA_PACKAGE_TOOLS)/floss.jl $(JULIA_PACKAGE_TOOLS)/package_methods.jl \
    $(JULIA_PACKAGE_TOOLS)/package_paths.jl
	python -c 'import $(NAME); from juliacall import Main; Main.cd("$(NAME)/julia/SomeGraphsPy"); \
	    Main.include("$(abspath $(JULIA_PACKAGE_TOOLS))/floss.jl")'
	touch $@

pytest: .make.pytest  ## run tests on the active Python with pytest

# Julia runs a single thread here because juliacall segfaults at interpreter exit under pytest when Julia has several
# threads. This is unrelated to the tests themselves, which all pass before the crash; see SG_PLAN.md for the analysis.
.make.pytest: $(PY_SOURCE_FILES)
	PYTHON_JULIACALL_THREADS=1 `which pytest` -vv -s --cov=$(NAME) --cov-report=html --cov-report=term \
	    --no-cov-on-fail --maxfail=1 tests
	touch $@

.PHONY: docs
docs: .make.docs  ## generate HTML documentation

.make.docs: $(DOCS_SOURCE_FILES) $(PY_SOURCE_FILES) $(RST_SOURCE_FILES) $(EXAMPLE_FILES)
	$(MAKE) -C docs clean
	$(MAKE) -C docs html
	$(MAKE) -C docs doctest
	sed -i 's/</\n</g' docs/v0.2.0/html/*.html
	@echo "Results in docs/v0.2.0/html/index.html"
	touch $@

browser-tests: .make.browser-tests  ## check the built manual's example pages in a headless browser

# These need Playwright's Chromium, and the system libraries it uses (see `browser_tests/test_manual_pages.py`).
.make.browser-tests: .make.docs
	`which pytest` -vv -s --maxfail=1 browser_tests
	touch $@

.PHONY: publish_docs
publish_docs:  ## publish the manual which the gate built to the GitHub pages (after pushing its commit)
	./publish_docs.sh

dist: .make.dist  ## builds the release distribution package

.make.dist: staged $(ALL_SOURCE_FILES)
	rm -rf dist/
	python3 setup.py sdist
	twine check dist/*
	touch $@

tags: $(PY_SOURCE_FILES)  ## generate a tags file for vi
	ctags $(PY_SOURCE_FILES)
