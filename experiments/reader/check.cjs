'use strict';

const fs = require('node:fs');
const path = require('node:path');
const { TextDecoder } = require('node:util');
const { Composer, CST, Lexer, Parser, isMap, isScalar, isSeq } = require('yaml');

const limits = { entries: 256, segments: 16, fileBytes: 2 ** 20, totalBytes: 8 * 2 ** 20, nesting: 32 };
const utf8 = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true });
const segment = /^[A-Za-z0-9_.-]+$/;
const claimId = /^[A-Z][A-Z0-9]*-[1-9][0-9]*$/;
const spec = 'gsp/0.1';

class Outcome extends Error {
  constructor(code, stage, reason) {
    super(`${stage}: ${reason}`);
    this.code = code;
  }
}

function requireRule(condition, stage, reason) {
  if (!condition) throw new Outcome(1, stage, reason);
}

function requireLimit(condition, stage, reason) {
  if (!condition) throw new Outcome(3, stage, reason);
}

function validSegment(name) {
  return segment.test(name) && name !== '.' && name !== '..';
}

function inventory(root) {
  const rootStat = fs.lstatSync(root, { bigint: true });
  requireRule(rootStat.isDirectory(), 'inventory', 'package root must be a directory and cannot be a link');
  const entries = new Map();
  let bytes = 0n;

  function scan(directory, prefix, depth) {
    const stream = fs.opendirSync(directory, { encoding: 'latin1' });
    try {
      for (let entry; (entry = stream.readSync()) !== null;) {
        const key = prefix + entry.name;
        requireRule(validSegment(entry.name), 'inventory', `invalid path ${JSON.stringify(key)}`);
        requireLimit(entries.size < limits.entries, 'inventory', `more than ${limits.entries} entries`);
        requireLimit(depth <= limits.segments, key, `more than ${limits.segments} path segments`);
        const absolute = path.join(directory, entry.name);
        const stat = fs.lstatSync(absolute, { bigint: true });
        requireRule(stat.isDirectory() || (stat.isFile() && stat.nlink === 1n),
          key, 'expected a directory or singly linked regular file');
        requireLimit(stat.dev === rootStat.dev, key, 'mounted filesystem inside snapshot');
        entries.set(key, { absolute, stat });
        if (stat.isDirectory()) {
          scan(absolute, key + '/', depth + 1);
        } else {
          bytes += stat.size;
          requireLimit(stat.size <= BigInt(limits.fileBytes), key, `file exceeds ${limits.fileBytes} bytes`);
          requireLimit(bytes <= BigInt(limits.totalBytes), 'inventory', `files exceed ${limits.totalBytes} bytes in total`);
        }
      }
    } finally {
      stream.closeSync();
    }
  }

  scan(root, '', 1);
  return { root, rootStat, entries };
}

function checkStat(actual, expected, stage) {
  const keys = ['dev', 'ino', 'mode', 'nlink', 'size', 'mtimeNs', 'ctimeNs'];
  if (keys.some(key => actual[key] !== expected[key])) {
    throw new Outcome(4, stage, 'snapshot changed during inspection');
  }
}

function readText(snapshot, key) {
  const { absolute, stat } = snapshot.entries.get(key);
  const { O_RDONLY, O_NOFOLLOW, O_NONBLOCK } = fs.constants;
  const fd = fs.openSync(absolute, O_RDONLY | O_NOFOLLOW | O_NONBLOCK);
  try {
    checkStat(fs.fstatSync(fd, { bigint: true }), stat, key);
    const bytes = Buffer.alloc(Number(stat.size));
    let offset = 0;
    while (offset < bytes.length) {
      const count = fs.readSync(fd, bytes, offset, bytes.length - offset, offset);
      if (count === 0) throw new Outcome(4, key, 'snapshot file shortened during inspection');
      offset += count;
    }
    checkStat(fs.fstatSync(fd, { bigint: true }), stat, key);
    try {
      return utf8.decode(bytes);
    } catch (error) {
      if (!(error instanceof TypeError)) throw error;
      throw new Outcome(1, key, 'invalid UTF-8');
    }
  } finally {
    fs.closeSync(fd);
  }
}

function checkString(value, stage) {
  requireRule(!/^\p{White_Space}*$/u.test(value), stage, 'empty or white-space-only string');
  requireRule(!/[\u0000\uD800-\uDFFF]/u.test(value), stage, 'string contains NUL or a surrogate code point');
  return value;
}

function resolveScalar(node, stage) {
  const value = node.value;
  if (node.type === 'PLAIN') {
    if (value === 'true' || value === 'false') return value === 'true';
    if (/^[+-]?(0|[1-9][0-9]*)$/.test(value)) {
      const number = Number(value);
      requireRule(Number.isSafeInteger(number), stage, 'integer outside the permitted range');
      return number === 0 ? 0 : number;
    }
    requireRule(!/^[+-]?(?:[0-9]|\.[0-9])/.test(value), stage, 'forbidden numeric-looking plain scalar');
    requireRule(!/^(?:~|null|true|false|yes|no|on|off|\.nan|[+-]?\.inf)$/i.test(value),
      stage, 'reserved plain scalar');
  }
  return checkString(value, stage);
}

function fingerprint(value) {
  if (Array.isArray(value)) return '[' + value.map(fingerprint).join(',') + ']';
  if (typeof value === 'object') {
    return '{' + Object.keys(value).sort().map(key =>
      JSON.stringify(key) + ':' + fingerprint(value[key])).join(',') + '}';
  }
  return JSON.stringify(value);
}

function decode(node, stage, depth = 1) {
  if (isScalar(node)) return resolveScalar(node, stage);
  requireRule(isMap(node) || isSeq(node), stage, 'expected a YAML scalar, mapping or sequence');
  requireLimit(depth <= limits.nesting, stage, `more than ${limits.nesting} nested YAML collections`);
  if (isMap(node)) {
    const map = Object.create(null);
    for (const pair of node.items) {
      requireRule(isScalar(pair.key), stage, 'mapping keys must be strings');
      const key = resolveScalar(pair.key, stage);
      requireRule(typeof key === 'string', stage, 'mapping keys must be strings');
      requireRule(key !== '<<', stage, 'merge key is forbidden');
      requireRule(!Object.hasOwn(map, key), stage, `duplicate key ${JSON.stringify(key)}`);
      map[key] = decode(pair.value, stage, depth + 1);
    }
    return map;
  }
  const values = [];
  const seen = new Set();
  for (const item of node.items) {
    const value = decode(item, stage, depth + 1);
    const signature = fingerprint(value);
    requireRule(!seen.has(signature), stage, 'duplicate sequence entry');
    seen.add(signature);
    values.push(value);
  }
  return values;
}

const forbiddenTokens = new Set(['alias', 'anchor', 'tag', 'directive', 'byte-order-mark']);
const collectionTokens = new Set(['block-map', 'block-seq', 'flow-collection']);

function* boundedTokens(source, stage) {
  const parser = new Parser();
  let rawScalarNext = false;
  for (const lexeme of new Lexer().lex(source)) {
    // The lexeme after CST.SCALAR is source text, even if it resembles a token.
    const type = rawScalarNext ? null : CST.tokenType(lexeme);
    rawScalarNext = lexeme === CST.SCALAR;
    requireRule(!forbiddenTokens.has(type), stage, `forbidden YAML token ${type}`);
    const quoted = type === 'double-quoted-scalar' || type === 'single-quoted-scalar';
    requireRule(quoted || !lexeme.includes('\uFEFF'), stage, 'unexpected byte order mark');
    if (type === 'double-quoted-scalar') {
      for (const [, four, eight] of lexeme.matchAll(/\\(?:u([0-9a-fA-F]{4})|U([0-9a-fA-F]{8})|[\s\S])/g)) {
        const point = Number.parseInt(four ?? eight, 16);
        requireRule(!(point >= 0xD800 && point <= 0xDFFF), stage, 'surrogate code point escape');
      }
    }
    yield* parser.next(lexeme);
    const depth = parser.stack.reduce((sum, token) => sum + Number(collectionTokens.has(token.type)), 0);
    requireLimit(depth <= limits.nesting, stage, `more than ${limits.nesting} nested YAML collections`);
  }
  yield* parser.end();
}

function record(snapshot, key) {
  // YAML 1.2.2 folds CRLF and lone CR to LF before interpreting line breaks.
  const source = readText(snapshot, key).replace(/\r\n?/g, '\n');
  requireRule(!source.startsWith('\uFEFF'), key, 'leading byte order mark');
  requireRule(!/^%/m.test(source), key, 'percent sign in column one');
  requireRule(!/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F-\u009F\u2028\u2029\uFFFE\uFFFF]/.test(source),
    key, 'forbidden literal YAML source character');
  const composer = new Composer({ version: '1.2', schema: 'failsafe', strict: true, uniqueKeys: false, resolveKnownTags: false });
  let doc;
  for (const candidate of composer.compose(boundedTokens(source, key))) {
    requireRule(!doc, key, 'more than one YAML document');
    doc = candidate;
    const diagnostic = doc.errors[0] ?? doc.warnings[0];
    requireRule(!diagnostic, key, diagnostic?.message);
  }
  requireRule(doc, key, 'expected one YAML document');
  return decode(doc.contents, key);
}

function isMapping(value) {
  return value !== null && typeof value === 'object' && !Array.isArray(value);
}

function fields(map, stage, required, optional = []) {
  requireRule(isMapping(map), stage, 'expected a mapping');
  for (const key of Object.keys(map)) {
    requireRule(required.includes(key) || optional.includes(key), stage, `unknown field ${JSON.stringify(key)}`);
  }
  for (const key of required) requireRule(Object.hasOwn(map, key), stage, `missing field ${key}`);
}

function stringFields(map, stage, keys) {
  for (const key of keys) {
    if (Object.hasOwn(map, key)) requireRule(typeof map[key] === 'string', stage, `${key} must be a string`);
  }
}

function stringList(value, stage, field, minimum = 0) {
  requireRule(Array.isArray(value) && value.length >= minimum && value.every(item => typeof item === 'string'),
    stage, `${field} must be a string list with at least ${minimum} entries`);
}

function nonemptyList(value, stage, field) {
  requireRule(Array.isArray(value) && value.length > 0, stage, `${field} must be a nonempty list`);
}

function fileReference(snapshot, file, field) {
  requireRule(typeof file === 'string' && file.split('/').every(validSegment),
    'gsp.yaml', `${field} is not a valid relative file path`);
  requireRule(snapshot.entries.get(file)?.stat.isFile(), 'gsp.yaml',
    `${field} does not identify an inventoried regular file: ${JSON.stringify(file)}`);
}

function inspectManifest(snapshot) {
  fileReference(snapshot, 'gsp.yaml', 'manifest');
  const manifest = record(snapshot, 'gsp.yaml');
  requireRule(isMapping(manifest) && typeof manifest.spec === 'string', 'gsp.yaml', 'expected a mapping with string spec');
  requireLimit(manifest.spec === spec, 'gsp.yaml', `unknown spec ${JSON.stringify(manifest.spec)}`);
  const required = ['spec', 'id', 'version', 'name', 'requirements', 'verification'];
  fields(manifest, 'gsp.yaml', required, ['guide', 'configuration', 'target', 'capabilities', 'permissions', 'license']);
  stringFields(manifest, 'gsp.yaml', [...required, 'guide', 'configuration', 'license']);
  requireRule(/^[a-z][a-z0-9-]*\/[a-z][a-z0-9-]*$/.test(manifest.id), 'gsp.yaml', 'invalid package ID');
  requireRule(/^(0|[1-9][0-9]*)(\.(0|[1-9][0-9]*)){2}$/.test(manifest.version), 'gsp.yaml', 'invalid package version');

  const files = new Set(['gsp.yaml']);
  for (const field of ['requirements', 'verification', 'guide', 'configuration']) {
    if (!Object.hasOwn(manifest, field)) continue;
    const file = manifest[field];
    fileReference(snapshot, file, field);
    requireRule(!files.has(file), 'gsp.yaml', `file reused by ${field}: ${JSON.stringify(file)}`);
    files.add(file);
  }
  if (Object.hasOwn(manifest, 'target')) {
    const keys = ['os', 'minimum_os', 'arch', 'toolchain'];
    fields(manifest.target, 'gsp.yaml target', [], keys);
    requireRule(Object.keys(manifest.target).length > 0, 'gsp.yaml target', 'expected a nonempty mapping');
    stringFields(manifest.target, 'gsp.yaml target', keys);
  }
  if (Object.hasOwn(manifest, 'capabilities')) stringList(manifest.capabilities, 'gsp.yaml', 'capabilities');
  if (Object.hasOwn(manifest, 'permissions')) {
    fields(manifest.permissions, 'gsp.yaml permissions', [], ['build', 'verify', 'runtime']);
    for (const [phase, list] of Object.entries(manifest.permissions)) {
      stringList(list, 'gsp.yaml permissions', phase);
    }
  }
  return manifest;
}

function inspectRequirements(snapshot, file) {
  const document = record(snapshot, file);
  fields(document, file, ['requirements']);
  nonemptyList(document.requirements, file, 'requirements');
  const ids = new Set();
  for (const requirement of document.requirements) {
    const keys = ['id', 'priority', 'statement'];
    fields(requirement, file, keys);
    stringFields(requirement, file, keys);
    const { id, priority } = requirement;
    requireRule(claimId.test(id) && !ids.has(id), file, `invalid or repeated requirement ID ${JSON.stringify(id)}`);
    requireRule(['MUST', 'SHOULD', 'MAY'].includes(priority), file, `invalid priority on ${id}`);
    ids.add(id);
  }
  return ids;
}

function inspectChecks(snapshot, file, requirementIds) {
  const document = record(snapshot, file);
  fields(document, file, ['checks']);
  nonemptyList(document.checks, file, 'checks');
  const allIds = new Set(requirementIds);
  const covered = new Set();
  for (const check of document.checks) {
    const keys = ['id', 'method', 'given', 'when', 'then'];
    fields(check, file, [...keys, 'covers']);
    stringFields(check, file, keys);
    const { id, method } = check;
    requireRule(claimId.test(id) && !allIds.has(id), file, `invalid or repeated check ID ${JSON.stringify(id)}`);
    requireRule(['static', 'unit', 'integration', 'behavioral', 'visual', 'performance', 'human'].includes(method),
      file, `invalid method on ${id}`);
    allIds.add(id);
    stringList(check.covers, file, `${id}.covers`, 1);
    for (const target of check.covers) {
      requireRule(requirementIds.has(target), file, `${id} covers unknown requirement ${JSON.stringify(target)}`);
      covered.add(target);
    }
  }
  for (const id of requirementIds) requireRule(covered.has(id), file, `no check covers ${id}`);
}

function inspectConfiguration(snapshot, file) {
  const document = record(snapshot, file);
  fields(document, file, ['parameters']);
  requireRule(isMapping(document.parameters) && Object.keys(document.parameters).length > 0,
    file, 'parameters must be a nonempty mapping');
  for (const [key, definition] of Object.entries(document.parameters)) {
    requireRule(/^[a-z][a-z0-9_]*$/.test(key), file, `invalid parameter name ${JSON.stringify(key)}`);
    const stage = `${file} parameter ${key}`;
    fields(definition, stage, ['description', 'choices', 'default']);
    stringFields(definition, stage, ['description']);
    nonemptyList(definition.choices, stage, 'choices');
    const type = typeof definition.choices[0];
    requireRule(['string', 'number', 'boolean'].includes(type) && definition.choices.every(value => typeof value === type),
      stage, 'choices must all have the same scalar type');
    requireRule(definition.choices.includes(definition.default), stage, 'default is not one of the typed choices');
  }
}

function check(root) {
  const snapshot = inventory(root);
  const manifest = inspectManifest(snapshot);
  const ids = inspectRequirements(snapshot, manifest.requirements);
  inspectChecks(snapshot, manifest.verification, ids);
  if (Object.hasOwn(manifest, 'configuration')) inspectConfiguration(snapshot, manifest.configuration);
  if (Object.hasOwn(manifest, 'guide')) readText(snapshot, manifest.guide);
  checkStat(fs.lstatSync(root, { bigint: true }), snapshot.rootStat, 'inventory');
  for (const [key, { absolute, stat }] of snapshot.entries) {
    checkStat(fs.lstatSync(absolute, { bigint: true }), stat, key);
  }
}

function main() {
  if (process.argv.length !== 3 || process.argv[2].length === 0) {
    console.error('usage: node check.cjs STAGED_DIRECTORY');
    return 2;
  }
  try {
    requireLimit(process.platform === 'linux', 'inventory', 'this probe supports local Linux staging');
    check(path.resolve(process.argv[2]));
    console.log('valid');
    return 0;
  } catch (error) {
    const code = error instanceof Outcome ? error.code : 4;
    const outcome = { 1: 'invalid', 3: 'unsupported', 4: 'unreadable' }[code];
    const reason = JSON.stringify(error.message);
    console.error(`${outcome}: ${reason}`);
    return code;
  }
}

// yaml's parser has an optional environment-controlled token logger.
delete process.env.LOG_TOKENS;
process.exitCode = main();
