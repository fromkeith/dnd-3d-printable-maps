# Notice — licences and attribution

This repository contains two kinds of material: **our own work** and **imported
OpenForge reference files**. Both are distributed under
[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/); the
full legal code is in [`LICENSE`](LICENSE).

## 1. OpenForge — Devon Jones / Masterwork Tools

**Project:** OpenForge — 3D-printable, Dwarven Forge–compatible dungeon tiles.
**Author:** Devon Jones / Masterwork Tools LLC.
**Project:** <https://github.com/devonjones/OpenForge>
**Tutorials:** <https://github.com/devonjones/openforge-tutorials>
**Licence of the files we use:** **Creative Commons
Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0)** —
<https://creativecommons.org/licenses/by-nc-sa/4.0/>

OpenForge does not use one licence for everything. Its own licensing guide
([`How Do OpenForge Licenses Work.pdf`](https://github.com/devonjones/openforge-tutorials/blob/master/How%20Do%20OpenForge%20Licenses%20Work.pdf))
states that the licence depends on where the files were obtained and on the
set:

> "All designs on MyMiniFactory are released under the CC BY-NC-SA even if the
> same design is released under a different license on Thingiverse. If you
> modify the designs, you need to release them under the CC BY-NC-SA as well."

> "All designs in the OpenForge Dropbox and on OpenForge USB sticks are
> released under the CC BY-NC-SA even if the same design is released under a
> different license on Thingiverse."

Some older **Thingiverse** sets are CC BY-SA 4.0 (Cut-Stone, Dungeon Stone,
Rough/Ruined Stone, Tudor). The plain square **bases** are a separate
question, and the exact release we hold answers it.

### Evidence for this copy

The imported files are the plain square **magnetic+flex** OpenForge 2.0 bases,
release **2023-03-30**. The download is
`tiles.bases.plain.square.2023.03.30.zip`; the extracted tree is
`tiles/bases/plain/square/magnetic+flex/`. There is **no licence file, README
or metadata inside the zip** — 226 entries, all `.stl` or directories.

The release is published on MyMiniFactory as part of
[Openforge Wall on Tile Bases and Risers](https://www.myminifactory.com/object/3d-print-openforge-wall-on-tile-bases-and-risers-192663)
by Devon Jones. That listing:

- names **`tiles.bases.plain.square.2023.03.30.zip`** verbatim in its object
  parts, and its changelog reads "2023/03/30 - Updated Square";
- is marked **BY-NC-SA**, linking
  <https://creativecommons.org/licenses/by-nc-sa/4.0/>.

So the files we measured are CC BY-NC-SA 4.0. This is not a guess: the zip
name, the release date and the changelog all match the MyMiniFactory listing,
and OpenForge states that MyMiniFactory and Dropbox distributions are NC even
when a Thingiverse page for the same design says otherwise.

**Consequence:** this repository ships those files, so the repository as a
whole is NonCommercial. A copy obtained directly from a Thingiverse page that
is marked CC BY-SA would carry different terms; we do not claim those terms for
this copy. Commercial use requires the upstream rights holder's permission
(OpenForge sells a Merchant Tier); nothing here grants it.

## 2. What is imported

The following files under [`assets/openforge/`](assets/openforge/) are the
upstream OpenForge bases, copied **unmodified** (byte-for-byte as extracted):

```
1x1.stl   1x2.stl   1x3.stl   1x4.stl
2x1.stl   2x2.stl   2x3.stl   2x4.stl
3x1.stl   3x2.stl   3x3.stl   3x4.stl
4x1.stl   4x2.stl   4x3.stl   4x4.stl
6x6.stl   6x6_+grid.stl
electronics_2x2.stl
notch_3x3.stl   notch_4x4.stl
```

(21 files, from OpenForge 2.0 `plain#base+square.*.magnetic+flex.stl`,
release 2023-03-30.)

They are **reference geometry**: our connector and envelope are measured
against them, and `src/build.py` compares our bases to them within
`build_openforge.SOCKET_MATCH_MM` / `EXTENT_MATCH_MM`. They are not decorated,
restyled or sold as ours.

All 21 are catalogued, but **not twice**: the connector catalogue `generic`
(`web/generic.glb`) lists an imported piece only when we do not generate that
size. The four that have a generated counterpart (`1x1`, `2x1`, `2x2`, `4x1`)
appear once, as our own frame, because a surface pairs with that frame; the
imported file is the same connector by contract (measured socket-for-socket and
gated), and the `sets/generic/README.md` *contract-identical to* column records
the equivalence. The other **17** imported pieces — the sizes we never generate —
are listed in `generic` as imported rows, unmodified, with this notice as their
attribution. Nothing here is a new model: every imported node is the file
extracted from the upstream release.

## 3. Our connector geometry — derivative, stated honestly

The files in `src/` (in particular the `base_*` connectors and
`src/params.py`) are an **independent implementation**: we did not copy
OpenForge's OpenSCAD source into this project. But the connector is a
**geometric reproduction** measured from the imported STLs — same 6.00 ×
6.00 mm flex socket, same 1.00 mm flex wall, same 1.80 × 3.90 push-out window,
same 25.4 mm pitch, same 13.7 mm band and 6 mm base.

A measurement-derived reproduction of a 3D shape is, in our judgement, adapted
material under CC BY-NC-SA 4.0 §1(a) and §3(b). We therefore license our
connector geometry under CC BY-NC-SA 4.0 and do not claim it is independent of
the upstream work. The written spec in
[`docs/OPENFORGE-SPEC.md`](docs/OPENFORGE-SPEC.md) is our own measurement and
prose, released under the same licence.

## 4. Our originals

Everything else in this repository — the parametric builders, the dwarven,
nature, template and generic parts, the documentation, the specs and the
generated outputs — is:

**© 2026 Fromkeith — CC BY-NC-SA 4.0.**

## 5. How to attribute

For a digital page, a reasonable credit is:

> D&D 3D-Printable Maps (first map: the Dwarven Vault) by Fromkeith,
> CC BY-NC-SA 4.0.
> Compatible connector measured from OpenForge 2.0 by Devon Jones /
> Masterwork Tools, CC BY-NC-SA 4.0.
> Changes were made: original geometry authored for this set.
> Licence: https://creativecommons.org/licenses/by-nc-sa/4.0/

For a physical print or a printed rulebook:

> Tiles: Fromkeith (CC BY-NC-SA 4.0). Connector compatible with OpenForge 2.0
> by Devon Jones / Masterwork Tools (CC BY-NC-SA 4.0).
> https://creativecommons.org/licenses/by-nc-sa/4.0/

If you redistribute the imported STLs themselves, keep them unmodified, keep
this notice with them, and do not use them commercially.
