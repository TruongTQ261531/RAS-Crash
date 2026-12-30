# Evidence for the frozen study

The offline release checks use the signed-off numerical record. No acquisition or full scoring is part of this verification. See [the release checks](RELEASE_CHECKS.md).

- The simulation and data locks pin the implementation. The original trial and recording outputs are byte-for-byte inputs to the table and figure generation.
- Figshare file 48979765 has 1,581,124,263 bytes and SHA-256 f102b5f3e305601d802fc10cfa5144bf7f699e24b5a41a8dc92b7498a0b7dc89. The archive, extracted files and board inputs are indexed by DATA_PROVENANCE.json.
- One nonidentity lower and one joint refit on CH4 and exp_1 matched the orbit replay for all eight labels in the original study. The rate check covers six synchronized recordings, two layouts and two signs. TT4 and TT5 lack synchronization evidence for the sign comparison.
- The frozen historical table has 360 correct responses in 432 trials. See TABLE5_CHECK.md.
