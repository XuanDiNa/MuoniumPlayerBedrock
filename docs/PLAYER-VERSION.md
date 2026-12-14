# Player and native version identities

The player release and global settings identify **0.21.1**, based on upstream 2.7.5.
The byte-frozen ordinary and LeviLamina bridge DLLs, loader manifests, passive
settings descriptor and Workspace identity remain **0.21.0**. These are separate
identities on purpose: changing a loader manifest without rebuilding its provider
breaks Workspace registration. The common update replaces only the player JAR.

Native source: see NATIVE-SOURCE-PROVENANCE.json. No Lamium camera cooperation
experiment is included. Native guards and reviewed companion profiles remain.
