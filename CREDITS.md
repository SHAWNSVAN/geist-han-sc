# Credits and Third-Party Notices

`geist han sc` is a merged derivative typeface built from the following upstream projects. Both are licensed under the SIL Open Font License, Version 1.1; the license text is in [OFL.txt](OFL.txt).

## Chinese / CJK base

- **Source Han Sans SC 2.004R** — Adobe  
  https://github.com/adobe-fonts/source-han-sans  
  Release: `2.004R` (`SourceHanSansSC.zip`, static SC OTF weights ExtraLight/Light/Normal/Regular/Medium/Bold/Heavy)  
  License: SIL Open Font License 1.1  
  Upstream copyright notice:
  - Copyright 2014-2021 Adobe (http://www.adobe.com/), with Reserved Font Name `Source`. `Source` is a trademark of Adobe in the United States and/or other countries.

## Latin / symbol glyph replacement

- **Geist Sans v1.10.0** — The Geist Project Authors / Vercel  
  https://github.com/vercel/geist-font  
  Release asset: `geist-font-v1.10.0.zip` (`geist-font/Geist/otf/Geist-{Style}.otf`, upright only)  
  License: SIL Open Font License 1.1  
  Upstream copyright notice:
  - Copyright 2024 The Geist Project Authors (https://github.com/vercel/geist-font)

The upstream Source Han Sans SC and Geist Sans font binaries are not committed to this repository. `scripts/fetch-sources.sh` downloads the pinned official releases into `vendor/` at build time and copies their license files there. Output fonts are renamed to `geist han sc` / `GeistHanSC-{Style}` and do not use the reserved font name `Source`.

## Build tools

- **fontTools** — https://github.com/fonttools/fonttools (MIT)
- **uharfbuzz** — https://github.com/harfbuzz/uharfbuzz (MIT)
