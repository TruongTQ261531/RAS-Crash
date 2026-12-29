# Prospective eight-corner verification

This protocol has no new physical trials. The previously analyzed MIMU4444 board is an external transfer check. A prospective, independently surveyed hardware replication remains outstanding.

Follow steps 1–4 of ../HARDWARE_REPLICATION_PROTOCOL.md for an independent operator, a surveyed and axis-aligned rectangular two-plate array, separate calibration, synchronization, sealed labels and a complete sequence of translation, steady spin and sign-changing turns. Use eight affordable triaxial IMUs, exporting only accelerations. Keep calibration tied to serials through rewiring. Use a verified upper plate as the anchor. Acquire an uninterrupted rest of at least 8 s followed by a separate motion block. Include failed and weak motion blocks. Lock the number of boards, trials, motion schedule, mapping list, tolerances and exclusion rules before looking at decisions.

Use a single NPZ with exactly four keys. The arrays rest and motion have dimensions samples × 8 × 3 in m/s². The motion clock t has seconds at one uniform frequency above 8 Hz. Supply the centered design r in metres with rows lower NW, SE, NE, SW then upper SW, NE, NW, SE. Use surveyed half-spans and report deviations from rectangular geometry. Do not put serial labels, gyros or reference channels in the archive. Reject clipped, asynchronous or incomplete records before scoring. Keep the manifest and truth separately.

Run from kmr_core, using a previously recorded digest.

    python3 -B acquisition.py recording.npz --hz 100 --sha256 LOCKED_DIGEST

This calls KMR-Select with the separate-block preprocessing of the external board. It also reports B2 and B3. A label of -1 withholds the assignment. Accepted slots map observed lower channels to nominal zero-based rows. Seal every result before unblinding. For each board and motion type report correct, wrong and withheld, coverage, conditional risk, errors per attempt and every acceptance on pure translation as an error. Use independently built boards as replication units. This tests correspondence, not angular-rate accuracy. A blind comparison of simultaneous rotations needs a separately sealed four-rotation task as in direct.py.

The default interface now calls kmr_final.run. Its M1 decision includes the translation veto with a 2 degree assumed rotation cap per sensor. Verify the cap independently before interpreting it as a physical envelope. The bound applies to fixed rotations of a common noiseless input. It does not cover flex, scale error, or arbitrary offsets. The original KMR-Select score and candidate ordering are unchanged.
