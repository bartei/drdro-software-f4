# CHANGELOG

<!-- version list -->

## v1.9.3 (2026-12-29)

### Bug Fixes

- **home**: Define distanceToGo as target minus reading
  ([`840a4d3`](https://github.com/bartei/drdro-software-f4/commit/840a4d3b06fb28eeffd29ddce863cb0ea621997b))


## v1.9.2 (2026-12-29)

### Bug Fixes

- **servo**: Send whole steps for index moves
  ([`24b95d1`](https://github.com/bartei/drdro-software-f4/commit/24b95d164d298e496d9adab9304b3d9891458120))

### Continuous Integration

- Measure test coverage and publish it as a badge from main
  ([`a82bed8`](https://github.com/bartei/drdro-software-f4/commit/a82bed86f80ad47ad66ead7f705a5518e88ff571))

### Documentation

- Add stable release, tests and coverage badges to the README
  ([`c0f4a85`](https://github.com/bartei/drdro-software-f4/commit/c0f4a85a4810e54562197f8f95cdefa2a58648b4))


## v1.9.1 (2026-12-25)


## v1.9.1-beta.1 (2026-12-25)

### Bug Fixes

- **axis**: Share the board's live input list so axes see a 5th input
  ([`d416a50`](https://github.com/bartei/drdro-software-f4/commit/d416a505c5dd7b9b2e8b4c3b36474ff3972e2c22))


## v1.9.0 (2026-12-25)


## v1.9.0-beta.4 (2026-12-25)


## v1.9.0-beta.3 (2026-12-25)

### Bug Fixes

- **ui**: Add input setup pages when the board reports more scales
  ([`b586590`](https://github.com/bartei/drdro-software-f4/commit/b586590bed4d27231fb17e6ce071b3886cced9b6))


## v1.9.0-beta.2 (2026-12-25)

### Bug Fixes

- **board**: Size status arrays to the board's scale count and skip error replies
  ([`c5b5fa3`](https://github.com/bartei/drdro-software-f4/commit/c5b5fa3a3e041525a7874471eab0592e96c7c422))

- **updater**: Retry update until the board acknowledges it
  ([`b8435bf`](https://github.com/bartei/drdro-software-f4/commit/b8435bffa39485cc2cc118f7bcdd10208502b145))


## v1.9.0-beta.1 (2026-12-23)

### Bug Fixes

- **axis**: Do not rewrite sync ratios on connect or unit change
  ([`76aa9f6`](https://github.com/bartei/drdro-software-f4/commit/76aa9f660cd81326eef21ff3cbab6fc317bbecca))

- **axis**: Show the live sync flags from sta
  ([`a75beb8`](https://github.com/bartei/drdro-software-f4/commit/a75beb8f0c14fd79e912a67a3f310ad0ed10cd8e))

- **board**: Report a setting the board refused
  ([`763dda9`](https://github.com/bartei/drdro-software-f4/commit/763dda9dc8d76955185ebf8fb68881a9e11bccf9))

- **comms**: Don't retry the optional scales.count question
  ([`07bd026`](https://github.com/bartei/drdro-software-f4/commit/07bd026d37e4ab3f88364fa861c060d9cb50cbda))

- **connection**: Keep typed text and keep Apply in view
  ([`0ae09bf`](https://github.com/bartei/drdro-software-f4/commit/0ae09bfd7bfa2f89f7226b66b9ddcdc630c2fffd))

- **connection**: Keep typed text and keep Apply in view
  ([`b638bbd`](https://github.com/bartei/drdro-software-f4/commit/b638bbd8231e92a26e7128c4c948b6ed93b6c0cf))

- **dro**: Keep the speed readout one width
  ([`3064733`](https://github.com/bartei/drdro-software-f4/commit/3064733e72512f18e94a80e32a2b3b8b5c5c8b58))

- **dxf**: Skip entities with absurd coordinates
  ([`60b1e07`](https://github.com/bartei/drdro-software-f4/commit/60b1e07dd227918952220afd430571bf1dfb4561))

- **jog**: Release the jog latch on disconnect or mode change
  ([`eae4a9a`](https://github.com/bartei/drdro-software-f4/commit/eae4a9a715747eb28ff266804406d4abf0ae63b6))

- **keypad**: Stop listening to the keyboard when the popup closes
  ([`5cb39e1`](https://github.com/bartei/drdro-software-f4/commit/5cb39e1b2583f1b5f325168f7220f389d74f0aad))

- **plot**: Count holes consistently on arcs and full circles
  ([`9669876`](https://github.com/bartei/drdro-software-f4/commit/9669876592b1cd522742240f49ab8ce03fe5de9d))

- **plot**: Keep spindle axes out of the plane cycle
  ([`0febb55`](https://github.com/bartei/drdro-software-f4/commit/0febb554e031b961becf4e4e04de0060a89f70bf))

- **plot**: Make the zoom step a setting, default 25%
  ([`8c8b854`](https://github.com/bartei/drdro-software-f4/commit/8c8b854bdd5d9a739b20bc7deb6fa35259177ec0))

- **plot**: Narrower hole table, legible buttons, fit zoom on load
  ([`b20208a`](https://github.com/bartei/drdro-software-f4/commit/b20208a92d554aa5abbea000d0edeedc20287bd1))

- **plot**: Never let the zoom reach 0
  ([`52fb7f1`](https://github.com/bartei/drdro-software-f4/commit/52fb7f1edf3245321f88b2f8221cef475f40a286))

- **plot**: Sort the DXF file list ignoring case
  ([`0e6772b`](https://github.com/bartei/drdro-software-f4/commit/0e6772b115d4fb39a0fc21922d2607c92bdf06cd))

- **plot**: Touch-sized DXF file browser
  ([`88b0777`](https://github.com/bartei/drdro-software-f4/commit/88b0777956f0bb16f556b13104b5630b11914319))

- **plot**: Wheel zooms only the visible plot, once per notch
  ([`295e21b`](https://github.com/bartei/drdro-software-f4/commit/295e21b4877380d3c6d5da62cd7a82d1ecba6a92))

- **profiles**: Never write servo.mode or scales.sync
  ([`ae34cab`](https://github.com/bartei/drdro-software-f4/commit/ae34cab99b079ea61e4998b6c644c486701615d2))

- **servo**: Do not write servo.mode back when adopting board state
  ([`95ffd98`](https://github.com/bartei/drdro-software-f4/commit/95ffd9869bf8e46493ba7098449b7fe22d9b5b24))

### Features

- **plot**: Add New part to clear marks and return to point one
  ([`cf9450b`](https://github.com/bartei/drdro-software-f4/commit/cf9450b71774a32e8fdf740d67e78723c6e7ec87))

- **plot**: Done/Next skips marked holes and sounds the end
  ([`3637705`](https://github.com/bartei/drdro-software-f4/commit/3637705b0026b6c60d8a3be12b9837fbb3d9e701))

- **plot**: Draw a touch-off icon on the zero Z button
  ([`cf8286f`](https://github.com/bartei/drdro-software-f4/commit/cf8286fbacfc16eb1fbcbda8ed28b00733474f2d))

- **plot**: Find drill centres in ASCII DXF drawings
  ([`7d62ec2`](https://github.com/bartei/drdro-software-f4/commit/7d62ec29b5f391395d125232a531ef9fe6c7a4d3))

- **plot**: Hold a done row in the hole table to unmark it
  ([`d45d344`](https://github.com/bartei/drdro-software-f4/commit/d45d344ef09c711bbea76dccd5d2014895cf14aa))

- **plot**: Import DXF hole centres with size tabs and drilling order
  ([`1da0fa5`](https://github.com/bartei/drdro-software-f4/commit/1da0fa578b35bccf182fdfbe38568753387c78b8))

- **plot**: Let the operator mark completed points and undo marks
  ([`e1346d7`](https://github.com/bartei/drdro-software-f4/commit/e1346d7078f0570f52db68a50d22027a64e85ba7))

- **plot**: Load menu, hole table and an All sizes tab
  ([`c31dc26`](https://github.com/bartei/drdro-software-f4/commit/c31dc266c18b06bb6f9e3ced1027efe2c13812c3))

- **plot**: Recognise holes drawn as loose lines, arcs and polylines
  ([`89382a7`](https://github.com/bartei/drdro-software-f4/commit/89382a72eea1a3ce062aa068910122c8919fb995))

- **plot**: Size tabs and Clear Done in the side column, order presets
  ([`b4a61ee`](https://github.com/bartei/drdro-software-f4/commit/b4a61ee0adb42ac25c83733c86efe9d7a7f2780e))

- **plot**: Step buttons by the hole table, Clear Done in the toolbar
  ([`fd545f2`](https://github.com/bartei/drdro-software-f4/commit/fd545f2590323eafd64a29805c04d110b6b5c34b))

### Testing

- **plot**: Store DXF fixtures with LF, cover CRLF in the test
  ([`bdada24`](https://github.com/bartei/drdro-software-f4/commit/bdada244f91e5f4fa9cd49817e52cb5fa5916498))


## v1.8.4 (2026-12-22)

### Bug Fixes

- **connection**: Keep typed text and keep Apply in view
  ([`0ae09bf`](https://github.com/bartei/drdro-software-f4/commit/0ae09bfd7bfa2f89f7226b66b9ddcdc630c2fffd))

- **dro**: Keep the speed readout one width
  ([`3064733`](https://github.com/bartei/drdro-software-f4/commit/3064733e72512f18e94a80e32a2b3b8b5c5c8b58))

- **plot**: Keep spindle axes out of the plane cycle
  ([`bd3c391`](https://github.com/bartei/drdro-software-f4/commit/bd3c391d0eaaa0148cd8053c6819a285a2b86e3d))

- **plot**: Make the zoom step a setting, default 25%
  ([`3965230`](https://github.com/bartei/drdro-software-f4/commit/39652309f9a95b3786a18fad8892af2d063f5512))


## v1.8.3 (2026-12-22)

### Bug Fixes

- **axis**: Send the whole sync ratio before enabling sync
  ([`b93556f`](https://github.com/bartei/drdro-software-f4/commit/b93556ff2d9c259cd84918128ee579d1f750ad14))

- **board**: Connect only after status and settings are read
  ([`aa16c54`](https://github.com/bartei/drdro-software-f4/commit/aa16c5454bee77c37ca277b10c98e141b45e6d0a))

- **els**: Keep the display unit out of the spindle sync ratio
  ([`12f511b`](https://github.com/bartei/drdro-software-f4/commit/12f511bd0072984b7993fc7f531a00ec910ce60d))

- **plot**: Show geometry, distance and tolerance in the selected unit
  ([`307e04e`](https://github.com/bartei/drdro-software-f4/commit/307e04e048e1a9e9f87029dd04d842459770b494))


## v1.8.2 (2026-12-21)


## v1.8.0-beta.4 (2026-12-21)

### Bug Fixes

- **deps**: Bump vulnerable dependencies
  ([`fd4cbea`](https://github.com/bartei/drdro-software-f4/commit/fd4cbeadd2ff3eeb22d9813643aee6476632df59))


## v1.8.1 (2026-12-21)

### Bug Fixes

- **speed**: Derive linear speed from the scale ratio
  ([`e12534c`](https://github.com/bartei/drdro-software-f4/commit/e12534c133f722b91cc4564a4de032b6e87eb3e7))


## v1.8.0 (2026-10-05)


## v1.8.0-beta.3 (2026-08-30)

### Bug Fixes

- **comms**: Resync frames around unsolicited firmware output
  ([`1b71003`](https://github.com/bartei/drdro-software-f4/commit/1b71003a960f9df116d3f93d33bdc98700786d6b))

### Features

- **firmware**: Select the release source from the connected board
  ([`fa615c8`](https://github.com/bartei/drdro-software-f4/commit/fa615c8b0563bad316110033f62a845a6e86929a))

- **stats**: Show link health on the Stats screen
  ([`9bcedd8`](https://github.com/bartei/drdro-software-f4/commit/9bcedd87ef593734cbd5b973be083f07523eee94))


## v1.8.0-beta.2 (2026-08-30)

### Bug Fixes

- Try to make tests work again
  ([`9cb0cce`](https://github.com/bartei/drdro-software-f4/commit/9cb0cceaab7d8661ce38c51984682a3f32afa20d))

- **network**: Degrade gracefully when nmcli is unavailable
  ([`31a0444`](https://github.com/bartei/drdro-software-f4/commit/31a0444f51eae7a9f1ca29443fcb18a958289866))

### Continuous Integration

- Skip test gate on dev while headless-runner failure is investigated
  ([`9c699cc`](https://github.com/bartei/drdro-software-f4/commit/9c699cc90802b5701e0b568debe5e589fc75d84b))

### Documentation

- **v15**: Design + phased todo for v1.5 board integration
  ([`ee577e6`](https://github.com/bartei/drdro-software-f4/commit/ee577e66114fadbea232566c919b5bd7649a9d0b))

- **v15**: Mark phases 1-5 complete (bench gate remains)
  ([`419bafd`](https://github.com/bartei/drdro-software-f4/commit/419bafd91bd89e9815c813ab7b96b8fabd3d7166))

### Features

- **board**: Board-selected transport, live reconfigure, dynamic scale count
  ([`6081f3c`](https://github.com/bartei/drdro-software-f4/commit/6081f3cdee3d5473396701c48c4a9e3d97474691))

- **comms**: Add TCP transport and board discovery for v1.5
  ([`6907b0a`](https://github.com/bartei/drdro-software-f4/commit/6907b0ab65b0613162f2b27ce277b68ed09e09c5))

- **home**: Responsive coordbar sizing for variable axis count
  ([`2421fb2`](https://github.com/bartei/drdro-software-f4/commit/2421fb2b08648980cf4017dea40044afe830cda4))

- **ui**: Add Connection setup screen for serial/TCP board link
  ([`8d4a912`](https://github.com/bartei/drdro-software-f4/commit/8d4a91293013d9d65601303cbcd2187e6249ca65))


## v1.8.0-beta.1 (2026-08-17)

### Chores

- Drop RESUME.md
  ([`c6fc53d`](https://github.com/bartei/drdro-software-f4/commit/c6fc53d9cad17e605ce4ed60530e1ef98a0abb95))

### Features

- **els**: Select left- or right-hand thread direction
  ([`fa8c4a9`](https://github.com/bartei/drdro-software-f4/commit/fa8c4a9a213ab0a0bfc7faed9d90ee5658242905))


## v1.7.2 (2026-08-22)

### Bug Fixes

- **update**: Preserve config.ini across release checkout
  ([`a9f91f8`](https://github.com/bartei/drdro-software-f4/commit/a9f91f83d09170f426a50617418bfe069e3a26db))


## v1.7.1 (2026-08-22)

### Bug Fixes

- **comms**: Tolerate line noise in received frames
  ([`96050a5`](https://github.com/bartei/drdro-software-f4/commit/96050a53ef62fa787b7c18db08eb5283e78fb6f7))


## v1.7.1-beta.1 (2026-07-25)

### Bug Fixes

- **network**: Degrade gracefully when NetworkManager is absent
  ([`45a9474`](https://github.com/bartei/drdro-software-f4/commit/45a9474c44084fbb3bea4064771f1e6a1c16ea0b))

### Chores

- Stop tracking config.ini (machine-local runtime config)
  ([`ca4463a`](https://github.com/bartei/drdro-software-f4/commit/ca4463a9ccc9aea03a3487119ff69c747c609553))

- **deps**: Upgrade locked dependencies
  ([`cafd067`](https://github.com/bartei/drdro-software-f4/commit/cafd067d57bb701c9919cd91e63f65838b150a06))


## v1.7.0 (2026-07-17)

### Bug Fixes

- **els**: Arm spindle sync when enabling the servo on the ELS page
  ([`7dd9278`](https://github.com/bartei/drdro-software-f4/commit/7dd9278e05b81b693dab0c7471472319611075b1))

### Continuous Integration

- Gate releases on tests, auto-update uv.lock, drop duplicate runs
  ([`e08da79`](https://github.com/bartei/drdro-software-f4/commit/e08da7908dbafdbf999afb97603e1936d1904823))

### Features

- **els**: Custom feed entry for arbitrary pitch/TPI ratios
  ([`0d762f1`](https://github.com/bartei/drdro-software-f4/commit/0d762f16f7857d6cd2d7b71fbf811461f5ecfd77))

- **els**: Hide spindle angular position above 30 RPM
  ([`04400a7`](https://github.com/bartei/drdro-software-f4/commit/04400a7a8b05afdb7d1d1ca3111d8fa9d90af0e4))

### Testing

- Fix PositioningAid tests for the armed/active state
  ([`faceb62`](https://github.com/bartei/drdro-software-f4/commit/faceb62d61e07ce2d161d55537de22fd544874fa))

- Keep ELS widget imports headless-safe (fix release CI)
  ([`53a99ef`](https://github.com/bartei/drdro-software-f4/commit/53a99ef18aea6bd15c8446ad8b171c2467061617))


## v1.6.0 (2026-07-05)

### Bug Fixes

- Positioning aid scale is now unit-independent
  ([`ab39232`](https://github.com/bartei/drdro-software-f4/commit/ab39232f615e343be16c282253cf879ba0ced978))

### Features

- Synthesized approach beeper (PT 855 G2 audible cue)
  ([`41d2e6b`](https://github.com/bartei/drdro-software-f4/commit/41d2e6b84c7c123d4412befcce8b689040334261))


## v1.5.0 (2026-07-05)

### Bug Fixes

- Make beep() actually play — audio was a stub since the port
  ([`b0dd210`](https://github.com/bartei/drdro-software-f4/commit/b0dd21050ac32b1413c793c03c5fea90138ec320))

- Rename PositioningAid on_target_color property — the on_ prefix is Kivy handler syntax
  ([`b3b95ed`](https://github.com/bartei/drdro-software-f4/commit/b3b95edfc26c96cd76711a8ab885af56c498fe8c))

### Features

- Finalize the distance-to-go positioning aid (PT 855 G1/G2)
  ([`ef6610e`](https://github.com/bartei/drdro-software-f4/commit/ef6610e7b1d5e104bf84c18615b15ad175c23a82))

- Per-axis in-position tolerance for the positioning aid
  ([`af779f8`](https://github.com/bartei/drdro-software-f4/commit/af779f8afe6e2382218492969b5d9bf51426fe1a))


## v1.5.0-beta.1 (2026-07-03)

### Chores

- Move documentation website to its own repo
  ([`dc9ef38`](https://github.com/bartei/drdro-software-f4/commit/dc9ef38eab141dc766af1ef43ff71c151523f1bd))

### Continuous Integration

- Add mock static content deploy pipeline
  ([`74597e2`](https://github.com/bartei/drdro-software-f4/commit/74597e2c4e4899b4fa04b566e3e3553722081851))

- Remove static content deploy pipeline
  ([`1bf39c8`](https://github.com/bartei/drdro-software-f4/commit/1bf39c8bd6ab2680d3932f9ae8823542c6948279))

### Documentation

- **website**: Add documentation site and wire static deploy
  ([`ceacb6a`](https://github.com/bartei/drdro-software-f4/commit/ceacb6ab5a3b7be03b504abe20c3a518c30ec744))

- **website**: Add Videos page with creator + community demos
  ([`2521e64`](https://github.com/bartei/drdro-software-f4/commit/2521e64c907b5037001c95dd65fb6ca6d3637cb7))

- **website**: Use the drDRO logo for site brand and favicon
  ([`807bba5`](https://github.com/bartei/drdro-software-f4/commit/807bba5a88f8b94f139d2e1fdd5629adade988c0))

### Features

- Add distance-to-go target and graphic positioning aid to coordbars
  ([`45772ed`](https://github.com/bartei/drdro-software-f4/commit/45772eda3fb8051f3d5988cd8ba683e5bb1b0bec))


## v1.4.0 (2026-07-02)

### Bug Fixes

- **update**: Point software updates at drdro-software-f4, not RCP
  ([`5a0a83a`](https://github.com/bartei/drdro-software-f4/commit/5a0a83acdef850f05af72d0fd99ab199ae2003ac))

### Code Style

- **ui**: Soften RetroProgressBar fill, drop the frame
  ([`1c18ce6`](https://github.com/bartei/drdro-software-f4/commit/1c18ce69276756e2720d43a2ad5ec4f3eb9070cf))

### Continuous Integration

- Beta prereleases on dev; fold beta notes into stable releases
  ([`61a1d21`](https://github.com/bartei/drdro-software-f4/commit/61a1d21108cc91be97245f2fe334cd4bdd2db502))

### Documentation

- Resume + design notes for filter UI, profiles, compat banner, update-screen fix
  ([`8d136d8`](https://github.com/bartei/drdro-software-f4/commit/8d136d8fc04233c532bbc99a457e5c4e89bc3183))

### Features

- **profiles**: Machine profiles + firmware-update settings backup/restore
  ([`553d8b5`](https://github.com/bartei/drdro-software-f4/commit/553d8b5487f9b0534fe8bf8c1212a1c2e8bb38e6))

- **scales**: Encoder filter setting on the input screen (scales.filt)
  ([`c7f85c3`](https://github.com/bartei/drdro-software-f4/commit/c7f85c364ee93559b2b8f903d3ff39d6c38c6e37))

- **update**: Firmware-compat check + tap-to-update banner on home
  ([`3e2dd0a`](https://github.com/bartei/drdro-software-f4/commit/3e2dd0afbc016f9bb640043d5dd34b18264d505d))


## v1.3.0 (2026-07-01)

### Chores

- Add shell.nix for NixOS dev
  ([`663f7ef`](https://github.com/bartei/drdro-software-f4/commit/663f7efef8615c4419ad74bdbee65381552a2490))

### Features

- **servo**: Board-owned indexing feedrate; drop max-speed override
  ([`77edec9`](https://github.com/bartei/drdro-software-f4/commit/77edec92a3ac3907fc060a6a4822e2daf4a9b5fb))

- **ui**: RetroProgressBar — solid-fill, 1px-frame progress bar
  ([`0e42489`](https://github.com/bartei/drdro-software-f4/commit/0e42489cdc2fcbfdaec2f037d8e20a547768d24c))


## v1.2.0 (2026-06-30)

### Features

- **ui**: Declutter home — hide debug ribbon by default, add Stats screen
  ([`c616da7`](https://github.com/bartei/drdro-software-f4/commit/c616da724456e1196482d8fa88da18efb558bba6))


## v1.1.3 (2026-06-30)

### Bug Fixes

- **servo**: Jog no longer triggers a flash save (200 ms position stall)
  ([`3bc2cd9`](https://github.com/bartei/drdro-software-f4/commit/3bc2cd91b31922fdd8783d9bde20a3eaa466d23d))


## v1.1.2 (2026-06-30)

### Performance Improvements

- **board**: Rate-limit sta poll to target (subtract round-trip); show sta Hz
  ([`7b9fc0e`](https://github.com/bartei/drdro-software-f4/commit/7b9fc0e00c16da293a1429a8ee2eceeaaaa05a8c))


## v1.1.1 (2026-06-30)

### Bug Fixes

- Remove Sentry, fix TraceOutput leak, demote debug print (Phase 6 polish)
  ([`3fbe6e4`](https://github.com/bartei/drdro-software-f4/commit/3fbe6e4cf0c2a6999d4aa13f47e2c65e49056285))


## v1.1.0 (2026-06-30)

### Features

- **firmware**: Robust GitHub release fetch (certifi) + GPL relicense
  ([`4e1b8fc`](https://github.com/bartei/drdro-software-f4/commit/4e1b8fca3886d7aa4ac30c3479544487b25407df))


## v1.0.0 (2026-06-30)

- Initial Release
