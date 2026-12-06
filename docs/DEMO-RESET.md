# Start a clean fictional demo

From the project root, after installing the dependencies in the README, run:

```powershell
.\.venv\Scripts\python.exe -m tools.demo_workspace
```

Each run creates a **new unique directory** in the operating system's temporary area, with fresh fictional HR and IT policy databases, no HR requests, and an empty fictional snapshot workspace. It prints the directory and a PowerShell command to start the web UI against that workspace. Copy and run that command from the project root. Stop another server on port 8765 first, or add `--port 8766` to the printed command and open the matching address.

Run the generator again whenever you need a clean demo. This creates another directory; it does not clear or replace the existing UI database, previous workspaces, requests or snapshots. Files in the operating system's temporary directory may be removed by system cleanup. If you no longer need a particular workspace, you may remove its printed directory after stopping its server.

The normal server configuration still reads the project's `.env`. Select baseline mode to avoid provider calls; AI mode uses the configured provider and its confirmed free-tier project. Use fictional information only. This is a local demo, not a real employee identity or customer-data environment.
