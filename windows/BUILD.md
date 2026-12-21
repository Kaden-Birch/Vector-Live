# Windows x64 bundle

For a private build, extract the source ZIP. Put the Windows Python 3.12.10 embeddable archive from python.org and the matching PyPI wheels from runtime.lock in a sibling wheels directory. srt 3.5.3 is built from its source distribution with pip wheel. Local wheel builds can differ in timestamps. Verify any regenerated package before updating its hash. Start with an empty sibling stage folder.

From the source directory with Zig 0.13 and NSIS 3.11 available, run

    cd windows
    zig cc -target x86_64-windows-gnu -municode -Wl,--subsystem,windows -Os -s vector.c vector.rc -luser32 -o ../VectorLive.exe
    cd ..
    python windows/inventory.py
    python windows/stage.py
    python windows/package.py
    makensis windows/setup.nsi

The GUI launcher waits for the bundled pythonw worker. Exit code 33 switches between live and replay. A second launch signals the existing worker to open Control Center. The per-user installer includes a manifest-based uninstall script. Test on a clean Windows x64 account before distribution. Verify runtime licensing and signing separately before public release.
