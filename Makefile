BASH := bash

ifeq ($(OS),Windows_NT)
BASH := C:/Program Files/Git/usr/bin/bash.exe
endif

.PHONY: init update-submodules status-submodules up

init:
	"$(BASH)" ./scripts/bootstrap.sh

update-submodules:
	"$(BASH)" ./scripts/update-submodules.sh

status-submodules:
	"$(BASH)" ./scripts/status-submodules.sh

up:
	@echo "No unified runtime has been defined yet."
	@echo "Inspect child repositories under services/ and add docker compose orchestration only when contracts are clear."
