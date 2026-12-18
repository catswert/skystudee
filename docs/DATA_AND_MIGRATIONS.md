# Durable data, identities and migrations

Source of truth: state/migration, persistence, evidence, organization, and Firebase
sections of [`src/skystudee.html`](../src/skystudee.html).

## Independent version numbers

| Value | Meaning |
| --- | --- |
| `APP_VERSION = 20` | Local profile schema/migration version |
| `CLOUD_SCHEMA_VERSION = 3` | Revisioned immutable-generation sync (3 = same layout as 2; fences out v14 clients, which still re-add German; schema-2 roots are read and republished as 3) |
| `StudyCardsDeck.version = 1` | Interchange content format |
| `build-manifest.json.version` | Static deployment/cache identity |
| `FIREBASE_SDK_VERSION = "12.18.0"` | Pinned runtime dependency |

A documentation-only release changes only the build identity. Do not bump local
schema just to make a release number look newer; migrations compare those values.

## Storage keys

- `study_cards_multideck_engine_v5`: signed-out guest profile.
- `skystudee_account_state_v1:<uid>`: complete local profile for one Firebase UID.
- `skystudee_sync_meta_v2:<uid>`: accepted revision/generation, dirty bit and merge base.
- `skystudee_active_account_uid_v1`: startup account selector verified against Firebase Auth.
- `skystudee_sync_device_id_v1`: browser writer label, not authentication.
- `skystudee_pre_local_restore_v2:<uid-or-guest>`: one automatic local recovery copy.
- `study_cards_memory_engine_v4`: legacy guest migration source.
- `skystudee_seed_biological_bases_brain_v1[:uid]`: guest/account Brain seed marker.
- `skystudee_pre_cloud_restore_v1`: retained legacy schema-v1 recovery slot.
- `skystudee_list_decks_v1`: JSON array of deck IDs ticked on the List tab. Per device, never
  synced; absent means the current deck.
- `skystudee_theme_v1`: `"light"` or `"dark"` from the header switch. Per device, never
  synced or part of a profile; absent means follow the system setting.

## Profile and record shapes

```text
appState
  version, userName, createdAt, lastSavedAt, activeDeckId
  classes[id] -> {id, catalogId|null, name, familyId, order}
  units[id]   -> {id, classId, name, order}
  decks[id]   -> realDeck
  studySet    -> {active, deckIds[], settings, sessionState|null}

realDeck
  id, name, builtin, preloaded, classId|null, unitId|null, order
  createdAt, updatedAt
  cards[] -> {id, front, back}
  settings -> {mode, direction, answerMode, autocomplete, coldShuffle, deadline}
  facts[cardId|direction] -> evidence
  lifetime, dailyEvidence, dailyGoals, coldTests[], sessionState|null

evidence
  alpha, beta, directCorrect, directWrong, transferredEvidence
  typedCorrect, typedWrong, selfCorrect, selfWrong, autocompleteCorrect
  lastReviewedAt|null, lastResult|null
```

`normalizeDeckRecord` reconstructs the fields it knows. Unknown new fields can be
lost on load, undo, import update or cloud load unless deliberately added to this
normalizer and other boundaries. `ensureDeckMemory` fills missing fields for both
current directions; it retains evidence for removed cards so a future stable-ID
return can reconnect it. Review timestamps are data, not identities.

New cards with no stable import ID can get a hash based on content. Editing that
content changes the generated ID, which makes the evidence look unrelated. Use
explicit semantic IDs in maintained decks. Reserved delimiters `|` and `::` serve
directional and pooled keys; do not introduce another encoding casually.

## One-time placement versus everyday repair

Fresh defaults include Research Methods, the combined Sensation/States of Consciousness deck,
Unit 2 Part 1, both Unit 3 decks (Development, Learning), both Unit 4 decks, and the four Unit 5 decks (Physical Health; Mental Health — Disorders, Treatments, Medications). Brain is separately seeded. Known startup placements
are AP Psychology/Unit 0 for Research Methods, AP Psychology/Unit 1 for Brain and the combined
deck, AP Psychology/Unit 2 for Unit 2 Part 1, AP Psychology/Unit 3 for Development and Learning plus Learning,
AP Psychology/Unit 4 for Social Psychology and Motivation, Emotion & Personality, and AP Psychology/Unit 5 for Physical Health then the three Mental Health decks. Units are not otherwise a global course catalog.

Research Methods is added to older saves only for versions below 6. The Unit 1 deck is
added once below version 11. Version 12 appends only missing States of Consciousness
card IDs when that deck still exists, preserving evidence, organization, custom titles,
and an earlier deliberate deletion. Version 13 seeds Unit 2 Part 1 once for older profiles; deleting it afterward remains authoritative. Version 14 adds Unit 3 once to older profiles, while preserving subsequent deletions. Version 20 trims the Medications deck to its 13 FRQ-essential cards (`trimMedicationsDeckForUpgrade`): kept IDs get the new wording and keep progress, `RETIRED_MEDICATION_CARD_IDS` are dropped, and cards the user added stay. Version 19 replaces the combined Mental Health deck (`ap_psych:unit_5_mental_health`) with Disorders, Treatments and Medications (`splitMentalHealthDeckForUpgrade`): fact memory and daily evidence move by card ID, lifetime totals are recounted from the moved facts, daily goals, cold tests and settings go to Disorders, and the active deck and study-set entry are repointed to Disorders. It also deletes the two English poetry decks once (`retirePoetryDecksForUpgrade`, `RETIRED_POETRY_DECK_IDS`) plus the bundled `unit:poetry:bundled:*` unit and `class:english:bundled` class while they are empty; classes and units the user made are kept. Version 18 adds the Unit 5 decks once (`seedUnit5DecksForUpgrade`, into the AP Psychology class's Unit 5), preserving later deletion. Version 17 adds the two English poetry decks once (into an existing English-family class when there is one), preserving later deletion. Version 16 adds the Unit 3 Learning deck once to older profiles, preserving later deletion. Version 15 adds both Unit 4 decks once to older profiles and retires the German deck: `ensureLibraryDecks` removes `builtin:german-perfect:v1` (and its study-set membership) on every normalization, not only once, so an older client cannot resurrect it through sync. A legacy v4 single-deck profile, which only ever held German evidence, now migrates to a fresh profile keeping just its name and timestamps; the old storage key stays untouched. Bundled seeding finds the class that already holds the AP Psychology decks (`bundledPsychologyClass`) and creates missing units with IDs derived from class and name (`bundledUnit`), so two devices running the same migration create identical records. `ensureOrganizationState` also runs `mergeDuplicateOrganization` on every normalization: classes sharing a catalog link or a normalized name, and same-named units inside one class, are combined into the lowest-order/lowest-ID survivor (deterministic, so synced devices converge). Only organization pointers move; deck IDs and evidence are untouched. Two classes the user deliberately gave the same name will therefore merge. Organization seeding/suggestions are enabled
for the pre-7 organization migration; regular `ensureOrganizationState` calls just
repair/normalize references. Brain uses its separate account-scoped seed flag. A
unit/class removal in current schema must survive save, reload and backup/cloud
normalization. Do not turn `ensure*` into “always restore canonical placement.”

The old Brain title is renamed only when it is exactly the old canonical string.
It preserves the deck ID and does not override deliberate user names. The rename
must not call `persistState()` before `activeDeckId` and `session` exist. The
normal final-startup save writes it later.

## Resume/undo are not durable learning evidence

Serialized session state includes mode/start time, counters, `unique` array,
transient runtime weights, recent pairs, served count, typing state, Cold Test
queue/results, and `currentFactKey` plus the legacy unqualified ID. Undo history
is intentionally not serialized. Deserialization upgrades legacy keys using the
owning deck as namespace and rejects missing current keys or too-old snapshots.

`restoreSessionSnapshot` can mutate runtime before a later validation fails;
callers must build a fresh context after false. `clearSessionState` followed by a
normal include-session save would recreate a completed snapshot, hence the
`includeSession:false` path at Cold Test completion.

## Safe operation matrix

| Operation | Identity/evidence behavior |
| --- | --- |
| Rename/reorder class, unit, deck | Same IDs; no mastery change |
| Move deck | Same real deck; organization pointers/order change |
| Merge classes/units | Decks remain distinct; same-name destination units can combine |
| Delete unit | Decks preserved, unit pointer cleared -> Needs unit |
| Delete class | Decks preserved -> Unsorted / Needs unit |
| Delete real deck | Confirmed removal of that deck and its progress; the last remaining deck cannot be deleted |
| Update imported deck with same ID | Replace active card content, preserve matching-ID evidence |
| Import copy | New real-deck ID and independent evidence |
| Study set | No synthetic deck; grade original owners |
| Load backup/cloud | Explicit replacement after normalization, not evidence reconciliation |

Numeric order is explicit. Old equal values are normalized among peers before
swapping neighbors. Do not alphabetize after the user reorders.

## Migration checklist for a future schema change

Define the added fields and defaults; update constructors, normalizers and all
serialization boundaries. Add a version-gated pure-data migration. It must be
idempotent and safe before runtime/DOM setup. Keep original storage keys/IDs.
Test fresh data, a pre-feature profile, deliberate deletion/move, old session
keys, custom class family, and the old Brain title. Verify backup -> normalize ->
reload and cloud snapshot -> normalize -> reload without fabricated evidence.

Exported backups and local snapshots are private. Store only synthetic fixtures
in Git. A backup's outer format is `StudyCardsMultiDeckBackup` with `state`; the
pre-cloud recovery wrapper is not that interchange format. To recover deliberately,
inspect/export the wrapper's `state` using a safe local process—do not paste private
state into a public issue or assume the existing backup picker understands it.
