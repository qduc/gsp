'use strict';

const { TextDecoder } = require('node:util');
const foldAscii = false;
const minimum = 1;
const chunks = [];

process.stdin.on('data', chunk => chunks.push(chunk));
process.stdin.on('end', () => {
  let input;
  try {
    input = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true })
      .decode(Buffer.concat(chunks));
  } catch {
    process.stderr.write('invalid UTF-8\n');
    process.exitCode = 2;
    return;
  }

  const counts = new Map();
  const lines = input.split('\n');
  for (let i = 0; i < lines.length; i++) {
    let line = lines[i];
    if (i < lines.length - 1 && line.endsWith('\r')) line = line.slice(0, -1);
    if (line === '') continue;
    if (foldAscii) {
      line = line.replace(/[A-Z]/g, c => String.fromCharCode(c.charCodeAt(0) + 32));
    }
    counts.set(line, (counts.get(line) || 0) + 1);
  }
  let output = '';
  for (const [key, count] of counts) {
    if (count >= minimum) output += `${count}\t${key}\n`;
  }
  process.stdout.write(output, 'utf8');
});
