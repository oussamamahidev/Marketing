#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
for format in svg png; do
 java -Djava.awt.headless=true -Xmx1100m -jar "${PLANTUML_JAR:?Set PLANTUML_JAR to an absolute path}" -nthreads 3 -charset UTF-8 -t"$format" -o "$PWD/diagrams/plantuml/exports" diagrams/plantuml/sources/*.puml
done
