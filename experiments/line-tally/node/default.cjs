'use strict';

const { once } = require('node:events');
const { TextDecoder } = require('node:util');

const FOLD_ASCII = false;
const MINIMUM = 1n;

async function main() {
  // With ignoreBOM enabled, the decoder preserves a leading U+FEFF.
  const decoder = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true });
  const counts = new Map();
  let pendingLine = '';

  function countLine(line) {
    if (line === '') return;

    const key = FOLD_ASCII
      ? line.replace(/[A-Z]/g, (letter) => letter.toLowerCase())
      : line;
    counts.set(key, (counts.get(key) ?? 0n) + 1n);
  }

  function countCompleteLines(text) {
    const pieces = text.split('\n');
    const tail = pieces.pop();
    for (const piece of pieces) {
      const line = pendingLine + piece;
      pendingLine = '';
      countLine(line.endsWith('\r') ? line.slice(0, -1) : line);
    }
    pendingLine += tail;
  }

  // Finish validating stdin before writing any output rows.
  try {
    for await (const chunk of process.stdin) {
      countCompleteLines(decoder.decode(chunk, { stream: true }));
    }
    countCompleteLines(decoder.decode());
  } catch (error) {
    if (error.code !== 'ERR_ENCODING_INVALID_ENCODED_DATA') throw error;
    process.stderr.write('invalid UTF-8\n');
    process.exitCode = 2;
    return;
  }

  countLine(pendingLine);

  for (const [key, count] of counts) {
    if (count < MINIMUM) continue;
    if (!process.stdout.write(`${count}\t${key}\n`, 'utf8')) {
      await once(process.stdout, 'drain');
    }
  }
}

main();
