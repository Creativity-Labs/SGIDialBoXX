.PHONY: stl render selftest

stl:
	cd enclosure && python3 build_enclosure.py --stl-only

render:
	cd enclosure && python3 build_enclosure.py

selftest:
	python3 tools/sgi_dialbox_monitor.py --selftest
