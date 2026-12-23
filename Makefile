# SPDX-License-Identifier: GPL-3.0-or-later
# Sai — shortcuts for ./saibuild. Pass ISO=/path/to/lmde.iso if you already have it.
.PHONY: iso release disk quick unpack provision overlay pack shell inspect deb-desktop test clean clean-all help

iso:            ## Dev build (lz4, fast)
	sudo ./saibuild all $(ISO)

release:        ## Release build (xz, smaller ISO)
	sudo ./saibuild all --release $(ISO)

disk:           ## Cloud disk image (qcow2; DISK_FORMATS="qcow2 vhd vmdk raw")
	sudo ./saibuild disk $(ISO)

quick:          ## Validated rootfs → overlay + repack only
	sudo ./saibuild quick $(ISO)

unpack:         ## Extract the base ISO into build/ for manual edits
	sudo ./saibuild unpack $(ISO)

provision:      ## Install packages + overlay + run os/provision.d/
	sudo ./saibuild provision

overlay:        ## Apply os/rootfs/ onto the rootfs only
	sudo ./saibuild overlay

pack:           ## Compress squashfs + create the ISO from the current workspace
	sudo ./saibuild pack

shell:          ## Enter the rootfs chroot
	sudo ./saibuild shell

inspect:        ## Check the boot branding of the ISO/workspace
	bash builder/inspect-iso.sh $(ISO)

deb-desktop:    ## Liquid Glass look package for installed machines (dist/; needs a provisioned rootfs)
	bash builder/pkg-desktop.sh

test:           ## Static tests: shellcheck (if installed) + unittest, no build needed
	@command -v shellcheck >/dev/null && shellcheck -S warning -x saibuild builder/*.sh os/provision.d/*.sh os/disk/provision.d/*.sh \
	    os/disk/rootfs/usr/lib/sai/grub-boot-device os/rootfs/usr/bin/sai-* os/rootfs/usr/local/bin/sai-* || echo "(shellcheck not installed, skipped)"
	python3 -m unittest discover -s tests -v

clean:          ## Remove the workspace (keep cache + base ISO)
	sudo ./saibuild clean

clean-all:      ## Remove the cache and output ISOs too
	sudo ./saibuild clean-all

help:
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-12s %s\n", $$1, $$2}'
