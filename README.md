# ElectionSymbol

選舉符號可變字型，對齊思源黑體 `1000 UPM` 全形等寬度量（`ascent 880` / `descent -120`），可變字重軸 `wght 200–900`，另附 8 個靜態字重與原始向量／母版檔。

## 目錄結構

```text
.
├── .github/workflows/pages.yml   # GitHub Actions 自動部署 Pages（./docs）
├── docs/                         # GitHub Pages 靜態網站（含直接下載資源）
│   ├── index.html
│   ├── styles.css
│   ├── app.js
│   ├── robots.txt
│   ├── sitemap.xml
│   └── assets/                   # favicon.svg, og-cover.png, 字型檔與下載包
├── fonts/
│   ├── variable/                 # ElectionSymbol-VF.{ttf,woff2}
│   └── static/{ttf,woff2}/       # EL / L / N / R / M / SB / B / H
├── sources/
│   ├── ElectionSymbol.designspace
│   ├── ufo/                      # ExtraLight / Regular / Heavy
│   └── svg/                      # 三母版個別符號向量
└── scripts/
    └── build_fonts.py            # 重編腳本（fontTools + brotli）
```

## 附表字重

| 縮寫 | 代號       | wght  |
| :--- | :--------- | :---: |
| EL   | ExtraLight |  200  |
| L    | Light      |  300  |
| N    | Normal     |  350  |
| R    | Regular    |  400  |
| M    | Medium     |  500  |
| SB   | SemiBold   |  600  |
| B    | Bold       |  700  |
| H    | Heavy      |  900  |

## Unicode 與 OpenType 對照

| 符號                         | Glyph       | 常用碼位                               |  私用區  |   字母    | OpenType      |
| :--------------------------- | :---------- | :------------------------------------- | :------: | :-------: | :------------ |
| 圈選印文 Type 1（橫躺 0°）   | `stamp.h`   | `U+25EF`, `U+25CB`                     | `U+E000` | `o` / `O` | 預設 / `ss01` |
| 圈選印文 Type 2（直立 -90°） | `stamp.v`   | `U+2B55`, `U+25CE`                     | `U+E001` | `u` / `U` | `ss02`        |
| 圈選印文 Type 3（歪 45°）    | `stamp.d`   | `U+25C9`, `U+25CF`                     | `U+E002` | `s` / `S` | `ss03`        |
| 打勾（90° 垂直）             | `checkmark` | `U+2713`, `U+2714`                     | `U+E003` | `v` / `V` | —             |
| 打叉（90° 正交）             | `cross`     | `U+2715`, `U+2716`, `U+2717`, `U+00D7` | `U+E004` | `x` / `X` | —             |
| 空心正三角形                 | `triangle`  | `U+25B3`, `U+25B5`                     | `U+E005` | `t` / `T` | —             |

## 部署至 GitHub Pages

1. 建立 GitHub Repository（例如 `<username>/election-symbol`）並推送本目錄：

   ```bash
   git init -b main
   git add .
   git commit -m "Initial ElectionSymbol release and Pages site"
   git remote add origin https://github.com/<username>/election-symbol.git
   git push -u origin main
   ```

2. 前往 Repo **Settings → Pages → Build and deployment**：
   - 方式 A（免 Actions）：**Source** 選 `Deploy from a branch`，**Branch** 選 `main`、資料夾選 `/docs`。
   - 方式 B（Actions）：**Source** 選 `GitHub Actions`，會自動執行 `.github/workflows/pages.yml`。

## 本地重編字型

```bash
pip install fonttools brotli
python scripts/build_fonts.py
```

## SEO 與 GitHub 專案設定（上線前檢查）

1. **替換正式網址佔位符**：將 `docs/index.html`、`docs/robots.txt`、`docs/sitemap.xml` 中的 `irvinghanchy` 替換為你的 GitHub 帳號（若自訂 Repo 名稱或網域，一併替換網址）。
2. **GitHub Repository Description（建議）**：
   > Taiwan election ballot stamp & voting symbol variable font (wght 200–900), metric-aligned with Noto Sans CJK (1000 UPM). 台灣選舉圈選印文與票務符號可變字型。
3. **GitHub Topics（建議）**：
   `variable-font`, `opentype`, `typography`, `symbol-font`, `icon-font`, `woff2`, `fonttools`, `ufo`, `taiwan`, `election`, `ballot`, `voting`, `taiwan-election`, `cjk`, `source-han-sans`, `noto-sans-cjk`, `infographics`, `data-visualization`, `editorial-design`, `civic-tech`
4. **Social Preview 與索引提交**：
   - 於 Repo **Settings → General → Social preview** 上傳 `docs/assets/og-cover.png`。
   - 於 Repo **About** 填入 GitHub Pages 網址，並建立 `v1.0.0` Release 附上 `ElectionSymbol-Font-Package.zip`。
   - 上線後至 Google Search Console 提交 `sitemap.xml` 以加速索引。
