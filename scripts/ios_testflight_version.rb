# frozen_string_literal: true

# The normal next-version rule includes Apple TestFlight history, so an
# upload followed by a failed Git push cannot leave the next run stuck.
module IosTestflightVersion
  CLOSED = %w[ACCEPTED PENDING_APPLE_RELEASE PENDING_DEVELOPER_RELEASE
              PROCESSING_FOR_DISTRIBUTION READY_FOR_DISTRIBUTION
              REPLACED_WITH_NEW_VERSION].freeze
  OPEN = %w[DEVELOPER_REJECTED IN_REVIEW INVALID_BINARY METADATA_REJECTED
            PREPARE_FOR_SUBMISSION READY_FOR_REVIEW REJECTED
            WAITING_FOR_EXPORT_COMPLIANCE WAITING_FOR_REVIEW].freeze

  def self.semver(value)
    match = value.is_a?(String) && /\A(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)\z/.match(value)
    raise ArgumentError, "Unsupported version: #{value.inspect}" unless match
    match.captures.map(&:to_i)
  end

  def self.resolve(source_version:, version_mode:, versions:, prereleases:)
    source = semver(source_version)
    raise ArgumentError, 'Expected version arrays' unless versions.is_a?(Array) && prereleases.is_a?(Array)
    rows = versions.map do |record|
      attributes = record.fetch('attributes')
      state = attributes.fetch('appVersionState')
      raise ArgumentError, "Unknown App Store version state: #{state.inspect}" unless (CLOSED + OPEN).include?(state)
      [semver(attributes.fetch('versionString')), state]
    end
    raise ArgumentError, 'Duplicate App Store versions' unless rows.map(&:first).uniq.size == rows.size
    closed = rows.select { |_, state| CLOSED.include?(state) }.map(&:first)
    raise ArgumentError, 'No approved or distributed iOS App Store version found' if closed.empty?
    latest_closed = closed.max
    beta = prereleases.map do |record|
      attributes = record.fetch('attributes')
      raise ArgumentError, 'Unexpected prerelease platform' unless attributes.fetch('platform') == 'IOS'
      semver(attributes.fetch('version'))
    end
    raise ArgumentError, 'Duplicate iOS prerelease versions' unless beta.uniq.size == beta.size
    case version_mode
    when 'next_version'
      base = ([source, latest_closed] + beta).max
      candidate = [base[0], base[1], base[2] + 1]
    when 'rebuild_current_version'
      pending = rows.select { |version, state| OPEN.include?(state) && (version <=> latest_closed) == 1 }
      raise ArgumentError, "Expected exactly one pending iOS App Store version, found #{pending.size}" unless pending.size == 1
      candidate = pending.first.first
      raise ArgumentError, 'Pending version is older than pubspec' if (candidate <=> source) == -1
      raise ArgumentError, 'A newer TestFlight version already exists' if beta.any? { |v| (v <=> candidate) == 1 }
    else
      raise ArgumentError, "Unsupported version mode: #{version_mode.inspect}"
    end
    raise ArgumentError, 'Candidate is not newer than latest approved version' unless (candidate <=> latest_closed) == 1
    newer = rows.select { |version, _| (version <=> candidate) == 1 }
    unless newer.empty?
      raise ArgumentError, "App Store contains newer versions: #{newer.map { |v, s| "#{v.join('.')}(#{s})" }.join(', ')}"
    end
    puts "Version inputs: pubspec=#{source_version}, approved=#{latest_closed.join('.')}, TestFlight=#{beta.map { |v| v.join('.') }.join(',')}, mode=#{version_mode}"
    candidate.join('.')
  end
end
