# Claude Serif

一个**单文件可变字体**：拉丁字形取自 Anthropic Serif Web Text，汉字取自 Noto Serif CJK SC（思源宋体），
中日韩混排在同一套 `GSUB`/`GPOS` 下工作——不是把两个字体拼进一个文件那么简单。
与 [Moirania/Anthropic-Serif-CJK-Extension](https://github.com/Moirania/Anthropic-Serif-CJK-Extension)
的静态版不同，这里保留了两个轴，一份文件覆盖全字重，以及西文的 16–48 光学尺寸。

| 轴 | 范围 | 默认 | 作用范围 |
|---|---|---|---|
| `wght` | 300 – 900 | 400 | 中西文同步 |
| `opsz` | 16 – 48 | 16 | 仅西文（中文源没有光学尺寸母版） |

两个字符集版本，同一套流水线，家族名分开以便同时安装：

| | `cjk-only/` | `full/` |
|---|---|---|
| 家族名 | **Claude Serif CJK** | **Claude Serif** |
| 覆盖 | 汉字 + 中文标点 + 西文 | 再加假名、韩文、日韩汉字造型 |
| 字形 / 码位 | 33,669 / 31,669 | 63,334 / 43,497 |
| TTF | 33.6 MB | 69.9 MB |
| WOFF2 | 17.0 MB | 30.5 MB |
| GSUB / GPOS lookup | 50 / 22 | 68 / 22 |

## 下载

字体二进制不进仓库（单个 30–60 MB，且含专有西文轮廓），在
[Releases](https://github.com/kelsuita/claude-serif/releases) 里下载：

- `ClaudeSerif-VF.ttf` / `.woff2` — full 版
- `ClaudeSerifCJK-VF.ttf` / `.woff2` — cjk-only 版
- `claude-serif-web.zip` — 四块 `unicode-range` 分片 + `fonts.css`

仓库里只有流水线（`scripts/`）与文档（`docs/`），照着「从源码构建」可以自己出一份。

- 单位：2000 UPM，中文全宽 1 em
- 默认实例是 **400**，不是 Latin 源的 300，也不是 CJK 源的 200，所以不写 `font-weight` 的页面也是正文字重
- 一半体积在 `gvar`（变体增量，full 35.1 MB），轮廓本身约 33 MB
- 汉字只在 300 / 400 / 900 三档保留真实轮廓（sparse master），所以中文字形只有 2 个变体元组，
  西文随 `wght` × `opsz` 有 13 个
- `gvar` 的点位增量按 IUP 容差 2.0 压缩（保留约一半点位，最差轮廓偏差 0.2% em）
- 竖排可用（`vhea`/`vmtx` + `vert`/`vrt2`），日韩语言下 `locl` 出当地汉字造型

## 覆盖范围

`full` 版：

- 汉字：URO 20,992 + 扩展 A 6,592 + 扩展 B–I
- 假名：平假名、片假名、片假名音标扩展
- 韩文：11,172 个预合成音节 + 韩文字母（Jamo）
- CJK 符号与标点、注音、笔画、部首、兼容表意、全角形式
- 西文：Latin-1、Latin Extended-A/B、标点、货币、数字形式、数学符号等 633 个码位
- 补字：U+2A00B 𪀋（花園明朝 B）
- 拼音四声：ǎ ǐ ǒ ǔ 用上游字体的部件重新组合

## 用法

```css
@font-face {
  font-family: "Claude Serif";
  src: url("ClaudeSerif-VF.woff2") format("woff2-variations");
  font-weight: 300 900;
  font-display: swap;
}

body {
  font-family: "Claude Serif", serif;
  font-weight: 400;
  font-optical-sizing: auto;   /* 让浏览器按字号自动跑 opsz */
}
```

只想调光学尺寸而不动字重时：

```css
h1 { font-variation-settings: "opsz" 48; }
```

## OpenType

保留了西文那一套（28 个 GSUB lookup / 10 个 GPOS lookup：`aalt calt case ccmp dlig dnom
frac liga locl numr onum ordn sinf ss01 subs sups tnum zero` + `kern mark`），
并注入了中文、假名、韩文的：

| 特性 | 作用 |
|---|---|
| `palt` / `halt` | 中文标点的比例宽度，`『中』` 从 6000 收到 5000 |
| `fwid` / `pwid` | 半角转全角 / 比例宽度 |
| `hwid` | 全角标点转半角（`（）` 从 4000 收到 2000） |
| `vpal` / `vhal` | 竖排标点的比例宽度 |
| `vert` / `vrt2` | 竖排形态（`、。` 旋转到右上角，`h [1089,1090] → v [29210,29211]`） |
| `ljmo` / `vjmo` / `tjmo` | 分解与重组韩文的初声、中声、终声形态 |
| `locl` | 日文（JAN）/ 韩文（KOR）语言下取当地汉字造型，9,273 个共享字形 |
| `hist` / `ruby` | 源特性闭包带进来的少量替代，随 `vert` 一并注入 |

脚本注册：`DFLT` `latn` `hani(ZHS/JAN/KOR)` `kana(JAN/KOR)` `hang(JAN/KOR)`。
IVS（`cmap` format 14）也重建了：`葛` + U+FE00 指向 `uniF92C`，`、` + U+FE01 取竖排形态。
细节、验证方法与已知缺口见 [docs/OPEN-TYPE.md](docs/OPEN-TYPE.md)。

## 已知限制

1. **U+2A00B 不随字重变化**。它是单轮廓补字，各母版完全一致，700 下会显得偏细。
2. **中文不随 `opsz` 变化**。思源没有光学尺寸母版，标题字号下汉字仍是正文字形。
3. **`cjk-only` 没有日韩造型**。那 9,273 个 `locl` 字形只在 `full` 里；`cjk-only` 也不注册
   `locl`，所以日文页面不会拿到半套替代。
4. **`cjk-only` 没有 VS2（U+FE01）竖排 IVS 序列**。竖排标点仍可由 `vert` 得到。
5. **中日韩之外的字符**（希腊、西里尔、更多拉丁扩展）不在本版覆盖内，会回退到系统字体。

下一步（Web 分片之外）见 [docs/NEXT-ROUND.md](docs/NEXT-ROUND.md)。

## 从源码构建

源文件不随仓库分发，先准备：

| 文件 | 来源 |
|---|---|
| `sources/AnthSerifRoman.woff2` | anthropic.com 站内 `AnthropicSerif_Roman_Web`（专有，需自行取得） |
| `sources/NotoSerifCJKsc-VF.ttf` | [notofonts/noto-cjk](https://github.com/notofonts/noto-cjk) `Serif/Variable/TTF/` 完整版（OFL 1.1） |
| `sources/rare-cjk-glyphs.json` | 已随仓库提供（8 KB，补字轮廓） |

```bash
pip install fonttools brotli uharfbuzz

# 全流程：14 个母版 → varLib → 元数据 → OpenType → 校验
python scripts/build_all.py --charset full

# 只重跑后半段（母版已缓存）
python scripts/build_all.py --charset full --skip-masters

# Web 分片（西文 / 常用 / 韩文 / 其余）+ 覆盖校验
python scripts/build_web_subsets.py --font fonts/full/ClaudeSerif-VF.ttf --outdir fonts/web
python scripts/check_web.py --font fonts/full/ClaudeSerif-VF.ttf
```

`build_all.py --web` 会把分片与 `check_web` 一起接在收尾阶段。三道校验各自把关：

| 脚本 | 管什么 |
|---|---|
| `check_vf.py` | 结构：轴、实例、`hmtx`/`vmtx`、`locl` 注册、`ScriptList`/`LangSysRecord` 排序；会真跑 `instancer` |
| `check_shaping.py` | 行为：HarfBuzz 逐条断言 `palt`/`halt`/`fwid`/`hwid`/竖排/IVS/`locl`/`kern` |
| `verify_final.py` | 成品：原先被冻住的四个字是否真的随字重变、`vmtx`/IVS、`locl` 是否齐、`latn` 下宽度特性是否可达 |
| `check_web.py` | 分片：每块声明的 `unicode-range` 与 cmap 一致、四块并集等于成品码位、`gvar`/`HVAR`/`vmtx`/`vhea` 未被裁掉 |

| 阶段 | 耗时（cjk / full，两路并行） |
|---|---|
| 母版（各 14 个） | 10 / 21 分钟 |
| `varLib.build` | 9 / 20 分钟 |
| 元数据 + OpenType 注入 | 3 / 4 分钟 |
| 校验 + 分片 | 2 分钟 |

两路 varLib 各占一个物理核，并行时峰值内存约 9 GB。

中间产物落在 `build/`：`vf-<charset>-base.ttf` → `vf-<charset>-meta.ttf` → `fonts/<charset>/`。
任何一步都能单独重跑；`add_open_type.py` **只能跑一次**（重复注入会让 `palt` 收窄两次）。

## 授权

本字体是复合作品，授权按字形来源拆分：

- **汉字、CJK 标点、注音、扩展区、假名、韩文、U+2A00B**：SIL Open Font License 1.1，见 [OFL.txt](OFL.txt)。
  © 2017–2022 Adobe（Noto Serif CJK）；© 2011 GlyphWiki Project（花園明朝 B）。
- **拉丁字形**：Anthropic Serif Web Text，专有字体，© Anthropic, PBC。
  本项目**不再授权**这些轮廓，它们仍受 Anthropic 的条款约束。

保留字名 "Noto" 与 "Source Han" 未在输出字体的家族名、子族名或 PostScript 名中使用。