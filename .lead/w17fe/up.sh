#!/bin/bash
# W17 FE: build salinan, backend QA 8299 (sqlite temp), next start 3119
set -u
SRC=/Users/khalisalfaruq/Documents/project_tunedintech.com/Studex
B=$TMPDIR/w17fe-build
mkdir -p $B $SRC/.lead/w17fe
rsync -a --delete --exclude .next --exclude .git --exclude backend --exclude .lead --exclude shots $SRC/ $B/
cd $B
[ -e node_modules ] || ln -s $SRC/node_modules node_modules
echo "NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8299" > .env.production.local
npx tsc --noEmit > $SRC/.lead/w17fe/tsc.txt 2>&1; echo "tsc_exit=$?" | tee -a $SRC/.lead/w17fe/tsc.txt
npx next build > $SRC/.lead/w17fe/build.txt 2>&1
echo "build_exit=$?" >> $SRC/.lead/w17fe/build.txt
tail -4 $SRC/.lead/w17fe/build.txt
