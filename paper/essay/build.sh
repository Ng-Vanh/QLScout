#!/bin/sh
# Build main.pdf with TinyTeX (installed in ~/Library/TinyTeX); auxiliary files go to ./build.
set -e
export PATH="$HOME/Library/TinyTeX/bin/universal-darwin:$PATH"
cd "$(dirname "$0")"
latexmk -pdf -interaction=nonstopmode -outdir=build main.tex
cp build/main.pdf main.pdf
echo "main.pdf: $(python3 -c 'import os;print(os.path.getsize("main.pdf")//1024)') KB"
