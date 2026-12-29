# Structural reader for gsp/0.1 Core. Supply a stable, trusted, read-only staged
# directory with no mounted entries. Device checks detect cross-device entries.
# This reader does not stage the directory itself or execute package content.
require 'psych'

class Package
  class Invalid < RuntimeError; end
  class Unsupported < RuntimeError; end
  class Unreadable < RuntimeError; end

  MAX_ENTRIES = 256
  MAX_PATH_DEPTH = 16
  MAX_FILE_BYTES = 1024 * 1024
  MAX_TOTAL_BYTES = 8 * MAX_FILE_BYTES
  MAX_NESTING = 32
  MAX_INTEGER = 9_007_199_254_740_991

  SEGMENT = /\A[A-Za-z0-9_.-]+\z/
  WHITESPACE_ONLY = /\A[\u0009-\u000D\u0020\u0085\u00A0\u1680\u2000-\u200A\u2028\u2029\u202F\u205F\u3000]*\z/
  DECIMAL = /\A[+-]?(?:0|[1-9][0-9]*)\z/
  NUMERIC_PREFIX = /\A[+-]?(?:[0-9]|\.[0-9])/
  RESERVED = %w[~ null true false yes no on off .nan .inf +.inf -.inf].freeze

  # Bound collection nesting before Psych can build a deep syntax tree.
  class LimitedTree < Psych::TreeBuilder
    def initialize
      super
      @depth = 0
      @documents = 0
    end

    def start_document(version, tags, implicit)
      raise Invalid, 'YAML directives are forbidden' unless version.empty? && tags.empty?

      @documents += 1
      raise Invalid, 'expected exactly one YAML document' if @documents > 1
      super
    end

    def start_mapping(*args)
      start_collection
      super
    end

    def start_sequence(*args)
      start_collection
      super
    end

    def end_mapping
      @depth -= 1
      super
    end

    def end_sequence
      @depth -= 1
      super
    end

    private

    def start_collection
      @depth += 1
      raise Unsupported, "YAML nesting exceeds #{MAX_NESTING} collections" if @depth > MAX_NESTING
    end
  end

  def initialize(root)
    @root = File.expand_path(root)
  end

  # Inventory exact spellings even on case-insensitive filesystems.
  def inventory(dir = '', depth = 1)
    Dir.each_child(File.join(@root, dir)) do |name|
      @entries += 1
      raise Unsupported, "inventory exceeds #{MAX_ENTRIES} entries" if @entries > MAX_ENTRIES
      path = dir.empty? ? name : File.join(dir, name)
      raise Invalid, "invalid path #{path.inspect}" unless name.b.match?(SEGMENT)
      raise Unsupported, "path #{path.inspect} exceeds #{MAX_PATH_DEPTH} segments" if depth > MAX_PATH_DEPTH
      stat = File.lstat(File.join(@root, path))
      raise Invalid, "cross-device entry #{path.inspect}" unless stat.dev == @device
      if stat.directory?
        inventory(path, depth + 1)
      elsif stat.file? && stat.nlink == 1
        raise Unsupported, "#{path} exceeds #{MAX_FILE_BYTES} bytes" if stat.size > MAX_FILE_BYTES
        @total_bytes += stat.size
        raise Unsupported, "inventory exceeds #{MAX_TOTAL_BYTES} file bytes" if @total_bytes > MAX_TOTAL_BYTES
        @files[path] = stat
      else
        raise Invalid, "link or special file #{path}"
      end
    end
  end

  def same_file?(actual, expected)
    actual.file? && actual.nlink == 1 && actual.dev == expected.dev && actual.ino == expected.ino &&
      actual.size == expected.size && actual.mtime == expected.mtime && actual.ctime == expected.ctime
  end

  def read(path)
    expected = @files.fetch(path) { raise Invalid, "invalid or missing file #{path.inspect}" }
    flags = File::RDONLY
    flags |= File::NOFOLLOW if File.const_defined?(:NOFOLLOW)
    flags |= File::NONBLOCK if File.const_defined?(:NONBLOCK)
    File.open(File.join(@root, path), flags) do |file|
      raise Unreadable, 'file changed after inventory' unless same_file?(file.stat, expected)

      data = file.binmode.read(MAX_FILE_BYTES + 1) || ''.b
      unless data.bytesize == expected.size && same_file?(file.stat, expected)
        raise Unreadable, 'file changed during read'
      end

      data.force_encoding(Encoding::UTF_8)
      raise Invalid, 'expected UTF-8' unless data.valid_encoding?
      data
    end
  end

  def string(value)
    unless value.is_a?(String) && value.valid_encoding? && !value.include?("\0") && !value.match?(WHITESPACE_ONLY)
      raise Invalid, 'expected a nonblank Unicode string without NUL'
    end
    value
  end

  # Inspect the syntax tree before duplicate keys or type information are lost.
  def decode(node)
    unless node && !node.is_a?(Psych::Nodes::Alias) && !node.anchor && !node.tag
      raise Invalid, 'anchors, aliases and explicit tags are forbidden'
    end
    case node
    when Psych::Nodes::Mapping
      result = {}
      node.children.each_slice(2) do |key, value|
        name = string(decode(key))
        raise Invalid, "duplicate or merge key #{name.inspect}" if name == '<<' || result.key?(name)
        result[name] = decode(value)
      end
      result
    when Psych::Nodes::Sequence
      items = node.children.map { |child| decode(child) }
      raise Invalid, 'duplicate list entry' unless items.uniq.size == items.size
      items
    when Psych::Nodes::Scalar
      scalar(node)
    else
      raise Invalid, 'unexpected YAML node'
    end
  end

  def scalar(node)
    raw = string(node.value)
    return raw unless node.style == Psych::Nodes::Scalar::PLAIN
    return true if raw == 'true'
    return false if raw == 'false'

    if raw.match?(DECIMAL)
      # Check the length before converting a potentially very long decimal.
      digits = raw.delete_prefix('+').delete_prefix('-')
      if digits.length > 16 || digits.to_i(10) > MAX_INTEGER
        raise Invalid, 'integer outside the supported decimal range'
      end
      return raw.to_i(10)
    end
    if raw.match?(NUMERIC_PREFIX) || RESERVED.include?(raw.tr('A-Z', 'a-z'))
      raise Invalid, "ambiguous plain scalar #{raw.inspect}"
    end
    raw
  end

  def load_file(path)
    data = read(path)
    raise Invalid, 'leading UTF-8 byte order mark' if data.start_with?("\uFEFF")
    if data.match?(/[\u0085\u2028\u2029]/)
      raise Invalid, 'use escapes for U+0085, U+2028 and U+2029 in YAML'
    end
    if data.match?(/(?:\A|[\r\n])%/)
      raise Invalid, 'YAML directives are forbidden'
    end

    tree = LimitedTree.new
    Psych::Parser.new(tree).parse(data)
    docs = tree.root.children
    raise Invalid, 'expected exactly one YAML document' unless docs.size == 1
    decode(docs.first.root)
  rescue Psych::Exception => e
    raise Invalid, e.message
  end

  def at(path)
    yield
  rescue Invalid, Unsupported, Unreadable => e
    raise e.class, "#{path}: #{e.message}"
  rescue SystemCallError, IOError => e
    raise Unreadable, "#{path}: #{e.message}"
  end

  def record(map, required, optional = [])
    raise Invalid, 'expected a mapping' unless map.is_a?(Hash)
    missing = required - map.keys
    extra = map.keys - required - optional
    raise Invalid, "missing fields #{missing.join(', ')}" unless missing.empty?
    raise Invalid, "unknown fields #{extra.join(', ')}" unless extra.empty?
    map
  end

  def list(values, allow_empty = false)
    raise Invalid, 'expected a list' unless values.is_a?(Array)
    raise Invalid, 'expected a nonempty list' if values.empty? && !allow_empty
    values
  end

  def reference(path, role)
    segments = string(path).split('/', MAX_PATH_DEPTH + 1)
    if segments.size > MAX_PATH_DEPTH
      raise Unsupported, "#{role} path exceeds #{MAX_PATH_DEPTH} segments"
    end
    unless segments.all? { |segment| segment.match?(SEGMENT) && segment != '.' && segment != '..' }
      raise Invalid, "invalid #{role} path #{path.inspect}"
    end
    raise Invalid, "missing #{role} file #{path.inspect}" unless @files.key?(path)
  end

  def manifest
    m = load_file('gsp.yaml')
    raise Invalid, 'expected a mapping with a spec field' unless m.is_a?(Hash)
    spec = string(m['spec'])
    raise Unsupported, "unsupported spec #{spec.inspect}" unless spec == 'gsp/0.1'

    record(m, %w[spec id version name requirements verification],
           %w[guide configuration target capabilities permissions license])
    unless string(m['id']).match?(%r{\A[a-z][a-z0-9-]*/[a-z][a-z0-9-]*\z})
      raise Invalid, 'bad package id'
    end
    unless string(m['version']).match?(/\A(0|[1-9][0-9]*)(\.(0|[1-9][0-9]*)){2}\z/)
      raise Invalid, 'bad package version'
    end
    string(m['name'])
    string(m['license']) if m.key?('license')
    if m.key?('target')
      target = record(m['target'], [], %w[os minimum_os arch toolchain])
      raise Invalid, 'empty target' if target.empty?
      target.each_value { |value| string(value) }
    end
    list(m.fetch('capabilities', []), true).each { |item| string(item) }
    record(m.fetch('permissions', {}), [], %w[build verify runtime]).each_value do |requests|
      list(requests, true).each { |item| string(item) }
    end
    referenced = ['gsp.yaml']
    %w[requirements verification configuration guide].each do |field|
      next unless m.key?(field)

      path = m[field]
      reference(path, field)
      raise Invalid, "file #{path.inspect} serves more than one role" if referenced.include?(path)
      referenced << path
    end
    m
  end

  def configuration(path)
    params = record(load_file(path), ['parameters'])['parameters']
    raise Invalid, 'expected nonempty parameters mapping' unless params.is_a?(Hash) && !params.empty?
    params.each do |name, param|
      raise Invalid, "bad parameter #{name}" unless name.match?(/\A[a-z][a-z0-9_]*\z/)
      record(param, %w[description choices default])
      string(param['description'])
      choices = list(param['choices'])
      types = choices.map { |v| [true, false].include?(v) ? :boolean : v.class }.uniq
      unless types.size == 1 && [:boolean, String, Integer].include?(types.first)
        raise Invalid, "invalid choices for #{name}"
      end
      unless choices.any? { |choice| choice.eql?(param['default']) }
        raise Invalid, "bad default for #{name}"
      end
    end
  end

  def rows(path, key, fields)
    items = record(load_file(path), [key])[key]
    list(items).map do |row|
      record(row, fields)
      (fields - ['covers']).each { |field| string(row[field]) }
      id = row['id']
      raise Invalid, "invalid id #{id.inspect}" unless id.match?(/\A[A-Z][A-Z0-9]*-[1-9][0-9]*\z/)
      raise Invalid, "duplicate id #{id}" if @ids.key?(id)
      @ids[id] = true
      yield row
      id
    end
  end

  def check
    at('inventory') do
      root = File.lstat(@root)
      raise Invalid, 'package root must be a directory' unless root.directory?

      @files = {}
      @entries = 0
      @total_bytes = 0
      @device = root.dev
      inventory
    end
    m = at('gsp.yaml') { manifest }
    at(m['configuration']) { configuration(m['configuration']) } if m.key?('configuration')
    at(m['guide']) { read(m['guide']) } if m.key?('guide')
    @ids = {}
    requirements = at(m['requirements']) do
      rows(m['requirements'], 'requirements', %w[id priority statement]) do |row|
        raise Invalid, "bad priority for #{row['id']}" unless %w[MUST SHOULD MAY].include?(row['priority'])
      end
    end
    covered = []
    checks = at(m['verification']) do
      results = rows(m['verification'], 'checks', %w[id covers method given when then]) do |row|
        methods = %w[static unit integration behavioral visual performance human]
        raise Invalid, "bad method for #{row['id']}" unless methods.include?(row['method'])
        covered.concat(list(row['covers']).map { |id| string(id) })
      end
      unknown = covered - requirements
      missing = requirements - covered
      raise Invalid, "unknown requirements #{unknown.inspect}" unless unknown.empty?
      raise Invalid, "uncovered requirements #{missing.join(', ')}" unless missing.empty?
      results
    end
    "#{m['id']} #{m['version']}: #{requirements.size} requirements, #{checks.size} checks"
  end
end

if $PROGRAM_NAME == __FILE__
  unless ARGV.size == 1
    warn 'usage: ruby tools/check.rb PACKAGE'
    exit 2
  end
  begin
    puts "Structure valid: #{Package.new(ARGV.first).check}"
  rescue Package::Invalid => e
    abort "Invalid package: #{e.message}"
  rescue Package::Unsupported => e
    warn "Unsupported package: #{e.message}"
    exit 3
  rescue Package::Unreadable => e
    warn "Unreadable package: #{e.message}"
    exit 4
  end
end
