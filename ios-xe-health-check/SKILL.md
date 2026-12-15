---
name: ios-xe-health-check
description: Run a read-only health check of all IOS XE devices in the RADKit inventory (version, uptime, CPU, memory, interface errors, down interfaces) and report a summary table with findings. Use when asked for a health check, pre-change check or status report of IOS XE devices.
---

# IOS XE health check

Use the `radkit` MCP server (`radkit_eval`) only. Read-only: never send configuration commands.

1. Select all devices with `service.inventory.filter('device_type', 'IOS_XE')`.
2. In ONE script and ONE `execute_cli_commands()` call, run:
   - `show version | include Version|uptime`
   - `show processes cpu | include one minute`
   - `show processes memory | include Processor Pool`
   - `show ip interface brief`
   - `show interfaces | include line protocol|input errors|output errors`
3. Parse in Python and print one compact result.
4. Report:
   - A Markdown table: device, version, uptime, CPU 1-min %, memory used %.
   - A list of interfaces that are down or have non-zero error counters.
   - A final verdict per device: OK / ATTENTION, with the one-line reason.
5. List every device and command you used.
