# Hive monitoring script

This script runs on student computers, giving Hive access to two pieces of information that
cannot be accessed from the browser where it runs:

1. Whether the computer is locked - this is used to count work time only when unlocked
2. The current hostname (or remote hostname when using MSTSC)

The script opens a webserver on the configured port, by default 15176, which the student's hive will connect to to fetch this information and send it back to the server - so **make sure students don't close all windows of hive**

## Installation

There are two main ways to install:

1. Run Install-CheckIn.ps1 on each student computer, which will add this to the startup scripts as-is.
2. Create a GPO to run it, after compiling check_in.pyw to an exe (and potentially renaming to a nondescript name) using:

```sh
pyinstaller --icon=NONE --onefile --noconsole check_in.pyw
```
