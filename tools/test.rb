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
  reject = lambda do |file, data|
    write.call(file, data)
    begin
      Package.new(dir).check
      abort "unexpectedly accepted #{file}: #{data.inspect}"
    rescue RuntimeError
      count += 1
    ensure
      write.call(file, files.fetch(file))
    end
  end

  ['name: duplicate', 'extra: unknown', 'guide: ../outside', 'guide: Requirements.yaml',
   'target: {}', 'target: {os: true}', 'permissions: {inspect: []}', 'permissions: {build: true}',
   'capabilities: [a, a]', 'license: &anchor value', 'license: !!str value', 'license: *alias',
   'license: 2020-01-01', 'license: "  "', '<<: {}', '---', "\xff"].each do |suffix|
    reject.call('gsp.yaml', manifest + suffix)
  end
  reject.call('gsp.yaml', manifest.sub('0.1', '0.2'))
  reject.call('gsp.yaml', manifest.sub('1.0.0', '01.0.0'))
  reject.call('requirements.yaml', requirements.sub('MUST', 'must'))
  reject.call('requirements.yaml', requirements + "  - {id: UI-2, priority: MAY, statement: Exit}\n")
  reject.call('acceptance.yaml', checks.sub('TEST-1', 'UI-1'))
  reject.call('acceptance.yaml', checks.sub('UI-1', 'UI-9'))
  reject.call('acceptance.yaml', checks.sub('human', 'unknown'))
  reject.call('config.yaml', config.sub('false', '1'))
  reject.call('config.yaml', config.sub('default: true', 'default: "true"'))
  reject.call('config.yaml', config.gsub('true', '0x10').sub('false', '1'))
  File.symlink('requirements.yaml', File.join(dir, 'link'))
  reject.call('gsp.yaml', files['gsp.yaml'])
  puts "Passed 2 valid packages and #{count} rejection cases"
end
