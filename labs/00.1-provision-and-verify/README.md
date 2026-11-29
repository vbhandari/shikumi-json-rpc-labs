# Lab 0.1: Provision and verify your lab VM

**Module M00 · about 30 min · [Lab index](../../README.md#lab-index)**

**Goal:** Build an isolated Ubuntu 26.04 VM, connect to it, and verify the tools and Python runtime used by the course.

## Before you start

Install Multipass or Vagrant on your host. Do not run these labs on a production machine or a public VM with open inbound ports.

## Steps

1. Clone this repository on your host and start a VM:

   ```bash
   ./vm/multipass.sh
   # or: cd vm && vagrant up
   ```

2. Connect (`multipass shell shikumi-rpc` or `vagrant ssh`), then verify the environment:

   ```bash
   ~/shikumi-json-rpc-labs/bin/shikumi-check env
   ```

3. Copy the starter, inspect the machine, and create your report:

   ```bash
   ~/shikumi-json-rpc-labs/labs/00.1-provision-and-verify/setup.sh
   cd ~/labs/0.1
   . /etc/os-release && printf '%s %s\n' "$ID" "$VERSION_ID"
   python3 -c 'import sys; print(list(sys.version_info[:2]))'
   uname -m
   cp -n vm-report.example.json vm-report.json
   ```

   Edit `vm-report.json` to record the actual Python major/minor version and
   architecture. Type the distro value exactly as `"distro": "Ubuntu 26.04"` —
   with a capital U. The command above prints lowercase `ubuntu 26.04`, which
   the checker rejects.

4. Run this lab's check:

   ```bash
   ~/shikumi-json-rpc-labs/bin/shikumi-check lab 0.1
   ```

## Checks

The report must be valid JSON and match this Ubuntu 26.04 machine, its Python
3.12+ major/minor version, and its supported 64-bit architecture.

## Stretch challenge

Find the VM's IP and establish which interface carries its default route. Why should the lab servers bind to loopback?

## Cleanup

When finished for the day, shut down the VM from your host with
`multipass stop shikumi-rpc` or `vagrant halt`. Keep the VM and lab files for
the next lab; `cleanup.sh` does not delete them.

## Tested

The machine report and environment checks passed on an Ubuntu 26.04.1 host
(x86-64, Python 3.14.4). Multipass and Vagrant VM creation and provisioning
have not yet been tested.

---

© 2026 Vinay Bhandari and Shikumi Labs. All rights reserved.
