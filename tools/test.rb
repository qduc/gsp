require 'open3'
require 'rbconfig'
require 'tmpdir'
require_relative 'check'

manifest = <<~YAML
  spec: "gsp/0.1"
  id: example/greeting
  version: "1.0.0"
  name: Greeting
  requirements: requirements.yaml
  verification: acceptance.yaml
YAML
requirements = <<~YAML
  requirements:
    - {id: UI-1, priority: MUST, statement: Display greeting}
YAML
checks = <<~YAML
  checks:
    - {id: TEST-1, covers: [UI-1], method: human, given: Fresh install, when: Launch, then: Greeting appears}
YAML
config = <<~YAML
  parameters:
    enabled: {description: Enable greeting, choices: [true, false], default: true}
YAML

Dir.mktmpdir do |dir|
  files = { 'gsp.yaml' => manifest, 'requirements.yaml' => requirements, 'acceptance.yaml' => checks }
  write = ->(file, data) { File.binwrite(File.join(dir, file), data) }
  files.each { |file, data| write.call(file, data) }
  Package.new(dir).check
  files['gsp.yaml'] += "configuration: config.yaml\n"
  files['config.yaml'] = config
  files.each { |file, data| write.call(file, data) }
  Package.new(dir).check

  count = 0
  valid = 2
  reject = lambda do |file, data, error = Package::Invalid, message = nil|
    write.call(file, data)
    begin
      Package.new(dir).check
      abort "unexpectedly accepted #{file}: #{data.inspect}"
    rescue error => e
      abort "unexpected diagnostic: #{e.message}" if message && !e.message.include?(message)
      count += 1
    ensure
      write.call(file, files.fetch(file))
    end
  end
  accept = lambda do |file, data|
    write.call(file, data)
    Package.new(dir).check
    valid += 1
  ensure
    write.call(file, files.fetch(file))
  end

  ['name: duplicate', 'extra: unknown', 'guide: ../outside', 'guide: Requirements.yaml',
   'target: {}', 'target: {os: true}', 'permissions: {inspect: []}', 'permissions: {build: true}',
   'capabilities: [a, a]', 'license: &anchor value', 'license: !!str value', 'license: *alias',
   'license: 2020-01-01', 'license: "  "', '<<: {}', '---', "\xff"].each do |suffix|
    reject.call('gsp.yaml', manifest + suffix)
  end
  reject.call('gsp.yaml', manifest.sub('0.1', '0.2'), Package::Unsupported)
  reject.call('gsp.yaml', manifest.sub('1.0.0', '01.0.0'))
  reject.call('requirements.yaml', requirements.sub('MUST', 'must'))
  reject.call('requirements.yaml', requirements + "  - {id: UI-2, priority: MAY, statement: Exit}\n")
  reject.call('acceptance.yaml', checks.sub('TEST-1', 'UI-1'))
  reject.call('acceptance.yaml', checks.sub('UI-1', 'UI-9'))
  reject.call('acceptance.yaml', checks.sub('human', 'unknown'))
  reject.call('config.yaml', config.sub('false', '1'))
  reject.call('config.yaml', config.sub('default: true', 'default: "true"'))
  reject.call('config.yaml', config.gsub('true', '0x10').sub('false', '1'))

  reject.call('gsp.yaml', "spec: gsp/future\nfuture_field: anything\n", Package::Unsupported)
  ['', ' true', ' 5', ' ""', ' []', ' {}'].each do |value|
    reject.call('gsp.yaml', "spec:#{value}\n")
  end
  ["\uFEFF#{manifest}", "%YAML 1.2\n---\n#{manifest}", "%TAG ! tag\n---\n#{manifest}",
   "# comment\r%FUTURE directive\r---\r#{manifest}", "#{manifest}license: \"line\n%text\n here\"\n",
   "#{manifest}license: ! value\n", "#{manifest}license: \"\\0\"\n",
   "#{manifest}license: \"\\uD800\"\n", "#{manifest}license: \"\\U00110000\"\n",
   "#{manifest}license: \"a\u0085b\"\n", "#{manifest}license: \"a\u2028b\"\n",
   "#{manifest}# a\u2029b\n", "#{manifest}license: [\n", "#{manifest}true: boolean key\n",
   "#{manifest}\"\\x00\": nul key\n", "#{manifest}\"<<\": merge-like\n",
   "#{manifest}target: {os: a, 'os': b}\n", "#{manifest}---\n---\n",
   "---\n...\n", '# comment only'].each do |data|
    reject.call('gsp.yaml', data)
  end
  reject.call('gsp.yaml', "#{manifest}capabilities: [{a: 1, b: true}, {b: true, a: 1}]\n",
              Package::Invalid, 'duplicate list entry')
  reject.call('gsp.yaml', "#{manifest}capabilities: [[a, b], [b, a]]\n", Package::Invalid, 'expected a nonblank')
  reject.call('gsp.yaml', "#{manifest}permissions: {verify: [check, check]}\n")
  reject.call('gsp.yaml', "#{manifest}target: {os: something, future: unknown}\n")
  reject.call('gsp.yaml', "#{manifest}capabilities: [true]\n")
  reject.call('gsp.yaml', "#{manifest}license: >\n  \n")
  reject.call('gsp.yaml', "#{manifest}license: \" \\N\\L\\P\\_\\u1680\\u2007\\u202F\\u205F\\u3000\"\n")

  %w[1a +23abc -.5 .4kg 001 1e2 3:00 1_000 2026-12-29 +.Inf -.INF .NaN
     0x10 True FALSE YeS nO oN OFF nUlL ~].each do |token|
    reject.call('gsp.yaml', "#{manifest}license: #{token}\n", Package::Invalid, 'ambiguous plain scalar')
    accept.call('gsp.yaml', "#{manifest}license: '#{token}'\n")
  end
  accept.call('gsp.yaml', "# comment\n---\n#{manifest}license: |\n  23 words\n...\n")
  accept.call('gsp.yaml', "#{manifest}license: \"\\L\\P\\N\\u180E\"\n")
  accept.call('gsp.yaml', "#{manifest}license: \"prefix\\N\\L\\P\"\n")
  accept.call('gsp.yaml', "#{manifest}capabilities: [é, e\u0301]\npermissions: {build: [new-capability]}\n")

  numbers = <<~YAML
    parameters:
      count: {description: Number to display, choices: [-9007199254740991, +9007199254740991, +0], default: -0}
  YAML
  accept.call('config.yaml', numbers)
  reject.call('config.yaml', numbers.sub('+9007199254740991', '+9007199254740992'))
  reject.call('config.yaml', numbers.sub('-9007199254740991', '-9007199254740992'))
  reject.call('config.yaml', numbers.sub('+0]', '+0, -0]'), Package::Invalid, 'duplicate list entry')
  reject.call('config.yaml', numbers.sub('+0]', '+0, "0"]'))
  reject.call('config.yaml', numbers.sub('default: -0', 'default: "0"'))
  accept.call('config.yaml', config.sub('enabled:', '"on":'))
  reject.call('config.yaml', config.sub('enabled:', 'on:'))
  reject.call('config.yaml', config.sub('description:', 'extra: no-value, description:'))

  reject.call('requirements.yaml', requirements.sub('UI-1', 'UI-01'))
  reject.call('requirements.yaml', requirements.sub('statement:', 'extra: arg, statement:'))
  reject.call('acceptance.yaml', checks.sub('[UI-1]', '[UI-1, UI-1]'))
  reject.call('acceptance.yaml', checks.sub('[UI-1]', '[true]'))
  reject.call('acceptance.yaml', checks.sub('[UI-1]', '[]'))
  reject.call('acceptance.yaml', checks.sub('then:', 'extra: arg, then:'))

  Dir.mkdir(File.join(dir, 'nested'))
  write.call('nested/requirements.yaml', requirements)
  write.call('guide.md', "# This is a guide, with UTF-8 text é\n")
  write.call('binary', "\xff\x00".b)
  accept.call('gsp.yaml', manifest.sub('requirements: requirements.yaml', 'requirements: nested/requirements.yaml') +
                          "guide: guide.md\n")
  %w[/requirements.yaml ./requirements.yaml nested ./nested/requirements.yaml nested//requirements.yaml
     nested/requirements.yaml/ nested/../requirements.yaml nested\\requirements.yaml Nested/requirements.yaml].each do |path|
    reject.call('gsp.yaml', manifest.sub('requirements: requirements.yaml', "requirements: '#{path}'"))
  end
  reject.call('gsp.yaml', "#{manifest}guide: gsp.yaml\n", Package::Invalid, 'more than one role')
  reject.call('gsp.yaml', "#{manifest}configuration: requirements.yaml\n", Package::Invalid, 'more than one role')
  reject.call('gsp.yaml', manifest.sub('acceptance.yaml', 'requirements.yaml'), Package::Invalid, 'more than one role')
  reject.call('gsp.yaml', "#{manifest}guide: binary\n", Package::Invalid, 'binary: expected UTF-8')
  write.call('invalid name', '')
  reject.call('gsp.yaml', manifest, Package::Invalid, 'invalid path')
  File.unlink(File.join(dir, 'invalid name'))

  File.symlink('requirements.yaml', File.join(dir, 'link'))
  reject.call('gsp.yaml', files['gsp.yaml'], Package::Invalid, 'link or special file')
  File.unlink(File.join(dir, 'link'))
  File.link(File.join(dir, 'requirements.yaml'), File.join(dir, 'hardlink'))
  reject.call('gsp.yaml', files['gsp.yaml'], Package::Invalid, 'link or special file')
  File.unlink(File.join(dir, 'hardlink'))
  if File.respond_to?(:mkfifo)
    File.mkfifo(File.join(dir, 'pipe'))
    reject.call('gsp.yaml', files['gsp.yaml'], Package::Invalid, 'link or special file')
    File.unlink(File.join(dir, 'pipe'))
  end

  depth = Package::MAX_NESTING
  nested_yaml = ->(n) { "#{manifest}capabilities: #{'[' * n}x#{']' * n}\n" }
  reject.call('gsp.yaml', nested_yaml.call(depth - 1), Package::Invalid, 'expected a nonblank')
  reject.call('gsp.yaml', nested_yaml.call(depth), Package::Unsupported, 'YAML nesting')

  added_entries = Package::MAX_ENTRIES - (Dir.children(dir).size + Dir.children(File.join(dir, 'nested')).size)
  added_entries.times { |index| write.call("extra-#{index}", '') }
  accept.call('gsp.yaml', files['gsp.yaml'])
  write.call('extra-over-limit', '')
  reject.call('gsp.yaml', files['gsp.yaml'], Package::Unsupported, 'inventory exceeds 256 entries')
  Dir.glob(File.join(dir, 'extra-*')).each { |file| File.unlink(file) }

  long_dir = dir
  (Package::MAX_PATH_DEPTH - 1).times do
    long_dir = File.join(long_dir, 'd')
    Dir.mkdir(long_dir)
  end
  write.call("#{long_dir.delete_prefix(dir + '/')}/leaf", '')
  accept.call('gsp.yaml', files['gsp.yaml'])
  Dir.mkdir(File.join(long_dir, 'over'))
  File.binwrite(File.join(long_dir, 'over', 'leaf'), '')
  reject.call('gsp.yaml', files['gsp.yaml'], Package::Unsupported, 'exceeds 16 segments')
  File.unlink(File.join(long_dir, 'over', 'leaf'))
  Dir.rmdir(File.join(long_dir, 'over'))

  write.call('large', '')
  File.truncate(File.join(dir, 'large'), Package::MAX_FILE_BYTES)
  accept.call('gsp.yaml', files['gsp.yaml'])
  File.truncate(File.join(dir, 'large'), Package::MAX_FILE_BYTES + 1)
  reject.call('gsp.yaml', files['gsp.yaml'], Package::Unsupported, 'exceeds 1048576 bytes')
  File.unlink(File.join(dir, 'large'))

  bytes_left = Package::MAX_TOTAL_BYTES - Dir.glob(File.join(dir, '**', '*')).select { |p| File.file?(p) }.sum { |p| File.size(p) }
  8.times do |index|
    bytes = [bytes_left, Package::MAX_FILE_BYTES].min
    write.call("large-#{index}", '')
    File.truncate(File.join(dir, "large-#{index}"), bytes)
    bytes_left -= bytes
  end
  accept.call('gsp.yaml', files['gsp.yaml'])
  write.call('extra-byte', 'x')
  reject.call('gsp.yaml', files['gsp.yaml'], Package::Unsupported, 'inventory exceeds 8388608 file bytes')
  File.unlink(File.join(dir, 'extra-byte'))

  cli = lambda do |expected_status, output, *args|
    stdout, stderr, status = Open3.capture3(RbConfig.ruby, '--disable-gems', File.join(__dir__, 'check.rb'), *args)
    unless status.exitstatus == expected_status && (stdout + stderr).include?(output)
      abort "unexpected CLI result #{status.exitstatus}: #{stdout}#{stderr}"
    end
  end
  cli.call(0, 'Structure valid: example/greeting 1.0.0: 1 requirements, 1 checks', dir)
  cli.call(2, 'usage: ruby tools/check.rb PACKAGE')
  cli.call(4, 'Unreadable package: inventory:', File.join(dir, 'missing'))
  cli.call(1, 'Invalid package: inventory:', File.join(dir, 'requirements.yaml'))
  File.symlink(dir, File.join(dir, 'root-link'))
  cli.call(1, 'package root must be a directory', File.join(dir, 'root-link') + '/')
  File.unlink(File.join(dir, 'root-link'))
  write.call('gsp.yaml', "spec: gsp/future\n")
  cli.call(3, 'Unsupported package: gsp.yaml:', dir)
  write.call('gsp.yaml', "spec: true\n")
  cli.call(1, 'Invalid package: gsp.yaml:', dir)

  puts "Passed #{valid} valid packages, #{count} rejection cases and 7 CLI cases"
end
