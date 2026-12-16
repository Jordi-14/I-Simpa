# Legacy GUI Flatpak build

Boost 1.89.0 lists `include/boost/locale.hpp` alongside the `locale/` headers but uses the narrower `include/boost/locale` source-group tree. CMake rejects that non-prefix during the standalone Flatpak dependency configuration. The pinned archive is kept; the local patch broadens only the IDE source-group root to the common `include/boost` parent. It changes no compiled Boost code. `patch -l` accommodates the archive's CRLF source while preserving the exact pinned version.

The manifest also removes an accidental trailing hyphen from the wxWidgets Release build-type option. Both architectures report independently, and failed builds stay failed. This packages the legacy wxWidgets GUI; it is separate from the redesigned workbench's Intel AppKit package and headless engine/service CI.
