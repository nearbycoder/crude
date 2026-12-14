#!/usr/bin/env bash
# An ARM64 Linux seed and an Apple silicon seed use different file formats.
set -euo pipefail
case "$(uname -s)-$(uname -m)" in
    Linux-x86_64) echo linux-x64 ;;
    Linux-aarch64|Linux-arm64) echo linux-arm64 ;;
    Darwin-arm64) echo macos-arm64 ;;
    Darwin-x86_64)
        echo "Use native arm64 Bash on Apple silicon. For an Intel Mac use a Linux VM or the browser gallery." >&2
        exit 1 ;;
    *)
        echo "Crude's Bash builds require Linux x64, Linux ARM64 or macOS on Apple silicon. See docs/oil.md." >&2
        exit 1 ;;
esac
