# frozen_string_literal: true
require_relative 'ios_testflight_version'

def store(version, state = 'READY_FOR_DISTRIBUTION')
  { 'attributes' => { 'versionString' => version, 'appVersionState' => state } }
end

def beta(version, platform = 'IOS')
  { 'attributes' => { 'version' => version, 'platform' => platform } }
end

def resolve(source, stores, betas = [], mode = 'next_version')
  IosTestflightVersion.resolve(source_version: source, version_mode: mode,
                               versions: stores, prereleases: betas)
end

def eq(expected, actual)
  raise "Expected #{expected.inspect}, got #{actual.inspect}" unless expected == actual
end

def fails(message)
  begin
    yield
  rescue ArgumentError => e
    raise "Wrong error: #{e.message}" unless e.message.include?(message)
    return
  end
  raise "Expected failure: #{message}"
end

eq('1.0.52', resolve('1.0.50', [store('1.0.51')]))
eq('1.0.52', resolve('1.0.50', [store('1.0.50')], [beta('1.0.51')]))
eq('1.0.53', resolve('1.0.52', [store('1.0.51')], [beta('1.0.51')]))
eq('1.0.52', resolve('1.0.51', [store('1.0.51')]))
eq('1.0.52', resolve('1.0.50', [store('1.0.51'), store('1.0.52', 'PREPARE_FOR_SUBMISSION')]))
eq('1.0.52', resolve('1.0.50', [store('1.0.51'), store('1.0.52', 'PREPARE_FOR_SUBMISSION')], [beta('1.0.52')], 'rebuild_current_version'))
eq('1.10.1', resolve('1.9.99', [store('1.10.0')]))
fails('newer versions') { resolve('1.0.50', [store('1.0.51'), store('1.0.54', 'PREPARE_FOR_SUBMISSION')]) }
fails('exactly one pending') { resolve('1.0.51', [store('1.0.51')], [], 'rebuild_current_version') }
fails('older than pubspec') { resolve('1.0.53', [store('1.0.51'), store('1.0.52', 'PREPARE_FOR_SUBMISSION')], [], 'rebuild_current_version') }
fails('newer TestFlight') { resolve('1.0.52', [store('1.0.51'), store('1.0.52', 'PREPARE_FOR_SUBMISSION')], [beta('1.0.53')], 'rebuild_current_version') }
fails('Unknown App Store') { resolve('1.0.50', [store('1.0.51', 'UNKNOWN')]) }
fails('No approved') { resolve('1.0.50', []) }
fails('Unsupported version') { resolve('1.0.50', [store('1.0.51')], [beta('1.0')]) }
fails('Unexpected prerelease platform') { resolve('1.0.50', [store('1.0.51')], [beta('1.0.52', 'MAC_OS')]) }
fails('Duplicate App Store') { resolve('1.0.50', [store('1.0.51'), store('1.0.51')]) }
fails('Duplicate iOS prerelease') { resolve('1.0.50', [store('1.0.51')], [beta('1.0.52'), beta('1.0.52')]) }
puts '17 version-policy regression cases passed'
