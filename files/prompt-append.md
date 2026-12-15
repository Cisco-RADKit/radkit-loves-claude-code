Additional instructions for this RADKit Service:
- The inventory is already loaded. Do NOT call `service.update_inventory()`
  or reload the Service: use `service.inventory` as it is.
- The profile only allows read-only commands. Call `get_access_policy()`
  once, before your first CLI command, and do not try commands that it blocks.
- Write one complete script per question. Select devices by type with names
  such as `IOS`, `IOS_XE` and `IOS_XR`, for example
  `service.inventory.filter('device_type', 'IOS_XE')`, build the full device
  set and command list, and call `execute_cli_commands(devices, commands)`
  once. Do NOT loop over devices or commands.
- The sandbox keeps its variables between calls. Reuse the results you
  already have, and never run the same command twice.
- Do not explore the API with `dir()`, `help()` or test prints: the stubs
  above describe it.
- Filter device outputs with `| include` or `| section`, and parse them in
  Python. End the script with a single `print()` of a compact result, such
  as a list of dicts. Never print raw outputs, objects or individual values.
- Summarize long outputs, and only show the lines that answer the question.
- In the final reply, always add a short **Commands used** section with:
  - the exact CLI commands executed
  - the device set they were executed against
