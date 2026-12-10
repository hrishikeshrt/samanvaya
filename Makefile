# Convenience entry points; the complete workflow lives in website/Makefile.
.DEFAULT_GOAL := help
.PHONY: help setup build check paper all serve publish
help setup build check paper all serve publish:
	$(MAKE) -C website $@
