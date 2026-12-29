# Structural validation for trusted local packages. Never evaluate package instructions.
require 'psych'

class Package
  def initialize(root)
    @root = root
    @files = {}
    @scanner = Psych::ScalarScanner.new(Psych::ClassLoader::Restricted.new([], []))
  end

  # Inventory exact spellings even on case-insensitive filesystems.
  def inventory(dir = '')
    Dir.each_child(File.join(@root, dir)) do |name|
      path = dir.empty? ? name : File.join(dir, name)
      raise "invalid path #{path.inspect}" unless name.match?(/\A[a-zA-Z0-9_.-]+\z/)
      file = File.join(@root, path)
      stat = File.lstat(file)
      if stat.directory?
        inventory(path)
      elsif stat.file? && stat.nlink == 1
        @files[path] = file
      else
        raise "link or special file #{path}"
      end
    end
  end

  def read(path)
    file = @files.fetch(path) { raise "invalid or missing file #{path.inspect}" }
    data = File.binread(file).force_encoding('UTF-8')
    raise "#{path} is not UTF-8" unless data.valid_encoding?
    data
  end

  def string(value)
    raise "expected nonblank string, got #{value.inspect}" unless value.is_a?(String) && value.match?(/[^[:space:]]/)
    value
  end

  # Inspect the syntax tree before duplicate keys or type information are lost.
  def decode(node)
    raise 'anchors, aliases and tags forbidden' if node.anchor || node.tag
    case node
    when Psych::Nodes::Mapping
      result = {}
      node.children.each_slice(2) do |key, value|
        name = string(decode(key))
        raise "duplicate or merge key #{name}" if name == '<<' || result.key?(name)
        result[name] = decode(value)
      end
      result
    when Psych::Nodes::Sequence
      items = node.children.map { |child| decode(child) }
      raise 'duplicate list entry' unless items.uniq.size == items.size
      items
    when Psych::Nodes::Scalar
      raw = node.value
      return string(raw) unless node.plain
      value = @scanner.tokenize(raw)
      return string(value) if value.is_a?(String)
      return value if [true, false].include?(value)
      return value if value.is_a?(Integer) && raw.match?(/\A[+-]?(0|[1-9][0-9]*)\z/)
      raise "unsupported scalar #{raw.inspect}"
    else
      raise 'unsupported YAML node'
    end
  end

  def load_file(path)
    docs = Psych.parse_stream(read(path)).children
    raise 'expected one YAML document' unless docs.size == 1
    decode(docs.first.root)
  rescue Psych::Exception, RuntimeError, ArgumentError => e
    raise "#{path}: #{e.message}"
  end

  def record(map, required, optional = [])
    raise 'expected a mapping' unless map.is_a?(Hash)
    missing = required - map.keys
    extra = map.keys - required - optional
    raise "missing fields #{missing.join(', ')}" unless missing.empty?
    raise "unknown fields #{extra.join(', ')}" unless extra.empty?
    map
  end

  def list(values, allow_empty = false)
    raise 'expected a list' unless values.is_a?(Array)
    raise 'empty list' if values.empty? && !allow_empty
    values
  end

  def manifest
    m = record(load_file('gsp.yaml'), %w[spec id version name requirements verification],
               %w[guide configuration target capabilities permissions license])
    raise 'unsupported spec' unless m['spec'] == 'gsp/0.1'
    raise 'bad package id' unless string(m['id']).match?(%r{\A[a-z][a-z0-9-]*/[a-z][a-z0-9-]*\z})
    raise 'bad version' unless string(m['version']).match?(/\A(0|[1-9]\d*)(\.(0|[1-9]\d*)){2}\z/)
    string(m['name'])
    string(m['license']) if m.key?('license')
    read(m['guide']) if m.key?('guide')
    if m.key?('target')
      target = record(m['target'], [], %w[os minimum_os arch toolchain])
      raise 'empty target' if target.empty?
      target.each_value { |value| string(value) }
    end
    list(m.fetch('capabilities', []), true).each { |item| string(item) }
    record(m.fetch('permissions', {}), [], %w[build verify runtime]).each_value do |requests|
      list(requests, true).each { |item| string(item) }
    end
    m
  end

  def configuration(path)
    params = record(load_file(path), ['parameters'])['parameters']
    raise 'expected parameters' unless params.is_a?(Hash) && !params.empty?
    params.each do |name, param|
      raise "bad parameter #{name}" unless name.match?(/\A[a-z][a-z0-9_]*\z/)
      record(param, %w[description choices default])
      string(param['description'])
      choices = list(param['choices'])
      types = choices.map { |v| [true, false].include?(v) ? :boolean : v.class }.uniq
      raise "invalid choices for #{name}" unless types.size == 1 && [:boolean, String, Integer].include?(types.first)
      raise "bad default for #{name}" unless choices.include?(param['default'])
    end
  end

  def rows(path, key, fields)
    items = record(load_file(path), [key])[key]
    list(items).map do |row|
      record(row, fields)
      (fields - ['covers']).each { |field| string(row[field]) }
      id = row['id']
      raise "invalid id #{id}" unless id.match?(/\A[A-Z][A-Z0-9]*-[1-9]\d*\z/)
      raise "duplicate id #{id}" if @ids.key?(id)
      @ids[id] = true
      yield row
      id
    end
  end

  def check
    raise 'package root must be a directory' unless File.lstat(@root).directory?
    inventory
    m = manifest
    configuration(m['configuration']) if m.key?('configuration')
    @ids = {}
    requirements = rows(m['requirements'], 'requirements', %w[id priority statement]) do |row|
      raise "bad priority for #{row['id']}" unless %w[MUST SHOULD MAY].include?(row['priority'])
    end
    covered = []
    checks = rows(m['verification'], 'checks', %w[id covers method given when then]) do |row|
      methods = %w[static unit integration behavioral visual performance human]
      raise "bad method for #{row['id']}" unless methods.include?(row['method'])
      covered.concat(list(row['covers']))
    end
    unknown = covered - requirements
    missing = requirements - covered
    raise "unknown requirements #{unknown.inspect}" unless unknown.empty?
    raise "uncovered requirements #{missing.join(', ')}" unless missing.empty?
    "#{m['id']} #{m['version']}: #{requirements.size} requirements, #{checks.size} checks"
  end
end

if $PROGRAM_NAME == __FILE__
  abort 'usage: ruby tools/check.rb PACKAGE' unless ARGV.size == 1
  begin
    puts "Structure valid: #{Package.new(ARGV.first).check}"
  rescue RuntimeError, SystemCallError => e
    abort "Invalid package: #{e.message}"
  end
end
