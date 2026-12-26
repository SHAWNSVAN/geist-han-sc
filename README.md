# geist han sc

以官方 **Adobe Source Han Sans SC 2.004R**（思源黑体简体中文，OTF/CFF）为中文底字、**Vercel Geist Sans v1.10.0** 为拉丁/符号替换字形的纯合并字体。不是 slop 下划线字体：不新增 `calt`/`COLR` 套话下划线功能，也不新增套话字形。

## 合并规则

- 保留 Source Han Sans SC 完整的 cmap 码位集合与原有 GSUB/GPOS/GDEF feature tag；不添加 Geist 独有的码位。
- 对 Source Han Sans SC cmap 与对应 Geist Sans 字重 cmap 的交集（475 个码位：拉丁、数字、标点、符号、希腊/西里尔字母等），把输出码位映射字形的轮廓与水平度量替换为 Geist 字形。
- 源字体达到 OpenType 65,535 字形上限。构建时先按已验证配方 subset（保留全部 cmap 码位与全部布局 feature，保留 64,684 个字形，空出 851 个 CID），再为共享 Source Han 字形拆分的 Geist 目标分配空闲的 `cidNNNNN` 名称。
- Source Han 原字形被非交集码位共享时保留原字形不动（例如 `cid01644` 同时用于 U+00B7/U+2022 及 U+2027/U+30FB；U+00B7 与 U+2022 各自获得独立的 Geist 字形）。U+0020/U+00A0 在 Geist 中为同一空白字形，可继续共享。
- 输出为 OTF/CFF（CID-keyed CFF 结构），family 名称 `geist han sc`。

## 字重与来源映射

| 输出字重 | 输出文件 | OS/2 weight | Geist 来源 |
|---|---|---|---|
| ExtraLight | `dist/GeistHanSC-ExtraLight.otf` | 250 | Geist-ExtraLight.otf |
| Light | `dist/GeistHanSC-Light.otf` | 300 | Geist-Light.otf |
| Normal | `dist/GeistHanSC-Normal.otf` | 350 | Geist-Regular.otf |
| Regular | `dist/GeistHanSC-Regular.otf` | 400 | Geist-Regular.otf |
| Medium | `dist/GeistHanSC-Medium.otf` | 500 | Geist-Medium.otf |
| Bold | `dist/GeistHanSC-Bold.otf` | 700 | Geist-Bold.otf |
| Heavy | `dist/GeistHanSC-Heavy.otf` | 900 | Geist-Black.otf |

PostScript 名称均为 `GeistHanSC-{Style}`。静态命名沿用 RIBBI-aware 方案：Regular/Bold 直接挂在 `geist han sc` 下；其余字重 legacy family 为 `geist han sc {Style}`（nameID 2 为 Regular），nameID 16/17 为 `geist han sc` 与对应字重名。

Adobe Source Han Sans SC 2.004R 官方静态 OTF 正好提供 ExtraLight/Light/Normal/Regular/Medium/Bold/Heavy 七个字重，不包含 SemiBold；本字体不合成 SemiBold。

## 构建与校验

依赖 Python 3.10+、`fonttools` 与 `uharfbuzz`；上游源字体不入库：

```bash
./scripts/fetch-sources.sh

uv run --with fonttools python build.py
uv run --with fonttools python build.py Regular
uv run --with fonttools --with uharfbuzz python verify.py
```

脚本说明：

- `scripts/fetch-sources.sh`：下载 Source Han Sans SC 2.004R 全部 7 个静态 SC OTF 字重与 Geist Sans v1.10.0 的 upright OTF 字重，解压/复制到 `vendor/`，并复制上游许可证文本。
- `build.py`：subset 源字形以释放 CID，逐码位替换交集字形并拆分共享字形，更新 name/OS/2 兼容元数据。
- `verify.py`：校验 7 个字重的 CFF/CID 结构、cmap 保持、交集字形轮廓与水平度量、非交集字形不变、命名元数据、feature tag、无 COLR/CPAL/slop 字形，以及 Latin/CJK uharfbuzz shaping。

## 授权与致谢

以 **SIL Open Font License 1.1** 发布，完整条款见 [OFL.txt](OFL.txt)，来源与版权声明见 [CREDITS.md](CREDITS.md)：

- 中文底字：Adobe Source Han Sans SC 2.004R（思源黑体简体中文）。
- 拉丁/符号替换字形：Vercel Geist Sans v1.10.0。
- 衍生字体已更名为 `geist han sc`，不使用上游保留字体名 `Source`。
