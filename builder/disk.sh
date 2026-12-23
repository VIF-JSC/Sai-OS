#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Cloud disk image: install the provisioned rootfs onto a virtual disk and make
# it cloud-ready, then convert it to qcow2 / raw / vhd / vmdk.
#
# Layout (GPT, boots on both legacy BIOS and UEFI clouds):
#   p1  1 MiB    BIOS boot (GRUB core.img for i386-pc)
#   p2  256 MiB  EFI system partition (removable-path GRUB: EFI/BOOT/BOOTX64.EFI)
#   p3  rest     ext4 root (last, so cloud-init growpart can extend it)
#
# The live workspace in build/rootfs is only read, never changed: everything
# install-specific happens on the copy inside the disk image (os/disk/provision.d/).

DISK_RAW="$WORK/disk.raw"
DISK_MNT="$WORK/disk-mnt"
DISK_LOOP=""

require_disk_tools() {
    local missing=() t
    for t in qemu-img sfdisk mkfs.vfat mkfs.ext4 e2fsck losetup rsync; do
        command -v "$t" >/dev/null || missing+=("$t")
    done
    if [ ${#missing[@]} -gt 0 ]; then
        say "Missing tools: ${missing[*]} — installing..."
        "${APT[@]}" update -qq
        "${APT[@]}" install -y qemu-utils fdisk dosfstools e2fsprogs util-linux rsync
    fi
}

# Virtual disk size in GiB: provisioned rootfs + headroom (DISK_SIZE=auto),
# or an explicit DISK_SIZE such as 20G.
disk_size() {
    if [ "$DISK_SIZE" != "auto" ]; then
        echo "$DISK_SIZE"
        return 0
    fi
    local used_kib
    used_kib=$(du -sx --block-size=1K "$ROOTFS" | cut -f1)
    # +1 GiB covers the ESP, ext4 metadata and reserved blocks
    echo "$(( (used_kib + 1048575) / 1048576 + DISK_HEADROOM_GB + 1 ))G"
}

# Unmount everything under the image and detach the loop device. Safe to call
# repeatedly and from the EXIT trap.
disk_teardown() {
    if [ -d "$DISK_MNT" ]; then
        local m
        for m in run sys proc dev/pts dev boot/efi; do
            umount "$DISK_MNT/$m" 2>/dev/null || umount -lf "$DISK_MNT/$m" 2>/dev/null || true
        done
        umount "$DISK_MNT" 2>/dev/null || umount -lf "$DISK_MNT" 2>/dev/null || true
    fi
    if [ -n "$DISK_LOOP" ]; then
        losetup -d "$DISK_LOOP" 2>/dev/null || true
        DISK_LOOP=""
    fi
}

disk_create() {
    local size
    size=$(disk_size)
    say "Creating a ${size} virtual disk..."
    disk_teardown
    rm -f "$DISK_RAW"
    mkdir -p "$DISK_MNT"
    truncate -s "$size" "$DISK_RAW"

    sfdisk --quiet "$DISK_RAW" <<'EOF'
label: gpt
start=2048, size=2048, type=21686148-6449-6E6F-744E-656564454649, name="bios"
size=256MiB, type=C12A7328-F81F-11D2-BA4B-00A0C93EC93B, name="EFI"
type=0FC63DAF-8483-4772-8E79-3D69D8477DE4, name="root"
EOF

    DISK_LOOP=$(losetup -fP --show "$DISK_RAW")
    udevadm settle 2>/dev/null || true
    [ -b "${DISK_LOOP}p3" ] || fail "Partitions of $DISK_LOOP did not appear (loop partition support missing?)"

    mkfs.vfat -F 32 -n EFI "${DISK_LOOP}p2" >/dev/null
    mkfs.ext4 -q -F -L sai-root "${DISK_LOOP}p3"

    mount "${DISK_LOOP}p3" "$DISK_MNT"
    mkdir -p "$DISK_MNT/boot/efi"
    mount "${DISK_LOOP}p2" "$DISK_MNT/boot/efi"
    done_ "Disk partitioned: BIOS boot + ESP + ext4 root ($DISK_LOOP)."
}

disk_copy_rootfs() {
    leave_rootfs
    say "Copying the rootfs onto the disk..."
    rsync -aHAX --numeric-ids \
        --exclude='/proc/*' --exclude='/sys/*' --exclude='/dev/*' --exclude='/run/*' \
        --exclude='/tmp/*' --exclude='/var/tmp/*' --exclude='/boot/efi/*' \
        "$ROOTFS/" "$DISK_MNT/"

    local root_uuid efi_uuid
    root_uuid=$(blkid -s UUID -o value "${DISK_LOOP}p3")
    efi_uuid=$(blkid -s UUID -o value "${DISK_LOOP}p2")
    cat > "$DISK_MNT/etc/fstab" <<EOF
# /etc/fstab — Sai cloud image
UUID=${root_uuid}  /          ext4  errors=remount-ro  0 1
UUID=${efi_uuid}   /boot/efi  vfat  umask=0077         0 1
EOF
    done_ "Rootfs copied, fstab written."
}

disk_enter() {
    local m
    for m in dev dev/pts proc sys run; do
        mountpoint -q "$DISK_MNT/$m" && continue
        mkdir -p "$DISK_MNT/$m"
        case "$m" in
            dev)     mount --bind /dev "$DISK_MNT/dev" ;;
            dev/pts) mount --bind /dev/pts "$DISK_MNT/dev/pts" ;;
            proc)    mount -t proc proc "$DISK_MNT/proc" ;;
            sys)     mount -t sysfs sysfs "$DISK_MNT/sys" ;;
            run)     mount -t tmpfs tmpfs "$DISK_MNT/run" ;;
        esac
    done
    rm -f "$DISK_MNT/etc/resolv.conf"
    cat /etc/resolv.conf > "$DISK_MNT/etc/resolv.conf"
}

# Run os/disk/provision.d/NN-*.sh in order inside the disk's root filesystem
disk_run_provisioners() {
    # Static cloud configuration (cloud-init, GRUB serial console, units)
    say "Applying the os/disk/rootfs/ overlay..."
    rsync -a --chown=root:root "$BUILD_ROOT/os/disk/rootfs/" "$DISK_MNT/"

    # LMDE's own list of live-only packages (what live-installer removes)
    local remove_list="$ISO_TREE/live/filesystem.packages-remove"
    if [ -f "$remove_list" ]; then
        cp "$remove_list" "$DISK_MNT/tmp/live-packages-remove"
    else
        note "No filesystem.packages-remove in the ISO tree — using the built-in list."
    fi

    # Keep package scripts from starting daemons inside the chroot; they would
    # hold the image's /sys and /proc busy at unmount time.
    printf '#!/bin/sh\nexit 101\n' > "$DISK_MNT/usr/sbin/policy-rc.d"
    chmod 755 "$DISK_MNT/usr/sbin/policy-rc.d"

    local script name
    for script in "$BUILD_ROOT/os/disk/provision.d/"*.sh; do
        [ -f "$script" ] || continue
        name=$(basename "$script")
        say "Disk provision: $name"
        install -m 0755 "$script" "$DISK_MNT/tmp/$name"
        chroot "$DISK_MNT" /usr/bin/env \
            SAI_NAME="$SAI_NAME" \
            SAI_VERSION="$SAI_VERSION" \
            SAI_XRDP="$SAI_XRDP" \
            APT_MIRROR="$APT_MIRROR" \
            /bin/bash "/tmp/$name"
        rm -f "$DISK_MNT/tmp/$name"
        done_ "$name"
    done
    rm -f "$DISK_MNT/usr/sbin/policy-rc.d"
}

disk_install_bootloader() {
    say "Installing GRUB (BIOS + UEFI)..."
    chroot "$DISK_MNT" grub-install --target=i386-pc --recheck "$DISK_LOOP"
    chroot "$DISK_MNT" grub-install --target=x86_64-efi --efi-directory=/boot/efi \
        --removable --no-nvram --no-uefi-secure-boot
    chroot "$DISK_MNT" update-grub
    done_ "GRUB installed."
}

disk_validate() {
    chroot "$DISK_MNT" /bin/bash -c '
        set -e
        test -f /boot/grub/i386-pc/core.img
        test -f /boot/efi/EFI/BOOT/BOOTX64.EFI
        grep -q "root=UUID=" /boot/grub/grub.cfg
        grep -q "console=ttyS0" /boot/grub/grub.cfg
        command -v cloud-init >/dev/null
        command -v growpart >/dev/null
        test -x /usr/sbin/sshd
        # "!" is exempt from set -e, so fail explicitly
        ! dpkg -s live-boot >/dev/null 2>&1 || exit 1
        ! test -d /lib/live || exit 1
        ! test -e /usr/sbin/policy-rc.d || exit 1
        test ! -s /etc/machine-id
        ls /boot/initrd.img-* >/dev/null
    ' || fail "Disk image validation failed (see the checks in disk_validate)."
    # An ordering cycle makes systemd drop a random job at boot (e.g. cloud-init's
    # network stage, losing the SSH key), so refuse to ship one.
    local cycles analyze=(chroot "$DISK_MNT" systemd-analyze verify)
    command -v systemd-analyze >/dev/null && analyze=(systemd-analyze verify --root="$DISK_MNT")
    cycles=$("${analyze[@]}" default.target multi-user.target cloud-init.target 2>&1 |
             grep -i 'ordering cycle' || true)
    [ -z "$cycles" ] || fail "systemd ordering cycle in the disk image:"$'\n'"$cycles"
    if [ "$SAI_XRDP" = "1" ]; then
        chroot "$DISK_MNT" test -x /usr/sbin/xrdp || fail "xrdp missing from the disk image."
    fi
    done_ "Disk image validated."
}

disk_finish() {
    say "Unmounting the disk image..."
    rm -f "$DISK_MNT/etc/resolv.conf"
    sync
    disk_kill_chroot_procs
    local loop="$DISK_LOOP" m i
    # Virtual filesystems: a lazy unmount is safe (nothing to flush)
    for m in run sys proc dev/pts dev; do
        umount "$DISK_MNT/$m" 2>/dev/null || umount -l "$DISK_MNT/$m"
    done
    # Real filesystems must be unmounted cleanly before fsck and conversion
    for m in "$DISK_MNT/boot/efi" "$DISK_MNT"; do
        for i in 1 2 3 4 5 6 7 8 9 10; do
            umount "$m" 2>/dev/null && break
            [ "$i" = 10 ] && fail "Cannot unmount $m (still busy)"
            sleep 1
        done
    done
    e2fsck -fy "${loop}p3" >/dev/null || [ $? -le 1 ] || fail "e2fsck reported errors on the root filesystem"
    disk_teardown
}

# Stop any process whose root is inside the image (daemons spawned by postinsts)
disk_kill_chroot_procs() {
    local target p r found=0
    target=$(readlink -f "$DISK_MNT")
    for p in /proc/[0-9]*; do
        r=$(readlink "$p/root" 2>/dev/null) || continue
        case "$r" in
            "$target"|"$target"/*)
                note "Stopping leftover chroot process ${p#/proc/} ($(cat "$p/comm" 2>/dev/null))"
                kill "${p#/proc/}" 2>/dev/null || true
                found=1 ;;
        esac
    done
    [ "$found" = 1 ] && sleep 2
    return 0
}

disk_convert() {
    local fmt out
    DISK_OUTPUTS=()
    for fmt in $DISK_FORMATS; do
        case "$fmt" in
            qcow2) out="$DISK_BASENAME.qcow2"
                   say "Converting → $out (compressed qcow2)..."
                   qemu-img convert -c -O qcow2 "$DISK_RAW" "$BUILD_ROOT/$out" ;;
            raw)   out="$DISK_BASENAME.raw"
                   say "Copying → $out (sparse raw)..."
                   cp --sparse=always "$DISK_RAW" "$BUILD_ROOT/$out" ;;
            vhd)   out="$DISK_BASENAME.vhd"
                   say "Converting → $out (fixed VHD)..."
                   qemu-img convert -O vpc -o subformat=fixed,force_size "$DISK_RAW" "$BUILD_ROOT/$out" ;;
            vmdk)  out="$DISK_BASENAME.vmdk"
                   say "Converting → $out (streamOptimized VMDK)..."
                   qemu-img convert -O vmdk -o subformat=streamOptimized "$DISK_RAW" "$BUILD_ROOT/$out" ;;
            *)     fail "Unknown disk format: $fmt (use qcow2, raw, vhd, vmdk)" ;;
        esac
        DISK_OUTPUTS+=("$out")
    done
    rm -f "$DISK_RAW"
}

disk_build() {
    workspace_ready || fail "No workspace. Run: sudo ./saibuild unpack"
    require_disk_tools
    disk_create
    disk_copy_rootfs
    disk_enter
    disk_run_provisioners
    disk_install_bootloader
    disk_validate
    disk_finish
    disk_convert
}

show_disk_result() {
    local out
    echo ""
    for out in "${DISK_OUTPUTS[@]}"; do
        local vsize
        vsize=$(qemu-img info --output=json "$BUILD_ROOT/$out" |
                sed -n 's/^    "virtual-size": \([0-9]*\).*/\1/p' | head -n1)
        done_ "Disk image: $out ($(du -h "$BUILD_ROOT/$out" | cut -f1) on disk," \
              "$(( vsize / 1073741824 )) GiB virtual)"
    done
    echo ""
    echo "  Login:      SSH as 'sai' with the key set in the cloud panel (root login is disabled)."
    [ "$SAI_XRDP" = "1" ] && \
    echo "  Desktop:    set a password first (sudo passwd sai), then Remote Desktop to port 3389."
    echo "  Test VM:    qemu-system-x86_64 -m 4G -enable-kvm -drive file=${DISK_OUTPUTS[0]},if=virtio"
    echo ""
}
