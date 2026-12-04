"""Keep visual beat reads off disk and honor the mix master switch.

Generated adapters only; the content-addressed upstream files stay unchanged.
"""


def apply(relative, source, method_body):
    if relative.endswith('/BeatPulseSource.java'):
        # Both pulse and BPM consumers share one current-track cache with cine.
        source = source.replace(
            'if (FoliaModelManager.isInstalled(FoliaModelManager.Kind.BEAT_THIS)\n'
            '                && AutomixSettings.isFoliaEngine()) {',
            'if (AutomixSettings.isEnabled() && AutomixSettings.isFoliaEngine()) {')
        source = source.replace(
            'FoliaTrackProfile profile = source == null || !source.isFile()\n'
            '                    ? null : FoliaTrackProfiler.peek(source);',
            'FoliaTrackProfile profile = PlaybackBeatProfiles.peek(snapshot);')
        source = source.replace(
            '            java.io.File source = snapshot.player == null ? null : snapshot.player.getSourceFile();\n', '')
        source = source.replace(
            '        if (!FoliaModelManager.isInstalled(FoliaModelManager.Kind.BEAT_THIS)) return null;\n', '')
        source = method_body(source, 'private static FoliaTrackProfile readProfile(',
                             '        return PlaybackBeatProfiles.current(snapshot);')
        assert 'FoliaTrackProfiler.peek(' not in source
        assert 'new AudioPlayer(' not in source
        # The original global busy flag did not remember failed/completed songs.
        source = source.replace('    private static final AtomicBoolean ANALYSIS_IN_FLIGHT = new AtomicBoolean();\n', '')
        source = source.replace('        ANALYSIS_IN_FLIGHT.set(false);', '        PlaybackBeatProfiles.clear();')
        return source
    if relative.endswith('/CineBeatSource.java'):
        source = source.replace(
            '        if (!FoliaModelManager.isInstalled(FoliaModelManager.Kind.BEAT_THIS)) return null;\n', '')
        source = source.replace('        if (!AutomixSettings.isFoliaEngine()) return null;\n', '')
        before = ('        java.io.File source = snapshot.player == null ? null : snapshot.player.getSourceFile();\n'
                  '        if (source == null || !source.isFile()) return null;\n'
                  '        FoliaTrackProfile profile = FoliaTrackProfiler.peek(source);')
        assert source.count(before) == 1
        source = source.replace(before, '        FoliaTrackProfile profile = PlaybackBeatProfiles.current(snapshot);')
        return source
    return source
